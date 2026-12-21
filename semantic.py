"""Conservative compilation of one import edge per developer note."""
import ast
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re

from dsr import Event, require_name
from scope_model import SCOPES


@dataclass(frozen=True)
class Declaration:
    module: str
    line: int
    end_line: int
    start_byte: int
    end_byte: int


def imports(source):
    """Direct absolute Python import declarations, never execute input."""
    return imports_from_tree(ast.parse(source))


def imports_from_tree(tree):
    result = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module != "__future__":
            names = [node.module]
        else:
            continue
        result.extend(Declaration(name, node.lineno, node.end_lineno,
                                  node.col_offset, node.end_col_offset) for name in names)
    return result


@dataclass(frozen=True)
class Claim:
    scope: str
    owner: str = ""
    module: str = ""
    start: int = 0
    end: int = 0


NAME = r"[a-zA-Z_]\w*"
EDGE = re.compile(rf"\b({NAME}) (imports|does not import|no longer imports|might import|import) "
                  rf"({NAME}(?:\.{NAME})*)\b", re.ASCII)
DIRECT = re.compile(r"(?:Correction:|Confirmed:)?", re.I)
NONFACT = re.compile(r"(?:fictional\b|example\b|in a story\b|if\b|suppose\b|imagine\b|"
                     r"hypothetically\b|quoted\b|.*?\b(?:wrote|said|says):?\s*[\"“])", re.I)


def mask(text):
    """Line-scoped research adapter. Preserve character offsets."""
    return "".join(" " * len(line.rstrip("\r\n")) + line[len(line.rstrip("\r\n")):]
                   if NONFACT.match(line.lstrip()) else line
                   for line in text.splitlines(keepends=True))


def classify(text):
    if not isinstance(text, str) or not 0 < len(text) <= 4096:
        raise ValueError("Expected a bounded single note")
    matches = list(EDGE.finditer(text))
    if not matches:
        return Claim("review", end=len(text))
    first = matches[0]
    owner, verb, module = first.groups()
    prefix, suffix = text[:first.start()].strip(), text[first.end():].strip()
    scope = "review"
    if len(matches) > 1:
        if any((m[1], m[3]) != (owner, module) for m in matches):
            return Claim("review", end=len(text))
        verbs = {m[2] for m in matches}
        if "imports" in verbs and verbs.intersection({"does not import", "no longer imports"}):
            scope = "conflict"
    elif re.match(r"^(fictional|example|in a story)\b", prefix, re.I):
        scope = "fictional"
    elif prefix.endswith(('"', '“', "'")) and suffix.endswith(('"', '”', "'")):
        scope = "quoted"
    elif re.match(r"^(if|suppose|imagine|hypothetically)\b", prefix, re.I):
        scope = "hypothetical"
    elif suffix == "?":
        scope = "question"
    elif verb == "might import" or re.search(r"\b(maybe|suspects|possibly)\b", prefix, re.I):
        scope = "uncertain"
    elif suffix == "." and DIRECT.fullmatch(prefix):
        if verb == "imports":
            scope = "asserted"
        elif verb in ("does not import", "no longer imports"):
            scope = "negated"
    return Claim(scope, owner, module, first.start(), matches[-1].end())


