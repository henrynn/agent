# System Architecture Design

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Purpose
This document is the authoritative system-architecture baseline for BankCompliance as implemented in the current repository and Azure environment. It updates the earlier target-state-only narrative so the architecture description now reflects the actual running solution, the deployment topology already automated in this repo, and the controlled evolution path toward a production-grade multi-agent platform.

## 2. Architecture Update Basis
This revision is based on the current repository and deployment assets:
- FastAPI backend under `backend/app`
- React + TypeScript + Vite frontend under `frontend/src`
- workflow, agent, repository, scheduler, AG-UI, and Foundry IQ packages in the backend
- Azure deployment automation under `infra/azure` and `scripts/deploy-azure-wave5.ps1`
- active Container Apps configuration exported in `backend_app.yaml`
- current API surface exposed by `backend/app/main.py`

## 3. Current-State Summary

### 3.1 Implemented Architecture Capabilities
- Python FastAPI service is the single backend entry point for dashboard, review, case, impact, audit, AG-UI-compatible session, and admin control-plane APIs.
- React frontend provides the reviewer workbench for Overview, Regulatory Watch, Case Queue, Case Workspace, Candidate Rule Review, Impact and Alerts, and Audit Timeline.
- `DemoStore` composes the active runtime from persistence, source registry, audit, pilot-readiness, workflow, and scheduler services.
- three workflow domains are implemented: regulatory update, proposal assessment, and portfolio impact.
- specialized agent modules exist for regulatory update, proposal assessment, and portfolio impact reasoning responsibilities.
- candidate-rule decisions, case decisions, impact-alert decisions, workflow snapshots, audit timelines, and scheduler controls are persisted and exposed through API contracts.
- Foundry IQ is represented by a deterministic gateway and configuration boundary that resolves jurisdiction-aware knowledge partitions and records retrieval traces.
- AG-UI support is implemented as session lookup and resume endpoints, enabling reviewer-facing workflow continuity with fallback-friendly semantics.
- Azure deployment automation provisions Container Apps, PostgreSQL Flexible Server, Key Vault, Log Analytics, Application Insights, managed identity, storage accounts, and optional Azure OpenAI integration.

### 3.2 Current Architectural Constraints
- AG-UI support is currently session-oriented and fallback-first; it is not yet a full browser-push streaming runtime.
- workflow packages and agent boundaries are implemented, but some reasoning still relies on deterministic fixtures or fallback logic rather than a fully live Microsoft Agent Framework runtime for every step.
- Foundry IQ integration currently provides configuration, partitioning, and retrieval-trace boundaries; production knowledge-base synchronization and live enterprise retrieval still need to be completed.
- scheduler execution is colocated with the backend Container App as a sidecar container, which simplifies operations but does not yet provide independent worker scaling.
- regional data-sovereignty boundaries are modeled in storage allocation and knowledge partitions, but not yet deployed as fully isolated multi-region runtimes.

## 4. Architecture Principles
- agent reasoning is used where interpretation and synthesis are required; deterministic services remain responsible for control, persistence, and approval enforcement
- the backend keeps REST snapshot APIs as the durable system contract, even where live session behavior is introduced
- no production rule activation occurs without deterministic governance and human approval controls
- retrieval, citations, and evidence lineage remain mandatory for assessment and rule-change decisions
- confidential case data, public regulatory data, and region-specific knowledge partitions must remain separable
- Azure managed identity is the preferred runtime identity boundary for platform integrations

## 5. Current Logical Architecture

```mermaid
flowchart LR
    Sources[Official Sources and Source Registry] --> Ingestion[Regulatory Update Workflow]
    Ingestion --> Repo[(Persistence Repository)]
    Ingestion --> FIQ[Foundry IQ Gateway]
    Cases[Case Intake and Case APIs] --> Assessment[Proposal Assessment Workflow]
    Assessment --> Repo
    Assessment --> FIQ
    Rules[Candidate Rules and Approved Rules] --> Impact[Portfolio Impact Workflow]
    Impact --> Repo
    Impact --> FIQ
    Repo --> Audit[Audit Service]
    Repo --> Scheduler[Scheduler Service]
    Scheduler --> Ingestion
    Scheduler --> Impact
    Repo --> Api[FastAPI API Gateway]
    Audit --> Api
    FIQ --> Api
    Api --> AgUi[AG-UI Session Endpoints]
    Api --> Frontend[React Reviewer Workbench]
    AgUi --> Frontend
```

