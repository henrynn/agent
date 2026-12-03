# Model Governance Evidence

## Scope
This document captures the Wave 5 governance controls required for pilot sign-off.

## Control Set
- prompt and model version capture remains mandatory for governed workflows
- translation lineage, retrieval traces, and reviewer decisions remain attached to candidate rules, case assessments, and impact alerts
- each workflow lane and live retrieval path has an independent feature flag and kill switch
- AG-UI live transport is pinned and can roll back to REST snapshot mode for approval-critical paths
- fallback-search operation is rehearsed and auditable

## Evaluation Evidence

### Repository Verification
- `backend/tests/test_wave2_runtime.py`
- `backend/tests/test_wave3_runtime.py`
- `backend/tests/test_wave4_runtime.py`
- `backend/tests/test_wave5_runtime.py`

### Acceptance Metrics
- regulatory update flow remains executable with fallback retrieval for a controlled pilot source
- admin control plane exposes workflow retries, stuck-run alarms, and source-health lag in one surface
- role-gated admin actions reject non-admin callers
- AG-UI rollback rehearsal preserves workflow and session identifiers
- frontend production build and backend runtime compile complete without errors

## Pilot Sign-Off Notes
- model-governance controls are considered acceptable for Phase 1 pilot readiness within this repository baseline
- any live environment rollout still requires environment-specific Entra app registration, production secrets, and compliance stakeholder sign-off
