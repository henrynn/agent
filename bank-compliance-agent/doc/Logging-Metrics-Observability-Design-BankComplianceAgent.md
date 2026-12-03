# Logging, Metrics, and Observability Design for BankCompliance

## 1. Scope and Intent

This document defines the target observability design for the current BankCompliance solution.

It covers three engineering pillars:

- structured logging
- metrics and SLO-oriented telemetry
- distributed tracing and operational observability

It also defines how those pillars interact with, but remain distinct from, the existing audit and governance model already present in the product.

This is a design-only document. It does not require code or infrastructure changes in this phase.

## Visual Overview

### Observability Stack Map

```mermaid
flowchart LR
	subgraph Runtime[BankCompliance Runtime]
		FE[Frontend / AG-UI]
		API[FastAPI backend]
		WF[Workflow runtime]
		SCH[Scheduler worker]
		DEP[Dependencies\nAzure OpenAI / Foundry / PostgreSQL / Storage]
	end

	subgraph SignalTypes[Signal Types]
		LOGS[Structured Logs]
		METRICS[Metrics]
		TRACES[Distributed Traces]
		AUDIT[Audit Evidence]
	end

	subgraph AzureObs[Azure Observability]
		APPI[Application Insights]
		LAW[Log Analytics]
		AM[Azure Monitor\nDashboards + Alerts]
	end

	subgraph GovernedStore[Governed Store]
		DB[(Application DB\naudit_event + domain state)]
	end

	FE --> API
	API --> WF
	API --> SCH
	WF --> DEP
	SCH --> DEP

	API --> LOGS
	API --> METRICS
	API --> TRACES
	WF --> LOGS
	WF --> METRICS
	WF --> TRACES
	SCH --> LOGS
	SCH --> METRICS
	SCH --> TRACES
	API --> AUDIT
	WF --> AUDIT
	SCH --> AUDIT

	LOGS --> APPI
	METRICS --> APPI
	TRACES --> APPI
	APPI --> LAW
	LAW --> AM
	AUDIT --> DB
```

## 2. Current-State Anchors

The design is based on the repository's current architecture and deployment shape:

- FastAPI backend with REST APIs and AG-UI session APIs
- workflow-oriented runtime with regulatory update, proposal assessment, portfolio impact, scheduler, notification retry, and ops scan paths
- persisted audit records through `audit_event`
- persisted scheduler run history through scheduler run tables and admin APIs
- Azure Container Apps deployment for backend and scheduler worker
- Azure Log Analytics workspace plus Application Insights already provisioned in `infra/azure/main.bicep`
- `APPLICATIONINSIGHTS_CONNECTION_STRING` already injected into backend and scheduler containers in Azure

Important current limitations:

- audit data exists, but engineering telemetry is not yet modeled consistently
- health signals are derived mostly through domain projections and admin dashboards, not trace-first observability
- LLM fallback warnings exist, but there is no standard log taxonomy for model, retrieval, workflow, and dependency failures
- metrics are visible as business/admin payloads, but are not yet defined as first-class operational telemetry

### Current vs Target Signal Model

```mermaid
flowchart LR
	subgraph Current[Current State]
		C1[Audit events in DB]
		C2[Admin read models\nsource health / workflow health / alarms]
		C3[Container logs\nnot yet standardized]
	end

	subgraph Target[Target State]
		T1[Governed audit evidence]
		T2[Structured JSON logs]
		T3[OpenTelemetry traces]
		T4[Custom metrics + SLOs]
		T5[Dashboards + Alert rules]
	end

	C1 --> T1
	C2 --> T4
	C3 --> T2
	T2 --> T5
	T3 --> T5
	T4 --> T5
```

## 3. Design Goals

The observability design must satisfy five goals.

### 3.1 Runtime Reliability
- identify failing requests, stuck workflows, source degradation, and scheduler drift quickly
- distinguish dependency failures from internal logic failures
- make retry, timeout, fallback, and replay behavior measurable

