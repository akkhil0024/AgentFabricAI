import unittest
from types import SimpleNamespace
from services.execution_plane.durable_execution.identity import scoped_id, grant

class DurableIdentityTests(unittest.TestCase):
    def test_owner_and_tenant_isolation(self):
        self.assertNotEqual(scoped_id("a", "b", "x"), scoped_id("b", "a", "x"))
        self.assertNotEqual(scoped_id("a", "b", "x"), scoped_id("a", "c", "x"))
        self.assertEqual(scoped_id("a", "b", "x"), scoped_id("a", "b", "x"))
    def test_grant_does_not_copy_token(self):
        p = SimpleNamespace(user_id="u", tenant_id="t", scopes={"execute"}, agents={"a"},
                            expires_at=100, token="secret")
        self.assertNotIn("token", grant(p))
