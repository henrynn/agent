from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client
from backend.app.main import app


class SchedulerOpsRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)

    def test_impact_compensation_runs_for_active_rule_without_snapshot(self) -> None:
        store = app.state.store
        repository = store._repository
        repository.save_rule_version(
            rule_version_id="rv_manual_comp_missing_001",
            candidate_rule_id=None,
            rule_code="MANUAL-COMP-001",
            version_label="v1",
            status="active",
            effective_from="2026-05-01T00:00:00Z",
            payload={
                "rule_version_id": "rv_manual_comp_missing_001",
                "rule_code": "MANUAL-COMP-001",
                "status": "active",
                "effective_from": "2026-05-01T00:00:00Z",
            },
        )

        response = self.client.post("/api/admin/scheduler/jobs/impact-compensation/run-now")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["job_type"], "impact-compensation")
        self.assertTrue(any(item["business_key"] == "rv_manual_comp_missing_001" for item in body["runs"]))

        impact = self.client.get("/api/impact/summary")
        self.assertEqual(impact.status_code, 200)
        self.assertTrue(any(item["rule_version_id"] == "rv_manual_comp_missing_001" for item in impact.json()["alert_feed"]))

    def test_ops_scan_persists_alarms_and_marks_overdue_tasks(self) -> None:
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.client.post(
            "/api/reviews/candidate-rules/cr_sfc_circulars_001/decision",
            json={"decision": "approve", "comment": "Create impact state for ops scan."},
        )
        store = app.state.store
        repository = store._repository
        impact = repository.get_impact()
        impact.remediation_items[0].due_date = "2026-05-01"
        repository.replace_remediation_tasks(impact.remediation_items)

        response = self.client.post("/api/admin/scheduler/jobs/ops-scan/run-now")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job_type"], "ops-scan")

        alarms = self.client.get("/api/admin/alarms")
        self.assertEqual(alarms.status_code, 200)
        alarms_body = alarms.json()
        self.assertTrue(any(item["scope"] == "remediation-task" for item in alarms_body))

        readiness = self.client.get("/api/admin/pilot-readiness")
        self.assertEqual(readiness.status_code, 200)
        readiness_body = readiness.json()
        self.assertTrue(any(item["scope"] == "remediation-task" for item in readiness_body["sla_alarms"]))

        remediation_alarm = next(item for item in alarms_body if item["scope"] == "remediation-task")
        audit = self.client.get(f"/api/audit/entities/ops-alarm/{remediation_alarm['alarm_id']}")
        self.assertEqual(audit.status_code, 200)
        audit_body = audit.json()
        self.assertGreaterEqual(len(audit_body["timeline"]), 1)
        self.assertTrue(any(event["event_type"] == "ops_alarm_state" for event in audit_body["timeline"]))

    def test_notification_retry_retries_failed_delivery_and_creates_reminder(self) -> None:
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.client.post(
            "/api/reviews/candidate-rules/cr_sfc_circulars_001/decision",
            json={"decision": "approve", "comment": "Create impact notifications."},
        )
        store = app.state.store
        repository = store._repository
        impact = repository.get_impact()
        current_alert_ids = {item.alert_id for item in impact.alert_feed}
        deliveries = repository.list_notification_deliveries()
        self.assertGreaterEqual(len(deliveries), 1)
        delivery = next(
            (item for item in deliveries if item.alert_id in current_alert_ids and item.channel == "email"),
            next(item for item in deliveries if item.alert_id in current_alert_ids),
        )
        delivery.channel = "email"
        delivery.attempt_count = 1
        delivery.purpose = "initial"
        delivery.reminder_round = 0
        delivery.status = "failed"
        delivery.next_attempt_at = "2026-05-01T00:00:00Z"
        delivery.error_message = "SMTP timeout"
        repository.update_notification_delivery(delivery)

        response = self.client.post("/api/admin/scheduler/jobs/notification-retry/run-now")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["job_type"], "notification-retry")
        self.assertGreaterEqual(body["completed_count"], 1)

        refreshed = repository.list_notification_deliveries()
        retried = next(item for item in refreshed if item.notification_id == delivery.notification_id)
        self.assertEqual(retried.status, "retry_pending")
        self.assertGreaterEqual(retried.attempt_count, 2)
        self.assertEqual(retried.channel, delivery.channel)
        self.assertIsNotNone(retried.next_attempt_at)
        self.assertTrue(any(item.purpose == "reminder" for item in refreshed))

        retried.status = "failed"
        retried.next_attempt_at = "2026-05-01T00:00:00Z"
        repository.update_notification_delivery(retried)

        second = self.client.post("/api/admin/scheduler/jobs/notification-retry/run-now")
        self.assertEqual(second.status_code, 200)

        final_deliveries = repository.list_notification_deliveries()
        rerouted = next(item for item in final_deliveries if item.notification_id == delivery.notification_id)
        fallback = next(item for item in final_deliveries if item.notification_id.startswith(f"{delivery.notification_id}_rt_"))
        self.assertEqual(rerouted.status, "rerouted")
        self.assertIn(fallback.channel, {"teams", "ui"})
        self.assertEqual(fallback.status, "sent")

    def test_dispatch_due_jobs_uses_scheduler_dispatcher_path(self) -> None:
        store = app.state.store
        repository = store._repository
        repository.set_scheduled_job_next_dispatch(
            job_type="ops-scan",
            next_dispatch_at="2026-05-01T00:00:00Z",
        )

        response = self.client.post("/api/admin/scheduler/dispatch-due?job_types=ops-scan")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["job_type"], "ops-scan")


if __name__ == "__main__":
    unittest.main()