### 5.1 Logical Layering

#### Experience Layer
- React reviewer workbench consumes REST APIs for stable list/detail pages and uses AG-UI-compatible session endpoints for workflow continuity.

#### Application Layer
- FastAPI exposes business APIs, role-gated admin APIs, and AG-UI session routes.
- `DemoStore` acts as the in-process composition root for workflow, persistence, audit, scheduler, and pilot-readiness services.

#### Workflow and Agent Layer
- `RegulatoryUpdateWorkflow` handles source-driven ingestion, candidate-rule generation, approval routing, and downstream impact triggering.
- `ProposalAssessmentWorkflow` handles case intake, jurisdiction resolution, assessment, memo generation, approval routing, and recommendation persistence.
- `PortfolioImpactWorkflow` handles rule-delta impact scoring, alert generation, remediation tracking, and decision capture.
- agent packages provide reasoning-oriented responsibilities behind those workflows.

#### Deterministic Control Layer
- persistence repository stores workflows, cases, reviews, impact data, sessions, and audit timelines.
- audit service captures API and workflow-visible events.
- scheduler service manages due jobs and run-now controls.
- pilot-readiness and feature-flag controls provide operational governance.

#### Knowledge and Integration Layer
- source registry provides jurisdiction and source metadata.
- Foundry IQ gateway resolves knowledge-base partitions and retrieval modes.
- Azure OpenAI can be wired optionally for GPT-backed proposal assessment.

## 6. Current Runtime Component View
| Component | Responsibility | Implementation Status |
|---|---|---|
| `frontend-workbench` | reviewer UI and workflow visualization | implemented |
| `api-gateway` | REST APIs, AG-UI session APIs, admin controls | implemented |
| `workflow-host` | regulatory, assessment, and impact workflow orchestration | implemented |
| `agent-host` | domain-specific reasoning helpers and fallback logic | implemented |
| `persistence-repository` | workflow/case/review/impact/audit persistence | implemented |
| `audit-service` | audit timeline assembly and API event capture | implemented |
| `scheduler-service` | scheduled job orchestration and operational dispatch | implemented |
| `foundry-iq-gateway` | partition resolution, retrieval tracing, fallback mode | implemented as gateway boundary |
| `pilot-readiness-control-plane` | feature flags, drills, readiness checks | implemented |
| `enterprise retrieval and regional runtime isolation` | full production knowledge sync and hard regional separation | planned hardening |

## 7. Current Azure Deployment Architecture

```mermaid
flowchart TB
    User[Reviewer Browser] --> Frontend[Azure Container App\nFrontend]
    Frontend --> Backend[Azure Container App\nBackend FastAPI]
    Backend --> Scheduler[Scheduler Sidecar Container]
    Backend --> Postgres[(Azure Database for PostgreSQL)]
    Backend --> KeyVault[Azure Key Vault]
    Backend --> PublicStorage[Public Regulatory Storage Account]
    Backend --> ConfidentialStorage[Confidential Storage Accounts\nper allowed region]
    Backend --> AppInsights[Application Insights]
    Backend --> LogAnalytics[Log Analytics Workspace]
    Backend --> ManagedIdentity[User Assigned Managed Identity]
    Backend --> OpenAI[Azure OpenAI\noptional]
    Backend --> ACR[Azure Container Registry]
    Scheduler --> Postgres
    Scheduler --> AppInsights
    ManagedIdentity --> KeyVault
    ManagedIdentity --> ACR
    ManagedIdentity --> OpenAI
```

### 7.1 Deployment Characteristics
- frontend and backend are deployed as separate Azure Container Apps.
- backend ingress is external and terminates on port `8000`.
- scheduler runs as a second container in the backend Container App template.
- backend runtime uses a user-assigned managed identity for Azure resource access.
- PostgreSQL is the durable relational store for Azure-hosted runtime state.
- Key Vault stores connection secrets and operational secrets.
- public and confidential storage accounts are provisioned separately, with confidential accounts allocated per configured region boundary.
- Application Insights and Log Analytics provide telemetry and centralized operational visibility.
- Azure OpenAI wiring is optional and configured through managed identity or default credential mode.

## 8. End-to-End Flow Architecture

### 8.1 Regulatory Update Flow

