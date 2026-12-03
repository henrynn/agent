from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .ag_ui.router import router as ag_ui_router
from .auth import PasswordAuthService
from .models import (
    AgUiRollbackResponse,
    AuthLoginRequest,
    AuthSessionResponse,
    CandidateRuleDecisionRequest,
    CaseAssessmentDecisionRequest,
    FallbackDrillRequest,
    FeatureFlagUpdateRequest,
    ImpactAlertDecisionRequest,
    PilotReadinessPayload,
    PortfolioImpactRunRequest,
    ProposalAssessmentRunRequest,
    ProposalSubmissionRequest,
    ScheduledJobRunSummary,
    ScheduledJobSummary,
    SchedulerDispatchResponse,
)
from .store import DemoStore


logger = logging.getLogger(__name__)


def _should_initialize_demo_runtime() -> bool:
    configured = os.getenv("BANK_COMPLIANCE_INITIALIZE_DEMO_RUNTIME")
    if configured is not None:
        return configured.strip().lower() in {"1", "true", "yes", "on"}
    return os.getenv("BANK_COMPLIANCE_DATABASE_URL") is None and os.getenv("DATABASE_URL") is None


def _cors_allowed_origins() -> list[str]:
    configured = os.getenv("BANK_COMPLIANCE_CORS_ORIGINS")
    if configured:
        origins = [item.strip() for item in configured.split(",") if item.strip()]
        if origins:
            return origins
    return ["http://127.0.0.1:5173", "http://localhost:5173"]


store = DemoStore(initialize_demo_runtime=_should_initialize_demo_runtime())
auth = PasswordAuthService()
app = FastAPI(title="BankCompliance API", version="0.1.0")
app.state.store = store
app.state.auth = auth

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(ag_ui_router)


PUBLIC_API_PATHS = {
    "/api/health",
    "/api/auth/login",
    "/api/auth/logout",
    "/api/auth/session",
}


@app.middleware("http")
async def enforce_authenticated_api_access(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)
    if request.url.path.startswith("/api") and request.url.path not in PUBLIC_API_PATHS:
        session = auth.read_session(request.cookies.get(auth.cookie_name))
        if session is None:
            return JSONResponse(status_code=401, content={"detail": "Authentication required."})
    return await call_next(request)


def get_identity(request: Request):
    session = auth.read_session(request.cookies.get(auth.cookie_name))
    if session is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return store.build_identity(
        user_id=str(session["sub"]),
        roles_header=",".join(str(role) for role in session.get("roles", [])),
        jurisdictions_header=",".join(str(code) for code in session.get("jurisdictions", [])),
        region=str(session.get("region", "apac-north")),
        auth_mode=str(session.get("auth_mode", "password-session")),
        display_name=str(session.get("display_name", session["sub"])),
    )


def _record_api_event_best_effort(*, event_type: str, entity_type: str, entity_id: str, summary: str) -> None:
    try:
        store.record_api_event(
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            summary=summary,
        )
    except Exception:
        logger.warning(
            "Failed to record API audit event for %s %s",
            entity_type,
            entity_id,
            exc_info=True,
        )


def require_roles(*allowed_roles: str):
    def dependency(identity=Depends(get_identity)):
        store.authorize(identity, set(allowed_roles))
        return identity

    return dependency


def _session_response_from_identity(identity, expires_at: str) -> AuthSessionResponse:
    return AuthSessionResponse(user=identity.to_summary(), expires_at=expires_at)


def _session_cookie_samesite() -> str:
    return "none" if auth.cookie_secure else "lax"


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login", response_model=AuthSessionResponse)
def login(request: AuthLoginRequest, response: Response):
    user = auth.authenticate(request.username, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token, expires_at = auth.create_session_token(user)
    identity = store.build_identity(
        user_id=user.user_id,
        roles_header=",".join(user.roles),
        jurisdictions_header=",".join(user.jurisdictions),
        region=user.region,
        auth_mode="password-session",
        display_name=user.display_name,
    )
    response.set_cookie(
        key=auth.cookie_name,
        value=token,
        httponly=True,
        secure=auth.cookie_secure,
        samesite=_session_cookie_samesite(),
        max_age=int(auth.session_ttl.total_seconds()),
        path="/",
    )
    return _session_response_from_identity(identity, expires_at)


@app.post("/api/auth/logout")
def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(key=auth.cookie_name, path="/", samesite=_session_cookie_samesite())
    return {"status": "signed_out"}


@app.get("/api/auth/session", response_model=AuthSessionResponse)
def get_session(request: Request):
    session = auth.read_session(request.cookies.get(auth.cookie_name))
    if session is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    identity = store.build_identity(
        user_id=str(session["sub"]),
        roles_header=",".join(str(role) for role in session.get("roles", [])),
        jurisdictions_header=",".join(str(code) for code in session.get("jurisdictions", [])),
        region=str(session.get("region", "apac-north")),
        auth_mode=str(session.get("auth_mode", "password-session")),
        display_name=str(session.get("display_name", session["sub"])),
    )
    expires_at = datetime.fromtimestamp(int(session["exp"]), tz=UTC).isoformat().replace("+00:00", "Z")
    return _session_response_from_identity(identity, expires_at)


@app.get("/api/dashboard/overview")
def get_dashboard_overview():
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="dashboard",
        entity_id="overview",
        summary="Overview dashboard snapshot requested.",
    )
    return store.get_overview()


