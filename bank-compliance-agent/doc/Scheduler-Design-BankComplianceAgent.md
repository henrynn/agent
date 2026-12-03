# Scheduler Design

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Purpose
This document defines the target design for time-driven background jobs in the BankCompliance platform.

The goal is to provide an implementation-ready scheduler backlog that:
- identifies which jobs should run on a schedule rather than only through manual API calls
- defines execution frequency and ownership boundaries for each job
- separates API responsibilities from worker responsibilities
- establishes idempotency and retry rules before implementation begins

This document is intentionally aligned to the current repository state:
- FastAPI currently exposes manual workflow trigger endpoints
- workflow classes already exist for regulatory update, proposal assessment, and portfolio impact
- cadence metadata already exists for regulatory sources
- some operational behaviors such as scheduled activation, retries, reminders, and escalation scans are not yet implemented as real background jobs

## 2. Current-State Summary

### 2.1 What Exists Today
- `POST /api/regulatory/workflows/run/{source_id}` manually triggers `RegulatoryUpdateWorkflow`
- `POST /api/workflows/proposal-assessments` manually triggers `ProposalAssessmentWorkflow`
- `POST /api/workflows/portfolio-impact` manually triggers `PortfolioImpactWorkflow`
- candidate-rule decisions can mark a rule as `scheduled` with an `effective_from` timestamp
- source cadence metadata is already stored through `SourceScheduleStatus.next_run_at`
- the pilot readiness payload already computes operational alarms on read

### 2.2 What Does Not Exist Yet
- no real scheduler loop or external scheduler dispatch exists
- no activation worker promotes scheduled rules when `effective_from` is reached
- no compensating job verifies that impact generation happened after activation
- no notification retry or reminder worker exists
- no periodic SLA or overdue scan persists or dispatches operational alarms

## 3. Design Principles
- keep HTTP APIs as control-plane entry points, not long-running execution hosts
- keep scheduled execution in dedicated workers so retries, concurrency, and future horizontal scaling remain manageable
- prefer event-driven execution when a deterministic domain event exists; use scheduled scans as compensation and reliability backstops
- make every scheduled job idempotent at the storage boundary
- store execution history for each scheduled job run so failures and replay are auditable
- preserve manual replay and force-run paths for operations and testing

## 4. Recommended Runtime Boundary

### 4.1 Recommended Architecture
Use an external scheduler plus one or more dedicated worker processes.

Recommended split:
- `api-gateway` in FastAPI: receives manual commands, exposes status, and returns read models
- `scheduler-dispatcher`: determines which jobs are due and enqueues them
- `job-workers`: execute concrete jobs such as ingestion, activation, impact, and notification handling

This is preferred over running scheduling inside the FastAPI process because:
- API lifecycle should not control business-critical timed execution
- process restarts, dev hot reload, or multi-instance API deployment make in-process scheduling fragile
- worker isolation simplifies concurrency limits, retries, and observability

### 4.2 Minimal Implementation Path
If the team wants the smallest first implementation slice, use:
- one scheduler loop process
- one worker process
- one persistent job-run table

This keeps the first implementation simple while preserving the future option to move to a queue-backed or cloud scheduler architecture.

## 5. API / Worker Boundary

### 5.1 API Responsibilities
FastAPI should own:
- manual run endpoints
- force replay endpoints
- job status and recent-run inspection endpoints
- operator commands such as pause, resume, drain, and retry-now
- list and detail views for read models produced by workers

FastAPI should not own:
- periodic polling loops
- long-running retries
- fan-out notification delivery loops
- due-item scans over large operational datasets

### 5.2 Worker Responsibilities
Workers should own:
- scanning due work based on persisted schedule state
- invoking workflow classes and deterministic services
- recording run history and terminal outcome
- performing retry with bounded backoff
- publishing audit and telemetry events
- applying idempotent state transitions at the repository boundary

### 5.3 Suggested Internal Boundaries
Suggested execution ownership by component:

| Component | Responsibility |
|---|---|
| `main.py` / FastAPI | manual trigger, status, admin control surface |
| `scheduler service` | due-job selection, locking, dispatch |
| `regulatory worker` | source ingestion and workflow execution |
| `governance worker` | scheduled rule activation and activation audit |
| `impact worker` | post-activation impact generation and compensation scan |
| `notification worker` | resend, reminder, escalation fan-out |
| `ops worker` | SLA, overdue, stale-source, and stuck-workflow scans |

## 6. Scheduler Design Backlog

### 6.1 Backlog Table
| Job | Trigger Condition | Execution Logic | Idempotency Key | Failure Retry | Recommended Frequency | Primary Boundary |
|---|---|---|---|---|---|---|
| Regulatory Source Ingestion | `now >= next_run_at` for an enabled source, or operator force run | Load due sources from source registry status; fetch source content; fingerprint; skip as `unchanged` when fingerprint matches latest successful run unless forced; on change run regulatory workflow and advance `next_run_at` | `source_id + fingerprint` | Exponential backoff per source; max retry threshold marks source degraded and emits ops alarm | Daily by default per source; higher cadence only for explicitly high-volatility sources | Scheduler dispatch + regulatory worker |
| Scheduled Rule Activation | `now >= effective_from` for rule versions in `scheduled` state | Scan scheduled rule versions due for activation; transition to active/effective state; write audit event; publish activation event; mark activation timestamp | `rule_version_id + effective_from` | Safe retry until activation succeeds; repeated execution after success is a no-op | Hourly during business hours | Scheduler dispatch + governance worker |
| Activation-Triggered Impact Generation | Rule activation completed, or compensating scan finds active rule with no impact snapshot | Execute portfolio impact workflow for newly activated rule version; generate impacted entities, alerts, remediation items, notifications, and traces; skip if impact already exists for same activation unless forced | `rule_version_id + activation_timestamp` | Workflow-level retry with bounded backoff; partial writes must use replace or upsert semantics | Event driven immediately after activation, plus daily compensation scan | Impact worker |
| SLA / Overdue Escalation Scan | Periodic scan window reaches next due time | Scan workflows, source freshness, impact backlog, and remediation due dates; create or update operational alarms; escalate overdue items; optionally assign owner or raise reminder event | `alarm_type + entity_type + entity_id + due_bucket` | Batch retries for scheduler failure; per-entity failures recorded and skipped so one bad record does not block the batch | Twice daily on business days | Scheduler dispatch + ops worker |
| Notification Retry / Reminder | Delivery failed, reminder threshold reached, or acknowledgement overdue | Scan notification deliveries and open alerts; resend failed deliveries; send reminder rounds; escalate channel or recipient after threshold; persist every delivery attempt | `alert_id + recipient + channel + purpose + reminder_round` | Channel-specific retry policy with max attempts; fallback channel or manual escalation after threshold | Failed-send retry every 4 hours; reminder scan daily | Scheduler dispatch + notification worker |

### 6.2 Priority Order
Recommended implementation order:
1. Regulatory Source Ingestion
2. Scheduled Rule Activation
3. Activation-Triggered Impact Generation
4. SLA / Overdue Escalation Scan
5. Notification Retry / Reminder

The first three establish the business-critical closed loop from source change to rule activation to downstream impact.

## 7. Detailed Job Notes

### 7.1 Regulatory Source Ingestion
Why it needs scheduling:
- source cadence already exists in the current model
- manual API triggering is useful for operations but not sufficient for production monitoring

Implementation notes:
- treat each source as an independently scheduled unit
- use persisted `last_run_at`, `next_run_at`, `retry_state`, and latest fingerprint
- only one active ingestion run per `source_id` should be allowed at a time
- unchanged content should still move the schedule window forward and produce an auditable run record

Suggested API surface:
- `POST /api/regulatory/workflows/run/{source_id}?force=true`
- `GET /api/admin/scheduler/jobs/regulatory-sources`
- `GET /api/admin/scheduler/runs?job_type=regulatory-ingestion`

