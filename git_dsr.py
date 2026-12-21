"""Read-only Git object ingestion for Python code. No worktree, hooks or execution."""
import ast
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess

from semantic import stage_python


def oid(value):
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("Expected a full Git SHA-1 object ID")
    return value


class Git:
    def __init__(self, bare):
        self.cmd = ["git", "--no-replace-objects", "--git-dir=" + str(Path(bare).resolve())]

    def run(self, *args):
        return subprocess.check_output([*self.cmd, *args])

    def history(self, head, count):
        if type(count) is not int or count <= 0:
            raise ValueError("Invalid history size")
        ids = self.run("rev-list", "--first-parent", "-n", str(count), oid(head)).decode().splitlines()
        if len(ids) != count:
            raise ValueError("Incomplete first-parent history")
        return ids[::-1]

    def tree(self, commit):
        raw = self.run("ls-tree", "-rz", oid(commit), "--", "src", "tests")
        result = {}
        for record in raw.split(b"\0"):
            if not record:
                continue
            header, name = record.split(b"\t", 1)
            mode, kind, digest = header.decode().split()
            if mode in ("100644", "100755") and kind == "blob" and name.endswith(b".py"):
                result[name.decode("utf8")] = oid(digest)
        return result

    def blobs(self, ids):
        ids = sorted(set(map(oid, ids)))
        if not ids:
            return {}
        data = subprocess.check_output([*self.cmd, "cat-file", "--batch"],
                                       input="".join(i+"\n" for i in ids).encode())
        result = {}
        pos = 0
        for i in ids:
            end = data.index(b"\n", pos)
            digest, kind, size = data[pos:end].decode().split()
            pos = end+1
            if digest != i or kind != "blob" or int(size) > 4_000_000:
                raise ValueError("Unexpected or oversized source blob")
            result[i] = data[pos:pos+int(size)].decode("utf-8-sig")
            pos += int(size)+1
        return result


def declarations(tree):
    """Static module declarations and class methods. No dynamic resolution."""
    facts = []
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, *functions)):
            facts.append(("class" if isinstance(node, ast.ClassDef) else "function",
                          node.name, node.lineno))
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    if isinstance(child, functions):
                        facts.append(("method", node.name+"."+child.name, child.lineno))
    return facts


@dataclass(frozen=True)
class File:
    blob: str
    facts: tuple


class Repository:
    """One linear Git history per dedicated kernel. Session numbers start at 1."""

    def __init__(self, kernel):
        self.kernel = kernel
        db = kernel.db
        db.execute("""CREATE TABLE IF NOT EXISTS snapshots(
            path TEXT, version INTEGER, digest TEXT, spans TEXT,
            PRIMARY KEY(path,version))""")
        db.execute("""CREATE TABLE IF NOT EXISTS commits(
            version INTEGER PRIMARY KEY, sha TEXT UNIQUE NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS code(
            path TEXT, version INTEGER REFERENCES commits(version), blob TEXT,
            symbols TEXT NOT NULL, PRIMARY KEY(path,version))""")
        db.execute("""CREATE TABLE IF NOT EXISTS current_code(
            path TEXT PRIMARY KEY, blob TEXT NOT NULL)""")

    def ingest(self, git, commit):
        return self.apply(commit, git.tree(commit), git.blobs)

    def apply(self, commit, tree, read_blobs):
        oid(commit)
        db = self.kernel.db
        changed = {}

        def stage():
            previous = db.execute("SELECT version,sha FROM commits ORDER BY version DESC LIMIT 1").fetchone()
            if previous and previous[1] == commit:
                return
            version = previous[0]+1 if previous else 1
            db.execute("INSERT INTO commits VALUES(?,?)", (version, commit))
            prior = dict(db.execute("SELECT path,blob FROM current_code"))
            changed.update((p, tree.get(p)) for p in sorted(prior.keys() | tree.keys())
                           if prior.get(p) != tree.get(p))
            texts = read_blobs({b for b in changed.values() if b})
            for path, blob in changed.items():
                text = texts[oid(blob)] if blob else ""
                parsed = ast.parse(text)
                yield from stage_python(self.kernel, path, version, text, tree=parsed, delta_only=True)
                symbols = json.dumps(declarations(parsed), separators=(",", ":"))
                db.execute("INSERT INTO code VALUES(?,?,?,?)", (path, version, blob, symbols))
                if blob is None:
                    db.execute("DELETE FROM current_code WHERE path=?", (path,))
                else:
                    db.execute("INSERT OR REPLACE INTO current_code VALUES(?,?)", (path, blob))

        self.kernel.apply(stage())
        return changed

    def _version(self, commit):
        row = self.kernel.db.execute("SELECT version FROM commits WHERE sha=?", (oid(commit),)).fetchone()
        if row is None:
            raise LookupError("Commit has not been ingested")
        return row[0]

    @staticmethod
    def _file(blob, symbols, spans):
        facts = [tuple(x) for x in json.loads(symbols)]
        facts.extend(("import", d["module"], d["line"]) for d in json.loads(spans))
        return File(blob, tuple(sorted(facts)))

    def file(self, commit, path):
        version = self._version(commit)
        row = self.kernel.db.execute("""SELECT blob,symbols,spans FROM code
            JOIN snapshots USING(path,version) WHERE path=? AND version<=?
            ORDER BY version DESC LIMIT 1""", (path, version)).fetchone()
        return self._file(*row) if row and row[0] else None

    def view(self, commit):
        version = self._version(commit)
        rows = self.kernel.db.execute("""
            WITH latest AS (SELECT path,max(version) AS version FROM code
                            WHERE version<=? GROUP BY path)
            SELECT path,blob,symbols,spans FROM latest JOIN code USING(path,version)
            JOIN snapshots USING(path,version) WHERE blob IS NOT NULL
        """, (version,))
        return {p: self._file(b, s, i) for p, b, s, i in rows}

    def evidence(self, commit, path, kind, name):
        file = self.file(commit, path)
        if file is None:
            raise LookupError("No file at that commit")
        return {"path": path, "commit": commit, "blob": file.blob, "kind": kind,
                "name": name, "lines": [line for k, n, line in file.facts
                                        if (k, n) == (kind, name)]}
