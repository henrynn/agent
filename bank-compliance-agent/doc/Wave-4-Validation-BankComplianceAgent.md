# Wave 4 Validation

## Scope
Wave 4 delivers portfolio impact and alerting for approved rule versions:

- deterministic impact severity taxonomy and remediation SLA
- fast-path alert domains for immediate action
- impacted-case and impacted-portfolio matching
- Foundry IQ retrieval traces for related rules, prior alerts, and remediation context
- `AlertAgent`, `PortfolioImpactWorkflow`, and notification worker runtime
- live Impact UI with acknowledgement, owner assignment, and closure actions
- audit linkage from approved rule version to impacted case and alert records

## Implemented Components

### Backend
- `backend/app/migrations/0004_wave4_impact_alerting.sql`
- `backend/app/services/portfolio_impact.py`
- `backend/app/services/portfolio_impact_fixtures.py`
- `backend/app/agents/portfolio_impact.py`
- `backend/app/workflows/portfolio_impact.py`
- `backend/app/repositories/persistence_repository.py`
- `backend/app/main.py`
- `backend/app/store.py`

### Frontend
- `frontend/src/types.ts`
- `frontend/src/App.tsx`

### Deployment
- `infra/azure/main.bicep`
- `infra/azure/parameters.example.json`
- `scripts/deploy-azure-wave4.ps1`

## Verification

### Automated tests
Command:

```bash
python -m unittest discover -s backend/tests
```

Observed result:
- `9` tests passed
- includes `backend/tests/test_wave4_runtime.py`
- validates live impact summary, candidate-rule approval to impact trigger, and alert action/audit updates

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

## Acceptance Notes

- Approved rule versions now trigger `PortfolioImpactWorkflow` automatically when candidate-rule approval results in a published or scheduled rule version.
- Impact results persist live alert feed rows, remediation tasks, notification deliveries, and retrieval traces.
- Impact reviewer actions remain reconstructable through AG-UI session events and audit timeline updates.
- Azure resources were not required to complete or verify the Wave 4 implementation locally, so no live Azure deployment was executed during this validation pass.
