from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from ..models import AssessmentInterruptSummary, WorkflowInterruptSummary


class AgUiEvent(BaseModel):
    event_id: str
    kind: Literal["workflow", "agent", "approval"]
    status: str
    title: str
    detail: str
    timestamp: str
    event_ref: str | None = None


class AgUiSession(BaseModel):
    session_id: str
    workflow_run_id: str
    channel: str
    transport: Literal["ag-ui-stub", "ag-ui-live"]
    fallback_mode: Literal["rest-snapshot"]
    status: Literal["streaming", "awaiting_reviewer", "completed", "interrupted"]
    events: list[AgUiEvent]
    interrupts: list[WorkflowInterruptSummary | AssessmentInterruptSummary] = Field(default_factory=list)
