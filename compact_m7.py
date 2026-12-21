"""Opt-in journal for the trusted deterministic Stream fragment. One writer per transaction."""
from contextlib import contextmanager
from hashlib import sha256
import json
import re
import sqlite3
import sys
import zlib

from context_dsr import Snapshot, Evidence, Stream
from dsr import Kernel, require_name
from semantic import classify, Claim, DECISIONS, NAME

VERSION = "notes-v1/"+sys.implementation.cache_tag
MAX_BLOCK = 32 << 20


# Only unambiguous complete statements qualify. Every other case uses the original parser.
SIMPLE = re.compile(rf'(Correction: |Confirmed: |Example: |Suppose |Maybe |")?'
                    rf'({NAME}) (imports|does not import|no longer imports) '
                    rf'({NAME}(?:\.{NAME})*)\.(\"?)',re.ASCII)
PREFIXES = {"Example: ":"fictional","Suppose ":"hypothetical","Maybe ":"uncertain",'"':"quoted"}


def parse(text):
    if len(text)<=4096:
        match = SIMPLE.fullmatch(text)
        if match:
            prefix,owner,verb,module,quote = match.groups()
            if (prefix=='"')==bool(quote):
                scope = PREFIXES.get(prefix,"asserted" if verb=="imports" else "negated")
                return Claim(scope,owner,module,match.start(2),match.end(4))
    return classify(text)


