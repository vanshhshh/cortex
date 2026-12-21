import argparse
from dataclasses import asdict, is_dataclass
import json
import sqlite3
import sys
from .workspace import Cortex


def mcp_main():
    sys.argv.append("serve")
    return main()


def main():
    parser = argparse.ArgumentParser(prog="cortex", description="Local Python declaration index")
    parser.add_argument("--workspace", default=".", help="project directory (default is current directory)")
    commands = parser.add_subparsers(dest="action", required=True)
    for command, help_text in (("init","create private local state"),
                               ("sync","record edits since the last successful sync"),
                               ("stats","count indexed files, sessions and answers"),
                               ("doctor","check workspace and SQLite integrity"),
                               ("benchmark","compare indexed declarations with a new parse")):
        commands.add_parser(command, help=help_text)
    ingest = commands.add_parser("ingest", help="index all supported files in the workspace")
    ingest.add_argument("path", nargs="?", default=".")
    ask = commands.add_parser("ask", help="ask 'changes', 'find function NAME' or a model question")
    ask.add_argument("question")
    ask.add_argument("--model", help="optional local ollama/MODEL for advisory answers")
    explain = commands.add_parser("explain", help="retrieve the original evidence for an answer ID")
    explain.add_argument("answer_id")
    for name in ("discover","integrations","status"):
        commands.add_parser(name)
    server = commands.add_parser("serve")
    server.add_argument("--agent",default="local")
    for name in ("connect","disconnect"):
        item = commands.add_parser(name)
        item.add_argument("target",choices=["codex","claude","gemini"])
        item.add_argument("--workspace",default=argparse.SUPPRESS)
        item.add_argument("--scope",choices=["project"],default="project")
        item.add_argument("--dry-run",action="store_true")
        item.add_argument("--yes",action="store_true")
    mem = commands.add_parser("memory")
    mem.add_argument("operation",choices=["list","inspect","export","forget","add","approve"])
    mem.add_argument("value",nargs="?")
    mem.add_argument("--agent",default="owner")
    args = vars(parser.parse_args())
    try:
        client = Cortex(args.pop("workspace"), args.pop("model", None))
        action = args.pop("action")
        if action in {"serve","discover","integrations","status","connect","disconnect","memory","doctor"}:
            from .adapters import Adapter,TARGETS
            from .runtime import Runtime
            runtime = Runtime(client.root,args.get("agent","cli"),owner=action=="memory")
            if action=="serve":
                from .protocol import serve
                return serve(runtime)
            if action=="memory":
                op,value = args["operation"],args["value"]
                if op in ("inspect","forget","add","approve") and not value:
                    raise ValueError("Supply an ID or a JSON object")
                if op in ("add","approve"):
                    fields = json.loads(value)
                    if type(fields) is not dict:
                        raise ValueError("Expected a JSON object")
                    result = runtime.manage("approve",**fields) if op=="approve" else runtime.memory_write(**fields)
                elif op in ("forget","export"):
                    result = runtime.manage(op,id=value)
                else:
                    result = runtime.memory_read(**({"id":value} if value else {}))
            elif action in ("connect","disconnect"):
                adapter = Adapter(client,args["target"])
                plan = getattr(adapter,action)()
                print(json.dumps(plan,indent=2),file=sys.stderr)
                approve = not args["dry_run"] and (args["yes"] or
                          (sys.stdin.isatty() and input("Apply project changes? [y/N] ").lower()=="y"))
                result = getattr(adapter,action)(True) if approve else plan
            elif action in ("discover","integrations"):
                result = [Adapter(client,t).discover() for t in TARGETS]
            else:
                result = dict(legacy=client.doctor(),runtime=runtime.stats(),
                              agents=[Adapter(client,t).status() for t in TARGETS])
        else:
            result = getattr(client, action)(**args)
        print(json.dumps(asdict(result) if is_dataclass(result) else result, indent=2))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(2, f"cortex: {exc}\n")
