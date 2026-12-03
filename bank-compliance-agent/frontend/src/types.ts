export type Tone = "danger" | "warning" | "info" | "primary" | "success" | "neutral";
export type Severity = "critical" | "high" | "medium" | "low";

export interface MetricCard {
  title: string;
  value: number;
  delta: string;
  tone: Tone;
}

export interface AlertItem {
  id: string;
  title: string;
  severity: Severity;
  jurisdiction: string;
  area: string;
  timestamp: string;
}

export interface WorkflowCard {
  id: string;
  title: string;
  jurisdiction: string;
  age: string;
}

export interface WorkflowColumn {
  id: string;
  title: string;
  count: number;
  items: WorkflowCard[];
}

export interface SourceHealthRow {
  jurisdiction: string;
  status: string;
  freshness: string;
  failures: number;
  parser: string;
  last_successful_fetch: string;
  source_count: number;
}

export interface IdentityContextSummary {
  user_id: string;
  display_name: string;
  auth_mode: string;
  roles: string[];
  jurisdictions: string[];
  region: string;
}

export interface AuthSessionResponse {
  user: IdentityContextSummary;
  expires_at: string;
}

export interface RegionalBoundarySummary {
  boundary_id: string;
  region: string;
  data_classification: string;
  residency_status: string;
  storage_account: string;
  knowledge_base: string;
  cross_region_policy: string;
}

export interface WorkflowHealthSummary {
  workflow_name: string;
  healthy_runs: number;
  retrying_runs: number;
  stuck_runs: number;
  timeout_budget_minutes: number;
  replay_ready: boolean;
}

export interface SlaAlarmSummary {
  alarm_id: string;
  scope: string;
  severity: Severity;
  status: string;
  summary: string;
  owner: string;
  due_by: string;
}

export interface FeatureFlagSummary {
  flag_key: string;
  category: string;
  description: string;
  enabled: boolean;
  kill_switch_ready: boolean;
  updated_at: string;
}

export interface RetrievalPartitionSummary {
  knowledge_base_id: string;
  region: string;
  jurisdictions: string[];
  status: string;
  identity_mode: string;
  fallback_mode: string;
}

export interface RetrievalHealthSummary {
  foundry_mode: "available" | "restricted" | "unavailable";
  fallback_ready: boolean;
  identity_propagation: string;
  permission_guardrails: string[];
  partitions: RetrievalPartitionSummary[];
  last_fallback_drill_at?: string | null;
  last_fallback_result?: string | null;
}

export interface CompatibilityCheckSummary {
  component: string;
  pinned_version: string;
  status: string;
  notes: string;
}

export interface RollbackStatusSummary {
  live_transport: string;
  fallback_mode: string;
  rollback_ready: boolean;
  rehearsed_at?: string | null;
  notes: string;
}

export interface PilotReadinessPayload {
  viewer: IdentityContextSummary;
  operational_metrics: MetricCard[];
  regional_boundaries: RegionalBoundarySummary[];
  workflow_health: WorkflowHealthSummary[];
  source_health: SourceHealthRow[];
  sla_alarms: SlaAlarmSummary[];
  retrieval_health: RetrievalHealthSummary;
  feature_flags: FeatureFlagSummary[];
  model_governance: DetailSection[];
  pilot_runbooks: DetailSection[];
  ag_ui_compatibility: CompatibilityCheckSummary[];
  rollback_status: RollbackStatusSummary;
}

export interface FeatureFlagUpdateResponse {
  flag_key: string;
  enabled: boolean;
  updated_at: string;
}

export interface FallbackDrillResponse {
  source_id: string;
  workflow_run_id: string;
  retrieval_modes: string[];
  restored_mode: "available" | "restricted" | "unavailable";
  rehearsed_at: string;
}

export interface AgUiRollbackResponse {
  session_id: string;
  workflow_run_id: string;
  transport_before: string;
  transport_after: string;
  fallback_mode: string;
  rehearsed_at: string;
}

export interface ExposureBar {
  label: string;
  value: number;
  tone: Tone;
}

