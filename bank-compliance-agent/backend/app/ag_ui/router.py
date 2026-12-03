from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request


router = APIRouter(prefix="/api/ag-ui", tags=["ag-ui"])


@router.get("/sessions/{session_id}")
def get_session(session_id: str, request: Request):
    try:
        return request.app.state.store.get_ag_ui_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="AG-UI session not found") from exc


@router.post("/sessions/{session_id}/resume")
def resume_session(session_id: str, request: Request):
    try:
        session = request.app.state.store.get_ag_ui_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="AG-UI session not found") from exc

    return {
        "session_id": session.session_id,
        "workflow_run_id": session.workflow_run_id,
        "status": session.status,
        "transport": session.transport,
        "fallback_mode": session.fallback_mode,
        "interrupts": session.interrupts,
    }