```mermaid
flowchart LR
    Source[Source Registry or Scheduled Ingestion] --> Trigger[Trigger Regulatory Workflow]
    Trigger --> Fetch[Fetch and Normalize Source Content]
    Fetch --> Trace[Build Foundry IQ Retrieval Trace]
    Trace --> Analyze[Run Regulatory Update Reasoning]
    Analyze --> Candidate[Create Candidate Rule Package]
    Candidate --> Review[Reviewer Decision]
    Review --> Publish[Publish or Reject Rule Version]
    Publish --> Impact[Trigger Portfolio Impact Workflow]
    Impact --> Audit[Persist Audit and Workflow State]
```

### 8.2 Proposal Assessment Flow

```mermaid
flowchart LR
    Intake[Case Submission or Case API] --> Load[Load Case Facts]
    Load --> Scope[Resolve Jurisdictions and Policy Scope]
    Scope --> Retrieve[Resolve Knowledge Partition and Retrieval Trace]
    Retrieve --> Assess[Run Proposal Assessment Workflow]
    Assess --> Draft[Generate Memo and Recommendation]
    Draft --> Approval{Approval Required}
    Approval -->|No| Persist[Persist Recommendation]
    Approval -->|Yes| Session[Create or Resume AG-UI Review Session]
    Session --> Decision[Reviewer Decision]
    Decision --> Persist
    Persist --> Audit[Persist Audit Timeline]
```

### 8.3 Portfolio Impact and Alert Flow

```mermaid
flowchart LR
    RuleDelta[Approved Rule Version Delta] --> Start[Start Portfolio Impact Workflow]
    Start --> Match[Identify Impacted Cases and Portfolios]
    Match --> Score[Score Severity and Priority]
    Score --> Alert[Create Alerts and Remediation Items]
    Alert --> Notify[Deliver Notifications or Retry Later]
    Notify --> Review[Operations Decision and Ownership]
    Review --> Audit[Persist Impact, Alert, and Audit State]
```

## 9. Security and Control Architecture
- role checks are enforced at the FastAPI layer for analyst, legal reviewer, risk manager, operations user, and administrator actions
- Azure managed identity is used as the preferred access boundary for container runtime integrations
- PostgreSQL connectivity and platform secrets are externalized rather than hard-coded in application configuration
- rule decisions, case decisions, alert actions, workflow states, and API access are persisted into an audit-capable control plane
- feature flags, fallback drills, AG-UI rollback drills, and pilot-readiness checks are explicit operational controls in the current design

## 10. Observability and Operations
- Application Insights and Log Analytics provide the Azure telemetry backbone
- audit timelines provide business-level traceability for workflows, review actions, and API access
- scheduler job and run APIs expose operational visibility for ingestion, retry, and compensation activities
- pilot-readiness APIs expose fallback mode, feature control, and operational gating signals

## 11. Gaps and Target Evolution
The current architecture is intentionally one step short of the final target platform. The next production-hardening moves are:
- replace remaining deterministic demo fixtures with fully live data and workflow execution paths
- complete production Foundry IQ synchronization, retrieval enforcement, and trace visibility in Azure
- add richer live AG-UI transport and browser-push session updates
- separate worker scaling units for scheduler, ingestion, and notification processing when operational volume requires it
- deploy region-isolated runtimes aligned to confidential-data boundaries and residency policies
- complete Microsoft Entra-based reviewer identity and entitlement hardening across frontend and backend

## 12. Architecture Decisions
- `ADR-01`: Python remains the primary backend language for workflows, agents, and APIs.
- `ADR-02`: FastAPI remains the unified control-plane and UI-facing API boundary.
- `ADR-03`: workflow orchestration and reasoning responsibilities are separated from deterministic persistence and approval controls.
- `ADR-04`: Foundry IQ is consumed through a deterministic gateway boundary so retrieval mode, partitioning, and traceability remain governable.
- `ADR-05`: Azure Container Apps is the current hosting substrate for frontend, backend, and scheduler runtime.
- `ADR-06`: managed identity is the default integration identity model for Azure resources.
- `ADR-07`: public regulatory data and confidential regional data remain logically separated.

## 13. Traceability
This system architecture is realized and constrained by:
- `README.md`
- `backend/app/main.py`
- `backend/app/store.py`
- `backend/app/ag_ui/router.py`
- `backend/app/foundry_iq/gateway.py`
- `infra/azure/main.bicep`
- `scripts/deploy-azure-wave5.ps1`
- `doc/Detailed-Technical-Design-Microsoft-Agent-Framework.md`
