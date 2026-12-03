import asyncio
import os
import threading
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from agent_framework import Executor, WorkflowBuilder, handler
from agent_framework._workflows._checkpoint import FileCheckpointStorage
from agent_framework._workflows._events import WorkflowEvent
from agent_framework._workflows._request_info_mixin import response_handler
from agent_framework._workflows._workflow_context import WorkflowContext
from pydantic import BaseModel

from ..ag_ui.models import AgUiEvent, AgUiSession
from ..agents.proposal_assessment import (
    DocumentGenerationAgent,
    EvidenceSufficiencyAgent,
    PolicyConflictAgent,
    RecommendationAggregatorAgent,
    RiskAssessmentAgent,
)
from ..foundry_iq import FoundryIqGateway
from ..models import (
    AgentExecutionSummary,
    ApprovalPolicySummary,
    AssessmentContext,
    AssessmentFinding,
    AssessmentInterruptSummary,
    AssessmentReviewRequest,
    AssessmentReviewerDecision,
    CaseEvidenceSummary,
    CaseQueueItem,
    CaseWorkspacePayload,
    ComplianceMetricScore,
    DecisionHistoryEntry,
    DetailSection,
    EvidenceItem,
    GeneratedArtifactSummary,
    JurisdictionApplicability,
    LabeledBulletGroup,
    PolicyConflictResult,
    RecommendationPackage,
    RetrievalTraceSummary,
    RiskAssessmentResult,
    WorkflowGraphEdge,
    WorkflowGraphNode,
    WorkflowStep,
    WorkflowSummary,
)
from ..repositories import PersistenceRepository
from ..services import JurisdictionResolver, LocalObjectStorage, PolicyOverlayEvaluator


STATE_KEY = "proposal_state"


class AutoFinalizeCommand(BaseModel):
    comment: str


