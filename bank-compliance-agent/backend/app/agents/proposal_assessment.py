from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from ..models import ApprovalPolicySummary, AssessmentFinding, CaseWorkspacePayload, ComplianceMetricScore, GeneratedArtifactSummary
from ..services.llm import AzureOpenAIJsonClient
from .base import AgentCapability, AgentDescriptor


class _PolicyConflictResponse(BaseModel):
    precedence_summary: list[str] = Field(default_factory=list)
    overlay_titles: list[str] = Field(default_factory=list)
    blocking_conflicts: list[str] = Field(default_factory=list)


class _EvidenceSufficiencyResponse(BaseModel):
    missing_evidence: list[str] = Field(default_factory=list)
    evidence_ready: bool = False
    open_questions: list[str] = Field(default_factory=list)


class _RiskAssessmentResponse(BaseModel):
    aggregate_score: int
    approval_mode: str
    requires_human_review: bool
    recommendation: str
    recommendation_title: str
    recommendation_body: str
    status: str
    review_queue: str
    routing_reason: str
    risk_factors: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)


class _AssessmentFindingDraft(BaseModel):
    category: str
    severity: str
    summary: str
    rationale: str
    source_agent: str


class _RecommendationAggregationResponse(BaseModel):
    recommended_action: str
    recommended_title: str
    recommended_body: str
    approval_mode: str
    confidence_score: float
    human_review_reasons: list[str] = Field(default_factory=list)
    blocking_issues: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    findings: list[_AssessmentFindingDraft] = Field(default_factory=list)


class _GeneratedArtifactDraft(BaseModel):
    title: str
    body: str


class _DocumentGenerationResponse(BaseModel):
    memo: _GeneratedArtifactDraft
    checklist: _GeneratedArtifactDraft
    advisor_summary: _GeneratedArtifactDraft


def _llm_telemetry_context(
    *,
    agent_name: str,
    prompt_version: str,
    fixture: dict[str, object],
    operation: str,
) -> dict[str, object]:
    return {
        "agent_name": agent_name,
        "prompt_version": prompt_version,
        "case_id": fixture.get("case_id"),
        "operation": operation,
    }


class PolicyConflictAgent:
    descriptor = AgentDescriptor(
        agent_name="PolicyConflictAgent",
        role="assessment",
        capabilities=[
            AgentCapability(name="overlay_precedence", description="Resolves conflicting jurisdiction and internal policy overlays into a reviewer-facing precedence summary."),
            AgentCapability(name="blocking_conflict_detection", description="Highlights blocking or stricter controls that prevent auto-finalization."),
        ],
    )

    def __init__(self, llm_client: AzureOpenAIJsonClient | None = None) -> None:
        self._llm = llm_client or AzureOpenAIJsonClient()

    @property
    def model_name(self) -> str:
        return self._llm.deployment_name

    @property
    def prompt_version(self) -> str:
        return "proposal-assessment-gpt-v1" if self._llm.configured else "proposal-assessment-af-v1"

    def analyze(
        self,
        fixture: dict[str, object],
        overlay_eval: dict[str, object],
        traces: list[dict[str, Any]],
    ) -> dict[str, object]:
        fallback = self._build_fallback(overlay_eval)
        response = self._llm.complete_json(
            system_prompt=(
                "You are a bank compliance policy-conflict specialist. "
                "Review only the provided case facts, jurisdiction overlays, and grounded retrieval traces. "
                "Return concise reviewer-ready summaries in JSON. Do not invent controls or sources."
            ),
            user_payload={
                "case_id": fixture.get("case_id"),
                "jurisdictions": fixture.get("jurisdictions", []),
                "policy_checks": fixture.get("policy_checks", []),
                "policy_overlays": fixture.get("policy_overlays", []),
                "seed_precedence_summary": overlay_eval.get("precedence_summary", []),
                "trace_citations": [trace.get("returned_citations", []) for trace in traces],
            },
            response_model=_PolicyConflictResponse,
            telemetry_context=_llm_telemetry_context(
                agent_name=self.descriptor.agent_name,
                prompt_version=self.prompt_version,
                fixture=fixture,
                operation="policy_conflict_analysis",
            ),
        )
        if response is None:
            return fallback

        return {
            "precedence_summary": response.precedence_summary or fallback["precedence_summary"],
            "overlay_titles": response.overlay_titles or fallback["overlay_titles"],
            "blocking_conflicts": response.blocking_conflicts,
        }

    def _build_fallback(self, overlay_eval: dict[str, object]) -> dict[str, object]:
        precedence_summary = [str(item) for item in overlay_eval.get("precedence_summary", [])]
        return {
            "precedence_summary": precedence_summary,
            "overlay_titles": [str(item) for item in overlay_eval.get("overlay_titles", [])],
            "blocking_conflicts": [
                item
                for item in precedence_summary
                if "Stricter-rule" in item or "strictest" in item.lower()
            ],
        }