export interface ImpactMetric {
  label: string;
  value: number;
  tone: Tone;
}

export interface OverviewPayload {
  metrics: MetricCard[];
  alerts: AlertItem[];
  workflow_board: WorkflowColumn[];
  source_health: SourceHealthRow[];
  exposure_by_region: ExposureBar[];
  impact_metrics: ImpactMetric[];
}

export interface WorkflowStep {
  name: string;
  executor_type: string;
  executor_name: string;
  status: string;
  started_at: string;
  ended_at?: string | null;
  output_ref?: string | null;
  error_message?: string | null;
}

export interface WorkflowGraphNode {
  node_id: string;
  label: string;
  node_type: string;
  executor_name: string;
  status: string;
  detail: string;
  x: number;
  y: number;
}

export interface WorkflowGraphEdge {
  edge_id: string;
  source: string;
  target: string;
  label?: string | null;
  edge_type: string;
  status: string;
}

export interface WorkflowSummary {
  workflow_run_id: string;
  workflow_name: string;
  business_key: string;
  status: string;
  current_stage: string;
  percent_complete: number;
  started_at: string;
  ended_at?: string | null;
  errors: string[];
  steps: WorkflowStep[];
  agent_outputs: string[];
  graph_nodes: WorkflowGraphNode[];
  graph_edges: WorkflowGraphEdge[];
  active_path: string[];
  pending_checkpoint_id?: string | null;
  latest_request_id?: string | null;
}

export interface DetailSection {
  title: string;
  body: string;
}

export interface EvidenceItem {
  id: string;
  title: string;
  body: string;
}

export interface TranslationArtifactSummary {
  artifact_id: string;
  source_language: string;
  target_language: string;
  engine_version: string;
  confidence: number;
  storage_uri: string;
}

export interface RetrievalTraceSummary {
  trace_id: string;
  query: string;
  knowledge_base: string;
  mode: string;
  permissions_mode: string;
  returned_citations: string[];
  linked_workflow_run_id: string;
  source_agent?: string | null;
  query_purpose?: string | null;
}

export interface SourceScheduleStatus {
  source_id: string;
  source_name: string;
  cadence: string;
  retry_state: string;
  last_run_at?: string | null;
  next_run_at?: string | null;
  latest_fingerprint?: string | null;
  last_document_id?: string | null;
}

export interface WorkflowInterruptSummary {
  interrupt_id: string;
  queue: string;
  status: string;
  message: string;
  candidate_rule_id: string;
  resume_token: string;
  reviewer_response?: string | null;
  resolved_at?: string | null;
}

export interface AssessmentInterruptSummary {
  interrupt_id: string;
  queue: string;
  status: string;
  message: string;
  case_id: string;
  resume_token: string;
  interrupt_type: string;
  allowed_actions: string[];
  resume_step?: string | null;
  request_id?: string | null;
  checkpoint_id?: string | null;
  approval_payload?: Record<string, unknown> | null;
  reviewer_response?: string | null;
  resolved_at?: string | null;
}

export interface DecisionHistoryEntry {
  decision: string;
  actor: string;
  decided_at: string;
  comment: string;
  decision_basis?: string | null;
  interrupt_id?: string | null;
}

export interface RegulatoryUpdateListItem {
  id: string;
  source_id: string;
  regulator: string;
  jurisdiction: string;
  title: string;
  severity: Severity;
  status: string;
  confidence: number;
  attachments: number;
  detected_at: string;
  effective_date: string;
  workflow_run_id: string;
  conflict_count: number;
}

export interface RegulatoryUpdateDetail {
  id: string;
  source_id: string;
  regulator: string;
  jurisdiction: string;
  title: string;
  severity: Severity;
  status: string;
  confidence: number;
  detected_at: string;
  effective_date: string;
  attachments: number;
  summary_sections: DetailSection[];
  evidence_sections: EvidenceItem[];
  retrieval_traces: RetrievalTraceSummary[];
  translation_artifacts: TranslationArtifactSummary[];
  conflict_flags: string[];
  source_status: SourceScheduleStatus;
  candidate_rule_ids: string[];
  live_session_id: string;
  actions: string[];
  workflow_run_id: string;
}