### 7.2 Scheduled Rule Activation
Why it needs scheduling:
- the repository already supports `scheduled` status and `effective_from`
- current behavior still triggers impact too early at decision time instead of at activation time

Implementation notes:
- activation should be the only transition that changes a future-dated approved rule into an active production rule
- activation should emit a deterministic domain event such as `rule_version_activated`
- activation must be no-op if the rule is already active, rejected, or superseded

Suggested API surface:
- `POST /api/admin/scheduler/jobs/rule-activation/run-now`
- `POST /api/admin/rules/{rule_version_id}/activate`
- `GET /api/admin/scheduler/runs?job_type=rule-activation`

### 7.3 Activation-Triggered Impact Generation
Why it should be mostly event driven:
- impact should happen because a rule actually became effective, not simply because a reviewer selected `scheduled`
- scheduled periodic full re-runs are expensive and less semantically correct than activation-linked execution

Implementation notes:
- trigger immediately when activation succeeds
- add a compensating scan that finds active rule versions missing an impact snapshot
- use replace semantics for alert, remediation, and notification records derived from the same activation run

Suggested API surface:
- `POST /api/workflows/portfolio-impact`
- `POST /api/admin/scheduler/jobs/impact-compensation/run-now`
- `GET /api/admin/scheduler/runs?job_type=impact-generation`

### 7.4 SLA / Overdue Escalation Scan
Why it needs scheduling:
- current alarms are derived when the control-plane endpoint is read
- real operations need proactive detection and escalation, not only dashboard-time calculation

Implementation notes:
- treat this as an operational summarization job, not a workflow that mutates primary business records excessively
- separate alarm generation from notification fan-out so alert noise is easier to control
- deduplicate recurring alarms by scope and time bucket

Suggested API surface:
- `POST /api/admin/scheduler/jobs/ops-scan/run-now`
- `GET /api/admin/alarms`
- `GET /api/admin/scheduler/runs?job_type=ops-scan`

### 7.5 Notification Retry / Reminder
Why it needs scheduling:
- reminders, retries, and escalation are ongoing operational behaviors, not one-shot workflow steps

Implementation notes:
- track `attempt_count`, `last_attempt_at`, `next_attempt_at`, `delivery_status`, and `reminder_round`
- keep channel routing logic outside the main impact workflow
- ensure reminder policies differ by severity and recipient role

Suggested API surface:
- `POST /api/admin/scheduler/jobs/notification-retry/run-now`
- `GET /api/admin/notifications/deliveries`
- `GET /api/admin/scheduler/runs?job_type=notification-retry`

## 8. Execution Frequency Recommendations

### 8.1 Recommended Defaults
| Job | Default Frequency | Why |
|---|---|---|
| Regulatory Source Ingestion dispatcher | daily | Most official regulatory sources in this product do not justify intraday polling by default; daily collection is the right baseline |
| Scheduled Rule Activation | hourly during business hours | Future-dated rule activation should happen on the right day with moderate timing precision, but it does not need sub-hour polling in the default operating model |
| Impact compensation scan | daily | This is a reliability backstop, not the primary trigger path; immediate execution should come from the activation event |
| SLA / Overdue Escalation Scan | twice daily on business days | Compliance operations usually work in review cycles rather than minute-by-minute queues; twice daily is enough to surface backlog drift without generating noise |
| Notification failed-send retry scan | every 4 hours | A failed delivery should be retried the same day, but not with chat-system urgency |
| Notification reminder scan | daily | Reminder cadence should align to business-day workflow and avoid repeated nudging within the same day |