@app.get("/api/workflows/{workflow_run_id}")
def get_workflow(workflow_run_id: str):
    try:
        _record_api_event_best_effort(
            event_type="api_view",
            entity_type="workflow",
            entity_id=workflow_run_id,
            summary=f"Workflow {workflow_run_id} requested.",
        )
        return store.get_workflow(workflow_run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workflow not found") from exc


@app.get("/api/regulatory/updates")
def list_regulatory_updates():
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="regulatory-update",
        entity_id="index",
        summary="Regulatory update queue requested.",
    )
    return store.list_regulatory_updates()


@app.get("/api/regulatory/updates/{update_id}")
def get_regulatory_update(update_id: str):
    try:
        _record_api_event_best_effort(
            event_type="api_view",
            entity_type="regulatory-update",
            entity_id=update_id,
            summary=f"Regulatory update {update_id} requested.",
        )
        return store.get_regulatory_update(update_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Regulatory update not found") from exc


@app.post("/api/regulatory/workflows/run/{source_id}")
def run_regulatory_workflow(source_id: str, force: bool = False, identity=Depends(require_roles("compliance-analyst", "administrator"))):
    try:
        result = store.run_regulatory_update_workflow(source_id=source_id, force=force)
    except StopIteration as exc:
        raise HTTPException(status_code=404, detail="Source not found in runtime registry") from exc
    store.record_api_event(
        event_type="workflow_run",
        entity_type="source",
        entity_id=source_id,
        summary=f"Regulatory update workflow triggered for {source_id}.",
    )
    return result


@app.get("/api/cases")
def list_cases():
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="case",
        entity_id="index",
        summary="Case queue requested.",
    )
    return store.list_cases()


@app.post("/api/cases")
def create_case(request: ProposalSubmissionRequest, identity=Depends(require_roles("compliance-analyst", "legal-reviewer", "administrator"))):
    return store.create_case_and_run_assessment(request.model_dump())