class PersistRecommendationCommand(BaseModel):
    action: str
    comment: str


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _offset(timestamp: str, minutes: int) -> str:
    return (_parse_timestamp(timestamp) + timedelta(minutes=minutes)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run_sync(awaitable):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(awaitable)

    result: dict[str, Any] = {}
    error: dict[str, BaseException] = {}

    def runner() -> None:
        try:
            result["value"] = asyncio.run(awaitable)
        except BaseException as exc:
            error["value"] = exc

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join()

    if "value" in error:
        raise error["value"]

    return result.get("value")


def _build_graph() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    nodes = [
        {
            "node_id": "load_case_facts",
            "label": "Load Case Facts",
            "node_type": "service",
            "executor_name": "LoadCaseFactsExecutor",
            "status": "idle",
            "detail": "Validate intake and persist evidence.",
            "x": 360,
            "y": 36,
        },
        {
            "node_id": "resolve_jurisdictions",
            "label": "Resolve Jurisdictions",
            "node_type": "service",
            "executor_name": "ResolveJurisdictionsExecutor",
            "status": "idle",
            "detail": "Resolve booking, review, and archive jurisdictions.",
            "x": 360,
            "y": 146,
        },
        {
            "node_id": "assessment_router",
            "label": "Assessment Router",
            "node_type": "service",
            "executor_name": "AssessmentRouterExecutor",
            "status": "idle",
            "detail": "Fan out normalized assessment context to specialists.",
            "x": 360,
            "y": 252,
        },
        {
            "node_id": "policy_conflict_agent",
            "label": "Policy Conflict Agent",
            "node_type": "agent",
            "executor_name": "PolicyConflictExecutor",
            "status": "idle",
            "detail": "Compare overlays and stricter-rule precedence.",
            "x": 80,
            "y": 382,
        },
        {
            "node_id": "evidence_sufficiency_agent",
            "label": "Evidence Sufficiency Agent",
            "node_type": "agent",
            "executor_name": "EvidenceSufficiencyExecutor",
            "status": "idle",
            "detail": "Identify missing or stale evidence.",
            "x": 360,
            "y": 382,
        },
        {
            "node_id": "risk_assessment_agent",
            "label": "Risk Assessment Agent",
            "node_type": "agent",
            "executor_name": "RiskAssessmentExecutor",
            "status": "idle",
            "detail": "Assess cross-border proposal risk.",
            "x": 640,
            "y": 382,
        },
        {
            "node_id": "recommendation_aggregator",
            "label": "Recommendation Aggregator",
            "node_type": "agent",
            "executor_name": "RecommendationAggregatorExecutor",
            "status": "idle",
            "detail": "Merge specialist outputs into one recommendation.",
            "x": 360,
            "y": 532,
        },
        {
            "node_id": "generate_draft_memo",
            "label": "Generate Draft Memo",
            "node_type": "agent",
            "executor_name": "GenerateDraftMemoExecutor",
            "status": "idle",
            "detail": "Produce memo, checklist, and advisor summary.",
            "x": 360,
            "y": 654,
        },
        {
            "node_id": "approval_policy_gate",
            "label": "Approval Policy Gate",
            "node_type": "service",
            "executor_name": "ApprovalGateExecutor",
            "status": "idle",
            "detail": "Deterministic approval routing.",
            "x": 360,
            "y": 776,
        },
        {
            "node_id": "auto_finalize",
            "label": "Finalize Recommendation",
            "node_type": "service",
            "executor_name": "AutoFinalizeExecutor",
            "status": "idle",
            "detail": "Auto-approved path persists final recommendation.",
            "x": 132,
            "y": 926,
        },
        {
            "node_id": "review_gateway",
            "label": "Review Gateway",
            "node_type": "gateway",
            "executor_name": "ReviewGatewayExecutor",
            "status": "idle",
            "detail": "Prepare reviewer-facing approval request.",
            "x": 510,
            "y": 926,
        },
        {
            "node_id": "analyst_review",
            "label": "Analyst Review",
            "node_type": "approval",
            "executor_name": "human-reviewer",
            "status": "idle",
            "detail": "Human review required before workflow can continue.",
            "x": 510,
            "y": 1044,
        },
        {
            "node_id": "persist_recommendation",
            "label": "Persist Recommendation",
            "node_type": "service",
            "executor_name": "PersistRecommendationExecutor",
            "status": "idle",
            "detail": "Refresh read models, workspace, and audit trail.",
            "x": 360,
            "y": 1182,
        },
    ]
    edges = [
        {"edge_id": "facts_to_jurisdictions", "source": "load_case_facts", "target": "resolve_jurisdictions", "label": None, "edge_type": "default", "status": "idle"},
        {"edge_id": "jurisdictions_to_router", "source": "resolve_jurisdictions", "target": "assessment_router", "label": None, "edge_type": "default", "status": "idle"},
        {"edge_id": "router_to_policy_conflict", "source": "assessment_router", "target": "policy_conflict_agent", "label": None, "edge_type": "fan_out", "status": "idle"},
        {"edge_id": "router_to_evidence", "source": "assessment_router", "target": "evidence_sufficiency_agent", "label": None, "edge_type": "fan_out", "status": "idle"},
        {"edge_id": "router_to_risk", "source": "assessment_router", "target": "risk_assessment_agent", "label": None, "edge_type": "fan_out", "status": "idle"},
        {"edge_id": "policy_to_aggregator", "source": "policy_conflict_agent", "target": "recommendation_aggregator", "label": None, "edge_type": "fan_in", "status": "idle"},
        {"edge_id": "evidence_to_aggregator", "source": "evidence_sufficiency_agent", "target": "recommendation_aggregator", "label": None, "edge_type": "fan_in", "status": "idle"},
        {"edge_id": "risk_to_aggregator", "source": "risk_assessment_agent", "target": "recommendation_aggregator", "label": None, "edge_type": "fan_in", "status": "idle"},
        {"edge_id": "aggregator_to_memo", "source": "recommendation_aggregator", "target": "generate_draft_memo", "label": None, "edge_type": "default", "status": "idle"},
        {"edge_id": "memo_to_gate", "source": "generate_draft_memo", "target": "approval_policy_gate", "label": None, "edge_type": "default", "status": "idle"},
        {"edge_id": "gate_to_auto", "source": "approval_policy_gate", "target": "auto_finalize", "label": "auto-approved", "edge_type": "branch", "status": "idle"},
        {"edge_id": "gate_to_review", "source": "approval_policy_gate", "target": "review_gateway", "label": "manual review", "edge_type": "branch", "status": "idle"},
        {"edge_id": "review_to_analyst", "source": "review_gateway", "target": "analyst_review", "label": "human review", "edge_type": "branch", "status": "idle"},
        {"edge_id": "auto_to_persist", "source": "auto_finalize", "target": "persist_recommendation", "label": None, "edge_type": "default", "status": "idle"},
        {"edge_id": "analyst_to_persist", "source": "analyst_review", "target": "persist_recommendation", "label": "resume", "edge_type": "resume", "status": "idle"},
    ]
    return nodes, edges


def _normalize_graph_state(state: dict[str, Any]) -> dict[str, Any]:
    default_nodes, default_edges = _build_graph()
    existing_nodes = {node.get("node_id"): node for node in state.get("graph_nodes", []) if node.get("node_id")}
    existing_edges = {edge.get("edge_id"): edge for edge in state.get("graph_edges", []) if edge.get("edge_id")}

    normalized_nodes: list[dict[str, Any]] = []
    for node in default_nodes:
        current = existing_nodes.get(node["node_id"], {})
        normalized_node = dict(node)
        if "status" in current:
            normalized_node["status"] = current["status"]
        if "detail" in current:
            normalized_node["detail"] = current["detail"]
        normalized_nodes.append(normalized_node)

    normalized_edges: list[dict[str, Any]] = []
    for edge in default_edges:
        current = existing_edges.get(edge["edge_id"], {})
        normalized_edge = dict(edge)
        if "status" in current:
            normalized_edge["status"] = current["status"]
        if current.get("label") is not None:
            normalized_edge["label"] = current["label"]
        normalized_edges.append(normalized_edge)

    normalized_state = dict(state)
    normalized_state["graph_nodes"] = normalized_nodes
    normalized_state["graph_edges"] = normalized_edges
    normalized_state["active_path"] = [
        node_id for node_id in normalized_state.get("active_path", []) if node_id in {node["node_id"] for node in normalized_nodes}
    ]
    normalized_state.setdefault("timeline_events", [])
    normalized_state.setdefault("agent_executions", [])
    return normalized_state


def _load_state(ctx: WorkflowContext[Any, Any]) -> dict[str, Any]:
    state = deepcopy(ctx.get_state(STATE_KEY, {}))
    if not state:
        nodes, edges = _build_graph()
        state = {"graph_nodes": nodes, "graph_edges": edges, "active_path": [], "timeline_events": [], "agent_executions": []}
    return _normalize_graph_state(state)


def _save_state(ctx: WorkflowContext[Any, Any], state: dict[str, Any]) -> None:
    ctx.set_state(STATE_KEY, state)


def _set_node_status(state: dict[str, Any], node_id: str, status: str, detail: str | None = None) -> None:
    for node in state["graph_nodes"]:
        if node["node_id"] == node_id:
            node["status"] = status
            if detail is not None:
                node["detail"] = detail
            break
    if status in {"completed", "running", "paused", "pending"} and node_id not in state["active_path"]:
        state["active_path"].append(node_id)


def _set_edge_status(state: dict[str, Any], edge_id: str, status: str, label: str | None = None) -> None:
    for edge in state["graph_edges"]:
        if edge["edge_id"] == edge_id:
            edge["status"] = status
            if label is not None:
                edge["label"] = label
            break


def _append_event(state: dict[str, Any], *, event_id: str, kind: str, status: str, title: str, detail: str, timestamp: str, event_ref: str | None = None) -> None:
    state["timeline_events"].append(
        {
            "event_id": event_id,
            "kind": kind,
            "status": status,
            "title": title,
            "detail": detail,
            "timestamp": timestamp,
            "event_ref": event_ref,
        }
    )


def _upsert_agent_execution(state: dict[str, Any], payload: dict[str, Any]) -> None:
    existing = next((item for item in state["agent_executions"] if item["agent_name"] == payload["agent_name"]), None)
    if existing is None:
        state["agent_executions"].append(payload)
    else:
        existing.update(payload)


class LoadCaseFactsExecutor(Executor):
    def __init__(self, runtime: "ProposalAssessmentAfRuntime") -> None:
        super().__init__(id="load_case_facts_executor")
        self._runtime = runtime

    @handler
    async def start(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        fixture = deepcopy(message["fixture"])
        case_id = str(fixture["case_id"])
        assessment_id = str(fixture["assessment_id"])
        workflow_run_id = str(fixture["workflow_run_id"])
        session_id = str(fixture["session_id"])
        submitted_at = str(fixture["submitted_at"])
        self._runtime._repository.save_case_record(
            CaseQueueItem(
                id=case_id,
                client=str(fixture["client"]),
                product=str(fixture["product"]),
                jurisdictions=[str(item) for item in fixture["jurisdictions"]],
                risk_score=0,
                stage="Intake Received",
                sla=str(fixture["sla"]),
                owner=str(fixture["owner"]),
                recommendation="Assessment in progress",
                assessment_id=assessment_id,
                missing_evidence_count=0,
                escalation_level="pending",
                live_session_id=session_id,
            )
        )
        traces = self._runtime._build_traces(workflow_run_id, assessment_id, case_id, fixture)
        evidence_package = self._runtime._persist_case_evidence(case_id, fixture)
        grounded_citations = self._runtime._build_citations(traces, fixture)

        state = _load_state(ctx)
        state.update(
            {
                "case_id": case_id,
                "assessment_id": assessment_id,
                "workflow_run_id": workflow_run_id,
                "session_id": session_id,
                "submitted_at": submitted_at,
                "ended_at": None,
                "fixture": fixture,
                "traces": traces,
                "evidence_package": [item.model_dump() for item in evidence_package],
                "grounded_citations": [item.model_dump() for item in grounded_citations],
                "workflow_status": "running",
                "current_stage": "load_case_facts",
                "percent_complete": 8,
            }
        )
        _set_node_status(state, "load_case_facts", "completed")
        _set_edge_status(state, "facts_to_jurisdictions", "completed")
        _append_event(
            state,
            event_id=f"{session_id}-1",
            kind="workflow",
            status="completed",
            title="Case intake validated",
            detail="Advisor submission, case evidence, and retrieval traces were prepared for the workflow run.",
            timestamp=_offset(submitted_at, 2),
            event_ref=case_id,
        )
        _save_state(ctx, state)
        await ctx.send_message({"fixture": fixture})


class ResolveJurisdictionsExecutor(Executor):
    def __init__(self, resolver: JurisdictionResolver, evaluator: PolicyOverlayEvaluator) -> None:
        super().__init__(id="resolve_jurisdictions_executor")
        self._resolver = resolver
        self._evaluator = evaluator

    @handler
    async def resolve(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        fixture = message["fixture"]
        jurisdictions = self._resolver.resolve(fixture)
        overlay_eval = self._evaluator.evaluate(fixture, jurisdictions)
        state = _load_state(ctx)
        state["jurisdictions"] = jurisdictions
        state["overlay_eval"] = overlay_eval
        state["assessment_context"] = AssessmentContext(
            case_id=state["case_id"],
            assessment_id=state["assessment_id"],
            workflow_run_id=state["workflow_run_id"],
            session_id=state["session_id"],
            submitted_at=state["submitted_at"],
            client=str(fixture["client"]),
            product=str(fixture["product"]),
            jurisdictions=[str(item) for item in fixture["jurisdictions"]],
            policy_checks=list(overlay_eval["policy_checks"]),
            required_evidence_ids=[str(item["evidence_id"]) for item in fixture["required_evidence"]],
            retrieval_trace_ids=[str(trace["trace_id"]) for trace in state["traces"]],
        ).model_dump()
        state["current_stage"] = "resolve_jurisdictions"
        state["percent_complete"] = 18
        _set_node_status(state, "resolve_jurisdictions", "completed")
        _set_edge_status(state, "jurisdictions_to_router", "completed")
        _append_event(
            state,
            event_id=f"{state['session_id']}-2",
            kind="workflow",
            status="completed",
            title="Jurisdiction resolution completed",
            detail="Booking, distribution, and archive jurisdictions were resolved with precedence ordering.",
            timestamp=_offset(state["submitted_at"], 5),
            event_ref=state["case_id"],
        )
        _save_state(ctx, state)
        await ctx.send_message({"fixture": fixture})


class AssessmentRouterExecutor(Executor):
    def __init__(self) -> None:
        super().__init__(id="assessment_router_executor")

    @handler
    async def route(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        state = _load_state(ctx)
        state["current_stage"] = "assessment_router"
        state["percent_complete"] = 24
        _set_node_status(state, "assessment_router", "completed")
        _set_edge_status(state, "router_to_policy_conflict", "completed")
        _set_edge_status(state, "router_to_evidence", "completed")
        _set_edge_status(state, "router_to_risk", "completed")
        _append_event(
            state,
            event_id=f"{state['session_id']}-3",
            kind="workflow",
            status="completed",
            title="Assessment router fanned out specialist work",
            detail="Policy conflict, evidence sufficiency, and risk assessment were dispatched in parallel.",
            timestamp=_offset(state["submitted_at"], 7),
            event_ref=state["assessment_id"],
        )
        _save_state(ctx, state)
        await ctx.send_message(message)


class PolicyConflictExecutor(Executor):
    def __init__(self, policy_conflict_agent: PolicyConflictAgent) -> None:
        super().__init__(id="policy_conflict_executor")
        self._policy_conflict_agent = policy_conflict_agent

    @handler
    async def evaluate(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        del message
        state = _load_state(ctx)
        result = PolicyConflictResult.model_validate(
            self._policy_conflict_agent.analyze(
                state["fixture"],
                state["overlay_eval"],
                state["traces"],
            )
        )
        state.setdefault("specialist_results", {})["policy_conflict"] = result.model_dump()
        state["current_stage"] = "specialist_fan_out"
        state["percent_complete"] = 38
        _set_node_status(state, "policy_conflict_agent", "completed")
        _set_edge_status(state, "policy_to_aggregator", "completed")
        _upsert_agent_execution(
            state,
            {
                "agent_name": "PolicyConflictAgent",
                "status": "completed",
                "started_at": _offset(state["submitted_at"], 8),
                "ended_at": _offset(state["submitted_at"], 10),
                "confidence_score": 0.82,
                "model_name": self._policy_conflict_agent.model_name,
                "prompt_version": self._policy_conflict_agent.prompt_version,
                "input_refs": [state["assessment_id"], state["traces"][0]["trace_id"]],
                "output_ref": state["assessment_id"],
            },
        )
        _save_state(ctx, state)
        await ctx.send_message({"kind": "policy_conflict", "payload": result.model_dump()})


class EvidenceSufficiencyExecutor(Executor):
    def __init__(self, evidence_sufficiency_agent: EvidenceSufficiencyAgent) -> None:
        super().__init__(id="evidence_sufficiency_executor")
        self._evidence_sufficiency_agent = evidence_sufficiency_agent

    @handler
    async def evaluate(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        del message
        state = _load_state(ctx)
        result = {
            "kind": "evidence_sufficiency",
            "payload": self._evidence_sufficiency_agent.analyze(state["fixture"]),
        }
        state.setdefault("specialist_results", {})["evidence_sufficiency"] = result["payload"]
        _set_node_status(state, "evidence_sufficiency_agent", "completed")
        _set_edge_status(state, "evidence_to_aggregator", "completed")
        _upsert_agent_execution(
            state,
            {
                "agent_name": "EvidenceSufficiencyAgent",
                "status": "completed",
                "started_at": _offset(state["submitted_at"], 8),
                "ended_at": _offset(state["submitted_at"], 10),
                "confidence_score": 0.86,
                "model_name": self._evidence_sufficiency_agent.model_name,
                "prompt_version": self._evidence_sufficiency_agent.prompt_version,
                "input_refs": [state["assessment_id"]],
                "output_ref": state["assessment_id"],
            },
        )
        _save_state(ctx, state)
        await ctx.send_message(result)


class RiskAssessmentExecutor(Executor):
    def __init__(self, risk_agent: RiskAssessmentAgent) -> None:
        super().__init__(id="risk_assessment_executor")
        self._risk_agent = risk_agent

    @handler
    async def evaluate(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        del message
        state = _load_state(ctx)
        fixture = state["fixture"]
        overlay_eval = state["overlay_eval"]
        risk = self._risk_agent.analyze(fixture, overlay_eval["precedence_summary"])
        approval_summary = risk["approval_summary"]
        metrics = [item.model_dump() if isinstance(item, ComplianceMetricScore) else item for item in risk["compliance_metrics"]]
        result = RiskAssessmentResult(
            risk_score=int(risk["risk_score"]),
            status=str(risk["status"]),
            review_queue=str(risk["review_queue"]),
            approval_mode=str(risk["approval_mode"]),
            requires_human_review=bool(risk["requires_human_review"]),
            recommendation=str(risk["recommendation"]),
            recommendation_title=str(risk["recommendation_title"]),
            recommendation_body=str(risk["recommendation_body"]),
            risk_factors=list(risk["risk_factors"]),
            missing_evidence=list(risk["missing_evidence"]),
        ).model_dump()
        result["approval_summary"] = approval_summary.model_dump() if isinstance(approval_summary, ApprovalPolicySummary) else approval_summary
        result["compliance_metrics"] = metrics
        state.setdefault("specialist_results", {})["risk_assessment"] = result
        _set_node_status(state, "risk_assessment_agent", "completed")
        _set_edge_status(state, "risk_to_aggregator", "completed")
        _append_event(
            state,
            event_id=f"{state['session_id']}-4",
            kind="agent",
            status="completed",
            title="RiskAssessmentAgent produced recommendation",
            detail=(
                f"Aggregate score {result['risk_score']} compared against threshold "
                f"{result['approval_summary']['manual_review_threshold']}. {result['recommendation_body']}"
            ),
            timestamp=_offset(state["submitted_at"], 13),
            event_ref=state["assessment_id"],
        )
        _upsert_agent_execution(
            state,
            {
                "agent_name": "RiskAssessmentAgent",
                "status": "completed",
                "started_at": _offset(state["submitted_at"], 10),
                "ended_at": _offset(state["submitted_at"], 13),
                "confidence_score": round(min(max(int(result["risk_score"]) / 100, 0.35), 0.97), 2),
                "model_name": self._risk_agent.model_name,
                "prompt_version": self._risk_agent.prompt_version,
                "input_refs": [trace["trace_id"] for trace in state["traces"]],
                "output_ref": state["assessment_id"],
            },
        )
        _save_state(ctx, state)
        await ctx.send_message({"kind": "risk_assessment", "payload": result})


class RecommendationAggregatorExecutor(Executor):
    def __init__(self, recommendation_aggregator_agent: RecommendationAggregatorAgent) -> None:
        super().__init__(id="recommendation_aggregator_executor")
        self._recommendation_aggregator_agent = recommendation_aggregator_agent

    @handler
    async def aggregate(self, results: list[dict[str, Any]], ctx: WorkflowContext[dict[str, Any]]) -> None:
        state = _load_state(ctx)
        result_map = {item["kind"]: item["payload"] for item in results}
        citations = [citation for trace in state["traces"] for citation in trace["returned_citations"]]
        aggregated = self._recommendation_aggregator_agent.analyze(
            state["fixture"],
            result_map["policy_conflict"],
            result_map["evidence_sufficiency"],
            result_map["risk_assessment"],
            citations,
        )
        recommendation = RecommendationPackage.model_validate(aggregated["recommendation_package"])
        risk = result_map["risk_assessment"]
        state["recommendation_package"] = recommendation.model_dump()
        state["assessment_findings"] = list(aggregated["findings"])
        state["approval_summary"] = risk["approval_summary"]
        state["compliance_metrics"] = risk["compliance_metrics"]
        state["risk_result"] = risk
        state["open_questions"] = list(result_map["evidence_sufficiency"]["open_questions"])
        state["current_stage"] = "recommendation_aggregator"
        state["percent_complete"] = 58
        _set_node_status(state, "recommendation_aggregator", "completed")
        _set_edge_status(state, "aggregator_to_memo", "completed")
        _upsert_agent_execution(
            state,
            {
                "agent_name": "RecommendationAggregatorAgent",
                "status": "completed",
                "started_at": _offset(state["submitted_at"], 13),
                "ended_at": _offset(state["submitted_at"], 15),
                "confidence_score": recommendation.confidence_score,
                "model_name": self._recommendation_aggregator_agent.model_name,
                "prompt_version": self._recommendation_aggregator_agent.prompt_version,
                "input_refs": [state["assessment_id"]],
                "output_ref": state["assessment_id"],
            },
        )
        _save_state(ctx, state)
        await ctx.send_message({"kind": "recommendation_package", "payload": recommendation.model_dump()})


class GenerateDraftMemoExecutor(Executor):
    def __init__(self, document_agent: DocumentGenerationAgent) -> None:
        super().__init__(id="generate_draft_memo_executor")
        self._document_agent = document_agent

    @handler
    async def generate(self, message: dict[str, Any], ctx: WorkflowContext[dict[str, Any]]) -> None:
        del message
        state = _load_state(ctx)
        fixture = state["fixture"]
        risk = state["risk_result"]
        risk_for_docs = deepcopy(risk)
        risk_for_docs["approval_summary"] = ApprovalPolicySummary(**risk["approval_summary"])
        generated = self._document_agent.analyze(
            fixture,
            risk=risk_for_docs,
            citations=[citation for trace in state["traces"] for citation in trace["returned_citations"]],
        )
        memo_label = "Final - Auto Approved" if risk["approval_mode"] == "auto_approved" else "Draft - Not for External Distribution"
        advisor_label = "Final - Internal Auto Approval" if risk["approval_mode"] == "auto_approved" else "Draft - Internal Use"
        docs = [
            GeneratedArtifactSummary(
                artifact_id=f"{state['assessment_id']}_memo",
                title=generated["memo"]["title"],
                artifact_type="memo",
                draft_label=memo_label,
                body=generated["memo"]["body"],
                citations=list(generated["memo"]["citations"]),
            ).model_dump(),
            GeneratedArtifactSummary(
                artifact_id=f"{state['assessment_id']}_checklist",
                title=generated["checklist"]["title"],
                artifact_type="checklist",
                draft_label=memo_label,
                body=generated["checklist"]["body"],
                citations=list(generated["checklist"]["citations"]),
            ).model_dump(),
            GeneratedArtifactSummary(
                artifact_id=f"{state['assessment_id']}_advisor",
                title=generated["advisor_summary"]["title"],
                artifact_type="advisor-summary",
                draft_label=advisor_label,
                body=generated["advisor_summary"]["body"],
                citations=list(generated["advisor_summary"]["citations"]),
            ).model_dump(),
        ]
        state["generated_documents"] = docs
        state["current_stage"] = "generate_draft_memo"
        state["percent_complete"] = 70
        _set_node_status(state, "generate_draft_memo", "completed")
        _set_edge_status(state, "memo_to_gate", "completed")
        _append_event(
            state,
            event_id=f"{state['session_id']}-5",
            kind="agent",
            status="completed",
            title="GenerateDraftMemoAgent produced draft memo package",
            detail="Draft memo, checklist, and advisor summary are linked to grounded citations.",
            timestamp=_offset(state["submitted_at"], 16),
            event_ref=f"{state['assessment_id']}_memo",
        )
        _upsert_agent_execution(
            state,
            {
                "agent_name": "GenerateDraftMemoAgent",
                "status": "completed",
                "started_at": _offset(state["submitted_at"], 15),
                "ended_at": _offset(state["submitted_at"], 16),
                "confidence_score": 0.91,
                "model_name": self._document_agent.model_name,
                "prompt_version": self._document_agent.prompt_version,
                "input_refs": [state["assessment_id"], *state["recommendation_package"]["citations"][:3]],
                "output_ref": f"{state['assessment_id']}_memo",
            },
        )
        _save_state(ctx, state)
        await ctx.send_message({"kind": "memo_package"})


class ApprovalGateExecutor(Executor):
    def __init__(self) -> None:
        super().__init__(id="approval_gate_executor")

    @handler
    async def route(self, message: dict[str, Any], ctx: WorkflowContext[AutoFinalizeCommand | PersistRecommendationCommand]) -> None:
        del message
        state = _load_state(ctx)
        recommendation = state["recommendation_package"]
        risk = state["risk_result"]
        state["current_stage"] = "approval_policy_gate"
        state["percent_complete"] = 84
        _set_node_status(state, "approval_policy_gate", "completed")
        if recommendation["approval_mode"] == "auto_approved":
            _set_edge_status(state, "gate_to_auto", "completed", "auto-approved")
            _set_edge_status(state, "gate_to_review", "idle", recommendation["approval_mode"].replace("_", " "))
            _save_state(ctx, state)
            await ctx.send_message(AutoFinalizeCommand(comment="System auto-approved within policy threshold."))
            return

        if recommendation["approval_mode"] == "evidence_hold":
            state["workflow_status"] = "paused"
            state["current_stage"] = "awaiting_information"
            state["percent_complete"] = 84
            state.pop("review_interrupt", None)
            _set_edge_status(state, "gate_to_auto", "idle", "auto-approved")
            _set_edge_status(state, "gate_to_review", "idle", "evidence hold")
            _set_node_status(state, "review_gateway", "idle")
            _set_node_status(state, "analyst_review", "idle")
            _set_node_status(
                state,
                "persist_recommendation",
                "paused",
                "Workflow is waiting for the advisor to supply additional evidence before persistence can finalize.",
            )
            _append_event(
                state,
                event_id=f"{state['session_id']}-6",
                kind="workflow",
                status="pending",
                title="Additional evidence required",
                detail="The workflow paused because mandatory evidence is missing and no reviewer approval can finalize the recommendation yet.",
                timestamp=_offset(state["submitted_at"], 17),
                event_ref=state["assessment_id"],
            )
            _save_state(ctx, state)
            return

        request_id = f"req::{state['case_id']}"
        review_request = AssessmentReviewRequest(
            request_id=request_id,
            case_id=state["case_id"],
            assessment_id=state["assessment_id"],
            workflow_run_id=state["workflow_run_id"],
            review_queue=str(risk["review_queue"]),
            recommendation_title=str(recommendation["recommended_title"]),
            recommendation_body=str(recommendation["recommended_body"]),
            approval_mode=str(recommendation["approval_mode"]),
            human_review_reasons=list(recommendation["human_review_reasons"]),
            blocking_issues=list(recommendation["blocking_issues"]),
            citations=list(recommendation["citations"]),
        )
        state["review_request"] = review_request.model_dump()
        state["workflow_status"] = "paused"
        state["current_stage"] = "awaiting_reviewer"
        state["percent_complete"] = 84
        state["review_interrupt"] = AssessmentInterruptSummary(
            interrupt_id=f"aint_{state['case_id'].lower().replace('-', '_')}",
            queue=str(risk["review_queue"]),
            status="pending",
            message="Legal or compliance review is required before the recommendation can be finalized.",
            case_id=state["case_id"],
            resume_token=f"resume::{state['case_id']}",
            interrupt_type="human_review",
            allowed_actions=["provide_information", "approve_with_conditions", "escalate_to_legal", "reject_case"],
            resume_step="PersistRecommendation",
            request_id=request_id,
            approval_payload=review_request.model_dump(),
        ).model_dump()
        _set_edge_status(state, "gate_to_review", "completed", recommendation["approval_mode"].replace("_", " "))
        _set_node_status(state, "review_gateway", "completed")
        _set_edge_status(state, "review_to_analyst", "completed")
        _set_node_status(state, "analyst_review", "paused")
        _set_node_status(state, "persist_recommendation", "pending")
        _append_event(
            state,
            event_id=f"{state['session_id']}-6",
            kind="approval",
            status="pending",
            title="Approval requested",
            detail="Legal or compliance input will resume this same workflow from a checkpoint.",
            timestamp=_offset(state["submitted_at"], 17),
            event_ref=state["review_interrupt"]["interrupt_id"],
        )
        _save_state(ctx, state)
        await ctx.request_info(review_request, AssessmentReviewerDecision, request_id=request_id)

    @response_handler
    async def handle_reviewer_response(
        self,
        original_request: AssessmentReviewRequest,
        response: AssessmentReviewerDecision,
        ctx: WorkflowContext[PersistRecommendationCommand, dict],
    ) -> None:
        del original_request
        state = _load_state(ctx)
        state["reviewer_decision"] = response.model_dump()
        _set_node_status(state, "analyst_review", "completed")
        _set_edge_status(state, "analyst_to_persist", "completed")
        _save_state(ctx, state)
        await ctx.send_message(PersistRecommendationCommand(action=response.action, comment=response.comment))


class AutoFinalizeExecutor(Executor):
    def __init__(self) -> None:
        super().__init__(id="auto_finalize_executor")

    @handler
    async def finalize(self, message: AutoFinalizeCommand, ctx: WorkflowContext[PersistRecommendationCommand]) -> None:
        del message
        state = _load_state(ctx)
        state["workflow_status"] = "running"
        state["current_stage"] = "auto_finalize"
        state["percent_complete"] = 92
        _set_node_status(state, "auto_finalize", "completed")
        _set_edge_status(state, "auto_to_persist", "completed")
        _save_state(ctx, state)
        await ctx.send_message(PersistRecommendationCommand(action="auto_finalize", comment="System auto-approved within policy threshold."))


class PersistRecommendationExecutor(Executor):
    def __init__(self, document_agent: DocumentGenerationAgent) -> None:
        super().__init__(id="persist_recommendation_executor")
        self._document_agent = document_agent

    @handler
    async def persist(self, message: PersistRecommendationCommand, ctx: WorkflowContext[None, dict[str, Any]]) -> None:
        state = _load_state(ctx)
        action = str(message.action)
        comment = str(message.comment)
        decided_at = _now()
        risk = state["risk_result"]
        state["ended_at"] = decided_at

        if action == "auto_finalize":
            state["final_case_status"] = str(risk["status"])
            state["final_recommendation"] = str(risk["recommendation"])
            state["workflow_status"] = "completed"
            state["current_stage"] = "persist_recommendation"
            state["percent_complete"] = 100
        else:
            title_map = {
                "provide_information": "Evidence Requested Before Final Decision",
                "approve_with_conditions": "Approved with Conditions",
                "escalate_to_legal": "Escalated for Additional Legal Review",
                "reject_case": "Proposal Rejected",
            }
            body_map = {
                "provide_information": "The reviewer requested additional information before the case can proceed.",
                "approve_with_conditions": "The reviewer approved the case with recorded conditions and finalized the generated document package.",
                "escalate_to_legal": "The reviewer escalated the case for additional legal consideration before release.",
                "reject_case": "The reviewer rejected the case and closed the approval workflow.",
            }
            status_map = {
                "provide_information": "Awaiting Advisor Input",
                "approve_with_conditions": "Approved with Conditions",
                "escalate_to_legal": "Escalated to Legal",
                "reject_case": "Rejected",
            }
            rec_map = {
                "provide_information": "Collect additional evidence from advisor",
                "approve_with_conditions": "Proceed with conditions",
                "escalate_to_legal": "Escalated for legal review",
                "reject_case": "Reject proposal",
            }
            state["review_interrupt"]["status"] = "resolved"
            state["review_interrupt"]["reviewer_response"] = action
            state["review_interrupt"]["resolved_at"] = decided_at
            state["approval_summary"]["decided_by"] = "human-reviewer"
            state["approval_summary"]["approval_mode"] = {
                "provide_information": "evidence_hold",
                "approve_with_conditions": "manual_approved",
                "escalate_to_legal": "escalated",
                "reject_case": "rejected",
            }[action]
            state["approval_summary"]["requires_human_review"] = action != "approve_with_conditions"
            state["approval_summary"]["routing_reason"] = f"Reviewer action `{action}` recorded after checkpoint resume."
            state["recommendation_package"]["approval_mode"] = state["approval_summary"]["approval_mode"]
            state["recommendation_package"]["recommended_action"] = action
            state["recommendation_package"]["recommended_title"] = title_map[action]
            state["recommendation_package"]["recommended_body"] = body_map[action]
            if comment:
                state["recommendation_package"]["conditions"] = [
                    *state["recommendation_package"]["conditions"],
                    f"Reviewer note: {comment}",
                ]
            state["decision_history"] = [
                DecisionHistoryEntry(
                    decision=action,
                    actor="human-reviewer",
                    decided_at=decided_at,
                    comment=comment,
                    decision_basis=state["approval_summary"]["approval_mode"],
                    interrupt_id=state["review_interrupt"]["interrupt_id"],
                ).model_dump()
            ]
            state["generated_documents"] = [
                item.model_dump()
                for item in self._document_agent.finalize(
                    CaseWorkspacePayload(
                        case=CaseQueueItem(
                            id=state["case_id"],
                            client=str(state["fixture"]["client"]),
                            product=str(state["fixture"]["product"]),
                            jurisdictions=[str(item) for item in state["fixture"]["jurisdictions"]],
                            risk_score=int(risk["risk_score"]),
                            stage=status_map[action],
                            sla=str(state["fixture"]["sla"]),
                            owner=str(state["fixture"]["owner"]),
                            recommendation=rec_map[action],
                            assessment_id=state["assessment_id"],
                            missing_evidence_count=len(risk["missing_evidence"]),
                            escalation_level="legal" if action == "escalate_to_legal" else "none",
                            live_session_id=state["session_id"],
                        ),
                        status=status_map[action],
                        recommendation_title=title_map[action],
                        recommendation_body=body_map[action],
                        left_column=[],
                        center_column=[],
                        right_column=[],
                        footer_actions=[],
                        linked_workflow_run_id=state["workflow_run_id"],
                        linked_assessment_id=state["assessment_id"],
                        live_session_id=state["session_id"],
                        advisor_submission=[],
                        missing_evidence=list(risk["missing_evidence"]),
                        jurisdiction_applicability=[],
                        detail_sections=[],
                        evidence_package=[],
                        grounded_citations=[],
                        retrieval_traces=[],
                        generated_documents=[GeneratedArtifactSummary.model_validate(item) for item in state["generated_documents"]],
                    ),
                    action,
                    comment,
                )
            ]
            state["final_case_status"] = status_map[action]
            state["final_recommendation"] = rec_map[action]
            state["workflow_status"] = "paused" if action == "provide_information" else "completed"
            state["current_stage"] = "awaiting_information" if action == "provide_information" else "persist_recommendation"
            state["percent_complete"] = 88 if action == "provide_information" else 100
            if action != "provide_information":
                state["open_questions"] = []

        _set_node_status(
            state,
            "persist_recommendation",
            "paused" if action == "provide_information" else "completed",
            "Workflow is waiting for the advisor to supply additional evidence before persistence can finalize."
            if action == "provide_information"
            else "Reviewer decision resumed the workflow and persisted refreshed read models.",
        )
        _save_state(ctx, state)
        await ctx.yield_output({"case_id": state["case_id"], "status": state["workflow_status"]})


class ProposalAssessmentAfRuntime:
    def __init__(
        self,
        repository: PersistenceRepository,
        foundry_gateway: FoundryIqGateway,
        object_storage: LocalObjectStorage,
        resolver: JurisdictionResolver,
        evaluator: PolicyOverlayEvaluator,
        policy_conflict_agent: PolicyConflictAgent,
        evidence_sufficiency_agent: EvidenceSufficiencyAgent,
        risk_agent: RiskAssessmentAgent,
        recommendation_aggregator_agent: RecommendationAggregatorAgent,
        document_agent: DocumentGenerationAgent,
    ) -> None:
        self._repository = repository
        self._foundry_gateway = foundry_gateway
        self._object_storage = object_storage
        self._resolver = resolver
        self._evaluator = evaluator
        self._policy_conflict_agent = policy_conflict_agent
        self._evidence_sufficiency_agent = evidence_sufficiency_agent
        self._risk_agent = risk_agent
        self._recommendation_aggregator_agent = recommendation_aggregator_agent
        self._document_agent = document_agent
        configured_checkpoint_root = os.getenv("BANK_COMPLIANCE_AF_CHECKPOINT_ROOT")
        self._checkpoint_root = (
            Path(configured_checkpoint_root)
            if configured_checkpoint_root
            else Path(__file__).resolve().parents[2] / "data" / "af_checkpoints" / "proposal_assessment"
        )
        self._checkpoint_root.mkdir(parents=True, exist_ok=True)
        self._allowed_checkpoint_types = [
            "backend.app.workflows.proposal_assessment_af:AutoFinalizeCommand",
            "app.workflows.proposal_assessment_af:AutoFinalizeCommand",
            "backend.app.workflows.proposal_assessment_af:PersistRecommendationCommand",
            "app.workflows.proposal_assessment_af:PersistRecommendationCommand",
            "backend.app.models:AssessmentReviewRequest",
            "app.models:AssessmentReviewRequest",
            "backend.app.models:AssessmentReviewerDecision",
            "app.models:AssessmentReviewerDecision",
        ]

    def run_for_case(self, fixture: dict[str, Any]) -> dict[str, str]:
        workflow, storage = self._build_workflow(fixture)
        _run_sync(workflow.run({"fixture": fixture}, checkpoint_storage=storage, include_status_events=True))
        checkpoint_id, state = _run_sync(self._load_latest_state(storage, self._workflow_name(fixture)))
        self._persist_from_state(state, checkpoint_id)
        return {
            "workflow_run_id": str(fixture["workflow_run_id"]),
            "case_id": str(fixture["case_id"]),
            "assessment_id": str(fixture["assessment_id"]),
            "status": state["workflow_status"] if checkpoint_id else "failed",
        }

    def initialize_case_snapshot(self, fixture: dict[str, Any]) -> dict[str, str]:
        case_id = str(fixture["case_id"])
        workflow_run_id = str(fixture["workflow_run_id"])
        assessment_id = str(fixture["assessment_id"])
        session_id = str(fixture["session_id"])
        submitted_at = str(fixture["submitted_at"])
        traces = self._build_traces(workflow_run_id, assessment_id, case_id, fixture)
        evidence_package = self._persist_case_evidence(case_id, fixture)
        grounded_citations = self._build_citations(traces, fixture)

        for overlay in fixture["policy_overlays"]:
            self._repository.save_policy_overlay(overlay)
        self._repository.save_case_intake(
            case_id,
            {
                "advisor_submission": json_dumps(fixture["advisor_submission"]),
                "required_evidence": fixture["required_evidence"],
                "payload": fixture,
            },
        )

        nodes, edges = _build_graph()
        state = {
            "graph_nodes": nodes,
            "graph_edges": edges,
            "active_path": [],
            "timeline_events": [],
            "agent_executions": [],
        }
        _set_node_status(state, "load_case_facts", "completed", "Advisor submission, evidence package, and retrieval traces were prepared.")
        _set_node_status(state, "resolve_jurisdictions", "running", "Resolving booking, review, and archive jurisdictions.")
        _set_edge_status(state, "facts_to_jurisdictions", "completed")

        session_events = [
            AgUiEvent(
                event_id=f"{session_id}-1",
                kind="workflow",
                status="completed",
                title="Case intake validated",
                detail="Advisor submission, case evidence, and retrieval traces were prepared for the workflow run.",
                timestamp=_offset(submitted_at, 2),
                event_ref=case_id,
            ),
            AgUiEvent(
                event_id=f"{session_id}-2",
                kind="workflow",
                status="running",
                title="Assessment started",
                detail="Jurisdiction resolution and specialist agent review are running in the background.",
                timestamp=_offset(submitted_at, 3),
                event_ref=assessment_id,
            ),
        ]

        missing_evidence = [
            str(item["title"])
            for item in fixture["required_evidence"]
            if str(item.get("status", "")).lower() != "received"
        ]
        case_item = CaseQueueItem(
            id=case_id,
            client=str(fixture["client"]),
            product=str(fixture["product"]),
            jurisdictions=[str(item) for item in fixture["jurisdictions"]],
            risk_score=int(fixture.get("risk_score", 0)),
            stage="Assessment in Progress",
            sla=str(fixture["sla"]),
            owner=str(fixture["owner"]),
            recommendation="Assessment in progress",
            assessment_id=assessment_id,
            missing_evidence_count=len(missing_evidence),
            escalation_level="pending",
            live_session_id=session_id,
        )

        workflow = WorkflowSummary(
            workflow_run_id=workflow_run_id,
            workflow_name="ProposalAssessmentWorkflow",
            business_key=case_id,
            status="running",
            current_stage="resolve_jurisdictions",
            percent_complete=18,
            started_at=submitted_at,
            steps=[
                WorkflowStep(name="LoadCaseFacts", executor_type="service", executor_name="LoadCaseFactsExecutor", status="completed", started_at=submitted_at, ended_at=_offset(submitted_at, 2)),
                WorkflowStep(name="ResolveJurisdictions", executor_type="service", executor_name="ResolveJurisdictionsExecutor", status="running", started_at=_offset(submitted_at, 2)),
                WorkflowStep(name="AssessmentRouter", executor_type="service", executor_name="AssessmentRouterExecutor", status="pending", started_at=_offset(submitted_at, 5)),
                WorkflowStep(name="SpecialistFanOut", executor_type="agent", executor_name="PolicyConflict/EvidenceSufficiency/RiskAssessment", status="pending", started_at=_offset(submitted_at, 8)),
                WorkflowStep(name="RecommendationAggregator", executor_type="agent", executor_name="RecommendationAggregatorExecutor", status="pending", started_at=_offset(submitted_at, 13)),
                WorkflowStep(name="GenerateDraftMemo", executor_type="agent", executor_name="GenerateDraftMemoExecutor", status="pending", started_at=_offset(submitted_at, 15)),
                WorkflowStep(name="RequestEscalationApprovalIfNeeded", executor_type="approval", executor_name=str(fixture.get("review_queue", "Review Queue")), status="pending", started_at=_offset(submitted_at, 16)),
                WorkflowStep(name="PersistRecommendation", executor_type="service", executor_name="PersistRecommendationExecutor", status="pending", started_at=_offset(submitted_at, 17)),
            ],
            agent_outputs=["Assessment started from proposal intake."],
            graph_nodes=[WorkflowGraphNode(**item) for item in state["graph_nodes"]],
            graph_edges=[WorkflowGraphEdge(**item) for item in state["graph_edges"]],
            active_path=list(state["active_path"]),
        )

        workspace = CaseWorkspacePayload(
            case=case_item,
            status="Assessment in Progress",
            recommendation_title="Assessment in Progress",
            recommendation_body="Proposal intake was accepted and the assessment workflow is now running. This workspace will refresh as the workflow completes.",
            left_column=[
                LabeledBulletGroup(
                    title="Case Facts",
                    items=[
                        f"Booking entity: {fixture['advisor_submission']['booking_entity']}",
                        f"Distribution route: {fixture['advisor_submission']['distribution_route']}",
                        f"Target launch window: {fixture['advisor_submission']['target_launch_window']}",
                    ],
                ),
                LabeledBulletGroup(
                    title="Client Classification",
                    items=[
                        f"Client: {fixture['client']}",
                        f"Product: {fixture['product']}",
                    ],
                ),
            ],
            center_column=[
                LabeledBulletGroup(
                    title="Processing Status",
                    items=[
                        "Jurisdiction resolution is running.",
                        "Specialist agents will populate recommendation details as they finish.",
                    ],
                ),
            ],
            right_column=[
                LabeledBulletGroup(
                    title="Evidence Package",
                    items=[
                        f"{item.title}: {item.status}"
                        for item in evidence_package
                    ] or ["Evidence package is being prepared."],
                ),
                LabeledBulletGroup(
                    title="Escalation Targets",
                    items=list(fixture.get("escalation_targets", [])) or ["No escalation target assigned yet."],
                ),
            ],
            footer_actions=[],
            linked_workflow_run_id=workflow_run_id,
            linked_assessment_id=assessment_id,
            live_session_id=session_id,
            jurisdiction_applicability=[],
            missing_evidence=missing_evidence,
            risk_factors=[],
            evidence_package=evidence_package,
            grounded_citations=grounded_citations,
            retrieval_traces=[RetrievalTraceSummary(
                trace_id=str(trace["trace_id"]),
                query=str(trace["query"]),
                knowledge_base=str(trace["knowledge_base_id"]),
                mode=str(trace["mode"]),
                permissions_mode=str(trace["permissions_mode"]),
                returned_citations=[str(item) for item in trace["returned_citations"]],
                linked_workflow_run_id=str(trace["workflow_run_id"]),
                source_agent=str(trace["source_agent"]),
                query_purpose=str(trace["query_purpose"]),
            ) for trace in traces],
            compliance_metrics=[],
            generated_documents=[],
            decision_history=[],
            escalation_targets=list(fixture.get("escalation_targets", [])),
            assessment_findings=[],
            agent_executions=[],
            open_questions=[],
            workflow_graph_ref=workflow_run_id,
        )

        session = AgUiSession(
            session_id=session_id,
            workflow_run_id=workflow_run_id,
            channel="proposal-assessment",
            transport="ag-ui-live",
            fallback_mode="rest-snapshot",
            status="streaming",
            events=session_events,
            interrupts=[],
        )

        self._repository.save_case_record(case_item)
        self._repository.save_workflow(workflow)
        self._repository.replace_assessment_retrieval_traces(workflow_run_id, assessment_id, case_id, traces)
        self._repository.save_case_workspace(workspace)
        self._repository.save_assessment(workspace)
        self._repository.save_session(session)
        self._repository.replace_session_events(session_id, workflow_run_id, session.events)
        return {
            "workflow_run_id": workflow_run_id,
            "case_id": case_id,
            "assessment_id": assessment_id,
            "status": "running",
        }

    def resume_case(self, fixture: dict[str, Any], *, action: str, comment: str) -> dict[str, str]:
        workflow, storage = self._build_workflow(fixture)
        current = self._repository.get_case_workspace(str(fixture["case_id"]))
        checkpoint_id = current.review_interrupt.checkpoint_id if current.review_interrupt is not None else None
        request_id = current.review_interrupt.request_id if current.review_interrupt is not None else f"req::{fixture['case_id']}"
        if checkpoint_id is None:
            raise KeyError(f"No pending checkpoint found for {fixture['case_id']}")
        _run_sync(
            workflow.run(
                responses={
                    request_id: AssessmentReviewerDecision(
                        request_id=request_id,
                        action=action,
                        comment=comment,
                    )
                },
                checkpoint_id=checkpoint_id,
                checkpoint_storage=storage,
                include_status_events=True,
            )
        )
        latest_checkpoint_id, state = _run_sync(self._load_latest_state(storage, self._workflow_name(fixture)))
        self._persist_from_state(state, latest_checkpoint_id)
        return {
            "case_id": str(fixture["case_id"]),
            "action": action,
            "status": "awaiting_information" if action == "provide_information" else "completed",
            "resumed_at": state["ended_at"] or _now(),
        }

    async def _load_latest_state(self, storage: FileCheckpointStorage, workflow_name: str) -> tuple[str | None, dict[str, Any]]:
        checkpoint = await storage.get_latest(workflow_name=workflow_name)
        if checkpoint is None:
            return None, {}
        state = deepcopy(checkpoint.state.get(STATE_KEY, {}))
        if state.get("review_interrupt") is not None:
            state["review_interrupt"]["checkpoint_id"] = checkpoint.checkpoint_id
        return checkpoint.checkpoint_id, state

    def _build_workflow(self, fixture: dict[str, Any]):
        storage = FileCheckpointStorage(
            self._checkpoint_root,
            allowed_checkpoint_types=self._allowed_checkpoint_types,
        )
        load = LoadCaseFactsExecutor(self)
        resolve = ResolveJurisdictionsExecutor(self._resolver, self._evaluator)
        router = AssessmentRouterExecutor()
        policy = PolicyConflictExecutor(self._policy_conflict_agent)
        evidence = EvidenceSufficiencyExecutor(self._evidence_sufficiency_agent)
        risk = RiskAssessmentExecutor(self._risk_agent)
        aggregator = RecommendationAggregatorExecutor(self._recommendation_aggregator_agent)
        memo = GenerateDraftMemoExecutor(self._document_agent)
        gate = ApprovalGateExecutor()
        auto = AutoFinalizeExecutor()
        persist = PersistRecommendationExecutor(self._document_agent)
        workflow = (
            WorkflowBuilder(
                name=self._workflow_name(fixture),
                description="Proposal assessment workflow backed by Agent Framework.",
                start_executor=load,
                checkpoint_storage=storage,
            )
            .add_edge(load, resolve)
            .add_edge(resolve, router)
            .add_fan_out_edges(router, [policy, evidence, risk])
            .add_fan_in_edges([policy, evidence, risk], aggregator)
            .add_edge(aggregator, memo)
            .add_edge(memo, gate)
            .add_edge(gate, auto, condition=lambda message: isinstance(message, AutoFinalizeCommand))
            .add_edge(gate, persist, condition=lambda message: isinstance(message, PersistRecommendationCommand))
            .add_edge(auto, persist)
            .build()
        )
        return workflow, storage

    def _workflow_name(self, fixture: dict[str, Any]) -> str:
        return f"proposal-assessment::{fixture['case_id']}"

    def _build_traces(self, workflow_run_id: str, assessment_id: str, case_id: str, fixture: dict[str, Any]) -> list[dict[str, Any]]:
        traces: list[dict[str, Any]] = []
        for index, bundle in enumerate(fixture["retrieval_bundle"], start=1):
            trace = self._foundry_gateway.build_assessment_trace(
                workflow_run_id=workflow_run_id,
                assessment_id=assessment_id,
                case_id=case_id,
                jurisdiction=str(bundle["jurisdiction"]),
                query=str(bundle["query"]),
                citations=[str(item) for item in bundle["citations"]],
            )
            trace["trace_id"] = f"trace_case_{case_id.lower().replace('-', '_')}_{index}"
            trace["source_agent"] = "RiskAssessmentAgent"
            trace["query_purpose"] = "proposal-assessment-grounding"
            traces.append(trace)
        return traces

    def _persist_case_evidence(self, case_id: str, fixture: dict[str, Any]) -> list[CaseEvidenceSummary]:
        evidence_items: list[CaseEvidenceSummary] = []
        payloads: list[dict[str, Any]] = []
        for item in fixture["required_evidence"]:
            uri = f"case-evidence://{case_id}/{item['evidence_id']}.txt"
            path = self._object_storage.write_text(uri, str(item["body"]))
            summary = CaseEvidenceSummary(
                evidence_id=str(item["evidence_id"]),
                title=str(item["title"]),
                evidence_type=str(item["evidence_type"]),
                status=str(item["status"]),
                citation_id=str(item["citation_id"]),
                storage_uri=path,
            )
            evidence_items.append(summary)
            payloads.append(summary.model_dump())
        self._repository.replace_case_evidence(case_id, payloads)
        return evidence_items

    def _build_citations(self, traces: list[dict[str, Any]], fixture: dict[str, Any]) -> list[EvidenceItem]:
        citations = [
            EvidenceItem(id=str(item["citation_id"]), title=str(item["title"]), body=str(item["body"]))
            for item in fixture["required_evidence"]
        ]
        for overlay in fixture["policy_overlays"]:
            citations.append(EvidenceItem(id=str(overlay["overlay_id"]), title=str(overlay["title"]), body=str(overlay["text"])))
        for trace in traces:
            citations.append(
                EvidenceItem(
                    id=str(trace["trace_id"]),
                    title="Retrieval Trace",
                    body=f"Foundry IQ query `{trace['query']}` returned citations: {', '.join(trace['returned_citations'])}.",
                )
            )
        return citations

    def _persist_from_state(self, state: dict[str, Any], checkpoint_id: str | None) -> None:
        if not state:
            return
        fixture = state["fixture"]
        case_id = str(state["case_id"])
        workflow_run_id = str(state["workflow_run_id"])
        assessment_id = str(state["assessment_id"])
        session_id = str(state["session_id"])
        submitted_at = str(state["submitted_at"])
        risk = state["risk_result"]
        interrupt = state.get("review_interrupt")

        for overlay in fixture["policy_overlays"]:
            self._repository.save_policy_overlay(overlay)
        self._repository.save_case_intake(
            case_id,
            {
                "advisor_submission": json_dumps(fixture["advisor_submission"]),
                "required_evidence": fixture["required_evidence"],
                "payload": fixture,
            },
        )

        case_item = CaseQueueItem(
            id=case_id,
            client=str(fixture["client"]),
            product=str(fixture["product"]),
            jurisdictions=[str(item) for item in fixture["jurisdictions"]],
            risk_score=int(risk["risk_score"]),
            stage=str(state.get("final_case_status") or state["workflow_status"] if state["workflow_status"] == "paused" else risk["status"]),
            sla=str(fixture["sla"]),
            owner=str(fixture["owner"]),
            recommendation=str(state.get("final_recommendation") or risk["recommendation"]),
            assessment_id=assessment_id,
            missing_evidence_count=len(risk["missing_evidence"]),
            escalation_level="legal" if bool(risk["requires_human_review"]) else "none",
            live_session_id=session_id,
        )

        workflow = WorkflowSummary(
            workflow_run_id=workflow_run_id,
            workflow_name="ProposalAssessmentWorkflow",
            business_key=case_id,
            status="paused" if state["workflow_status"] == "paused" else "completed",
            current_stage=str(state["current_stage"]),
            percent_complete=int(state["percent_complete"]),
            started_at=submitted_at,
            ended_at=state.get("ended_at"),
            errors=["Additional advisor evidence requested before recommendation can be finalized."] if state["workflow_status"] == "paused" and state["current_stage"] == "awaiting_information" else [],
            steps=self._build_steps(state),
            agent_outputs=[
                str(state["recommendation_package"]["recommended_body"]),
                *[str(item["summary"]) for item in state.get("assessment_findings", [])[:3]],
            ],
            graph_nodes=[WorkflowGraphNode(**item) for item in state["graph_nodes"]],
            graph_edges=[WorkflowGraphEdge(**item) for item in state["graph_edges"]],
            active_path=list(state["active_path"]),
            pending_checkpoint_id=checkpoint_id if state["workflow_status"] == "paused" else None,
            latest_request_id=interrupt["request_id"] if interrupt else None,
        )

        workspace = CaseWorkspacePayload(
            case=case_item,
            status=str(state.get("final_case_status") or risk["status"] if state["workflow_status"] != "paused" else (state.get("final_case_status") or risk["status"] if state["current_stage"] == "awaiting_information" else risk["status"])),
            recommendation_title=str(state["recommendation_package"]["recommended_title"]),
            recommendation_body=str(state["recommendation_package"]["recommended_body"]),
            left_column=[
                LabeledBulletGroup(
                    title="Case Facts",
                    items=[
                        f"Booking entity: {fixture['advisor_submission']['booking_entity']}",
                        f"Distribution route: {fixture['advisor_submission']['distribution_route']}",
                        f"Target launch window: {fixture['advisor_submission']['target_launch_window']}",
                    ],
                ),
                LabeledBulletGroup(
                    title="Client Classification",
                    items=[
                        f"Client: {fixture['client']}",
                        f"Product: {fixture['product']}",
                    ],
                ),
            ],
            center_column=[
                LabeledBulletGroup(title="Risk Factor Breakdown", items=[str(item) for item in risk["risk_factors"]]),
                LabeledBulletGroup(title="Conditions to Proceed", items=[str(item) for item in state["recommendation_package"]["conditions"]] or ["No additional conditions recorded"]),
            ],
            right_column=[
                LabeledBulletGroup(title="Policy Checks", items=[str(item) for item in state["overlay_eval"]["policy_checks"]]),
                LabeledBulletGroup(title="Escalation Targets", items=list(fixture["escalation_targets"]) or ["No escalation required"]),
            ],
            footer_actions=(interrupt["allowed_actions"] if interrupt and interrupt["status"] == "pending" else []),
            linked_workflow_run_id=workflow_run_id,
            linked_assessment_id=assessment_id,
            live_session_id=session_id,
            advisor_submission=[
                DetailSection(title="Advisor", body=str(fixture["advisor_submission"]["advisor"])),
                DetailSection(title="Booking Entity", body=str(fixture["advisor_submission"]["booking_entity"])),
            ],
            missing_evidence=[str(item) for item in risk["missing_evidence"]],
            jurisdiction_applicability=[
                JurisdictionApplicability(
                    jurisdiction=str(item["jurisdiction"]),
                    applicability=str(item["applicability"]),
                    precedence=str(item["precedence"]),
                    rationale=str(item["rationale"]),
                )
                for item in state["jurisdictions"]
            ],
            detail_sections=[],
            evidence_package=[CaseEvidenceSummary(**item) for item in state["evidence_package"]],
            grounded_citations=[EvidenceItem(**item) for item in state["grounded_citations"]],
            retrieval_traces=[RetrievalTraceSummary(
                trace_id=str(trace["trace_id"]),
                query=str(trace["query"]),
                knowledge_base=str(trace["knowledge_base_id"]),
                mode=str(trace["mode"]),
                permissions_mode=str(trace["permissions_mode"]),
                returned_citations=[str(item) for item in trace["returned_citations"]],
                linked_workflow_run_id=str(trace["workflow_run_id"]),
                source_agent=str(trace["source_agent"]),
                query_purpose=str(trace["query_purpose"]),
            ) for trace in state["traces"]],
            compliance_metrics=[ComplianceMetricScore(**item) for item in state["compliance_metrics"]],
            approval_summary=ApprovalPolicySummary(**state["approval_summary"]),
            generated_documents=[GeneratedArtifactSummary(**item) for item in state["generated_documents"]],
            decision_history=[DecisionHistoryEntry(**item) for item in state.get("decision_history", [])],
            review_interrupt=AssessmentInterruptSummary(**interrupt) if interrupt else None,
            escalation_targets=list(fixture["escalation_targets"]) if bool(risk["requires_human_review"]) else [],
            assessment_findings=[AssessmentFinding(**item) for item in state.get("assessment_findings", [])],
            agent_executions=[AgentExecutionSummary(**item) for item in state["agent_executions"]],
            recommendation_package=RecommendationPackage(**state["recommendation_package"]),
            open_questions=[str(item) for item in state.get("open_questions", [])],
            workflow_graph_ref=workflow_run_id,
        )

        session = AgUiSession(
            session_id=session_id,
            workflow_run_id=workflow_run_id,
            channel="proposal-assessment",
            transport="ag-ui-live",
            fallback_mode="rest-snapshot",
            status="awaiting_reviewer" if interrupt and interrupt["status"] == "pending" else "interrupted" if state["current_stage"] == "awaiting_information" else "completed",
            events=[AgUiEvent(**item) for item in state["timeline_events"]],
            interrupts=[AssessmentInterruptSummary(**interrupt)] if interrupt else [],
        )

        self._repository.save_case_record(case_item)
        self._repository.save_workflow(workflow)
        self._repository.replace_assessment_retrieval_traces(workflow_run_id, assessment_id, case_id, state["traces"])
        self._repository.save_case_workspace(workspace)
        self._repository.save_assessment(workspace)
        self._repository.save_session(session)
        self._repository.replace_session_events(session_id, workflow_run_id, session.events)
        if interrupt is not None:
            interrupt_model = AssessmentInterruptSummary(**interrupt)
            self._repository.save_assessment_interrupt(interrupt_model, workflow_run_id)

    def _build_steps(self, state: dict[str, Any]) -> list[WorkflowStep]:
        submitted_at = str(state["submitted_at"])
        persisted = next((node for node in state["graph_nodes"] if node["node_id"] == "persist_recommendation"), None)
        interrupt = state.get("review_interrupt")
        return [
            WorkflowStep(name="LoadCaseFacts", executor_type="service", executor_name="LoadCaseFactsExecutor", status="completed", started_at=submitted_at, ended_at=_offset(submitted_at, 2)),
            WorkflowStep(name="ResolveJurisdictions", executor_type="service", executor_name="ResolveJurisdictionsExecutor", status="completed", started_at=_offset(submitted_at, 2), ended_at=_offset(submitted_at, 5)),
            WorkflowStep(name="AssessmentRouter", executor_type="service", executor_name="AssessmentRouterExecutor", status="completed", started_at=_offset(submitted_at, 5), ended_at=_offset(submitted_at, 7)),
            WorkflowStep(name="SpecialistFanOut", executor_type="agent", executor_name="PolicyConflict/EvidenceSufficiency/RiskAssessment", status="completed", started_at=_offset(submitted_at, 8), ended_at=_offset(submitted_at, 13)),
            WorkflowStep(name="RecommendationAggregator", executor_type="agent", executor_name="RecommendationAggregatorExecutor", status="completed", started_at=_offset(submitted_at, 13), ended_at=_offset(submitted_at, 15)),
            WorkflowStep(name="GenerateDraftMemo", executor_type="agent", executor_name="GenerateDraftMemoExecutor", status="completed", started_at=_offset(submitted_at, 15), ended_at=_offset(submitted_at, 16)),
            WorkflowStep(name="RequestEscalationApprovalIfNeeded", executor_type="approval", executor_name=str(state["risk_result"]["review_queue"]), status="running" if interrupt and interrupt["status"] == "pending" else "completed", started_at=_offset(submitted_at, 16), ended_at=None if interrupt and interrupt["status"] == "pending" else state.get("ended_at") or _offset(submitted_at, 17)),
            WorkflowStep(name="PersistRecommendation", executor_type="service", executor_name="PersistRecommendationExecutor", status=persisted["status"] if persisted else "pending", started_at=_offset(submitted_at, 17), ended_at=state.get("ended_at")),
        ]


def json_dumps(value: Any) -> str:
    return str(value) if isinstance(value, str) else __import__("json").dumps(value, ensure_ascii=False)
