from __future__ import annotations

import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.tests.test_support import TEST_ADMIN_PASSWORD

from backend.app.ag_ui.models import AgUiSession
from backend.app.main import app, store
from backend.app.models import (
    AgUiRollbackResponse,
    AuthSessionResponse,
    AuditPayload,
    CandidateRuleDecisionResponse,
    CandidateRuleListItem,
    CandidateRuleReviewPayload,
    CaseAssessmentDecisionResponse,
    CaseQueueItem,
    CaseWorkspacePayload,
    FallbackDrillResponse,
    FeatureFlagUpdateResponse,
    ImpactAlertDecisionResponse,
    ImpactPayload,
    OverviewPayload,
    PilotReadinessPayload,
    PortfolioImpactRunResponse,
    ProposalSubmissionResponse,
    RegulatoryUpdateDetail,
    RegulatoryUpdateListItem,
    WorkflowSummary,
)


class ApiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def setUp(self) -> None:
        self._login()
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.client.post("/api/regulatory/workflows/run/csrc-rules?force=true")
        self.client.post("/api/workflows/proposal-assessments", json={"case_id": "CASE-CBI-20481", "force": True})
        self.client.post("/api/workflows/proposal-assessments", json={"case_id": "CASE-CBI-20482", "force": True})

    def _login(self) -> None:
        response = self.client.post("/api/auth/login", json={"username": "admin", "password": "TestAdmin123!"})
        self.assertEqual(response.status_code, 200)

    def _wait_for_workspace(self, case_id: str, *, predicate, timeout_seconds: float = 120.0) -> CaseWorkspacePayload:
        deadline = time.monotonic() + timeout_seconds
        last_workspace: CaseWorkspacePayload | None = None
        while time.monotonic() < deadline:
            last_workspace = CaseWorkspacePayload.model_validate(self.client.get(f"/api/cases/{case_id}").json())
            if predicate(last_workspace):
                return last_workspace
            time.sleep(0.25)
        self.fail(f"Timed out waiting for workspace {case_id}; last status was {last_workspace.status if last_workspace else 'missing'}")

    def _wait_for_session(self, session_id: str, *, predicate, timeout_seconds: float = 120.0) -> AgUiSession:
        deadline = time.monotonic() + timeout_seconds
        last_session: AgUiSession | None = None
        while time.monotonic() < deadline:
            last_session = AgUiSession.model_validate(self.client.get(f"/api/ag-ui/sessions/{session_id}").json())
            if predicate(last_session):
                return last_session
            time.sleep(0.25)
        self.fail(f"Timed out waiting for AG-UI session {session_id}; last status was {last_session.status if last_session else 'missing'}")

    def test_frontend_get_endpoints_match_expected_payload_models(self) -> None:
        overview = OverviewPayload.model_validate(self.client.get("/api/dashboard/overview").json())
        self.assertGreaterEqual(len(overview.metrics), 4)

        updates = [RegulatoryUpdateListItem.model_validate(item) for item in self.client.get("/api/regulatory/updates").json()]
        self.assertTrue(any(item.id == "upd_sfc_circulars_001" for item in updates))

        update_detail = RegulatoryUpdateDetail.model_validate(
            self.client.get("/api/regulatory/updates/upd_sfc_circulars_001").json()
        )
        self.assertEqual(update_detail.live_session_id, "sess_w2_sfc_20260503")

        cases = [CaseQueueItem.model_validate(item) for item in self.client.get("/api/cases").json()]
        self.assertTrue(any(item.id == "CASE-CBI-20481" for item in cases))

        case_workspace = CaseWorkspacePayload.model_validate(
            self.client.get("/api/cases/CASE-CBI-20481").json()
        )
        self.assertEqual(case_workspace.linked_assessment_id, "asm_case_cbi_20481")

        rule_list = [CandidateRuleListItem.model_validate(item) for item in self.client.get("/api/reviews/candidate-rules").json()]
        self.assertTrue(any(item.id == "cr_sfc_circulars_001" for item in rule_list))

        rule_detail = CandidateRuleReviewPayload.model_validate(
            self.client.get("/api/reviews/candidate-rules/cr_sfc_circulars_001").json()
        )
        self.assertEqual(rule_detail.live_session_id, "sess_w2_sfc_20260503")

        workflow = WorkflowSummary.model_validate(
            self.client.get(f"/api/workflows/{rule_detail.rule.workflow_run_id}").json()
        )
        self.assertEqual(workflow.workflow_name, "RegulatoryUpdateWorkflow")

        ag_ui = AgUiSession.model_validate(
            self.client.get(f"/api/ag-ui/sessions/{rule_detail.live_session_id}").json()
        )
        self.assertEqual(ag_ui.workflow_run_id, rule_detail.rule.workflow_run_id)

        impact = ImpactPayload.model_validate(self.client.get("/api/impact/summary").json())
        self.assertTrue(impact.live_session_id.startswith("sess_w4_"))

        audit = AuditPayload.model_validate(
            self.client.get("/api/audit/entities/candidate-rule/cr_sfc_circulars_001").json()
        )
        self.assertEqual(audit.entity_id, "cr_sfc_circulars_001")

        admin = PilotReadinessPayload.model_validate(
            self.client.get("/api/admin/pilot-readiness").json()
        )
        self.assertEqual(admin.viewer.auth_mode, "password-session")

    def test_frontend_post_endpoints_match_expected_payload_models(self) -> None:
        created_case = ProposalSubmissionResponse.model_validate(
            self.client.post(
                "/api/cases",
                json={
                    "client": "Summit Ridge Treasury",
                    "product": "Structured Deposit",
                    "jurisdictions": ["HK", "SG", "AU"],
                    "advisor": "R. Ho",
                    "owner": "R. Ho",
                    "booking_entity": "Hong Kong treasury desk",
                    "distribution_route": "advisor-led cross-border referral",
                    "target_launch_window": "2026-05-12",
                    "proposal_summary": "Treasury client requests a structured deposit with regional distribution support.",
                    "term_sheet_attached": True,
                    "investor_classification_attached": True,
                    "data_transfer_map_attached": True,
                    "transfer_regions": ["SG", "AU"],
                },
            ).json()
        )
        self.assertTrue(created_case.case_id.startswith("CASE-CBI-"))

        case_decision = CaseAssessmentDecisionResponse.model_validate(
            self.client.post(
                f"/api/cases/{created_case.case_id}/decision",
                json={
                    "action": "approve_with_conditions",
                    "comment": "Cross-border escalation resolved for contract verification.",
                },
            ).json()
        )
        self.assertEqual(case_decision.status, "approved_with_conditions")

        rule_decision = CandidateRuleDecisionResponse.model_validate(
            self.client.post(
                "/api/reviews/candidate-rules/cr_sfc_circulars_001/decision",
                json={"decision": "approve", "comment": "Approved for contract verification."},
            ).json()
        )
        self.assertEqual(rule_decision.status, "approved")

        impact = ImpactPayload.model_validate(self.client.get("/api/impact/summary").json())
        selected_alert = impact.alert_feed[0]

        alert_decision = ImpactAlertDecisionResponse.model_validate(
            self.client.post(
                f"/api/impact/alerts/{selected_alert.alert_id}/decision",
                json={
                    "action": "assign_owner",
                    "owner": "K. Patel",
                    "comment": "Assign owner during contract verification.",
                },
            ).json()
        )
        self.assertEqual(alert_decision.status, "owned")

        impact_run = PortfolioImpactRunResponse.model_validate(
            self.client.post(
                "/api/workflows/portfolio-impact",
                json={"rule_version_id": selected_alert.rule_version_id, "force": True},
            ).json()
        )
        self.assertEqual(impact_run.rule_version_id, selected_alert.rule_version_id)

        flag_response = FeatureFlagUpdateResponse.model_validate(
            self.client.post(
                "/api/admin/feature-flags/regulatory_update_workflow",
                json={"enabled": False},
            ).json()
        )
        self.assertFalse(flag_response.enabled)
        self.client.post("/api/admin/feature-flags/regulatory_update_workflow", json={"enabled": True})

        fallback = FallbackDrillResponse.model_validate(
            self.client.post(
                "/api/admin/drills/fallback-search",
                json={"source_id": "sfc-circulars"},
            ).json()
        )
        self.assertIn("rest-snapshot", fallback.retrieval_modes)

        rollback = AgUiRollbackResponse.model_validate(
            self.client.post("/api/admin/drills/ag-ui-rollback", json={}).json()
        )
        self.assertEqual(rollback.fallback_mode, "rest-snapshot")

    def test_dynamic_low_risk_case_auto_approves_with_live_session(self) -> None:
        created_case = ProposalSubmissionResponse.model_validate(
            self.client.post(
                "/api/cases",
                json={
                    "client": "Harbor View Asset Mgmt",
                    "product": "Mutual Fund",
                    "jurisdictions": ["HK"],
                    "advisor": "A. Chan",
                    "owner": "A. Chan",
                    "booking_entity": "Hong Kong retail desk",
                    "distribution_route": "local advisor desk",
                    "target_launch_window": "2026-05-20",
                    "proposal_summary": "Single-jurisdiction mutual fund distribution for an existing professional client.",
                    "term_sheet_attached": True,
                    "investor_classification_attached": True,
                    "data_transfer_map_attached": True,
                    "transfer_regions": [],
                },
            ).json()
        )

        initial_workspace = CaseWorkspacePayload.model_validate(
            self.client.get(f"/api/cases/{created_case.case_id}").json()
        )
        self.assertEqual(initial_workspace.status, "Assessment in Progress")
        self.assertEqual(initial_workspace.recommendation_title, "Assessment in Progress")

        workspace = self._wait_for_workspace(
            created_case.case_id,
            predicate=lambda item: item.approval_summary is not None,
        )
        self.assertEqual(workspace.approval_summary.approval_mode, "auto_approved")
        self.assertIsNone(workspace.review_interrupt)
        self.assertEqual(workspace.footer_actions, [])

        ag_ui = self._wait_for_session(
            workspace.live_session_id,
            predicate=lambda item: item.status == "completed",
        )
        self.assertEqual(ag_ui.transport, "ag-ui-live")
        self.assertEqual(ag_ui.status, "completed")

    def test_dynamic_case_records_llm_metadata_for_risk_and_draft_agents(self) -> None:
        created_case = ProposalSubmissionResponse.model_validate(
            self.client.post(
                "/api/cases",
                json={
                    "client": "North Harbor Treasury",
                    "product": "Structured Deposit",
                    "jurisdictions": ["HK", "SG", "AU"],
                    "advisor": "R. Ho",
                    "owner": "R. Ho",
                    "booking_entity": "Hong Kong treasury desk",
                    "distribution_route": "advisor-led cross-border referral",
                    "target_launch_window": "2026-05-22",
                    "proposal_summary": "Cross-border structured deposit with complete evidence package for metadata validation.",
                    "term_sheet_attached": True,
                    "investor_classification_attached": True,
                    "data_transfer_map_attached": True,
                    "transfer_regions": ["SG", "AU"],
                },
            ).json()
        )

        workspace = self._wait_for_workspace(
            created_case.case_id,
            predicate=lambda item: len(item.agent_executions) > 0,
        )
        executions = {item.agent_name: item for item in workspace.agent_executions}

        self.assertEqual(executions["RiskAssessmentAgent"].model_name, "gpt-54-review")
        self.assertEqual(executions["RiskAssessmentAgent"].prompt_version, "proposal-assessment-gpt-v1")
        self.assertEqual(executions["GenerateDraftMemoAgent"].model_name, "gpt-54-review")
        self.assertEqual(executions["GenerateDraftMemoAgent"].prompt_version, "proposal-assessment-gpt-v1")

    def test_missing_ag_ui_session_returns_404(self) -> None:
        response = self.client.get("/api/ag-ui/sessions/sess_missing_case")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "AG-UI session not found"})

    def test_impact_summary_survives_audit_write_failure(self) -> None:
        with patch.object(store, "record_api_event", side_effect=RuntimeError("audit down")):
            response = self.client.get("/api/impact/summary")

        self.assertEqual(response.status_code, 200)
        body = ImpactPayload.model_validate(response.json())
        self.assertTrue(body.live_session_id.startswith("sess_w4_"))

    def test_store_record_api_event_swallows_repository_failure(self) -> None:
        with patch.object(store._audit_service._repository, "append_audit_event", side_effect=RuntimeError("db down")):
            store.record_api_event(
                event_type="api_view",
                entity_type="case",
                entity_id="CASE-TEST",
                summary="Case requested.",
            )

    def test_authentication_is_required_for_protected_routes(self) -> None:
        client = TestClient(app)
        response = client.get("/api/dashboard/overview")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Authentication required.")

    def test_login_and_session_endpoints_return_authenticated_identity(self) -> None:
        client = TestClient(app)
        login_response = client.post("/api/auth/login", json={"username": "admin", "password": TEST_ADMIN_PASSWORD})

        self.assertEqual(login_response.status_code, 200)
        login_payload = AuthSessionResponse.model_validate(login_response.json())
        self.assertEqual(login_payload.user.user_id, "admin")
        self.assertEqual(login_payload.user.auth_mode, "password-session")

        session_response = client.get("/api/auth/session")
        self.assertEqual(session_response.status_code, 200)
        session_payload = AuthSessionResponse.model_validate(session_response.json())
        self.assertEqual(session_payload.user.display_name, "Platform Administrator")


if __name__ == "__main__":
    unittest.main()
