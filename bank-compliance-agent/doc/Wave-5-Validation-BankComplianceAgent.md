# Wave 5 Validation

## Scope
Wave 5 delivers regional hardening and pilot readiness for the BankCompliance platform:

- regional deployment boundaries for confidential and public data paths
- authN/authZ integration with role-gated reviewer and admin actions
- operational dashboards for workflow health, source health, retrieval health, and alert backlog
- SLA alarms, stuck-run detection, replay readiness, and workflow kill switches
- hardened Foundry IQ partitioning, identity propagation metadata, and fallback retrieval drills
- AG-UI compatibility regression and rollback rehearsal for approval-critical screens
- model-governance evidence pack and pilot operating procedure

## Implemented Components

### Backend
- `backend/app/services/pilot_readiness.py`
- `backend/app/store.py`
- `backend/app/main.py`
- `backend/app/models.py`
- `backend/app/foundry_iq/config.py`
- `backend/app/foundry_iq/gateway.py`
- `backend/tests/test_wave5_runtime.py`

### Frontend
- `frontend/src/App.tsx`
- `frontend/src/api.ts`
- `frontend/src/types.ts`

### Infrastructure
- `infra/azure/main.bicep`
- `infra/azure/main.json`
- `infra/azure/parameters.example.json`
- `scripts/deploy-azure-wave5.ps1`

### Governance and Operations
- `doc/Pilot-Operating-Procedure-BankComplianceAgent.md`
- `doc/Model-Governance-Evidence-BankComplianceAgent.md`

## Verification

### Automated tests
Command:

```bash
python -m unittest discover -s backend/tests
```

Observed result:
- `12` tests passed
- includes `backend/tests/test_wave5_runtime.py`
- validates pilot control-plane payloads, authZ protection, feature kill switches, and fallback-search rehearsal

### Backend compile
Command:

```bash
python -m compileall backend/app
```

Observed result:
- compile pass across `backend/app`

### Frontend build
Command:

```bash
cd frontend
npm run build
```

Observed result:
- TypeScript compile pass
- Vite production build pass

### IaC compile
Command:

```bash
az bicep build --file infra/azure/main.bicep --outfile infra/azure/main.json
```

Observed result:
- Bicep compile pass for the Wave 5 regionalized deployment template
- one non-blocking warning remains for the conditional frontend output path

## Acceptance Notes

- Reviewer and admin actions are now role-gated while preserving a local developer fallback identity for repository validation and demo runs.
- The admin control plane exposes workflow retries, stuck-run alarms, source health, retrieval partitions, feature flags, fallback readiness, and AG-UI rollback readiness in one surfaced view.
- Foundry IQ retrieval traces now carry partition, identity, and fallback mode metadata, and the repository can rehearse a deterministic fallback-search flow without losing the regulatory-review evidence package.
- Azure resources were modeled and deployment automation was preserved in `scripts/deploy-azure-wave5.ps1`, but no live Azure deployment was executed in this validation pass because repository acceptance was completed locally through compile, build, and runtime tests.