### 8.2 Frequency Tuning Rules
- default to business-day cadence, not near-real-time cadence, unless the job controls a legally time-sensitive publication or a materially risky operational handoff
- use daily frequency for source polling, reminder generation, and compensation scans unless a specific source or control requires intraday freshness
- use hourly frequency only for state transitions that must happen close to an effective timestamp, such as scheduled activation
- use twice-daily or every-4-hour scans for operational retries and escalations that should be addressed the same day without creating alert fatigue
- reminder jobs should be severity-aware and calendar-aware rather than globally aggressive
- if a jurisdiction or source later proves to be high-volatility, override that source's policy individually instead of increasing the global default

## 9. Data Model Additions
The current codebase can support a first implementation faster if the scheduler runtime persists its own run metadata.

Recommended additions:

### 9.1 `scheduled_job`
Represents a logical job definition.

Suggested fields:
- `job_id`
- `job_type`
- `enabled`
- `schedule_policy`
- `default_interval_minutes`
- `last_dispatched_at`
- `next_dispatch_at`
- `max_retry_attempts`
- `owner`

### 9.2 `scheduled_job_run`
Represents one concrete execution attempt.

Suggested fields:
- `job_run_id`
- `job_type`
- `business_key`
- `status`
- `attempt`
- `trigger_mode` (`scheduled`, `manual`, `compensation`)
- `started_at`
- `ended_at`
- `idempotency_key`
- `error_code`
- `error_message`
- `correlation_id`

### 9.3 Entity-Level Scheduling Fields
Recommended per-domain fields where needed:
- source schedule state: `last_run_at`, `next_run_at`, `retry_state`, `last_success_at`, `last_failure_at`
- rule activation state: `effective_from`, `activated_at`, `activation_status`
- notification state: `attempt_count`, `last_attempt_at`, `next_attempt_at`, `delivery_status`, `reminder_round`
- alarm state: `alarm_status`, `first_detected_at`, `last_detected_at`, `last_notified_at`

## 10. Failure Handling and Idempotency

### 10.1 Failure Handling Rules
- retries must be bounded and observable
- repeated failure on one entity must not block the entire batch
- all terminal failures should emit an audit or ops event
- manual replay must be possible without corrupting state

### 10.2 Idempotency Rules
- idempotency must be checked against persisted domain state, not only in-memory locks
- every job run should record an idempotency key and business key
- write operations should prefer upsert, replace, or state-checked transition semantics
- downstream fan-out should not resend the same reminder round more than once for the same recipient and channel

### 10.3 Concurrency Rules
- only one active job per entity scope should run at a time
- use row-level claim or lease semantics where possible
- workers should heartbeat long-running jobs so abandoned leases can be recovered

## 11. Operational Controls
Recommended operator controls:
- pause or resume a job type
- force-run one entity now
- replay a failed run
- mark an entity as skipped until a chosen time
- inspect last successful and failed runs
- inspect due backlog size by job type

Recommended dashboards:
- scheduler health by job type
- overdue due-items count by job type
- failure rate by channel and external dependency
- average run time and retry count per worker

## 12. Phased Implementation Plan

### Phase 1
- add scheduler run tables
- implement dispatcher loop
- implement regulatory ingestion due-run logic
- expose job run inspection APIs

### Phase 2
- implement scheduled rule activation
- emit activation event and trigger impact generation
- remove decision-time eager impact generation for future-dated rules

### Phase 3
- implement ops scan and notification retry workers
- persist alarms instead of computing everything only on read
- add operator replay and pause or resume controls

## 13. Recommended Near-Term Decisions
Before implementation starts, the team should explicitly lock:
1. whether scheduled activation changes rule state to `active`, `effective`, or another production status name
2. whether impact generation should fully replace prior alert sets or version them per activation
3. which notification channels are in scope for the first worker version
4. whether SLA alarms are persisted domain objects or an operational projection table
5. whether the first scheduler will be a simple internal process or immediately queue-backed

## 14. Implementation Starting Point
The most pragmatic first slice is:
1. create scheduler metadata tables
2. implement a single dispatcher process
3. implement due-source ingestion
4. implement scheduled rule activation
5. trigger impact generation from activation rather than only from reviewer decision

That path closes the largest current control gap with the least architectural churn.