class EvidenceSufficiencyAgent:
    descriptor = AgentDescriptor(
        agent_name="EvidenceSufficiencyAgent",
        role="assessment",
        capabilities=[
            AgentCapability(name="evidence_gap_review", description="Determines whether the current package is complete enough to finalize the case review."),
            AgentCapability(name="advisor_questions", description="Produces reviewer-visible missing evidence and follow-up questions."),
        ],
    )

    def __init__(self, llm_client: AzureOpenAIJsonClient | None = None) -> None:
        self._llm = llm_client or AzureOpenAIJsonClient()

    @property
    def model_name(self) -> str:
        return self._llm.deployment_name

    @property
    def prompt_version(self) -> str:
        return "proposal-assessment-gpt-v1" if self._llm.configured else "proposal-assessment-af-v1"

    def analyze(self, fixture: dict[str, object]) -> dict[str, object]:
        fallback = self._build_fallback(fixture)
        response = self._llm.complete_json(
            system_prompt=(
                "You are a bank compliance evidence reviewer. "
                "Review the provided intake package and determine whether the evidence set is complete enough "
                "for a final approval recommendation. Return a JSON object only, and keep the missing evidence list grounded in the provided package."
            ),
            user_payload={
                "case_id": fixture.get("case_id"),
                "client": fixture.get("client"),
                "product": fixture.get("product"),
                "jurisdictions": fixture.get("jurisdictions", []),
                "required_evidence": fixture.get("required_evidence", []),
                "seed_missing_evidence": fixture.get("missing_evidence", []),
            },
            response_model=_EvidenceSufficiencyResponse,
            telemetry_context=_llm_telemetry_context(
                agent_name=self.descriptor.agent_name,
                prompt_version=self.prompt_version,
                fixture=fixture,
                operation="evidence_sufficiency_analysis",
            ),
        )
        if response is None:
            return fallback

        missing_evidence = response.missing_evidence or fallback["missing_evidence"]
        return {
            "missing_evidence": missing_evidence,
            "evidence_ready": bool(response.evidence_ready) and len(missing_evidence) == 0,
            "open_questions": response.open_questions or missing_evidence,
        }

    def _build_fallback(self, fixture: dict[str, object]) -> dict[str, object]:
        missing_evidence = [str(item) for item in fixture.get("missing_evidence", [])]
        return {
            "missing_evidence": missing_evidence,
            "evidence_ready": len(missing_evidence) == 0,
            "open_questions": list(missing_evidence),
        }


