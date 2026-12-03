from __future__ import annotations

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client
from backend.app.main import app, store


class Wave2RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)

    def setUp(self) -> None:
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.client.post("/api/regulatory/workflows/run/csrc-rules?force=true")

    def test_wave2_pipeline_exposes_live_regulatory_update(self) -> None:
        updates = self.client.get("/api/regulatory/updates")
        self.assertEqual(updates.status_code, 200)
        payload = updates.json()
        self.assertTrue(any(item["id"] == "upd_sfc_circulars_001" for item in payload))

        detail = self.client.get("/api/regulatory/updates/upd_sfc_circulars_001")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body["source_id"], "sfc-circulars")
        self.assertEqual(body["candidate_rule_ids"][0], "cr_sfc_circulars_001")
        self.assertGreaterEqual(len(body["retrieval_traces"]), 2)
        self.assertEqual(body["live_session_id"], "sess_w2_sfc_20260503")

        review = self.client.get("/api/reviews/candidate-rules/cr_sfc_circulars_001")
        self.assertEqual(review.status_code, 200)
        review_body = review.json()
        self.assertEqual(review_body["rule"]["status"], "awaiting_review")
        self.assertEqual(review_body["interrupt"]["status"], "pending")

    def test_non_english_source_persists_translation_lineage(self) -> None:
        detail = self.client.get("/api/regulatory/updates/upd_csrc_rules_001")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body["source_id"], "csrc-rules")
        self.assertEqual(len(body["translation_artifacts"]), 1)
        artifact = body["translation_artifacts"][0]
        self.assertEqual(artifact["source_language"], "zh")
        self.assertEqual(artifact["target_language"], "en")

    def test_regulatory_updates_list_survives_audit_write_failure(self) -> None:
        with patch.object(store, "record_api_event", side_effect=RuntimeError("audit down")):
            response = self.client.get("/api/regulatory/updates")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(any(item["id"] == "upd_sfc_circulars_001" for item in payload))

    def test_reviewer_decision_resolves_interrupt_and_session(self) -> None:
        before = self.client.get("/api/ag-ui/sessions/sess_w2_sfc_20260503")
        self.assertEqual(before.status_code, 200)
        self.assertEqual(before.json()["status"], "awaiting_reviewer")

        decision = self.client.post(
            "/api/reviews/candidate-rules/cr_sfc_circulars_001/decision",
            json={"decision": "approve", "comment": "Validated for rollout."},
        )
        self.assertEqual(decision.status_code, 200)
        self.assertEqual(decision.json()["status"], "approved")

        review = self.client.get("/api/reviews/candidate-rules/cr_sfc_circulars_001")
        self.assertEqual(review.status_code, 200)
        review_body = review.json()
        self.assertEqual(review_body["rule"]["status"], "approved")
        self.assertEqual(review_body["interrupt"]["status"], "resolved")
        self.assertEqual(review_body["decision_history"][0]["decision"], "approve")

        session = self.client.get("/api/ag-ui/sessions/sess_w2_sfc_20260503")
        self.assertEqual(session.status_code, 200)
        session_body = session.json()
        self.assertEqual(session_body["status"], "completed")
        self.assertEqual(session_body["interrupts"][0]["status"], "resolved")


if __name__ == "__main__":
    unittest.main()
