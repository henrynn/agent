# Requirements and Scope Baseline

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Document Purpose
This document is the authoritative requirements baseline for the BankCompliance program. It replaces the earlier standalone requirements, watchlist research, monitoring design, and source-registry narrative documents with one implementation-facing scope definition.

The target product is a multi-agent compliance platform that continuously monitors regulations, interprets legal changes with citations, assesses investment proposals, generates draft compliance documentation, and alerts stakeholders when live portfolios or pending deals are affected.

## 2. Business Goal
Enable the bank to launch and govern cross-border investment activity in at least five Asia-focused markets without scaling legal and compliance headcount linearly.

Primary outcomes:
- reduce first-pass compliance review time from two weeks to two business days
- reduce avoidable regulatory violations through continuous monitoring and earlier escalation
- increase cross-border deal throughput by making jurisdiction navigation faster and more consistent
- lower legal review cost by automating the first-pass evidence package and draft documentation
- expand advisor confidence in new markets through governed AI guidance rather than ad hoc interpretation

## 3. Assumed Business Scenario
The solution is designed for a regional bank or wealth platform that distributes or books cross-border investment products through multiple legal entities in Asia-Pacific.

Assumed Phase 1 market scope:
- Hong Kong
- Singapore
- Mainland China
- Japan
- India
- Australia
- UAE financial centres where relevant to Asia booking and distribution flows

Representative transaction types:
- distribution of offshore structured notes to local investors
- discretionary portfolio onboarding for accredited or professional investors
- cross-border fund distribution and private placement
- booking-entity changes triggered by prudential, FX, or disclosure constraints

## 4. In-Scope User Roles
- Front-office advisor: submits investment proposals and reviews guidance
- Compliance analyst: validates findings, handles exceptions, and routes approvals
- Legal reviewer: resolves ambiguity, conflicts, or novel market interpretations
- Risk manager: reviews risk scoring, recurring control gaps, and exposure concentration
- Operations user: executes remediation, document packaging, and recordkeeping
- Administrator: manages source coverage, rule taxonomies, thresholds, and entitlements
- Auditor: reconstructs evidence, approvals, and model outputs end to end

## 5. Functional Requirements

### 5.1 Regulatory Monitoring
The platform shall:
- monitor official regulatory and supervisory sources by jurisdiction, regulator, and topic
- detect new, changed, withdrawn, and superseded regulatory content
- preserve the original source payload, effective date, language, and fetch lineage
- prioritize sanctions, AML, prudential blocking rules, and capital-control updates on a fast path
- support configurable polling cadence, parser strategy, and source health controls

### 5.2 Legal Reasoning and Rule Structuring
The platform shall:
- interpret regulatory text with source citations and confidence scores
- distinguish obligations, prohibitions, thresholds, conditions, disclosures, approvals, and exceptions
- map extracted content into a normalized internal rule model
- preserve links between original-language text, translated working text, and final reasoning output
- escalate low-confidence or conflicting interpretations to human review

### 5.3 Investment Proposal Assessment
The platform shall:
- intake transaction facts, client classification, jurisdictions, distribution channel, and booking entity
- determine applicable external regulations and internal policy overlays
- identify prohibitions, missing evidence, approval dependencies, and documentation gaps
- assign an explainable compliance risk score
- return one of four outcomes: `proceed`, `proceed_with_conditions`, `escalate`, or `reject`

### 5.4 Document Generation
The platform shall:
- generate draft compliance memos, jurisdiction checklists, risk summaries, and reviewer notes
- support multilingual output with explicit draft labeling until human approval
- embed citations and evidence references in generated artifacts
- maintain template controls by jurisdiction and product line

### 5.5 Portfolio Impact and Alerting
The platform shall:
- evaluate the effect of newly approved rules on open cases, live portfolios, and booked products
- prioritize alerts by severity, effective date, and exposure
- route tasks to compliance, legal, operations, or advisor users
- support acknowledgement, reassignment, escalation, and closure workflows

### 5.6 Governance and Audit
The platform shall:
- enforce maker-checker approval for material rule activation and high-risk recommendations
- record every workflow step, tool call, agent output, reviewer action, and versioned rule change
- support evidence reconstruction for internal audit, model risk, and regulators
- capture model, prompt, translation, and rule-version lineage

### 5.7 Reviewer Interaction and Live Workflow Control
The platform shall:
- stream workflow progress, agent events, approval interrupts, and resumptions to reviewer-facing web clients in real time
- support human-in-the-loop interactions inside the same reviewer thread for approvals, clarification requests, and resume actions
- synchronize structured shared state between client and server for progress views, draft artifacts, and workbench panels
- prefer AG-UI as the protocol layer for Agent Framework-backed live interactions while preserving REST read models for dashboards, list views, reporting, and fallback access

## 6. Cross-Jurisdiction Reconciliation Requirements
This use case depends on handling divergent laws across Asian markets without flattening them into one global rule set.