### 3.2 Governance and Explainability
- correlate engineering telemetry with audit evidence without replacing audit records
- preserve model, prompt, retrieval, fallback, and reviewer context for governed flows

### 3.3 Multi-Component Correlation
- follow one case, rule, alert, or scheduler job across API, workflow, retrieval, model call, persistence, and notification boundaries

### 3.4 Azure-Native Operations
- fit the existing Azure Monitor, Application Insights, Log Analytics, and Container Apps operational model
- avoid introducing a second observability platform in the first implementation wave

### 3.5 Safe Observability for Regulated Data
- prevent logs and traces from becoming uncontrolled copies of confidential business data or raw regulatory evidence
- support regional boundary and identity-propagation observability without leaking protected payloads

## 4. Non-Goals

This design does not attempt to:

- replace the existing `audit_event` model with logs or traces
- store raw documents, full prompts, or full model responses in telemetry backends by default
- introduce full SIEM or security-event monitoring design beyond what is needed for application observability
- redesign product dashboards in this phase

## 5. Observability Layers

The system should use four distinct but linked layers.

### Layering Diagram

```mermaid
flowchart TD
	A[Layer A\nAudit Evidence\nGoverned / append-only / long retention]
	B[Layer B\nStructured Logs\nDebugging / failure diagnosis]
	C[Layer C\nMetrics\nSLOs / trends / alerts]
	D[Layer D\nDistributed Traces\nLatency / dependency path / correlation]

	A --> X[Shared business identifiers]
	B --> X
	C --> X
	D --> X
```

### 5.1 Layer A: Audit Evidence
Source of truth for compliance and reviewer reconstruction.

Examples:
- candidate rule approvals
- case decisions
- rule activation
- ops alarm state changes
- impact alert actions

Primary store:
- application database via `audit_event`

Retention posture:
- long-lived and governance-controlled

### 5.2 Layer B: Structured Application Logs
Primary source for debugging, dependency failure diagnosis, and runtime state inspection.

Primary sink:
- stdout/stderr from containers
- collected by Azure Container Apps and Application Insights / Log Analytics

Retention posture:
- operational retention, not evidence retention

### 5.3 Layer C: Metrics
Primary source for alerting, dashboards, SLO tracking, and trend analysis.

Primary sink:
- Azure Monitor metrics and Application Insights custom metrics

Retention posture:
- medium-term trending and alerting

### 5.4 Layer D: Distributed Traces
Primary source for request path timing, dependency timing, workflow stage timing, and cross-service correlation.

Primary sink:
- Application Insights distributed tracing via OpenTelemetry-compatible instrumentation

Retention posture:
- operational root-cause analysis and performance tuning

## 6. Target Platform Architecture

### 6.1 Recommended Stack
- OpenTelemetry semantic conventions for traces, logs, and metrics
- Azure Monitor Application Insights as the first telemetry backend
- Log Analytics as the central query store
- Azure Container Apps diagnostics as the runtime collection boundary

### 6.2 Why This Fits the Current Project
- Application Insights and Log Analytics already exist in the Azure template
- the backend and scheduler worker already receive the connection string
- Azure-native dashboards and alert rules can operate without introducing another platform
- this keeps engineering observability aligned with the current deployment model and CI/CD strategy

### Azure-Native Observability Architecture

```mermaid
flowchart TD
	CA[Azure Container Apps\nbackend + scheduler] --> OTel[OpenTelemetry instrumentation]
	OTel --> AppI[Application Insights]
	AppI --> LA[Log Analytics Workspace]
	LA --> WB[Azure Workbooks]
	LA --> Alerts[Azure Monitor Alerts]

	DB[(PostgreSQL)] -. dependency spans .-> AppI
	AOAI[Azure OpenAI] -. dependency spans .-> AppI
	Foundry[Foundry IQ / fallback search] -. dependency spans .-> AppI
```

