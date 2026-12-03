from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class WorkflowEvent(BaseModel):
    event_type: str
    workflow_run_id: str
    stage: str
    status: Literal["queued", "running", "completed", "failed", "paused"]
    message: str


class AgentEvent(BaseModel):
    event_type: Literal["agent_output"]
    workflow_run_id: str
    agent_name: str
    summary: str
    confidence: float | None = None


class ApprovalInterruptEvent(BaseModel):
    event_type: Literal["approval_interrupt"]
    workflow_run_id: str
    queue: str
    subject_id: str
    message: str
