# Detailed Technical Design

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Purpose
This document defines the implementation-oriented technical design for the current BankCompliance platform baseline and its next-step evolution. It replaces the earlier split between detailed technical design, monitoring-flow design, source-registry narrative design, and the .NET-oriented Microsoft Agent Framework note.

This design reflects the repository as it exists today:
- Python backend services
- FastAPI for the API, control-plane surface, and AG-UI-compatible session endpoints
- React + Vite reviewer workbench frontend
- persisted runtime state backed by PostgreSQL in Azure and deterministic demo fallback when a database is not configured
- Microsoft Agent Framework-aligned workflow and agent packages, with deterministic fallback paths where hosted runtime features are not yet fully enabled
- Foundry IQ gateway/configuration abstractions for retrieval partitioning, tracing, and control-plane readiness checks
- human-governed activation for production rules and high-risk recommendations

## 2. Current-State Assessment
The current repository is beyond a static MVP and now implements a working Wave 1-5 baseline:
- a FastAPI backend under `backend/app`
- a React frontend under `frontend/src`
- persisted workflow, review, case, impact, and audit state through `PersistenceRepository`
- seeded source-registry and demo runtime data when running without a database
- workflow packages for regulatory update, proposal assessment, and portfolio impact
- agent packages for regulatory update, proposal assessment, and portfolio impact reasoning responsibilities
- AG-UI-compatible session and resume endpoints under `backend/app/ag_ui/router.py`
- Foundry IQ gateway/configuration code that resolves regional knowledge partitions and records retrieval traces
- scheduler services and admin control-plane APIs for dispatching ingestion, rule activation, compensation, ops scan, and notification retry jobs
- Azure deployment automation for Container Apps, PostgreSQL Flexible Server, Key Vault, storage accounts, Log Analytics, Application Insights, managed identity, and optional Azure OpenAI wiring

Current limitations relative to the desired production target:
- AG-UI support is currently session-oriented and fallback-friendly, not a full streaming event transport with browser push
- workflow and agent abstractions are present, but some reasoning paths still use deterministic fixtures or deterministic fallback execution instead of a fully live multi-agent runtime
- Foundry IQ integration is implemented as a gateway/configuration and trace boundary; production knowledge-base synchronization and live enterprise retrieval still need to be completed in Azure
- regional data boundaries are modeled through knowledge partitions and confidential storage account allocation, but production-grade multi-region runtime isolation is not fully deployed yet
- scheduler execution is currently colocated with the backend runtime in Azure Container Apps, which keeps operations simple but does not yet provide an independently scaled worker topology

The technical design below therefore describes the implemented baseline first, then the controlled evolution path.

## 3. Service Topology

### 3.1 Runtime Services
| Service | Current Responsibility | Current Technology / Shape |
|---|---|---|
| `frontend-workbench` | overview, regulatory watch, case queue/workspace, candidate-rule review, impact, and audit screens | React 19 + TypeScript + Vite |
| `api-gateway` | REST APIs, AG-UI-compatible session endpoints, reviewer APIs, dashboard composition, role checks, and control-plane APIs | FastAPI |
| `workflow-host` | regulatory update, proposal assessment, and portfolio impact workflow execution | Python workflow modules under `backend/app/workflows` |
| `agent-host` | specialized agent logic and deterministic/GPT-backed assessment helpers | Python modules under `backend/app/agents` and `backend/app/services` |
| `governance-service` | candidate-rule review, approval capture, version publication, case and alert decisions | FastAPI + persistence repository |
| `scheduler-service` | scheduled job registry, due-job dispatch, retry loops, and administrative run-now APIs | Python service + scheduler worker entry point |
| `foundry-iq-gateway` | knowledge partition resolution, retrieval trace construction, fallback mode control, and pilot-readiness checks | Python service under `backend/app/foundry_iq` |
| `audit-service` | audit timeline assembly, evidence traceability, and API event capture | Python service + persistence repository |
| `storage-access-layer` | PostgreSQL persistence, source registry loading, and object-storage policy abstraction | repositories + Azure resource wiring |
| `notification-delivery` | alert webhook retry and operational recovery drill support | Python service with admin drill endpoints |

