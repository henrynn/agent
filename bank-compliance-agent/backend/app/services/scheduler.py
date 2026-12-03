from __future__ import annotations

from datetime import UTC, datetime, timedelta
from time import sleep
from uuid import uuid4

from ..models import (
    AuditEvent,
    NotificationDeliverySummary,
    ScheduledJobSummary,
    SchedulerCapabilityBoundary,
    SchedulerDispatchResponse,
    SlaAlarmSummary,
)
from ..repositories import PersistenceRepository
from ..source_registry import SourceRegistryRepository
from ..workflows import PortfolioImpactWorkflow, RegulatoryUpdateWorkflow
from .notification_retry import NotificationRetryPolicy
from .pilot_readiness import PilotReadinessService


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class SchedulerService:
    def __init__(
        self,
        *,
        repository: PersistenceRepository,
        source_registry_repo: SourceRegistryRepository,
        regulatory_workflow: RegulatoryUpdateWorkflow,
        portfolio_impact_workflow: PortfolioImpactWorkflow,
        pilot_readiness: PilotReadinessService,
    ) -> None:
        self._repository = repository
        self._source_registry_repo = source_registry_repo
        self._regulatory_workflow = regulatory_workflow
        self._portfolio_impact_workflow = portfolio_impact_workflow
        self._pilot_readiness = pilot_readiness
        self._notification_retry_policy = NotificationRetryPolicy()

    def bootstrap(self) -> None:
        now = self._now()
        for definition in [
            ScheduledJobSummary(
                job_id="job_regulatory_ingestion",
                job_type="regulatory-ingestion",
                enabled=True,
                schedule_policy="daily",
                default_interval_minutes=24 * 60,
                owner="regulatory-worker",
                next_dispatch_at=now,
            ),
            ScheduledJobSummary(
                job_id="job_rule_activation",
                job_type="rule-activation",
                enabled=True,
                schedule_policy="hourly-business-hours",
                default_interval_minutes=60,
                owner="governance-worker",
                next_dispatch_at=now,
            ),
            ScheduledJobSummary(
                job_id="job_impact_compensation",
                job_type="impact-compensation",
                enabled=True,
                schedule_policy="daily",
                default_interval_minutes=24 * 60,
                owner="impact-worker",
                next_dispatch_at=now,
            ),
            ScheduledJobSummary(
                job_id="job_ops_scan",
                job_type="ops-scan",
                enabled=True,
                schedule_policy="twice-daily",
                default_interval_minutes=12 * 60,
                owner="ops-worker",
                next_dispatch_at=now,
            ),
            ScheduledJobSummary(
                job_id="job_notification_retry",
                job_type="notification-retry",
                enabled=True,
                schedule_policy="4-hour-retry-daily-reminder",
                default_interval_minutes=4 * 60,
                owner="notification-worker",
                next_dispatch_at=now,
            ),
        ]:
            self._repository.save_scheduled_job(definition)

    def list_jobs(self) -> list[ScheduledJobSummary]:
        jobs = self._repository.list_scheduled_jobs()
        regulatory_boundary = self._build_regulatory_capability_boundary()
        return [
            item.model_copy(update={"capability_boundary": regulatory_boundary})
            if item.job_type == "regulatory-ingestion"
            else item
            for item in jobs
        ]

    def list_runs(self, *, job_type: str | None = None, limit: int = 25):
        return self._repository.list_scheduled_job_runs(job_type=job_type, limit=limit)

    def dispatch_due_jobs(self, *, trigger_mode: str = "scheduled", job_types: list[str] | None = None) -> list[SchedulerDispatchResponse]:
        due_jobs = self._repository.list_due_scheduled_jobs(as_of=self._now(), job_types=job_types)
        return [self._dispatch_job(item.job_type, trigger_mode=trigger_mode) for item in due_jobs]

    def run_worker_loop(self, *, poll_interval_seconds: int = 60, once: bool = False, job_types: list[str] | None = None) -> list[SchedulerDispatchResponse]:
        results: list[SchedulerDispatchResponse] = []
        while True:
            results = self.dispatch_due_jobs(trigger_mode="scheduled", job_types=job_types)
            if once:
                return results
            sleep(poll_interval_seconds)

    def run_regulatory_ingestion(self, *, force: bool = False, trigger_mode: str = "manual") -> SchedulerDispatchResponse:
        source_statuses = self._repository.list_source_run_statuses()
        capability_boundary = self._build_regulatory_capability_boundary()
        due_sources = []
        now = self._now()
        for source_id in capability_boundary.supported_keys:
            latest = source_statuses.get(source_id)
            if force or latest is None:
                due_sources.append(source_id)
                continue
            next_run_at = latest.get("next_run_at")
            if next_run_at is None or _parse_timestamp(next_run_at) <= _parse_timestamp(now):
                due_sources.append(source_id)
        runs = []
        completed_count = 0
        failed_count = 0
        skipped_count = 0
        for source_id in due_sources:
            job_run_id = f"jobrun_{uuid4().hex[:12]}"
            started_at = self._now()
            latest = source_statuses.get(source_id)
            run = self._repository.record_scheduled_job_run_start(
                job_run_id=job_run_id,
                job_type="regulatory-ingestion",
                business_key=source_id,
                trigger_mode=trigger_mode,
                started_at=started_at,
                idempotency_key=f"regulatory-ingestion:{source_id}:{(latest or {}).get('next_run_at', 'initial')}",
            )
            try:
                result = self._regulatory_workflow.run_for_source(source_id=source_id, force=force)
                final_status = "skipped" if result["status"] == "unchanged" else "completed"
                finished = self._repository.finish_scheduled_job_run(
                    job_run_id=job_run_id,
                    status=final_status,
                    ended_at=self._now(),
                )
                if final_status == "skipped":
                    skipped_count += 1
                else:
                    completed_count += 1
                runs.append(finished)
            except Exception as exc:
                failed_count += 1
                runs.append(
                    self._repository.finish_scheduled_job_run(
                        job_run_id=job_run_id,
                        status="failed",
                        ended_at=self._now(),
                        error_message=str(exc),
                    )
                )
        self._update_job_dispatch(
            job_type="regulatory-ingestion",
            dispatched_at=now,
            completed_count=completed_count,
            failed_count=failed_count,
        )
        return SchedulerDispatchResponse(
            job_type="regulatory-ingestion",
            trigger_mode=trigger_mode,
            dispatched_count=len(due_sources),
            completed_count=completed_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            capability_boundary=capability_boundary,
            runs=runs,
        )

    def run_rule_activation(self, *, trigger_mode: str = "manual") -> SchedulerDispatchResponse:
        now = self._now()
        due_versions = self._repository.list_due_rule_versions(now)
        runs = []
        completed_count = 0
        failed_count = 0
        for item in due_versions:
            rule_version_id = str(item["rule_version_id"])
            job_run_id = f"jobrun_{uuid4().hex[:12]}"
            self._repository.record_scheduled_job_run_start(
                job_run_id=job_run_id,
                job_type="rule-activation",
                business_key=rule_version_id,
                trigger_mode=trigger_mode,
                started_at=now,
                idempotency_key=f"rule-activation:{rule_version_id}:{item['effective_from']}",
            )
            try:
                activated = self._repository.activate_rule_version(rule_version_id=rule_version_id, activated_at=now)
                self._repository.append_audit_event(
                    AuditEvent(
                        id=f"evt_{uuid4().hex}",
                        event_type="rule_activation",
                        timestamp=now,
                        actor="scheduler",
                        summary=f"Scheduled activation executed for {rule_version_id}.",
                        entity_type="rule-version",
                        entity_id=rule_version_id,
                        evidence_refs=[ref for ref in [activated.get("candidate_rule_id"), activated.get("effective_from")] if ref],
                    )
                )
                if self._pilot_readiness.is_feature_enabled("portfolio_impact_workflow"):
                    self._portfolio_impact_workflow.run_for_rule_version(rule_version_id=rule_version_id, force=True)
                runs.append(
                    self._repository.finish_scheduled_job_run(
                        job_run_id=job_run_id,
                        status="completed",
                        ended_at=self._now(),
                    )
                )
                completed_count += 1
            except Exception as exc:
                failed_count += 1
                runs.append(
                    self._repository.finish_scheduled_job_run(
                        job_run_id=job_run_id,
                        status="failed",
                        ended_at=self._now(),
                        error_message=str(exc),
                    )
                )
        self._update_job_dispatch(
            job_type="rule-activation",
            dispatched_at=now,
            completed_count=completed_count,
            failed_count=failed_count,
        )
        return SchedulerDispatchResponse(
            job_type="rule-activation",
            trigger_mode=trigger_mode,
            dispatched_count=len(due_versions),
            completed_count=completed_count,
            failed_count=failed_count,
            skipped_count=0,
            runs=runs,
        )

    def run_impact_compensation(self, *, trigger_mode: str = "manual") -> SchedulerDispatchResponse:
        now = self._now()
        due_rule_versions = self._repository.list_active_rule_versions_missing_impact()
        runs = []
        completed_count = 0
        failed_count = 0
        skipped_count = 0
        for rule_version_id in due_rule_versions:
            job_run_id = f"jobrun_{uuid4().hex[:12]}"
            self._repository.record_scheduled_job_run_start(
                job_run_id=job_run_id,
                job_type="impact-compensation",
                business_key=rule_version_id,
                trigger_mode=trigger_mode,
                started_at=now,
                idempotency_key=f"impact-compensation:{rule_version_id}",
            )
            try:
                result = self._portfolio_impact_workflow.run_for_rule_version(rule_version_id=rule_version_id, force=True)
                status = "skipped" if result["status"] == "unchanged" else "completed"
                runs.append(self._repository.finish_scheduled_job_run(job_run_id=job_run_id, status=status, ended_at=self._now()))
                if status == "skipped":
                    skipped_count += 1
                else:
                    completed_count += 1
            except Exception as exc:
                failed_count += 1
                runs.append(self._repository.finish_scheduled_job_run(job_run_id=job_run_id, status="failed", ended_at=self._now(), error_message=str(exc)))
        self._update_job_dispatch(job_type="impact-compensation", dispatched_at=now, completed_count=completed_count, failed_count=failed_count)
        return SchedulerDispatchResponse(
            job_type="impact-compensation",
            trigger_mode=trigger_mode,
            dispatched_count=len(due_rule_versions),
            completed_count=completed_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            runs=runs,
        )

    def run_ops_scan(self, *, trigger_mode: str = "manual") -> SchedulerDispatchResponse:
        now = self._now()
        workflows = self._repository.list_workflows()
        source_health = self._build_source_health()
        overdue_tasks = self._repository.list_overdue_remediation_tasks(now[:10])

        for task in overdue_tasks:
            if task.status == "Closed":
                continue
            task.status = "Overdue"
            task.escalation_status = "escalated"
            task.escalated_at = now
            task.last_notified_at = now
            self._repository.update_remediation_task(task)

        alarms = self._build_sla_alarms(workflows=workflows, source_health=source_health, impact=self._repository.get_impact())
        self._repository.save_ops_alarms(alarms)
        self._record_ops_alarm_audit_events(alarms=alarms, scanned_at=now)
        self._update_job_dispatch(job_type="ops-scan", dispatched_at=now, completed_count=1, failed_count=0)
        run = self._repository.record_scheduled_job_run_start(
            job_run_id=f"jobrun_{uuid4().hex[:12]}",
            job_type="ops-scan",
            business_key="control-plane",
            trigger_mode=trigger_mode,
            started_at=now,
            idempotency_key=f"ops-scan:{now[:13]}",
        )
        finished = self._repository.finish_scheduled_job_run(job_run_id=run.job_run_id, status="completed", ended_at=self._now())
        return SchedulerDispatchResponse(
            job_type="ops-scan",
            trigger_mode=trigger_mode,
            dispatched_count=1,
            completed_count=1,
            failed_count=0,
            skipped_count=0,
            runs=[finished],
        )

    def run_notification_retry(self, *, trigger_mode: str = "manual") -> SchedulerDispatchResponse:
        now = self._now()
        due_retries = self._repository.list_due_notification_retries(now)
        current_impact = self._repository.get_impact()
        alert_index = {item.alert_id: item for item in current_impact.alert_feed}
        open_alerts = [item for item in current_impact.alert_feed if item.status != "closed" and item.severity in {"critical", "high"}]
        runs = []
        completed_count = 0
        failed_count = 0
        skipped_count = 0

        for delivery in due_retries:
            job_run_id = f"jobrun_{uuid4().hex[:12]}"
            self._repository.record_scheduled_job_run_start(
                job_run_id=job_run_id,
                job_type="notification-retry",
                business_key=delivery.notification_id,
                trigger_mode=trigger_mode,
                started_at=now,
                idempotency_key=f"notification-retry:{delivery.notification_id}:{delivery.attempt_count}",
            )
            try:
                alert = alert_index.get(delivery.alert_id)
                if alert is None:
                    updated_delivery = delivery.model_copy(
                        update={
                            "attempt_count": delivery.attempt_count + 1,
                            "last_attempt_at": now,
                            "status": "escalated",
                            "next_attempt_at": None,
                            "error_message": "alert context missing during retry",
                        }
                    )
                    new_deliveries: list[NotificationDeliverySummary] = []
                else:
                    updated_delivery, new_deliveries = self._notification_retry_policy.retry_plan(
                        delivery=delivery,
                        alert=alert,
                        now=now,
                    )
                self._repository.update_notification_delivery(updated_delivery)
                self._sync_notification_into_snapshot(current_impact, updated_delivery)
                for new_delivery in new_deliveries:
                    self._repository.create_notification_delivery(new_delivery)
                    self._sync_notification_into_snapshot(current_impact, new_delivery)
                runs.append(self._repository.finish_scheduled_job_run(job_run_id=job_run_id, status="completed", ended_at=self._now()))
                completed_count += 1
            except Exception as exc:
                failed_count += 1
                runs.append(self._repository.finish_scheduled_job_run(job_run_id=job_run_id, status="failed", ended_at=self._now(), error_message=str(exc)))

        existing_deliveries = self._repository.list_notification_deliveries()
        for alert in open_alerts:
            if not self._notification_retry_policy.should_send_reminder(alert=alert, existing_deliveries=existing_deliveries):
                continue
            for delivery in self._notification_retry_policy.reminder_deliveries(
                alert=alert,
                existing_deliveries=existing_deliveries,
                now=now,
            ):
                self._repository.create_notification_delivery(delivery)
                self._sync_notification_into_snapshot(current_impact, delivery)
                existing_deliveries.append(delivery)
                completed_count += 1

        self._repository.save_impact_snapshot(current_impact)
        self._update_job_dispatch(job_type="notification-retry", dispatched_at=now, completed_count=completed_count, failed_count=failed_count)
        if not runs and completed_count == 0:
            skipped_count = 1
        return SchedulerDispatchResponse(
            job_type="notification-retry",
            trigger_mode=trigger_mode,
            dispatched_count=len(due_retries) + len(open_alerts),
            completed_count=completed_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            runs=runs,
        )

    def _dispatch_job(self, job_type: str, *, trigger_mode: str) -> SchedulerDispatchResponse:
        handlers = {
            "regulatory-ingestion": lambda: self.run_regulatory_ingestion(trigger_mode=trigger_mode),
            "rule-activation": lambda: self.run_rule_activation(trigger_mode=trigger_mode),
            "impact-compensation": lambda: self.run_impact_compensation(trigger_mode=trigger_mode),
            "ops-scan": lambda: self.run_ops_scan(trigger_mode=trigger_mode),
            "notification-retry": lambda: self.run_notification_retry(trigger_mode=trigger_mode),
        }
        if job_type not in handlers:
            raise KeyError(job_type)
        return handlers[job_type]()

    def _build_regulatory_capability_boundary(self) -> SchedulerCapabilityBoundary:
        active_source_ids = [item.source_id for item in self._source_registry_repo.list_sources()]
        supported_keys = [source_id for source_id in active_source_ids if self._regulatory_workflow.supports_source(source_id)]
        unsupported_keys = [source_id for source_id in active_source_ids if source_id not in supported_keys]
        return SchedulerCapabilityBoundary(
            scope="runtime-supported-sources",
            message=(
                f"Regulatory ingestion currently supports {len(supported_keys)} of {len(active_source_ids)} active registry sources. "
                "Unsupported sources remain visible in admin responses and are not dispatched until runtime support is implemented."
            ),
            supported_count=len(supported_keys),
            unsupported_count=len(unsupported_keys),
            supported_keys=supported_keys,
            unsupported_keys=unsupported_keys,
        )

    def _sync_notification_into_snapshot(self, impact_payload, delivery: NotificationDeliverySummary) -> None:
        for index, current in enumerate(impact_payload.notifications):
            if current.notification_id == delivery.notification_id:
                impact_payload.notifications[index] = delivery
                break
        else:
            impact_payload.notifications.append(delivery)

    def _record_ops_alarm_audit_events(self, *, alarms: list[SlaAlarmSummary], scanned_at: str) -> None:
        for alarm in alarms:
            evidence_refs = [alarm.scope, alarm.owner, alarm.due_by]
            if alarm.alarm_id.startswith("alarm-task-"):
                evidence_refs.append(alarm.alarm_id.removeprefix("alarm-task-"))
            elif alarm.alarm_id.startswith("alarm-alert-"):
                evidence_refs.append(alarm.alarm_id.removeprefix("alarm-alert-"))
            self._repository.append_audit_event(
                AuditEvent(
                    id=f"evt_{uuid4().hex}",
                    event_type="ops_alarm_state",
                    timestamp=scanned_at,
                    actor="ops-scan",
                    summary=alarm.summary,
                    entity_type="ops-alarm",
                    entity_id=alarm.alarm_id,
                    evidence_refs=evidence_refs,
                )
            )

    def _now(self) -> str:
        return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _update_job_dispatch(self, *, job_type: str, dispatched_at: str, completed_count: int, failed_count: int) -> None:
        job = next((item for item in self._repository.list_scheduled_jobs() if item.job_type == job_type), None)
        if job is None:
            return
        next_dispatch_at = (datetime.now(UTC) + timedelta(minutes=job.default_interval_minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
        if failed_count and completed_count:
            status = "completed_with_failures"
        elif failed_count:
            status = "failed"
        else:
            status = "completed"
        self._repository.update_scheduled_job_dispatch(
            job_type=job_type,
            last_dispatched_at=dispatched_at,
            next_dispatch_at=next_dispatch_at,
            last_status=status,
            last_success_at=dispatched_at if completed_count or not failed_count else None,
        )

    def _build_source_health(self):
        latest = self._repository.list_source_run_statuses()
        jurisdictions = sorted({item.jurisdiction for item in self._source_registry_repo.list_sources() if item.is_active})
        rows = []
        for jurisdiction in jurisdictions:
            jurisdiction_sources = [item for item in self._source_registry_repo.list_sources() if item.jurisdiction == jurisdiction and item.is_active]
            latest_runs = [latest[item.source_id] for item in jurisdiction_sources if item.source_id in latest]
            failures = sum(1 for run in latest_runs if run["status"] != "completed")
            freshness = latest_runs[0]["completed_at"] if latest_runs else "not yet fetched"
            last_success = next((run["completed_at"] for run in latest_runs if run["status"] == "completed"), "n/a")
            status = "healthy" if latest_runs and failures == 0 else "stable" if latest_runs else "lagging"
            parser = "mixed" if any(item.parse_type == "mixed" for item in jurisdiction_sources) else "list+detail"
            rows.append(
                {
                    "jurisdiction": jurisdiction,
                    "status": status,
                    "freshness": freshness,
                    "failures": failures,
                    "parser": parser,
                    "last_successful_fetch": last_success,
                    "source_count": len(jurisdiction_sources),
                }
            )
        return rows

    def _build_sla_alarms(self, *, workflows, source_health, impact):
        alarms = []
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
        for task in self._repository.list_overdue_remediation_tasks(self._now()[:10]):
            if task.status == "Closed":
                continue
            alarms.append(
                SlaAlarmSummary(
                    alarm_id=f"alarm-task-{task.task_id}",
                    scope="remediation-task",
                    severity="high",
                    status="open",
                    summary=f"{task.title} is overdue and requires escalation.",
                    owner=task.owner,
                    due_by=task.due_date,
                )
            )
        for row in source_health:
            if row["status"] != "healthy":
                alarms.append(
                    SlaAlarmSummary(
                        alarm_id=f"alarm-source-{row['jurisdiction'].lower().replace(' ', '-')}",
                        scope="source-health",
                        severity="medium",
                        status="open",
                        summary=f"{row['jurisdiction']} source health is {row['status']} with {row['failures']} recent failures.",
                        owner="Operations",
                        due_by=row["freshness"],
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
        return alarms[:20]

    def _is_stuck(self, workflow) -> bool:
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