def unique_fields(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Duplicate JSON keys")
    return dict(pairs)


def assisted(text, proposal):
    """Exact agreement required. A model has veto power only."""
    claim = classify(text)
    expected = dict(scope=claim.scope, owner=claim.owner, module=claim.module)
    if type(proposal) is str and len(proposal) <= 1024:
        try:
            parsed = json.loads(proposal, object_pairs_hook=unique_fields)
            if parsed == expected and claim.scope in SCOPES and claim.owner:
                return claim
        except (ValueError, RecursionError):
            pass
    return replace(claim, scope="review")


DECISIONS = ("asserted", "negated", "uncertain", "review", "conflict")


_NO_MODEL = object()


class Notebook:
    """One trusted version sequence per edge. Read through status for pending reviews."""

    def __init__(self, kernel):
        self.kernel = kernel
        kernel.db.execute("""CREATE TABLE IF NOT EXISTS notes(
            id TEXT PRIMARY KEY, version INTEGER, digest TEXT, scope TEXT,
            owner TEXT, module TEXT, start INTEGER, end INTEGER,
            UNIQUE(owner,module,version))""")
        kernel.db.execute("""CREATE TABLE IF NOT EXISTS dismissals(
            id TEXT PRIMARY KEY REFERENCES notes(id), reviewer TEXT NOT NULL)""")

    def dismiss_unbound(self, identity, reviewer):
        """Trusted operator confirms one unbound note contains no usable update."""
        require_name(identity)
        require_name(reviewer)
        db = self.kernel.db
        with db:
            row = db.execute("""
                INSERT INTO dismissals SELECT id,? FROM notes
                WHERE id=? AND scope='review' AND module=''
            """, (reviewer, identity))
            if row.rowcount != 1:
                raise ValueError("Expected an unbound review")

    def add(self, identity, version, text, *, proposal=_NO_MODEL):
        def transaction():
            nonlocal claim
            claim, event = self._stage(identity, version, text, proposal)
            if event is not None:
                yield event

        claim = None
        self.kernel.apply(transaction())
        return claim

    def _stage(self, identity, version, text, proposal=_NO_MODEL):
        """Stage one note inside a Kernel.apply transaction."""
        if not self.kernel.db.in_transaction:
            raise RuntimeError("Expected a write transaction")
        require_name(identity)
        if type(version) is not int or not 0 <= version < 2**63:
            raise ValueError("Invalid note version")
        claim = classify(text) if proposal is _NO_MODEL else assisted(text, proposal)
        digest = sha256(text.encode()).hexdigest()
        row = (identity, version, digest, claim.scope, claim.owner, claim.module,
               claim.start, claim.end)

        db = self.kernel.db
        previous = db.execute("SELECT * FROM notes WHERE id=?", (identity,)).fetchone()
        if previous and previous != row:
            raise ValueError("Conflicting note identity")
        if not previous:
            db.execute("INSERT INTO notes VALUES(?,?,?,?,?,?,?,?)", row)
        if claim.scope in ("asserted", "negated"):
            slot = f"note:{claim.owner}:{claim.module}"
            return claim, Event("note:" + identity, slot, version,
                        claim.module if claim.scope == "asserted" else None, version)

        return claim, None

    def status(self, owner, module):
        row = self.kernel.db.execute("""
            SELECT scope FROM notes WHERE ((owner=? AND module=?) OR module='')
            AND scope IN (?,?,?,?,?) AND id NOT IN (SELECT id FROM dismissals)
            ORDER BY (module='') DESC,version DESC LIMIT 1
        """, (owner, module, *DECISIONS)).fetchone()
        if not row:
            return "absent"
        return {"asserted": "present", "negated": "absent"}.get(row[0], "review")

    def evaluate(self, engine):
        """Apply review gates to derived answers in the same SQLite snapshot."""
        if engine._kernel is not self.kernel:
            raise ValueError("Wrong workspace")
        db = self.kernel.db
        with db:
            db.execute("BEGIN")
            revision, answers, work = engine.sync()
            pending = {row[0] for row in db.execute("""
                WITH latest AS (
                    SELECT owner,module,max(version) AS version FROM notes
                    WHERE scope IN (?,?,?,?,?) AND id NOT IN (SELECT id FROM dismissals)
                    GROUP BY owner,module)
                SELECT module FROM notes JOIN latest USING(owner,module,version)
                WHERE scope IN ('uncertain','conflict','review')
            """, DECISIONS)}
            guarded = tuple(None if "" in pending or {rule.required, rule.forbidden} & pending
                            else value for rule, value in zip(engine.rules, answers, strict=True))
        return revision, guarded, work


def sync_python(kernel, path, version, source):
    """Replace one complete file snapshot. An empty source removes its imports."""
    return kernel.apply(stage_python(kernel, path, version, source))


def stage_python(kernel, path, version, source, *, tree=None, delta_only=False):
    """Emit file events inside a larger Kernel.apply transaction."""
    if not kernel.db.in_transaction:
        raise RuntimeError("Expected a transaction")
    require_name(path)
    if type(version) is not int or not 0 <= version < 2**63:
        raise ValueError("Invalid snapshot version")
    declarations = imports(source) if tree is None else imports_from_tree(tree)
    digest = sha256(source.encode()).hexdigest()
    spans = json.dumps([vars(d) for d in declarations], sort_keys=True)
    db = kernel.db

    db.execute("""CREATE TABLE IF NOT EXISTS snapshots(
        path TEXT, version INTEGER, digest TEXT, spans TEXT,
        PRIMARY KEY(path,version))""")
    previous = db.execute("""SELECT version,digest,spans FROM snapshots
        WHERE path=? ORDER BY version DESC LIMIT 1""", (path,)).fetchone()
    if previous and previous[0] >= version:
        if previous == (version, digest, spans):
            return
        raise ValueError("Conflicting or obsolete snapshot")
    old = {entry["module"] for entry in json.loads(previous[2])} if previous else set()
    new = {d.module for d in declarations}
    db.execute("INSERT INTO snapshots VALUES(?,?,?,?)", (path, version, digest, spans))
    for module in sorted((old ^ new) if delta_only else (old | new)):
        slot = "py:" + json.dumps([path, module])
        yield Event(f"{version}:{slot}", slot, version, module if module in new else None,
                    version)
