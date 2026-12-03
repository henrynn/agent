# Figma Design Blueprint

## Project
BankComplianceAgent

## 1. Design Positioning
This product should feel like an evidence-led command center for regulated decision making, not a chatbot shell and not a generic admin console.

Core visual characteristics:
- calm, high-trust, and operational
- dense but readable
- explicit AI and human boundary markers
- strong evidence visibility
- fast triage for high-volume workflows

Recommended creative theme:
- concept name: `Evidence Mission Control`
- trust tone: deep navy, slate, soft cloud backgrounds
- intelligence tone: muted teal
- human review tone: amber
- critical risk tone: controlled red
- supporting texture: thin grid lines, subtle section tinting, timestamp and citation cues

## 2. Figma File Structure
Create one Figma file named `BankComplianceAgent / MVP UX`.

Recommended pages:
1. `00 Cover`
2. `01 Foundations`
3. `02 Components`
4. `03 Overview`
5. `04 Regulatory Watch`
6. `05 Case Management`
7. `06 Rule Governance`
8. `07 Impact and Alerts`
9. `08 Prototype`

Recommended sections inside the file:
- `Foundations / Colors`
- `Foundations / Typography`
- `Foundations / Spacing`
- `Foundations / Elevation`
- `Components / Navigation`
- `Components / Data Display`
- `Components / Review`
- `Components / Tables`
- `Components / Feedback`
- `Screens / Desktop`
- `Screens / Tablet`
- `Screens / Mobile`

## 3. Frame Standards

Desktop frames:
- `1440 x 1024`
- left rail width: `88`
- content max width inside frame: `1280`
- outer padding: `24`
- primary grid: `12 columns`
- column gutter: `24`
- row spacing rhythm: `8 / 12 / 16 / 24 / 32`

Tablet frames:
- `1024 x 1366`
- collapsible left rail
- use `8 columns`

Mobile frames:
- `390 x 844`
- bottom tab navigation
- mobile scope limited to triage, approvals, acknowledgement, and status checks

## 4. Foundation Tokens

### 4.1 Core Colors
- `bg/default`: `#F4F6F8`
- `bg/canvas`: `#EEF2F6`
- `surface/default`: `#FFFFFF`
- `surface/subtle`: `#F8FAFC`
- `text/primary`: `#142033`
- `text/secondary`: `#475467`
- `text/tertiary`: `#667085`
- `border/default`: `#D7DEE7`
- `border/strong`: `#B8C4D3`
- `primary/700`: `#0F4C81`
- `primary/800`: `#0C3B64`
- `accent/700`: `#137C72`
- `accent/050`: `#E8F6F4`
- `warning/700`: `#C88900`
- `warning/050`: `#FFF5D6`
- `danger/700`: `#B42318`
- `danger/050`: `#FEECEB`
- `success/700`: `#117A37`
- `success/050`: `#EAF7EE`
- `info/700`: `#175CD3`
- `info/050`: `#EFF4FF`

### 4.2 Typography
- display: `Aptos Display Semibold`
- heading: `Segoe UI Variable Display Semibold`
- body: `Aptos`
- data mono: `Cascadia Mono`

Type scale:
- `Display 32/40`
- `H1 28/36`
- `H2 24/32`
- `H3 20/28`
- `H4 18/24`
- `Body L 16/24`
- `Body M 14/20`
- `Body S 12/18`
- `Label XS 11/16`

Usage rules:
- KPI values use large numeric styling with tight tracking
- rule IDs, case IDs, and source citations use mono
- status chips remain uppercase only when very short

### 4.3 Radius and Elevation
- card radius: `16`
- input radius: `12`
- pill radius: `999`
- drawer radius: `20`
- shadow 1: `0 1 2 rgba(16, 24, 40, 0.06)`
- shadow 2: `0 8 24 rgba(16, 24, 40, 0.08)`
- shadow 3: `0 16 40 rgba(15, 76, 129, 0.12)`

## 5. Global UI Pattern

Top bar:
- global search
- environment marker
- notification center
- user menu

Left rail:
- icon first, label second
- active item uses navy fill with pale inset rail
- badge counts appear on `Regulatory Watch`, `Cases`, and `Impact & Alerts`

Page header:
- title
- short operational summary
- right-aligned primary and secondary actions

Section cards:
- title row
- metadata row
- action slot
- body zone
- footer for timestamps or provenance

## 6. Component Inventory

Primary components:
- app shell
- left navigation rail
- breadcrumb strip
- KPI card
- alert stack
- workflow stage board
- source health matrix
- geographic exposure map card
- evidence drawer
- citation snippet
- rule comparison panel
- triage table
- action bar
- approval footer
- filter bar
- timeline row
- activity feed item
- remediation task card
- audit event detail drawer

Status components:
- `RiskChip`
- `SeverityPill`
- `ReviewStateBadge`
- `ActivationStateBadge`
- `SourceHealthBadge`
- `ConfidenceMeter`

Tables:
- dense row mode
- comfortable row mode
- sticky filter row
- sticky first column for identifiers

## 7. MVP Screen Set

### 7.1 Overview Dashboard
Frame name:
- `Overview / Desktop / 1440`

Primary purpose:
- instant operational awareness for leadership and control teams

Layout:
- row 1: page header and date scope
- row 2: five KPI cards
- row 3 left: critical alerts panel
- row 3 right: workflow progress board
- row 4 left: source health by jurisdiction
- row 4 right: rule publication timeline
- row 5 full width: impact summary with region heatmap and exposure legend

