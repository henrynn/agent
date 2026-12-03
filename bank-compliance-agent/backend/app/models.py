from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


Tone = Literal["danger", "warning", "info", "primary", "success", "neutral"]
HealthStatus = Literal["healthy", "lagging", "stable", "failing"]
Severity = Literal["critical", "high", "medium", "low"]
Decision = Literal["approve", "reject", "request_changes", "approve_as_draft", "schedule_activation"]
AssessmentAction = Literal["provide_information", "approve_with_conditions", "escalate_to_legal", "reject_case"]
ImpactAlertAction = Literal["acknowledge", "assign_owner", "close"]
FoundryMode = Literal["available", "restricted", "unavailable"]


class MetricCard(BaseModel):
    title: str
    value: int
    delta: str
    tone: Tone


class AlertItem(BaseModel):
    id: str
    title: str
    severity: Severity
    jurisdiction: str
    area: str
    timestamp: str


class WorkflowCard(BaseModel):
    id: str
    title: str
    jurisdiction: str
    age: str


class WorkflowColumn(BaseModel):
    id: str
    title: str
    count: int
    items: list[WorkflowCard]


class SourceHealthRow(BaseModel):
    jurisdiction: str
    status: HealthStatus
    freshness: str
    failures: int
    parser: str
    last_successful_fetch: str
    source_count: int


class IdentityContextSummary(BaseModel):
    user_id: str
    display_name: str
    auth_mode: str
    roles: list[str]
    jurisdictions: list[str]
    region: str


class AuthLoginRequest(BaseModel):
    username: str
    password: str


class AuthSessionResponse(BaseModel):
    user: IdentityContextSummary
    expires_at: str


class RegionalBoundarySummary(BaseModel):
    boundary_id: str
    region: str
    data_classification: str
    residency_status: str
    storage_account: str
    knowledge_base: str
    cross_region_policy: str


class WorkflowHealthSummary(BaseModel):
    workflow_name: str
    healthy_runs: int
    retrying_runs: int
    stuck_runs: int
    timeout_budget_minutes: int
    replay_ready: bool


class SlaAlarmSummary(BaseModel):
    alarm_id: str
    scope: str
    severity: Severity
    status: str
    summary: str
    owner: str
    due_by: str


class FeatureFlagSummary(BaseModel):
    flag_key: str
    category: str
    description: str
    enabled: bool
    kill_switch_ready: bool
    updated_at: str


class RetrievalPartitionSummary(BaseModel):
    knowledge_base_id: str
    region: str
    jurisdictions: list[str]
    status: str
    identity_mode: str
    fallback_mode: str


class RetrievalHealthSummary(BaseModel):
    foundry_mode: FoundryMode
    fallback_ready: bool
    identity_propagation: str
    permission_guardrails: list[str]
    partitions: list[RetrievalPartitionSummary]
    last_fallback_drill_at: str | None = None
    last_fallback_result: str | None = None


class CompatibilityCheckSummary(BaseModel):
    component: str
    pinned_version: str
    status: str
    notes: str


class RollbackStatusSummary(BaseModel):
    live_transport: str
    fallback_mode: str
    rollback_ready: bool
    rehearsed_at: str | None = None
    notes: str


class PilotReadinessPayload(BaseModel):
    viewer: IdentityContextSummary
    operational_metrics: list[MetricCard]
    regional_boundaries: list[RegionalBoundarySummary]
    workflow_health: list[WorkflowHealthSummary]
    source_health: list[SourceHealthRow]
    sla_alarms: list[SlaAlarmSummary]
    retrieval_health: RetrievalHealthSummary
    feature_flags: list[FeatureFlagSummary]
    model_governance: list[DetailSection]
    pilot_runbooks: list[DetailSection]
    ag_ui_compatibility: list[CompatibilityCheckSummary]
    rollback_status: RollbackStatusSummary


class RegSource(BaseModel):
    source_id: str
    tier: str
    jurisdiction: str
    domain: str
    regulator: str
    section_name: str
    official_domain: str
    section_locator: str
    fetch_frequency: str
    fetch_interval_hours: int
    priority: str
    parse_type: str
    language: str
    is_authoritative: bool
    effective_date_supported: bool
    attachment_expected: bool
    impact_tags: list[str]
    notes: str
    is_active: bool = True