## 7. Core Design Principle: Separate Audit from Telemetry

The repository already has strong audit concepts. Observability must not collapse audit and telemetry into one store.

Recommended rule:

- audit records answer: what governed action happened, who did it, and what evidence backs it
- logs answer: what the software did and why it failed or degraded
- metrics answer: how often, how long, and how healthy
- traces answer: where time and failure occurred across boundaries

Correlation between them should happen through shared identifiers, not through duplicate payload storage.

### Audit vs Telemetry Separation

```mermaid
flowchart LR
	Action[Reviewer action / workflow step / scheduler event]

	Action --> AuditPath[Audit path\nWhat happened\nWho did it\nWhat evidence backs it]
	Action --> TelemetryPath[Telemetry path\nHow the software behaved\nLatency / retries / failures]

	AuditPath --> AuditDB[(audit_event + governed records)]
	TelemetryPath --> Logs[Logs]
	TelemetryPath --> Metrics[Metrics]
	TelemetryPath --> Traces[Traces]

	AuditDB -. correlate by ids .-> Logs
	AuditDB -. correlate by ids .-> Metrics
	AuditDB -. correlate by ids .-> Traces
```

## 8. Correlation Model

Every log, metric dimension, and trace span should carry a consistent correlation envelope where applicable.

### 8.1 Required Correlation Identifiers
- `trace_id`
- `span_id`
- `correlation_id`
- `request_id`
- `workflow_run_id`
- `session_id`
- `case_id`
- `candidate_rule_id`
- `rule_version_id`
- `alert_id`
- `job_run_id`
- `business_key`
- `user_id` or service actor id
- `tenant_region` or data boundary region

### 8.2 Correlation Rules
- one inbound HTTP request gets one root trace
- a workflow run creates a correlated child span tree even if resumed later
- scheduler dispatch creates a `job_run_id` and propagates it into worker logs and spans
- model, retrieval, database, and notification operations become child spans under the current request or workflow root
- audit events should store the most important business identifiers, while logs and traces carry the correlation identifiers needed to join back to them

### Correlation Flow

```mermaid
sequenceDiagram
	participant User as User or Operator
	participant API as API Request
	participant WF as Workflow or Scheduler
	participant DEP as Dependency Call
	participant AUD as Audit Store
	participant OBS as Logs / Metrics / Traces

	User->>API: request with request_id
	API->>WF: propagate trace_id, correlation_id
	WF->>DEP: propagate trace_id, workflow_run_id, job_run_id
	WF->>AUD: write audit event with business ids
	API->>OBS: emit request logs and spans
	WF->>OBS: emit workflow logs, metrics, spans
	DEP-->>OBS: dependency latency and outcome spans
```

## 9. Structured Logging Design

### 9.1 Logging Format
Use JSON structured logs for all application-produced logs.

Every log entry should contain at least:

- `timestamp`
- `severity`
- `service.name`
- `service.instance.id`
- `deployment.environment`
- `message`
- `event.name`
- `event.category`
- correlation identifiers from Section 8 when available

### 9.2 Logical Event Categories
- `http.request`
- `http.response`
- `workflow.lifecycle`
- `workflow.step`
- `agent.execution`
- `llm.request`
- `llm.response`
- `llm.fallback`
- `retrieval.request`
- `retrieval.response`
- `scheduler.dispatch`
- `scheduler.run`
- `notification.delivery`
- `auth.access`
- `ops.alarm`
- `dependency.error`
- `data.boundary`

### 9.3 Severity Rules
- `DEBUG`: local-only deep inspection, generally disabled in shared environments
- `INFO`: state transitions and successful major operations
- `WARNING`: fallback, retry, degraded dependency, validation gap, or partial success
- `ERROR`: failed business or dependency operation that affects one request, run, or entity
- `CRITICAL`: systemic outage, data-boundary enforcement failure, or silent-governance-risk condition

### 9.4 Log Redaction Rules
Never log:

- full prompt text by default
- full model response text by default
- raw document contents
- full retrieval snippets containing regulated content unless explicitly sampled into a secured evidence path
- secrets, tokens, connection strings, identity assertions, or bearer tokens
- customer-submitted confidential payload bodies unless a dedicated secure redaction policy exists

Allowed by default:

- model deployment name, API version, token mode, latency, retry count, fallback path taken
- retrieval knowledge base id, mode, citation count, permission mode, latency
- workflow names, stages, run ids, and business keys
- route names, status codes, durations, and exception classes

### 9.5 Required Log Events by Domain

#### API Layer
- request start and completion
- authenticated identity mode and role evaluation outcome
- authorization rejection reason category

#### Workflow Layer
- workflow start, resume, interrupt, completion, and failure
- per-step start and completion with duration and result status
- replay and retry attempts

#### LLM Layer
- deployment used
- auth mode used
- request latency
- parse validation success or failure
- fallback activation with machine-readable reason code

#### Retrieval Layer
- foundry or fallback mode
- query purpose
- returned citation count
- permission guardrail result
- latency and dependency outcome

#### Scheduler and Worker Layer
- due-job selection count
- run claimed, started, retried, completed, failed
- batch size, completed count, failed count, skipped count

#### Notification Layer
- channel, purpose, reminder round, reroute decision, and retry schedule

### Structured Logging Example Map

```mermaid
flowchart TD
	Event[Runtime event]
	Event --> Fields[Standard fields\ntimestamp\nseverity\nservice.name\nevent.category]
	Event --> Context[Context fields\ntrace_id\nworkflow_run_id\ncase_id\njob_run_id\nregion]
	Event --> Safety[Safety rules\nredaction\nno prompts\nno raw evidence\nno secrets]
	Fields --> JSON[JSON log entry]
	Context --> JSON
	Safety --> JSON
	JSON --> Azure[Container stdout -> Application Insights / Log Analytics]
```

## 10. Metrics Design

### 10.1 Metric Families
Define metrics in six families.

#### A. Availability and Traffic
- request rate by route
- request success rate
- request error rate by route and status family
- active AG-UI session count

#### B. Latency
- API p50, p95, p99 latency by route
- workflow total duration by workflow type
- workflow step duration by workflow and stage
- retrieval latency
- LLM completion latency
- scheduler job run latency

#### C. Reliability and Failure
- exception count by component and exception type
- retry count by workflow, dependency, and scheduler job type
- fallback count by dependency and workflow
- stuck workflow count
- failed scheduler run count
- notification delivery failure count by channel

#### D. Dependency Health
- Azure OpenAI success rate
- Azure OpenAI throttling count
- Foundry IQ success rate and fallback activation rate
- database query failure rate
- storage access failure rate

#### E. Operational Backlog
- open SLA alarm count by severity and scope
- overdue remediation task count
- due scheduler backlog count by job type
- pending manual review case count
- candidate rule review backlog count

#### F. Governance and Model Risk Signals
- human-review-trigger rate
- low-confidence output rate
- fallback-backed recommendation rate
- reviewer override rate
- retrieval-without-citation count

### 10.2 Key Dimensions
Metrics should use bounded, stable dimensions only.

Allowed dimensions:
- environment
- service
- route name
- workflow name
- step name
- job type
- dependency name
- channel
- severity
- region
- status
- model deployment
- fallback mode

Avoid high-cardinality dimensions such as raw case ids, raw user ids, free-text error messages, or document ids on primary metrics.

### 10.3 Initial SLO Set

#### Platform SLOs
- API availability for core GET and POST workflow endpoints
- scheduler dispatch success for due jobs
- admin control plane freshness for workflow and alarm summaries

#### Workflow SLOs
- proposal assessment completion latency
- regulatory ingestion freshness by source class
- ops scan completion within schedule window

#### Dependency SLOs
- Azure OpenAI successful completion rate
- Foundry retrieval success or approved fallback rate

