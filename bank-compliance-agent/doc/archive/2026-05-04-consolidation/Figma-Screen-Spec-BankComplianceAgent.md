# Figma Screen Spec

## Project
BankComplianceAgent

This document turns the UX/UI spec into frame-by-frame Figma build instructions for the 6 MVP screens.

## 1. Overview Dashboard

Frame:
- `Overview / Desktop / 1440`

Page objective:
- let a compliance lead understand platform health, review pressure, and rule-change impact within one scan

Header:
- title: `Overview`
- subtitle: `Cross-border compliance posture across active jurisdictions, cases, and governed rule changes`
- primary action: `Review critical alerts`
- secondary action: `Export morning briefing`

KPI cards:
1. `Critical Alerts`
   - value: `12`
   - delta: `+4 vs yesterday`
   - tone: danger
2. `Pending Approvals`
   - value: `28`
   - delta: `7 due today`
   - tone: warning
3. `Cases at Risk`
   - value: `19`
   - delta: `3 escalated`
   - tone: warning
4. `New Regulatory Updates`
   - value: `46`
   - delta: `11 high relevance`
   - tone: info
5. `Rules Awaiting Activation`
   - value: `9`
   - delta: `3 effective this week`
   - tone: primary

Critical alerts panel:
- card title: `Critical Alerts`
- rows:
  - `HKMA circular updated suitability wording for retail distribution`
  - `MAS enforcement notice affects discretionary booking path`
  - `CSRC outbound product disclosure threshold change`
- each row shows:
  - severity pill
  - jurisdiction
  - affected area
  - timestamp
  - quick action icon

Workflow progress board:
- columns:
  - `Detected`
  - `In Review`
  - `Awaiting Approval`
  - `Scheduled`
  - `Published`
- show numeric count on each column header
- use compact cards for workload items

Source health card:
- title: `Source Health by Jurisdiction`
- rows:
  - Hong Kong
  - Singapore
  - Mainland China
  - Luxembourg
  - United Kingdom
- columns:
  - `Freshness`
  - `Failures`
  - `Parser`
  - `Last successful fetch`

Timeline card:
- title: `Rule Publication Timeline`
- event types:
  - candidate created
  - approved as draft
  - activated
  - retired

Impact summary:
- left: geographic heatmap
- right: stacked exposure summary
- metrics:
  - `Impacted Portfolios`
  - `Open Cases`
  - `Products`
  - `Remediation Tasks`

## 2. Regulatory Watch Console

Frame:
- `Regulatory Watch / Desktop / 1440`

Page objective:
- let analysts process incoming regulatory updates without losing evidence context

Filter bar:
- jurisdiction multi-select
- regulator multi-select
- severity
- update type
- date range
- confidence slider
- saved view dropdown

Left pane:
- title: `Incoming Updates`
- item structure:
  - regulator name
  - update title
  - jurisdiction
  - detected time
  - severity pill
  - relevance confidence
  - attachment count

Center pane:
- selected title sample:
  - `SFC issues revised guidance on distribution disclosures for cross-border structured notes`
- sections:
  - `AI Summary`
  - `Potential Obligation Changes`
  - `Affected Products`
  - `Effective Date`
  - `Open Questions`

Right pane:
- sections:
  - `Evidence`
  - `Source Metadata`
  - `Attachments`
  - `Workflow`
  - `Related Prior Versions`

Bottom action bar:
- `Mark Relevant`
- `Create Candidate Rule`
- `Escalate to Legal`
- `Open Source`
- `Compare Versions`

Interaction anchors:
- clicking an obligation highlights the source citation on the right
- clicking a citation scrolls to the matching normalized summary paragraph
- right pane can collapse to `icons + labels`

## 3. Case Queue

Frame:
- `Cases / Queue / Desktop / 1440`

Page objective:
- prioritize case work by risk, SLA pressure, and review stage

Header:
- title: `Cases`
- subtitle: `Cross-border investment proposals requiring review, action, or monitoring`
- primary action: `Start new case`

Saved views:
- `All Active`
- `High Risk`
- `Awaiting Legal`
- `SLA Breach Today`
- `My Queue`

Table columns with sample data:
- `Case ID`: `CASE-CBI-20481`
- `Client / Product`: `NorthBridge Family Office / Structured Note`
- `Jurisdictions`: `HK, SG, LU`
- `Risk Score`: `82`
- `Current Stage`: `Awaiting Legal`
- `SLA`: `3h 25m`
- `Assigned Owner`: `A. Chen`
- `Recommendation`: `Escalate for legal review`

Quick filters:
- risk band
- stage
- jurisdiction
- owner
- product type
- recommendation

Right-side detail drawer:
- case snapshot
- missing documents
- top rule conflicts
- last activity
- quick actions

