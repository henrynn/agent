# Demo Case: Risk Assessment and Automated Approval

This demo focuses on the Wave 3 proposal assessment workflow and shows how a proposal moves through:

1. `RiskAssessmentAgent`
2. Approval routing based on compliance metrics and score threshold
3. `DocumentGenerationAgent`

## Approval Policy

- Manual review threshold: `75`
- If aggregate compliance score is `>= 75`, the case is routed for manual approval.
- If aggregate compliance score is `< 75`, the case is auto-approved.
- In both paths, the system generates the memo, checklist, and advisor-facing documentation automatically.

## Demo Cases

### `CASE-CBI-20481`

- Outcome: `Awaiting Manual Approval`
- Aggregate score: `86`
- Why it routes to manual review:
  - disclosure readiness risk is high
  - investor evidence is missing
  - cross-border transfer exposure is elevated
- Demo talking point:
  - show the compliance metric breakdown
  - show the approval interrupt
  - show the draft reviewer memo generated before human decision

### `CASE-CBI-20482`

- Outcome: `Auto Approved`
- Aggregate score: `44`
- Why it auto-approves:
  - filing appendix is attached
  - acknowledgement wording is already current
  - no missing evidence blocks the workflow
- Demo talking point:
  - show the score below threshold
  - show that no reviewer action is needed
  - show final auto-generated compliance documents

### `CASE-CBI-20490`

- Outcome: `Awaiting Evidence`
- Aggregate score: metrics are calculated, but the workflow stays on hold because the evidence package is incomplete
- Demo talking point:
  - show that the system can pause before approval when mandatory evidence is absent

## UI Walkthrough

- Open `/cases`
- Click `CASE-CBI-20481` to show the manual-review path
- Click `CASE-CBI-20482` to show the auto-approval path
- In the case workspace, review:
  - aggregate score and threshold
  - compliance metrics
  - approval route
  - generated documentation output
