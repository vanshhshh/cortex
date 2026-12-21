"""DSR v1. One import declaration per source slot. No source code execution."""
import json
import sqlite3
from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Literal


def require_name(value):
    if type(value) is not str or not value.strip() or "\x00" in value:
        raise ValueError("Expected a nonempty identifier")


@dataclass(frozen=True)
class Event:
    identity: str
    source: str
    version: int
    target: str | None
    observed: int
    scope: Literal["asserted", "fictional", "hypothetical"] = "asserted"

    def __post_init__(self):
        for name in (self.identity, self.source, self.scope):
            require_name(name)
        if self.scope not in ("asserted", "fictional", "hypothetical"):
            raise ValueError("Unknown scope")
        if self.target is not None:
            require_name(self.target)
        for number in (self.observed, self.version):
            if type(number) is not int or not 0 <= number < 2**63:
                raise ValueError("Expected unsigned 63-bit integer")

    def digest(self):
        return sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


SCHEMA = """
CREATE TABLE config(workspace TEXT PRIMARY KEY, format INTEGER NOT NULL);
CREATE TABLE events(
    seq INTEGER PRIMARY KEY, identity TEXT UNIQUE NOT NULL,
    source TEXT NOT NULL, version INTEGER NOT NULL, target TEXT,
    observed INTEGER NOT NULL, scope TEXT NOT NULL, digest TEXT NOT NULL,
    UNIQUE(scope, source, version)
);
CREATE INDEX candidates ON events(scope,target,seq,source,version);
CREATE TABLE heads(
    scope TEXT NOT NULL, source TEXT NOT NULL, version INTEGER NOT NULL,
    target TEXT, seq INTEGER UNIQUE NOT NULL REFERENCES events(seq),
    PRIMARY KEY(scope,source)
) WITHOUT ROWID;
CREATE INDEX supports ON heads(scope,target,source);
"""

HISTORY = """
SELECT e.source FROM events e
WHERE e.scope=? AND e.target=? AND e.seq<=?
AND NOT EXISTS (SELECT 1 FROM events later
    WHERE later.scope=e.scope AND later.source=e.source
    AND later.version>e.version AND later.seq<=?)
"""


class Kernel:
    def __init__(self, path, workspace):
        require_name(workspace)
        db = self.db = sqlite3.connect(path)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            with db:
                db.execute("BEGIN IMMEDIATE")
                if not db.execute("SELECT 1 FROM sqlite_master").fetchone():
                    for statement in SCHEMA.split(";"):
                        if statement.strip():
                            db.execute(statement)
                    db.execute("INSERT INTO config VALUES (?,1)", (workspace,))
                if db.execute("SELECT * FROM config").fetchall() != [(workspace, 1)]:
                    raise ValueError("Workspace or schema mismatch")
        except BaseException:
            db.close()
            raise

    def close(self):
        self.db.close()

    @property
    def revision(self):
        return self.db.execute("SELECT coalesce(max(seq),0) FROM events").fetchone()[0]

    def apply(self, batch):
        """Append atomically. Return (revision, changed heads), excluding retries."""
        db = self.db
        changed = 0
        with db:
            db.execute("BEGIN IMMEDIATE")
            for event in batch:
                if type(event) is not Event:
                    raise TypeError("Expected Event")
                digest = event.digest()
                row = db.execute("SELECT digest FROM events WHERE identity=?",
                                 (event.identity,)).fetchone()
                if row:
                    if row[0] != digest:
                        raise ValueError("Conflicting event identity")
                    continue
                seq = db.execute(
                    "INSERT INTO events VALUES(NULL,?,?,?,?,?,?,?)",
                    (event.identity, event.source, event.version, event.target,
                     event.observed, event.scope, digest)).lastrowid
                changed += db.execute("""
                    INSERT INTO heads VALUES(?,?,?,?,?)
                    ON CONFLICT(scope,source) DO UPDATE SET
                        version=excluded.version,target=excluded.target,seq=excluded.seq
                    WHERE excluded.version>heads.version
                """, (event.scope, event.source, event.version, event.target, seq)).rowcount
            revision = self.revision
        return revision, changed

    def supporters(self, target, at=None, scope="asserted"):
        require_name(target)
        if scope not in ("asserted", "fictional", "hypothetical"):
            raise ValueError("Unknown scope")
        if at is None:
            rows = self.db.execute("SELECT source FROM heads WHERE scope=? AND target=?",
                                   (scope, target))
        else:
            if type(at) is not int or not 0 <= at <= self.revision:
                raise ValueError("Invalid revision")
            rows = self.db.execute(HISTORY, (scope, target, at, at))
        return frozenset(source for source, in rows)

    def checkpoint(self):
        busy, _, _ = self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        if busy:
            raise RuntimeError("Checkpoint busy")

    def verify(self):
        """Explicit independent rebuild on one consistent read snapshot."""
        with self.db:
            self.db.execute("BEGIN")
            if self.db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("SQLite integrity failure")
            expected = {}
            for i, row in enumerate(self.db.execute("SELECT * FROM events ORDER BY seq"), 1):
                seq, *fields, digest = row
                event = Event(*fields)
                if i != seq or event.digest() != digest:
                    raise ValueError("Invalid event log")
                key = (event.scope, event.source)
                if key not in expected or event.version > expected[key][0]:
                    expected[key] = (event.version, event.target, seq)
            actual = {(s, p): (v, t, i) for s, p, v, t, i in
                      self.db.execute("SELECT * FROM heads")}
            if actual != expected:
                raise ValueError("Stale materialization")
