"""Shared agent-independent transactional declaration and memory interface."""
from hashlib import sha256
import json
import re
from time import time, perf_counter_ns
from uuid import uuid4

from .workspace import Cortex, parse
from .scan import manifest, plain, head, relative
from .protocol import dump, validate

DDL = (
    "CREATE TABLE IF NOT EXISTS universe(workspace TEXT, calls INTEGER, last REAL)",
    "CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, commit_id TEXT, observed REAL)",
    "CREATE TABLE IF NOT EXISTS changes(rev INTEGER,path TEXT,digest TEXT,facts TEXT, PRIMARY KEY(rev,path))",
    "CREATE TABLE IF NOT EXISTS current_files(path TEXT PRIMARY KEY,rev INTEGER,stamp TEXT)",
    "CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, data TEXT)",
    "CREATE TABLE IF NOT EXISTS approvals(key TEXT PRIMARY KEY,expires REAL)",
    "CREATE TABLE IF NOT EXISTS supports(path TEXT, name TEXT, line INTEGER, digest TEXT)",
    "CREATE INDEX IF NOT EXISTS by_module ON supports(name)",
)


def digest(value):
    return sha256(value).hexdigest()


def snapshot(db,rev):
    rows = db.execute("""SELECT c.path,c.digest,c.facts FROM changes c JOIN
      (SELECT path,max(rev) r FROM changes WHERE rev<=? GROUP BY path) x
      ON x.path=c.path AND c.rev=x.r WHERE c.digest IS NOT NULL ORDER BY c.path""",(rev,))
    return {p:(h,json.loads(f)) for p,h,f in rows}


def refresh(app,db,strict):
    start = perf_counter_ns()
    current = dict(db.execute("SELECT path,stamp FROM current_files"))
    latest = db.execute("SELECT id,commit_id FROM revisions ORDER BY id DESC LIMIT 1").fetchone()
    last,git = latest or (0,None)
    commit = head(app.root)
    files = manifest(app.root)
    edits,compiled,hashed = {},0,0
    for path,stamp in files.items():
        old = current.pop(path,None)
        if not strict and old==dump(stamp):
            continue
        body = plain(app.root/path,4_000_000)
        hashed += 1
        h = digest(body)
        before = db.execute("""SELECT c.digest FROM changes c JOIN current_files f
                            ON c.path=f.path AND c.rev=f.rev WHERE c.path=?""",(path,)).fetchone()
        if before and h==before[0]:
            db.execute("UPDATE current_files SET stamp=? WHERE path=?",(dump(stamp),path))
            continue
        try:
            facts = parse(path,body)
        except ValueError:
            raise ValueError(f"Cannot parse {path}. Fix source or exclude it. No current result") from None
        edits[path] = (h,dump(facts))
        compiled += 1
    for path in current:
        edits[path] = (None,None)
    if manifest(app.root)!=files or head(app.root)!=commit:
        raise ValueError("Files changed while indexing. Retry")
    if edits or not last or git!=commit:
        last = db.execute("INSERT INTO revisions(commit_id,observed) VALUES(?,?)",(commit,time())).lastrowid
        for p,(h,f) in edits.items():
            db.execute("INSERT INTO changes VALUES(?,?,?,?)",(last,p,h,f))
            db.execute("DELETE FROM supports WHERE path=?",(p,))
            if h:
                db.executemany("INSERT INTO supports VALUES(?,?,?,?)",
                               ((p,name,line,h) for kind,name,line in json.loads(f) if kind=="import"))
                db.execute("INSERT OR REPLACE INTO current_files VALUES(?,?,?)",(p,last,dump(files[p])))
            else:
                db.execute("DELETE FROM current_files WHERE path=?",(p,))
    db.execute("UPDATE universe SET calls=calls+1,last=?",(time(),))
    return last,dict(files=len(files),hashed=hashed,compiled=compiled,reused=len(files)-compiled,
                     elapsed_ns=perf_counter_ns()-start)


def packet(result,items,budget):
    result.update(items=[],truncated=False)
    for item in items:
        result["items"].append(item)
        if len(dump(result).encode())+32>budget:
            result["items"].pop()
            result["truncated"]=True
            break
    result["bytes"]=0
    for _ in range(4):
        result["bytes"]=len(dump(result).encode())
    if result["bytes"]>budget:
        raise ValueError("Increase budget for the status fields")
    return result


