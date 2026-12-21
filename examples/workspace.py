"""Run this after installing the package. Everything happens in a disposable project."""
from pathlib import Path
from tempfile import TemporaryDirectory

from cortex import Cortex, Runtime


def main():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        api = root / "api.py"
        api.write_text("import json\n\ndef encode(): pass\n", encoding="utf8")
        (root / "worker.py").write_text("from json import loads\n", encoding="utf8")
        Cortex(root).init()
        owner = Runtime(root, "demo", owner=True)
        sync = owner.invoke("sync")
        print("01  Workspace initialized")
        print("    Indexed files", sync["sync"]["files"])
        fact = owner.context("encode")["items"][0]
        print(f"02  {fact['name']} at {fact['path']}:{fact['line']}")
        result = owner.verify("json", forbidden="pickle")
        print("    JSON without pickle", result["status"])
        note = owner.memory_write(text="Keep JSON for the API", source="demo owner",
                                  kind="decision", scope="format", dependencies=["api.py"])
        print("03  Decision saved against api.py")
        api.write_text("import pickle\n\ndef encode(): pass\n", encoding="utf8")
        print("    Changed api.py to import pickle")
        reader = Runtime(root, "reviewer")
        current = reader.verify("json", forbidden="pickle")
        print("04  Current rule", current["status"])
        print("    Remaining JSON supports", current["supports"])
        memory = reader.memory_read(id=note["id"])["items"][0]
        print("05  Decision", memory["status"])
        prior = reader.verify("json", forbidden="pickle", revision=result["revision"])
        print("    Original rule", prior["status"])
        assert (result["supports"], current["status"], memory["status"], prior["status"]) == (
            2, "contradicted", "stale", "verified")


if __name__ == "__main__":
    main()