### 3.2 Repository Shape
- `backend/app/main.py` is the active API gateway entry point
- `backend/app/workflows/` contains the implemented workflow definitions
- `backend/app/agents/` contains specialized agent contracts and implementations
- `backend/app/ag_ui/` contains the AG-UI-compatible route layer and models
- `backend/app/services/` contains deterministic policy, scheduler, notification, storage, LLM, and pilot-readiness services
- `backend/app/repositories/` contains persistence access abstractions
- `backend/app/events/` contains domain-event contracts
- `backend/app/foundry_iq/` contains knowledge-partition and retrieval-trace adapters

### 3.3 Foundry IQ Integration Pattern
Foundry IQ knowledge bases provide a managed, permission-aware knowledge layer that uses agentic retrieval on top of Azure AI Search. They support multi-source knowledge, recurring refresh, citation-backed retrieval, and query-time permission enforcement; for supported sources they can synchronize permissions metadata and participate in enterprise governance controls.

This system integrates Foundry IQ in two layers:
- `Knowledge-base management`: the platform syncs normalized regulatory documents, translation artifacts, and internal policy overlays into one or more Foundry IQ knowledge bases
- `Retrieval execution`: agents call a deterministic `foundry-iq-gateway`, which executes knowledge-base retrieval and returns normalized grounded context to Agent Framework workflows

Supported implementation modes:
- `Direct Foundry agent mode`: attach the Foundry IQ knowledge base to a Foundry Agent Service agent through the MCP tool when a managed Foundry agent is used
- `Gateway mode`: when agents are hosted directly in Microsoft Agent Framework, the gateway service calls the knowledge base or Azure AI Search-based retrieval endpoint and passes back the structured response to the agent

Production note:
- parts of the Foundry IQ and Azure AI Search agentic retrieval stack are still evolving, so the technical design keeps a fallback path to direct Azure AI Search index retrieval for controlled production rollout

### 3.4 AG-UI Integration Pattern
The AG-UI integration lives on the FastAPI edge and adapts Agent Framework runtime behavior into a web-consumable live interaction channel.

Recommended implementation shape:
- install and pin `agent-framework-ag-ui`
- mount AG-UI endpoints with `add_agent_framework_fastapi_endpoint(...)`
- expose workflow-backed sessions for reviewer workbench and case workspace, not only simple single-agent chat
- prefer thread-scoped workflow factories when runtime state includes pending approval, request-for-information, or other interrupt state that must not leak across sessions

Client and protocol expectations:
- use AG-UI-compatible web clients for live streaming over HTTP and Server-Sent Events
- keep REST endpoints for list/detail pages, preloaded snapshots, and audit retrieval
- allow hybrid tool execution where browser-side actions such as file selection, reviewer confirmation, or rich preview rendering are better performed client-side while bank-controlled tools remain server-side

Operational guardrails:
- isolate AG-UI-specific translation logic in `backend/app/ag_ui/` so the rest of the codebase depends on internal interfaces rather than the wire protocol directly
- pin protocol and package versions because the AG-UI protocol is still under active development
- feature-flag AG-UI-powered screens and preserve REST fallback for approval-critical paths during phased rollout
- capture thread id, run id, interrupt metadata, and resume actions in audit records so live UX remains reconstructable

### 3.5 Source Registry Baseline
The source registry is not a generic global regulator inventory. The runtime must treat it as an `Asia Core + Global Overlay` model.

`Asia Core` covers:
- Hong Kong
- Singapore
- Japan
- India
- Mainland China
- Australia
- UAE DIFC
- UAE ADGM

`Global Overlay` covers:
- FATF
- IOSCO
- BCBS / BIS
- OECD

The overlay sources provide global standards, country-risk, prudential, and reporting context. They do not replace jurisdiction-specific rule sources in case assessment or rule activation.

## 4. Agent Design

