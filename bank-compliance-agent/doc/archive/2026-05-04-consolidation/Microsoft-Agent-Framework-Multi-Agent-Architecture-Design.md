# Microsoft Agent Framework Multi-Agent Architecture Design

## Project
Autonomous Cross-Border Investment Compliance Agent

## 1. Document Purpose
This document defines a target architecture for implementing the bank's cross-border investment compliance platform on top of Microsoft Agent Framework. The architecture is designed to support:

- multi-agent orchestration for regulatory monitoring and compliance review
- deterministic workflow control for auditability
- real-time visual progress tracking
- human-in-the-loop approvals for high-risk actions
- rule lifecycle governance
- operational observability for compliance, legal, and engineering teams

## 2. Architecture Principles

### 2.1 Workflow-first, Agent-where-needed
The process for regulatory monitoring, extraction, review, and publication is largely well-defined. Therefore, the primary orchestration layer should use Agent Framework Workflows, while specialized AI agents should be embedded only in steps that require reasoning, legal interpretation, summarization, or conflict resolution.

### 2.2 Human-controlled activation
The architecture must never allow an LLM to activate production compliance rules without governance controls. AI can recommend, draft, classify, and explain. Human reviewers remain responsible for approval and activation.

### 2.3 Event-driven transparency
Every workflow step should emit progress and domain events so business users can see where a case or regulatory update currently stands.

### 2.4 Separation of reasoning and policy enforcement
Agents interpret and propose; rules engines and governance services enforce.

## 3. Why Microsoft Agent Framework Fits This Use Case
Microsoft Agent Framework is a good fit because it combines:

- agents for tool use and reasoning
- graph-based workflows for explicit multi-step execution
- sessions for stateful multi-turn execution
- context providers for memory and dynamic context injection
- middleware for cross-cutting concerns such as logging, security, and approval interception
- MCP integration for controlled tool access
- workflow events and streaming for execution visibility
- AG-UI integration for real-time web-based agent interfaces

## 4. Recommended Technology Stack

### 4.1 Core Runtime
- `.NET 8`
- `Microsoft Agent Framework (.NET)`
- `Azure OpenAI` or `Microsoft Foundry` model hosting
- `Microsoft.Extensions.AI`

### 4.2 Application and Integration
- `ASP.NET Core` for API and AG-UI server
- `Azure Service Bus` for async work queues
- `Azure Functions` or worker services for fetch and parse jobs
- `Azure API Management` for controlled MCP and external API access

### 4.3 Data and Search
- `Azure SQL Database` for workflow, rule, and audit metadata
- `Azure Blob Storage` for raw and normalized regulatory documents
- `Foundry IQ` for regulatory knowledge indexing, retrieval, and grounded search
- `Azure Cache for Redis` for active session and hot rule cache

### 4.4 Observability and UI
- `OpenTelemetry`
- `Azure Monitor Application Insights`
- `AG-UI`
- `React` dashboard client

## 5. Target Multi-Agent Model

## 5.1 Primary Agents

### `Supervisor Agent`
Role:
- top-level case coordinator
- chooses which workflow or sub-agent path to trigger
- synthesizes final case summary for reviewers

### `Regulatory Monitoring Agent`
Role:
- evaluates newly fetched regulatory content
- identifies whether content is material to cross-border investment compliance
- emits relevance and priority assessment

### `Legal Reasoning Agent`
Role:
- interprets regulatory text
- extracts obligations, prohibitions, exceptions, and conditions
- produces citation-backed explanations

### `Rule Mapping Agent`
Role:
- maps extracted obligations into the bank's normalized rule schema
- proposes rule families, applicability dimensions, and activation scope

### `Conflict Resolution Agent`
Role:
- compares cross-jurisdiction rules
- identifies rule conflicts, internal-policy conflicts, and ambiguous precedence
- recommends escalation paths

### `Impact Analysis Agent`
Role:
- estimates which products, clients, cases, and portfolios are affected
- drafts remediation and review actions

### `Document Generation Agent`
Role:
- generates compliance memos, review notes, summaries, and management reports

### `Progress and Explanation Agent`
Role:
- converts technical workflow state into business-readable progress updates
- powers dashboard summaries and stakeholder notifications

## 5.2 Deterministic Executors
Not every step should be an agent. The following should be deterministic workflow executors:

- source scheduling
- fetching and downloading
- hash comparison and delta detection
- document normalization
- document metadata extraction
- storage persistence
- rule version activation
- alert dispatch
- audit logging

## 6. Recommended Orchestration Model

## 6.1 Main Pattern
Use `Workflow` as the primary orchestration graph, with `Agents in Workflows` for reasoning-heavy nodes.

This gives the bank:
- explicit control over execution order
- stable checkpointing and resumability
- clearer auditability
- the ability to emit progress events at every stage

## 6.2 Pattern Usage by Scenario

