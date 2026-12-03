# BankComplianceAgent

> Published as a clean snapshot: deployment exports and environment-specific identifiers were removed, and Azure resource names are placeholders (`<resource-group>`, `<subscription-id>` and so on). The workflows in `.github/workflows` are kept for reference; they only run when this folder is its own repository.

BankComplianceAgent is a working MVP for an autonomous cross-border investment compliance platform for banks and financial institutions. The implementation in this repository is derived from the design documents under [`doc`](doc) and the UI artifacts under [`artifacts`](artifacts).

## What Is Implemented

### Backend

- Python `FastAPI` service under [`backend`](backend)
- SQLite-backed persistent baseline seeded from [`doc/source-registry.json`](doc/source-registry.json) and demo workflow/case/rule snapshots
- migration baseline under [`backend/app/migrations`](backend/app/migrations)
- Wave 1 skeleton packages for repositories, workflows, agents, services, events, AG-UI, and Foundry IQ configuration
- Wave 2 regulatory update runtime with ingestion metadata, normalization, translation lineage, Foundry IQ sync/retrieval traces, candidate-rule persistence, and AG-UI reviewer sessions
- Wave 3 proposal assessment runtime with case intake persistence, jurisdiction resolution, policy overlays, grounded retrieval traces, GPT-capable assessment/document agents with deterministic fallback, and AG-UI same-thread resume
- Wave 4 portfolio impact and alerting runtime with impacted-case/portfolio matching, severity scoring, remediation tasking, notification delivery, AG-UI impact sessions, and alert ownership/closure actions
- Wave 1 baseline decision record under [`doc/Wave-1-Implementation-Baseline.md`](doc/Wave-1-Implementation-Baseline.md)
- Wave 3 validation baseline under [`doc/Wave-3-Validation-BankComplianceAgent.md`](doc/Wave-3-Validation-BankComplianceAgent.md)
- Wave 4 validation baseline under [`doc/Wave-4-Validation-BankComplianceAgent.md`](doc/Wave-4-Validation-BankComplianceAgent.md)
- core endpoints aligned with the technical design:
  - `GET /api/dashboard/overview`
  - `GET /api/workflows/{workflowRunId}`
  - `GET /api/reviews/candidate-rules`
  - `GET /api/reviews/candidate-rules/{candidateRuleId}`
  - `POST /api/reviews/candidate-rules/{candidateRuleId}/decision`
  - `GET /api/audit/entities/{entityType}/{entityId}`
- additional MVP endpoints for the implemented UI:
  - `GET /api/regulatory/updates`
  - `GET /api/regulatory/updates/{updateId}`
- `GET /api/cases`
- `GET /api/cases/{caseId}`
- `POST /api/cases/{caseId}/decision`
- `GET /api/impact/summary`
- `POST /api/workflows/proposal-assessments`
- `POST /api/workflows/portfolio-impact`
- `POST /api/impact/alerts/{alertId}/decision`

### Frontend

- React + TypeScript + Vite app under [`frontend`](frontend)
- design-token-based enterprise UI matching the provided SVG screens
- implemented screens:
  - Overview
  - Regulatory Watch
  - Case Queue
  - Case Workspace
  - Candidate Rule Review
  - Impact & Alerts
  - Audit Timeline

## Repository Structure

```text
.
├── artifacts/
├── backend/
│   ├── app/
│   └── requirements.txt
├── doc/
├── frontend/
│   ├── src/
│   └── package.json
└── README.md
```

## Run Locally

## Authentication

The API now uses a signed `HttpOnly` session cookie. All `/api/*` routes are denied by default except:

- `GET /api/health`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/session`

Configure one of these before starting the backend:

```bash
# simplest local bootstrap
BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD=ChangeThisBeforeSharing

# or define explicit users as JSON
BANK_COMPLIANCE_AUTH_USERS_JSON=[
  {
    "username": "admin",
    "password": "StrongAdminPassword",
    "display_name": "Platform Administrator",
    "roles": ["administrator", "compliance-analyst", "legal-reviewer", "risk-manager", "operations-user"],
    "jurisdictions": ["HK", "SG", "CN", "JP", "AU"],
    "region": "apac-north"
  }
]
```

Recommended production settings:

```bash
BANK_COMPLIANCE_SESSION_SECRET=<long-random-secret>
BANK_COMPLIANCE_SESSION_COOKIE_SECURE=true
BANK_COMPLIANCE_SESSION_TTL_HOURS=8
BANK_COMPLIANCE_CORS_ORIGINS=https://your-frontend.example.com
```

Local development now auto-loads `.env` files from either the repository root or `backend/.env` before the backend reads its settings. A starter template is available at [`backend/.env.example`](backend/.env.example).

If `BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD` is omitted, the backend generates a one-time bootstrap password at startup and writes it to the server log. The frontend login screen uses these credentials and keeps the session in an `HttpOnly` cookie, so the browser can no longer spoof roles with client-side headers.

### Backend

Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

Start the API:

```bash
# from the repository root
python -m uvicorn backend.app.main:app --reload