### Metrics Taxonomy

```mermaid
mindmap
	root((Metrics))
		Availability
			request rate
			success rate
			error rate
		Latency
			API latency
			workflow duration
			retrieval latency
			LLM latency
			scheduler duration
		Reliability
			retries
			fallbacks
			stuck runs
			failed jobs
		Dependencies
			AOAI success
			AOAI throttling
			Foundry fallback
			DB failures
		Backlog
			SLA alarms
			overdue tasks
			due job backlog
			manual review queue
		Governance
			override rate
			low confidence rate
			fallback-backed outputs
```

## 11. Distributed Tracing Design

### 11.1 Trace Boundaries
Create traces for:

- inbound HTTP request handling
- scheduler loop dispatch cycle
- each logical workflow run
- each major workflow step
- each retrieval request
- each LLM request
- each database operation group
- each outbound notification attempt

### 11.2 Span Naming Conventions
- `http GET /api/cases/{caseId}`
- `workflow proposal-assessment`
- `workflow.step risk-assessment`
- `retrieval foundry-iq.search`
- `llm azure-openai.chat-completion`
- `db persistence.save_ops_alarms`
- `scheduler ops-scan.run`
- `notification email.retry`

### 11.3 Required Span Attributes
- all correlation fields from Section 8 as applicable
- `workflow.name`
- `workflow.stage`
- `job.type`
- `dependency.type`
- `dependency.target`
- `llm.deployment`
- `llm.api_version`
- `retrieval.mode`
- `fallback.activated`
- `security.region_boundary`

### 11.4 Trace Sampling Strategy

Recommended initial policy:
- 100% sample errors
- 100% sample fallback events
- 100% sample scheduler failures
- 100% sample approval-critical workflow interruptions and resumes
- baseline probabilistic sampling for healthy high-volume traffic

This avoids losing the most important regulated-runtime diagnostics while controlling cost.

### Trace Topology

```mermaid
flowchart TD
	Root[Root span\nHTTP request or scheduler dispatch]
	Root --> WFSpan[Workflow span]
	WFSpan --> Step1[Step span\npolicy or risk stage]
	WFSpan --> Step2[Step span\nretrieval stage]
	WFSpan --> Step3[Step span\nreview or publish stage]
	Step2 --> Retrieval[Dependency span\nFoundry or fallback search]
	Step1 --> LLM[Dependency span\nAzure OpenAI]
	WFSpan --> DB[Dependency span\nPersistence repository]
	WFSpan --> Notify[Dependency span\nNotification delivery]
```

## 12. Domain-Specific Observability Model

### 12.1 Regulatory Update Flow
Observe:
- source polling freshness
- material-change detection rate
- normalization failures
- translation lineage generation failures
- retrieval trace success
- candidate rule production latency

### 12.2 Proposal Assessment Flow
Observe:
- case intake count
- policy conflict detection rate
- risk score distribution
- low-confidence and manual-review routing rate
- AG-UI interrupt and resume count
- fallback-backed approval rate

### 12.3 Portfolio Impact Flow
Observe:
- impact generation latency per activated rule
- alert volume by severity
- remediation backlog age
- notification delivery reliability

### 12.4 Scheduler and Ops Control Plane
Observe:
- due backlog size by job type
- run success and failure rate
- job run duration and retry rate
- stale source count
- stuck workflow count
- overdue remediation count

### 12.5 Governance and Pilot Controls
Observe:
- feature flag state changes
- fallback drill execution and result
- rollback rehearsal status
- regional boundary degradation events
- identity propagation failures

### Domain Signal Flow

```mermaid
flowchart LR
	Regulatory[Regulatory update flow] --> Signals[Observability signals]
	Assessment[Proposal assessment flow] --> Signals
	Impact[Portfolio impact flow] --> Signals
	Scheduler[Scheduler and ops flow] --> Signals
	Governance[Governance and pilot controls] --> Signals

	Signals --> Logs[Logs]
	Signals --> Metrics[Metrics]
	Signals --> Traces[Traces]
	Signals --> Audit[Audit evidence]
```

