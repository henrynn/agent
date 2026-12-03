# Monitoring and Rule Update Solution Design

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Objective
This document defines a practical solution design for continuously monitoring regulatory websites, extracting rule changes, validating impact, and publishing updated compliance rules into the bank's cross-border investment compliance workflow.

The design goal is not just to detect new content. It is to create a controlled pipeline that transforms regulatory updates into auditable, jurisdiction-aware, and operationally usable compliance rules.

## 2. Design Principles
- Official-source first: only official regulator and government sources can create authoritative rule changes.
- Human-controlled publishing: AI may detect and draft rules, but production rule activation must be subject to review controls.
- Jurisdiction-aware interpretation: rules must remain tied to market, regulator, language, and effective date.
- Evidence-backed reasoning: every derived rule must retain source traceability.
- Fast-path for critical changes: sanctions, AML high-risk lists, and capital control changes require accelerated processing.
- Safe degradation: if extraction confidence is low, the pipeline should escalate rather than silently publish weak rules.

## 3. Target Outcomes
- Detect regulatory change continuously across selected jurisdictions.
- Classify whether each update is relevant to cross-border investment compliance.
- Extract normalized obligations, prohibitions, thresholds, approvals, and disclosure requirements.
- Compare new obligations with the current ruleset and identify additions, amendments, and retirements.
- Trigger impact analysis against products, client types, jurisdictions, and active portfolios.
- Push approved rule changes into the compliance decision engine and alert workflows.

## 4. End-to-End Process

### 4.1 Stage 1: Source Monitoring
The system polls or subscribes to source pages defined in the source registry. It captures:

- page HTML
- linked detail pages
- linked attachments such as PDF, DOC, XLS, ZIP
- update timestamps
- content fingerprint or hash

### 4.2 Stage 2: Change Detection
The system compares newly fetched content with the last accepted version and identifies:

- new document
- modified document
- withdrawn or superseded document
- metadata-only update
- attachment change

Only materially changed content should enter the extraction pipeline.

### 4.3 Stage 3: Content Normalization
The system converts raw documents into normalized text blocks with:

- title
- source URL
- regulator
- jurisdiction
- language
- publish date
- effective date
- document type
- section headings
- paragraph boundaries
- attachment lineage

### 4.4 Stage 4: Relevance Screening
A first-pass classifier determines whether the content is relevant to:

- cross-border investment product issuance
- product distribution
- investor classification or suitability
- disclosure and documentation
- AML/CFT
- sanctions
- foreign exchange or capital control
- bank booking or prudential requirements

Non-relevant content is retained for audit but not pushed to rule drafting.

### 4.5 Stage 5: Obligation Extraction
The extraction engine identifies and structures:

- obligation
- prohibition
- conditional requirement
- threshold
- eligibility requirement
- filing or reporting duty
- disclosure wording requirement
- approval dependency
- implementation deadline

Each extracted statement must retain a citation to the source passage.

### 4.6 Stage 6: Rule Mapping
Extracted obligations are mapped into a normalized internal rule schema, for example:

- jurisdiction
- regulator
- legal basis
- regulated actor
- product type
- client type
- trigger condition
- required action
- prohibited action
- threshold
- effective date
- evidence reference

### 4.7 Stage 7: Rule Delta Analysis
The system compares candidate rules with the currently active ruleset and determines:

- net new rule
- amendment to an existing rule
- clarification only
- retired or superseded rule
- conflict with internal policy
- conflict with another jurisdiction's rule

### 4.8 Stage 8: Human Review and Approval
Candidate changes are routed by priority:

- `Critical`: sanctions, high-risk jurisdiction, major AML, capital control, immediate prohibition
- `High`: product distribution restriction, investor eligibility change, licensing change
- `Medium`: disclosure or documentation change, procedural reporting update
- `Low`: interpretive clarification or consultation-only content

High-confidence low-risk changes may be pre-approved for draft publication, but authoritative production activation should follow approval rules.

### 4.9 Stage 9: Rule Publication
Approved rules are published into:

- compliance decision engine
- case management workflows
- alerting engine
- document generation templates
- audit repository