def notes(db,table,rev):
    rows = [json.loads(data) for data, in db.execute("SELECT data FROM memories ORDER BY rowid DESC")]
    rows = [r for r in rows if r["revision"]<=rev]
    replaced = {r.get("replaces") for r in rows}
    for r in rows:
        if r["id"] in replaced:
            r["status"]="superseded"
        elif any(table.get(p,(None,))[0]!=h for p,h in r["dependencies"].items()):
            r["status"]="stale"
        elif r["kind"]=="retraction":
            r["status"]="retracted"
        elif any(x["scope"]==r["scope"] and x["kind"]==r["kind"] and x["text"]!=r["text"]
                 and x["id"] not in replaced for x in rows):
            r["status"]="conflict"
    return rows


class Runtime:
    def __init__(self,workspace=".",agent="sdk",*,owner=False):
        self.app = Cortex(workspace)
        if not re.fullmatch("[a-zA-Z0-9_-]{1,40}",agent):
            raise ValueError("Invalid agent label")
        self.agent,self.owner = agent,owner

    def context(self,task,**options):
        return self.invoke("context",task=task,**options)

    def memory_read(self,**options):
        return self.invoke("memory_read",**options)

    def memory_write(self,**options):
        return self.invoke("memory_write",**options)

    def verify(self,name,**options):
        return self.invoke("verify",name=name,**options)

    def stats(self):
        return self.invoke("stats")

    def _store(self,db,args,workspace,rev,table,approve):
        fields = {k:v for k,v in args.items() if k!="budget"}
        if re.search(r"(?i)password|bearer\s|api[_-]?key|-----BEGIN|sk-[\w-]{12}|gh[pousr]_|token\s*[:=]|[A-Za-z0-9+/]{40,}",
                     dump(fields)):
            raise ValueError("Potential secret. Do not store credentials")
        deps = {relative(p):table.get(p,(None,))[0] for p in fields.pop("dependencies")}
        if fields["kind"] in ("test","observation","completed","temporary") and not deps:
            raise ValueError("This type requires source dependencies")
        if "replaces" in fields:
            original = db.execute("SELECT data FROM memories WHERE id=?",(fields["replaces"],)).fetchone()
            if not original or json.loads(original[0])["scope"]!=fields["scope"]:
                raise ValueError("Unknown or out-of-scope previous entry")
            if any(r.get("replaces")==fields["replaces"] for r in notes(db,table,rev)):
                raise ValueError("Already corrected. Inspect current state")
        record = dict(fields,workspace=workspace,agent=self.agent,revision=rev,dependencies=deps)
        key = digest(json.dumps(record,sort_keys=True).encode())
        if approve:
            db.execute("INSERT OR REPLACE INTO approvals VALUES(?,?)",(key,time()+300))
            return dict(approved=True,seconds=300,revision=rev)
        if not self.owner and not db.execute("DELETE FROM approvals WHERE key=? AND expires>?",(key,time())).rowcount:
            raise PermissionError("Owner approval required for this exact entry, agent and revision")
        identifier = key[:24]
        if db.execute("SELECT 1 FROM memories WHERE id=?",(identifier,)).fetchone():
            raise ValueError("Duplicate memory")
        if db.execute("SELECT count(*) FROM memories").fetchone()[0]>=1000:
            raise ValueError("Memory limit reached. Review local entries")
        record.update(id=identifier,created=time(),status="attributed",access="workspace")
        db.execute("INSERT INTO memories VALUES(?,?)",(identifier,dump(record)))
        return dict(id=identifier,revision=rev,status="attributed")

    def manage(self,action,**args):
        if not self.owner:
            raise PermissionError("Owner only")
        if action=="approve":
            return self._invoke("memory_write",args,True)
        with self.app._db(write=True) as db:
            self._init(db)
            if action=="forget":
                if not db.execute("DELETE FROM memories WHERE id=?",(args["id"],)).rowcount:
                    raise ValueError("Unknown memory")
                db.execute("DELETE FROM approvals")
                return {"deleted":True}
            if action=="export":
                last,_ = refresh(self.app,db,True)
                return notes(db,snapshot(db,last),last)
            raise ValueError("Unknown owner action")

    def _init(self,db):
        prior = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='supports'").fetchone()
        for sql in DDL:
            db.execute(sql)
        if not prior:
            for path,h,raw in db.execute("""SELECT c.path,c.digest,c.facts FROM changes c
                    JOIN current_files f ON c.path=f.path AND c.rev=f.rev"""):
                db.executemany("INSERT INTO supports VALUES(?,?,?,?)",
                               ((path,name,line,h) for kind,name,line in json.loads(raw) if kind=="import"))
        if not db.execute("SELECT 1 FROM universe").fetchone():
            db.execute("INSERT INTO universe VALUES(?,0,0)",(uuid4().hex,))

    def invoke(self,op,**args):
        return self._invoke(op,args,False)

    def _invoke(self,op,args,approve):
        validate(op,args)
        if "path" in args:
            relative(args["path"])
        with self.app._db(write=True) as db:
            self._init(db)
            strict = op in {"verify","sync","memory_write","memory_read","explain","changes","context"}
            last,metrics = refresh(self.app,db,strict)
            workspace,calls,observed = db.execute("SELECT * FROM universe").fetchone()
            rev = args.get("revision",last)
            if rev>last or args.get("since",0)>last:
                raise ValueError("Unknown revision")
            commit, = db.execute("SELECT commit_id FROM revisions WHERE id=?",(rev,)).fetchone()
            result = dict(revision=rev,latest=last,git=commit,
                          freshness="historical" if rev!=last else "hashed" if strict else "metadata only",
                          sync=metrics)
            if op in ("sync","stats"):
                return dict(result,workspace=workspace,calls=calls,last_sync=observed,
                            memories=db.execute("SELECT count(*) FROM memories").fetchone()[0],
                            storage=self.app.path.stat().st_size)
            if op=="verify" and rev==last:
                path=args.get("path")
                required=args["name"]
                forbidden=args.get("forbidden")
                evidence=[dict(path=p,line=line,kind="import",name=name,sha256=h)
                          for p,name,line,h in db.execute("""SELECT * FROM supports WHERE name IN (?,?)
                              ORDER BY path,line,name""",(required,forbidden)) if not path or path==p]
                yes=sum(e["name"]==required for e in evidence)
                no=sum(e["name"]==forbidden for e in evidence)
                missing=not metrics["files"] or (path and not db.execute(
                    "SELECT 1 FROM current_files WHERE path=?",(path,)).fetchone())
                result.update(scope="indexed top-level Python only",supports=yes,violations=no,
                              status="unknown" if missing else "verified" if yes and not no else "contradicted")
                return packet(result,evidence,args.get("budget",4096))
            table = snapshot(db,rev)
            if op=="memory_write":
                return self._store(db,args,workspace,rev,table,approve)
            entries = notes(db,table,rev)
            items = []
            path = args.get("path")
            if op=="changes":
                since = args.get("since",last-1)
                prior = snapshot(db,since)
                for p in sorted(table.keys()|prior.keys()):
                    a,b = prior.get(p,(None,[])),table.get(p,(None,[]))
                    if a!=b:
                        items.append(dict(path=p,change="added" if not a[0] else "deleted" if not b[0] else "modified",
                                          added=[x for x in b[1] if x not in a[1]],
                                          removed=[x for x in a[1] if x not in b[1]]))
                items.extend(r for r in entries if r["status"]!="attributed" or r["revision"]>since)
            elif op in ("memory_read","explain"):
                items = [r for r in entries if ("id" not in args or r["id"]==args["id"])
                         and args.get("query","").lower() in (r["text"]+" "+r["scope"]).lower()]
                if "id" in args and not items:
                    raise ValueError("Unknown memory at this revision")
            else:
                terms = set(re.findall(r"[\w.]+",args.get("query",args.get("task","")).lower()))
                def relevant(text):
                    return any(t in text.lower() for t in terms)
                if op in ("context","search"):
                    items.extend(r for r in entries if relevant(r["scope"]+" "+r["text"]))
                yes = no = 0
                for p,(h,facts) in table.items():
                    if path and path!=p:
                        continue
                    for kind,name,line in facts:
                        if op in ("verify","dependencies"):
                            if kind!="import" or ("name" in args and name not in (args["name"],args.get("forbidden"))):
                                continue
                            yes += name==args.get("name")
                            no += name==args.get("forbidden")
                        elif not relevant(p+" "+name):
                            continue
                        items.append(dict(path=p,line=line,kind=kind,name=name,sha256=h))
                result["scope"]="indexed top-level Python only"
                if op=="verify":
                    result.update(status="unknown" if (path and path not in table) or not table else
                                  "verified" if yes and not no else "contradicted",supports=yes,violations=no)
            return packet(result,items,args.get("budget",4096))