class ExposureBar(BaseModel):
    label: str
    value: int
    tone: Tone


class ImpactMetric(BaseModel):
    label: str
    value: int
    tone: Tone


class OverviewPayload(BaseModel):
    metrics: list[MetricCard]
    alerts: list[AlertItem]
    workflow_board: list[WorkflowColumn]
    source_health: list[SourceHealthRow]
    exposure_by_region: list[ExposureBar]
    impact_metrics: list[ImpactMetric]


class WorkflowStep(BaseModel):
    name: str
    executor_type: str
    executor_name: str
    status: str
    started_at: str
    ended_at: str | None = None
    output_ref: str | None = None
    error_message: str | None = None


class WorkflowGraphNode(BaseModel):
    node_id: str
    label: str
    node_type: str
    executor_name: str
    status: str
    detail: str
    x: int
    y: int


class WorkflowGraphEdge(BaseModel):
    edge_id: str
    source: str
    target: str
    label: str | None = None
    edge_type: str = "default"
    status: str = "idle"


class WorkflowSummary(BaseModel):
    workflow_run_id: str
    workflow_name: str
    business_key: str
    status: str
    current_stage: str
    percent_complete: int
    started_at: str
    ended_at: str | None = None
    errors: list[str] = Field(default_factory=list)
    steps: list[WorkflowStep]
    agent_outputs: list[str]
    graph_nodes: list[WorkflowGraphNode] = Field(default_factory=list)
    graph_edges: list[WorkflowGraphEdge] = Field(default_factory=list)
    active_path: list[str] = Field(default_factory=list)
    pending_checkpoint_id: str | None = None
    latest_request_id: str | None = None


class DetailSection(BaseModel):
    title: str
    body: str


class EvidenceItem(BaseModel):
    id: str
    title: str
    body: str


class TranslationArtifactSummary(BaseModel):
    artifact_id: str
    source_language: str
    target_language: str
    engine_version: str
    confidence: float
    storage_uri: str


class RetrievalTraceSummary(BaseModel):
    trace_id: str
    query: str
    knowledge_base: str
    mode: str
    permissions_mode: str
    returned_citations: list[str]
    linked_workflow_run_id: str
    source_agent: str | None = None
    query_purpose: str | None = None


class SourceScheduleStatus(BaseModel):
    source_id: str
    source_name: str
    cadence: str
    retry_state: str
    last_run_at: str | None = None
    next_run_at: str | None = None
    latest_fingerprint: str | None = None
    last_document_id: str | None = None


class ScheduledJobSummary(BaseModel):
    job_id: str
    job_type: str
    enabled: bool
    schedule_policy: str
    default_interval_minutes: int
    owner: str
    last_dispatched_at: str | None = None
    next_dispatch_at: str | None = None
    last_success_at: str | None = None
    last_status: str | None = None
    capability_boundary: SchedulerCapabilityBoundary | None = None


class ScheduledJobRunSummary(BaseModel):
    job_run_id: str
    job_type: str
    business_key: str
    status: str
    trigger_mode: str
    started_at: str
    ended_at: str | None = None
    idempotency_key: str
    error_message: str | None = None


class SchedulerCapabilityBoundary(BaseModel):
    scope: str
    message: str
    supported_count: int
    unsupported_count: int
    supported_keys: list[str] = Field(default_factory=list)
    unsupported_keys: list[str] = Field(default_factory=list)


class SchedulerDispatchResponse(BaseModel):
    job_type: str
    trigger_mode: str
    dispatched_count: int
    completed_count: int
    failed_count: int
    skipped_count: int
    capability_boundary: SchedulerCapabilityBoundary | None = None
    runs: list[ScheduledJobRunSummary] = Field(default_factory=list)


class WorkflowInterruptSummary(BaseModel):
    interrupt_id: str
    queue: str
    status: str
    message: str
    candidate_rule_id: str
    resume_token: str
    reviewer_response: str | None = None
    resolved_at: str | None = None


class AssessmentInterruptSummary(BaseModel):
    interrupt_id: str
    queue: str
    status: str
    message: str
    case_id: str
    resume_token: str
    interrupt_type: str = "human_review"
    allowed_actions: list[str] = Field(default_factory=list)
    resume_step: str | None = None
    request_id: str | None = None
    checkpoint_id: str | None = None
    approval_payload: dict[str, Any] | None = None
    reviewer_response: str | None = None
    resolved_at: str | None = None