Design specifics:
- KPI cards use large numeric values and compact trend annotations
- critical alerts use layered severity cards, not simple toasts
- workflow board uses horizontal lanes for `Detected`, `In Review`, `Awaiting Approval`, `Scheduled`, `Published`
- region map should be muted by default and glow only on affected jurisdictions

Hero KPI set:
- `Critical Alerts`
- `Pending Approvals`
- `Cases at Risk`
- `New Regulatory Updates`
- `Rules Awaiting Activation`

### 7.2 Regulatory Watch Console
Frame name:
- `Regulatory Watch / Desktop / 1440`

Primary purpose:
- high-volume monitoring and relevance triage

Layout:
- top: sticky filter bar
- left pane width `320`: update feed
- center pane width `520`: selected update summary and extracted obligations
- right pane width `480`: evidence, citations, attachments, workflow state

Design specifics:
- left pane cards show regulator, jurisdiction, severity, freshness, and relevance confidence
- selected update header includes source health and attachment count
- evidence rail should feel forensic, with citation anchors and passage highlighting
- actions remain fixed at the bottom of center pane

Primary actions:
- `Mark Relevant`
- `Create Candidate Rule`
- `Escalate to Legal`
- `Open Source`
- `Compare Versions`

### 7.3 Case Queue
Frame name:
- `Cases / Queue / Desktop / 1440`

Primary purpose:
- let analysts and advisors triage case workload fast

Layout:
- page header
- filter and saved view bar
- dense table
- right contextual drawer for quick details

Columns:
- `Case ID`
- `Client / Product`
- `Jurisdictions`
- `Risk Score`
- `Current Stage`
- `SLA`
- `Assigned Owner`
- `Recommendation`

Design specifics:
- risk score is both numeric and banded
- SLA cell shows time remaining with urgency color ramp
- recommendation column uses explicit language, not icons alone

### 7.4 Case Workspace
Frame name:
- `Cases / Workspace / Desktop / 1440`

Primary purpose:
- support final decisioning on one investment case

Layout:
- left column `320`: case facts, client classification, jurisdiction map, attached docs
- center column `560`: recommendation, risk breakdown, conditions, missing items, next steps
- right column `440`: cited regulation snippets, active rule versions, agent reasoning, approval history

Design specifics:
- center recommendation banner should dominate the view
- missing document list uses check-state progression, not plain bullets
- evidence column uses anchored references back into the recommendation blocks
- human override or legal opinion states must visually interrupt the flow

Primary actions:
- `Submit for Review`
- `Request Legal Opinion`
- `Generate Memo`
- `Approve with Conditions`
- `Reject / Prohibit`

### 7.5 Candidate Rule Review Workspace
Frame name:
- `Rule Governance / Review / Desktop / 1440`

Primary purpose:
- governed review of AI-proposed rule changes

Layout:
- left `320`: decision panel and reviewer notes
- center `520`: source text and citations
- right top `520`: AI extraction and normalized rule logic
- right bottom `520`: version comparison

Design specifics:
- make the AI and human boundary unmistakable
- use labeled bands: `AI Proposed`, `Human Reviewed`, `Production Active`
- show effective date and impacted domains in a top metadata strip
- comparison view uses addition, deletion, and amendment patterns that read well in dense mode

Decision actions:
- `Approve`
- `Reject`
- `Request Changes`
- `Approve as Draft`
- `Schedule Activation`

### 7.6 Impact & Alerts Dashboard
Frame name:
- `Impact & Alerts / Desktop / 1440`

Primary purpose:
- reveal where published rule changes create exposure

Layout:
- top KPI strip: active alerts, impacted cases, impacted portfolios, overdue remediation
- row 2 left: stacked severity trend
- row 2 right: geographic exposure map
- row 3 left: impacted cases table
- row 3 right: remediation aging and ownership
- row 4 full width: alert activity timeline

Design specifics:
- severity chart should stack by criticality and domain
- remediation cards need owner, due date, blocker, and acknowledgement state
- map and tables should cross-filter each other

## 8. Responsive Priorities

Tablet:
- keep split panes to two columns
- collapse evidence into a tabbed rail
- pin actions to footer

Mobile:
- support `Overview Lite`, `Alert Detail`, `Approval Task`, `Case Status`
- avoid multi-document legal comparison
- convert dense tables into stacked record cards

## 9. Prototype Flows

Prototype flow 1:
- `Regulatory Watch`
- open update
- mark relevant
- create candidate rule
- open review workspace
- approve as draft

Prototype flow 2:
- `Case Queue`
- open case
- inspect recommendation
- request legal opinion
- apply conditions
- generate memo

Prototype flow 3:
- `Impact & Alerts`
- open critical alert
- inspect impacted portfolios
- assign remediation owner
- acknowledge alert

## 10. Figma Build Order
1. Build color, type, spacing, radius, and shadow variables
2. Build shell components and status primitives
3. Build data-heavy components: KPI, table, drawer, timeline, comparison panel
4. Build the 6 MVP desktop screens
5. Adapt Overview, Watch, Review, and Alerts to tablet
6. Build mobile approval and alert surfaces
7. Wire prototype flows and annotations

## 11. Quality Bar
The design should satisfy all of the following:
- users can identify action priority within 5 seconds
- every recommendation has visible evidence access
- AI output is never visually confused with approved policy
- dense screens remain readable at 100 percent zoom on 1440 width
- alert and risk states are distinguishable without relying only on color

## 12. Delivery Note
This blueprint is structured to be translated directly into a Figma file. If Figma MCP is active in the session, the next step is to create the 6 MVP desktop frames, foundations, and components exactly from this blueprint.