class RiskAssessmentAgent:
    descriptor = AgentDescriptor(
        agent_name="RiskAssessmentAgent",
        role="assessment",
        capabilities=[
            AgentCapability(name="risk_scoring", description="Evaluates proposal facts against active rules, overlays, and data-transfer constraints."),
            AgentCapability(name="missing_evidence", description="Returns reviewer-visible missing evidence and escalation guidance."),
        ],
    )

    def __init__(self, llm_client: AzureOpenAIJsonClient | None = None) -> None:
        self._llm = llm_client or AzureOpenAIJsonClient()

    @property
    def model_name(self) -> str:
        return self._llm.deployment_name

    @property
    def prompt_version(self) -> str:
        return "proposal-assessment-gpt-v1" if self._llm.configured else "proposal-assessment-af-v1"

    def analyze(
        self,
        fixture: dict[str, object],
        precedence_summary: list[str],
    ) -> dict[str, object]:
        fallback = self._build_fallback(fixture, precedence_summary)
        if not self._llm.configured:
            return fallback

        raw_metrics = fixture.get("compliance_metrics", [])
        metrics = fallback["compliance_metrics"]
        manual_review_threshold = int(fixture.get("manual_review_threshold", 75))
        response = self._llm.complete_json(
            system_prompt=(
                "You are the bank compliance risk assessment specialist in a multi-agent case review workflow. "
                "Use the supplied metrics, jurisdiction overlays, evidence gaps, and grounded traces to decide whether the case "
                "can be auto-approved, requires manual review, or must be held for missing evidence. "
                "Return JSON only and keep the decision aligned with the provided approval threshold."
            ),
            user_payload={
                "case_id": fixture.get("case_id"),
                "client": fixture.get("client"),
                "product": fixture.get("product"),
                "jurisdictions": fixture.get("jurisdictions", []),
                "manual_review_threshold": manual_review_threshold,
                "compliance_metrics": raw_metrics,
                "precedence_summary": precedence_summary,
                "policy_checks": fixture.get("policy_checks", []),
                "risk_factors_seed": fixture.get("risk_factors", []),
                "missing_evidence": fixture.get("missing_evidence", []),
                "review_queue_seed": fixture.get("review_queue"),
            },
            response_model=_RiskAssessmentResponse,
            telemetry_context=_llm_telemetry_context(
                agent_name=self.descriptor.agent_name,
                prompt_version=self.prompt_version,
                fixture=fixture,
                operation="risk_assessment_analysis",
            ),
        )
        if response is None:
            return fallback

        aggregate_score = max(0, min(int(response.aggregate_score), 100))
        decision_mode = str(fixture.get("decision_mode", "score")).strip().lower().replace("-", "_")
        missing_evidence = response.missing_evidence or [str(item) for item in fixture.get("missing_evidence", [])]
        approval_mode = _normalize_approval_mode(
            response.approval_mode,
            aggregate_score,
            manual_review_threshold,
            missing_evidence,
            decision_mode=decision_mode,
        )
        requires_human_review = approval_mode == "manual_review"
        recommendation = response.recommendation
        recommendation_title = response.recommendation_title
        recommendation_body = response.recommendation_body
        status = response.status
        review_queue = response.review_queue
        routing_reason = response.routing_reason

        if decision_mode == "manual_review":
            recommendation = str(fixture.get("recommendation", "Manual review required"))
            recommendation_title = str(
                fixture.get("recommendation_title", "Manual Approval Required Before Release")
            )
            recommendation_body = str(
                fixture.get(
                    "recommendation_body",
                    "Reviewer approval is required before the recommendation can be finalized and released.",
                )
            )
            status = str(fixture.get("status", "Awaiting Manual Approval"))
            review_queue = str(fixture.get("review_queue", "Legal and Compliance Queue"))
            routing_reason = (
                "Manual reviewer approval is required because policy complexity, product risk, or cross-border routing "
                f"requires an explicit human sign-off. Current aggregate score is {aggregate_score} against threshold {manual_review_threshold}."
            )

        approval_summary = ApprovalPolicySummary(
            approval_mode=approval_mode,
            aggregate_score=aggregate_score,
            manual_review_threshold=manual_review_threshold,
            requires_human_review=requires_human_review,
            routing_reason=routing_reason,
            decided_by="risk-assessment-agent",
        )

        return {
            "risk_score": aggregate_score,
            "approval_summary": approval_summary,
            "compliance_metrics": metrics,
            "risk_factors": response.risk_factors or [str(item) for item in fixture.get("risk_factors", [])],
            "missing_evidence": missing_evidence,
            "recommendation": recommendation,
            "recommendation_title": recommendation_title,
            "recommendation_body": recommendation_body,
            "status": status,
            "review_queue": review_queue,
            "requires_human_review": requires_human_review,
            "approval_mode": approval_mode,
            "precedence_summary": precedence_summary,
        }

    def _build_fallback(
        self,
        fixture: dict[str, object],
        precedence_summary: list[str],
    ) -> dict[str, object]:
        raw_metrics = fixture.get("compliance_metrics", [])
        manual_review_threshold = int(fixture.get("manual_review_threshold", 75))
        metrics: list[ComplianceMetricScore] = []
        total_weight = 0
        weighted_total = 0.0
        for item in raw_metrics if isinstance(raw_metrics, list) else []:
            score = int(item["score"])
            weight = int(item["weight"])
            weighted_score = round(score * weight / 100, 2)
            metric = ComplianceMetricScore(
                metric_id=str(item["metric_id"]),
                title=str(item["title"]),
                category=str(item["category"]),
                score=score,
                weight=weight,
                weighted_score=weighted_score,
                threshold_breach=score >= manual_review_threshold,
                rationale=str(item["rationale"]),
            )
            metrics.append(metric)
            total_weight += weight
            weighted_total += score * weight

        aggregate_score = int(round(weighted_total / total_weight)) if total_weight else int(fixture.get("risk_score", 0))
        decision_mode = str(fixture.get("decision_mode", "score"))
        requires_human_review = decision_mode == "manual_review" or (
            aggregate_score >= manual_review_threshold and decision_mode != "hold"
        )

        if decision_mode == "hold":
            approval_mode = "evidence_hold"
            recommendation = str(fixture.get("recommendation", "Collect missing documents"))
            recommendation_title = str(fixture.get("recommendation_title", "Pause Until Evidence Package Is Complete"))
            recommendation_body = str(fixture.get("recommendation_body", "The case remains paused pending a complete evidence package."))
            status = str(fixture.get("status", "Awaiting Evidence"))
            review_queue = str(fixture.get("review_queue", "Advisor Controls"))
            routing_reason = (
                f"Assessment is paused because {len(fixture.get('missing_evidence', []))} required evidence item(s) "
                "are missing from the package."
            )
        elif decision_mode == "manual_review":
            approval_mode = "manual_review"
            recommendation = str(fixture.get("recommendation", "Manual review required"))
            recommendation_title = str(
                fixture.get("recommendation_title", "Manual Approval Required Before Release")
            )
            recommendation_body = str(
                fixture.get(
                    "recommendation_body",
                    "Reviewer approval is required before the recommendation can be finalized and released.",
                )
            )
            status = str(fixture.get("status", "Awaiting Manual Approval"))
            review_queue = str(fixture.get("review_queue", "Legal and Compliance Queue"))
            routing_reason = (
                "Manual reviewer approval is required because policy complexity, product risk, or cross-border routing "
                f"requires an explicit human sign-off. Current aggregate score is {aggregate_score} against threshold {manual_review_threshold}."
            )
        elif requires_human_review:
            approval_mode = "manual_review"
            recommendation = str(fixture.get("recommendation", "Manual review required"))
            recommendation_title = str(
                fixture.get("recommendation_title", "Manual Approval Required Above Compliance Threshold")
            )
            recommendation_body = str(
                fixture.get(
                    "recommendation_body",
                    f"Aggregate compliance score {aggregate_score} exceeds the manual review threshold of {manual_review_threshold}.",
                )
            )
            status = str(fixture.get("status", "Awaiting Manual Approval"))
            review_queue = str(fixture.get("review_queue", "Legal and Compliance Queue"))
            routing_reason = (
                f"Aggregate compliance score {aggregate_score} is above the manual review threshold "
                f"of {manual_review_threshold}."
            )
        else:
            approval_mode = "auto_approved"
            recommendation = str(fixture.get("recommendation", "Auto-approved"))
            recommendation_title = str(
                fixture.get("recommendation_title", "Auto Approved Within Policy Threshold")
            )
            recommendation_body = str(
                fixture.get(
                    "recommendation_body",
                    f"Aggregate compliance score {aggregate_score} is below the manual review threshold of {manual_review_threshold}.",
                )
            )
            status = str(fixture.get("status", "Auto Approved"))
            review_queue = "System Auto Approval"
            routing_reason = (
                f"Aggregate compliance score {aggregate_score} is below the manual review threshold "
                f"of {manual_review_threshold}, so the case can be auto-approved."
            )

        approval_summary = ApprovalPolicySummary(
            approval_mode=approval_mode,
            aggregate_score=aggregate_score,
            manual_review_threshold=manual_review_threshold,
            requires_human_review=requires_human_review,
            routing_reason=routing_reason,
            decided_by="risk-assessment-agent",
        )

        return {
            "risk_score": aggregate_score,
            "approval_summary": approval_summary,
            "compliance_metrics": metrics,
            "risk_factors": list(fixture["risk_factors"]),
            "missing_evidence": list(fixture["missing_evidence"]),
            "recommendation": recommendation,
            "recommendation_title": recommendation_title,
            "recommendation_body": recommendation_body,
            "status": status,
            "review_queue": review_queue,
            "requires_human_review": requires_human_review,
            "approval_mode": approval_mode,
            "precedence_summary": precedence_summary,
        }


