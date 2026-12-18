import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

@unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL and SQLAlchemy required")
class IdempotencyTests(unittest.TestCase):
    def test_repeat(self):
        from services.execution_plane.tool_gateway.idempotency import execute_once
        row = SimpleNamespace(status="INTENT", result=None, updated_at=None)
        effects = []
        with patch("services.execution_plane.tool_gateway.idempotency.record_intent", return_value=row):
            def effect(_):
                effects.append(1)
                return {"ok": True}
            for _ in range(10):
                self.assertEqual(execute_once(None,"t","op","w","tool",{},effect), {"ok":True})
        self.assertEqual(effects, [1])