### 4.10 Stage 10: Impact and Alerting
After publication, the system runs impact analysis against:

- open investment proposals
- active portfolios
- booked products
- client segments
- jurisdiction coverage
- existing compliance exceptions

It then raises alerts, tasks, or remediation actions.

## 5. Reference Architecture

## 5.1 Source Registry Layer
Stores regulator, sections, fetch schedule, language, parser type, and priority.

## 5.2 Ingestion Layer
Handles web crawling, downloads, retries, anti-duplication, attachment retrieval, and source health monitoring.

## 5.3 Document Processing Layer
Handles HTML parsing, PDF extraction, OCR fallback, language detection, translation support, and structural segmentation.

## 5.4 Regulatory Intelligence Layer
Handles relevance classification, obligation extraction, legal reasoning support, rule normalization, and confidence scoring.

## 5.5 Rule Governance Layer
Handles rule versioning, reviewer assignment, approval workflow, override logging, and effective-date control.

## 5.6 Compliance Consumption Layer
Feeds the rule engine, case workflow, alerting, dashboarding, and document generation services.

## 6. Suggested Data Model

### 6.1 Source Registry
- `source_id`
- `regulator_name`
- `jurisdiction`
- `section_name`
- `section_url`
- `priority`
- `fetch_frequency`
- `parse_type`
- `language`
- `owner_team`
- `is_active`

### 6.2 Regulatory Document
- `document_id`
- `source_id`
- `title`
- `document_url`
- `publish_date`
- `effective_date`
- `document_type`
- `language`
- `content_hash`
- `status`
- `supersedes_document_id`

### 6.3 Extracted Obligation
- `obligation_id`
- `document_id`
- `jurisdiction`
- `regulator`
- `actor_type`
- `product_type`
- `client_type`
- `condition`
- `required_action`
- `prohibited_action`
- `threshold_value`
- `effective_date`
- `confidence_score`
- `citation_span`

### 6.4 Rule Record
- `rule_id`
- `rule_family`
- `jurisdiction`
- `legal_basis`
- `normalized_logic`
- `status`
- `version`
- `approval_status`
- `reviewer_id`
- `activation_date`
- `retirement_date`

## 7. Source Monitoring Strategy

### 7.1 Frequency Strategy
- Every 2 hours: sanctions lists, OFAC actions, other emergency or blocking sources
- Every 4 to 6 hours: final rules, circulars, rulemaking, binding notices
- Daily: consultations, guidance, Q&A, supervisory expectations
- Weekly: speeches, thematic reports, horizon scanning material

### 7.2 Fetch Strategy
- Use conditional requests where supported.
- Use content hash comparison to avoid unnecessary reprocessing.
- Retrieve both list pages and linked detail pages.
- Download linked attachments and preserve their relationship to the parent notice.

### 7.3 Reliability Controls
- Retry with exponential backoff.
- Detect source structure changes.
- Raise source-health alerts when a monitored page fails repeatedly.
- Maintain manual fallback collection for mission-critical sources.

## 8. Parsing and Extraction Strategy

### 8.1 Parser Selection
- `HTML parser` for structured news, circular, and notice pages
- `Attachment parser` for PDF, Word, Excel, and ZIP bundles
- `Legal text parser` for legislative pages and consolidated law texts
- `FAQ/Q&A parser` for interpretive guidance pages
- `Sanctions feed parser` for designation lists and update feeds

### 8.2 Extraction Method
For each accepted document, the system should perform:

1. Structural segmentation
2. Metadata extraction
3. Legal trigger sentence detection
4. Obligation and prohibition extraction
5. Effective-date extraction
6. Affected actor and product mapping
7. Confidence scoring

### 8.3 Translation Handling
- Preserve original-language content as the source of record.
- Generate working translations for analysis.
- Mark translated passages with confidence and reviewer status.
- Require human review for production use when legal nuance is material.

## 9. Rule Update Workflow Design

### 9.1 Candidate Rule Creation
Each material change creates a candidate rule package containing:

- source metadata
- summarized change description
- extracted obligations
- rule delta against the current ruleset
- impacted products and jurisdictions
- suggested severity
- reviewer recommendation

