import tempfile
import unittest
from pathlib import Path

from dsr import Kernel
from git_dsr import Git, Repository


class GitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "state.db"
        self.kernel = Kernel(self.path, "dev")
        self.addCleanup(self.kernel.close)
        self.repo = Repository(self.kernel)
        self.a, self.b, self.c = ("a"*40, "b"*40, "c"*40)
        self.sources = {self.a: "import os\nclass Api:\n    def run(self): pass",
                        self.b: "from pathlib import Path\nasync def run(): pass",
                        self.c: "import ("}

    def load(self, ids):
        return {i: self.sources[i] for i in ids}

    def test_rename_delete_reopen(self):
        self.repo.apply(self.a, {"a.py": self.a}, self.load)
        self.repo.apply(self.b, {"b.py": self.a}, self.load)
        self.assertFalse(self.repo.apply(self.b, {"b.py": self.a}, self.load))
        self.assertEqual(len(self.kernel.supporters("os")), 1)
        self.repo.apply(self.c, {}, self.load)
        self.assertFalse(self.kernel.supporters("os"))
        self.kernel.close()
        db = Kernel(self.path, "dev")
        self.addCleanup(db.close)
        repo = Repository(db)
        self.assertEqual(repo.view(self.c), {})
        self.assertEqual(repo.file(self.a, "a.py"), repo.file(self.b, "b.py"))
        self.assertIsNone(repo.file(self.b, "a.py"))
        self.assertEqual(repo.evidence(self.b, "b.py", "method", "Api.run")["lines"], [3])
        db.verify()

    def test_atomic_invalid_tree(self):
        self.repo.apply(self.a, {}, self.load)
        self.assertEqual(self.repo.view(self.a), {})
        with self.assertRaises(SyntaxError):
            self.repo.apply(self.b, {"a.py": self.a, "z.py": self.c}, self.load)
        self.assertEqual(self.kernel.revision, 0)
        with self.assertRaises(LookupError):
            self.repo.view(self.b)
        self.repo.apply(self.b, {"a.py": self.b}, self.load)
        self.assertEqual(self.repo.evidence(self.b, "a.py", "function", "run")["lines"], [2])

    def test_no_revision_arguments(self):
        with self.assertRaises(ValueError):
            Git(".").tree("--help")

    def test_unchanged_support_new_line(self):
        self.sources[self.b] = "# move\n" + self.sources[self.a]
        self.repo.apply(self.a, {"a.py": self.a}, self.load)
        revision = self.kernel.revision
        self.repo.apply(self.b, {"a.py": self.b}, self.load)
        self.assertEqual(self.kernel.revision, revision)
        self.assertEqual(self.repo.evidence(self.a, "a.py", "import", "os")["lines"], [1])
        self.assertEqual(self.repo.evidence(self.b, "a.py", "import", "os")["lines"], [2])
        self.repo.apply(self.c, {}, self.load)
        self.assertFalse(self.kernel.supporters("os"))