### Sequential orchestration
Use for the main regulatory processing pipeline:
`fetch -> normalize -> classify -> extract -> map -> review -> publish -> impact -> alert`

### Concurrent orchestration
Use when one regulatory update must be analyzed across:
- multiple jurisdictions
- multiple product lines
- multiple client classifications

### Handoff orchestration
Use when:
- confidence is low
- a conflict exists
- escalation to legal or compliance reviewer is required

### Group chat or magentic orchestration
Use only for complex advisory reasoning, such as:
- new-market entry analysis
- conflicting regulator interpretations
- strategy recommendations for remediation

This pattern should not be the default for operational rule ingestion because it is harder to govern.

## 7. End-to-End Architecture

```mermaid
flowchart LR
    A["Regulatory Websites / Official Sources"] --> B["Source Registry"]
    B --> C["Agent Framework Workflow Orchestrator"]
    C --> D["Deterministic Executors"]
    C --> E["Specialized Agents"]
    D --> F["Raw Document Store"]
    D --> G["Normalized Document Store"]
    E --> H["Rule Candidate Store"]
    E --> I["Case Explanation Store"]
    H --> J["Rule Governance Service"]
    J --> K["Rule Version Store"]
    K --> L["Compliance Decision Engine"]
    K --> M["Impact Analysis Service"]
    M --> N["Alerting Service"]
    C --> O["Workflow Event Stream"]
    O --> P["AG-UI Server"]
    P --> Q["Operations Dashboard"]
    P --> R["Reviewer Workbench"]
    C --> S["OpenTelemetry / App Insights"]
    J --> T["Human Approval Service"]
    T --> R
    L --> U["Case Management"]
    N --> U
```

## 8. Agent Interaction Architecture

```mermaid
flowchart TD
    A["Supervisor Agent"] --> B["Regulatory Monitoring Agent"]
    B --> C["Legal Reasoning Agent"]
    C --> D["Rule Mapping Agent"]
    D --> E["Conflict Resolution Agent"]
    D --> F["Impact Analysis Agent"]
    F --> G["Document Generation Agent"]
    E --> H["Human Reviewer"]
    F --> H
    G --> I["Progress and Explanation Agent"]
    I --> J["Dashboard / Notifications"]
```

## 9. Regulatory Update Processing Flow

```mermaid
flowchart TD
    A["Source Scheduler"] --> B["Fetch Source Content"]
    B --> C["Detect Material Change"]
    C -->|No| D["Close Run with Audit"]
    C -->|Yes| E["Normalize Document"]
    E --> F["Regulatory Monitoring Agent"]
    F --> G{"Relevant to Cross-Border Investment?"}
    G -->|No| D
    G -->|Yes| H["Legal Reasoning Agent"]
    H --> I["Rule Mapping Agent"]
    I --> J{"Conflict or Low Confidence?"}
    J -->|Yes| K["Conflict Resolution Agent"]
    K --> L["Human Review Queue"]
    J -->|No| M["Create Candidate Rule"]
    L --> M
    M --> N["Rule Governance Approval"]
    N --> O{"Approved?"}
    O -->|No| P["Reject / Archive with Rationale"]
    O -->|Yes| Q["Publish Rule Version"]
    Q --> R["Run Impact Analysis"]
    R --> S["Create Alerts / Tasks / Progress Updates"]
```

## 10. Visual Progress and Monitoring Design

## 10.1 Why AG-UI
AG-UI should be used as the interaction and visualization layer because it supports:
- real-time streaming
- session management
- shared state synchronization
- human-in-the-loop approvals
- progress updates for long-running operations
- custom UI components driven by agent actions

## 10.2 Dashboard Views

### `Regulatory Watch Console`
Shows:
- source status by regulator and jurisdiction
- last fetch time
- failed source runs
- change volume by day
- high-priority regulatory updates

### `Workflow Progress Board`
Shows:
- active workflow runs
- current stage
- running agent
- elapsed time
- pending human approvals
- blocked and failed runs

### `Rule Governance Board`
Shows:
- candidate rules awaiting review
- approved but not yet effective rules
- active rules by jurisdiction
- version history and supersession chain

### `Impact Dashboard`
Shows:
- affected proposals
- affected active portfolios
- impacted jurisdictions
- pending remediation items
- alert severity distribution

### `Audit Timeline View`
Shows:
- end-to-end event timeline for one regulatory update or case
- documents used
- agent outputs
- reviewer actions
- final publication event

## 10.3 Progress Event Model
Use workflow built-in events plus custom domain events.

### Built-in workflow events to surface
- `WorkflowStartedEvent`
- `ExecutorInvokedEvent`
- `ExecutorCompletedEvent`
- `AgentResponseUpdateEvent`
- `RequestInfoEvent`
- `SuperStepCompletedEvent`
- `WorkflowOutputEvent`
- `WorkflowErrorEvent`

