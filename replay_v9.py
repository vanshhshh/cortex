"""Replay from a source snapshot without the original research Git history."""
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
HASHES={
    "cortex":"4be941f36de93961e2d11b18d916a3bfb67fc68ffcd4c7f9e4f9b579b7b634f0",
    "click":"8faa045ad1a01a76bc25aac3e96c615e6367c4b9df463c178256c173ef23afb5",
    "werkzeug":"a00bc5f8cee288bcd5e1f61d454176c4e059a288240a1ff11adb6af819ad392e",
}


def main(folder,smoke):
    if not sys.flags.isolated or not __debug__:
        raise RuntimeError("Run the installed interpreter with -I and assertions enabled")
    spec=importlib.util.spec_from_file_location("v9",HERE/"validate_m9.py")
    v9=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v9)
    original=v9.fixture

    def fixture(name):
        if name=="cortex":
            body=(HERE/"cortex/workspace.py").read_bytes().replace(b"\r\n",b"\n")
        else:
            body=original(name)
        if v9.sha(body)!=HASHES[name]:
            raise ValueError("Unexpected fixture content for "+name)
        return body

    v9.fixture=fixture
    v9.run(folder,smoke)
    rows=[json.loads(line) for line in (folder/"raw.jsonl").read_bytes().splitlines()]
    for arm in ("cortex","cache"):
        group=[r for r in rows if r.get("arm")==arm]
        checks=[e["ok"] for r in group for e in r["evidence"]]
        print(arm,sum(checks),"/",len(checks),"wall ms",sum(r["ns"] for r in group)/1e6)
        assert len(checks)==(144 if smoke else 720) and all(checks)
    for r in rows:
        if "bound" in r:
            expected=["stale" if r["bound"] and b else "attributed" for b in (0,1,0,1,1,0)]
            assert r["statuses"]==expected


if __name__=="__main__":
    main(Path(sys.argv[1]),sys.argv[2:]==["smoke"])
