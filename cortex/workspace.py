"""One transactional snapshot per successful sync. Never import the indexed files."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
from time import perf_counter_ns
from uuid import uuid4

from ._compiler import compile_file
from .providers import Ollama, Reply


@dataclass(frozen=True)
class Answer:
    id: str
    session: int
    question: str
    answer: str
    evidence: list
    route: str
    usage: dict


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024


def sources(root):
    def fail(error):
        raise error

    for directory, dirs, files in os.walk(root, onerror=fail):
        base = Path(directory)
        dirs[:] = sorted(n for n in dirs if not n.startswith(".") and
                         n not in {"venv", "__pycache__", "node_modules", "build", "dist"}
                         and not linked(base / n))
        for name in sorted(files):
            path = base / name
            if name.startswith(".") or not name.endswith(".py") or linked(path) or not path.is_file():
                continue
            if path.stat().st_size > 4_000_000:
                raise ValueError(f"{path} exceeds the 4 MB source limit. Narrow the workspace")
            yield path.relative_to(root).as_posix(), path.read_bytes()


def parse(path, body):
    try:
        return compile_file(body.decode("utf-8-sig"))
    except (SyntaxError, UnicodeError, RecursionError) as exc:
        raise ValueError(f"Fix UTF-8 Python source {path} before syncing ({exc})") from exc


class Cortex:
    def __init__(self, workspace=".", model=None, *, provider=None):
        self.root = Path(workspace).resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("Choose a workspace directory")
        self.folder = self.root / ".cortex"
        self.path = self.folder / "index.sqlite"
        if model:
            if provider is not None or not model.startswith("ollama/"):
                raise ValueError("Use ollama/MODEL or a provider callable")
            provider = Ollama(model[7:])
        self.provider = provider

    @contextmanager
    def _db(self, create=False, write=False):
        if create:
            self.folder.mkdir(mode=0o700, exist_ok=True)
        if not self.folder.is_dir() or linked(self.folder):
            raise ValueError("Run cortex init in a workspace with a real .cortex directory")
        for item in self.folder.iterdir():
            if linked(item) or (item.is_file() and item.stat().st_nlink!=1):
                raise ValueError("Remove links from the private .cortex directory")
        if not create and not self.path.is_file():
            raise ValueError("Run cortex init and cortex ingest . first")
        db = sqlite3.connect(self.path,timeout=15)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            with db:
                db.execute("BEGIN IMMEDIATE" if write or create else "BEGIN")
                if create and not db.execute("SELECT 1 FROM sqlite_master").fetchone():
                    db.execute("CREATE TABLE settings(root,policy)")
                    db.execute("INSERT INTO settings VALUES(?,?)", (str(self.root), sys.implementation.cache_tag))
                    db.execute("CREATE TABLE files(path TEXT PRIMARY KEY, digest TEXT, facts TEXT)")
                    db.execute("CREATE TABLE sessions(id INTEGER PRIMARY KEY, changes TEXT)")
                    db.execute("CREATE TABLE answers(id TEXT PRIMARY KEY, record TEXT)")
                if db.execute("SELECT * FROM settings").fetchall() != [(str(self.root), sys.implementation.cache_tag)]:
                    raise ValueError("Workspace or Python version changed. Back up .cortex and reinitialize")
                yield db
        finally:
            db.close()

    def init(self):
        with self._db(create=True):
            ignore = self.folder / ".gitignore"
            if not ignore.exists():
                ignore.write_text("*\n", encoding="utf8")
        return {"workspace": str(self.root)}

    def ingest(self, path="."):
        if (self.root / path).resolve() != self.root:
            raise ValueError("Ingest the workspace root. Select it using --workspace")
        self.init()
        return self.sync()

    def sync(self):
        start = perf_counter_ns()
        changes = []
        with self._db(write=True) as db:
            old = dict(db.execute("SELECT path,digest FROM files"))
            count = reused = 0
            for path, body in sources(self.root):
                count += 1
                digest = sha256(body).hexdigest()
                previous = old.pop(path, None)
                if digest == previous:
                    reused += 1
                    continue
                facts = parse(path, body)
                db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?)", (path, digest, json.dumps(facts)))
                changes.append(dict(path=path, change="modified" if previous else "added",
                                    before=previous, after=digest))
            for path in sorted(old):
                db.execute("DELETE FROM files WHERE path=?", (path,))
                changes.append(dict(path=path, change="deleted", before=old[path], after=None))
            session = db.execute("INSERT INTO sessions(changes) VALUES(?)", (json.dumps(changes),)).lastrowid
        return dict(session=session, files=count, reused=reused, compiled=count-reused,
                    changes=len(changes), elapsed_ns=perf_counter_ns()-start)

    def ask(self, question):
        question = question.strip()
        if not question or len(question)>1000:
            raise ValueError("Supply a question of 1 to 1000 characters")
        changes = question.lower().rstrip("?") in {"changes", "what changed since the previous session"}
        query = re.fullmatch(r"find (class|function|method|import) (\S+)", question)
        if question.startswith("find ") and not query:
            raise ValueError("Use find function NAME, find method Class.name, find class NAME or find import MODULE")
        with self._db() as db:
            session = db.execute("SELECT id,changes FROM sessions ORDER BY id DESC LIMIT 1").fetchone()
            if not session:
                raise ValueError("Run cortex ingest . before asking")
            if changes:
                evidence = json.loads(session[1])
            else:
                evidence = []
                words = set(re.findall(r"\w+", question.lower())) - {"how","the","does","work","what","is","a"}
                for path,digest,raw in db.execute("SELECT * FROM files ORDER BY path"):
                    for kind,name,line in json.loads(raw):
                        if query:
                            match = (kind,name)==query.groups()
                        else:
                            match = any(w in (path+" "+name).lower() for w in words)
                        if match:
                            evidence.append(dict(path=path, digest=digest, kind=kind, name=name, line=line))
        usage = dict(calls=0, prompt_tokens=0, output_tokens=0)
        if changes:
            route = "changes"
            text = "\n".join(f"{e['change']} {e['path']}" for e in evidence) or "No changes"
        elif query:
            route = "declarations"
            text = "\n".join(f"{e['path']}:{e['line']}" for e in evidence) or "No matching indexed declaration"
        elif not self.provider:
            raise ValueError("Use --model ollama/MODEL for advisory questions, or ask 'find function NAME'")
        elif not evidence:
            route, text = "review", "No matching evidence. Try an exact declaration name"
        else:
            route = "advisory"
            evidence = evidence[:10]
            reply = self.provider(question, [item.copy() for item in evidence])
            if not isinstance(reply, Reply) or not reply.text.strip():
                raise ValueError("Provider must return a nonempty cortex.Reply")
            text = reply.text
            usage = dict(calls=1, prompt_tokens=reply.prompt_tokens, output_tokens=reply.output_tokens)
        result = Answer(uuid4().hex, session[0], question, text, evidence, route, usage)
        with self._db(write=True) as db:
            db.execute("INSERT INTO answers VALUES(?,?)", (result.id, json.dumps(asdict(result))))
        return result

    def explain(self, answer_id):
        with self._db() as db:
            row = db.execute("SELECT record FROM answers WHERE id=?", (answer_id,)).fetchone()
            if not row:
                raise ValueError("Unknown answer ID. Check the workspace and the ID returned by ask")
            return Answer(**json.loads(row[0]))

    def stats(self):
        with self._db() as db:
            counts = {table:db.execute("SELECT count(*) FROM "+table).fetchone()[0]
                      for table in ("files","sessions","answers")}
            return dict(counts, database_bytes=self.path.stat().st_size)

    def doctor(self):
        with self._db() as db:
            if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                raise ValueError("SQLite integrity check failed. Restore a trusted backup")
        return dict(python=sys.version.split()[0], sqlite=sqlite3.sqlite_version, integrity="ok", **self.stats())

    def benchmark(self):
        start = perf_counter_ns()
        with self._db() as db:
            if not db.execute("SELECT 1 FROM sessions").fetchone():
                raise ValueError("Run cortex ingest . first")
            indexed = {p:json.loads(f) for p,f in db.execute("SELECT path,facts FROM files")}
            read = perf_counter_ns()
            fresh = {p:[list(row) for row in parse(p,b)] for p,b in sources(self.root)}
        if indexed != fresh:
            raise ValueError("Declarations differ from disk. Run cortex sync and retry")
        return dict(files=len(fresh), matches=True, index_ns=read-start,
                    reparse_ns=perf_counter_ns()-read, model_calls=0)