def encode(batch,compress,claims=None):
    dictionary = {}
    rows = [(key,version,dictionary.setdefault(text,len(dictionary))) for key,version,text in batch]
    if claims is None:
        entries = list(dictionary)
    else:
        entries = [(s,c.scope,c.owner,c.module,c.start,c.end) for s in dictionary for c in (claims[s],)]
    raw = json.dumps([entries,rows],ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>MAX_BLOCK:
        raise ValueError("Split the input into smaller transactions")
    body = b"z"+zlib.compress(raw,1) if compress else b"j"+raw
    return b"p"+body if claims is not None else body


def decode(block,claims=None):
    projected = block[:1]==b"p"
    if projected:
        block = block[1:]
    if block[:1]==b"z":
        reader = zlib.decompressobj()
        raw = reader.decompress(block[1:],MAX_BLOCK+1)
        if not reader.eof or reader.unused_data:
            raise ValueError("Invalid compressed frame")
    elif block[:1]==b"j":
        raw = block[1:]
    else:
        raise ValueError("Unknown encoding")
    if len(raw)>MAX_BLOCK:
        raise ValueError("Oversized frame")
    texts,rows = json.loads(raw)
    if projected:
        if claims is not None:
            for s,*fields in texts:
                claims[s] = Claim(*fields)
        texts = [item[0] for item in texts]
    return [(key,v,texts[i]) for key,v,i in rows]


class State:
    def __init__(self):
        self.rows = []
        self.ids = {}
        self.ordered = True
        self.versions = set()
        self.claims = {}
        self.heads = {}
        self.checked = {}
        self.pending = set()
        self.dismissed = {}
        self.bounds = [0]
        self.sequence = 0
        self.digest = bytes(32)

    def stage(self,batch):
        # A failed stage discards this entire in-memory generation.
        accepted = []
        for key,v,text in batch:
            require_name(key)
            if type(v) is not int or not 0<=v<2**63 or type(text) is not str:
                raise ValueError("Invalid version or body")
            if key in self.ids:
                old = self.rows[self.ids[key]]
                if old[1:3]!=(v,text):
                    raise ValueError("Conflicting note identity")
                continue
            claim = self.claims.get(text)
            if claim is None:
                claim = self.claims[text] = parse(text)
            edge = (claim.owner,claim.module)
            stamp = (edge,v)
            if stamp in self.versions:
                raise ValueError("Duplicate edge version")
            self.versions.add(stamp)
            i = self.ids[key] = len(self.rows)
            if self.rows and v<self.rows[-1][1]:
                self.ordered = False
            self.rows.append((key,v,text,claim))
            if not claim.module:
                self.pending.add(key)
            if claim.scope in DECISIONS:
                old = self.heads.get(edge)
                if old is None or self.rows[old][1]<v:
                    self.heads[edge] = i
                    self.checked.pop(edge,None)
            accepted.append((key,v,text))
        return accepted

    def dismiss(self,key,reviewer):
        require_name(reviewer)
        if key not in self.pending:
            raise ValueError("Expected pending unbound note")
        self.pending.remove(key)
        self.dismissed[key] = (reviewer,self.sequence+1)


class View(Snapshot):
    """Reuse Stream's evidence validation boundary, token cap and route semantics."""
    def __init__(self,store,state,route,stop):
        self.store = store
        self.db = store.db
        self.state = state
        self.stop = stop
        self.route = route
        self.pending = bool(state.pending)
        self.cache = {}
        self.history = None

    def _latest(self,owner,module,fetch):
        require_name(owner)
        require_name(module)
        edge = (owner,module)
        if edge in self.cache:
            return self.cache[edge]
        s = self.state
        if self.route=="reverse":
            idx = None
            for i in range(self.stop-1,-1,-1):
                _,v,_,c = s.rows[i]
                if (c.owner,c.module)==edge and c.scope in DECISIONS and (idx is None or s.rows[idx][1]<v):
                    idx = i
                if idx is not None and s.ordered:
                    break
        elif self.stop==len(s.rows):
            idx = s.heads.get(edge)
        else:
            if self.history is None:
                self.history = {}
                for i in range(self.stop):
                    _,v,_,c = s.rows[i]
                    k = (c.owner,c.module)
                    prev = self.history.get(k)
                    if c.scope in DECISIONS and (prev is None or s.rows[prev][1]<v):
                        self.history[k] = i
            idx = self.history.get(edge)
        if idx is None:
            return None
        key,v,body,c = s.rows[idx]
        proof = Evidence(key,v,c.scope,body,c.start,c.end)
        self.cache[edge] = proof
        return proof

    def lookup(self,edge):
        if self.db is None or not self.db.in_transaction:
            raise RuntimeError("Closed snapshot")
        if self.pending:
            return "review",None,"[]"
        current = self.stop==len(self.state.rows)
        if current and edge in self.state.checked:
            return self.state.checked[edge]
        proof = self._latest(*edge,None)
        if not proof:
            return "review",None,"[]"
        result = ({"asserted":"present","negated":"absent"}.get(proof.scope,"review"),
                proof.version,json.dumps([proof.text],separators=(",",":")))
        if current:
            self.state.checked[edge] = result
        return result


class Journal:
    def __init__(self,path,workspace,*,compress=False,projected=True):
        require_name(workspace)
        self.workspace = workspace
        self.compress = compress
        self.projected = projected
        self.db = sqlite3.connect(path)
        self.state = None
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                if not self.db.execute("SELECT 1 FROM sqlite_master").fetchone():
                    self.db.execute("CREATE TABLE config(workspace TEXT, version TEXT,tail INTEGER,seal BLOB)")
                    self.db.execute("INSERT INTO config VALUES(?,?,0,?)",(workspace,VERSION,bytes(32)))
                    self.db.execute("CREATE TABLE blocks(seq INTEGER PRIMARY KEY,data BLOB)")
                self._sync()
        except BaseException:
            self.db.close()
            raise

    def _sync(self):
        meta, = self.db.execute("SELECT * FROM config").fetchall()
        if meta[:2]!=(self.workspace,VERSION):
            raise ValueError("Workspace or policy mismatch")
        stamp = self.db.execute("PRAGMA data_version").fetchone()[0]
        if self.state is None or self.stamp!=stamp:
            state = State()
            blocks = self.db.execute("SELECT seq,data FROM blocks ORDER BY seq").fetchall()
            for expected,(seq,data) in enumerate(blocks,1):
                if seq!=expected:
                    raise ValueError("Journal gap")
                state.digest = sha256(state.digest+data).digest()
            if state.digest!=meta[3]:
                raise ValueError("Journal integrity mismatch")
            for seq,data in blocks:
                if data[:1]==b"d":
                    state.dismiss(*json.loads(data[1:]))
                else:
                    state.stage(decode(data,state.claims))
                state.sequence = seq
                state.bounds.append(len(state.rows))
            self.state = state
            self.stamp = stamp
        if (self.state.sequence,self.state.digest)!=meta[2:]:
            self.state = None
            raise ValueError("Journal integrity mismatch")
        return self.state

    def _commit(self,apply):
        if self.db.in_transaction:
            raise RuntimeError("Busy connection")
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                state = self._sync()
                data = apply(state)
                if data:
                    state.bounds.append(len(state.rows))
                    state.sequence += 1
                    state.digest = sha256(state.digest+data).digest()
                    self.db.execute("INSERT INTO blocks VALUES(?,?)",(state.sequence,data))
                    self.db.execute("UPDATE config SET tail=?,seal=?",(state.sequence,state.digest))
            return state.sequence
        except BaseException:
            self.state = None
            raise

    def ingest(self,records):
        def apply(state):
            batch = state.stage(records)
            return encode(batch,self.compress,state.claims if self.projected else None) if batch else None
        return self._commit(apply)

    def append(self,rows):
        return self.ingest((str(i),i,text) for i,text in rows)

    def dismiss_unbound(self,identity,reviewer):
        def apply(state):
            state.dismiss(identity,reviewer)
            return b"d"+json.dumps([identity,reviewer]).encode()
        return self._commit(apply)

    @contextmanager
    def snapshot(self,at=None,*,revision=None,route="adaptive",expected=1):
        if self.db.in_transaction:
            raise RuntimeError("Busy connection")
        view = None
        self.db.execute("BEGIN")
        try:
            state = self._sync()
            if revision is None:
                revision = state.sequence
            if type(revision) is not int or not 0<=revision<=state.sequence:
                raise ValueError("Invalid transaction cutoff")
            stop = state.bounds[revision] if at is None else at
            if type(stop) is not int or not 0<=stop<=state.bounds[revision]:
                raise ValueError("Invalid note cutoff")
            if route not in ("adaptive","reverse","index"):
                raise ValueError("Invalid lookup mode")
            if route=="adaptive":
                # Current heads are already built. For one historical lookup, avoid a full map.
                route = "index" if stop==len(state.rows) or expected>max(1,len(state.heads)//4) else "reverse"
            view = View(self,state,route,stop)
            if stop<len(state.rows) or revision!=state.sequence:
                view.pending = (any(state.ids[key]<stop for key in state.pending) or
                    any(state.ids[key]<stop and seq>revision for key,(_,seq) in state.dismissed.items()))
            yield view
        finally:
            if view is not None:
                view.db = None
            self.db.rollback()

    def materialize(self):
        """Construct the original Kernel on demand for arbitrary existing rule consumers."""
        kernel = Kernel(":memory:",self.workspace)
        try:
            with self.snapshot() as view:
                stream = Stream(kernel)
                stream.ingest((k,v,text) for k,v,text,_ in view.state.rows)
                for key,(reviewer,_) in view.state.dismissed.items():
                    stream.notes.dismiss_unbound(key,reviewer)
                kernel.verify()
                return stream
        except BaseException:
            kernel.close()
            raise

    def close(self):
        self.db.close()


def direct(view,edge):
    """Direct dictionary control over the same verified current generation."""
    if view.db is None or not view.db.in_transaction or view.stop!=len(view.state.rows):
        raise RuntimeError("Requires live current view")
    i = view.state.heads.get(edge)
    if i is None or view.pending:
        return "review",None,"[]"
    _,v,text,c = view.state.rows[i]
    action = {"asserted":"present","negated":"absent"}.get(c.scope,"review")
    return action,v,json.dumps([text],separators=(",",":"))
