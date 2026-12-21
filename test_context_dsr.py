import tempfile
import unittest
from pathlib import Path

from context_dsr import Stream
from dsr import Kernel


class ContextTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "notes.db"
        self.db = Kernel(self.path, "test")
        self.addCleanup(self.db.close)
        self.stream = Stream(self.db)
        self.edges = [("svc", "redis")]
        self.first = ("one", 1, "svc imports redis.")

    def test_batched_rollback(self):
        with self.assertRaises(ValueError):
            self.stream.ingest([self.first, self.first, ("two", 2, "svc imports os."),
                                ("one", 3, "svc imports foo.")], 2)
        self.assertEqual(self.db.revision, 1)
        self.assertEqual(self.db.db.execute("SELECT count(*) FROM evidence").fetchone(), (1,))

    def test_pinning(self):
        self.stream.ingest([self.first, ("f", 2, 'Example: svc imports redis.')])
        writer = Kernel(self.path, "test")
        self.addCleanup(writer.close)
        with self.stream.snapshot() as snap:
            Stream(writer).ingest([("new", 3, "Maybe svc imports redis.")])
            old = snap.compile(self.edges, 100, len)
            self.assertEqual(old.decisions, ("present",))
            self.assertEqual(old.evidence[0].identity, "one")
        with self.assertRaises(RuntimeError):
            snap.compile(self.edges, 100, len)
        with self.stream.snapshot() as snap:
            self.assertEqual(snap.compile(self.edges, 100, len).route, "review")
        self.stream.ingest([("n", 4, "svc no longer imports redis.")])
        with self.stream.snapshot() as snap:
            self.assertEqual(snap.compile(self.edges, 100, len).decisions, ("absent",))

    def test_exact_budget(self):
        self.stream.ingest([self.first, ("second", 2, "svc imports os.")])
        edges = self.edges + [("svc", "os")]
        with self.stream.snapshot() as snap:
            full = snap.compile(edges, 100, len, fresh=True)
            self.assertEqual(full.route, "reader")
            self.assertEqual(snap.compile(edges, full.tokens, len).route, "reuse")
            short = snap.compile(edges, full.tokens - 1, len)
            self.assertEqual((short.route, short.evidence, short.payload), ("over_budget", (), ""))
            self.assertEqual(snap.compile([("svc", "missing")], 100, len).route, "fetch")

    def test_missing_review_and_tamper(self):
        self.stream.notes.add(*self.first)
        with self.stream.snapshot() as snap:
            self.assertEqual(snap.compile(self.edges, 100, len).route, "fetch")
        self.stream.ingest([self.first, ("unknown", 2, "unclear")])
        with self.stream.snapshot() as snap:
            self.assertEqual(snap.compile(self.edges, 100, len).route, "review")
        self.stream.notes.dismiss_unbound("unknown", "tester")
        with self.db.db:
            self.db.db.execute("UPDATE evidence SET body='wrong'")
        with self.stream.snapshot() as snap, self.assertRaises(ValueError):
            snap.compile(self.edges, 100, len)

    def test_restore_without_retaining(self):
        from context_policy import check_rule
        from reasoning import Rule
        self.stream.notes.add(*self.first)
        self.stream.ingest([("two", 2, "svc does not import os.")])
        with self.stream.snapshot() as snap:
            rule = Rule("redis", "os")
            self.assertIsNone(check_rule(snap, "svc", rule, 128, len).allowed)
            with self.assertRaises(ValueError):
                check_rule(snap, "svc", rule, 128, len, fetch=lambda i, v: "wrong version")
            verified = check_rule(snap, "svc", rule, 128, len,
                                  fetch=lambda i, v: self.first[2] if (i, v) == ("one", 1) else None)
            self.assertTrue(verified.allowed)
            self.assertIsNone(check_rule(snap, "svc", rule, 128, len).allowed)

    def test_reader_isolation(self):
        from context_policy import interpret
        calls = []

        def reader(payload):
            calls.append(payload)
            return {"answer": "absent", "usage": 7}

        self.stream.ingest([self.first])
        with self.stream.snapshot() as snap:
            ctx, reply = interpret(snap, self.edges, 128, len, reader)
            self.assertEqual(reply["usage"], 7)
            self.assertEqual(ctx.decisions, ("present",))
            self.assertIsNone(interpret(snap, self.edges, 1, len, reader)[1])
        self.stream.ingest([("two", 2, "Maybe svc imports redis.")])
        with self.stream.snapshot() as snap:
            self.assertIsNone(interpret(snap, self.edges, 128, len, reader)[1])
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.db.revision, 1)
