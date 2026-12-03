from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from ..ag_ui.models import AgUiEvent, AgUiSession
from ..agents import AlertAgent
from ..foundry_iq import FoundryIqGateway
from ..models import (
    AuditEvent,
    DetailSection,
    ExposureBar,
    ImpactAlertRow,
    ImpactCaseRow,
    ImpactPayload,
    ImpactPortfolioRow,
    MetricCard,
    NotificationDeliverySummary,
    RemediationItem,
    RetrievalTraceSummary,
    SeverityTrendPoint,
    WorkflowStep,
    WorkflowSummary,
)
from ..repositories import PersistenceRepository
from ..services import ImpactSeverityPolicy, ImpactedEntityMatcher, NotificationWorker


def _slug(value: str) -> str:
    return value.lower().replace("-", "_")


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class PortfolioImpactWorkflow:
    def __init__(
        self,
        repository: PersistenceRepository,
        foundry_gateway: FoundryIqGateway | None = None,
    ) -> None:
        self._repository = repository
        self._foundry_gateway = foundry_gateway or FoundryIqGateway()
        self._matcher = ImpactedEntityMatcher()
        self._policy = ImpactSeverityPolicy()
        self._alert_agent = AlertAgent()
        self._notification_worker = NotificationWorker()

    def bootstrap(self) -> None:
        self._repository.save_rule_version(
            rule_version_id="rv_seed_hk_disclosure_20260505",
            candidate_rule_id=None,
            rule_code="HK-DISC-2026-05",
            version_label="v2026.05",
            status="active",
            effective_from="2026-05-06T00:00:00Z",
            payload={
                "rule_version_id": "rv_seed_hk_disclosure_20260505",
                "rule_code": "HK-DISC-2026-05",
                "status": "active",
                "effective_from": "2026-05-06T00:00:00Z",
                "source": "wave4-seed",
            },
        )
        self.run_for_rule_version("rv_seed_hk_disclosure_20260505", force=True)

    def run_for_rule_version(self, rule_version_id: str, force: bool = False) -> dict[str, str]:
        try:
            current = self._repository.get_impact()
        except KeyError:
            current = None
        if (
            current is not None
            and not force
            and current.alert_feed
            and any(item.rule_version_id == rule_version_id for item in current.alert_feed)
        ):
            return {
                "workflow_run_id": current.linked_workflow_run_id,
                "rule_version_id": rule_version_id,
                "impact_result_id": f"impact_{_slug(rule_version_id)}",
                "status": "unchanged",
            }

        rule_fixture = self._matcher.resolve_rule_fixture(rule_version_id)
        workflow_run_id = f"wrk_w4_{_slug(rule_version_id)}"
        impact_result_id = f"impact_{_slug(rule_version_id)}"
        session_id = f"sess_w4_{_slug(rule_version_id)}"
        started_at = str(rule_fixture["published_at"])
        completed_at = self._offset(started_at, minutes=10)

        matched_cases = self._matcher.match_cases(rule_fixture=rule_fixture, cases=self._repository.list_cases())
        matched_portfolios = self._matcher.match_portfolios(rule_fixture=rule_fixture)

        case_rows: list[ImpactCaseRow] = []
        portfolio_rows: list[ImpactPortfolioRow] = []
        alert_feed: list[ImpactAlertRow] = []
        remediation_items: list[RemediationItem] = []
        entity_links: list[dict[str, str]] = []
        notifications: list[NotificationDeliverySummary] = []
        traces: list[dict[str, object]] = []

        case_alert_id = f"alert_case_{_slug(rule_version_id)}"
        portfolio_alert_id = f"alert_portfolio_{_slug(rule_version_id)}"

        highest_severity = "low"
        severity_rank = {"critical": 4, "high": 3, "medium": 2, "low": 1}

        for case in matched_cases:
            severity = self._policy.severity_for_case(rule_fixture, case)
            due_date = self._policy.remediation_due_date(severity, started_at)
            highest_severity = severity if severity_rank[severity] > severity_rank[highest_severity] else highest_severity
            case_rows.append(
                ImpactCaseRow(
                    case_id=case.id,
                    reason=f"{rule_fixture['title']} changes active disclosure or transfer controls.",
                    severity=severity,
                    owner=case.owner,
                    due_date=due_date,
                    alert_id=case_alert_id,
                    rule_version_id=rule_version_id,
                )
            )
            remediation_items.append(
                RemediationItem(
                    task_id=f"task_case_{_slug(rule_version_id)}_{_slug(case.id)}",
                    title=f"Remediate {case.id} for {rule_fixture['rule_code']}",
                    owner=case.owner,
                    due_date=due_date,
                    status="Open",
                    related_alert_id=case_alert_id,
                    related_entity_type="case",
                    related_entity_id=case.id,
                    sla_label=self._policy.remediation_label(severity),
                )
            )
            entity_links.append(
                {
                    "link_id": f"lnk_case_{_slug(rule_version_id)}_{_slug(case.id)}",
                    "alert_id": case_alert_id,
                    "entity_type": "case",
                    "entity_id": case.id,
                    "severity": severity,
                    "owner": case.owner,
                    "status": "open",
                }
            )

        for portfolio in matched_portfolios:
            severity = self._policy.severity_for_portfolio(rule_fixture, portfolio)
            due_date = self._policy.remediation_due_date(severity, started_at)
            highest_severity = severity if severity_rank[severity] > severity_rank[highest_severity] else highest_severity
            portfolio_rows.append(
                ImpactPortfolioRow(
                    portfolio_id=str(portfolio["portfolio_id"]),
                    portfolio_name=str(portfolio["portfolio_name"]),
                    jurisdiction=str(portfolio["jurisdiction"]),
                    severity=severity,
                    owner=str(portfolio["owner"]),
                    exposure_amount=str(portfolio["exposure_amount"]),
                    due_date=due_date,
                    alert_id=portfolio_alert_id,
                    rule_version_id=rule_version_id,
                )
            )
            remediation_items.append(
                RemediationItem(
                    task_id=f"task_portfolio_{_slug(rule_version_id)}_{_slug(str(portfolio['portfolio_id']))}",
                    title=f"Refresh {portfolio['portfolio_name']} controls",
                    owner=str(portfolio["owner"]),
                    due_date=due_date,
                    status="Open",
                    related_alert_id=portfolio_alert_id,
                    related_entity_type="portfolio",
                    related_entity_id=str(portfolio["portfolio_id"]),
                    sla_label=self._policy.remediation_label(severity),
                )
            )
            entity_links.append(
                {
                    "link_id": f"lnk_portfolio_{_slug(rule_version_id)}_{_slug(str(portfolio['portfolio_id']))}",
                    "alert_id": portfolio_alert_id,
                    "entity_type": "portfolio",
                    "entity_id": str(portfolio["portfolio_id"]),
                    "severity": severity,
                    "owner": str(portfolio["owner"]),
                    "status": "open",
                }
            )

        for alert_id, domain, owner, jurisdiction, matched_count in [
            (
                case_alert_id,
                str(rule_fixture["domains"][0]),
                case_rows[0].owner if case_rows else "Regional compliance lead",
                matched_cases[0].jurisdictions[0] if matched_cases else str(rule_fixture["jurisdictions"][0]),
                len(case_rows),
            ),
            (
                portfolio_alert_id,
                str(rule_fixture["domains"][-1]),
                portfolio_rows[0].owner if portfolio_rows else "Regional compliance lead",
                portfolio_rows[0].jurisdiction if portfolio_rows else str(rule_fixture["jurisdictions"][0]),
                len(portfolio_rows),
            ),
        ]:
            if matched_count == 0:
                continue
            severity = highest_severity if alert_id == case_alert_id else ("high" if highest_severity == "critical" else highest_severity)
            narrative = self._alert_agent.analyze(
                rule_fixture=rule_fixture,
                severity=severity,
                matched_case_count=len(case_rows),
                matched_portfolio_count=len(portfolio_rows),
                remediation_context=list(rule_fixture["remediation_context"]),
            )
            due_date = self._policy.remediation_due_date(severity, started_at)
            alert_feed.append(
                ImpactAlertRow(
                    alert_id=alert_id,
                    title=narrative["title"],
                    severity=severity,
                    status="open",
                    owner=owner,
                    jurisdiction=jurisdiction,
                    domain=domain,
                    rule_version_id=rule_version_id,
                    impacted_entities=matched_count,
                    due_date=due_date,
                    summary=narrative["summary"],
                )
            )
            notifications.extend(
                NotificationDeliverySummary.model_validate(item)
                for item in self._notification_worker.dispatch(
                    alert_id=alert_id,
                    severity=severity,
                    owner=owner,
                    workflow_run_id=workflow_run_id,
                    sent_at=completed_at,
                )
            )

        for index, query in enumerate(
            [
                f"related rules for {rule_fixture['rule_code']} across impacted jurisdictions",
                f"prior alerts and remediation backlog for {rule_fixture['rule_code']}",
                f"remediation guidance for {rule_fixture['rule_code']} and cross-border transfer controls",
            ],
            start=1,
        ):
            trace = self._foundry_gateway.build_impact_trace(
                workflow_run_id=workflow_run_id,
                impact_result_id=impact_result_id,
                rule_version_id=rule_version_id,
                jurisdiction=str(rule_fixture["jurisdictions"][min(index - 1, len(rule_fixture["jurisdictions"]) - 1)]),
                query=query,
                citations=[str(item) for item in rule_fixture["citations"]],
                alert_id=alert_feed[min(index - 1, len(alert_feed) - 1)].alert_id if alert_feed else None,
            )
            trace["trace_id"] = f"trace_impact_{_slug(rule_version_id)}_{index}"
            traces.append(trace)

        workflow = WorkflowSummary(
            workflow_run_id=workflow_run_id,
            workflow_name="PortfolioImpactWorkflow",
            business_key=rule_version_id,
            status="completed",
            current_stage="completed",
            percent_complete=100,
            started_at=started_at,
            ended_at=completed_at,
            steps=[
                WorkflowStep(
                    name="LoadRuleDelta",
                    executor_type="service",
                    executor_name="rule-governance-service",
                    status="completed",
                    started_at=started_at,
                    ended_at=self._offset(started_at, minutes=1),
                    output_ref=rule_version_id,
                ),
                WorkflowStep(
                    name="IdentifyAffectedEntities",
                    executor_type="service",
                    executor_name="ImpactedEntityMatcher",
                    status="completed",
                    started_at=self._offset(started_at, minutes=1),
                    ended_at=self._offset(started_at, minutes=3),
                    output_ref=impact_result_id,
                ),
                WorkflowStep(
                    name="RetrieveRelatedKnowledge",
                    executor_type="service",
                    executor_name="foundry-iq-gateway",
                    status="completed",
                    started_at=self._offset(started_at, minutes=3),
                    ended_at=self._offset(started_at, minutes=5),
                    output_ref=str(traces[0]["trace_id"]) if traces else None,
                ),
                WorkflowStep(
                    name="ScoreImpactSeverity",
                    executor_type="service",
                    executor_name="ImpactSeverityPolicy",
                    status="completed",
                    started_at=self._offset(started_at, minutes=5),
                    ended_at=self._offset(started_at, minutes=6),
                    output_ref=highest_severity,
                ),
                WorkflowStep(
                    name="DraftAlertNarrative",
                    executor_type="agent",
                    executor_name="AlertAgent",
                    status="completed",
                    started_at=self._offset(started_at, minutes=6),
                    ended_at=self._offset(started_at, minutes=8),
                    output_ref=alert_feed[0].alert_id if alert_feed else None,
                ),
                WorkflowStep(
                    name="CreateTasksAndNotifications",
                    executor_type="service",
                    executor_name="notification-worker",
                    status="completed",
                    started_at=self._offset(started_at, minutes=8),
                    ended_at=completed_at,
                    output_ref=impact_result_id,
                ),
            ],
            agent_outputs=[item.summary for item in alert_feed],
        )

        payload = ImpactPayload(
            metrics=[
                MetricCard(title="Active Alerts", value=sum(1 for item in alert_feed if item.status != "closed"), delta=f"{sum(1 for item in alert_feed if item.severity == 'critical')} critical", tone="danger"),
                MetricCard(title="Impacted Cases", value=len(case_rows), delta=f"{sum(1 for item in case_rows if item.severity in {'critical', 'high'})} require action", tone="warning"),
                MetricCard(title="Impacted Portfolios", value=len(portfolio_rows), delta=f"{sum(1 for item in portfolio_rows if item.severity in {'critical', 'high'})} newly exposed", tone="info"),
                MetricCard(title="Open Remediation", value=sum(1 for item in remediation_items if item.status != 'Closed'), delta=f"{sum(1 for item in remediation_items if item.status == 'Open')} still open", tone="danger"),
            ],
            severity_trend=self._build_trend(len(case_rows), len(portfolio_rows)),
            geographic_exposure=self._build_geographic_exposure(portfolio_rows),
            alert_feed=alert_feed,
            impacted_cases=case_rows,
            impacted_portfolios=portfolio_rows,
            remediation_items=remediation_items,
            severity_taxonomy=[DetailSection.model_validate(item) for item in self._policy.taxonomy()],
            fast_path_domains=self._policy.fast_path_domains(),
            retrieval_traces=[self._to_trace_summary(trace) for trace in traces],
            notifications=notifications,
            linked_workflow_run_id=workflow_run_id,
            live_session_id=session_id,
        )

        session = AgUiSession(
            session_id=session_id,
            workflow_run_id=workflow_run_id,
            channel="portfolio-impact",
            transport="ag-ui-live",
            fallback_mode="rest-snapshot",
            status="completed",
            events=self._build_session_events(
                workflow_run_id=workflow_run_id,
                impact_result_id=impact_result_id,
                rule_version_id=rule_version_id,
                started_at=started_at,
                completed_at=completed_at,
                matched_cases=len(case_rows),
                matched_portfolios=len(portfolio_rows),
                alerts=alert_feed,
            ),
            interrupts=[],
        )

        self._repository.save_workflow(workflow)
        self._repository.save_impact_result(
            impact_result_id=impact_result_id,
            rule_version_id=rule_version_id,
            workflow_run_id=workflow_run_id,
            severity=highest_severity,
            status="active",
            payload=payload,
        )
        self._repository.save_impact_snapshot(payload)
        self._repository.replace_impact_alerts(
            impact_result_id=impact_result_id,
            rule_version_id=rule_version_id,
            workflow_run_id=workflow_run_id,
            alerts=alert_feed,
        )
        self._repository.replace_impact_entity_links(impact_result_id=impact_result_id, links=entity_links)
        self._repository.replace_remediation_tasks(remediation_items)
        self._repository.replace_notification_deliveries(notifications)
        self._repository.replace_impact_retrieval_traces(
            workflow_run_id=workflow_run_id,
            impact_result_id=impact_result_id,
            rule_version_id=rule_version_id,
            traces=traces,
        )
        self._repository.save_session(session)
        self._repository.replace_session_events(session_id, workflow_run_id, session.events)

        self._repository.append_audit_event(
            AuditEvent(
                id=f"evt_{uuid4().hex}",
                event_type="wave4_pipeline",
                timestamp=completed_at,
                actor="portfolio-impact-workflow",
                summary=f"Impact result {impact_result_id} persisted for {rule_version_id}.",
                entity_type="impact-result",
                entity_id=impact_result_id,
                evidence_refs=[rule_version_id, workflow_run_id, session_id],
            )
        )
        for alert in alert_feed:
            self._repository.append_audit_event(
                AuditEvent(
                    id=f"evt_{uuid4().hex}",
                    event_type="wave4_pipeline",
                    timestamp=completed_at,
                    actor="portfolio-impact-workflow",
                    summary=f"Alert {alert.alert_id} raised for {alert.impacted_entities} impacted entities.",
                    entity_type="alert",
                    entity_id=alert.alert_id,
                    evidence_refs=[rule_version_id, impact_result_id, alert.alert_id],
                )
            )
        for case in case_rows:
            self._repository.append_audit_event(
                AuditEvent(
                    id=f"evt_{uuid4().hex}",
                    event_type="wave4_pipeline",
                    timestamp=completed_at,
                    actor="portfolio-impact-workflow",
                    summary=f"Approved rule version {rule_version_id} traced to impacted case {case.case_id}.",
                    entity_type="case",
                    entity_id=case.case_id,
                    evidence_refs=[rule_version_id, case.alert_id, impact_result_id],
                )
            )

        return {
            "workflow_run_id": workflow_run_id,
            "rule_version_id": rule_version_id,
            "impact_result_id": impact_result_id,
            "status": "completed",
        }

    def _build_trend(self, case_count: int, portfolio_count: int) -> list[SeverityTrendPoint]:
        return [
            SeverityTrendPoint(day="Mon", critical=max(0, case_count - 2), high=max(1, portfolio_count - 1)),
            SeverityTrendPoint(day="Tue", critical=max(1, case_count - 1), high=max(1, portfolio_count)),
            SeverityTrendPoint(day="Wed", critical=max(1, case_count), high=max(1, portfolio_count)),
            SeverityTrendPoint(day="Thu", critical=max(1, case_count), high=max(1, portfolio_count + 1)),
            SeverityTrendPoint(day="Fri", critical=max(1, case_count + 1), high=max(1, portfolio_count + 1)),
        ]

    def _build_geographic_exposure(self, portfolio_rows: list[ImpactPortfolioRow]) -> list[ExposureBar]:
        by_jurisdiction: dict[str, int] = {}
        for item in portfolio_rows:
            by_jurisdiction[item.jurisdiction] = by_jurisdiction.get(item.jurisdiction, 0) + 1
        bars = []
        for jurisdiction, count in sorted(by_jurisdiction.items()):
            bars.append(
                ExposureBar(
                    label=jurisdiction,
                    value=min(100, count * 28 + 24),
                    tone="danger" if count >= 2 else "warning",
                )
            )
        return bars or [ExposureBar(label="HK", value=24, tone="info")]

    def _to_trace_summary(self, trace: dict[str, object]) -> RetrievalTraceSummary:
        return RetrievalTraceSummary(
            trace_id=str(trace["trace_id"]),
            query=str(trace["query"]),
            knowledge_base=str(trace["knowledge_base_id"]),
            mode=str(trace["mode"]),
            permissions_mode=str(trace["permissions_mode"]),
            returned_citations=[str(item) for item in trace["returned_citations"]],
            linked_workflow_run_id=str(trace["workflow_run_id"]),
        )

    def _build_session_events(
        self,
        *,
        workflow_run_id: str,
        impact_result_id: str,
        rule_version_id: str,
        started_at: str,
        completed_at: str,
        matched_cases: int,
        matched_portfolios: int,
        alerts: list[ImpactAlertRow],
    ) -> list[AgUiEvent]:
        return [
            AgUiEvent(
                event_id=f"{workflow_run_id}-1",
                kind="workflow",
                status="completed",
                title="Approved rule delta loaded",
                detail=f"Rule version {rule_version_id} loaded for impact analysis.",
                timestamp=self._offset(started_at, minutes=1),
                event_ref=rule_version_id,
            ),
            AgUiEvent(
                event_id=f"{workflow_run_id}-2",
                kind="workflow",
                status="completed",
                title="Impacted entities matched",
                detail=f"{matched_cases} cases and {matched_portfolios} portfolios matched against active books.",
                timestamp=self._offset(started_at, minutes=3),
                event_ref=impact_result_id,
            ),
            AgUiEvent(
                event_id=f"{workflow_run_id}-3",
                kind="agent",
                status="completed",
                title="AlertAgent drafted impact narrative",
                detail=alerts[0].summary if alerts else "No impact alerts were required.",
                timestamp=self._offset(started_at, minutes=8),
                event_ref=alerts[0].alert_id if alerts else impact_result_id,
            ),
            AgUiEvent(
                event_id=f"{workflow_run_id}-4",
                kind="workflow",
                status="completed",
                title="Tasks and notifications dispatched",
                detail=f"Workflow completed and persisted live impact snapshot at {completed_at}.",
                timestamp=completed_at,
                event_ref=impact_result_id,
            ),
        ]

    def _offset(self, timestamp: str, minutes: int) -> str:
        value = _parse_timestamp(timestamp) + timedelta(minutes=minutes)
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