## 13. Proposed Dashboards

### 13.1 Engineering Operations Dashboard
- request volume, error rate, latency
- top failing routes
- top failing dependencies
- backend vs scheduler health split

### 13.2 Workflow Reliability Dashboard
- workflow run counts by status
- stuck runs by workflow
- retry counts by workflow step
- interrupt and resume counts

### 13.3 Retrieval and Model Dashboard
- Azure OpenAI latency and error rate
- throttle count and fallback rate
- Foundry IQ availability and fallback usage
- retrieval citation volume and empty-result rate

### 13.4 Scheduler Dashboard
- due backlog by job type
- last successful run by job type
- failed runs and retry trend
- ops alarm generation trend

### 13.5 Governance Dashboard
- fallback drill history
- rollback readiness
- model deployment usage split
- reviewer override trend
- manual review trigger trend

### 13.6 Regional Boundary Dashboard
- confidential region status
- cross-region block or deny count
- region-specific dependency degradation

### Dashboard Portfolio

```mermaid
flowchart TD
	Ops[Engineering Operations Dashboard]
	Workflow[Workflow Reliability Dashboard]
	Model[Retrieval and Model Dashboard]
	Sched[Scheduler Dashboard]
	Gov[Governance Dashboard]
	Region[Regional Boundary Dashboard]

	Ops --> Alerting[Alerting decisions]
	Workflow --> Alerting
	Model --> Alerting
	Sched --> Alerting
	Gov --> GovernanceReview[Governance review]
	Region --> GovernanceReview
```

## 14. Alerting Design

### 14.1 Alert Classes

#### P1 Immediate Alerts
- backend unavailable
- scheduler worker unavailable
- data-boundary enforcement failure
- audit-write failure for approval-critical actions
- Azure OpenAI and fallback both unavailable for governed flows

#### P2 Fast Response Alerts
- stuck workflow threshold exceeded
- source freshness breach for critical sources
- repeated scheduler run failures
- notification retry budget exhausted for critical alerts

#### P3 Investigative Alerts
- rising fallback rate
- rising reviewer override rate
- unusual retrieval empty-result rate
- latency regression on core workflow endpoints

### 14.2 Alert Routing
- platform engineering owns runtime and dependency alerts
- operations owns source health, scheduler backlog, and notification retry alerts
- compliance and legal own governance-quality alerts such as high low-confidence rate or abnormal manual-review queue growth

### Alert Routing Model

```mermaid
flowchart LR
	P1[P1 Immediate]
	P2[P2 Fast Response]
	P3[P3 Investigative]

	P1 --> Eng[Platform engineering]
	P1 --> Ops[Operations]
	P2 --> Ops
	P2 --> Eng
	P3 --> Comp[Compliance / Legal]
	P3 --> Eng
```

## 15. Azure Resource Design

### 15.1 Keep and Extend Existing Resources
Reuse existing:
- Log Analytics workspace
- Application Insights component
- Azure Container Apps diagnostics

Add in later implementation phases only if needed:
- Azure Monitor alert rules
- action groups
- workbook dashboards
- diagnostic settings for additional Azure resources if storage, Key Vault, or database telemetry needs to be centralized

### 15.2 Resource-to-Telemetry Mapping
- FastAPI backend: request logs, traces, dependency spans, business-adjacent custom metrics
- scheduler container: worker logs, job-run metrics, worker heartbeat metrics
- Azure OpenAI: dependency latency and failure telemetry from client spans, not payload duplication
- PostgreSQL: dependency timings and query error classifications, not full SQL text by default

### Azure Resource Mapping

