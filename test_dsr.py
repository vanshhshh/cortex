import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dsr import Event, Kernel


class KernelTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "state.db"
        self.k = Kernel(self.path, "project")
        self.addCleanup(self.k.close)
        self.a = Event("a", "file", 1, "os", 100)

    def test_atomic(self):
        self.assertEqual(self.k.apply([self.a] * 2), (1, 1))
        with self.assertRaises(ValueError):
            self.k.apply([Event("b", "file", 2, None, 3), Event("a", "x", 1, None, 0)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.k.apply([Event("z", "file", 1, None, 0)])
        self.assertEqual(self.k.revision, 1)
        self.k.verify()

    def test_history(self):
        events = [self.a, Event("b", "file", 3, "sys", 0),
                  Event("c", "file", 2, "io", 1), Event("d", "file", 4, None, 2)]
        self.assertEqual(self.k.apply(events), (4, 3))
        for i, wanted in enumerate([None, "os", "sys", "sys", None]):
            for target in ["os", "io", "sys"]:
                self.assertEqual(self.k.supporters(target, i),
                                 {"file"} if target == wanted else set())
        self.k.checkpoint()
        self.k.verify()
        with self.assertRaises(ValueError):
            self.k.supporters("os", 5)

    def test_scope_and_alternative(self):
        self.k.apply([self.a, Event("b", "second", 1, "os", 2),
                      Event("c", "file", 2, "io", 3, "fictional")])
        self.assertEqual(self.k.supporters("os"), {"file", "second"})
        self.assertFalse(self.k.supporters("io"))
        self.assertEqual(self.k.supporters("io", scope="fictional"), {"file"})
        self.k.apply([Event("d", "file", 2, None, 4)])
        self.assertEqual(self.k.supporters("os"), {"second"})
        with self.assertRaises(ValueError):
            Kernel(self.path, "other")
        with self.assertRaises(ValueError):
            Event("x", "y", True, None, 0)

    def test_interrupted_writer(self):
        self.k.close()
        code = """
import sys, os
from dsr import Kernel, Event
k = Kernel(sys.argv[1], 'project')
k.apply([Event('a','file',1,'os',100)])
def interrupted():
    yield Event('b','file',2,None,101)
    os._exit(73)
k.apply(interrupted())
"""
        self.assertEqual(subprocess.run([sys.executable, "-c", code, self.path]).returncode, 73)
        k = Kernel(self.path, "project")
        self.addCleanup(k.close)
        self.assertEqual(k.revision, 1)
        self.assertEqual(k.supporters("os"), {"file"})
        k.verify()

    def test_corruption(self):
        self.k.apply([self.a])
        with self.k.db:
            self.k.db.execute("DELETE FROM heads")
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.k.verify()
        with self.k.db:
            self.k.db.execute("UPDATE events SET target='io'")
        with self.assertRaisesRegex(ValueError, "log"):
            self.k.verify()

    def test_dependency_repair(self):
        from reasoning import Reasoner, Rule, fresh
        rules = [Rule("os", "io"), Rule("io", "sys"), Rule("os", "os")]
        engine = Reasoner(rules, self.k)
        history = []
        other = Kernel(self.path, "project")
        self.addCleanup(other.close)
        for i, (source, version, target, scope) in enumerate([
            ("one", 1, "os", "asserted"), ("two", 1, "os", "asserted"),
            ("two", 3, None, "asserted"), ("two", 2, "io", "asserted"),
            ("one", 2, "io", "fictional"), ("three", 1, "io", "asserted"),
            ("three", 2, None, "asserted"), ("one", 2, None, "asserted")
        ]):
            event = Event(str(i), source, version, target, i, scope)
            history.append(event)
            other.apply([event, event])
            revision, answers, work = engine.sync()
            self.assertEqual(revision, len(history))
            self.assertEqual(answers, fresh(history, rules))
            if i in (1, 2, 3, 4):
                self.assertEqual(work, 0)
            self.assertEqual(engine.sync(), (revision, answers, 0))
            self.assertEqual(Reasoner(rules, self.k).sync()[1], answers)
