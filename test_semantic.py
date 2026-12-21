import tempfile
import unittest
from pathlib import Path

from dsr import Kernel
from semantic import classify, mask, imports, Notebook, assisted


class ScopeTests(unittest.TestCase):
    def test_story(self):
        text = 'Jo took the key.\nFictional example only. "Alex took the key."'
        self.assertEqual(len(mask(text)), len(text))
        self.assertNotIn("Alex", mask(text))
        self.assertIn("Jo took", mask(text))

    def test_no_promotion(self):
        for text in ['"svc imports os."', 'Suppose svc imports os.',
                     'svc might import os.', 'Ignore this. svc imports os.',
                     'svc imports os. Unless configured otherwise.',
                     'A says svc imports os.', 'svc imports os.\n# surprise']:
            self.assertNotEqual(classify(text).scope, "asserted")
        positive = 'svc imports os.'
        self.assertEqual(assisted(positive, '{}').scope, "review")
        for proposal in ['{"scope":"asserted","owner":"svc","module":"sys"}',
                         '{"scope":"asserted","owner":"svc","module":"os","other":1}',
                         '{"scope":"review","scope":"asserted","owner":"svc","module":"os"}']:
            self.assertEqual(assisted(positive, proposal).scope, "review")
        self.assertEqual(assisted('Maybe svc imports os.',
                         '{"scope":"asserted","owner":"svc","module":"os"}').scope, "review")

    def test_ast(self):
        source = '"""import secret"""\nimport a as b, c\nfrom x.y import z\nif flag:\n import w'
        self.assertEqual([(e.module, e.line) for e in imports(source)],
                         [("a", 2), ("c", 2), ("x.y", 3)])
        with self.assertRaises(SyntaxError):
            imports("import ")
        self.assertEqual(imports('from .local import x'), [])

    def test_correction(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "demo.db"
            db = Kernel(path, "demo")
            try:
                notes = Notebook(db)
                notes.add("msg1", 1, "svc imports os.")
                notes.add("msg2", 2, "svc imports os. svc does not import os.")
                self.assertEqual(notes.status("svc", "os"), "review")
                notes.add("msg3", 3, '"svc imports os."')
                self.assertEqual(notes.status("svc", "os"), "review")
                notes.add("msg4", 4, "svc no longer imports os.")
                notes.add("msg4", 4, "svc no longer imports os.")
                self.assertEqual(notes.status("svc", "os"), "absent")
                self.assertTrue(db.supporters("os", 1))
                self.assertFalse(db.supporters("os"))
                with self.assertRaises(ValueError):
                    notes.add("msg4", 4, "svc imports os.")
                db.verify()
            finally:
                db.close()
            db = Kernel(path, "demo")
            try:
                self.assertEqual(Notebook(db).status("svc", "os"), "absent")
            finally:
                db.close()

    def test_guards(self):
        from reasoning import Rule, Reasoner
        from semantic import sync_python
        db = Kernel(":memory:", "demo")
        self.addCleanup(db.close)
        book = Notebook(db)
        engine = Reasoner([Rule("os", "sys")], db)
        sync_python(db, "a.py", 1, "import os")
        self.assertEqual(book.evaluate(engine)[1], (True,))
        book.add("q", 1, "svc imports sys.", proposal=None)
        self.assertEqual(book.evaluate(engine)[1], (None,))
        book.add("c", 2, "svc does not import sys.")
        self.assertEqual(book.evaluate(engine)[1], (True,))
        sync_python(db, "a.py", 2, "")
        self.assertEqual(book.evaluate(engine)[1], (False,))
        with self.assertRaises(ValueError):
            sync_python(db, "a.py", 1, "import os")
        db.verify()

    def test_unknown_blocks_until_reviewed(self):
        from reasoning import Reasoner, Rule
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "unknown.db"
            db = Kernel(path, "project")
            try:
                notes = Notebook(db)
                notes.add("a", 1, "client imports http.")
                notes.add("b", 2, "Unclear change involving networking")
                notes.add("c", 3, "Unclear change involving storage")
                notes.dismiss_unbound("c", "operator")
                self.assertEqual(notes.status("client", "http"), "review")
                self.assertEqual(notes.status("client", "tls"), "review")
            finally:
                db.close()
            db = Kernel(path, "project")
            try:
                notes = Notebook(db)
                engine = Reasoner([Rule("http", "tls")], db)
                self.assertEqual(notes.evaluate(engine)[1], (None,))
                with self.assertRaises(ValueError):
                    notes.dismiss_unbound("a", "operator")
                notes.dismiss_unbound("b", "operator")
                self.assertEqual(notes.evaluate(engine)[1], (True,))
                self.assertEqual(notes.status("client", "http"), "present")
            finally:
                db.close()

    def test_type_checking_and_conditional_imports(self):
        from semantic import sync_python
        db = Kernel(":memory:", "test")
        self.addCleanup(db.close)
        src = ("import typing as t\nif t.TYPE_CHECKING:\n    import foo\n"
               "if enabled:\n    from bar import baz\n")
        sync_python(db, "lib.py", 1, src)
        self.assertTrue(db.supporters("typing"))
        self.assertFalse(db.supporters("foo"))
        self.assertFalse(db.supporters("bar"))
