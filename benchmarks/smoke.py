"""Exercise both existing query paths on synthetic input. No performance scoring."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from cortex import Cortex, Runtime


def main():
    path = Path(__file__).resolve().parents[1] / "validate_m9.py"
    spec = importlib.util.spec_from_file_location("v9", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with TemporaryDirectory() as d:
        root = Path(d)
        Cortex(root).init()
        runtime = Runtime(root)
        cache = module.Cache(root)
        for content, revision, status in [
            ("import json", None, "verified"),
            ("import pickle", None, "contradicted"),
            ("import pickle", 1, "verified"),
        ]:
            (root / "fixture.py").write_text(content, encoding="utf8")
            args = {"revision": revision} if revision else {}
            real = runtime.verify("json", forbidden="pickle", **args)
            ref = cache.check("json", "pickle", None, revision)
            for key in ("revision", "status", "supports", "violations", "items"):
                if real[key] != ref[key]:
                    raise AssertionError(key)
            if real["status"] != status:
                raise AssertionError(status)
            print(real["revision"], status)


if __name__ == "__main__":
    main()
