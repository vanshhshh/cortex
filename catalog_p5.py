"""First-parent Git delta transport and durable declaration catalog for M5."""
import ast
from hashlib import sha1, sha256
import json
import sqlite3
from time import perf_counter_ns as now

from git_dsr import declarations, oid
from semantic import imports_from_tree


def timeline(git, head, count):
    """One raw Git walk, one initial tree. Include empty changes, merges and deletes."""
    if type(count) is not int or count < 1:
        raise ValueError("Bad count")
    raw = git.run("log", "--format=%H", "--raw", "-z", "--no-abbrev",
                  "--no-renames", "--first-parent", "--diff-merges=first-parent",
                  "--no-ext-diff", "-n", str(count), oid(head))
    parts = iter(raw.split(b"\0"))
    rows = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if not part.startswith(b":"):
            rows.append((oid(part.decode()), {}))
            continue
        old, new, _, blob, status = part[1:].decode().split()
        name = next(parts)
        if not name.startswith((b"src/", b"tests/")) or not name.endswith(b".py"):
            continue
        if status not in ("A", "D", "M", "T"):
            raise ValueError("Unsupported change")
        regular = ("100644", "100755")
        if old in regular or new in regular:
            rows[-1][1][name.decode()] = oid(blob) if new in regular else None
    if len(rows) != count or rows[0][0] != head:
        raise ValueError("Incomplete Git walk")
    rows.reverse()
    rows[0] = (rows[0][0], git.tree(rows[0][0]))
    return rows


def read_sources(git, ids):
    """Validate raw Git identity before decoding. Only regular Python blobs requested."""
    import subprocess
    ids = sorted(set(map(oid, ids)))
    if not ids:
        return {}
    data = subprocess.check_output([*git.cmd, "cat-file", "--batch"],
                                   input="".join(i+"\n" for i in ids).encode())
    result, offset = {}, 0
    for key in ids:
        end = data.index(b"\n", offset)
        digest, kind, size = data[offset:end].decode().split()
        start, offset = end+1, end+2+int(size)
        body = data[start:offset-1]
        if digest != key or kind != "blob" or len(body) != int(size) or len(body) > 4_000_000:
            raise ValueError("Invalid source object")
        if sha1(b"blob "+size.encode()+b"\0"+body).hexdigest() != key:
            raise ValueError("Source identity mismatch")
        result[key] = body.decode("utf-8-sig")
    return result


def compile_file(source):
    tree = ast.parse(source)
    result = declarations(tree)
    result.extend(("import", item.module, item.line) for item in imports_from_tree(tree))
    return sorted(result)


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(workspace TEXT PRIMARY KEY, schema_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versions(seq INTEGER PRIMARY KEY, revision TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS edits(path TEXT, seq INTEGER REFERENCES versions(seq), blob TEXT,
                                 PRIMARY KEY(path,seq)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS compiled(blob TEXT PRIMARY KEY, facts TEXT NOT NULL, digest BLOB NOT NULL);
"""


class Catalog:
    """A Git-backed projection. Git objects must be retained to materialize unseen files."""

    def __init__(self, path, workspace):
        import sys
        db = self.db = sqlite3.connect(path)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            schema = "declarations-v1/" + sys.implementation.cache_tag
            with db:
                db.execute("BEGIN IMMEDIATE")
                if not db.execute("SELECT 1 FROM sqlite_master").fetchone():
                    for stmt in SCHEMA.split(";"):
                        if stmt.strip():
                            db.execute(stmt)
                    db.execute("INSERT INTO settings VALUES(?,?)", (workspace, schema))
                if db.execute("SELECT * FROM settings").fetchall() != [(workspace, schema)]:
                    raise ValueError("Wrong timeline or parser")
        except BaseException:
            db.close()
            raise

    def close(self):
        self.db.close()

    def append(self, revision, delta, parent):
        """Caller supplies validated Git deltas. Reject stale concurrent writers."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            last = self.db.execute("SELECT seq,revision FROM versions ORDER BY seq DESC LIMIT 1").fetchone()
            if last and last[1] == revision:
                previous = dict(self.db.execute("SELECT path,blob FROM edits WHERE seq=?", (last[0],)))
                if previous != delta:
                    raise ValueError("Conflicting retry")
                return
            if (last[1] if last else None) != parent:
                raise ValueError("Parent changed")
            seq = self.db.execute("INSERT INTO versions(revision) VALUES(?)", (oid(revision),)).lastrowid
            self.db.executemany("INSERT INTO edits VALUES(?,?,?)",
                                ((p, seq, oid(b) if b is not None else None) for p, b in delta.items()))

    def resolve(self, revision, path):
        row = self.db.execute("""SELECT blob FROM edits WHERE path=? AND seq<=
            (SELECT seq FROM versions WHERE revision=?) ORDER BY seq DESC LIMIT 1""",
                              (path, oid(revision))).fetchone()
        return row[0] if row else None

    def view(self, revision):
        row = self.db.execute("SELECT seq FROM versions WHERE revision=?", (oid(revision),)).fetchone()
        if not row:
            raise LookupError("Unknown revision")
        return dict(self.db.execute("""SELECT path,blob FROM edits JOIN (
            SELECT path,max(seq) AS seq FROM edits WHERE seq<=? GROUP BY path
            ) USING(path,seq) WHERE blob IS NOT NULL""", row))

    def load(self, blob):
        row = self.db.execute("SELECT facts,digest FROM compiled WHERE blob=?", (blob,)).fetchone()
        if row is None:
            return None
        payload, digest = row
        if sha256((blob+payload).encode()).digest() != digest:
            raise ValueError("Corrupt declaration index")
        return [tuple(item) for item in json.loads(payload)]

    def store(self, items):
        with self.db:
            for blob, facts in items.items():
                payload = json.dumps(facts, separators=(",", ":"))
                digest = sha256((oid(blob)+payload).encode()).digest()
                self.db.execute("INSERT OR IGNORE INTO compiled VALUES(?,?,?)",
                                (blob, payload, digest))
