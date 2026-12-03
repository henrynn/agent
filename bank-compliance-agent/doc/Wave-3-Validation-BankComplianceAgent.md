# Wave 3 Validation

## Scope
Wave 3 delivers the proposal assessment workflow defined in the execution checklist and technical design:

- case intake schema with required evidence package handling
- jurisdiction resolution plus stricter-rule-wins overlay evaluation
- Foundry IQ-backed retrieval traces for active rules, policy overlays, and data-sovereignty controls
- deterministic `RiskAssessmentAgent` and `DocumentGenerationAgent`
- `ProposalAssessmentWorkflow` persistence, AG-UI pause/resume, and reviewer decision handling
- Case Queue and Case Workspace wired to live persisted assessment data

## Implemented Assets

### Backend
- `backend/app/workflows/proposal_assessment.py`
- `backend/app/agents/proposal_assessment.py`
- `backend/app/services/proposal_assessment.py`
- `backend/app/services/proposal_fixtures.py`
- `backend/app/migrations/0003_wave3_assessment.sql`
- `backend/app/repositories/persistence_repository.py`
- `backend/app/main.py`

### Frontend
- `frontend/src/App.tsx`
- `frontend/src/types.ts`

### Deployment
- `infra/azure/main.bicep`
- `infra/azure/parameters.example.json`
- `scripts/deploy-azure-wave3.ps1`

## Case Intake Schema
The runtime stores case intake as:

- advisor submission metadata
- booking entity and distribution route
- jurisdiction scope
- required evidence package
- supporting evidence status and storage references
- escalation targets

Required evidence package categories now include:

- term sheet or offering pack
- investor classification or suitability evidence
- filing or approval appendix when applicable
- cross-border data-transfer mapping when the case moves client material across regions

## Validation Evidence

### Automated Tests
- `python -m unittest discover -s backend/tests`
- coverage includes wave 2 regression plus wave 3 case queue, workspace, generated draft artifacts, and same-thread AG-UI resume

### Frontend Build
- `npm run frontend:build` from `frontend/`

## Acceptance Notes
- escalated cases pause on a persisted AG-UI session and resume on the same thread through `POST /api/cases/{case_id}/decision`
- generated memo, checklist, and advisor summary are explicitly labeled draft
- grounded retrieval includes policy overlays and data-sovereignty evidence for the representative escalated case
- risk factors, missing evidence, retrieval traces, evidence package, and reviewer decision history are persisted and surfaced in the UI payload

## Azure Deployment Note
Wave 3 implementation and validation completed locally and did not require live Azure provisioning. Azure automation assets were added so the same slice can be deployed without hand-built infrastructure when credentials and images are available.
