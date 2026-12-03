from __future__ import annotations

from ..ag_ui.models import AgUiEvent, AgUiSession


def build_stub_review_session(session_id: str) -> AgUiSession:
    workflow_run_id = "wrk_10002" if session_id == "wrk_10002" else "wrk_10001"
    channel = "case-workspace" if workflow_run_id == "wrk_10002" else "candidate-rule-review"
    status = "streaming" if workflow_run_id == "wrk_10002" else "awaiting_reviewer"
    events = _build_case_workspace_events(session_id) if workflow_run_id == "wrk_10002" else _build_rule_review_events(session_id)
    return AgUiSession(
        session_id=session_id,
        workflow_run_id=workflow_run_id,
        channel=channel,
        transport="ag-ui-stub",
        fallback_mode="rest-snapshot",
        status=status,
        events=events,
    )


def _build_rule_review_events(session_id: str) -> list[AgUiEvent]:
    return [
        AgUiEvent(
            event_id=f"{session_id}-1",
            kind="workflow",
            status="completed",
            title="Fetch source completed",
            detail="Source document fetched and normalized into the persistent evidence store.",
            timestamp="2026-05-03T08:17:00Z",
        ),
        AgUiEvent(
            event_id=f"{session_id}-2",
            kind="agent",
            status="completed",
            title="LegalReasoningAgent extracted deltas",
            detail="Two disclosure obligations mapped into normalized rule logic with reviewer citations.",
            timestamp="2026-05-03T08:31:00Z",
        ),
        AgUiEvent(
            event_id=f"{session_id}-3",
            kind="approval",
            status="pending",
            title="Approval interrupt opened",
            detail="Reviewer can resolve this interrupt in AG-UI and fall back to REST decisions if needed.",
            timestamp="2026-05-03T08:31:30Z",
        ),
    ]


def _build_case_workspace_events(session_id: str) -> list[AgUiEvent]:
    return [
        AgUiEvent(
            event_id=f"{session_id}-1",
            kind="workflow",
            status="completed",
            title="Case facts persisted",
            detail="Submitted evidence package and booking facts are attached to the same workflow thread.",
            timestamp="2026-05-03T09:18:00Z",
        ),
        AgUiEvent(
            event_id=f"{session_id}-2",
            kind="agent",
            status="completed",
            title="Assessment recommendation streamed",
            detail="Proceed-with-conditions recommendation published with jurisdiction and evidence context.",
            timestamp="2026-05-03T09:28:00Z",
        ),
        AgUiEvent(
            event_id=f"{session_id}-3",
            kind="approval",
            status="pending",
            title="Legal review pause active",
            detail="Reviewer input resumes the same AG-UI thread, with REST snapshot fallback retained for pilot safety.",
            timestamp="2026-05-03T09:28:30Z",
        ),
    ]