class DecisionHistoryEntry(BaseModel):
    decision: str
    actor: str
    decided_at: str
    comment: str
    decision_basis: str | None = None
    interrupt_id: str | None = None


class RegulatoryUpdateListItem(BaseModel):
    id: str
    source_id: str
    regulator: str
    jurisdiction: str
    title: str
    severity: Severity
    status: str
    confidence: float
    attachments: int
    detected_at: str
    effective_date: str
    workflow_run_id: str
    conflict_count: int = 0


class RegulatoryUpdateDetail(BaseModel):
    id: str
    source_id: str
    regulator: str
    jurisdiction: str
    title: str
    severity: Severity
    status: str
    confidence: float
    detected_at: str
    effective_date: str
    attachments: int
    summary_sections: list[DetailSection]
    evidence_sections: list[EvidenceItem]
    retrieval_traces: list[RetrievalTraceSummary] = Field(default_factory=list)
    translation_artifacts: list[TranslationArtifactSummary] = Field(default_factory=list)
    conflict_flags: list[str] = Field(default_factory=list)
    source_status: SourceScheduleStatus
    candidate_rule_ids: list[str] = Field(default_factory=list)
    live_session_id: str
    actions: list[str]
    workflow_run_id: str


class CaseQueueItem(BaseModel):
    id: str
    client: str
    product: str
    jurisdictions: list[str]
    risk_score: int
    stage: str
    sla: str
    owner: str
    recommendation: str
    assessment_id: str | None = None
    missing_evidence_count: int = 0
    escalation_level: str | None = None
    live_session_id: str | None = None


class LabeledBulletGroup(BaseModel):
    title: str
    items: list[str]


class CaseEvidenceSummary(BaseModel):
    evidence_id: str
    title: str
    evidence_type: str
    status: str
    citation_id: str | None = None
    storage_uri: str | None = None


class JurisdictionApplicability(BaseModel):
    jurisdiction: str
    applicability: str
    precedence: str
    rationale: str


class GeneratedArtifactSummary(BaseModel):
    artifact_id: str
    title: str
    artifact_type: str
    draft_label: str
    body: str
    citations: list[str] = Field(default_factory=list)


class AssessmentContext(BaseModel):
    case_id: str
    assessment_id: str
    workflow_run_id: str
    session_id: str
    submitted_at: str
    client: str
    product: str
    jurisdictions: list[str] = Field(default_factory=list)
    policy_checks: list[str] = Field(default_factory=list)
    required_evidence_ids: list[str] = Field(default_factory=list)
    retrieval_trace_ids: list[str] = Field(default_factory=list)


class PolicyConflictResult(BaseModel):
    precedence_summary: list[str] = Field(default_factory=list)
    overlay_titles: list[str] = Field(default_factory=list)
    blocking_conflicts: list[str] = Field(default_factory=list)


class EvidenceSufficiencyResult(BaseModel):
    missing_evidence: list[str] = Field(default_factory=list)
    evidence_ready: bool = False
    open_questions: list[str] = Field(default_factory=list)


class RiskAssessmentResult(BaseModel):
    risk_score: int
    status: str
    review_queue: str
    approval_mode: str
    requires_human_review: bool
    recommendation: str
    recommendation_title: str
    recommendation_body: str
    risk_factors: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)


class AssessmentFinding(BaseModel):
    finding_id: str
    category: str
    severity: str
    summary: str
    rationale: str
    citations: list[str] = Field(default_factory=list)
    source_agent: str


class AgentExecutionSummary(BaseModel):
    agent_name: str
    status: str
    started_at: str
    ended_at: str | None = None
    confidence_score: float | None = None
    model_name: str | None = None
    prompt_version: str | None = None
    input_refs: list[str] = Field(default_factory=list)
    output_ref: str | None = None


class ComplianceMetricScore(BaseModel):
    metric_id: str
    title: str
    category: str
    score: int
    weight: int
    weighted_score: float
    threshold_breach: bool = False
    rationale: str


class ApprovalPolicySummary(BaseModel):
    approval_mode: str
    aggregate_score: int
    manual_review_threshold: int
    requires_human_review: bool
    routing_reason: str
    decided_by: str
    confidence_score: float | None = None
    decision_basis: str | None = None
    human_review_reasons: list[str] = Field(default_factory=list)