# or, after `cd backend`
python -m uvicorn app.main:app --reload
```

The backend will run on `http://127.0.0.1:8000`.

Sign in through the frontend with the configured bootstrap account before using the workspace.

Example local file:

```dotenv
BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD=ChangeThisBeforeSharing
BANK_COMPLIANCE_SESSION_SECRET=ReplaceWithALongRandomSecret
```

To enable GPT-backed case review for Wave 3, set either standard OpenAI or Azure OpenAI configuration before starting the backend.

Standard OpenAI is preferred when both sets are present:

```bash
OPENAI_API_KEY=<your-openai-api-key>
OPENAI_MODEL=gpt-5.4
OPENAI_BASE_URL=https://api.openai.com/v1
```

Azure OpenAI remains supported:

```bash
AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-45-review
AZURE_OPENAI_API_VERSION=2025-03-01-preview
AZURE_OPENAI_AUTH_MODE=default
```

Use `./scripts/provision-azure-openai.ps1` to create the Azure OpenAI account and deployment if you want the Azure path, then write these values into `backend/.env` for local runs. The backend uses `DefaultAzureCredential`, so key-based auth is optional and not required.

Before local GPT-backed runs, authenticate with Azure CLI:

```bash
az login
az account set --subscription <your-subscription>
```

If neither OpenAI nor Azure OpenAI variables are set, the proposal-assessment workflow will continue to use the existing deterministic fallback logic.

### Frontend

Install frontend dependencies:

```bash
cd frontend
npm install
```

Start the UI:

```bash
npm run frontend:dev
```

The frontend will run on `http://127.0.0.1:5173` and, during local development, will proxy `/api` requests to `http://127.0.0.1:8000` by default.

To point the UI at another backend directly, set `VITE_API_BASE_URL`.

To start backend and frontend together in separate PowerShell windows from the repository root:

```powershell
./scripts/start-dev.ps1
```

To provision Azure OpenAI `gpt-4.5`, write `backend/.env`, and later reuse the same settings in Azure deployment:

```powershell
./scripts/provision-azure-openai.ps1 -ResourceGroup <resource-group> -Location westus -AccountName <azure-openai-account>
```

To run the scheduler worker as a separate process from the repository root:

```powershell
./scripts/start-scheduler-worker.ps1
```

To dispatch due jobs once and exit:

```bash
python -m backend.app.scheduler_worker --once
```

## Validation

Backend test suite:

```bash
python -m unittest discover -s backend/tests
```

Frontend production build:

```bash
npm run frontend:build
```

Azure deployment automation for the Wave 4 stack is included under [`infra/azure`](infra/azure) and [`scripts/deploy-azure-wave4.ps1`](scripts/deploy-azure-wave4.ps1).

For Wave 5 Azure deployment with managed-identity-backed Azure OpenAI wiring, use [`scripts/deploy-azure-wave5.ps1`](scripts/deploy-azure-wave5.ps1) with `-ProvisionAzureOpenAi`.

The Wave 5 deploy script also accepts `-BootstrapAdminPassword` and `-SessionSecret`, or it can read `BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD` and `BANK_COMPLIANCE_SESSION_SECRET` from `backend/.env` and pass them into Azure Container Apps automatically.

The repository CI/CD strategy, GitHub Actions workflows, and required environment configuration are documented in [`doc/CI-CD-Strategy-BankComplianceAgent.md`](doc/CI-CD-Strategy-BankComplianceAgent.md).

## Design Sources

The consolidated design baseline is:

- [`doc/Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md`](doc/Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md)
- [`doc/System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md`](doc/System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md)
- [`doc/Detailed-Technical-Design-Microsoft-Agent-Framework.md`](doc/Detailed-Technical-Design-Microsoft-Agent-Framework.md)
- [`doc/Security-Design-BankComplianceAgent.md`](doc/Security-Design-BankComplianceAgent.md)
- [`doc/Performance-Reliability-Design-BankComplianceAgent.md`](doc/Performance-Reliability-Design-BankComplianceAgent.md)
- [`doc/Execution-Plan-BankComplianceAgent.md`](doc/Execution-Plan-BankComplianceAgent.md)
- [`doc/Execution-Checklist-BankComplianceAgent.md`](doc/Execution-Checklist-BankComplianceAgent.md)
- [`doc/UX-UI-Design-Spec-BankComplianceAgent.md`](doc/UX-UI-Design-Spec-BankComplianceAgent.md)
- supporting source assets under [`doc/source-registry.json`](doc/source-registry.json), [`doc/source-registry.csv`](doc/source-registry.csv), and [`artifacts`](artifacts)

## Next Implementation Slices

1. Add SSO federation such as Microsoft Entra ID and replace password bootstrap login in hosted environments.
2. Add richer evidence export, operational dashboards, and production controls.
3. Harden runtime controls, feature flags, and production deployment boundaries.
4. Add regional deployment boundaries and pilot-readiness controls.
