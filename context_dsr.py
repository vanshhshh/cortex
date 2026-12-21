"""Bounded, opt-in retention for trusted developer notes and evidence compilation."""
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from itertools import islice
import json
from typing import Callable

from dsr import require_name
from semantic import DECISIONS, Notebook


@dataclass(frozen=True)
class Evidence:
    identity: str
    version: int
    scope: str
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Context:
    route: str
    decisions: tuple
    evidence: tuple[Evidence, ...] = ()
    payload: str = ""
    tokens: int = 0


class Stream:
    """Explicitly retain full note text in the workspace database."""

    def __init__(self, kernel):
        self.notes = Notebook(kernel)
        self.kernel = kernel
        db = kernel.db
        db.execute("""CREATE TABLE IF NOT EXISTS evidence(
            id TEXT PRIMARY KEY REFERENCES notes(id), body TEXT NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS unknowns ON notes(version) WHERE module=''")

    def ingest(self, records, batch_size=128):
        """Consume (source ID, version, text). Commit each complete batch atomically."""
        if type(batch_size) is not int or not 1 <= batch_size <= 1024:
            raise ValueError("Batch size must be 1..1024")
        it = iter(records)
        total = 0
        while batch := list(islice(it, batch_size)):
            self.kernel.apply(self._stage(batch))
            total += len(batch)
        return total

    def _stage(self, batch):
        for identity, version, text in batch:
            _, event = self.notes._stage(identity, version, text)
            self.kernel.db.execute("INSERT OR IGNORE INTO evidence VALUES(?,?)",
                                   (identity, text))
            if event is not None:
                yield event

    @contextmanager
    def snapshot(self):
        """Hold one read transaction. Use another connection for concurrent writers."""
        db = self.kernel.db
        if db.in_transaction:
            raise RuntimeError("Busy connection")
        db.execute("BEGIN")
        view = None
        try:
            db.execute("SELECT max(rowid) FROM notes").fetchone()
            view = Snapshot(db)
            yield view
        finally:
            if view is not None:
                view.db = None
            db.rollback()


class Snapshot:
    def __init__(self, db):
        self.db = db
        self.pending = db.execute("""SELECT 1 FROM notes WHERE module=''
            AND id NOT IN (SELECT id FROM dismissals) LIMIT 1""").fetchone() is not None

    def _latest(self, owner, module, fetch):
        require_name(owner)
        require_name(module)
        row = self.db.execute("""
            SELECT n.id,version,scope,body,start,end,digest
            FROM notes n LEFT JOIN evidence e ON e.id=n.id
            WHERE owner=? AND module=? AND scope IN (?,?,?,?,?)
            ORDER BY version DESC LIMIT 1
        """, (owner, module, *DECISIONS)).fetchone()
        if not row:
            return None
        identity, version, scope, body, start, end, digest = row
        if body is None and fetch is not None:
            body = fetch(identity, version)
        if body is None:
            return None
        proof = Evidence(identity, version, scope, body, start, end)
        if (sha256(proof.text.encode()).hexdigest() != digest
                or not 0 <= proof.start < proof.end <= len(proof.text)):
            raise ValueError("Invalid source evidence")
        return proof

    def compile(self, edges, cap: int, count: Callable[[str], int], *, fresh=False, fetch=None):
        """Return complete evidence or fail closed. The cap covers serialized evidence."""
        if self.db is None or not self.db.in_transaction:
            raise RuntimeError("Snapshot closed")
        if type(cap) is not int or cap < 0:
            raise ValueError("Invalid evidence budget")
        if self.pending:
            return Context("review", ())
        proofs, actions = [], []
        for owner, module in edges:
            proof = self._latest(owner, module, fetch)
            if proof is None:
                return Context("fetch", ())
            proofs.append(proof)
            actions.append({"asserted": "present", "negated": "absent"}.get(proof.scope, "review"))
        if not proofs:
            raise ValueError("No requested edges")
        payload = json.dumps([p.text for p in proofs], ensure_ascii=False, separators=(",", ":"))
        size = count(payload)
        if type(size) is not int or size <= 0:
            raise ValueError("Invalid token count")
        if size > cap:
            return Context("over_budget", ())
        route = "review" if "review" in actions else "reader" if fresh else "reuse"
        return Context(route, tuple(actions), tuple(proofs), payload, size)