The platform must therefore:
- maintain jurisdiction-specific rule versions, not a single merged policy table
- encode legal hierarchy: local law, regulator handbook, supervisory guidance, enforcement expectation, internal bank policy
- evaluate applicability across investor type, product type, distribution route, booking entity, and data-residency boundary
- preserve authoritative source language when English is not controlling
- record rule conflicts explicitly rather than hiding them in summary prose
- support country-specific investor-protection requirements such as disclosure wording, suitability evidence, sales restrictions, and licensing prerequisites

Decision rules for conflict handling:
1. A hard prohibition in any mandatory jurisdiction blocks automatic clearance.
2. If multiple jurisdictions apply, the stricter enforceable obligation wins unless legal counsel overrides with rationale.
3. Internal bank policy may be stricter than regulation, but never looser.
4. Translated text may inform reasoning, but approval evidence must retain the authoritative source citation.

## 7. Data Sovereignty and Language Requirements
- public regulatory content and confidential bank data must be stored and processed separately
- case data must remain within the approved jurisdiction or enterprise boundary defined by the bank
- cross-border transfer of confidential client or portfolio data must be policy-controlled
- the system must store original-language source content for Chinese and Japanese materials
- machine translation must be versioned and linked to the source passage it was derived from
- human legal review must be triggered when translation confidence or legal ambiguity falls below threshold

## 8. Non-Functional Requirements
- defensibility over speed: the system must favor governed escalation over aggressive automation
- near-real-time monitoring for critical regulatory sources
- resumable long-running workflows for fetch, parse, review, and impact analysis
- role-based access control and full access logging
- regional deployment support for data residency
- observable execution with workflow state, failure cause, and SLA tracking
- model risk controls including prompt versioning, output logging, and feature kill switches
- protocol-boundary control for live UX so AG-UI adoption does not remove the ability to fall back to REST snapshots if compatibility, governance, or rollout constraints require it

## 9. Phase Definition

### 9.1 Phase 1
- official-source monitoring for the Asia Core markets plus a limited Global Overlay
- candidate-rule generation with human approval before production activation
- proposal assessment for a constrained set of product families
- draft document generation
- impact analysis for open cases and selected live portfolios

### 9.2 Out of Scope for Phase 1
- fully autonomous legal sign-off
- regulator submission automation across all jurisdictions
- replacement of existing KYC, sanctions screening, or AML transaction monitoring systems
- investment advice or portfolio optimization

## 10. Source Coverage Baseline
The source registry assets in [`source-registry.json`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\source-registry.json) and [`source-registry.csv`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\source-registry.csv) remain the executable inventory for crawlers and schedulers. Their design intent is now governed by this document.

The source registry is organized into two coverage groups:
- `Asia Core`: Hong Kong, Singapore, Japan, Mainland China, Australia, India, UAE DIFC, and UAE ADGM
- `Global Overlay`: FATF, IOSCO, BCBS/BIS, and OECD as cross-market standards and reporting overlays

Required source domains in Phase 1:
- securities and investment-product regulation
- banking prudential and licensing regulation
- AML/CFT and sanctions
- FX and capital controls
- data sovereignty, privacy, data residency, and cross-border transfer regulation
- international standards and policy bodies used as overlays, not as the primary market scope

Required Asia Core regulatory coverage:
- Hong Kong: SFC, HKMA, PCPD
- Singapore: MAS, PDPC
- Japan: JFSA, PPC
- Mainland China: CSRC, SAFE, PBOC, NFRA, CAC
- Australia: ASIC, APRA, AUSTRAC, OAIC
- UAE financial centres where relevant: DFSA, DIFC data protection authority, FSRA, ADGM Office of Data Protection

Required source principles:
- official-source first
- Asia-first coverage before expansion to non-Asia markets
- monitor by topic, not only by country homepage
- capture effective dates, not just publish dates
- store original language plus translation lineage
- support fast-path handling for blocking changes
- treat data-sovereignty obligations as first-class compliance inputs, not secondary metadata

## 11. Acceptance Criteria
The architecture and implementation are acceptable only if they:
- are multi-agent by design, not a single-agent wrapper around a workflow
- use Python as the backend implementation language
- use Microsoft Agent Framework as the orchestration and agent runtime foundation
- support AG-UI-compatible live reviewer interaction for streaming, interrupts, and shared-state UX where real-time workflow control is required
- preserve human approval for high-risk decisions and all production rule activation
- support at least five Asia-focused markets with jurisdiction-aware controls
- provide source-cited reasoning, auditable lineage, and portfolio impact analysis

## 12. Traceability to Core Design Documents
This requirements baseline is implemented by:
- [`System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md)
- [`Detailed-Technical-Design-Microsoft-Agent-Framework.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\Detailed-Technical-Design-Microsoft-Agent-Framework.md)
- [`UX-UI-Design-Spec-BankComplianceAgent.md`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\UX-UI-Design-Spec-BankComplianceAgent.md)
