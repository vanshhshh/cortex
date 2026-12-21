"""Independent V9 checks against a clean installed wheel. No model or source execution."""
import ast
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as wall, process_time_ns as cpu

import cortex
from cortex import Cortex, Runtime

PROJECTS = {
    "cortex":("7f2a6a2","cortex/workspace.py"),
    "click":("b765b12c7c90d90e16d165180bfc2fa693c24299","src/click/core.py"),
    "werkzeug":("5123559c11c3a4d068d8b7bd700b631f50263e3b","src/werkzeug/local.py")
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fixture(project):
    rev,file = PROJECTS[project]
    cmd=["git"]+([] if project=="cortex" else [f"--git-dir=data/{project}M5.git"])
    return subprocess.check_output(cmd+["show",rev+":"+file])


def sequence(project,seed):
    rng=random.Random(seed)
    files={f"unit{i}.py":f"# source {rng.getrandbits(32)}\n".encode() for i in range(12)}
    names=list(files)
    rng.shuffle(names)
    x,y,z=names[:3]
    files["library.py"]=fixture(project)
    files[x]+=b"import v9_required as first\n"
    files[y]+=b"from v9_required import value\n"
    files[z]+=b"def f():\n    import v9_forbidden\n"
    before=files.copy()
    yield files.copy(),x
    yield files.copy(),x
    del files[x]
    yield files.copy(),x
    files[z]+=b"import v9_forbidden\n"
    yield files.copy(),x
    files["moved.py"]=files.pop(y)
    yield files.copy(),x
    files["moved.py"]=b"# removed\n"
    yield files.copy(),x
    for i,name in enumerate(names):
        files[name]=b"# batch\n"+(b"import v9_required\n" if i%2 else b"import v9_forbidden\n")
    yield files.copy(),x
    yield before,x


def edit(root,files):
    for p in root.glob("*.py"):
        if p.name not in files:
            p.unlink()
    for p,data in files.items():
        file=root/p
        if not file.exists() or file.read_bytes()!=data:
            file.write_bytes(data)


def oracle(files,required,forbidden,path):
    items=[]
    for p,body in files.items():
        if path and p!=path:
            continue
        for node in ast.parse(body.decode("utf-8-sig")).body:
            modules=[]
            if isinstance(node,ast.Import):
                modules=[a.name for a in node.names]
            if isinstance(node,ast.ImportFrom) and not node.level and node.module!="__future__":
                modules=[node.module]
            for name in modules:
                if name in (required,forbidden):
                    items.append((p,node.lineno,name,sha(body)))
    yes=sum(n==required for _,_,n,_ in items)
    no=sum(n==forbidden for _,_,n,_ in items)
    status="unknown" if path and path not in files else "verified" if yes and not no else "contradicted"
    return [status,yes,no,sorted(items)]


class Cache:
    """Persistent, hash-keyed AST imports and complete revision maps."""
    def __init__(self,root):
        self.root=root
        self.file=root/"cache.sqlite"
        with sqlite3.connect(self.file) as db:
            db.execute("CREATE TABLE IF NOT EXISTS cache(h TEXT PRIMARY KEY, payload TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS versions(i INTEGER PRIMARY KEY, body TEXT)")
        db.close()

    def check(self,required,forbidden,path,revision):
        db=sqlite3.connect(self.file)
        parses=0
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                current={}
                for p in sorted(self.root.glob("*.py")):
                    body=p.read_bytes()
                    h=sha(body)
                    current[p.name]=h
                    if not db.execute("SELECT 1 FROM cache WHERE h=?",(h,)).fetchone():
                        tree=ast.parse(body.decode("utf-8-sig"))
                        facts=[(a.name,n.lineno) for n in tree.body if type(n)==ast.Import for a in n.names]
                        facts.extend((n.module,n.lineno) for n in tree.body if type(n)==ast.ImportFrom
                                     and n.level==0 and n.module!="__future__")
                        parses+=1
                        db.execute("INSERT INTO cache VALUES(?,?)",(h,json.dumps(facts)))
                previous=db.execute("SELECT i,body FROM versions ORDER BY i DESC LIMIT 1").fetchone()
                raw=json.dumps(current)
                if not previous or previous[1]!=raw:
                    last=db.execute("INSERT INTO versions(body) VALUES(?)",(raw,)).lastrowid
                else:
                    last=previous[0]
                if revision:
                    current=json.loads(db.execute("SELECT body FROM versions WHERE i=?",(revision,)).fetchone()[0])
                items=[]
                for p,h in current.items():
                    if path and p!=path:
                        continue
                    facts=json.loads(db.execute("SELECT payload FROM cache WHERE h=?",(h,)).fetchone()[0])
                    items.extend(dict(path=p,line=line,name=n,sha256=h,kind="import") for n,line in facts
                                 if n==required or n==forbidden)
                yes=sum(r["name"]==required for r in items)
                no=sum(r["name"]==forbidden for r in items)
                status="verified" if yes>0 and no==0 else "contradicted"
                if path and path not in current:
                    status="unknown"
                return dict(revision=revision or last,latest=last,status=status,supports=yes,violations=no,
                            items=items,truncated=False,sync=dict(compiled=parses))
        finally:
            db.close()


def queries(x,source):
    real=next(n for n in ast.parse(source).body if isinstance(n,ast.Import))
    required,forbidden="v9_required","v9_forbidden"
    return [(required,forbidden,None,None),(required,forbidden,x,None),
            (required,required,None,None),(real.names[0].name,forbidden,"library.py",None),
            (required,forbidden,None,1),(required,forbidden,None,None)]


def trial(project,seed,arm):
    with TemporaryDirectory() as d:
        root=Path(d)
        ns=processor=parses=nbytes=0
        evidence=[]
        snapshots=[]
        def timed(fn):
            nonlocal ns,processor
            t,c=wall(),cpu()
            try:
                return fn()
            finally:
                ns+=wall()-t
                processor+=cpu()-c
        for step,(files,x) in enumerate(sequence(project,seed)):
            edit(root,files)
            if not snapshots or files!=snapshots[-1]:
                snapshots.append(files)
            if arm=="cortex":
                if step==0:
                    timed(lambda:Cortex(root).init())
                engine=timed(lambda:Runtime(root))
                def check(a,b,p,r):
                    extra={}
                    if p:
                        extra["path"]=p
                    if r:
                        extra["revision"]=r
                    return engine.verify(a,forbidden=b,budget=16384,**extra)
            else:
                engine=timed(lambda:Cache(root))
                check=engine.check
            if step==4:
                bad=root/"broken.py"
                bad.write_bytes(b"def (")
                try:
                    timed(lambda:check("v9_required","v9_forbidden",None,None))
                except (SyntaxError,ValueError):
                    pass
                else:
                    raise AssertionError("Published an answer during parse failure")
                bad.unlink()
            for a,b,path,rev in queries(x,files["library.py"]):
                out=timed(lambda:check(a,b,path,rev))
                gold=oracle(snapshots[rev-1] if rev else files,a,b,path)
                actual=[out["status"],out["supports"],out["violations"],
                        sorted((e["path"],e["line"],e["name"],e["sha256"]) for e in out["items"])]
                ok=(gold==actual and not out["truncated"] and out["latest"]==len(snapshots)
                    and out["revision"]==(rev or len(snapshots)))
                evidence.append(dict(step=step,query=[a,b,path,rev],ok=ok,
                                     expected=gold,actual=actual,revision=out["revision"],latest=out["latest"]))
                parses+=out["sync"]["compiled"]
                nbytes+=len(json.dumps(out,separators=(",",":")).encode())
        size=sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and p.suffix!=".py")
        return dict(project=project,seed=seed,arm=arm,ns=ns,cpu_ns=processor,parses=parses,
                    bytes=nbytes,storage=size,evidence=evidence,syntax_rejected=True)


