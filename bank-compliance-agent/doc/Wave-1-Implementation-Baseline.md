# Wave 1 Implementation Baseline

## Purpose
This document freezes the Wave 1 implementation baseline for the BankComplianceAgent MVP so the Wave 1 checklist can be evaluated against concrete repository artifacts instead of open-ended stakeholder placeholders.

## Phase 1 Locked Scope

### Jurisdictions
- Hong Kong
- Singapore
- Mainland China
- Japan
- Australia
- UAE DIFC
- UAE ADGM
- India

Rationale:
- these jurisdictions already exist in the seeded source registry and dashboard/source-health views
- they cover the current MVP's Asia-Pacific and adjacent pilot focus

### Product Taxonomy
- Structured notes
- Fund distribution
- Private credit notes
- Discretionary mandates
- Retail memo templates
- Suitability packs

### User Roles
- Compliance reviewer
- Legal reviewer
- Analyst
- Operations owner
- Admin

## Candidate-Rule Approval Policy
- Every candidate rule requires human review before production activation.
- Allowed decision outcomes are `approve`, `reject`, `request_changes`, `approve_as_draft`, and `schedule_activation`.
- `critical` and `high` severity rule changes default to legal/compliance review queues before activation.
- Low-confidence or transitionally ambiguous outputs must remain in draft or changes-requested state until human clarification is attached.

## AG-UI Baseline
- Wave 1 uses a FastAPI-mounted AG-UI adapter boundary under `backend/app/ag_ui/`.
- Session transport is intentionally stubbed as `ag-ui-stub` while the frontend consumes the same session contract.
- Every AG-UI screen must advertise `rest-snapshot` fallback to preserve approval-path safety during pilot.
- The initial frontend hookup is limited to Rule Review and Case Workspace live rails.

## Foundry IQ Baseline
- Region partitions are defined as `apac-north` and `apac-south`.
- Retrieval guardrails require jurisdiction scoping and deny-by-default confidential overlay access.
- Fallback retrieval mode for Wave 1 is persisted REST snapshot and evidence bundle lookup.

## Compatibility Assumptions
- Python backend package baseline:
  - `agent-framework==1.2.2`
  - `agent-framework-ag-ui==1.0.0b260429`
- Adapter boundary assumption:
  - the repo exposes AG-UI through a local adapter package so transport/protocol changes do not leak into business services or frontend page code
- Pilot assumption:
  - if live AG-UI transport regresses, reviewer actions continue through existing REST endpoints and persisted audit snapshots

## Wave 1 Exit Review
- Persistent schema and migration baseline exist.
- Existing frontend-facing REST contracts remain intact.
- Seed data survives process restart because runtime snapshots are seeded into SQLite-backed storage.
- Core API actions and reviewer decisions emit audit events.
- One AG-UI stub workflow is mounted on FastAPI and consumed by the frontend.
- Rollback path to REST snapshot mode is documented and surfaced in the UI.

## Acceptance Decision
Wave 1 is accepted for the repository MVP baseline as of 2026-05-05, with the understanding that the AG-UI transport remains a stub integration rather than a production Agent Framework runtime.