## 4. Case Workspace

Frame:
- `Cases / Workspace / Desktop / 1440`

Page objective:
- make one case decision explainable, controllable, and efficient

Header:
- title: `CASE-CBI-20481`
- subtitle: `NorthBridge Family Office / Structured Note Distribution Review`
- status: `Awaiting Legal`

Left column:
- `Case Facts`
- `Client Classification`
- `Jurisdiction Map`
- `Attached Documents`

Center column:
- recommendation banner:
  - title: `Proceed with Conditions`
  - supporting copy: `Distribution may proceed only if enhanced disclosure wording and investor classification evidence are attached before execution.`
- sections:
  - `Risk Factor Breakdown`
  - `Conditions to Proceed`
  - `Missing Documents`
  - `Next Actions`

Right column:
- `Cited Regulation Snippets`
- `Active Rule Versions`
- `Agent Reasoning Summary`
- `Approval History`

Footer action bar:
- `Submit for Review`
- `Request Legal Opinion`
- `Generate Memo`
- `Approve with Conditions`
- `Reject / Prohibit`

Interaction anchors:
- selecting a risk factor reveals related citations
- clicking a rule version opens a compare drawer
- legal opinion request opens reviewer routing modal

## 5. Candidate Rule Review Workspace

Frame:
- `Rule Governance / Review / Desktop / 1440`

Page objective:
- help reviewers decide whether an AI-derived rule change is publishable

Header:
- title: `Candidate Rule Review`
- subtitle: `Rule Family: Cross-border disclosure wording / Hong Kong / Structured Notes`
- metadata chips:
  - `AI Proposed`
  - `High Severity`
  - `Effective 2026-05-15`
  - `Confidence 0.83`

Left column:
- `Decision Panel`
- `Reviewer Notes`
- `Approval Policy Checks`

Center column:
- `Source Text`
- `Citations`
- `Passage Highlight`

Right column upper:
- `AI Extraction`
- `Normalized Rule Logic`
- `Affected Products`

Right column lower:
- `Version Comparison`
- labels:
  - `Current Active`
  - `Candidate`
  - `Net Delta`

Decision controls:
- `Approve`
- `Reject`
- `Request Changes`
- `Approve as Draft`
- `Schedule Activation`

Critical UX rule:
- the page must visually separate machine inference from governed policy outcome

## 6. Impact & Alerts Dashboard

Frame:
- `Impact & Alerts / Desktop / 1440`

Page objective:
- show where approved rule changes create downstream operational work

Header:
- title: `Impact & Alerts`
- subtitle: `Operational exposure generated by newly published or amended compliance rules`
- primary action: `View critical remediation`

Top KPI cards:
1. `Active Alerts`: `37`
2. `Impacted Cases`: `54`
3. `Impacted Portfolios`: `18`
4. `Overdue Remediation`: `7`

Main sections:
- `Severity Trend`
- `Geographic Exposure`
- `Impacted Cases`
- `Remediation Aging`
- `Alert Activity Timeline`

Impacted case row example:
- case: `CASE-CBI-20481`
- trigger: `Disclosure wording change`
- jurisdiction: `HK`
- severity: `High`
- owner: `A. Chen`
- due date: `2026-05-05`
- action: `Amend memo before approval`

Remediation card structure:
- title
- owner
- due date
- blocker state
- acknowledgement state
- CTA

## 7. Component-to-Screen Mapping

Use these shared components across all screens:
- `AppShell`
- `PageHeader`
- `FilterBar`
- `KpiCard`
- `StatusPill`
- `RiskChip`
- `EvidenceDrawer`
- `TimelineItem`
- `ActionFooter`
- `DenseDataTable`
- `ComparisonPanel`

## 8. Suggested Figma Naming

Frames:
- `Overview / Desktop / 1440`
- `Regulatory Watch / Desktop / 1440`
- `Cases / Queue / Desktop / 1440`
- `Cases / Workspace / Desktop / 1440`
- `Rule Governance / Review / Desktop / 1440`
- `Impact & Alerts / Desktop / 1440`

Components:
- `Shell / Left Rail`
- `Navigation / Rail Item`
- `Cards / KPI`
- `Tables / Dense Row`
- `Feedback / Status Pill`
- `Review / Evidence Item`
- `Governance / Decision Bar`

## 9. Prototype Entry Points

Link these frames in prototype mode:
1. `Overview` to `Regulatory Watch`
2. `Regulatory Watch` to `Rule Governance / Review`
3. `Case Queue` to `Case Workspace`
4. `Impact & Alerts` to impacted case details

## 10. Final Build Rule

Do not optimize for decoration. Optimize for:
- trust
- scan speed
- evidence traceability
- decision safety
- visible workflow state
