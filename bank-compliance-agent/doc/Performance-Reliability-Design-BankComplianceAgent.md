# Performance and Reliability Design for BankComplianceAgent

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Purpose
This document defines the target performance and reliability design for the BankCompliance platform.

It complements, but does not replace:
- the system architecture baseline
- the scheduler design
- the logging, metrics, and observability design
- the governance and audit controls already defined elsewhere in the repository

The goal is to make the platform performant enough for daily compliance operations and reliable enough for regulated, reviewer-mediated workflows.

## 2. Scope
This design covers:
- API responsiveness for reviewer-facing flows
- workflow throughput and completion reliability
- scheduler and background-job resilience
- dependency protection for Azure OpenAI, Foundry IQ, database, and external source fetches
- state durability and recovery behavior in Azure Container Apps
- capacity planning and scaling triggers
- failure isolation, graceful degradation, and rollback posture

This design does not cover:
- detailed security architecture
- detailed audit evidence schema
- full disaster-recovery runbooks for all Azure dependencies

## 3. Current-State Anchors
The design is grounded in the repository's current implementation and known constraints.

Current anchors:
- FastAPI backend for REST and AG-UI-facing APIs
- workflow-driven backend for regulatory update, proposal assessment, portfolio impact, and operational scans
- Azure Container Apps deployment model for backend runtime
- scheduler design already assumes a dedicated scheduler and worker boundary
- observability design already defines metrics, traces, dashboards, and SLO-oriented telemetry

Current reliability constraints that materially affect the design:
- some runtime state is still oriented around MVP deployment patterns rather than a durable production topology
- Azure runtime in this environment does not allow storage designs that depend on SAS or account-key-based Azure Files mounting
- shared EmptyDir state across container replacement is not durable and must not be treated as a reliability primitive
- external regulatory sources and model dependencies can degrade independently and must not be on the critical path for every reviewer action

## 4. Design Principles
- keep synchronous paths short and deterministic wherever possible
- move long-running, retry-heavy, and fan-out work to durable background execution
- treat every workflow step as restartable from persisted state
- design for degraded operation, not only healthy dependencies
- use idempotency at every state-changing boundary
- protect regulated operations from duplicate execution, partial writes, and silent failure
- preserve reviewer productivity even when some intelligence features are degraded

## 5. Service Objectives

### 5.1 User-Facing SLO Targets
| Capability | Target |
|---|---|
| Case list, dashboard, alert list, candidate-rule list API availability | 99.9% monthly |
| Reviewer read APIs p95 latency | less than 1.5 seconds |
| Case detail and audit timeline APIs p95 latency | less than 2.5 seconds |
| AG-UI session event delivery success | 99.9% monthly |
| Proposal assessment workflow completion success | 99.5% monthly |
| Portfolio impact workflow completion success | 99.5% monthly |
| Scheduler due-job dispatch success | 99.9% monthly |

### 5.2 Operational Freshness Targets
| Domain | Target |
|---|---|
| Critical source freshness breach detection | within 30 minutes of scheduled breach window |
| Scheduled rule activation lateness | less than 15 minutes beyond effective time |
| Impact generation after rule activation | within 15 minutes for normal load |
| Notification retry pickup after transient failure | within 4 hours |
| Stuck workflow detection | within 10 minutes |

### 5.3 Recovery Targets
| Failure Class | Target |
|---|---|
| Single backend replica failure | no manual recovery required |
| Single worker replica failure | no job loss; retry via persisted job state |
| Application container replacement | no loss of workflow or scheduler state |
| Regional dependency degradation with fallback path available | service remains available in degraded mode |
| Database restoration event | RPO less than 15 minutes; RTO less than 60 minutes |

## 6. Target Runtime Topology

### 6.1 Recommended Azure Shape
- one frontend container app for reviewer UI
- one backend API container app for synchronous HTTP and AG-UI session orchestration
- one scheduler-dispatch container app or scheduled job for due-work selection
- one or more worker container apps for regulatory, governance, impact, and notification execution
- one durable relational store for domain state, workflow checkpoints, scheduler state, and job execution history
- Application Insights and Log Analytics for telemetry

### 6.2 Reliability Boundary
The backend API process must not be the owner of durable scheduling, retry loops, or in-memory workflow progress.

Required boundary:
- API owns request validation, control-plane commands, read models, and reviewer-session coordination
- scheduler owns due-item selection and dispatch
- workers own long-running execution, retries, and idempotent state transitions
- database owns durable progress, checkpoints, idempotency records, and run history

### 6.3 Explicit Non-Goal Topology
The platform must not depend on:
- in-memory job queues inside the API process
- EmptyDir volumes as durable workflow state
- single-replica execution for business-critical jobs
- direct user-path calls to slow external dependencies when precomputed state is available

## 7. Performance Architecture

### 7.1 Latency Budget by Request Class
| Request class | Budget |
|---|---|
| Overview and list pages | database read plus projection only |
| Case detail and alert detail | database read plus bounded audit lookup |
| Start workflow commands | validate, persist, enqueue, return |
| Reviewer decision commands | validate, persist decision, emit event, return |
| AG-UI progress updates | stream from persisted workflow state or runtime events |

