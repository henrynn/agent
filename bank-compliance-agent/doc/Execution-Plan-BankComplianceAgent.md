# Execution Plan

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Purpose
This document translates the current requirements baseline, system architecture, and technical design into an implementation plan that can be executed by product, engineering, compliance, and design teams.

The plan assumes:
- backend implementation in Python
- multi-agent orchestration based on Microsoft Agent Framework
- iterative delivery from the current MVP codebase
- Phase 1 focus on monitored jurisdictions in Asia-Pacific plus key global sources

## 2. Execution Goals
- evolve the current MVP into a governed multi-agent platform
- keep existing frontend contracts stable where practical
- add a live interaction layer for reviewer workflows without coupling the product to a single frontend implementation
- prioritize regulatory update processing and proposal assessment before broader expansion
- deliver auditability, approval controls, and evidence lineage before aggressive automation

## 3. Delivery Strategy
Use five execution waves. Each wave produces a usable increment and closes a specific risk.

1. Foundation and control plane
2. Regulatory update workflow
3. Proposal assessment workflow
4. Portfolio impact and alerting
5. Regional hardening and production readiness

Recommended cadence:
- 2-week sprints
- 10 to 12 weeks for a realistic Phase 1 implementation

## 4. Workstreams

### 4.1 Product and Compliance
- finalize Phase 1 market and product scope
- confirm approval thresholds and maker-checker rules
- define risk scoring and escalation criteria
- curate evaluation sets for legal reasoning and case assessment

### 4.2 Backend and Platform
- add persistence, workflow runtime, agent host, and event model
- implement source ingestion and document normalization
- add AG-UI endpoint adapters, thread/session handling, and interrupt-resume plumbing on the FastAPI edge
- implement Foundry IQ knowledge-base sync, retrieval gateway, and fallback retrieval path
- implement rule governance and audit services

### 4.3 Frontend
- adapt existing screens to live workflow state and persisted data
- add event streaming, AG-UI session handling, approval interactions, and error states
- expose conflict explanations, evidence lineage, and SLA indicators

### 4.4 Data and Knowledge
- operationalize source registry assets
- define rule taxonomy, policy overlays, and translation lineage model
- define Foundry IQ knowledge-base partitioning, grounding policy, and retrieval trace model
- prepare seed datasets for test and demo workflows

### 4.5 Quality and Governance
- build golden datasets for extraction and conflict resolution
- define acceptance criteria for agent quality and workflow reliability
- implement audit and model-risk controls

## 5. Execution Waves

## 5.1 Wave 1: Foundation and Control Plane
Duration:
- Sprint 1 to Sprint 2

Objectives:
- turn the demo backend into a persistent service baseline
- create the skeleton for workflows, agents, repositories, and event contracts
- preserve current API shape used by the frontend

Backend scope:
- add database schema for sources, documents, candidate rules, rule versions, cases, assessments, and audit events
- add object storage abstraction for raw and normalized source content
- create `backend/app/workflows/`, `agents/`, `services/`, `repositories/`, and `events/`
- create `backend/app/ag_ui/` for endpoint registration, shared-state schemas, and interrupt/resume adapters
- create `backend/app/foundry_iq/` for knowledge-base sync and retrieval adapters
- define knowledge-base configuration, region mapping, and permission strategy for Foundry IQ
- pin an initial AG-UI package version and define an internal adapter boundary so protocol changes do not leak through the codebase
- introduce configuration management and environment profiles

Frontend scope:
- keep existing pages functional against persisted seed data
- prove one AG-UI-backed live workflow surface against a stubbed workflow
- add support for loading, empty, and error states

Compliance scope:
- lock Phase 1 market list
- lock product taxonomy and user roles
- define approval policy for candidate rules and escalated cases

Deliverables:
- persistent backend skeleton
- migration baseline
- event contract baseline
- AG-UI endpoint skeleton and one end-to-end spike for live reviewer interaction
- Foundry IQ gateway skeleton and configuration model
- updated seed data model

Exit criteria:
- current UI flows still work
- data survives restart
- audit events are written for core actions
- one workflow stub can stream into the frontend through the AG-UI adapter boundary
- Foundry IQ configuration and fallback retrieval design are implementation-ready

## 5.2 Wave 2: Regulatory Update Workflow
Duration:
- Sprint 3 to Sprint 4

Objectives:
- implement the end-to-end regulatory update flow from source fetch to candidate rule review
- make multi-agent orchestration real for the first time in the codebase

Backend scope:
- implement ingestion worker with source scheduling, fetch retry, and content fingerprinting
- implement document worker for normalization, segmentation, and translation artifact tracking
- implement Foundry IQ knowledge-base sync after normalization
- implement retrieval gateway for grounded context lookup
- implement retrieval trace persistence for query, citation, and workflow linkage
- implement AG-UI-backed interrupt and resume flow for candidate-rule review
- implement `RegulatoryWatchAgent`, `LegalReasoningAgent`, `PolicyConflictAgent`, and `RuleMappingAgent`
- implement `RegulatoryUpdateWorkflow`
- persist candidate rules and approval tasks

