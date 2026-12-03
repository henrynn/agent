from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client
from backend.app.main import app


class Wave4RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)

    def setUp(self) -> None:
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.client.post(
            "/api/reviews/candidate-rules/cr_sfc_circulars_001/decision",
            json={"decision": "approve", "comment": "Approved for impact rollout validation."},
        )

    def test_impact_summary_exposes_live_alerts_and_session(self) -> None:
        summary = self.client.get("/api/impact/summary")
        self.assertEqual(summary.status_code, 200)
        body = summary.json()
        self.assertGreaterEqual(len(body["alert_feed"]), 2)
        self.assertEqual(body["alert_feed"][0]["rule_version_id"], "rv_cr_sfc_circulars_001")
        self.assertTrue(body["live_session_id"].startswith("sess_w4_"))
        self.assertGreaterEqual(len(body["retrieval_traces"]), 3)
        self.assertIn("client-disclosure", body["fast_path_domains"])

        session = self.client.get(f"/api/ag-ui/sessions/{body['live_session_id']}")
        self.assertEqual(session.status_code, 200)
        session_body = session.json()
        self.assertEqual(session_body["workflow_run_id"], body["linked_workflow_run_id"])
        self.assertEqual(session_body["status"], "completed")

    def test_candidate_rule_approval_triggers_impact_and_case_audit_linkage(self) -> None:
        summary = self.client.get("/api/impact/summary")
        self.assertEqual(summary.status_code, 200)
        body = summary.json()
        self.assertTrue(any(item["rule_version_id"] == "rv_cr_sfc_circulars_001" for item in body["alert_feed"]))

        audit = self.client.get("/api/audit/entities/case/CASE-CBI-20481")
        self.assertEqual(audit.status_code, 200)
        audit_body = audit.json()
        self.assertIn("rv_cr_sfc_circulars_001", audit_body["related_rule_versions"])

    def test_alert_action_updates_owner_status_and_audit(self) -> None:
        summary = self.client.get("/api/impact/summary")
        alert_id = summary.json()["alert_feed"][0]["alert_id"]

        decision = self.client.post(
            f"/api/impact/alerts/{alert_id}/decision",
            json={"action": "assign_owner", "owner": "K. Patel", "comment": "Assigning remediation ownership to regional controls."},
        )
        self.assertEqual(decision.status_code, 200)
        self.assertEqual(decision.json()["status"], "owned")
        self.assertEqual(decision.json()["owner"], "K. Patel")

        refreshed = self.client.get("/api/impact/summary")
        refreshed_body = refreshed.json()
        selected = next(item for item in refreshed_body["alert_feed"] if item["alert_id"] == alert_id)
        self.assertEqual(selected["status"], "owned")
        self.assertEqual(selected["owner"], "K. Patel")
        self.assertTrue(any(item["owner"] == "K. Patel" for item in refreshed_body["remediation_items"] if item["related_alert_id"] == alert_id))

        audit = self.client.get(f"/api/audit/entities/alert/{alert_id}")
        self.assertEqual(audit.status_code, 200)
        audit_body = audit.json()
        self.assertTrue(any(event["event_type"] == "impact_alert_action" for event in audit_body["timeline"]))


if __name__ == "__main__":
    unittest.main()
