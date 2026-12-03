from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import UTC, datetime

from .foundry_iq import FoundryIqGateway
from .models import (
    AgUiRollbackResponse,
    AlertItem,
    AuditEvent,
    AuditPayload,
    ImpactAlertDecisionResponse,
    CandidateRuleDecisionResponse,
    CandidateRuleListItem,
    CandidateRuleReviewPayload,
    CaseQueueItem,
    CaseWorkspacePayload,
    ExposureBar,
    FeatureFlagUpdateResponse,
    FallbackDrillResponse,
    ImpactCaseRow,
    ImpactMetric,
    ImpactPayload,
    LabeledBulletGroup,
    MetricCard,
    OverviewPayload,
    PilotReadinessPayload,
    ProposalSubmissionResponse,
    RegulatoryUpdateListItem,
    RemediationItem,
    RegSource,
    ScheduledJobSummary,
    SchedulerDispatchResponse,
    ScheduledJobRunSummary,
    SlaAlarmSummary,
    SourceHealthRow,
    WorkflowHealthSummary,
    WorkflowCard,
    WorkflowColumn,
    WorkflowStep,
    WorkflowSummary,
)
from .repositories import PersistenceRepository
from .services.proposal_fixtures import PROPOSAL_FIXTURES, build_dynamic_proposal_fixture
from .services import AuditService, IdentityContext, PilotReadinessService
from .services.scheduler import SchedulerService
from .source_registry import SourceRegistryRepository
from .workflows import PortfolioImpactWorkflow, ProposalAssessmentWorkflow, RegulatoryUpdateWorkflow


