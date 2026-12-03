from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client, set_client_session
from backend.app.main import app


class Wave5RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)

    def test_admin_dashboard_exposes_pilot_controls(self) -> None:
        response = self.client.get("/api/admin/pilot-readiness")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["viewer"]["auth_mode"], "password-session")
        self.assertGreaterEqual(len(body["regional_boundaries"]), 2)
        self.assertTrue(body["retrieval_health"]["fallback_ready"])
        self.assertTrue(any(item["flag_key"] == "foundry_live_retrieval" for item in body["feature_flags"]))
        self.assertTrue(body["rollback_status"]["rollback_ready"])

    def test_fallback_drill_switches_regulatory_retrieval_to_snapshot_mode(self) -> None:
        drill = self.client.post("/api/admin/drills/fallback-search", json={"source_id": "sfc-circulars"})
        self.assertEqual(drill.status_code, 200)
        drill_body = drill.json()
        self.assertIn("rest-snapshot", drill_body["retrieval_modes"])
        self.assertEqual(drill_body["restored_mode"], "available")

        detail = self.client.get("/api/regulatory/updates/upd_sfc_circulars_001")
        self.assertEqual(detail.status_code, 200)
        self.assertTrue(any(item["mode"] == "rest-snapshot" for item in detail.json()["retrieval_traces"]))

    def test_authz_and_feature_kill_switch_protect_workflow_execution(self) -> None:
        viewer_client = TestClient(app)
        set_client_session(
            viewer_client,
            user_id="viewer.user",
            display_name="Viewer User",
            roles=["compliance-analyst"],
            jurisdictions=["HK", "SG"],
            region="apac-north",
        )
        forbidden = viewer_client.get("/api/admin/scheduler/jobs")
        self.assertEqual(forbidden.status_code, 403)

        disable = self.client.post("/api/admin/feature-flags/regulatory_update_workflow", json={"enabled": False})
        self.assertEqual(disable.status_code, 200)

        blocked = self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.assertEqual(blocked.status_code, 409)

        enable = self.client.post("/api/admin/feature-flags/regulatory_update_workflow", json={"enabled": True})
        self.assertEqual(enable.status_code, 200)


if __name__ == "__main__":
    unittest.main()