### 4.1 Agent Definitions
`SupervisorAgent`
- coordinates workflow branch selection
- merges final outputs for reviewers

`RegulatoryWatchAgent`
- determines whether a fetched update is material
- assigns topic tags, urgency, and initial scope
- uses Foundry IQ retrieval to compare the new document with prior related rules, past updates, and policy overlays

`LegalReasoningAgent`
- extracts obligations and legal rationale with citations
- flags ambiguity, translation risk, and missing context
- consumes Foundry IQ retrieval payloads rather than raw prompt-only document dumps

`PolicyConflictAgent`
- compares applicable obligations across jurisdictions and internal policy
- returns either a resolved precedence decision or an escalation requirement
- queries Foundry IQ for relevant rule families, internal overlays, and data-sovereignty constraints in parallel context bundles

`RuleMappingAgent`
- converts legal reasoning output into normalized rule objects and deltas

`RiskAssessmentAgent`
- evaluates an investment proposal against active rules and case facts
- retrieves jurisdiction-specific obligations, policy overlays, and data-transfer constraints through Foundry IQ

`DocumentGenerationAgent`
- drafts compliance memo, checklist, and advisor-facing summary
- cites Foundry IQ retrieval results and rule references in generated output

`AlertAgent`
- produces business-readable impact summaries and remediation tasks
- publishes progress and impact narrative updates that can be streamed into reviewer-facing AG-UI sessions when live monitoring is required

### 4.2 Agent Contract
Each agent should use a stable request and response envelope with:
- `correlation_id`
- `workflow_run_id`
- `jurisdiction_scope`
- `input_refs`
- `knowledge_base_refs`
- `retrieval_response_refs`
- `citations`
- `confidence_score`
- `model_version`
- `prompt_version`

## 5. Workflow Definitions

### 5.1 `RegulatoryUpdateWorkflow`
Input:
- `source_id`
- `document_locator`
- `fetch_reason`

Main steps:
1. `FetchSourceContent`
2. `NormalizeDocument`
3. `SyncFoundryIQKnowledge`
4. `ScreenRelevance`
5. `RetrieveGroundingContext`
6. `ExtractLegalObligations`
7. `ResolvePolicyConflicts`
8. `MapCandidateRules`
9. `RequestRuleApproval`
10. `PublishRuleVersion`
11. `RunImpactAnalysis`
12. `DispatchAlerts`

Output:
- candidate-rule package
- approved rule version or rejection record
- impact summary
- audit references
- AG-UI thread and interrupt references for live reviewer follow-up

### 5.2 `ProposalAssessmentWorkflow`
Input:
- `case_id`
- `advisor_submission`
- `supporting_documents`

Main steps:
1. `LoadCaseFacts`
2. `ResolveJurisdictions`
3. `RetrieveApplicableKnowledge`
4. `LoadApplicableRules`
5. `AssessProposalRisk`
6. `GenerateDraftMemo`
7. `RequestEscalationApprovalIfNeeded`
8. `PersistRecommendation`

Output:
- recommendation status
- risk factors
- missing evidence checklist
- approval trail
- AG-UI thread and resume references for the case workspace

### 5.3 `PortfolioImpactWorkflow`
Input:
- `rule_version_id`
- `impact_scope`

Main steps:
1. `LoadRuleDelta`
2. `IdentifyAffectedEntities`
3. `RetrieveRelatedKnowledge`
4. `ScoreImpactSeverity`
5. `DraftAlertNarrative`
6. `CreateTasksAndNotifications`

Output:
- impacted cases and portfolios
- remediation tasks
- stakeholder notifications

## 6. Deterministic Function Boundaries
The following capabilities must not be delegated to an agent:
- fetch scheduling
- content hashing
- raw evidence persistence
- Foundry IQ permission and retrieval-policy enforcement
- AG-UI route registration, transport policy, and session-auth enforcement
- rule version activation
- access-control enforcement
- SLA timers
- notification delivery status
- audit-log persistence

## 7. Data Model

