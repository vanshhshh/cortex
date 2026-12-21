"""Small stdio-only MCP server. One bounded request at a time per connection."""
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
LIMIT = 65536
KINDS = ("decision requirement convention preference limitation observation suggestion hypothesis "
         "temporary fictional task completed test regression correction retraction unknown").split()
TEXT = dict(type="string",minLength=1,maxLength=512)
FIELDS = dict(task=TEXT, query=TEXT, name=TEXT, forbidden=TEXT, path=TEXT, source=TEXT, scope=TEXT,
              text=TEXT, id=TEXT, replaces=TEXT, kind=dict(type="string",enum=KINDS),
              dependencies=dict(type="array",items=TEXT,maxItems=24),
              revision=dict(type="integer",minimum=1,maximum=2**31-1),
              since=dict(type="integer",minimum=0,maximum=2**31-1),
              budget=dict(type="integer",minimum=512,maximum=16384))
# Exclamation marks denote required keys.
OPS = {
    "context": ("Find Python facts and project notes for a task.", "!task path revision"),
    "search": ("Find declarations or project notes by substring.", "!query path revision"),
    "changes": ("File and symbol changes since a revision.", "since"),
    "dependencies": ("Direct absolute imports, optionally filtered.", "name path revision"),
    "memory_read": ("Read attributed notes, including invalidations.", "id query revision"),
    "memory_write": ("Append one owner-preapproved note.", "!text !kind !scope !source !dependencies replaces"),
    "verify": ("Check required import and optional forbidden import.", "!name forbidden path revision"),
    "explain": ("Retrieve an attributed note and its dependencies.", "!id revision"),
    "sync": ("Refresh Python declarations.", ""),
    "stats": ("Local workspace counters.", ""),
}


def dump(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)


def schema(op):
    names = OPS[op][1].split()
    return dict(type="object",additionalProperties=False,
                properties={k.lstrip("!"):FIELDS[k.lstrip("!")] for k in names+["budget"]},
                required=[k[1:] for k in names if k.startswith("!")])


def tools():
    return [dict(name="cortex_"+op,description=d,inputSchema=schema(op))
            for op,(d,_) in OPS.items()]


def check(v,s):
    if s["type"]=="string":
        return (type(v) is str and 0<len(v)<=512 and v.strip() and v.isprintable()
                and v in s.get("enum",[v]))
    if s["type"]=="integer":
        return type(v) is int and s["minimum"]<=v<=s["maximum"]
    return type(v) is list and len(v)<=s["maxItems"] and all(check(i,s["items"]) for i in v)


def validate(op,args):
    if op not in OPS or type(args) is not dict:
        raise ValueError("Unknown operation or invalid arguments")
    spec = schema(op)
    if not set(spec["required"])<=args.keys() or not args.keys()<=spec["properties"].keys():
        raise ValueError("Check required and unexpected arguments")
    if not all(check(v,FIELDS[k]) for k,v in args.items()):
        raise ValueError("Invalid field type, characters or limits")


def serve(runtime):
    lock = threading.RLock()
    pending = {}
    state = 0

    def send(i,result=None,code=None,msg="Invalid request"):
        obj = dict(jsonrpc="2.0",id=i)
        if code is None:
            obj["result"] = result
        else:
            obj["error"] = dict(code=code,message=msg)
        with lock:
            sys.stdout.buffer.write((dump(obj)+"\n").encode())
            sys.stdout.buffer.flush()

    def call(i,op,args):
        try:
            with lock:
                if pending[i]:
                    return
            result = runtime.invoke(op,**args)
            response = dict(content=[dict(type="text",text=dump(result))],structuredContent=result)
        except Exception as exc:
            message = str(exc) if type(exc) in (ValueError,PermissionError) else "Workspace unavailable. Run cortex doctor"
            response = dict(content=[dict(type="text",text=message[:300])],isError=True)
        finally:
            with lock:
                cancelled = pending.pop(i)
        if not cancelled:
            send(i,response)

    with ThreadPoolExecutor(max_workers=1) as worker:
        while True:
            line = sys.stdin.buffer.readline(LIMIT+1)
            if not line:
                break
            if len(line)>LIMIT:
                send(None,code=-32600,msg="Frame too large")
                break
            try:
                r = json.loads(line.decode())
                dump(r).encode()
            except (ValueError, RecursionError, OverflowError):
                send(None,code=-32700,msg="Parse error")
                continue
            if (type(r) is not dict or r.get("jsonrpc")!="2.0" or type(r.get("method")) is not str
                or ("id" in r and type(r["id"]) not in (int,str))):
                send(None,code=-32600)
                continue
            m,p,i = r["method"],r.get("params",{}),r.get("id")
            if i is None:
                if m=="notifications/initialized" and state==1:
                    state=2
                if m=="notifications/cancelled" and isinstance(p,dict):
                    key = p.get("requestId")
                    with lock:
                        if type(key) in (int,str) and key in pending:
                            pending[key]=True
                continue
            if not isinstance(p,dict):
                send(i,code=-32602)
            elif m=="ping":
                send(i,{})
            elif m=="initialize" and not state:
                version = p.get("protocolVersion")
                if not (isinstance(version,str) and isinstance(p.get("clientInfo"),dict)
                        and isinstance(p.get("capabilities"),dict)):
                    send(i,code=-32602)
                    continue
                state=1
                send(i,dict(protocolVersion=version if version in VERSIONS else VERSIONS[0],
                            capabilities={"tools":{}},serverInfo=dict(name="cortex",version="0.2.0")))
            elif state!=2:
                send(i,code=-32600,msg="Initialize first")
            elif m=="tools/list":
                send(i,dict(tools=tools()))
            elif m=="tools/call":
                name,args = p.get("name"),p.get("arguments",{})
                if type(name) is not str or not name.startswith("cortex_") or name[7:] not in OPS or type(args) is not dict:
                    send(i,code=-32602)
                    continue
                with lock:
                    if i in pending or len(pending)>=16:
                        send(i,code=-32600,msg="Duplicate or busy")
                    else:
                        pending[i]=False
                        worker.submit(call,i,name[7:],args)
            else:
                send(i,code=-32601,msg="Method not found")