Core rule:
- user-facing HTTP requests should not wait for full regulatory ingestion, proposal assessment, or impact fan-out to finish

### 7.2 Read/Write Path Separation
Use separate mental models for hot reads and long-running writes.

Hot reads:
- dashboard summary
- case queue
- candidate-rule queue
- impact alert queue
- audit timeline summaries

Long-running writes:
- regulatory ingestion and normalization
- grounded retrieval and LLM reasoning
- impact generation and notification fan-out
- compensation scans and retry loops

Implication:
- maintain read-optimized tables or projections for dashboards and queues rather than assembling every screen from raw workflow state on demand

### 7.3 Throughput Controls
The platform should implement bounded concurrency per workload class.

Recommended controls:
- API concurrency separate from worker concurrency
- regulatory ingestion concurrency limited by source and jurisdiction class
- proposal assessment concurrency limited by model quota and reviewer queue policy
- portfolio impact concurrency limited by database write pressure and notification rate
- outbound notification concurrency limited by channel-specific thresholds

This prevents one noisy workload from starving reviewer traffic or saturating shared dependencies.

### 7.4 Caching Strategy
Use caching only where freshness and governance remain acceptable.

Recommended caches:
- short-lived cache for dashboard aggregates and queue counts
- short-lived cache for stable source-registry metadata and rule metadata
- retrieval-result cache only for deterministic lookup steps where permission scope and citation integrity remain intact

Do not cache:
- reviewer-specific entitlements unless invalidation is explicit
- mutable approval status without a strict freshness boundary
- raw sensitive evidence in uncontrolled cache stores

### 7.5 Database Performance Posture
The relational store is the main durability boundary and must be tuned first.

Required posture:
- index queue, status, due-time, and correlation-key columns used by dashboard and scheduler queries
- use pagination for case, alert, audit, and candidate-rule list endpoints
- keep scheduler scans bounded by due time and status, not full-table sweeps
- store large evidence bodies outside hot operational tables and reference them by identifier
- use replace or upsert semantics for deterministic derived artifacts such as impact snapshots and alert projections

## 8. Reliability Architecture

### 8.1 Durable Execution Model
Every long-running operation must follow this sequence:
1. persist intent
2. create idempotency key
3. enqueue or dispatch durable work
4. execute with checkpointed progress
5. persist terminal outcome
6. emit audit and telemetry events

This model prevents request-path loss during container restart and makes retries safe.

### 8.2 Idempotency Requirements
Idempotency keys are mandatory for:
- regulatory ingestion by source and content fingerprint
- rule activation by rule version and effective timestamp
- impact generation by activation event
- notification delivery attempts by alert, recipient, channel, and purpose
- reviewer decision commands by decision request identifier

If the same command is replayed, the system must return the existing durable outcome instead of duplicating writes.

### 8.3 Retry and Backoff Policy
Use bounded retries with jitter.

Recommended policy:
- dependency timeouts: short timeout plus limited immediate retry
- background jobs: exponential backoff with maximum attempt count
- unrecoverable validation failures: no retry
- partial batch failures: isolate failing item and continue the batch

Retries must always be visible in telemetry and job history.

### 8.4 Timeouts and Circuit Breaking
Protect the platform from slow dependencies.

Recommended controls:
- hard timeout on external source fetches
- hard timeout on Foundry retrieval
- hard timeout on Azure OpenAI completion
- circuit breaker on repeated dependency failures or throttling
- degraded-mode routing when circuit is open

The platform must fail fast into a controlled fallback path rather than accumulate hung workers.

### 8.5 Checkpointing and Resume
Workflow stages must checkpoint after each material boundary, including:
- intake persisted
- jurisdiction resolution completed
- retrieval completed
- model reasoning completed
- human review requested
- decision applied
- downstream impact generated

Resume behavior must continue from the last successful checkpoint, not restart the full workflow by default.

### 8.6 Duplicate and Stuck Work Protection
The runtime must detect:
- duplicate active workflow for the same business object when policy disallows concurrency
- scheduler runs that exceed maximum expected duration
- jobs due for too long without dispatch
- workflows paused for human input beyond SLA

These states should raise operational alarms and remain queryable by operators.

## 9. Dependency Resilience

### 9.1 Azure OpenAI
Risks:
- throttling
- transient failure
- elevated latency
- regional outage

Required posture:
- concurrency caps per model deployment
- timeout and retry with jitter
- deterministic fallback for flows already designed to permit it
- feature flag to disable model-backed recommendation paths while preserving manual review paths

### 9.2 Foundry IQ and Retrieval
Risks:
- retrieval unavailability
- empty or low-confidence results
- indexing lag

Required posture:
- deterministic fallback retrieval path where approved by governance
- explicit stale-index detection and alerting
- reject production decisioning when retrieval has neither success nor approved fallback
- do not silently substitute ungrounded model output for grounded reasoning

### 9.3 External Regulatory Sources
Risks:
- DNS failure
- remote site instability
- changed HTML structure
- translation failures for non-English authoritative sources