### 7.1 Core Tables
`reg_source`
- source configuration by regulator, section, cadence, and parser type
- must include coverage-group semantics so the system can distinguish `Asia Core` from `Global Overlay`
- must support data-sovereignty and privacy regulators alongside financial regulators
- must carry impact-tag support for `data-sovereignty`, `privacy`, `data-residency`, `cross-border-transfer`, `data-localization`, `data-security`, and `breach-notification`

`reg_document`
- immutable source document metadata and object references

`reg_document_section`
- normalized sections with source offsets for citation

`translation_artifact`
- translated text, source language, target language, engine version, and confidence

`foundry_iq_knowledge_base`
- knowledge-base identifiers, scope, region, connected sources, and retrieval settings

`foundry_iq_sync_run`
- sync status, refresh metadata, indexed document counts, and failure diagnostics

`retrieval_trace`
- per-request query plan references, returned citations, permissions mode, and downstream workflow linkage

`ui_thread_session`
- AG-UI thread identifiers, workflow binding, current reviewer, and session status

`workflow_interrupt`
- interrupt type, approval payload, resume token metadata, reviewer response, and resolution timestamps

`extracted_obligation`
- normalized legal obligations and citation pointers

`candidate_rule`
- draft rule proposals awaiting review

`rule_version`
- approved rule records with activation and supersession lineage

`policy_overlay`
- internal bank policy restrictions and approval matrices

`case_record`
- submitted investment proposals and assessment state

`case_assessment`
- recommendation, risk breakdown, and evidence links

`impact_result`
- affected portfolios, products, cases, and remediation priority

`audit_event`
- workflow, agent, reviewer, and service events

### 7.2 Key Technical Constraints
- every rule and assessment output must retain evidence pointers
- source content is immutable after ingestion
- translated text never replaces the original authoritative text
- approval records must be version-aware and append-only
- non-English Asian sources must preserve original-language retrieval and translation lineage
- data-sovereignty sources must participate in applicability resolution for case assessment and cross-border data movement checks
- Foundry IQ retrieval responses must be traceable back to knowledge-base, source, and citation metadata
- preview-only retrieval features must have a controlled fallback to direct Azure AI Search access

### 7.3 Source Coverage Constraints
The ingestion and reasoning pipeline must assume that Phase 1 source coverage is explicitly bounded.

Required runtime behavior:
- prefer `Asia Core` sources when resolving market-specific obligations
- use `Global Overlay` only as supplementary policy and standards context
- evaluate data-sovereignty sources in the same workflow as securities, prudential, AML, and FX sources
- allow one case to be blocked by either financial-regulation rules or cross-border data-transfer restrictions
- resolve grounded context through Foundry IQ before agent reasoning for production decision paths

## 8. API Surface

### 8.1 Current Implemented Endpoints
The following APIs are implemented and actively used as UI or control-plane contract anchors:
- `GET /api/health`
- `GET /api/dashboard/overview`
- `GET /api/workflows/{workflowRunId}`
- `GET /api/regulatory/updates`
- `GET /api/regulatory/updates/{updateId}`
- `POST /api/regulatory/workflows/run/{sourceId}`
- `GET /api/cases`
- `POST /api/cases`
- `GET /api/cases/{caseId}`
- `POST /api/cases/{caseId}/decision`
- `POST /api/workflows/proposal-assessments`
- `GET /api/reviews/candidate-rules`
- `GET /api/reviews/candidate-rules/{candidateRuleId}`
- `POST /api/reviews/candidate-rules/{candidateRuleId}/decision`
- `GET /api/impact/summary`
- `POST /api/workflows/portfolio-impact`
- `POST /api/impact/alerts/{alertId}/decision`
- `GET /api/sources`
- `GET /api/audit/entities/{entityType}/{entityId}`
- `GET /api/ag-ui/sessions/{sessionId}`
- `POST /api/ag-ui/sessions/{sessionId}/resume`
- `GET /api/admin/pilot-readiness`
- `GET /api/admin/scheduler/jobs`
- `GET /api/admin/scheduler/runs`
- `POST /api/admin/scheduler/jobs/regulatory-ingestion/run-now`
- `POST /api/admin/scheduler/jobs/rule-activation/run-now`
- `POST /api/admin/scheduler/jobs/impact-compensation/run-now`
- `POST /api/admin/scheduler/jobs/ops-scan/run-now`
- `POST /api/admin/scheduler/jobs/notification-retry/run-now`
- `POST /api/admin/scheduler/dispatch-due`
- `GET /api/admin/alarms`
- `POST /api/admin/feature-flags/{flagKey}`
- `POST /api/admin/drills/fallback-search`
- `POST /api/admin/drills/ag-ui-rollback`

