# Pilot Operating Procedure

## Purpose
This runbook defines the day-1 operating procedure for the Phase 1 pilot after Wave 5 hardening.

## Daily Operating Rhythm

### Start of Day
- review the admin control plane for source-health lag, workflow alarms, and unowned impact alerts
- confirm `foundry_live_retrieval` and `ag_ui_live_sessions` remain enabled before opening reviewer lanes
- verify no regional boundary is in degraded residency status before processing confidential cases

### Midday Control Review
- review open SLA alarms and assign owners for `stuck_runs > 0`
- confirm fallback-search drill evidence is current for the day when Foundry IQ status is not `available`
- spot-check one AG-UI reviewer session and one REST snapshot fallback screen

### End of Day
- confirm all critical alerts are acknowledged or escalated
- export audit evidence for any fallback-backed approval or high-risk recommendation
- capture feature-flag changes and exceptions in the daily pilot log

## Exception Handling

### Foundry IQ Unavailable or Restricted
1. Trigger the fallback-search rehearsal from the admin control plane.
2. Keep candidate-rule or case approval in the governed queue.
3. Route reviewers to Azure Search or REST snapshot evidence.
4. Record the fallback result in the audit timeline and daily pilot log.

### AG-UI Compatibility or Transport Failure
1. Rehearse or trigger rollback to `rest-snapshot`.
2. Preserve the existing workflow run id, session id, and interrupt metadata.
3. Continue reviewer approval on the REST snapshot surface.
4. Re-enable AG-UI only after the compatibility check passes.

### Regional Boundary Degradation
1. Pause workflows that touch confidential case or portfolio data in the affected region.
2. Allow only metadata-level control-plane updates across regions.
3. Keep public regulatory ingestion active if the public storage boundary remains healthy.
4. Resume confidential processing only after residency enforcement is restored.

## Role Responsibilities
- Compliance analyst: triage candidate rules, verify evidence quality, and escalate fallback-backed reviews.
- Legal reviewer: approve ambiguous or low-confidence interpretations and confirm stricter-rule precedence decisions.
- Risk manager: own critical impact alerts and remediation backlog.
- Operations user: resolve source-health alarms, delivery failures, and evidence packaging exceptions.
- Administrator: manage feature flags, auth roles, fallback drills, and AG-UI rollback readiness.

## Pilot Guardrails
- no production rule activation without reviewer approval
- no confidential cross-region replication beyond metadata pointers
- no fallback-backed approval without explicit audit evidence
- no disabled feature flag may be bypassed through direct API invocation