Frontend scope:
- connect Regulatory Watch and Rule Review screens to live data
- use AG-UI sessions for in-progress workflow activity, approval interrupts, and streamed review context
- show workflow stage, confidence, citations, conflict flags, and reviewer decisions

Compliance scope:
- define gold-standard examples for five to ten representative rule changes
- validate candidate rule shape and reviewer evidence package

Deliverables:
- live regulatory update workflow
- live Foundry IQ sync and retrieval path for regulatory updates
- reviewer workbench backed by persistence and AG-UI live sessions
- first evaluation set for legal extraction quality

Exit criteria:
- one monitored source can complete fetch -> normalize -> Foundry IQ sync -> grounded retrieval -> candidate-rule creation
- reviewer can approve or reject a candidate rule
- reviewer can receive and resolve the approval step in the same AG-UI thread used to observe the workflow
- every candidate rule retains evidence and citation lineage
- retrieval traces exist for grounded reasoning steps

## 5.3 Wave 3: Proposal Assessment Workflow
Duration:
- Sprint 5 to Sprint 6

Objectives:
- support advisor-submitted proposal review against active rules and internal policies
- generate draft compliance documentation with governed escalation

Backend scope:
- implement case persistence and jurisdiction resolution logic
- implement Foundry IQ retrieval for applicable rules, policy overlays, and data-sovereignty constraints
- implement `RiskAssessmentAgent` and `DocumentGenerationAgent`
- implement `ProposalAssessmentWorkflow`
- implement AG-UI thread-scoped interaction for assessment clarification and escalation pauses
- add policy-overlay retrieval and stricter-rule-wins evaluation logic

Frontend scope:
- connect Case Queue and Case Workspace to live workflow data
- connect Case Workspace to AG-UI live session updates and resume actions
- display jurisdiction applicability, missing evidence, risk factors, and generated memo

Compliance scope:
- define case-intake schema and required supporting evidence
- calibrate recommendation statuses and escalation triggers

Deliverables:
- proposal assessment workflow
- case grounding through Foundry IQ with citation-backed retrieval
- draft memo generation
- case review screens backed by persisted workflow state and AG-UI live sessions

Exit criteria:
- a submitted case receives a recommendation and evidence package
- escalated cases can be routed to legal or compliance review
- a paused case assessment can resume in the same AG-UI thread after reviewer input
- generated memo includes citations and draft labeling
- grounded retrieval includes both financial-regulation and data-sovereignty evidence where applicable

## 5.4 Wave 4: Portfolio Impact and Alerting
Duration:
- Sprint 7 to Sprint 8

Objectives:
- connect approved rule changes to downstream impact analysis and alert routing

Backend scope:
- implement `PortfolioImpactWorkflow`
- implement `AlertAgent`
- implement retrieval of related rules, prior alerts, and remediation context through Foundry IQ
- add impacted-entity matching, severity scoring, and remediation task creation
- add notification worker for UI and outbound channels

Frontend scope:
- connect Impact and Alerts dashboard to persisted impact results
- add acknowledgement, owner assignment, and closure tracking

Compliance scope:
- define severity taxonomy and remediation SLA
- define which regulatory domains require immediate fast-path alerting

Deliverables:
- rule-impact pipeline
- alert dashboard with remediation tasks
- Foundry IQ-backed impact context retrieval and traceability
- end-to-end traceability from rule version to impacted cases

Exit criteria:
- approval of a rule version produces downstream impact records
- high-severity alerts are visible in the UI with ownership and status
- audit timeline shows the full source-to-impact chain
- impact workflows can reconstruct retrieval traces used for alert narrative generation

## 5.5 Wave 5: Regional Hardening and Production Readiness
Duration:
- Sprint 9 to Sprint 10, with hardening buffer if needed

Objectives:
- prepare the platform for controlled pilot rollout
- close the largest operational and governance risks

Backend and platform scope:
- implement regional deployment boundaries for confidential data
- add authN/authZ integration
- add observability dashboards, SLA alarms, and operational runbooks
- add feature flags and kill switches for agent capabilities
- harden AG-UI version pinning, compatibility testing, and rollback path
- harden Foundry IQ permission strategy, identity propagation, and knowledge-base partitioning
- implement and validate fallback search path when Foundry IQ features are unavailable or restricted
- harden retry, timeout, and replay behavior

Frontend scope:
- add admin and operational diagnostics where needed
- expose source health, workflow retries, and stuck-run handling

Compliance and governance scope:
- sign off golden datasets and model-governance controls
- define pilot operating procedure and exception management

Deliverables:
- pilot-ready environment
- operational dashboards
- AG-UI compatibility test matrix and rollback runbook
- Foundry IQ permissions and fallback runbook
- runbooks and governance pack

Exit criteria:
- pilot users can execute the Phase 1 scenarios under controlled access
- regional data-handling rules are enforced
- workflow reliability and audit controls meet pilot threshold
- AG-UI-powered reviewer flows pass compatibility and rollback rehearsal
- retrieval permissions, fallback search path, and knowledge-base partitioning pass pilot governance review