### 9.2 Review Queue Rules
- `Critical` items go to compliance operations and legal immediately.
- `High` items route to jurisdiction-aligned compliance owners.
- `Medium` items route to standard analyst review.
- `Low` items may be batched for periodic review.

### 9.3 Approval Modes
- `Advisory only`: update guidance text, no rule activation
- `Draft active`: visible for case review but not auto-decisioning
- `Production active`: enforceable in the decision engine
- `Deprecated`: retained only for historical audit

### 9.4 Effective-Date Management
The system should support:

- future-dated activation
- same-day emergency activation
- dual-run comparison before go-live
- automatic retirement of superseded rules

## 10. Compliance Impact Analysis Design

### 10.1 Impact Dimensions
Each published change should be tested against:

- product taxonomy
- distribution channel
- customer or investor classification
- domicile and booking entity
- issuer jurisdiction
- intermediary usage
- disclosure package
- approval matrix

### 10.2 Impact Outputs
- affected in-flight cases
- affected active portfolios
- affected document templates
- required remediation tasks
- re-review queue
- management summary

## 11. Alerting Design

### 11.1 Alert Types
- `Immediate block`: sanctions or prohibited-activity change
- `Mandatory review`: rule change affecting current business
- `Upcoming deadline`: effective date approaching
- `Interpretive update`: guidance or FAQ changed
- `Source issue`: crawler/parser failure on priority source

### 11.2 Alert Routing
- Front office: proposal-level restrictions and required documentation
- Compliance analysts: review tasks and approval items
- Legal: low-confidence or conflict-heavy changes
- Risk management: concentration, jurisdiction, and control trend impacts
- Operations: filing, booking, and remediation actions

## 12. Governance and Control Design

### 12.1 Human-in-the-Loop Control
The system must enforce human review when:

- confidence is below threshold
- multiple jurisdictions conflict
- translation ambiguity is material
- the rule creates a new prohibition or market exit
- client eligibility or investor protection interpretation is uncertain

### 12.2 Model Risk Control
- Track model version and prompt version for every extraction.
- Store reviewer overrides and reasons.
- Periodically sample and validate extracted obligations.
- Measure false positive and false negative rates for rule detection.

### 12.3 Audit Control
- Preserve every document version.
- Preserve every candidate rule version.
- Preserve decision lineage from source to approved rule to downstream alert.
- Preserve who approved, changed, or rejected each rule.

## 13. KPIs
- Source coverage rate across target jurisdictions
- Timeliness of update detection
- Material-change precision
- Obligation extraction accuracy
- Reviewer acceptance rate
- Time from publication to rule activation
- False alert rate
- Number of impacted cases detected automatically

## 14. Recommended Phase 1 Scope

### 14.1 Priority Jurisdictions
- US
- EU
- UK
- Hong Kong
- Singapore
- Japan
- Mainland China

### 14.2 Priority Topics
- sanctions
- AML/CFT
- investor eligibility
- distribution restrictions
- offering and disclosure requirements
- FX and capital controls
- booking and prudential restrictions

### 14.3 Phase 1 Deliverables
- source registry in production form
- ingestion and parsing pipeline for Tier 1 sources
- candidate rule workflow
- reviewer console
- rule publication service
- alerting and impact analysis baseline

## 15. Recommended Implementation Sequence
1. Build the source registry and source-health framework.
2. Implement ingestion for Tier 1 HTML and PDF sources.
3. Add change detection and document normalization.
4. Implement obligation extraction and candidate rule packaging.
5. Add review workflow and audit logging.
6. Connect rule publication to the compliance engine.
7. Add portfolio and case impact analysis.
8. Expand to Tier 2 jurisdictions and more complex source types.

## 16. Final Recommendation
The right operating model is not a simple web crawler feeding a chatbot. It is a governed regulatory intelligence pipeline. The pipeline should continuously monitor official sources, detect material changes, convert them into structured candidate rules, route them through controlled review, and only then publish them into production compliance logic.

That design gives the bank what it actually needs: faster regulatory awareness, consistent first-pass compliance interpretation, and a defensible audit trail for every rule update.
