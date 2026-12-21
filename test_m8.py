from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from cortex import Cortex, Reply
from extract_m8 import render


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.app = Cortex(self.root)
        self.file = self.root / "login.py"
        self.file.write_text("import redis\nclass Auth:\n async def login(self): pass\nraise Exception()")

    def test_compiler(self):
        self.assertEqual(render(), Path("cortex/_compiler.py").read_text(encoding="utf8"))

    def test_history(self):
        self.assertEqual(self.app.ingest()["compiled"],1)
        old = self.app.ask("find method Auth.login")
        self.assertEqual(old.answer,"login.py:3")
        self.assertEqual(self.app.ask("find import redis").answer,"login.py:1")
        self.assertEqual(self.app.sync()["reused"],1)
        self.assertEqual(self.app.ask("changes").evidence,[])
        self.file.unlink()
        self.app.sync()
        self.assertEqual(self.app.ask("changes").answer,"deleted login.py")
        self.assertFalse(self.app.ask("find method Auth.login").evidence)
        self.assertEqual(Cortex(self.root).explain(old.id),old)

    def test_atomic(self):
        self.app.ingest()
        self.file.write_text("class Other: pass")
        bad = self.root/"z.py"
        bad.write_bytes(b"\xff")
        with self.assertRaisesRegex(ValueError,"z.py"):
            self.app.sync()
        self.assertEqual(self.app.stats()["sessions"],1)
        self.assertTrue(self.app.ask("find class Auth").evidence)
        bad.unlink()
        with self.assertRaisesRegex(ValueError,"sync"):
            self.app.benchmark()

    def test_provider(self):
        calls = []
        def reader(q,e):
            calls.append(q)
            e.clear()
            return Reply("advice")
        app = Cortex(self.root,provider=reader)
        app.ingest()
        self.assertEqual(app.ask("find class Auth").usage["calls"],0)
        self.assertEqual(app.ask("unrelated").route,"review")
        r = app.ask("How does login work?")
        self.assertTrue(r.evidence)
        self.assertIsNone(r.usage["output_tokens"])
        self.assertEqual(calls,[r.question])
        with self.assertRaisesRegex(ValueError,"model"):
            self.app.ask("why")

    def test_boundaries(self):
        (self.root/".hidden.py").write_text("bad syntax")
        with self.assertRaisesRegex(ValueError,"init"):
            self.app.sync()
        self.app.init()
        with self.assertRaisesRegex(ValueError,"ingest"):
            self.app.ask("changes")
        with self.assertRaises(ValueError):
            self.app.ingest("..")
        with self.assertRaises(ValueError):
            self.app.explain("missing")
        self.app.ingest()
        self.assertEqual(self.app.doctor()["files"],1)
        self.assertTrue(self.app.benchmark()["matches"])

    def test_links(self):
        other = self.root/"link.py"
        try:
            other.symlink_to(self.file)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertEqual(self.app.ingest()["files"],1)
