# Figma Build Checklist

## Project
BankComplianceAgent

This checklist is intended for direct execution inside Figma.

## 1. Foundations Setup

Create variables first:
- color variables from `figma-design-tokens.json`
- spacing variables: `4, 8, 12, 16, 20, 24, 32, 40, 48`
- radius variables: `input, card, drawer, pill`
- typography styles: `Display, H1, H2, H3, Body L, Body M, Body S, Label XS, Mono S`

Create effect styles:
- `Shadow / SM`
- `Shadow / MD`
- `Shadow / LG`

Create layout grids:
- `Desktop / 12 col / 24 gutter`
- `Tablet / 8 col / 20 gutter`

## 2. Core Components

Build these components before screens:
- `Shell / Left Rail`
- `Shell / Top Bar`
- `Navigation / Rail Item`
- `Header / Page Header`
- `Cards / KPI`
- `Feedback / Status Pill`
- `Feedback / Risk Chip`
- `Tables / Dense Header`
- `Tables / Dense Row`
- `Panels / Evidence Drawer`
- `Panels / Timeline Item`
- `Panels / Workflow Column`
- `Actions / Footer Bar`

## 3. Overview Screen

Frame:
- `Overview / Desktop / 1440`

### 3.1 Base Frame
- create frame `1440 x 1024`
- fill: `bg/default`
- add layout grid: `Desktop / 12 col / 24 gutter`
- add left rail container width `88`
- add content frame with `24` padding

### 3.2 Left Rail
Add items in order:
- `Overview`
- `Regulatory Watch`
- `Cases`
- `Rule Governance`
- `Impact & Alerts`
- `Audit`
- `Admin`

State rules:
- `Overview` active
- `Regulatory Watch` and `Impact & Alerts` show badge counts

### 3.3 Top Bar
Left:
- breadcrumb label `Operations`

Center:
- search field placeholder `Search case, rule, source, or alert`

Right:
- environment chip `Production`
- notification icon with badge `12`
- user avatar `LC`

### 3.4 Header
Use `Header / Page Header`:
- title `Overview`
- subtitle `Cross-border compliance posture across active jurisdictions, cases, and governed rule changes`
- right actions:
  - secondary `Export morning briefing`
  - primary `Review critical alerts`

### 3.5 KPI Row
Place 5 `Cards / KPI` components in one row.

Card content:
1. `Critical Alerts` / `12` / `+4 vs yesterday`
2. `Pending Approvals` / `28` / `7 due today`
3. `Cases at Risk` / `19` / `3 escalated`
4. `New Regulatory Updates` / `46` / `11 high relevance`
5. `Rules Awaiting Activation` / `9` / `3 effective this week`

Style rules:
- card height `132`
- card radius `16`
- metric aligned left
- trend aligned bottom left
- small sparkline optional on right edge

### 3.6 Critical Alerts Panel
Place on left below KPI row.

Panel title:
- `Critical Alerts`

Create 3 stacked alert cards:
1. `HKMA circular updated suitability wording for retail distribution`
2. `MAS enforcement notice affects discretionary booking path`
3. `CSRC outbound product disclosure threshold change`

Each card should include:
- severity pill
- jurisdiction mono label
- one-line summary
- timestamp
- chevron or open action

### 3.7 Workflow Progress Board
Place on right aligned with critical alerts panel.

Columns:
- `Detected`
- `In Review`
- `Awaiting Approval`
- `Scheduled`
- `Published`

Each column:
- column header
- count badge
- 2 to 3 compact cards

Card samples:
- `SFC disclosure guidance`
- `MAS booking restriction`
- `FCA marketing rule amendment`

### 3.8 Source Health Panel
Left bottom panel.

Columns:
- jurisdiction
- freshness
- failures
- parser
- last successful fetch

Rows:
- Hong Kong
- Singapore
- Mainland China
- Luxembourg
- United Kingdom

Use:
- green health pill for stable
- amber for degraded
- red for failing

### 3.9 Timeline Panel
Right bottom panel above impact summary.