class RecommendationAggregatorAgent:
    descriptor = AgentDescriptor(
        agent_name="RecommendationAggregatorAgent",
        role="assessment",
        capabilities=[
            AgentCapability(name="cross_specialist_fan_in", description="Synthesizes specialist outputs into one reviewer-facing recommendation package."),
            AgentCapability(name="finding_generation", description="Generates normalized findings and human-review reasons from specialist outputs."),
        ],
    )

    def __init__(self, llm_client: AzureOpenAIJsonClient | None = None) -> None:
        self._llm = llm_client or AzureOpenAIJsonClient()

    @property
    def model_name(self) -> str:
        return self._llm.deployment_name

    @property
    def prompt_version(self) -> str:
        return "proposal-assessment-gpt-v1" if self._llm.configured else "proposal-assessment-af-v1"

    def analyze(
        self,
        fixture: dict[str, object],
        policy_conflict: dict[str, object],
        evidence_sufficiency: dict[str, object],
        risk_assessment: dict[str, object],
        citations: list[str],
    ) -> dict[str, object]:
        fallback = self._build_fallback(policy_conflict, evidence_sufficiency, risk_assessment, citations)
        response = self._llm.complete_json(
            system_prompt=(
                "You are the recommendation aggregator in a bank compliance review workflow. "
                "Fan in the specialist outputs and produce one grounded recommendation package plus concise normalized findings. "
                "Return a JSON object only and do not invent citations or evidence."
            ),
            user_payload={
                "case_id": fixture.get("case_id"),
                "policy_conflict": policy_conflict,
                "evidence_sufficiency": evidence_sufficiency,
                "risk_assessment": risk_assessment,
                "citations": citations,
            },
            response_model=_RecommendationAggregationResponse,
            telemetry_context=_llm_telemetry_context(
                agent_name=self.descriptor.agent_name,
                prompt_version=self.prompt_version,
                fixture=fixture,
                operation="recommendation_aggregation",
            ),
        )
        if response is None:
            return fallback

        findings = [
            AssessmentFinding(
                finding_id=f"finding-{index}",
                category=item.category,
                severity=item.severity,
                summary=item.summary,
                rationale=item.rationale,
                citations=citations[:2],
                source_agent=item.source_agent,
            ).model_dump()
            for index, item in enumerate(response.findings, start=1)
        ]
        return {
            "recommendation_package": {
                "recommended_action": response.recommended_action,
                "recommended_title": response.recommended_title,
                "recommended_body": response.recommended_body,
                "approval_mode": response.approval_mode,
                "confidence_score": round(min(max(response.confidence_score, 0.35), 0.97), 2),
                "human_review_reasons": response.human_review_reasons,
                "blocking_issues": response.blocking_issues or list(evidence_sufficiency.get("missing_evidence", [])),
                "conditions": response.conditions,
                "citations": citations,
            },
            "findings": findings or fallback["findings"],
        }

    def _build_fallback(
        self,
        policy_conflict: dict[str, object],
        evidence_sufficiency: dict[str, object],
        risk_assessment: dict[str, object],
        citations: list[str],
    ) -> dict[str, object]:
        confidence_score = round(min(max(int(risk_assessment["risk_score"]) / 100, 0.35), 0.97), 2)
        recommendation_package = {
            "recommended_action": str(risk_assessment["recommendation"]),
            "recommended_title": str(risk_assessment["recommendation_title"]),
            "recommended_body": str(risk_assessment["recommendation_body"]),
            "approval_mode": str(risk_assessment["approval_mode"]),
            "confidence_score": confidence_score,
            "human_review_reasons": (
                [str(risk_assessment["recommendation_body"]), *[str(item) for item in risk_assessment["missing_evidence"]]]
                if risk_assessment["requires_human_review"] or risk_assessment["approval_mode"] == "evidence_hold"
                else []
            ),
            "blocking_issues": [str(item) for item in risk_assessment["missing_evidence"]],
            "conditions": [str(item) for item in risk_assessment["risk_factors"][:2]],
            "citations": citations,
        }
        findings: list[dict[str, object]] = []
        for index, factor in enumerate(risk_assessment["risk_factors"], start=1):
            findings.append(
                AssessmentFinding(
                    finding_id=f"finding-{index}",
                    category="risk-factor",
                    severity=str(factor).split(":")[0].lower(),
                    summary=str(factor),
                    rationale=str(factor),
                    citations=citations[:2],
                    source_agent="RiskAssessmentAgent",
                ).model_dump()
            )
        for index, item in enumerate(evidence_sufficiency["missing_evidence"], start=1):
            findings.append(
                AssessmentFinding(
                    finding_id=f"missing-evidence-{index}",
                    category="missing-evidence",
                    severity="warning",
                    summary=str(item),
                    rationale="Reviewer-visible evidence gap identified before final recommendation.",
                    citations=citations[:1],
                    source_agent="EvidenceSufficiencyAgent",
                ).model_dump()
            )
        for index, item in enumerate(policy_conflict.get("blocking_conflicts", []), start=1):
            findings.append(
                AssessmentFinding(
                    finding_id=f"policy-conflict-{index}",
                    category="policy-conflict",
                    severity="high",
                    summary=str(item),
                    rationale="A stricter or blocking overlay takes precedence in the current jurisdiction stack.",
                    citations=citations[:2],
                    source_agent="PolicyConflictAgent",
                ).model_dump()
            )
        return {
            "recommendation_package": recommendation_package,
            "findings": findings,
        }


