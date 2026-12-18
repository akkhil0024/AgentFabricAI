import os
import unittest
from types import SimpleNamespace

@unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL and SQLAlchemy required")
class LedgerTests(unittest.TestCase):
    def test_lifecycle(self):
        from services.execution_plane.ledger.service import record_outcome, digest
        row = SimpleNamespace(status="INTENT", result=None, updated_at=None)
        record_outcome(row, "SUCCEEDED", {"ok":True})
        self.assertEqual(row.status, "SUCCEEDED")
        self.assertEqual(digest({"b":2,"a":1}), digest({"a":1,"b":2}))
        with self.assertRaises(ValueError):
            record_outcome(row, "FAILED")