### Custom domain events to add
- `SourceFetched`
- `MaterialChangeDetected`
- `DocumentNormalized`
- `RelevanceConfirmed`
- `ObligationExtracted`
- `RuleCandidateCreated`
- `RuleApprovalRequested`
- `RuleVersionPublished`
- `ImpactAnalysisCompleted`
- `AlertDispatchCompleted`

## 10.4 Progress State Model

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> fetching
    fetching --> normalizing
    normalizing --> screening
    screening --> extracting
    extracting --> mapping
    mapping --> review_pending
    review_pending --> approved
    review_pending --> rejected
    approved --> publishing
    publishing --> impact_analysis
    impact_analysis --> alerts_sent
    alerts_sent --> completed
    rejected --> completed
    fetching --> failed
    normalizing --> failed
    screening --> failed
    extracting --> failed
    mapping --> failed
    review_pending --> failed
    publishing --> failed
    impact_analysis --> failed
```

## 11. Human-in-the-Loop Design

## 11.1 Mandatory Approval Scenarios
- sanctions-related rule changes
- FX and capital-control changes
- low-confidence legal interpretation
- multi-jurisdiction conflicts
- new prohibition or market-access restriction
- rule changes with portfolio-wide impact

## 11.2 Approval Mechanics
Use approval-required tool patterns so that:
- the workflow pauses before sensitive action execution
- AG-UI displays reviewer approval tasks
- the reviewer's decision returns to the workflow
- the workflow resumes with an approved or rejected path

## 12. Context and Memory Design

## 12.1 Session Scope
Use Agent Framework sessions for:
- one regulatory update processing run
- one compliance case review
- one remediation cycle

## 12.2 Context Providers
Use context providers to inject:
- jurisdiction taxonomy
- product taxonomy
- current active rules
- internal policy overlays
- reviewer role and permissions
- case-specific data

## 13. Middleware Design

### `Observability Middleware`
- attaches correlation IDs
- emits trace spans and metrics
- records model and prompt versions

### `Security and Entitlement Middleware`
- validates user role
- filters tool access by role and market
- masks restricted data

### `Approval Middleware`
- intercepts approval-required functions
- converts approvals into AG-UI client interactions

### `Prompt and Citation Middleware`
- injects citation requirements
- prevents unsupported rule publication output

## 14. Persistence and Core Data Stores

### Operational Metadata
- workflow run status
- agent run status
- source health
- human approvals

### Content and Search
- raw HTML / PDF / DOC files
- normalized text
- extracted obligations
- searchable regulatory corpus

### Governance
- candidate rules
- rule versions
- approval history
- override history

## 15. Recommended Service Boundaries

### `orchestration-service`
Hosts Agent Framework workflows and top-level coordination.

### `agent-service`
Hosts reusable specialized agents.

### `registry-service`
Serves source registry and fetch policy.

### `document-service`
Handles normalization, storage, and search indexing.

### `rule-governance-service`
Handles candidate rule lifecycle and activation.

### `impact-service`
Evaluates downstream impact and remediation scope.

### `ui-gateway`
Hosts AG-UI server, dashboard APIs, and event streaming.

## 16. Deployment Architecture

```mermaid
flowchart LR
    A["Users: Compliance / Legal / Ops"] --> B["React Dashboard + AG-UI Client"]
    B --> C["UI Gateway"]
    C --> D["Orchestration Service"]
    D --> E["Agent Service"]
    D --> F["Registry Service"]
    D --> G["Document Service"]
    D --> H["Rule Governance Service"]
    D --> I["Impact Service"]
    D --> J["Service Bus"]
    G --> K["Blob Storage"]
    G --> L["Foundry IQ"]
    H --> M["Azure SQL"]
    I --> M
    D --> N["Application Insights"]
    E --> O["Azure OpenAI / Foundry Models"]
    E --> P["MCP Tools / Internal APIs"]
    F --> Q["source-registry.json"]
```

## 17. Implementation Roadmap

### Phase 1
- implement source registry and deterministic ingestion workflow
- implement Regulatory Monitoring Agent and Legal Reasoning Agent
- implement candidate rule creation and reviewer workbench
- implement AG-UI progress board

### Phase 2
- add Rule Mapping Agent, Conflict Resolution Agent, and Impact Analysis Agent
- add active rule publication and downstream alerting
- add OpenTelemetry dashboards and SLA metrics

### Phase 3
- add market expansion packs by jurisdiction
- add portfolio remediation workflows
- add executive reporting and trend analytics

## 18. Key Recommendation
For this banking use case, do not build a free-form multi-agent swarm. Build a governed workflow-centric system where:

- the workflow graph owns execution control
- specialized agents own reasoning-heavy tasks
- AG-UI owns real-time progress and approval experience
- OpenTelemetry owns engineering observability
- governance services own rule activation

This architecture gives the bank a practical balance of autonomy, control, traceability, and operational visibility.
