from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client
from backend.app.main import app
from backend.app.services.regulatory_fixtures import REGULATORY_FIXTURES


class SchedulerRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)

    def test_scheduler_job_catalog_exposes_default_jobs(self) -> None:
        response = self.client.get("/api/admin/scheduler/jobs")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(any(item["job_type"] == "regulatory-ingestion" for item in body))
        self.assertTrue(any(item["job_type"] == "rule-activation" for item in body))
        regulatory_job = next(item for item in body if item["job_type"] == "regulatory-ingestion")
        self.assertEqual(regulatory_job["capability_boundary"]["scope"], "runtime-supported-sources")
        self.assertEqual(regulatory_job["capability_boundary"]["supported_count"], len(REGULATORY_FIXTURES))
        self.assertGreater(regulatory_job["capability_boundary"]["unsupported_count"], 0)
        self.assertTrue(regulatory_job["capability_boundary"]["unsupported_keys"])

    def test_regulatory_scheduler_run_records_dispatch_history(self) -> None:
        response = self.client.post("/api/admin/scheduler/jobs/regulatory-ingestion/run-now?force=true")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["job_type"], "regulatory-ingestion")
        self.assertGreaterEqual(body["dispatched_count"], 1)
        self.assertGreaterEqual(len(body["runs"]), 1)
        self.assertEqual(body["capability_boundary"]["supported_count"], len(REGULATORY_FIXTURES))
        self.assertIn("not dispatched", body["capability_boundary"]["message"])

        history = self.client.get("/api/admin/scheduler/runs?job_type=regulatory-ingestion")
        self.assertEqual(history.status_code, 200)
        history_body = history.json()
        self.assertTrue(any(item["job_type"] == "regulatory-ingestion" for item in history_body))

    def test_regulatory_scheduler_only_dispatches_runtime_supported_sources(self) -> None:
        response = self.client.post("/api/admin/scheduler/jobs/regulatory-ingestion/run-now?force=true")
        self.assertEqual(response.status_code, 200)
        body = response.json()

        dispatched_keys = {item["business_key"] for item in body["runs"]}
        self.assertEqual(body["failed_count"], 0)
        self.assertTrue(dispatched_keys)
        self.assertTrue(dispatched_keys.issubset(set(REGULATORY_FIXTURES)))
        self.assertEqual(set(body["capability_boundary"]["supported_keys"]), set(REGULATORY_FIXTURES))
        self.assertTrue(set(body["capability_boundary"]["unsupported_keys"]).isdisjoint(dispatched_keys))

    def test_rule_activation_scheduler_promotes_scheduled_rule_and_writes_audit(self) -> None:
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        decision = self.client.post(
            "/api/reviews/candidate-rules/cr_sfc_circulars_001/decision",
            json={
                "decision": "schedule_activation",
                "comment": "Schedule for automatic activation.",
                "effectiveFrom": "2026-05-01T00:00:00Z",
            },
        )
        self.assertEqual(decision.status_code, 200)
        self.assertEqual(decision.json()["status"], "scheduled")

        run = self.client.post("/api/admin/scheduler/jobs/rule-activation/run-now")
        self.assertEqual(run.status_code, 200)
        run_body = run.json()
        self.assertEqual(run_body["job_type"], "rule-activation")
        self.assertGreaterEqual(run_body["completed_count"], 1)
        self.assertTrue(any(item["business_key"] == "rv_cr_sfc_circulars_001" for item in run_body["runs"]))

        audit = self.client.get("/api/audit/entities/rule-version/rv_cr_sfc_circulars_001")
        self.assertEqual(audit.status_code, 200)
        audit_body = audit.json()
        self.assertTrue(any(event["event_type"] == "rule_activation" for event in audit_body["timeline"]))


if __name__ == "__main__":
    unittest.main()