class RecommendationPackage(BaseModel):
    recommended_action: str
    recommended_title: str
    recommended_body: str
    approval_mode: str
    confidence_score: float
    human_review_reasons: list[str] = Field(default_factory=list)
    blocking_issues: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)


class AssessmentReviewRequest(BaseModel):
    request_id: str
    case_id: str
    assessment_id: str
    workflow_run_id: str
    review_queue: str
    recommendation_title: str
    recommendation_body: str
    approval_mode: str
    human_review_reasons: list[str] = Field(default_factory=list)
    blocking_issues: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)


class AssessmentReviewerDecision(BaseModel):
    request_id: str
    action: str
    comment: str


class CaseWorkspacePayload(BaseModel):
    case: CaseQueueItem
    status: str
    recommendation_title: str
    recommendation_body: str
    left_column: list[LabeledBulletGroup]
    center_column: list[LabeledBulletGroup]
    right_column: list[LabeledBulletGroup]
    footer_actions: list[str]
    linked_workflow_run_id: str
    linked_assessment_id: str = ""
    live_session_id: str = ""
    intake_sections: list[LabeledBulletGroup] = Field(default_factory=list)
    jurisdiction_applicability: list[JurisdictionApplicability] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    risk_factors: list[str] = Field(default_factory=list)
    evidence_package: list[CaseEvidenceSummary] = Field(default_factory=list)
    grounded_citations: list[EvidenceItem] = Field(default_factory=list)
    retrieval_traces: list[RetrievalTraceSummary] = Field(default_factory=list)
    compliance_metrics: list[ComplianceMetricScore] = Field(default_factory=list)
    approval_summary: ApprovalPolicySummary | None = None
    generated_documents: list[GeneratedArtifactSummary] = Field(default_factory=list)
    decision_history: list[DecisionHistoryEntry] = Field(default_factory=list)
    review_interrupt: AssessmentInterruptSummary | None = None
    escalation_targets: list[str] = Field(default_factory=list)
    assessment_findings: list[AssessmentFinding] = Field(default_factory=list)
    agent_executions: list[AgentExecutionSummary] = Field(default_factory=list)
    recommendation_package: RecommendationPackage | None = None
    open_questions: list[str] = Field(default_factory=list)
    workflow_graph_ref: str | None = None


class CandidateRuleListItem(BaseModel):
    id: str
    update_id: str
    workflow_run_id: str
    title: str
    jurisdiction: str
    severity: Severity
    status: str
    confidence: float
    effective_date: str
    review_queue: str
    impacted_products: list[str]
    conflict_flags: list[str] = Field(default_factory=list)
    retrieval_trace_count: int = 0


class CandidateRuleReviewPayload(BaseModel):
    rule: CandidateRuleListItem
    policy_checks: list[str]
    reviewer_notes: str
    source_citations: list[EvidenceItem]
    retrieval_evidence: list[RetrievalTraceSummary] = Field(default_factory=list)
    translation_artifacts: list[TranslationArtifactSummary] = Field(default_factory=list)
    conflict_flags: list[str] = Field(default_factory=list)
    normalized_logic: list[str]
    version_comparison: list[dict[str, str]]
    agent_rationale: list[DetailSection] = Field(default_factory=list)
    decision_history: list[DecisionHistoryEntry] = Field(default_factory=list)
    interrupt: WorkflowInterruptSummary | None = None
    live_session_id: str
    available_decisions: list[Decision]


class CandidateRuleDecisionRequest(BaseModel):
    decision: Decision
    comment: str
    effectiveFrom: datetime | None = None


class CandidateRuleDecisionResponse(BaseModel):
    candidate_rule_id: str
    decision: Decision
    status: str
    comment: str
    decided_at: str


class ProposalAssessmentRunRequest(BaseModel):
    case_id: str
    force: bool = False


class ProposalAssessmentRunResponse(BaseModel):
    workflow_run_id: str
    case_id: str
    assessment_id: str
    status: str


class ProposalSubmissionRequest(BaseModel):
    client: str
    product: str
    jurisdictions: list[str]
    advisor: str
    owner: str
    booking_entity: str
    distribution_route: str
    target_launch_window: str
    proposal_summary: str
    term_sheet_attached: bool = True
    investor_classification_attached: bool = False
    data_transfer_map_attached: bool = False
    transfer_regions: list[str] = Field(default_factory=list)