def ablate(seed,bound):
    t,c=wall(),cpu()
    with TemporaryDirectory() as d:
        root=Path(d)
        Cortex(root).init()
        dep=f"dep{seed}.py"
        file=root/dep
        file.write_text("import json")
        owner=Runtime(root,"fixture",owner=True)
        fields=dict(kind="decision",text="Use JSON",source="fixture",scope="format",
                    dependencies=[dep,"optional.py"] if bound else [])
        note=owner.memory_write(**fields)
        statuses=[]
        for body,extra in [("import json",False),("import csv",False),("import json",False),
                           (None,False),("import json",True),("import json",False)]:
            if body is None:
                file.unlink()
            else:
                file.write_text(body)
            if extra:
                (root/"optional.py").write_text("")
            else:
                (root/"optional.py").unlink(missing_ok=True)
            statuses.append(Runtime(root,"reader").memory_read(id=note["id"])["items"][0]["status"])
        owner.memory_write(**dict(fields,text="Another decision"))
        assert all(n["status"]=="conflict" for n in owner.memory_read()["items"])
        replacement=owner.memory_write(**dict(fields,text="Use CSV",kind="correction",replaces=note["id"]))
        assert owner.memory_read(id=note["id"])["items"][0]["status"]=="superseded"
        owner.memory_write(**dict(fields,text="Withdraw",kind="retraction",replaces=replacement["id"]))
        assert owner.memory_read()["items"][0]["status"]=="retracted"
        owner.manage("approve",**fields)
        try:
            Runtime(root,"different").memory_write(**fields)
        except PermissionError:
            pass
        else:
            raise AssertionError("Unexpected approval")
        return dict(seed=seed,bound=bound,statuses=statuses,ns=wall()-t,cpu_ns=cpu()-c)


def run(folder,smoke):
    if not __debug__ or not Path(cortex.__file__).is_relative_to(Path(sys.prefix)) or sys.prefix==sys.base_prefix:
        raise RuntimeError("Use a clean venv with python -I")
    folder.mkdir()
    t,c=wall(),cpu()
    seeds=[63301] if smoke else list(range(63311,63316))
    def log(row):
        with (folder/"raw.jsonl").open("a") as f:
            print(json.dumps(row,separators=(",",":")),file=f)
    for seed in seeds:
        rng=random.Random(seed)
        for project in PROJECTS:
            for arm in rng.sample(["cortex","cache"],2):
                log(trial(project,seed,arm))
        for bound in rng.sample([True,False],2):
            log(ablate(seed,bound))
    result=dict(script=sha(Path(__file__).read_bytes()),python=sys.version,
                fixtures={p:sha(fixture(p)) for p in PROJECTS},seeds=seeds,wall_ns=wall()-t,cpu_ns=cpu()-c,
                modules={p.name:sha(p.read_bytes()) for p in Path(cortex.__file__).parent.glob("*.py")})
    (folder/"manifest.json").write_text(json.dumps(result,indent=2),encoding="utf8")


if __name__=="__main__":
    run(Path(sys.argv[1]),sys.argv[2:] == ["smoke"])
