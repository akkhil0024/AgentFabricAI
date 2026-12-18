"""Opt-in integration tests; run ONLY with disposable seeded test services."""
import os
import unittest
from uuid import uuid4

@unittest.skipUnless(os.getenv("SPRINT3_LIVE_TESTS") == "1", "requires disposable services")
class LiveTests(unittest.TestCase):
    def setUp(self):
        import httpx
        self.http = httpx.Client(base_url=os.environ["SPRINT3_TEST_API"], timeout=45)
        self.user = {"Authorization": "Bearer " + os.environ["SPRINT3_REQUESTER_TOKEN"]}
        self.approver = {"Authorization": "Bearer " + os.environ["SPRINT3_APPROVER_TOKEN"]}
        self.other = {"Authorization": "Bearer " + os.environ["SPRINT3_OTHER_TENANT_TOKEN"]}

    def tearDown(self):
        self.http.close()

    def test_missing_token(self):
        r = self.http.post("/runtime/workflows", json={"message": "test"})
        self.assertEqual(r.status_code, 401)

    def test_approval_and_tenant_isolation(self):
        path = "/runtime/approval-workflows"
        r = self.http.post(path, headers=self.user)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(r.json()["status"], "WAITING_FOR_APPROVAL")
        url = path + "/" + r.json()["workflow_id"]
        self.assertEqual(self.http.get(url, headers=self.other).status_code, 404)
        self.assertEqual(self.http.post(url+"/approve", headers=self.user).status_code, 403)
        result = self.http.post(url+"/approve", headers=self.approver)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["status"], "COMPLETED")
        self.assertEqual(self.http.post(url+"/approve", headers=self.approver).status_code, 409)

    def test_rejected_operation(self):
        path = "/runtime/approval-workflows"
        r = self.http.post(path, headers=self.user)
        self.assertEqual(r.status_code, 202, r.text)
        url = path + "/" + r.json()["workflow_id"]
        r = self.http.post(url+"/reject", headers=self.approver)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["status"], "REJECTED")
        self.assertIsNone(r.json()["result"])

    def test_pii_masking(self):
        from shared.security.guards import sanitize
        self.assertNotIn("customer@example.com", sanitize("Email: customer@example.com"))

    def test_rls_transaction_isolation(self):
        # Must connect as the non-superuser runtime role.
        from shared.database import SessionLocal
        from sqlalchemy import text
        from services.execution_plane.approvals.service import set_tenant
        wid = str(uuid4())
        with SessionLocal.begin() as db:
            set_tenant(db, "rls-test-a")
            db.execute(text("""INSERT INTO workflow_approvals
                (workflow_id,tenant_id,requested_by,state,arguments,arguments_hash,identity,expires_at)
                VALUES (:id,'rls-test-a','test','WAITING_FOR_APPROVAL','{}','test','{}',now())"""), {"id":wid})
        try:
            with SessionLocal.begin() as db:
                set_tenant(db, "rls-test-b")
                self.assertEqual(db.execute(text("SELECT count(*) FROM workflow_approvals WHERE workflow_id=:id"), {"id":wid}).scalar_one(), 0)
            with SessionLocal.begin() as db:
                set_tenant(db, "rls-test-a")
                self.assertEqual(db.execute(text("SELECT count(*) FROM workflow_approvals WHERE workflow_id=:id"), {"id":wid}).scalar_one(), 1)
        finally:
            with SessionLocal.begin() as db:
                set_tenant(db, "rls-test-a")
                db.execute(text("DELETE FROM workflow_approvals WHERE workflow_id=:id"), {"id":wid})