export interface CaseQueueItem {
  id: string;
  client: string;
  product: string;
  jurisdictions: string[];
  risk_score: number;
  stage: string;
  sla: string;
  owner: string;
  recommendation: string;
  assessment_id?: string | null;
  missing_evidence_count: number;
  escalation_level?: string | null;
  live_session_id?: string | null;
}

export interface LabeledBulletGroup {
  title: string;
  items: string[];
}

export interface CaseEvidenceSummary {
  evidence_id: string;
  title: string;
  evidence_type: string;
  status: string;
  citation_id?: string | null;
  storage_uri?: string | null;
}

export interface JurisdictionApplicability {
  jurisdiction: string;
  applicability: string;
  precedence: string;
  rationale: string;
}

export interface GeneratedArtifactSummary {
  artifact_id: string;
  title: string;
  artifact_type: string;
  draft_label: string;
  body: string;
  citations: string[];
}

export interface AssessmentFinding {
  finding_id: string;
  category: string;
  severity: string;
  summary: string;
  rationale: string;
  citations: string[];
  source_agent: string;
}

export interface AgentExecutionSummary {
  agent_name: string;
  status: string;
  started_at: string;
  ended_at?: string | null;
  confidence_score?: number | null;
  model_name?: string | null;
  prompt_version?: string | null;
  input_refs: string[];
  output_ref?: string | null;
}

export interface ComplianceMetricScore {
  metric_id: string;
  title: string;
  category: string;
  score: number;
  weight: number;
  weighted_score: number;
  threshold_breach: boolean;
  rationale: string;
}

export interface ApprovalPolicySummary {
  approval_mode: string;
  aggregate_score: number;
  manual_review_threshold: number;
  requires_human_review: boolean;
  routing_reason: string;
  decided_by: string;
  confidence_score?: number | null;
  decision_basis?: string | null;
  human_review_reasons: string[];
}

export interface RecommendationPackage {
  recommended_action: string;
  recommended_title: string;
  recommended_body: string;
  approval_mode: string;
  confidence_score: number;
  human_review_reasons: string[];
  blocking_issues: string[];
  conditions: string[];
  citations: string[];
}

export interface CaseWorkspacePayload {
  case: CaseQueueItem;
  status: string;
  recommendation_title: string;
  recommendation_body: string;
  left_column: LabeledBulletGroup[];
  center_column: LabeledBulletGroup[];
  right_column: LabeledBulletGroup[];
  footer_actions: string[];
  linked_workflow_run_id: string;
  linked_assessment_id: string;
  live_session_id: string;
  intake_sections: LabeledBulletGroup[];
  jurisdiction_applicability: JurisdictionApplicability[];
  missing_evidence: string[];
  risk_factors: string[];
  evidence_package: CaseEvidenceSummary[];
  grounded_citations: EvidenceItem[];
  retrieval_traces: RetrievalTraceSummary[];
  compliance_metrics: ComplianceMetricScore[];
  approval_summary?: ApprovalPolicySummary | null;
  generated_documents: GeneratedArtifactSummary[];
  decision_history: DecisionHistoryEntry[];
  review_interrupt?: AssessmentInterruptSummary | null;
  escalation_targets: string[];
  assessment_findings: AssessmentFinding[];
  agent_executions: AgentExecutionSummary[];
  recommendation_package?: RecommendationPackage | null;
  open_questions: string[];
  workflow_graph_ref?: string | null;
}

export interface ProposalSubmissionRequest {
  client: string;
  product: string;
  jurisdictions: string[];
  advisor: string;
  owner: string;
  booking_entity: string;
  distribution_route: string;
  target_launch_window: string;
  proposal_summary: string;
  term_sheet_attached: boolean;
  investor_classification_attached: boolean;
  data_transfer_map_attached: boolean;
  transfer_regions: string[];
}