### 8.2 APIs Still Planned or To Be Hardened
- evolve `POST /api/regulatory/workflows/run/{sourceId}` into a more general workflow-run contract when multi-tenant source execution and richer idempotency keys are required
- `GET /api/rules/active`
- `GET /api/rules/{ruleVersionId}`
- `GET /api/foundry-iq/knowledge-bases`
- `POST /api/foundry-iq/sync`
- `GET /api/foundry-iq/retrieval-traces/{traceId}`
- `GET /api/events/stream`

## 9. Event Model

### 9.1 Domain Events
- `SourceFetched`
- `DocumentNormalized`
- `FoundryIQSyncCompleted`
- `GroundingContextRetrieved`
- `RegulationClassified`
- `ObligationsExtracted`
- `ConflictDetected`
- `CandidateRuleCreated`
- `RuleApprovalRequested`
- `RuleVersionPublished`
- `CaseAssessed`
- `PortfolioImpactCalculated`
- `AlertRaised`

### 9.2 UI Streaming
The frontend should consume:
- workflow stage transitions
- reviewer queue updates
- impact and alert counters
- long-running step progress
- failure and retry state

## 10. Implementation Status and Next Slices

### 10.1 Completed Baseline
- persistence for sources, cases, workflows, impact data, review data, and audit events is implemented
- workflow and agent packages are present and wired into the FastAPI backend
- Foundry IQ knowledge-base configuration and retrieval gateway skeleton are implemented
- the UI contract for overview, review, case, impact, and audit views is implemented and stable enough for demo and pilot hardening

### 10.2 Current Wave Capabilities
- regulatory update flow is implemented with source registry, runtime persistence, candidate-rule review, and approval handling
- proposal assessment flow is implemented with case creation, jurisdiction-aware retrieval traces, approval routing, and memo/checklist generation paths
- portfolio impact flow is implemented with impact scoring, alerting, remediation actions, and operational decision capture
- scheduler and admin operations are implemented for ingestion, activation, compensation, ops scan, retry, fallback drill, and AG-UI rollback rehearsal

### 10.3 Next Hardening Slice
- replace remaining demo fixtures with production-backed source, case, and rule data flows
- complete live Foundry IQ synchronization and enterprise retrieval integration in Azure
- harden authentication and reviewer entitlements beyond demo header-based identity injection

### 10.4 Next Operating Slice
- introduce independently scalable worker topology for scheduler, ingestion, and notification processing where operational load requires it
- add richer event streaming and browser push for live AG-UI sessions
- add production reporting, evidence export, and operational dashboarding

### 10.5 Production Regionalization Slice
- deploy region-specific runtime isolation aligned to confidential-data boundaries
- add policy-based data residency enforcement and controlled cross-region replication
- complete model-risk controls, operational runbooks, and pilot-to-production readiness gates

## 11. Test Strategy
- unit tests for deterministic services and rule precedence logic
- contract tests for agent request and response envelopes
- workflow tests for checkpoint, resume, retry, and approval pause behavior
- golden-set evaluation for legal extraction and cross-jurisdiction conflict cases
- integration tests for API contracts already consumed by the frontend

## 12. Definition of Done
A technical slice is complete only when it includes:
- code
- automated tests
- updated workflow and agent contracts
- audit events for new behavior
- UI-visible status for user-facing long-running work

## 13. Traceability
This technical design implements:
- [`Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md)
- [`System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md)