Required posture:
- source-specific retry policy
- canonical host normalization where needed
- parser fallback and extraction-quality exception routing
- unchanged-source fast path to avoid unnecessary downstream work

### 9.4 Database
Risks:
- connection pool exhaustion
- slow queue scans
- lock contention on high-write artifacts

Required posture:
- bounded connection pools per service
- short transactions around queue claim and checkpoint writes
- read/write query profiling on dashboard and worker hotspots
- backup, restore, and periodic recovery validation

## 10. Graceful Degradation Model
The platform should degrade by feature tier rather than fail as one unit.

### Tier 1: Must Remain Available
- dashboard and queue reads from persisted state
- case, rule, alert, and audit detail views from durable storage
- reviewer decisions already within the system
- operational visibility and manual controls

### Tier 2: Can Degrade with Controls
- AG-UI live richness when REST fallback is available
- automated summarization, draft generation, and explanation quality
- notification fan-out speed when retry path remains intact

### Tier 3: Can Be Temporarily Suspended
- non-critical background reprocessing
- compensation scans with manual override available
- low-priority source ingestion

If dependency health falls below threshold, the system should switch from automation-first to reviewer-first operation rather than block all work.

## 11. Capacity and Scaling Model

### 11.1 Scale Units
Scale independently by workload class:
- frontend on request rate and concurrent sessions
- backend API on HTTP concurrency and p95 latency
- scheduler on due-job backlog and dispatch latency
- workers on queue depth, active runs, and dependency saturation

### 11.2 Azure Container Apps Guidance
Recommended posture:
- backend API minimum replicas greater than zero in non-dev environments
- worker minimum replicas aligned to operational hours and backlog tolerance
- separate scale rules for API and worker services
- avoid sharing one autoscaling policy across dissimilar workloads

### 11.3 Queue-Depth and Backlog Thresholds
Use queue-depth-based scaling where possible.

Initial trigger guidance:
- scale workers out when due-job backlog exceeds one dispatch interval
- scale impact workers out when activation-linked backlog exceeds 10 minutes
- scale API out when p95 latency or concurrent request thresholds are breached
- scale down conservatively to avoid churn during business-hour bursts

### 11.4 Performance Test Targets
The platform should be validated against at least these operating envelopes:
- normal business-day reviewer traffic
- burst of concurrent case reviews after rule publication
- batch of regulatory source updates in one jurisdiction window
- activation event causing multi-case impact fan-out

## 12. Data Durability and Recovery

### 12.1 Durable State Categories
The following must be durable:
- workflow instances and checkpoints
- scheduler definitions and run history
- idempotency keys
- case, rule, alert, remediation, and notification state
- audit evidence and traceable decision records

The following must not be required for recovery:
- in-memory queues
- container-local disk
- EmptyDir volumes

### 12.2 Backup and Recovery Posture
Required posture:
- automated database backups with tested restore path
- periodic restore drill in non-production environment
- documented rebuild path for derived projections and caches
- durable event or job history sufficient to reconstruct incomplete work

## 13. Deployment Reliability

### 13.1 Safe Rollout Strategy
Use controlled rollout for backend and worker changes.

Required controls:
- feature flags for new workflow branches and fallbacks
- one-click rollback path for container revision deployment
- schema changes that remain backward-compatible across one deployment window
- canary validation for latency, error rate, and stuck-run regression before broad rollout

### 13.2 Version Compatibility
The platform must pin and validate:
- AG-UI protocol versions used by frontend and backend
- model deployment names and API versions
- Foundry retrieval contract versions where preview behavior may drift

## 14. Validation Strategy

### 14.1 Pre-Production Validation
- load test hot read APIs
- soak test scheduler and worker loops
- inject dependency timeouts and throttling
- simulate container replacement during active jobs
- validate duplicate-command replay behavior
- validate checkpoint resume from mid-workflow failure

### 14.2 Reliability Game Days
Run drills for:
- backend replica termination during reviewer traffic
- worker termination during proposal assessment and impact generation
- database failover or restore rehearsal
- Azure OpenAI throttling spike
- Foundry retrieval outage with fallback path engaged
- external source DNS or parser failure

### 14.3 Exit Criteria for Pilot Readiness
- core SLOs measured for at least two consecutive weeks
- no job-loss incident on container replacement testing
- degraded-mode playbooks exercised successfully
- recovery drill proves checkpoints, retries, and operator controls work as designed

## 15. Implementation Priorities
Recommended order:
1. move scheduler and worker state to durable database-backed execution history if any residual ephemeral state remains
2. separate API, scheduler, and worker scaling boundaries in Azure
3. add idempotency, timeout, retry, and checkpoint enforcement across all long-running workflows
4. add queue-depth and latency-based autoscaling plus operational alarms
5. run load, chaos, and recovery drills before broader pilot rollout

## 16. Summary
The performance and reliability posture for BankCompliance should be built around one core rule: synchronous reviewer paths stay fast because durable background execution owns heavy work, and heavy work stays safe because every state transition is persisted, idempotent, observable, and restartable.

This is the minimum acceptable operating model for a regulated, workflow-governed compliance platform running on Azure Container Apps with external model and retrieval dependencies.