class DocumentGenerationAgent:
    descriptor = AgentDescriptor(
        agent_name="DocumentGenerationAgent",
        role="assessment",
        capabilities=[
            AgentCapability(name="memo_generation", description="Drafts reviewer-facing memo, checklist, and advisor summary with grounded citations."),
            AgentCapability(name="draft_labeling", description="Labels generated artifacts as draft and preserves citations."),
        ],
    )

    def __init__(self, llm_client: AzureOpenAIJsonClient | None = None) -> None:
        self._llm = llm_client or AzureOpenAIJsonClient()

    @property
    def model_name(self) -> str:
        return self._llm.deployment_name

    @property
    def prompt_version(self) -> str:
        return "proposal-assessment-gpt-v1" if self._llm.configured else "proposal-assessment-af-v1"

    def analyze(
        self,
        fixture: dict[str, object],
        risk: dict[str, object],
        citations: list[str],
    ) -> dict[str, object]:
        fallback = self._build_fallback(fixture, risk, citations)
        response = self._llm.complete_json(
            system_prompt=(
                "You are the documentation specialist in a bank compliance workflow. "
                "Draft a reviewer memo, execution checklist, and advisor summary grounded in the supplied recommendation and citations. "
                "Return a JSON object only. Keep all three concise and operationally precise."
            ),
            user_payload={
                "case_id": fixture.get("case_id"),
                "client": fixture.get("client"),
                "product": fixture.get("product"),
                "recommendation": risk,
                "generated_document_titles": fixture.get("generated_documents", {}),
                "citations": citations,
            },
            response_model=_DocumentGenerationResponse,
            temperature=0.3,
            telemetry_context=_llm_telemetry_context(
                agent_name=self.descriptor.agent_name,
                prompt_version=self.prompt_version,
                fixture=fixture,
                operation="document_generation",
            ),
        )
        if response is None:
            return fallback

        return {
            "memo": {
                "title": response.memo.title,
                "body": response.memo.body,
                "citations": citations,
            },
            "checklist": {
                "title": response.checklist.title,
                "body": response.checklist.body,
                "citations": citations,
            },
            "advisor_summary": {
                "title": response.advisor_summary.title,
                "body": response.advisor_summary.body,
                "citations": citations[:2],
            },
        }

    def _build_fallback(
        self,
        fixture: dict[str, object],
        risk: dict[str, object],
        citations: list[str],
    ) -> dict[str, object]:
        approval_summary = risk["approval_summary"]
        approval_mode = str(risk["approval_mode"])
        risk_score = int(risk["risk_score"])
        threshold = approval_summary.manual_review_threshold
        generated = fixture.get("generated_documents", {})
        memo_title = generated.get("memo", {}).get("title", "Compliance decision memo")
        checklist_title = generated.get("checklist", {}).get("title", "Execution control checklist")
        advisor_title = generated.get("advisor_summary", {}).get("title", "Advisor-facing summary")

        if approval_mode == "manual_review":
            memo_body = (
                f"Draft only. Aggregate compliance score {risk_score} exceeds the manual review threshold "
                f"of {threshold}. {risk['recommendation_body']}"
            )
            checklist_body = (
                "Draft only. Hold execution, route the case to legal and compliance, confirm supporting evidence, "
                "and capture reviewer sign-off before release."
            )
            advisor_body = (
                f"Manual approval is required because the case scored {risk_score} against a threshold of {threshold}. "
                "Do not proceed until reviewer clearance is recorded."
            )
        elif approval_mode == "auto_approved":
            memo_body = (
                f"Generated automatically. Aggregate compliance score {risk_score} is below the manual review threshold "
                f"of {threshold}. {risk['recommendation_body']}"
            )
            checklist_body = (
                "Generated automatically. Capture the assessment package, attach the final client-facing disclosure set, "
                "and file the auto-approval evidence bundle."
            )
            advisor_body = (
                f"The case was auto-approved at score {risk_score} under the threshold of {threshold}. "
                "You may proceed using the generated compliance package."
            )
        else:
            memo_body = (
                f"Draft only. Aggregate compliance score is {risk_score}. "
                f"{risk['recommendation_body']}"
            )
            checklist_body = (
                "Draft only. Complete the missing evidence package before the assessment can be finalized."
            )
            advisor_body = "The case remains paused until the required evidence package is complete."

        return {
            "memo": {
                "title": memo_title,
                "body": memo_body,
                "citations": citations,
            },
            "checklist": {
                "title": checklist_title,
                "body": checklist_body,
                "citations": citations,
            },
            "advisor_summary": {
                "title": advisor_title,
                "body": advisor_body,
                "citations": citations[:2],
            },
        }

    def finalize(
        self,
        workspace: CaseWorkspacePayload,
        action: str,
        comment: str,
    ) -> list[GeneratedArtifactSummary]:
        final_label = {
            "approve_with_conditions": "Final - Approved with Conditions",
            "provide_information": "Draft - Awaiting Advisor Input",
            "escalate_to_legal": "Final - Escalated for Manual Review",
            "reject_case": "Final - Rejected",
        }[action]
        decision_summary = {
            "approve_with_conditions": "The case was approved with conditions after reviewer confirmation.",
            "provide_information": "The reviewer requested additional evidence before final approval.",
            "escalate_to_legal": "The reviewer escalated the case for additional legal review.",
            "reject_case": "The reviewer rejected the proposal.",
        }[action]

        finalized: list[GeneratedArtifactSummary] = []
        for artifact in workspace.generated_documents:
            finalized.append(
                artifact.model_copy(
                    update={
                        "draft_label": final_label,
                        "body": f"{decision_summary} Reviewer note: {comment} {artifact.body}",
                    }
                )
            )
        return finalized


def _normalize_approval_mode(
    raw_mode: str,
    aggregate_score: int,
    manual_review_threshold: int,
    missing_evidence: list[str],
    *,
    decision_mode: str = "score",
) -> str:
    normalized = str(raw_mode).strip().lower().replace("-", "_")
    if decision_mode == "manual_review":
        return "manual_review"
    if decision_mode == "hold":
        return "evidence_hold"
    if normalized in {"auto_approved", "manual_review", "evidence_hold"}:
        return normalized
    if missing_evidence:
        return "evidence_hold"
    if aggregate_score >= manual_review_threshold:
        return "manual_review"
    return "auto_approved"