## 6. Sprint-by-Sprint View

| Sprint | Focus | Main Output |
|---|---|---|
| 1 | Persistence and repo structure | migrations, repositories, service skeleton |
| 2 | Event model and control plane | audit events, config, seeded persistent APIs, AG-UI adapter skeleton, Foundry IQ config skeleton |
| 3 | Ingestion and normalization | source runner, raw document store, normalized artifacts, knowledge-base sync |
| 4 | Rule extraction and review | multi-agent regulatory workflow, grounded retrieval, AG-UI reviewer thread, candidate rule approval |
| 5 | Case intake and rule resolution | persisted cases, jurisdiction resolution, retrieval policy wiring |
| 6 | Risk assessment and document generation | proposal workflow, citation-backed memo output, AG-UI case interaction |
| 7 | Impact calculation | rule-to-portfolio/case impact matching, retrieval traces |
| 8 | Alerts and remediation UI | impact dashboard, notifications, task handling |
| 9 | Security and regional controls | auth, residency controls, feature flags, Foundry IQ permissions |
| 10 | Hardening and pilot prep | runbooks, telemetry, fallback search path, UAT fixes |

## 7. Dependency Map

### 7.1 Critical Dependencies
- source registry must be operational before live ingestion starts
- rule taxonomy and policy overlay must be defined before rule mapping stabilizes
- approval policy must be locked before candidate-rule review goes live
- case schema must be defined before proposal workflow implementation
- golden datasets must exist before agent quality can be accepted
- Foundry IQ knowledge-base structure and partitioning must be defined before grounded retrieval can stabilize
- retrieval permission policy must be defined before confidential policy overlays or case-adjacent knowledge are connected

### 7.2 External Dependencies
- access to official regulatory sources and any enterprise-approved scraping/network controls
- model hosting and credentials for Agent Framework integrations
- Foundry IQ or Azure AI Search provisioning, credentials, and environment access
- object storage and database environment
- identity provider integration for reviewer access

## 8. Roles and Ownership
- Product owner: scope, prioritization, and acceptance
- Compliance lead: rule taxonomy, approval policy, gold-set validation
- Legal lead: ambiguity handling and precedence sign-off
- Backend lead: workflows, services, persistence, and agent integration
- Knowledge/RAG lead: Foundry IQ sync, retrieval quality, partitioning, and fallback design
- Frontend lead: reviewer and dashboard experience
- Platform engineer: deployment, observability, security, and runtime operations
- QA lead: integration, workflow, and evaluation testing

## 9. Key Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Legal extraction quality is unstable across markets | low trust and high manual rework | start with constrained markets and gold datasets; require reviewer approval |
| Translation quality is insufficient for Chinese or Japanese legal text | wrong interpretation or escalation overload | preserve original text, track translation confidence, add legal review threshold |
| Source structures change frequently | ingestion failures and blind spots | add source-health alerts, parser strategy versioning, manual fallback runbook |
| Too much logic is placed in agents | loss of control and hard-to-audit behavior | keep activation, persistence, and enforcement deterministic |
| Foundry IQ retrieval quality is unstable or overly broad | low-confidence grounding and noisy citations | add retrieval traces, gold-query evaluation, and bounded grounding policies |
| Foundry IQ preview constraints or service limitations block rollout | schedule risk and architecture churn | maintain fallback search path on direct Azure AI Search/index retrieval |
| Permissions are not enforced consistently in grounded retrieval | confidential knowledge exposure | implement deterministic gateway, identity propagation, and per-knowledge-base policy checks |
| Scope expands too early across jurisdictions and products | delivery slip | freeze Phase 1 markets and product families in Wave 1 |
| Frontend outruns backend maturity | rework and contract churn | preserve current API contracts and evolve incrementally |

## 10. Acceptance Metrics
- regulatory update workflow completes end to end for Phase 1 pilot sources
- candidate rules are reviewable with citations and approval history
- proposal assessment returns recommendation plus evidence package
- impact analysis produces actionable alerts tied to approved rule versions
- audit timeline reconstructs source -> workflow -> approval -> impact
- Foundry IQ retrieval traces reconstruct query -> citation -> workflow linkage
- fallback search path works for at least one controlled pilot flow
- critical scenarios are handled within defined SLA during pilot

## 11. Immediate Next Actions
1. Confirm the Phase 1 jurisdiction and product list.
2. Create the persistence schema and repository layer in `backend`.
3. Add the workflow and agent package skeleton under `backend/app/`.
4. Add the Foundry IQ gateway and knowledge-base configuration skeleton under `backend/app/`.
5. Lock the candidate-rule approval policy with compliance stakeholders.
6. Define Foundry IQ knowledge-base partitioning, permission strategy, and fallback retrieval path.
7. Start Wave 2 with one representative regulatory source and one representative case type.

## 12. Traceability
This execution plan is based on:
- [`Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md)
- [`System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md)
- [`Detailed-Technical-Design-Microsoft-Agent-Framework.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\Detailed-Technical-Design-Microsoft-Agent-Framework.md)
