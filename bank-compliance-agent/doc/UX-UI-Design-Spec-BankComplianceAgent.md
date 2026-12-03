# UX/UI Design Specification

## Project
BankComplianceAgent

## 1. Purpose
This document is the single UX/UI specification for the product. It supersedes the earlier standalone UX spec, Figma blueprint, screen spec, and build checklist.

The UI must support two operating modes:
- operations mode for continuous regulatory monitoring and approvals
- case mode for advisor-initiated proposal assessment and evidence review

## 2. Design Goals
- make long-running multi-agent workflows understandable to non-engineering users
- keep legal evidence, citations, and approval controls visible at the point of decision
- present jurisdiction conflicts explicitly rather than hiding them in summary cards
- let reviewers move from alert to source evidence to approval decision with minimal context switching
- expose agent handoffs, tool activity, and approval interrupts as first-class UI events rather than burying them in static status text

## 3. Primary Personas
- front-office advisor
- compliance analyst
- legal reviewer
- risk manager
- operations user
- administrator
- auditor

## 4. Information Architecture
- Overview
- Regulatory Watch
- Rule Review
- Case Queue
- Case Workspace
- Impact and Alerts
- Audit Timeline
- Administration

## 5. Core Screen Definitions

### 5.1 Overview
Purpose:
- surface workload, risk, pending approvals, and source health

Key components:
- KPI row for active workflows, pending approvals, critical alerts, SLA breaches
- workflow board for running multi-agent jobs
- live activity rail for streamed workflow and agent events
- critical-alert panel for newly effective or blocking rule changes
- source-health panel for failed fetches and parser drift

### 5.2 Regulatory Watch
Purpose:
- let compliance users inspect newly detected regulatory updates

Key components:
- jurisdiction and regulator filters
- update list with severity, confidence, effective date, and workflow status
- detail drawer with AI summary, obligation changes, citations, and attachments
- action rail for mark relevant, escalate, compare versions, and open candidate rule

### 5.3 Rule Review
Purpose:
- support maker-checker review before production rule activation

Key components:
- candidate-rule list grouped by severity and effective date
- source citation panel
- delta comparison against current active rule
- conflict explanation panel
- interrupt card for approve, reject, request revision, and resume context
- decision controls for approve, reject, or request revision

### 5.4 Case Queue
Purpose:
- manage submitted investment proposals and reviewer workload

Key components:
- queue filters by market, product, advisor, SLA, and risk level
- case status chips for proceed, conditional, escalated, rejected
- missing evidence indicators

### 5.5 Case Workspace
Purpose:
- provide a single reviewer workspace for proposal facts, active rules, risk findings, and document drafts

Key components:
- case summary header
- jurisdiction applicability panel
- risk factors and control gaps
- generated memo and checklist tabs
- live reasoning and interrupt panel for streamed progress, clarification requests, and reviewer replies
- evidence timeline and reviewer comments

### 5.6 Impact and Alerts
Purpose:
- show how newly approved rules affect existing books of business

Key components:
- impact metrics and severity distribution
- affected portfolio and case tables
- remediation task list
- acknowledgement and owner controls

### 5.7 Audit Timeline
Purpose:
- reconstruct the end-to-end lifecycle of one regulatory update, rule version, or case

Key components:
- timeline of workflow steps, agent outputs, and reviewer actions
- immutable evidence links
- model and prompt version metadata

## 6. Interaction Model
- every long-running workflow exposes current stage, elapsed time, last event, and blocking dependency
- every material recommendation exposes confidence, citations, and approval state
- every alert links back to the source update, affected rule delta, and impacted entities
- every approval action requires rationale capture when overriding the system recommendation
- AG-UI is the preferred live interaction protocol for reviewer workbench and case workspace sessions, while REST remains the default contract for list views and dashboard snapshots
- streamed events must include workflow stage changes, agent handoffs, approval interrupts, tool activity, and resume outcomes in a form the UI can render directly
- when a workflow pauses for human input, the UI must resume the same thread rather than creating a disconnected follow-up task view
- shared state updates should drive structured panels such as draft memo progress, remediation task previews, and other workbench artifacts

## 7. Visual System

### 7.1 Layout
- fixed left navigation for primary modules
- top bar for search, notifications, jurisdiction scope, and user context
- multi-column content zones for summary, detail, and evidence

### 7.2 Component Set
- metric cards
- workflow status board
- live event rail
- evidence panel
- citation drawer
- approval action bar
- interrupt response card
- tool activity drawer
- comparison table
- alert feed
- audit timeline rail

### 7.3 State Treatment
- critical: blocking rule, immediate remediation, sanctions-like impact
- high: near-term effective-date or hard reviewer dependency
- medium: review needed but not blocking
- low: informational or horizon-scanning change

## 8. Screen-to-Data Contract Mapping
- Overview -> `GET /api/dashboard/overview`
- Workflow board -> `GET /api/workflows/{workflowRunId}`
- Regulatory Watch -> `GET /api/regulatory/updates`, `GET /api/regulatory/updates/{updateId}`
- Rule Review -> `GET /api/reviews/candidate-rules`, `GET /api/reviews/candidate-rules/{candidateRuleId}`, `POST /decision`
- Case Queue and Workspace -> `GET /api/cases`, `GET /api/cases/{caseId}`
- Impact and Alerts -> `GET /api/impact/summary`
- Audit Timeline -> `GET /api/audit/entities/{entityType}/{entityId}`

### 8.1 Target Live Interaction Contract
- Reviewer Workbench live sessions -> AG-UI endpoint mounted on FastAPI for workflow streaming, approval interrupts, and resume actions
- Case Workspace live sessions -> AG-UI endpoint mounted on FastAPI for thread-scoped assessment workflow interaction
- Dashboard and queue screens remain REST-first and consume persisted projections rather than depending on live AG-UI sessions

## 9. Figma and Build Guidance
- maintain a single component inventory shared across dashboard and case screens
- design cards to support dense compliance content rather than marketing-style whitespace
- expose citations, effective dates, and jurisdiction tags as first-class UI elements
- keep approval controls sticky when a reviewer scrolls through evidence
- model live workflow surfaces around AG-UI event types so progress, tool activity, and interrupts map cleanly to reusable components
- design mobile behavior for lightweight monitoring only; approval work remains desktop-first

## 10. Deliverables
The authoritative UI deliverables are:
- this document
- design token assets such as `figma-design-tokens.json`
- implemented frontend screens under `frontend/src`