class DemoStore:
    def __init__(
        self,
        source_registry_repo: SourceRegistryRepository | None = None,
        *,
        initialize_demo_runtime: bool = True,
    ) -> None:
        self._source_registry_repo = source_registry_repo or SourceRegistryRepository()
        self._source_registry_repo.initialize()
        self._source_registry = self._source_registry_repo.list_sources()
        self._repository = PersistenceRepository()
        self._audit_service = AuditService(self._repository)
        foundry_gateway = FoundryIqGateway()
        self._pilot_readiness = PilotReadinessService(foundry_gateway.config)
        if initialize_demo_runtime:
            self._seed_non_wave2_demo_data()
            self._repository.clear_wave2_runtime()
            self._repository.clear_wave3_runtime()
            self._repository.clear_wave4_runtime()
        shared_foundry_gateway = FoundryIqGateway(control_plane=self._pilot_readiness)
        self._regulatory_workflow = RegulatoryUpdateWorkflow(
            repository=self._repository,
            source_registry_repo=self._source_registry_repo,
            foundry_gateway=shared_foundry_gateway,
        )
        self._proposal_workflow = ProposalAssessmentWorkflow(
            repository=self._repository,
            foundry_gateway=shared_foundry_gateway,
        )
        self._portfolio_impact_workflow = PortfolioImpactWorkflow(
            repository=self._repository,
            foundry_gateway=shared_foundry_gateway,
        )
        if initialize_demo_runtime:
            self._regulatory_workflow.bootstrap()
            self._proposal_workflow.bootstrap()
            self._portfolio_impact_workflow.bootstrap()
        else:
            self._ensure_minimal_runtime()
        self._scheduler = SchedulerService(
            repository=self._repository,
            source_registry_repo=self._source_registry_repo,
            regulatory_workflow=self._regulatory_workflow,
            portfolio_impact_workflow=self._portfolio_impact_workflow,
            pilot_readiness=self._pilot_readiness,
        )
        self._scheduler.bootstrap()

    def _ensure_minimal_runtime(self) -> None:
        if not self._repository.list_workflows() and not self._repository.list_cases():
            self._seed_non_wave2_demo_data()
        self._ensure_case_workspaces()
        self._ensure_impact_runtime()

    def _ensure_case_workspaces(self) -> None:
        existing_case_ids = {item.id for item in self._repository.list_cases()}
        for case_id in PROPOSAL_FIXTURES:
            if case_id not in existing_case_ids:
                continue
            try:
                workspace = self._repository.get_case_workspace(case_id)
                self._repository.get_workflow(workspace.linked_workflow_run_id)
                self._repository.get_session(workspace.live_session_id)
            except KeyError:
                self._proposal_workflow.run_for_case(case_id, force=True)

    def _ensure_impact_runtime(self) -> None:
        try:
            impact = self._repository.get_impact()
        except KeyError:
            self._portfolio_impact_workflow.bootstrap()
            return

        if not impact.linked_workflow_run_id or not impact.live_session_id:
            self._portfolio_impact_workflow.bootstrap()
            return

        try:
            self._repository.get_workflow(impact.linked_workflow_run_id)
            self._repository.get_session(impact.live_session_id)
        except KeyError:
            self._portfolio_impact_workflow.bootstrap()

    def _build_minimal_impact_payload(self) -> ImpactPayload:
        return ImpactPayload(
            metrics=[
                MetricCard(title="Critical Alerts", value=0, delta="No active alerts", tone="neutral"),
                MetricCard(title="Open Remediation", value=0, delta="No pending actions", tone="success"),
                MetricCard(title="Impacted Cases", value=0, delta="No impacted cases", tone="info"),
            ],
            severity_trend=[],
            geographic_exposure=[],
            alert_feed=[],
            impacted_cases=[],
            impacted_portfolios=[],
            remediation_items=[],
            severity_taxonomy=[],
            fast_path_domains=[],
            retrieval_traces=[],
            notifications=[],
            linked_workflow_run_id="",
            live_session_id="",
        )

    def _seed_non_wave2_demo_data(self) -> None:
        case_workflow = WorkflowSummary(
            workflow_run_id="wrk_10002",
            workflow_name="ProposalAssessmentWorkflow",
            business_key="CASE-CBI-20481",
            status="running",
            current_stage="awaiting_legal_opinion",
            percent_complete=63,
            started_at="2026-05-03T09:10:00Z",
            steps=[
                WorkflowStep(
                    name="CollectCaseFacts",
                    executor_type="workflow",
                    executor_name="case-intake",
                    status="completed",
                    started_at="2026-05-03T09:10:00Z",
                    ended_at="2026-05-03T09:18:00Z",
                ),
                WorkflowStep(
                    name="ResolveApplicableRules",
                    executor_type="service",
                    executor_name="rule-governance-service",
                    status="completed",
                    started_at="2026-05-03T09:18:00Z",
                    ended_at="2026-05-03T09:22:00Z",
                ),
                WorkflowStep(
                    name="AssessProposalRisk",
                    executor_type="agent",
                    executor_name="RiskAssessmentAgent",
                    status="completed",
                    started_at="2026-05-03T09:22:00Z",
                    ended_at="2026-05-03T09:28:00Z",
                ),
                WorkflowStep(
                    name="RequestEscalationApprovalIfNeeded",
                    executor_type="approval",
                    executor_name="Legal Reviewer Queue",
                    status="running",
                    started_at="2026-05-03T09:28:00Z",
                ),
            ],
            agent_outputs=[
                "Proceed with conditions if investor classification evidence is attached.",
                "Escalate for legal review because Hong Kong disclosure wording changed this week.",
            ],
        )

        cases = [
            CaseQueueItem(
                id="CASE-CBI-20481",
                client="NorthBridge Family Office",
                product="Structured Note",
                jurisdictions=["HK", "SG", "LU"],
                risk_score=82,
                stage="Awaiting Legal",
                sla="3h 25m",
                owner="A. Chen",
                recommendation="Escalate for legal review",
            ),
            CaseQueueItem(
                id="CASE-CBI-20482",
                client="Aurora Capital",
                product="Fund Distribution",
                jurisdictions=["CN", "HK"],
                risk_score=78,
                stage="Analyst Review",
                sla="4h 10m",
                owner="M. Lin",
                recommendation="Proceed with conditions",
            ),
            CaseQueueItem(
                id="CASE-CBI-20490",
                client="Harbor Peak",
                product="Private Credit Note",
                jurisdictions=["SG", "UK"],
                risk_score=71,
                stage="Awaiting Documents",
                sla="6h 00m",
                owner="J. Wong",
                recommendation="Collect missing documents",
            ),
        ]
        case_lookup = {item.id: item for item in cases}
        case_workspace = CaseWorkspacePayload(
            case=case_lookup["CASE-CBI-20481"],
            status="Awaiting Legal",
            recommendation_title="Proceed with Conditions",
            recommendation_body="Distribution may proceed only if enhanced disclosure wording and investor classification evidence are attached before execution.",
            left_column=[
                LabeledBulletGroup(
                    title="Case Facts",
                    items=[
                        "Booking entity: Hong Kong private bank",
                        "Distribution route: advisor-assisted discretionary recommendation",
                        "Target launch window: 2026-05-07",
                    ],
                ),
                LabeledBulletGroup(
                    title="Client Classification",
                    items=[
                        "Family office with professional-investor status claimed",
                        "Missing latest signed accreditation attestation",
                    ],
                ),
            ],
            center_column=[
                LabeledBulletGroup(
                    title="Risk Factor Breakdown",
                    items=[
                        "High: newly amended Hong Kong disclosure wording",
                        "Medium: investor classification evidence is stale",
                        "Medium: Luxembourg booking path needs memo refresh",
                    ],
                ),
                LabeledBulletGroup(
                    title="Conditions to Proceed",
                    items=[
                        "Replace legacy disclosure text with new mandatory acknowledgement clause",
                        "Collect refreshed professional-investor evidence before execution",
                        "Attach signed distribution checklist to the case file",
                    ],
                ),
            ],
            right_column=[
                LabeledBulletGroup(
                    title="Cited Regulation Snippets",
                    items=[
                        "SFC transition wording change is effective 2026-05-15 for new executions.",
                        "MAS discretionary booking path still requires accredited-investor evidence.",
                    ],
                ),
                LabeledBulletGroup(
                    title="Reviewer Coordination",
                    items=[
                        "Legal review requested on transition applicability.",
                        "Operations owner will refresh the memo template after rule approval.",
                    ],
                ),
            ],
            footer_actions=["Request Documents", "Generate Memo", "Escalate to Legal", "Approve with Conditions"],
            linked_workflow_run_id="wrk_10002",
        )
        impact_payload = ImpactPayload(
            metrics=[
                MetricCard(title="Active Alerts", value=37, delta="9 critical", tone="danger"),
                MetricCard(title="Impacted Cases", value=54, delta="21 require action", tone="warning"),
                MetricCard(title="Impacted Portfolios", value=18, delta="4 newly exposed", tone="info"),
                MetricCard(title="Overdue Remediation", value=7, delta="2 due today", tone="danger"),
            ],
            severity_trend=[
                {"day": "Mon", "critical": 6, "high": 4},
                {"day": "Tue", "critical": 8, "high": 5},
                {"day": "Wed", "critical": 10, "high": 6},
                {"day": "Thu", "critical": 11, "high": 7},
                {"day": "Fri", "critical": 12, "high": 8},
            ],
            geographic_exposure=[
                ExposureBar(label="HK", value=80, tone="danger"),
                ExposureBar(label="SG", value=71, tone="danger"),
                ExposureBar(label="CN", value=62, tone="warning"),
                ExposureBar(label="LU", value=53, tone="warning"),
            ],
            alert_feed=[],
            impacted_cases=[
                ImpactCaseRow(case_id="CASE-CBI-20481", reason="Disclosure wording change", severity="high", owner="A. Chen", due_date="2026-05-05"),
                ImpactCaseRow(case_id="CASE-CBI-20482", reason="Disclosure wording change", severity="high", owner="M. Lin", due_date="2026-05-05"),
            ],
            impacted_portfolios=[],
            remediation_items=[
                RemediationItem(task_id="seed_task_1", title="Amend memo before approval", owner="A. Chen", due_date="2026-05-05", status="Overdue"),
                RemediationItem(task_id="seed_task_2", title="Collect investor acknowledgement", owner="M. Lin", due_date="2026-05-07", status="Open"),
            ],
            severity_taxonomy=[],
            fast_path_domains=[],
            retrieval_traces=[],
            notifications=[],
        )
        audit_events = [
            AuditEvent(
                id="evt_case_seed_001",
                event_type="assessment_created",
                timestamp="2026-05-03T09:28:00Z",
                actor="RiskAssessmentAgent",
                summary="Produced proceed-with-conditions recommendation for case CASE-CBI-20481.",
                entity_type="case",
                entity_id="CASE-CBI-20481",
                evidence_refs=["wrk_10002"],
            )
        ]
        self._repository.seed_demo_data(
            workflows=[case_workflow],
            regulatory_updates=[],
            cases=cases,
            case_workspaces=[case_workspace],
            candidate_rules=[],
            rule_reviews=[],
            impact_snapshot=impact_payload,
            audit_events=audit_events,
        )

    def get_overview(self) -> OverviewPayload:
        workflows = self._repository.list_workflows()
        updates = self._repository.list_regulatory_updates()
        candidate_rules = self._repository.list_candidate_rules()
        try:
            impact = self._repository.get_impact()
        except KeyError:
            impact = self._build_minimal_impact_payload()

        metrics = [
            MetricCard(title="Critical Alerts", value=sum(1 for item in updates if item.severity == "critical"), delta=f"{len(updates)} active updates", tone="danger"),
            MetricCard(title="Pending Approvals", value=sum(1 for item in candidate_rules if item.status == "awaiting_review"), delta="AG-UI interrupt bound", tone="warning"),
            MetricCard(title="Cases at Risk", value=sum(1 for item in self._repository.list_cases() if item.risk_score >= 75), delta="Proposal assessment lane", tone="warning"),
            MetricCard(title="New Regulatory Updates", value=len(updates), delta="Fetch -> normalize -> retrieve", tone="info"),
            MetricCard(title="Rules Awaiting Activation", value=sum(1 for item in candidate_rules if item.status in {"awaiting_review", "scheduled", "draft_approved"}), delta="Human-governed", tone="primary"),
        ]

        alerts = [
            AlertItem(
                id=item.alert_id,
                title=item.title,
                severity=item.severity,
                jurisdiction=item.jurisdiction,
                area=item.domain,
                timestamp=item.due_date,
            )
            for item in impact.alert_feed[:3]
        ]
        if not alerts:
            alerts = [
                AlertItem(
                    id=item.id,
                    title=item.title,
                    severity=item.severity,
                    jurisdiction=item.jurisdiction,
                    area="Regulatory update",
                    timestamp=item.detected_at,
                )
                for item in updates[:3]
            ]

        board_groups: dict[str, list[WorkflowSummary]] = defaultdict(list)
        for workflow in workflows:
            if workflow.current_stage in {"awaiting_reviewer", "awaiting_legal_opinion"}:
                board_groups["awaiting_approval"].append(workflow)
            elif workflow.current_stage == "completed":
                board_groups["published"].append(workflow)
            elif workflow.current_stage in {"grounded_retrieval", "map_candidate_rules"}:
                board_groups["in_review"].append(workflow)
            else:
                board_groups["detected"].append(workflow)

        workflow_board = []
        for column_id, title in [
            ("detected", "Detected"),
            ("in_review", "Grounded"),
            ("awaiting_approval", "Awaiting Approval"),
            ("published", "Published"),
        ]:
            items = board_groups.get(column_id, [])
            workflow_board.append(
                WorkflowColumn(
                    id=column_id,
                    title=title,
                    count=len(items),
                    items=[
                        WorkflowCard(
                            id=item.workflow_run_id,
                            title=item.business_key,
                            jurisdiction=self._infer_workflow_jurisdiction(item.business_key),
                            age=item.started_at,
                        )
                        for item in items[:3]
                    ],
                )
            )

        source_health = self._build_source_health()
        exposure_by_region = self._build_exposure_by_region(
            cases=self._repository.list_cases(),
            candidate_rules=candidate_rules,
            updates=updates,
        )
        impact_metrics = [
            ImpactMetric(label="Impacted Portfolios", value=len(impact.impacted_portfolios), tone="primary"),
            ImpactMetric(label="Open Cases", value=len(impact.impacted_cases), tone="warning"),
            ImpactMetric(label="Active Alerts", value=len([item for item in impact.alert_feed if item.status != "closed"]), tone="info"),
            ImpactMetric(label="Retrieval Traces", value=len(impact.retrieval_traces), tone="danger"),
        ]
        return OverviewPayload(
            metrics=metrics,
            alerts=alerts,
            workflow_board=workflow_board,
            source_health=source_health,
            exposure_by_region=exposure_by_region,
            impact_metrics=impact_metrics,
        )

    def _infer_workflow_jurisdiction(self, business_key: str) -> str:
        source = next((item for item in self._source_registry if item.source_id == business_key), None)
        return source.jurisdiction if source else "Cross-border"

    def _build_exposure_by_region(
        self,
        *,
        cases: list[CaseQueueItem],
        candidate_rules: list[CandidateRuleListItem],
        updates: list[RegulatoryUpdateListItem],
    ) -> list[ExposureBar]:
        counts: Counter[str] = Counter()

        for case in cases:
            for jurisdiction in case.jurisdictions:
                normalized = self._normalize_exposure_jurisdiction(jurisdiction)
                if normalized:
                    counts[normalized] += 1

        for rule in candidate_rules:
            normalized = self._normalize_exposure_jurisdiction(rule.jurisdiction)
            if normalized:
                counts[normalized] += 1

        for update in updates:
            normalized = self._normalize_exposure_jurisdiction(update.jurisdiction)
            if normalized:
                counts[normalized] += 1

        ranked_regions = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        max_count = max(counts.values(), default=0)

        return [
            ExposureBar(
                label=region,
                value=count,
                tone=self._exposure_tone(count, max_count),
            )
            for region, count in ranked_regions
            if count > 0
        ]

    def _normalize_exposure_jurisdiction(self, jurisdiction: str) -> str | None:
        normalized = jurisdiction.strip().upper()
        alias_map = {
            "HK": "Hong Kong",
            "HONG KONG": "Hong Kong",
            "SG": "Singapore",
            "SINGAPORE": "Singapore",
            "CN": "Mainland China",
            "CHINA": "Mainland China",
            "MAINLAND CHINA": "Mainland China",
            "JP": "Japan",
            "JAPAN": "Japan",
            "AU": "Australia",
            "AUSTRALIA": "Australia",
            "IN": "India",
            "INDIA": "India",
            "UK": "United Kingdom",
            "UNITED KINGDOM": "United Kingdom",
            "GB": "United Kingdom",
            "LU": "Luxembourg",
            "LUXEMBOURG": "Luxembourg",
            "UAE DIFC": "UAE DIFC",
            "DIFC": "UAE DIFC",
            "UAE ADGM": "UAE ADGM",
            "ADGM": "UAE ADGM",
            "GLOBAL": "Global",
        }
        if normalized in alias_map:
            return alias_map[normalized]
        cleaned = jurisdiction.strip()
        return cleaned or None

    def _exposure_tone(self, value: int, max_value: int) -> str:
        if value <= 0:
            return "neutral"
        if max_value <= 0:
            return "info"
        if value == max_value:
            return "danger"
        if value >= max(1, int(max_value * 0.7)):
            return "warning"
        return "info"

    def _runtime_supported_sources(self) -> list[RegSource]:
        return [
            item
            for item in self._source_registry
            if item.is_active and self._regulatory_workflow.supports_source(item.source_id)
        ]

    def _build_source_health(self) -> list[SourceHealthRow]:
        latest = self._repository.list_source_run_statuses()
        supported_sources = self._runtime_supported_sources()
        jurisdictions = sorted({item.jurisdiction for item in supported_sources})
        rows: list[SourceHealthRow] = []
        for jurisdiction in jurisdictions:
            jurisdiction_sources = [item for item in supported_sources if item.jurisdiction == jurisdiction]
            latest_runs = [latest[item.source_id] for item in jurisdiction_sources if item.source_id in latest]
            failures = sum(1 for run in latest_runs if run["status"] != "completed")
            freshness = latest_runs[0]["completed_at"] if latest_runs else "not yet fetched"
            last_success = next((run["completed_at"] for run in latest_runs if run["status"] == "completed"), "n/a")
            status = "healthy" if latest_runs and failures == 0 else "stable" if latest_runs else "lagging"
            parser = "mixed" if any(item.parse_type == "mixed" for item in jurisdiction_sources) else "list+detail"
            rows.append(
                SourceHealthRow(
                    jurisdiction=jurisdiction,
                    status=status,
                    freshness=freshness,
                    failures=failures,
                    parser=parser,
                    last_successful_fetch=last_success,
                    source_count=len(jurisdiction_sources),
                )
            )
        return rows

    def list_sources(self) -> list[RegSource]:
        return list(self._source_registry)

    def list_regulatory_updates(self) -> list[RegulatoryUpdateListItem]:
        return self._repository.list_regulatory_updates()

    def get_regulatory_update(self, update_id: str):
        return self._repository.get_regulatory_update(update_id)

    def run_regulatory_update_workflow(self, source_id: str, force: bool = False) -> dict[str, str]:
        self._pilot_readiness.ensure_feature_enabled("regulatory_update_workflow")
        return self._regulatory_workflow.run_for_source(source_id=source_id, force=force)

    def run_proposal_assessment_workflow(self, case_id: str, force: bool = False) -> dict[str, str]:
        self._pilot_readiness.ensure_feature_enabled("proposal_assessment_workflow")
        return self._proposal_workflow.run_for_case(case_id=case_id, force=force)

    def create_case_and_run_assessment(self, payload: dict[str, object]) -> ProposalSubmissionResponse:
        self._pilot_readiness.ensure_feature_enabled("proposal_assessment_workflow")
        fixture = build_dynamic_proposal_fixture(payload)
        case_id = self._proposal_workflow.register_fixture(fixture)
        result = self._proposal_workflow.initialize_case_snapshot(case_id=case_id)
        self._proposal_workflow.run_for_case_async(case_id=case_id)
        self.record_api_event(
            event_type="case_created",
            entity_type="case",
            entity_id=case_id,
            summary=f"Proposal intake received for {case_id} and assessment started.",
        )
        return ProposalSubmissionResponse(
            case_id=case_id,
            workflow_run_id=result["workflow_run_id"],
            assessment_id=result["assessment_id"],
            status=result["status"],
        )

    def list_cases(self) -> list[CaseQueueItem]:
        return self._repository.list_cases()

    def get_case_workspace(self, case_id: str) -> CaseWorkspacePayload:
        return self._repository.get_case_workspace(case_id)

    def list_candidate_rules(self) -> list[CandidateRuleListItem]:
        return self._repository.list_candidate_rules()

    def get_candidate_rule_review(self, candidate_rule_id: str) -> CandidateRuleReviewPayload:
        return self._repository.get_candidate_rule_review(candidate_rule_id)

    def record_candidate_rule_decision(
        self,
        candidate_rule_id: str,
        decision: str,
        comment: str,
        effective_from: str | None,
    ) -> CandidateRuleDecisionResponse:
        response = self._repository.record_candidate_rule_decision(candidate_rule_id, decision, comment, effective_from)
        if response.status in {"approved", "draft_approved"} and self._pilot_readiness.is_feature_enabled("portfolio_impact_workflow"):
            self._portfolio_impact_workflow.run_for_rule_version(f"rv_{candidate_rule_id}", force=True)
        return response

    def list_scheduler_jobs(self) -> list[ScheduledJobSummary]:
        return self._scheduler.list_jobs()

    def list_scheduler_runs(self, *, job_type: str | None = None, limit: int = 25) -> list[ScheduledJobRunSummary]:
        return self._scheduler.list_runs(job_type=job_type, limit=limit)

    def run_scheduler_regulatory_ingestion(self, *, force: bool = False) -> SchedulerDispatchResponse:
        return self._scheduler.run_regulatory_ingestion(force=force)

    def run_scheduler_rule_activation(self) -> SchedulerDispatchResponse:
        return self._scheduler.run_rule_activation()

    def run_scheduler_impact_compensation(self) -> SchedulerDispatchResponse:
        return self._scheduler.run_impact_compensation()

    def run_scheduler_ops_scan(self) -> SchedulerDispatchResponse:
        return self._scheduler.run_ops_scan()

    def run_scheduler_notification_retry(self) -> SchedulerDispatchResponse:
        return self._scheduler.run_notification_retry()

    def list_ops_alarms(self) -> list[SlaAlarmSummary]:
        return self._repository.list_ops_alarms()

    def dispatch_due_scheduler_jobs(self, *, job_types: list[str] | None = None) -> list[SchedulerDispatchResponse]:
        return self._scheduler.dispatch_due_jobs(job_types=job_types)

    def record_case_assessment_decision(
        self,
        case_id: str,
        action: str,
        comment: str,
    ):
        result = self._proposal_workflow.resume_case(case_id, action=action, comment=comment)
        return {
            "case_id": case_id,
            "action": action,
            "status": "awaiting_information" if action == "provide_information" else {
                "approve_with_conditions": "approved_with_conditions",
                "escalate_to_legal": "escalated",
                "reject_case": "rejected",
            }.get(action, result["status"]),
            "resumed_at": result["resumed_at"],
        }

    def get_workflow(self, workflow_run_id: str) -> WorkflowSummary:
        return deepcopy(self._repository.get_workflow(workflow_run_id))

    def get_ag_ui_session(self, session_id: str):
        session = self._repository.get_session(session_id)
        session.events = self._repository.list_workflow_events(session_id)
        if session.channel == "proposal-assessment":
            session.interrupts = self._repository.list_assessment_interrupts(session.workflow_run_id)
        else:
            session.interrupts = self._repository.list_workflow_interrupts(session.workflow_run_id)
        return session

    def get_impact(self) -> ImpactPayload:
        return self._repository.get_impact()

    def run_portfolio_impact_workflow(self, rule_version_id: str, force: bool = False) -> dict[str, str]:
        self._pilot_readiness.ensure_feature_enabled("portfolio_impact_workflow")
        return self._portfolio_impact_workflow.run_for_rule_version(rule_version_id=rule_version_id, force=force)

    def record_impact_alert_decision(
        self,
        *,
        alert_id: str,
        action: str,
        owner: str | None,
        comment: str,
    ) -> ImpactAlertDecisionResponse:
        return self._repository.record_impact_alert_decision(
            alert_id=alert_id,
            action=action,
            owner=owner,
            comment=comment,
        )

    def get_audit(self, entity_type: str, entity_id: str) -> AuditPayload:
        return self._repository.get_audit(entity_type=entity_type, entity_id=entity_id)

    def record_api_event(self, *, event_type: str, entity_type: str, entity_id: str, summary: str) -> None:
        self._audit_service.record_api_event(
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            summary=summary,
        )

    def build_identity(
        self,
        *,
        user_id: str | None,
        roles_header: str | None,
        jurisdictions_header: str | None,
        region: str | None,
        auth_mode: str | None = None,
        display_name: str | None = None,
    ) -> IdentityContext:
        return self._pilot_readiness.build_identity(
            user_id=user_id,
            roles_header=roles_header,
            jurisdictions_header=jurisdictions_header,
            region=region,
            auth_mode=auth_mode,
            display_name=display_name,
        )

    def authorize(self, identity: IdentityContext, allowed_roles: set[str]) -> None:
        self._pilot_readiness.authorize(identity, allowed_roles)

    def get_pilot_readiness(self, identity: IdentityContext) -> PilotReadinessPayload:
        workflows = self._repository.list_workflows()
        source_health = self._build_source_health()
        impact = self._repository.get_impact()
        workflow_health = self._build_workflow_health(workflows)
        persisted_alarms = self._repository.list_ops_alarms()
        alarms = persisted_alarms or self._build_sla_alarms(workflows, source_health, impact)
        return self._pilot_readiness.build_control_plane_payload(
            identity=identity,
            workflow_health=workflow_health,
            source_health=source_health,
            alert_count=len([item for item in impact.alert_feed if item.status != "closed"]),
            alert_backlog=len([item for item in impact.remediation_items if item.status != "Closed"]),
            stale_sources=len([item for item in source_health if item.status != "healthy"]),
            sla_alarms=alarms,
        )

    def update_feature_flag(self, *, identity: IdentityContext, flag_key: str, enabled: bool) -> FeatureFlagUpdateResponse:
        response = self._pilot_readiness.update_feature_flag(flag_key=flag_key, enabled=enabled, actor=identity)
        self.record_api_event(
            event_type="feature_flag_updated",
            entity_type="admin",
            entity_id=flag_key,
            summary=f"{identity.user_id} set {flag_key} to {'enabled' if enabled else 'disabled'}.",
        )
        return response

    def rehearse_fallback_search(self, *, identity: IdentityContext, source_id: str) -> FallbackDrillResponse:
        response = self._pilot_readiness.rehearse_fallback(
            actor=identity,
            source_id=source_id,
            run_workflow=self.run_regulatory_update_workflow,
            get_detail=self.get_regulatory_update,
        )
        self.record_api_event(
            event_type="fallback_rehearsal",
            entity_type="admin",
            entity_id=source_id,
            summary=f"{identity.user_id} rehearsed fallback retrieval for {source_id}.",
        )
        return response

    def rehearse_ag_ui_rollback(self, *, identity: IdentityContext) -> AgUiRollbackResponse:
        impact = self._repository.get_impact()
        rehearsal = self._pilot_readiness.rehearse_ag_ui_rollback(
            actor=identity,
            session_id=impact.live_session_id,
            workflow_run_id=impact.linked_workflow_run_id,
        )
        self.record_api_event(
            event_type="ag_ui_rollback_rehearsal",
            entity_type="admin",
            entity_id=impact.live_session_id,
            summary=f"{identity.user_id} rehearsed AG-UI rollback for {impact.live_session_id}.",
        )
        return AgUiRollbackResponse(**rehearsal)

    def _build_workflow_health(self, workflows: list[WorkflowSummary]) -> list[WorkflowHealthSummary]:
        grouped: dict[str, list[WorkflowSummary]] = defaultdict(list)
        for workflow in workflows:
            grouped[workflow.workflow_name].append(workflow)
        summaries: list[WorkflowHealthSummary] = []
        for name, items in sorted(grouped.items()):
            stuck_runs = sum(1 for item in items if item.status != "completed" and self._is_stuck(item))
            retrying_runs = sum(
                1
                for item in items
                if any("retry" in (step.error_message or "").lower() or step.status == "failed" for step in item.steps)
            )
            healthy_runs = sum(1 for item in items if item.status == "completed")
            summaries.append(
                WorkflowHealthSummary(
                    workflow_name=name,
                    healthy_runs=healthy_runs,
                    retrying_runs=retrying_runs,
                    stuck_runs=stuck_runs,
                    timeout_budget_minutes=45 if "Regulatory" in name else 30,
                    replay_ready=True,
                )
            )
        return summaries

    def _build_sla_alarms(
        self,
        workflows: list[WorkflowSummary],
        source_health: list[SourceHealthRow],
        impact: ImpactPayload,
    ) -> list[SlaAlarmSummary]:
        alarms: list[SlaAlarmSummary] = []
        for workflow in workflows:
            if workflow.status != "completed" and self._is_stuck(workflow):
                alarms.append(
                    SlaAlarmSummary(
                        alarm_id=f"alarm-{workflow.workflow_run_id}",
                        scope=workflow.workflow_name,
                        severity="high",
                        status="open",
                        summary=f"{workflow.business_key} exceeded the pilot stuck-run threshold at {workflow.current_stage}.",
                        owner="Platform engineering",
                        due_by=workflow.started_at,
                    )
                )
        for row in source_health:
            if row.status != "healthy":
                alarms.append(
                    SlaAlarmSummary(
                        alarm_id=f"alarm-source-{row.jurisdiction.lower().replace(' ', '-')}",
                        scope="source-health",
                        severity="medium",
                        status="open",
                        summary=f"{row.jurisdiction} source health is {row.status} with {row.failures} recent failures.",
                        owner="Operations",
                        due_by=row.freshness,
                    )
                )
        for alert in impact.alert_feed:
            if alert.status != "closed" and alert.severity in {"critical", "high"}:
                alarms.append(
                    SlaAlarmSummary(
                        alarm_id=f"alarm-alert-{alert.alert_id}",
                        scope="impact-alert",
                        severity=alert.severity,
                        status="open",
                        summary=f"{alert.title} remains {alert.status} and requires owner follow-up.",
                        owner=alert.owner,
                        due_by=alert.due_date,
                    )
                )
        return alarms[:8]

    def _is_stuck(self, workflow: WorkflowSummary) -> bool:
        if workflow.status == "completed":
            return False
        open_step = next((step for step in reversed(workflow.steps) if step.ended_at is None), None)
        if open_step is None:
            return False
        try:
            started_at = datetime.fromisoformat(open_step.started_at.replace("Z", "+00:00"))
        except ValueError:
            return False
        age_hours = (datetime.now(UTC) - started_at).total_seconds() / 3600
        return age_hours >= 4