class ProposalSubmissionResponse(BaseModel):
    case_id: str
    workflow_run_id: str
    assessment_id: str
    status: str


class CaseAssessmentDecisionRequest(BaseModel):
    action: AssessmentAction
    comment: str


class CaseAssessmentDecisionResponse(BaseModel):
    case_id: str
    action: AssessmentAction
    status: str
    resumed_at: str


class PortfolioImpactRunRequest(BaseModel):
    rule_version_id: str
    force: bool = False


class PortfolioImpactRunResponse(BaseModel):
    workflow_run_id: str
    rule_version_id: str
    impact_result_id: str
    status: str


class ImpactAlertDecisionRequest(BaseModel):
    action: ImpactAlertAction
    owner: str | None = None
    comment: str


class ImpactAlertDecisionResponse(BaseModel):
    alert_id: str
    action: ImpactAlertAction
    status: str
    owner: str
    acted_at: str


class FeatureFlagUpdateRequest(BaseModel):
    enabled: bool


class FeatureFlagUpdateResponse(BaseModel):
    flag_key: str
    enabled: bool
    updated_at: str


class FallbackDrillRequest(BaseModel):
    source_id: str = "sfc-circulars"


class FallbackDrillResponse(BaseModel):
    source_id: str
    workflow_run_id: str
    retrieval_modes: list[str]
    restored_mode: FoundryMode
    rehearsed_at: str


class AgUiRollbackResponse(BaseModel):
    session_id: str
    workflow_run_id: str
    transport_before: str
    transport_after: str
    fallback_mode: str
    rehearsed_at: str


class ImpactCaseRow(BaseModel):
    case_id: str
    reason: str
    severity: Severity
    owner: str
    due_date: str
    alert_id: str = ""
    rule_version_id: str = ""


class ImpactPortfolioRow(BaseModel):
    portfolio_id: str
    portfolio_name: str
    jurisdiction: str
    severity: Severity
    owner: str
    exposure_amount: str
    due_date: str
    alert_id: str = ""
    rule_version_id: str = ""


class ImpactAlertRow(BaseModel):
    alert_id: str
    title: str
    severity: Severity
    status: str
    owner: str
    jurisdiction: str
    domain: str
    rule_version_id: str
    impacted_entities: int
    due_date: str
    summary: str


class NotificationDeliverySummary(BaseModel):
    notification_id: str
    alert_id: str
    channel: str
    recipient: str
    status: str
    sent_at: str
    attempt_count: int = 1
    last_attempt_at: str | None = None
    next_attempt_at: str | None = None
    purpose: str = "initial"
    reminder_round: int = 0
    error_message: str | None = None


class SeverityTrendPoint(BaseModel):
    day: str
    critical: int
    high: int


class RemediationItem(BaseModel):
    task_id: str
    title: str
    owner: str
    due_date: str
    status: str
    related_alert_id: str = ""
    related_entity_type: str = ""
    related_entity_id: str = ""
    sla_label: str = ""
    escalation_status: str = "normal"
    last_notified_at: str | None = None
    escalated_at: str | None = None


class ImpactPayload(BaseModel):
    metrics: list[MetricCard]
    severity_trend: list[SeverityTrendPoint]
    geographic_exposure: list[ExposureBar]
    alert_feed: list[ImpactAlertRow] = Field(default_factory=list)
    impacted_cases: list[ImpactCaseRow]
    impacted_portfolios: list[ImpactPortfolioRow] = Field(default_factory=list)
    remediation_items: list[RemediationItem]
    severity_taxonomy: list[DetailSection] = Field(default_factory=list)
    fast_path_domains: list[str] = Field(default_factory=list)
    retrieval_traces: list[RetrievalTraceSummary] = Field(default_factory=list)
    notifications: list[NotificationDeliverySummary] = Field(default_factory=list)
    linked_workflow_run_id: str = ""
    live_session_id: str = ""


class AuditEvent(BaseModel):
    id: str
    event_type: str
    timestamp: str
    actor: str
    summary: str
    entity_type: str
    entity_id: str
    evidence_refs: list[str]


class AuditPayload(BaseModel):
    entity_type: str
    entity_id: str
    timeline: list[AuditEvent]
    related_rule_versions: list[str]
    evidence_uris: list[str]