export interface ProposalSubmissionResponse {
  case_id: string;
  workflow_run_id: string;
  assessment_id: string;
  status: string;
}

export interface CandidateRuleListItem {
  id: string;
  update_id: string;
  workflow_run_id: string;
  title: string;
  jurisdiction: string;
  severity: Severity;
  status: string;
  confidence: number;
  effective_date: string;
  review_queue: string;
  impacted_products: string[];
  conflict_flags: string[];
  retrieval_trace_count: number;
}

export interface CandidateRuleReviewPayload {
  rule: CandidateRuleListItem;
  policy_checks: string[];
  reviewer_notes: string;
  source_citations: EvidenceItem[];
  retrieval_evidence: RetrievalTraceSummary[];
  translation_artifacts: TranslationArtifactSummary[];
  conflict_flags: string[];
  normalized_logic: string[];
  version_comparison: Array<Record<string, string>>;
  agent_rationale: DetailSection[];
  decision_history: DecisionHistoryEntry[];
  interrupt?: WorkflowInterruptSummary | null;
  live_session_id: string;
  available_decisions: string[];
}

export interface ImpactCaseRow {
  case_id: string;
  reason: string;
  severity: Severity;
  owner: string;
  due_date: string;
  alert_id: string;
  rule_version_id: string;
}

export interface ImpactPortfolioRow {
  portfolio_id: string;
  portfolio_name: string;
  jurisdiction: string;
  severity: Severity;
  owner: string;
  exposure_amount: string;
  due_date: string;
  alert_id: string;
  rule_version_id: string;
}

export interface ImpactAlertRow {
  alert_id: string;
  title: string;
  severity: Severity;
  status: string;
  owner: string;
  jurisdiction: string;
  domain: string;
  rule_version_id: string;
  impacted_entities: number;
  due_date: string;
  summary: string;
}

export interface NotificationDeliverySummary {
  notification_id: string;
  alert_id: string;
  channel: string;
  recipient: string;
  status: string;
  sent_at: string;
}

export interface RemediationItem {
  task_id: string;
  title: string;
  owner: string;
  due_date: string;
  status: string;
  related_alert_id: string;
  related_entity_type: string;
  related_entity_id: string;
  sla_label: string;
}

export interface ImpactPayload {
  metrics: MetricCard[];
  severity_trend: Array<{ day: string; critical: number; high: number }>;
  geographic_exposure: ExposureBar[];
  alert_feed: ImpactAlertRow[];
  impacted_cases: ImpactCaseRow[];
  impacted_portfolios: ImpactPortfolioRow[];
  remediation_items: RemediationItem[];
  severity_taxonomy: DetailSection[];
  fast_path_domains: string[];
  retrieval_traces: RetrievalTraceSummary[];
  notifications: NotificationDeliverySummary[];
  linked_workflow_run_id: string;
  live_session_id: string;
}

export interface AuditEvent {
  id: string;
  event_type: string;
  timestamp: string;
  actor: string;
  summary: string;
  entity_type: string;
  entity_id: string;
  evidence_refs: string[];
}

export interface AuditPayload {
  entity_type: string;
  entity_id: string;
  timeline: AuditEvent[];
  related_rule_versions: string[];
  evidence_uris: string[];
}

export type AgUiEventKind = "workflow" | "agent" | "approval";
export type AgUiSessionStatus = "streaming" | "awaiting_reviewer" | "completed" | "interrupted";

export interface AgUiEvent {
  event_id: string;
  kind: AgUiEventKind;
  status: string;
  title: string;
  detail: string;
  timestamp: string;
  event_ref?: string | null;
}

export interface AgUiSession {
  session_id: string;
  workflow_run_id: string;
  channel: string;
  transport: "ag-ui-stub" | "ag-ui-live";
  fallback_mode: "rest-snapshot";
  status: AgUiSessionStatus;
  events: AgUiEvent[];
  interrupts: Array<WorkflowInterruptSummary | AssessmentInterruptSummary>;
}
