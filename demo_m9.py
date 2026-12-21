"""Run with an installed package. Uses only a temporary directory."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cortex import Cortex, Runtime


def demonstrate():
    with TemporaryDirectory() as temp:
        root=Path(temp)
        Cortex(root).init()
        api=root/"api.py"
        api.write_text("import json\n",encoding="utf8")
        (root/"worker.py").write_text("from json import loads\n",encoding="utf8")
        owner=Runtime(root,"owner",owner=True)
        original=owner.verify("json",forbidden="pickle")
        note=owner.memory_write(kind="decision",source="demo owner",scope="wire format",
                                text="Keep JSON for the API",dependencies=["api.py"])
        api.write_text("import pickle\n",encoding="utf8")
        reader=Runtime(root,"reader")
        current=reader.verify("json",forbidden="pickle")
        memory=reader.memory_read(id=note["id"])["items"][0]
        past=reader.verify("json",forbidden="pickle",revision=original["revision"])
        if (original["supports"],current["supports"],current["violations"],current["status"],
            memory["status"],past["status"])!=(2,1,1,"contradicted","stale","verified"):
            raise RuntimeError("Unexpected verification result")
        return {"initial_supports":original["supports"],"remaining_supports":current["supports"],
                "forbidden_imports":current["violations"],"current":current["status"],
                "decision":memory["status"],"historical":past["status"],
                "locations":[[r["path"],r["line"],r["name"]] for r in current["items"]]}


if __name__=="__main__":
    print(json.dumps(demonstrate(),indent=2))