```mermaid
flowchart LR
	Backend[Backend container] --> AppI[Application Insights]
	Scheduler[Scheduler container] --> AppI
	AppI --> LAW[Log Analytics]
	LAW --> Dash[Workbooks / Queries]
	LAW --> Alerts[Alert rules / Action groups]

	Backend -. dependency spans .-> PG[(PostgreSQL)]
	Backend -. dependency spans .-> AOAI[Azure OpenAI]
	Backend -. dependency spans .-> FIQ[Foundry IQ / fallback]
	Scheduler -. job telemetry .-> Alerts
```

## 16. Data Handling and Privacy Controls

### 16.1 Telemetry Data Classification
- public operational metadata: safe for standard ops telemetry
- internal-sensitive runtime metadata: allowed with controlled retention
- confidential business content: excluded or redacted
- regulated evidence content: excluded from telemetry and preserved only in governed stores

### 16.2 Redaction Requirements
- mask account numbers, customer identifiers, free-text reviewer comments when mirrored into logs
- hash or suppress document identifiers if they imply confidential case context outside approved environments
- truncate exception payloads from third-party SDKs before export when they may echo request content

### 16.3 Region and Residency Requirements
- telemetry should include region-boundary attributes
- engineering dashboards may aggregate status across regions
- confidential content must not be copied into cross-region telemetry stores unless explicitly approved by policy

## 17. Runbook Alignment

Observability must support the pilot operating procedure and admin control plane.

Required runbook queries and views:
- find all telemetry for one `workflow_run_id`
- find all failures for one `job_run_id`
- find all fallback-backed outputs in a time range
- find all source freshness breaches by jurisdiction
- find all notification reroutes for critical alerts
- find all regional-boundary degraded events in a time range

### Runbook Query Flow

```mermaid
flowchart TD
	Incident[Incident or anomaly]
	Incident --> IDs[Start with id\nworkflow_run_id / job_run_id / case_id / alert_id]
	IDs --> Traces[Inspect traces]
	IDs --> Logs[Inspect logs]
	IDs --> Audit[Inspect audit timeline]
	Traces --> Diagnosis[Root cause diagnosis]
	Logs --> Diagnosis
	Audit --> Diagnosis
```

## 18. Recommended Phased Delivery

### Phase 1: Foundation
- define telemetry schema and correlation ids
- define log taxonomy and redaction policy
- define initial metric catalog and dashboard set
- define alert severity and ownership model

### Phase 2: Runtime Instrumentation
- instrument HTTP, workflows, scheduler, retrieval, LLM, and notifications
- emit custom metrics and trace spans into Application Insights
- create Azure Monitor workbooks and alert rules

### Phase 3: Governance-Grade Observability
- add fallback, override, and manual-review trend dashboards
- add region-boundary and model-governance telemetry packs
- add operational runbooks and KQL query library

### Delivery Roadmap

```mermaid
flowchart LR
	P1[Phase 1\nSchema + taxonomy + metrics catalog] --> P2[Phase 2\nInstrumentation + dashboards + alerts]
	P2 --> P3[Phase 3\nGovernance-grade observability + runbooks]
```

## 19. Design Decisions to Lock Before Implementation

1. whether OpenTelemetry is mandatory for all telemetry or only for tracing at first
2. whether logs are emitted directly as JSON or normalized by a logging adapter layer
3. which model-governance signals must become custom metrics in the first release
4. whether notification and scheduler telemetry require separate Azure Monitor alert policies by severity tier
5. whether production sampling for healthy requests is environment-wide or route-specific

## 20. Recommended Near-Term Decision

The most pragmatic implementation path is:

1. keep `audit_event` as the evidence system of record
2. standardize engineering telemetry on OpenTelemetry plus Azure Monitor
3. instrument backend and scheduler first, because they already run inside the existing Application Insights boundary
4. expose only low-cardinality, privacy-safe custom metrics in the first release
5. let frontend observability remain secondary until backend and worker telemetry are stable

This matches the current project design: workflow-centric, audit-preserving, Azure-native, and safe for pilot governance.