Title:
- `Rule Publication Timeline`

Timeline items:
- `Candidate created`
- `Legal approved`
- `Scheduled for activation`
- `Production active`

### 3.10 Impact Summary
Full-width lower section.

Left:
- simplified map or region matrix

Right:
- stacked bars by jurisdiction and severity

Metrics:
- impacted portfolios
- open cases
- products
- remediation tasks

## 4. Regulatory Watch Screen

Frame:
- `Regulatory Watch / Desktop / 1440`

### 4.1 Base Frame
- duplicate app shell from Overview
- switch active nav item to `Regulatory Watch`

### 4.2 Header
- title `Regulatory Watch`
- subtitle `Monitor official regulatory changes, assess relevance, and route governed actions`
- primary action `Create candidate rule`
- secondary action `Open source registry`

### 4.3 Filter Bar
Build one horizontal component with:
- jurisdiction selector
- regulator selector
- severity selector
- update type selector
- date range
- confidence threshold
- saved view

Suggested saved view:
- `All Incoming`
- `Critical Only`
- `Needs Analyst Triage`
- `Awaiting Legal`

### 4.4 Three-Pane Layout
Use three content panes:
- left `320`
- center `520`
- right `480`

All panes should use independent vertical scrolling in prototype thinking.

### 4.5 Left Pane: Incoming Updates
Title:
- `Incoming Updates`

Create 6 feed cards.

Sample items:
1. `SFC revised disclosure guidance for structured note distribution`
2. `MAS notice on accredited investor suitability controls`
3. `HKMA circular on client risk acknowledgement wording`
4. `CSRC update to cross-border marketing restrictions`
5. `FCA consultation affecting non-UK investor communications`
6. `CSSF reminder on documentation retention obligations`

Each card includes:
- regulator
- jurisdiction
- severity
- freshness
- confidence
- attachment count

Selected state:
- first card selected
- stronger border
- tinted surface

### 4.6 Center Pane: Selected Update
Top section:
- source title
- regulator
- publish date
- effective date
- source health badge

Content sections:
- `AI Summary`
- `Potential Obligation Changes`
- `Affected Products`
- `Open Questions`

Sample obligation rows:
- `Enhanced disclosure wording required for retail cross-border marketing`
- `Investor acknowledgement evidence must be retained before execution`
- `Legacy memo template no longer sufficient for new issuance`

### 4.7 Right Pane: Evidence Rail
Sections:
- `Evidence`
- `Source Metadata`
- `Attachments`
- `Workflow`
- `Related Versions`

Evidence item structure:
- citation ID in mono
- short quoted passage
- source section name
- confidence badge

Workflow module:
- detected
- relevance confirmed
- candidate rule drafted
- escalated to legal

### 4.8 Bottom Action Bar
Pin action bar to center pane bottom:
- `Mark Relevant`
- `Create Candidate Rule`
- `Escalate to Legal`
- `Open Source`
- `Compare Versions`

Interaction rules:
- selecting an obligation highlights evidence on the right
- selecting evidence scrolls center pane to linked summary block

## 5. Component Variants to Prepare

Prepare these variants in Figma:
- `Status Pill / Severity`: info, warning, danger, success
- `Status Pill / Workflow`: detected, in review, awaiting approval, scheduled, published
- `Risk Chip`: low, medium, high, critical
- `KPI Card`: neutral, warning, danger
- `Feed Card`: default, hover, selected
- `Evidence Item`: default, highlighted

## 6. Annotation Layer

Create a dedicated annotation style:
- background `warning/050`
- border `warning/700`
- text `Body S`

Use annotations for:
- AI vs human boundary
- evidence linkage behavior
- SLA urgency rules
- mobile reduction notes

## 7. Immediate Next Frames

After these two screens, build in this order:
1. `Cases / Queue / Desktop / 1440`
2. `Cases / Workspace / Desktop / 1440`
3. `Rule Governance / Review / Desktop / 1440`
4. `Impact & Alerts / Desktop / 1440`
