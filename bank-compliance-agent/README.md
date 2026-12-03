# BankComplianceAgent

**A multi-agent compliance platform for cross-border investment in Asia-Pacific.** It watches regulators, turns legal changes into reviewable rules, assesses investment proposals against those rules, and tells the bank which live cases and portfolios a new rule affects. Every material decision is made by a human.

> This folder is a clean snapshot of a private repository. Deployment exports and environment-specific identifiers were removed, and Azure resource names are placeholders such as `<resource-group>`. The workflows in [`.github/workflows`](.github/workflows) are kept for reference; they run only when this folder is its own repository.

[Problem](#the-problem) · [Architecture](#architecture) · [Design decisions](#key-design-decisions) · [Status](#implementation-status) · [Quick start](#quick-start) · [Demo](#demo-walkthrough) · [Docs](#documentation-map)

---

## The problem

A regional bank that distributes cross-border products (offshore structured notes, fund distribution, private placements, discretionary onboarding) must follow divergent and changing rules across Hong Kong, Singapore, Mainland China, Japan, India, Australia and the UAE financial centres. Today that means:

- first-pass compliance review takes about **two weeks** per proposal;
- regulatory changes are found late, by people reading regulator websites;
- nobody can say quickly which open deals and live portfolios a new rule affects;
- legal and compliance headcount grows with every new market.

The design target is to cut first-pass review to **two business days** and to add markets without adding reviewers at the same rate, while keeping the bank able to defend every decision to an auditor or regulator. See the [requirements baseline](doc/Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md).

## What it does

Three workflows form one loop: a regulatory change becomes a rule, the rule changes how proposals are assessed, and the rule's impact reaches every affected case and portfolio.

```mermaid
flowchart LR
    S[Official regulator sources<br/>Asia Core + Global Overlay] --> R

    subgraph R[1 · Regulatory update]
        R1[Detect and normalize change] --> R2[Extract obligations<br/>with citations] --> R3[Resolve conflicts] --> R4[Candidate rule]
    end

    R4 --> H1{{Human approval<br/>maker-checker}}
    H1 -->|approved rule version| I
    H1 -->|active rules| P

    subgraph P[2 · Proposal assessment]
        P1[Case facts and jurisdictions] --> P2[Applicable rules and<br/>policy overlays] --> P3[Risk score and<br/>evidence check] --> P4[Draft memo and checklist]
    end

    P4 --> H2{{Reviewer decision<br/>when required}}

    subgraph I[3 · Portfolio impact]
        I1[Rule delta] --> I2[Affected cases and portfolios] --> I3[Severity and priority] --> I4[Alerts and remediation tasks]
    end

    I4 --> H3{{Operations ownership<br/>and closure}}
```

| Workflow | Input | Output |
|---|---|---|
| **Regulatory update** | A changed page or document from a monitored regulator | A candidate rule with citations, confidence and translation lineage, then an approved or rejected rule version |
| **Proposal assessment** | A case: transaction facts, investor class, jurisdictions, channel, booking entity | One of `proceed`, `proceed_with_conditions`, `escalate` or `reject`, with risk factors, missing evidence and a draft memo |
| **Portfolio impact** | A newly approved rule version | Impacted cases and portfolios, severity-ranked alerts, and remediation tasks routed to an owner |

## Architecture

### Logical view

The core rule is that **agents interpret, deterministic services control**. Agents read regulations, reason about conflicts, score risk and draft documents. They never activate a rule, enforce access, persist audit records or decide who may approve.

```mermaid
flowchart TB
    UI[Reviewer workbench<br/>React 19 · TypeScript · Vite]

    subgraph API[FastAPI: the single policy-enforcement boundary]
        REST[REST read models<br/>dashboards, lists, audit]
        AGUI[AG-UI sessions<br/>interrupt and resume]
        AUTH[Auth and RBAC<br/>deny by default]
    end

    subgraph WF[Workflow layer]
        W1[RegulatoryUpdateWorkflow]
        W2[ProposalAssessmentWorkflow<br/>Microsoft Agent Framework graph]
        W3[PortfolioImpactWorkflow]
    end

    subgraph AG[Agent layer: interpretation only]
        A1[RegulatoryWatch · LegalReasoning<br/>PolicyConflict · RuleMapping]
        A2[PolicyConflict · EvidenceSufficiency · RiskAssessment<br/>RecommendationAggregator · DocumentGeneration]
        A3[Alert]
    end

    subgraph CTRL[Deterministic control layer]
        GOV[Approval gates and<br/>rule activation]
        AUD[Audit timeline]
        SCH[Scheduler and<br/>retries]
        FF[Feature flags and<br/>pilot readiness]
    end

    subgraph KN[Knowledge and data]
        FIQ[Foundry IQ gateway<br/>partition-aware retrieval and traces]
        DB[(PostgreSQL<br/>SQLite locally)]
        PUB[(Public regulatory storage)]
        CONF[(Confidential storage<br/>per allowed region)]
        LLM[Azure OpenAI or OpenAI<br/>optional]
    end

    UI --> REST & AGUI
    REST & AGUI --> AUTH --> WF
    W1 --> A1
    W2 --> A2
    W3 --> A3
    WF --> GOV & AUD & FIQ
    SCH --> W1 & W3
    A2 -.-> LLM
    GOV & AUD & SCH --> DB
    W1 --> PUB
    W2 & W3 --> CONF
```

### Azure deployment

Infrastructure is defined in [`infra/azure/main.bicep`](infra/azure/main.bicep) and deployed by [`scripts/deploy-azure-wave5.ps1`](scripts/deploy-azure-wave5.ps1).

```mermaid
flowchart LR
    U[Reviewer browser] --> FE[Container App<br/>frontend]
    FE --> BE[Container App<br/>backend FastAPI]
    BE --- SC[Scheduler<br/>sidecar container]
    BE & SC --> PG[(PostgreSQL<br/>Flexible Server)]
    BE --> KV[Key Vault]
    BE --> ST1[(Public storage)]
    BE --> ST2[(Confidential storage<br/>one per region)]
    BE & SC --> AI[Application Insights] --> LA[Log Analytics]
    MI[User-assigned<br/>managed identity] -.-> KV & ACR[Container Registry] & OAI[Azure OpenAI]
    BE -.uses.-> MI
```

Managed identity is the default way the runtime reaches Key Vault, the registry and Azure OpenAI, so no service keys live in configuration.

## Key design decisions

| Decision | Why |
|---|---|
| **Agents interpret; deterministic code controls.** Fetch scheduling, content hashing, evidence persistence, retrieval-policy enforcement, rule activation, access control, SLA timers and audit writes are never delegated to an agent. | A regulator will ask who activated a rule and why. The answer must come from code and records, not from a model's output. |
| **Maker-checker on every material rule and high-risk recommendation.** | Phase 1 explicitly excludes autonomous legal sign-off. Automation prepares the evidence; people approve. |
| **Jurisdiction-specific rule versions, not one merged policy table.** | Asian markets diverge. Flattening them hides conflicts that a reviewer needs to see. |
| **Explicit conflict precedence.** A hard prohibition in any mandatory jurisdiction blocks automatic clearance; the stricter enforceable obligation wins unless counsel overrides with a rationale; internal policy may be stricter than regulation, never looser; translations inform reasoning but approvals cite the authoritative source. | Makes cross-border outcomes predictable and reviewable instead of model-dependent. |
| **Public regulatory data and confidential bank data are stored apart**, with confidential storage allocated per allowed region. | Data-residency and cross-border transfer rules are compliance inputs in their own right. |
| **REST stays the durable contract; AG-UI is added on top** for interrupts and resume, behind a feature flag with a REST fallback. | The AG-UI protocol is still evolving. Approval-critical paths must keep working if live sessions are rolled back. |
| **Retrieval goes through a deterministic Foundry IQ gateway**, with a fallback to direct Azure AI Search retrieval. | Retrieval mode, partitioning and traces stay governable while the managed retrieval stack matures. |
| **Every agent call carries a lineage envelope**: correlation and workflow IDs, jurisdiction scope, knowledge and retrieval references, citations, confidence, model version and prompt version. | Evidence must be reconstructable end to end for internal audit and model-risk review. |

Full rationale: [system architecture](doc/System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md) (ADR-01 to ADR-07) and [security design](doc/Security-Design-BankComplianceAgent.md) (SD-01 to SD-08).

## Agents

| Agent | Workflow | Responsibility |
|---|---|---|
| `RegulatoryWatchAgent` | Regulatory update | Decides whether a fetched change is material; assigns topic, urgency and scope |
| `LegalReasoningAgent` | Regulatory update | Extracts obligations with citations; flags ambiguity and translation risk |
| `PolicyConflictAgent` | Regulatory update, proposal assessment | Compares obligations across jurisdictions and internal policy; resolves precedence or escalates |
| `RuleMappingAgent` | Regulatory update | Converts legal reasoning into normalized rule objects and deltas |
| `EvidenceSufficiencyAgent` | Proposal assessment | Checks the evidence package and holds the case when mandatory evidence is missing |
| `RiskAssessmentAgent` | Proposal assessment | Scores the proposal against active rules and case facts |
| `RecommendationAggregatorAgent` | Proposal assessment | Combines metrics into an aggregate score and routes approval |
| `DocumentGenerationAgent` | Proposal assessment | Drafts the compliance memo, jurisdiction checklist and advisor summary, with citations |
| `AlertAgent` | Portfolio impact | Writes impact summaries and remediation tasks |

GPT-backed reasoning is used when OpenAI or Azure OpenAI is configured. Without it, every agent falls back to deterministic logic, so the platform always runs end to end.

## Implementation status

| Area | State |
|---|---|
| Three workflows with persistence, approvals and audit timelines | ✅ Implemented |
| Proposal assessment as a Microsoft Agent Framework workflow graph with checkpointing and human-in-the-loop resume | ✅ Implemented |
| Reviewer workbench: Overview, Regulatory Watch, Case Queue, Case Workspace, Candidate Rule Review, Impact & Alerts, Audit Timeline | ✅ Implemented |
| Session auth (signed `HttpOnly` cookie, PBKDF2 password hashes) and role-based access control | ✅ Implemented, pilot grade |
| Scheduler: ingestion, rule activation, impact compensation, ops scan and notification retry, with run-now controls | ✅ Implemented |
| Feature flags, fallback drills, AG-UI rollback drill and pilot-readiness checks | ✅ Implemented |
| Azure IaC: Container Apps, PostgreSQL, Key Vault, storage, App Insights, managed identity, optional Azure OpenAI | ✅ Implemented |
| Regulatory update and portfolio impact running on Agent Framework | 🟡 Python workflows today; migration planned |
| Foundry IQ | 🟡 Gateway, partitioning and traces; live knowledge-base sync still to do |
| AG-UI | 🟡 Session lookup and resume; streaming and browser push still to do |
| Microsoft Entra SSO and group-based entitlements | ⬜ Planned; replaces password bootstrap |
| Region-isolated runtimes and an independently scaled worker tier | ⬜ Planned |

Some data paths still use demo fixtures. The [roadmap](#roadmap) lists what is needed before production.

## Quick start

Requires Python 3.12 and Node.js 20 or later. On Windows on ARM, use an x64 Python: `psycopg-binary` and `cryptography` do not publish ARM64 wheels.

### 1. Backend

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt

cp backend/.env.example backend/.env
# Set at least:
#   BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD=<choose-a-password>
#   BANK_COMPLIANCE_SESSION_SECRET=<long-random-string>

python -m uvicorn backend.app.main:app --reload   # http://127.0.0.1:8000
```

Without a database URL the backend uses a local SQLite file seeded with demo sources, cases and rules. Set `BANK_COMPLIANCE_DATABASE_URL` to use PostgreSQL. If you leave the bootstrap password empty, a one-time password is generated and written to the server log.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173, proxies /api to :8000
```

Sign in as `admin` with the bootstrap password. On Windows, `./scripts/start-dev.ps1` starts the backend and frontend together.

### 3. Optional: model-backed reasoning

Add one of these to `backend/.env`. Standard OpenAI takes precedence when both are set.

```bash
# OpenAI
OPENAI_API_KEY=<your-key>
OPENAI_MODEL=<model-name>

# Azure OpenAI (uses DefaultAzureCredential; run `az login` first)
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_CHAT_DEPLOYMENT=<deployment-name>
AZURE_OPENAI_API_VERSION=2025-03-01-preview
AZURE_OPENAI_AUTH_MODE=default
```

[`scripts/provision-azure-openai.ps1`](scripts/provision-azure-openai.ps1) creates the Azure OpenAI account and deployment, and writes these values for you.

### 4. Tests

```bash
pip install httpx                                # required by FastAPI's TestClient
python -m unittest discover -s backend/tests    # 49 tests: API contracts, workflows, scheduler, LLM fallback
cd frontend && npm run build                     # frontend: type check and production build
```

Three backend tests currently fail (two on LLM metadata expectations and one on a payload model). They also fail in the source repository and are known issues in this snapshot.

### 5. Deploy to Azure

```powershell
./scripts/deploy-azure-wave5.ps1 `
  -ResourceGroup <resource-group> -EnvironmentName <env> -Location <region> `
  -ContainerRegistryName <acr-name> -ProvisionAzureOpenAi
```

The script reads `BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD` and `BANK_COMPLIANCE_SESSION_SECRET` from `backend/.env` when they are not passed as parameters. The CI/CD model, GitHub environments and required secrets are described in [CI/CD strategy](doc/CI-CD-Strategy-BankComplianceAgent.md).

For hosted environments, also set `BANK_COMPLIANCE_SESSION_COOKIE_SECURE=true` and `BANK_COMPLIANCE_CORS_ORIGINS` to the frontend origin.

## Demo walkthrough

The proposal-assessment demo routes cases by aggregate compliance score. A score of **75 or above** goes to manual approval. A lower score is approved automatically. Either way, the memo, checklist and advisor summary are generated. Details: [demo case](doc/Demo-Case-Risk-Assessment-Auto-Approval.md).

| Case | Score | Outcome | What it shows |
|---|---|---|---|
| `CASE-CBI-20481` | 86 | Awaiting manual approval | High disclosure risk, missing investor evidence and elevated cross-border transfer exposure trigger an approval interrupt with a draft memo ready |
| `CASE-CBI-20482` | 44 | Auto-approved | Complete evidence and current wording; no reviewer action needed |
| `CASE-CBI-20490` | n/a | Awaiting evidence | The workflow pauses before approval when mandatory evidence is absent |

Open **Case Queue**, select a case, and look at the score, the metric breakdown, the approval route and the generated documents in the case workspace.

## API overview

All `/api/*` routes are denied by default. Only `GET /api/health` and the three auth routes are public. Reads need a signed-in user; writes and operations are role-gated in FastAPI.

| Area | Routes | Roles |
|---|---|---|
| Auth | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/session` | public |
| Dashboard and sources | `GET /api/dashboard/overview`, `GET /api/sources` | any signed-in user |
| Regulatory | `GET /api/regulatory/updates[/{id}]`, `POST /api/regulatory/workflows/run/{source_id}` | analyst, admin |
| Rule review | `GET /api/reviews/candidate-rules[/{id}]`, `POST …/{id}/decision` | decisions: analyst, legal reviewer, admin |
| Cases | `GET/POST /api/cases`, `GET /api/cases/{id}`, `POST /api/cases/{id}/decision`, `POST /api/workflows/proposal-assessments` | writes: analyst, legal reviewer, admin |
| Impact | `GET /api/impact/summary`, `POST /api/workflows/portfolio-impact`, `POST /api/impact/alerts/{id}/decision` | writes: risk manager, operations, admin |
| Workflows and audit | `GET /api/workflows/{id}`, `GET /api/audit/entities/{type}/{id}` | signed-in users |
| AG-UI | `GET /api/ag-ui/sessions/{id}`, `POST /api/ag-ui/sessions/{id}/resume` | signed-in users |
| Operations | `/api/admin/scheduler/*`, `/api/admin/feature-flags/{key}`, `/api/admin/drills/*`, `/api/admin/alarms` | admin |
| Pilot readiness | `GET /api/admin/pilot-readiness` | any business role |

Interactive docs are served at `http://127.0.0.1:8000/docs` when the backend is running.

## Repository layout

```text
backend/app/
├── main.py            FastAPI entry point and route definitions
├── auth.py            session cookies, password hashing, RBAC
├── workflows/         regulatory update, proposal assessment (incl. Agent Framework graph), portfolio impact
├── agents/            interpretation agents per workflow
├── services/          scheduler, notifications, storage policy, LLM client, telemetry, pilot readiness
├── foundry_iq/        knowledge-partition resolution and retrieval traces
├── ag_ui/             AG-UI session and resume routes
├── repositories/      persistence access
├── events/            domain-event contracts
└── migrations/        SQL schema, applied in order
backend/tests/         unit, contract and workflow tests
frontend/src/          reviewer workbench
infra/azure/           Bicep templates and example parameters
scripts/               local start, Azure provisioning and deployment
doc/                   design baseline (see below)
artifacts/             UI screen and component designs (SVG)
```

## Documentation map

| If you want to know… | Read |
|---|---|
| What the business needs and what is out of scope | [Requirements](doc/Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md) |
| How the system is put together, and the ADRs | [System architecture](doc/System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md) · [Diagram](doc/BankCompliance-Architecture-Diagram.md) |
| Agent contracts, workflow steps, data model and events | [Detailed technical design](doc/Detailed-Technical-Design-Microsoft-Agent-Framework.md) |
| How a regulator's web page becomes an active rule | [End-to-end sequence](doc/Regulatory-Rule-End-to-End-Sequence-BankComplianceAgent.md) · [Website to activation](doc/Regulatory-Website-to-Rule-Approval-Activation-BankComplianceAgent.md) |
| Threat model, data classes, identity and LLM security | [Security design](doc/Security-Design-BankComplianceAgent.md) |
| SLOs, retries, idempotency and degradation tiers | [Performance and reliability](doc/Performance-Reliability-Design-BankComplianceAgent.md) |
| Logs, metrics, traces, dashboards and alerting | [Observability](doc/Logging-Metrics-Observability-Design-BankComplianceAgent.md) · [KQL](doc/Application-Insights-LLM-Telemetry.kql) |
| Job types, cadence and failure handling | [Scheduler design](doc/Scheduler-Design-BankComplianceAgent.md) |
| Model and prompt governance evidence | [Model governance](doc/Model-Governance-Evidence-BankComplianceAgent.md) |
| Screens, personas and interaction model | [UX/UI spec](doc/UX-UI-Design-Spec-BankComplianceAgent.md) · [`artifacts/`](artifacts) |
| How it was delivered, wave by wave | [Execution plan](doc/Execution-Plan-BankComplianceAgent.md) · [Checklist](doc/Execution-Checklist-BankComplianceAgent.md) · validation for waves [1](doc/Wave-1-Implementation-Baseline.md), [2](doc/Wave-2-Validation-BankComplianceAgent.md), [3](doc/Wave-3-Validation-BankComplianceAgent.md), [4](doc/Wave-4-Validation-BankComplianceAgent.md), [5](doc/Wave-5-Validation-BankComplianceAgent.md) |
| Running a pilot | [Pilot operating procedure](doc/Pilot-Operating-Procedure-BankComplianceAgent.md) |
| Monitored regulators | [`source-registry.json`](doc/source-registry.json) · gold sets for [conflicts](doc/cross-jurisdiction-conflict-gold-set.json), [wave 2](doc/wave2-gold-set.json) and [wave 3](doc/wave3-gold-set.json) |

## Roadmap

Ordered by what blocks a production pilot first:

1. **Identity**: replace password bootstrap with Microsoft Entra SSO and group-based entitlements, and bind AG-UI sessions to the same identity.
2. **Live data**: replace remaining demo fixtures with production-backed sources, cases and rules.
3. **Retrieval**: complete Foundry IQ knowledge-base sync and enterprise retrieval in Azure, with stricter minimization of confidential data in prompts.
4. **Agent runtime**: move regulatory update and portfolio impact onto Agent Framework graphs, matching proposal assessment.
5. **Live UX**: add AG-UI streaming and browser push.
6. **Scale and residency**: split scheduler, ingestion and notification into independently scaled workers, and deploy region-isolated runtimes aligned to confidential-data boundaries.

## Scope boundaries

Phase 1 does **not** provide autonomous legal sign-off, regulator submissions, investment advice or portfolio optimization. It also does not replace existing KYC, sanctions screening or AML transaction monitoring.

---

Part of [henrynn/agent](https://github.com/henrynn/agent). Licensed under [MIT](../LICENSE).
