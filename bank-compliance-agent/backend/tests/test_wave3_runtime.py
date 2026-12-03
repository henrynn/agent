from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client
from backend.app.main import app
from backend.app.workflows.proposal_assessment_af import _normalize_graph_state


class Wave3RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)

    def setUp(self) -> None:
        self.client.post("/api/workflows/proposal-assessments", json={"case_id": "CASE-CBI-20481", "force": True})
        self.client.post("/api/workflows/proposal-assessments", json={"case_id": "CASE-CBI-20482", "force": True})

    def test_case_queue_and_workspace_expose_grounded_assessment(self) -> None:
        cases = self.client.get("/api/cases")
        self.assertEqual(cases.status_code, 200)
        payload = cases.json()
        selected = next(item for item in payload if item["id"] == "CASE-CBI-20481")
        self.assertEqual(selected["missing_evidence_count"], 2)
        self.assertEqual(selected["live_session_id"], "sess_w3_case_cbi_20481")

        workspace = self.client.get("/api/cases/CASE-CBI-20481")
        self.assertEqual(workspace.status_code, 200)
        body = workspace.json()
        self.assertEqual(body["linked_assessment_id"], "asm_case_cbi_20481")
        self.assertEqual(body["live_session_id"], "sess_w3_case_cbi_20481")
        self.assertEqual(body["review_interrupt"]["status"], "pending")
        self.assertGreaterEqual(len(body["retrieval_traces"]), 3)
        self.assertEqual(body["generated_documents"][0]["draft_label"], "Draft - Not for External Distribution")

    def test_completed_case_includes_generated_drafts_without_interrupt(self) -> None:
        workspace = self.client.get("/api/cases/CASE-CBI-20482")
        self.assertEqual(workspace.status_code, 200)
        body = workspace.json()
        self.assertEqual(body["status"], "Auto Approved")
        self.assertIsNone(body["review_interrupt"])
        self.assertEqual(body["approval_summary"]["approval_mode"], "auto_approved")
        self.assertLess(body["approval_summary"]["aggregate_score"], body["approval_summary"]["manual_review_threshold"])
        self.assertEqual(len(body["generated_documents"]), 3)
        self.assertTrue(any(item["draft_label"].startswith("Final - Auto Approved") for item in body["generated_documents"]))

    def test_case_decision_resumes_same_ag_ui_thread(self) -> None:
        before = self.client.get("/api/ag-ui/sessions/sess_w3_case_cbi_20481")
        self.assertEqual(before.status_code, 200)
        self.assertEqual(before.json()["status"], "awaiting_reviewer")

        decision = self.client.post(
            "/api/cases/CASE-CBI-20481/decision",
            json={"action": "approve_with_conditions", "comment": "Legal confirmed the transition issue and cleared proceed-with-conditions."},
        )
        self.assertEqual(decision.status_code, 200)
        self.assertEqual(decision.json()["status"], "approved_with_conditions")

        workspace = self.client.get("/api/cases/CASE-CBI-20481")
        self.assertEqual(workspace.status_code, 200)
        workspace_body = workspace.json()
        self.assertEqual(workspace_body["status"], "Approved with Conditions")
        self.assertEqual(workspace_body["decision_history"][0]["decision"], "approve_with_conditions")
        self.assertEqual(workspace_body["review_interrupt"]["status"], "resolved")
        self.assertEqual(workspace_body["live_session_id"], "sess_w3_case_cbi_20481")

        session = self.client.get("/api/ag-ui/sessions/sess_w3_case_cbi_20481")
        self.assertEqual(session.status_code, 200)
        session_body = session.json()
        self.assertEqual(session_body["session_id"], "sess_w3_case_cbi_20481")
        self.assertEqual(session_body["status"], "completed")
        self.assertEqual(session_body["interrupts"][0]["status"], "resolved")

    def test_new_case_submission_creates_workspace_and_runs_assessment(self) -> None:
        created = self.client.post(
            "/api/cases",
            json={
                "client": "Atlas Horizon",
                "product": "Private Credit Note",
                "jurisdictions": ["SG", "UK"],
                "advisor": "J. Wong",
                "owner": "J. Wong",
                "booking_entity": "Singapore private bank",
                "distribution_route": "advisor-led note distribution",
                "target_launch_window": "2026-05-18",
                "proposal_summary": "Client proposes a private credit note with reviewer support across Singapore and the UK.",
                "term_sheet_attached": True,
                "investor_classification_attached": False,
                "data_transfer_map_attached": False,
                "transfer_regions": ["UK"],
            },
        )
        self.assertEqual(created.status_code, 200)
        created_body = created.json()
        self.assertTrue(created_body["case_id"].startswith("CASE-CBI-"))

        workspace = self.client.get(f"/api/cases/{created_body['case_id']}")
        self.assertEqual(workspace.status_code, 200)
        body = workspace.json()
        self.assertEqual(body["case"]["client"], "Atlas Horizon")
        self.assertEqual(body["linked_workflow_run_id"], created_body["workflow_run_id"])
        self.assertGreaterEqual(len(body["retrieval_traces"]), 2)
        self.assertGreaterEqual(len(body["compliance_metrics"]), 4)
        self.assertIsNotNone(body["approval_summary"])
        self.assertEqual(body["approval_summary"]["approval_mode"], "evidence_hold")
        self.assertEqual(body["status"], "Awaiting Evidence")
        self.assertIsNone(body["review_interrupt"])
        self.assertEqual(body["footer_actions"], [])
        self.assertIn("Investor classification evidence", " ".join(item["title"] for item in body["evidence_package"]))

    def test_normalize_graph_state_refreshes_graph_shape_but_preserves_runtime_status(self) -> None:
        normalized = _normalize_graph_state(
            {
                "graph_nodes": [
                    {
                        "node_id": "auto_finalize",
                        "label": "Finalize Recommendation",
                        "node_type": "service",
                        "executor_name": "AutoFinalizeExecutor",
                        "status": "completed",
                        "detail": "Persisted through fast path.",
                        "x": 999,
                        "y": 999,
                    }
                ],
                "graph_edges": [
                    {
                        "edge_id": "auto_to_persist",
                        "source": "auto_finalize",
                        "target": "analyst_review",
                        "label": "stale-target",
                        "edge_type": "default",
                        "status": "completed",
                    }
                ],
                "active_path": ["auto_finalize", "unknown_node"],
            }
        )

        auto_finalize = next(node for node in normalized["graph_nodes"] if node["node_id"] == "auto_finalize")
        auto_to_persist = next(edge for edge in normalized["graph_edges"] if edge["edge_id"] == "auto_to_persist")

        self.assertEqual(auto_finalize["status"], "completed")
        self.assertEqual(auto_finalize["detail"], "Persisted through fast path.")
        self.assertEqual(auto_finalize["x"], 132)
        self.assertEqual(auto_to_persist["target"], "persist_recommendation")
        self.assertEqual(auto_to_persist["status"], "completed")
        self.assertEqual(auto_to_persist["label"], "stale-target")
        self.assertEqual(normalized["active_path"], ["auto_finalize"])


if __name__ == "__main__":
    unittest.main()