@app.get("/api/cases/{case_id}")
def get_case_workspace(case_id: str):
    try:
        _record_api_event_best_effort(
            event_type="api_view",
            entity_type="case",
            entity_id=case_id,
            summary=f"Case workspace {case_id} requested.",
        )
        return store.get_case_workspace(case_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Case not found") from exc


@app.post("/api/workflows/proposal-assessments")
def run_proposal_assessment(request: ProposalAssessmentRunRequest, identity=Depends(require_roles("compliance-analyst", "legal-reviewer", "administrator"))):
    try:
        result = store.run_proposal_assessment_workflow(case_id=request.case_id, force=request.force)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Case not found in assessment fixtures") from exc
    store.record_api_event(
        event_type="workflow_run",
        entity_type="case",
        entity_id=request.case_id,
        summary=f"Proposal assessment workflow triggered for {request.case_id}.",
    )
    return result


@app.post("/api/cases/{case_id}/decision")
def record_case_decision(case_id: str, request: CaseAssessmentDecisionRequest, identity=Depends(require_roles("compliance-analyst", "legal-reviewer", "administrator"))):
    try:
        return store.record_case_assessment_decision(
            case_id=case_id,
            action=request.action,
            comment=request.comment,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Case not found") from exc


@app.get("/api/reviews/candidate-rules")
def list_candidate_rules():
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="candidate-rule",
        entity_id="index",
        summary="Candidate rule review queue requested.",
    )
    return store.list_candidate_rules()


@app.get("/api/reviews/candidate-rules/{candidate_rule_id}")
def get_candidate_rule_review(candidate_rule_id: str):
    try:
        _record_api_event_best_effort(
            event_type="api_view",
            entity_type="candidate-rule",
            entity_id=candidate_rule_id,
            summary=f"Candidate rule review {candidate_rule_id} requested.",
        )
        return store.get_candidate_rule_review(candidate_rule_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Candidate rule not found") from exc


@app.post("/api/reviews/candidate-rules/{candidate_rule_id}/decision")
def record_candidate_rule_decision(candidate_rule_id: str, request: CandidateRuleDecisionRequest, identity=Depends(require_roles("compliance-analyst", "legal-reviewer", "administrator"))):
    try:
        effective_from = request.effectiveFrom.isoformat() if request.effectiveFrom else None
        return store.record_candidate_rule_decision(
            candidate_rule_id=candidate_rule_id,
            decision=request.decision,
            comment=request.comment,
            effective_from=effective_from,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Candidate rule not found") from exc


@app.get("/api/impact/summary")
def get_impact_summary():
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="impact",
        entity_id="summary",
        summary="Impact summary requested.",
    )
    return store.get_impact()


@app.post("/api/workflows/portfolio-impact")
def run_portfolio_impact(request: PortfolioImpactRunRequest, identity=Depends(require_roles("risk-manager", "operations-user", "administrator"))):
    try:
        result = store.run_portfolio_impact_workflow(
            rule_version_id=request.rule_version_id,
            force=request.force,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Rule version not found") from exc
    store.record_api_event(
        event_type="workflow_run",
        entity_type="rule-version",
        entity_id=request.rule_version_id,
        summary=f"Portfolio impact workflow triggered for {request.rule_version_id}.",
    )
    return result


@app.post("/api/impact/alerts/{alert_id}/decision")
def record_impact_alert_decision(alert_id: str, request: ImpactAlertDecisionRequest, identity=Depends(require_roles("risk-manager", "operations-user", "administrator"))):
    try:
        return store.record_impact_alert_decision(
            alert_id=alert_id,
            action=request.action,
            owner=request.owner,
            comment=request.comment,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Impact alert not found") from exc


@app.get("/api/sources")
def list_sources():
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="source",
        entity_id="registry",
        summary="Source registry requested.",
    )
    return store.list_sources()


@app.get("/api/audit/entities/{entity_type}/{entity_id}")
def get_audit_timeline(entity_type: str, entity_id: str):
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type=entity_type,
        entity_id=entity_id,
        summary=f"Audit timeline requested for {entity_type}/{entity_id}.",
    )
    return store.get_audit(entity_type=entity_type, entity_id=entity_id)


@app.get("/api/admin/pilot-readiness", response_model=PilotReadinessPayload)
def get_pilot_readiness(identity=Depends(require_roles("administrator", "compliance-analyst", "legal-reviewer", "risk-manager", "operations-user"))):
    _record_api_event_best_effort(
        event_type="api_view",
        entity_type="admin",
        entity_id="pilot-readiness",
        summary="Pilot readiness control plane requested.",
    )
    return store.get_pilot_readiness(identity)


@app.get("/api/admin/scheduler/jobs", response_model=list[ScheduledJobSummary])
def list_scheduler_jobs(identity=Depends(require_roles("administrator"))):
    return store.list_scheduler_jobs()


@app.get("/api/admin/scheduler/runs", response_model=list[ScheduledJobRunSummary])
def list_scheduler_runs(job_type: str | None = None, limit: int = 25, identity=Depends(require_roles("administrator"))):
    return store.list_scheduler_runs(job_type=job_type, limit=limit)


@app.post("/api/admin/scheduler/jobs/regulatory-ingestion/run-now", response_model=SchedulerDispatchResponse)
def run_scheduler_regulatory_ingestion(force: bool = False, identity=Depends(require_roles("administrator"))):
    return store.run_scheduler_regulatory_ingestion(force=force)


@app.post("/api/admin/scheduler/jobs/rule-activation/run-now", response_model=SchedulerDispatchResponse)
def run_scheduler_rule_activation(identity=Depends(require_roles("administrator"))):
    return store.run_scheduler_rule_activation()


@app.post("/api/admin/scheduler/jobs/impact-compensation/run-now", response_model=SchedulerDispatchResponse)
def run_scheduler_impact_compensation(identity=Depends(require_roles("administrator"))):
    return store.run_scheduler_impact_compensation()


@app.post("/api/admin/scheduler/jobs/ops-scan/run-now", response_model=SchedulerDispatchResponse)
def run_scheduler_ops_scan(identity=Depends(require_roles("administrator"))):
    return store.run_scheduler_ops_scan()


@app.post("/api/admin/scheduler/jobs/notification-retry/run-now", response_model=SchedulerDispatchResponse)
def run_scheduler_notification_retry(identity=Depends(require_roles("administrator"))):
    return store.run_scheduler_notification_retry()


@app.post("/api/admin/scheduler/dispatch-due", response_model=list[SchedulerDispatchResponse])
def dispatch_due_scheduler_jobs(job_types: str | None = None, identity=Depends(require_roles("administrator"))):
    selected_job_types = [item.strip() for item in job_types.split(",") if item.strip()] if job_types else None
    return store.dispatch_due_scheduler_jobs(job_types=selected_job_types)


@app.get("/api/admin/alarms")
def list_ops_alarms(identity=Depends(require_roles("administrator"))):
    return store.list_ops_alarms()


@app.post("/api/admin/feature-flags/{flag_key}")
def update_feature_flag(flag_key: str, request: FeatureFlagUpdateRequest, identity=Depends(require_roles("administrator"))):
    return store.update_feature_flag(identity=identity, flag_key=flag_key, enabled=request.enabled)


@app.post("/api/admin/drills/fallback-search")
def fallback_search_drill(request: FallbackDrillRequest, identity=Depends(require_roles("administrator"))):
    return store.rehearse_fallback_search(identity=identity, source_id=request.source_id)


@app.post("/api/admin/drills/ag-ui-rollback", response_model=AgUiRollbackResponse)
def ag_ui_rollback_drill(identity=Depends(require_roles("administrator"))):
    return store.rehearse_ag_ui_rollback(identity=identity)
