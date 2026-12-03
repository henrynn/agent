# Security Design for BankCompliance

## 1. Purpose
This document defines the security design baseline for BankCompliance based on the current repository, the implemented Azure deployment model, and the project requirements baseline.

The intent is to describe how BankCompliance protects confidential banking data, governed regulatory evidence, workflow integrity, and reviewer actions across regulatory monitoring, proposal assessment, document generation, and portfolio-impact workflows.

This document is implementation-oriented. It focuses on the current architecture and the controls required to move the platform from pilot-ready operation toward a production-grade security posture.

## 2. Security Objectives
BankCompliance security design is driven by the following objectives:

- protect confidential case, client, and portfolio data from unauthorized access, disclosure, or cross-boundary movement
- preserve integrity of candidate rules, approved rules, workflow state, reviewer actions, and audit evidence
- ensure high-risk compliance outcomes cannot be activated or cleared without governed human approval
- maintain separation between public regulatory content and confidential bank data
- provide traceable, reviewable evidence for internal audit, model governance, and regulator-facing reconstruction
- reduce the blast radius of model, retrieval, integration, and workflow failures through deterministic controls and kill switches

## 3. Security Scope
This design applies to:

- frontend reviewer workbench in `frontend/`
- FastAPI backend and AG-UI session endpoints in `backend/app/`
- workflow and agent execution paths for regulatory update, proposal assessment, and portfolio impact
- PostgreSQL-backed runtime state and demo fallback runtime where still enabled
- Azure Container Apps deployment, managed identity, Key Vault, storage accounts, Application Insights, and optional Azure OpenAI integration under `infra/azure/`

## 4. Security Assumptions and Constraints

### 4.1 Business and Regulatory Constraints
- the system operates in a regulated banking context and must favor defensibility over automation speed
- public regulatory content and confidential bank data must be stored and processed separately
- confidential case data must remain within approved enterprise and regional boundaries
- authoritative source language, translation lineage, prompt version, model version, and rule-version lineage must remain reconstructable
- hard prohibitions and high-risk recommendations require governed escalation and maker-checker approval

### 4.2 Current Technical Constraints
- the current hosted implementation still supports password-based pilot authentication and has not yet completed Microsoft Entra federation hardening
- AG-UI support is session-oriented and fallback-first rather than a full browser-push live transport
- scheduler execution currently runs as a sidecar container in the backend Container App
- some reasoning paths still use deterministic fallback logic while production retrieval and agent-runtime hardening continue to evolve

These constraints are explicitly accounted for in the control design below. They are not treated as acceptable end-state controls for full production.

## 5. Security Design Principles
- deny by default at the API boundary; grant least privilege by role and business function
- separate deterministic control functions from agent reasoning functions
- treat public regulatory data, confidential business data, and telemetry as separate security domains
- prefer platform identity over embedded secrets for Azure resource access
- preserve auditable lineage for every governed workflow decision
- use feature flags and rollback paths to contain risk from live agent, retrieval, and AG-UI capabilities
- avoid using observability systems as uncontrolled replicas of confidential data or raw legal evidence

## 6. Assets and Data Classification

### 6.1 Protected Assets
- case submissions, client classification, booking-entity details, reviewer notes, and portfolio-impact results
- candidate rules, approved rules, rule deltas, and legal reasoning outputs
- workflow state, AG-UI session state, resume tokens, and interrupt metadata
- authentication material, session secrets, database connection strings, webhook URLs, and cloud resource credentials
- prompt versions, model versions, retrieval traces, translation lineage, and audit timelines

### 6.2 Data Classes
| Data Class | Examples | Security Posture |
|---|---|---|
| Public regulatory data | regulator source pages, published circulars, public handbooks | may be stored separately from confidential data; integrity and provenance still required |
| Confidential bank data | case facts, live portfolios, risk notes, reviewer actions, alert ownership | strict access control, regional boundary control, audit logging, and minimized telemetry |
| Governed evidence | citations, translation lineage, prompt/model lineage, approval records, audit events | immutable or append-oriented handling, strict integrity, long retention |
| Operational telemetry | logs, traces, metrics, alerts | operational retention only; no raw confidential payloads by default |
| Secrets and identity material | session secret, DB connection string, webhook endpoints | externalized secret management and controlled access |

## 7. Trust Boundaries

### 7.1 Primary Trust Zones
1. Reviewer client zone: browser-based UI for authenticated internal users.
2. Application control plane: FastAPI APIs, AG-UI endpoints, workflow orchestration, authorization, and audit capture.
3. Agent and retrieval zone: reasoning modules, Foundry IQ gateway, optional Azure OpenAI calls, and translation or retrieval traces.
4. Data zone: PostgreSQL, public regulatory storage, confidential regional storage, and audit persistence.
5. Platform integration zone: Key Vault, managed identity, telemetry backends, and notification endpoints.

### 7.2 Critical Boundary Crossings
- browser to API boundary for authentication, role enforcement, and session handling
- workflow to agent boundary where non-deterministic reasoning must not bypass deterministic controls
- application to storage boundary where public and confidential data must remain separated
- application to Azure platform boundary where managed identity and secret retrieval are enforced
- application to telemetry boundary where sensitive content must be redacted or excluded

## 8. Threat Model Summary

### 8.1 Priority Threat Categories
- unauthorized reviewer or operator access to confidential case data or admin functions
- privilege escalation through role spoofing, session tampering, or insecure fallback behavior
- malicious or accidental activation of incorrect rules without required approvals
- prompt injection, source poisoning, or retrieved-content manipulation causing unsafe compliance outputs
- cross-region or cross-jurisdiction data leakage through storage, telemetry, or model prompts
- secret leakage from environment variables, logs, deployment scripts, or container configuration
- integrity loss in workflow state, audit evidence, or approval trails
- denial of service from dependency failures, scheduler instability, or unhealthy sidecar behavior

### 8.2 Security Posture by Threat Type
| Threat | Primary Controls |
|---|---|
| Unauthorized access | authenticated API middleware, role-gated endpoints, session cookies, planned Entra hardening |
| Privilege escalation | server-side identity construction, no client-side role trust, deterministic authorization checks |
| Unsafe rule activation | maker-checker approval, workflow approval steps, audit trail, feature flags |
| Prompt injection / source poisoning | official-source-first registry, source lineage, retrieval traces, human review on low confidence or conflict |
| Data leakage | public/confidential storage separation, regional boundary modeling, telemetry minimization, controlled prompts |
| Secret compromise | Key Vault, managed identity, externalized secrets, secure session cookie settings in hosted environments |
| Audit tampering | persisted audit events, workflow event capture, versioned decision records |
| Availability degradation | scheduler controls, retry paths, fallback drills, operational telemetry, kill switches |

## 9. Identity, Authentication, and Session Security

### 9.1 Current Authentication Design
The current implementation uses a signed `HttpOnly` session cookie for API access. All `/api/*` routes are denied by default except explicit public endpoints for health and authentication bootstrap.

Current control characteristics:
- server-side authentication validates configured users or a bootstrap admin user
- passwords are stored as PBKDF2-HMAC-SHA256 derived hashes with per-user salts in runtime memory
- session tokens are HMAC-signed and include subject, roles, jurisdictions, region, auth mode, and expiration
- session cookies are `HttpOnly`; hosted environments are configured to use `Secure=true`
- session TTL is configurable and defaults to eight hours
- backend authorization derives user identity from the signed cookie rather than trusting client-supplied role headers

### 9.2 Role-Based Access Control
The platform enforces role-based access control at the FastAPI layer. High-impact endpoints are restricted by role, for example:
- regulatory workflow triggering: `compliance-analyst` or `administrator`
- case assessment and decisions: `compliance-analyst`, `legal-reviewer`, or `administrator`
- portfolio impact and alert actions: `risk-manager`, `operations-user`, or `administrator`
- scheduler, feature-flag, and drill endpoints: `administrator`

This design supports least privilege, business-function separation, and administrative isolation.

### 9.3 Authentication Roadmap
Password bootstrap authentication is acceptable for local development and controlled pilot use only. The production target is federated enterprise identity with Microsoft Entra, centralized entitlement, and stronger lifecycle controls.

Required hardening steps for production:
- replace pilot password bootstrap with enterprise SSO and conditional access
- move from static role assignment in environment configuration to enterprise group-based entitlement mapping
- enforce stronger session revocation and administrative break-glass procedures
- align AG-UI session authorization with the same enterprise identity boundary

## 10. Authorization and Workflow Governance

### 10.1 Deterministic Security Gates
The following functions must remain deterministic and must not be delegated to agent reasoning:
- access-control enforcement
- rule version activation
- approval capture and reviewer decision persistence
- audit-log persistence
- AG-UI session-auth enforcement
- scheduler dispatch and job execution policy
- Foundry IQ permission and retrieval-policy enforcement

### 10.2 Maker-Checker Controls
The requirements baseline mandates maker-checker approval for material rule activation and high-risk recommendations. The security design enforces this through:
- explicit approval steps in regulatory and assessment workflows
- persisted reviewer decisions linked to workflow and entity identifiers
- no automatic production rule activation without governed approval
- audit capture of workflow steps, tool calls, outputs, and reviewer actions

## 11. Data Protection Design

### 11.1 Data Separation
The architecture requires strict separation between public regulatory data and confidential bank data.

Current design controls:
- separate public regulatory storage and confidential storage accounts in Azure
- confidential storage accounts allocated per configured region boundary
- allowed region configuration propagated into runtime settings
- PostgreSQL used as the durable state store for workflow, case, review, and audit data in Azure-hosted environments

### 11.2 Data Residency and Boundary Control
Because the system handles cross-border compliance logic, data residency is a first-class security requirement.

Required controls:
- confidential data must stay within approved jurisdiction or enterprise boundary
- cross-border transfer of confidential data must be policy-controlled
- region-specific knowledge partitions must not collapse into one unrestricted global corpus
- telemetry and model prompts must not unintentionally carry data across restricted boundaries

### 11.3 Evidence Integrity
The platform must preserve:
- authoritative source payload and lineage
- original-language text and translation lineage
- citations used in legal reasoning and document generation
- prompt version, model version, retrieval references, and rule-version lineage

This evidence is security-relevant because it supports challengeability, non-repudiation of reviewer action, and model-governance reconstruction.

## 12. Secrets, Key Management, and Platform Identity

### 12.1 Secret Management
Secrets must not be embedded in code or hard-coded in deployment assets.

Current Azure design includes:
- Azure Key Vault for operational secrets
- Key Vault secrets for PostgreSQL administrator password and database connection string
- externalized configuration of session secret and other runtime secrets

Required operating controls:
- generate strong random values for `BANK_COMPLIANCE_SESSION_SECRET`
- rotate secrets on a defined schedule and after suspected exposure
- avoid writing bootstrap passwords or secrets to persistent logs in hosted environments
- restrict Key Vault access to the managed identity and approved administrators only

### 12.2 Managed Identity
Azure managed identity is the preferred trust anchor for runtime integrations.

Current design uses a user-assigned managed identity for access to:
- Azure Key Vault
- Azure Container Registry
- optional Azure OpenAI integration

This reduces static secret sprawl and provides an auditable cloud identity boundary.

## 13. Application and API Security

### 13.1 API Exposure Model
FastAPI is the single backend entry point for dashboard, review, case, impact, audit, admin, and AG-UI-compatible session APIs.

Security controls:
- deny-by-default authentication middleware for `/api/*`
- explicit public-path allowlist only for health and auth endpoints
- server-side role checks on privileged routes
- CORS configuration constrained by `BANK_COMPLIANCE_CORS_ORIGINS`
- audit event capture for API views and workflow-triggering actions

### 13.2 Session and Cookie Controls
Required session posture:
- use `HttpOnly` cookies only
- set `Secure=true` in hosted environments
- use `SameSite=None` only when required by secure cross-site deployment; otherwise keep a stricter posture
- set bounded session TTL and require re-authentication after expiry
- invalidate sessions on secret rotation or service restart when ephemeral secrets were used

### 13.3 Input and Output Security
The platform processes untrusted input from:
- regulator web content
- reviewer-supplied case submissions and notes
- optional uploaded supporting documents
- downstream alerting and notification configuration

Required controls:
- validate and normalize workflow inputs before agent use
- store source provenance and hashes for retrieved content
- sanitize any rendered rich content in the frontend
- label AI-generated outputs as drafts until human approval
- block workflow completion when evidence is missing, confidence is low, or conflicts remain unresolved

## 14. Agent, LLM, and Retrieval Security

### 14.1 Security Posture for Agentic Functions
Agent reasoning is permitted only where interpretation and synthesis are needed. Deterministic services remain responsible for control, persistence, and approval enforcement.

This separation is the primary control against unsafe autonomous behavior.

### 14.2 Prompt and Model Governance
The system must capture:
- prompt version
- model version
- retrieval traces
- translation lineage
- fallback mode and feature-flag state

Independent feature flags and kill switches are required for each governed workflow lane and live retrieval path.

### 14.3 Prompt Injection and Source Poisoning Controls
Because the system consumes public web content, it must assume source content can contain malicious or misleading instructions.

Required controls:
- treat retrieved text as evidence, not executable instruction
- maintain official-source-first registry discipline
- preserve source lineage and authoritative citations
- require human legal review on low-confidence, conflicting, or translation-ambiguous outputs
- prevent retrieved text from altering deterministic approval policy, access control, or workflow state transitions

### 14.4 Confidential Data in Prompts
Model prompts and retrieval requests must minimize confidential payloads.

Required controls:
- include only the minimum case facts needed for the specific reasoning step
- avoid placing full customer dossiers, raw evidence bundles, or unnecessary identifiers into prompts
- ensure telemetry does not mirror prompt payloads by default
- use region-aware retrieval partitions and approved model endpoints only

## 15. Storage and Database Security

### 15.1 PostgreSQL Security
Azure-hosted runtime state is persisted in PostgreSQL. Security requirements include:
- least-privilege database access through controlled application identities and secrets
- encrypted connections in hosted environments
- durable persistence for cases, workflow state, decisions, and audit events
- protection against partial-write integrity issues through proper transaction handling

### 15.2 Demo Runtime Controls
The repository still supports a deterministic demo runtime when a database is not configured. This is a development and fallback convenience, not the target security posture.

Required guardrails:
- disable demo runtime in hosted production environments
- clearly separate demo data from governed runtime data
- avoid using demo-mode persistence for long-lived or sensitive records

## 16. Telemetry, Logging, and Audit Security

### 16.1 Separation of Audit and Telemetry
Audit evidence and engineering telemetry serve different purposes and must remain separate.

- audit evidence is governed, append-oriented, and long-lived
- logs, traces, and metrics are operational and should have shorter retention
- telemetry must reference business identifiers without becoming a duplicate store for confidential content

### 16.2 Secure Logging Requirements
- do not log raw credentials, secrets, session tokens, or full confidential payloads
- do not store full prompts or full model responses in telemetry by default
- log correlation identifiers, workflow identifiers, and failure classes instead of sensitive business content
- ensure security-relevant events such as auth failure, denied access, feature-flag changes, rollback drills, and stuck-run alarms are observable

### 16.3 Audit Requirements
The platform must record every workflow step, tool call, reviewer action, versioned rule change, and approval decision required for compliance reconstruction.

Security value of audit evidence:
- supports forensic investigation
- supports model governance and change accountability
- supports challenge and override review for high-risk decisions

## 17. Availability and Resilience Controls
Security in this system includes controlled availability because operational outage can delay critical compliance decisions.

Required controls:
- health checks and runtime telemetry for backend and scheduler execution
- retry and compensation paths for ingestion, impact, and notification workflows
- feature flags and rollback drills for AG-UI and retrieval fallback
- prevention of single sidecar failure from silently corrupting workflow integrity
- timeouts, bounded retries, and graceful fallback for model and dependency calls

Known current risk:
- the scheduler sidecar is operationally coupled to the backend Container App revision, which increases blast radius if the worker crashes or stalls

## 18. Secure Deployment Baseline

### 18.1 Azure Deployment Controls
The Azure deployment baseline includes:
- separate frontend and backend Container Apps
- PostgreSQL Flexible Server for durable state
- user-assigned managed identity
- Azure Key Vault
- separate public and confidential storage accounts
- Application Insights and Log Analytics
- optional Azure OpenAI with managed-identity-oriented authentication mode

### 18.2 Minimum Production Hardening Requirements
- complete Microsoft Entra-based reviewer authentication and entitlement hardening
- disable bootstrap-admin mode in hosted production
- restrict CORS origins to approved frontend domains only
- rotate and externally manage session and database secrets
- validate region-boundary configuration before deployment
- define retention, access, and incident-response procedures for audit and telemetry stores
- rehearse failover, rollback, and credential-rotation procedures

## 19. Security Gaps and Planned Hardening
The current design is suitable for controlled pilot progression, but the following gaps must be closed for a stronger production posture:

1. Replace password bootstrap authentication with Entra SSO and enterprise authorization mapping.
2. Strengthen AG-UI live-session transport, authorization binding, and browser-push security model.
3. Complete region-isolated runtime deployment aligned to confidential-data boundaries.
4. Harden retrieval and model-call controls to enforce stricter confidential-data minimization.
5. Expand security monitoring from application observability into a fuller security-event and incident-response operating model.
6. Decouple worker scaling and failure isolation from the backend sidecar topology when production volume increases.

## 20. Security Decisions
- `SD-01`: FastAPI remains the single policy-enforcement API boundary.
- `SD-02`: Authentication is deny-by-default for `/api/*`; public exceptions are explicit and minimal.
- `SD-03`: Role-based authorization and maker-checker approval remain mandatory for governed workflows.
- `SD-04`: Public regulatory data and confidential bank data remain segregated by design.
- `SD-05`: Azure managed identity is the preferred runtime identity boundary for Azure integrations.
- `SD-06`: Secrets are externalized to Key Vault or secure runtime configuration, never embedded in code.
- `SD-07`: Agent reasoning cannot directly control access, activation, audit persistence, or approval policy.
- `SD-08`: Observability must avoid becoming an uncontrolled copy of protected data.

## 21. Traceability
This security design is derived from and constrained by:

- `doc/Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md`
- `doc/System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md`
- `doc/Detailed-Technical-Design-Microsoft-Agent-Framework.md`
- `doc/Model-Governance-Evidence-BankComplianceAgent.md`
- `doc/Logging-Metrics-Observability-Design-BankComplianceAgent.md`
- `README.md`
- `backend/app/main.py`
- `backend/app/auth.py`
- `infra/azure/main.bicep`

---

# Security Design for BankComplianceAgent (extended baseline)

## 1. Purpose

This document defines the security design baseline for the BankComplianceAgent platform based on the current repository, the implemented Azure deployment model, and the authoritative business and technical design documents.

The goal of this security design is to ensure that the platform can process public regulatory data and confidential bank compliance data in a way that is auditable, jurisdiction-aware, and aligned with Phase 1 human-governed operation.

This document is intentionally split between:
- current implemented controls in the repository and Azure baseline
- target hardening controls required before broader pilot or production rollout

## 2. Security Objectives

The security design supports the following objectives:
- protect confidential case, client, portfolio, and internal policy data from unauthorized access or disclosure
- preserve integrity of rule extraction, candidate-rule approval, case assessment, and impact-analysis decisions
- ensure every material decision is reconstructable through audit, lineage, and evidence records
- enforce human approval for production rule activation and high-risk recommendations
- maintain data-sovereignty separation between public regulatory content and confidential bank data
- reduce the blast radius of failures in LLM, retrieval, scheduler, AG-UI, and integration paths
- support phased rollout with secure fallbacks rather than uncontrolled autonomy

## 3. Scope

This security design covers:
- frontend reviewer workbench in `frontend/`
- FastAPI backend and workflow host in `backend/app/`
- AG-UI-compatible session endpoints
- regulatory update, proposal assessment, and portfolio impact workflows
- Azure Container Apps, PostgreSQL, Key Vault, managed identity, storage accounts, Application Insights, and Log Analytics
- Azure OpenAI and Foundry IQ integration boundaries

Out of scope for this document:
- enterprise SOC operating model
- bank-wide endpoint security standards
- generic Azure landing-zone controls outside the application boundary

## 4. Security Drivers from Requirements

The design is driven by the following project requirements:
- role-based access control and full access logging are mandatory
- public regulatory content and confidential bank data must be stored and processed separately
- case data must remain within approved jurisdiction or enterprise boundaries
- cross-border transfer of confidential data must be policy-controlled
- original-language content, translation lineage, prompt version, model version, retrieval trace, and reviewer decisions must remain reconstructable
- maker-checker approval is mandatory for material rule activation and high-risk recommendations
- the platform must prefer governed escalation over aggressive automation
- AG-UI live interaction must not remove the ability to fall back to REST-based controlled workflows

## 5. System Security Context

### 5.1 Primary Assets

Security-sensitive assets are:
- confidential case submissions, client classifications, booking-entity data, and supporting documents
- internal policy overlays and approval decisions
- candidate rules, published rule versions, and conflict-resolution rationale
- audit records, workflow snapshots, and AG-UI session state
- translation artifacts, retrieval traces, prompt versions, and model-output lineage
- platform secrets such as database connection strings, session secrets, webhook endpoints, and service credentials

### 5.2 External Dependencies

The current design depends on:
- official regulator websites and source registry feeds
- Azure Database for PostgreSQL
- Azure Key Vault
- Azure Container Apps
- Azure Application Insights and Log Analytics
- Azure OpenAI, when enabled
- Foundry IQ gateway and associated knowledge-partition boundaries

### 5.3 Trust Boundaries

The platform security model assumes these trust boundaries:
- browser to backend API boundary
- backend control plane to workflow and agent execution boundary
- deterministic services to LLM and retrieval providers boundary
- confidential-data plane to public-regulatory-data plane boundary
- application runtime to Azure platform services boundary
- admin-only control-plane operations boundary

## 6. Threat Model Summary

### 6.1 Principal Threats

The highest-value threat scenarios for this system are:
- unauthorized reviewer or admin access to case, rule, alert, or audit data
- privilege escalation between operational roles such as analyst, legal reviewer, risk manager, operations user, and administrator
- leakage of confidential banking data into logs, traces, prompts, retrieval stores, or public-data processing paths
- tampering with candidate-rule approval, production rule activation, or case-decision records
- prompt injection or content poisoning from regulatory source material or uploaded supporting documents
- over-broad retrieval that mixes jurisdiction-restricted data or internal policy overlays across region boundaries
- secret exposure through environment variables, local bootstrap defaults, or misconfigured deployment automation
- scheduler, AG-UI, or workflow failures causing bypass of approval or audit controls
- insecure fallback behavior during dependency outages
- supply-chain risk in container images, Python dependencies, frontend packages, and CI/CD secrets

### 6.2 Security Design Response

The platform responds to these threats by combining:
- authentication and role-based authorization
- deterministic approval and activation boundaries
- data classification and storage separation
- signed session handling and secure cookie transport
- managed-identity-first Azure integration
- audit, lineage, and observability controls
- feature flags, kill switches, and fallback drills
- explicit human escalation for low-confidence or high-risk outcomes

## 7. Identity, Authentication, and Authorization

### 7.1 Current Authentication Baseline

The current repository implements a signed session-cookie model for `/api/*` access:
- all `/api/*` routes are denied by default except health and auth endpoints
- the backend issues an `HttpOnly` session cookie after successful login
- the cookie payload includes user id, display name, roles, jurisdiction scope, region, auth mode, and expiry
- the session token is integrity-protected using HMAC-SHA256 with `BANK_COMPLIANCE_SESSION_SECRET`
- cookie security can be enforced with `BANK_COMPLIANCE_SESSION_COOKIE_SECURE=true`
- session lifetime is configurable through `BANK_COMPLIANCE_SESSION_TTL_HOURS`

This is appropriate for local development and controlled pilot environments, but it is not the final hosted identity model.

### 7.2 Target Hosted Authentication Model

Hosted environments should replace bootstrap password login with Microsoft Entra ID or an equivalent enterprise identity provider. The target model is:
- enterprise SSO for all reviewer and administrator access
- short-lived tokens or sessions derived from federated identity
- group- or app-role-based assignment mapped to platform roles
- MFA and conditional access enforced by the enterprise identity provider
- removal of persistent shared bootstrap credentials from hosted environments

### 7.3 Authorization Model

Authorization is role-based and enforced at the FastAPI layer. The current role model includes:
- `compliance-analyst`
- `legal-reviewer`
- `risk-manager`
- `operations-user`
- `administrator`

Security rules:
- only administrators can access scheduler control, feature flags, ops alarms, and drill endpoints
- regulatory workflow execution requires compliance-analyst or administrator privileges
- case intake and case decision functions are limited to compliance, legal, or administrator roles
- portfolio impact decisions are limited to risk, operations, or administrator roles
- role checks must remain server-side and must not depend on client-provided headers or UI state

### 7.4 Jurisdiction and Regional Scoping

Identity records carry jurisdiction and region attributes. These attributes must be used to support:
- jurisdiction-scoped case and rule visibility
- regional data-access restrictions
- policy-controlled handling of cross-border workflows

Current code carries these identity attributes, but broader data-plane enforcement still requires hardening in production rollout.

## 8. Data Classification and Protection

### 8.1 Data Classes

The platform uses at least three effective data classes:

| Data class | Examples | Security posture |
|---|---|---|
| Public regulatory data | regulator circulars, consultation papers, guidance notes | may be stored separately from confidential data; treated as untrusted input |
| Confidential business data | case facts, client context, portfolio impact, internal policy overlays | strict access control, regional boundary enforcement, controlled logging |
| Security and governance data | audit records, session metadata, workflow state, secrets, feature flags | integrity protection, privileged access, controlled retention |

### 8.2 Storage Separation

The architecture requires logical separation between public regulatory content and confidential bank data. The current Azure baseline already reflects this intent:
- separate public storage account for regulatory data
- confidential storage accounts allocated per configured region boundary
- PostgreSQL as the durable store for workflow, review, case, impact, and audit state
- Key Vault as the secret-management boundary

Security requirement:
- public-source processing paths must not become a backdoor into confidential storage or reviewer data

### 8.3 Encryption and Secret Handling

Required controls:
- TLS for browser-to-backend and backend-to-Azure service communication
- Azure-managed encryption at rest for PostgreSQL, storage accounts, Key Vault, and telemetry stores
- secrets externalized from application code and stored in Key Vault or deployment secrets
- database connection strings and session secrets must not be hard-coded
- bootstrap credentials must be disabled or tightly controlled in hosted environments

### 8.4 Data Sovereignty Controls

The system must enforce data-sovereignty rules from the requirements baseline:
- confidential case data must remain within approved regional boundaries
- cross-border transfer of confidential data must be explicitly policy-controlled
- authoritative source language must be preserved for multilingual regulation
- translation artifacts must remain linked to the originating source passage and version

## 9. Application Security Design

### 9.1 API Security

API protection principles:
- deny by default for authenticated API access
- role checks on mutating and administrative operations
- `HttpOnly` cookie storage to prevent client-side role spoofing
- CORS limited to configured frontend origins
- REST remains the durable control-plane contract even where AG-UI live interaction exists

Required hardening actions for broader rollout:
- rate limiting for auth and sensitive write endpoints
- CSRF protection review for cookie-authenticated browser requests
- request-size limits for uploaded documents and workflow payloads
- stricter validation and normalization for user-supplied workflow inputs

### 9.2 AG-UI Security

AG-UI is a live interaction surface and must be treated as a privileged control channel, not a generic chat endpoint.

Security requirements:
- AG-UI session access must inherit the same server-side identity and authorization model as REST endpoints
- thread id, resume actions, reviewer decisions, and interrupts must be auditable
- AG-UI rollout must remain feature-flagged
- approval-critical paths must preserve REST fallback
- session state must not leak across users, threads, or jurisdictions

### 9.3 Workflow Safety Boundaries

The following controls must remain deterministic and non-agentic:
- access-control enforcement
- rule version activation
- audit-log persistence
- scheduler dispatch and retry policy
- raw evidence persistence
- session-auth enforcement
- SLA timers and notification delivery state

This is a core safety property of the system. Agents may interpret and draft, but they do not become the security boundary.

## 10. LLM and Retrieval Security Design

### 10.1 LLM Usage Boundary

LLM-backed reasoning is permitted only inside governed workflow stages. Security rules are:
- model output cannot directly publish a production rule without human approval
- model output cannot bypass deterministic eligibility, persistence, or authorization checks
- prompt version, model version, citations, and confidence must be recorded for governed flows
- low-confidence, conflicting, or ambiguous legal reasoning must escalate to human review

### 10.2 Prompt Injection and Content Poisoning

Official regulatory sources and uploaded case documents must be treated as untrusted content, even when they are authoritative on substance.

Required controls:
- content normalization before agent consumption
- separation between raw source text and system instructions
- deterministic retrieval filters for jurisdiction and source scope
- citation and lineage requirements to reduce hallucinated or manipulated outputs
- reviewer approval for material rule activation and high-risk case outcomes

### 10.3 Retrieval Security

Foundry IQ and retrieval layers must enforce:
- partitioning by jurisdiction, region, and data class
- permission-aware retrieval for confidential knowledge and internal policy overlays
- retrieval trace recording for every governed workflow
- fallback modes that fail closed for restricted confidential data access

The design should not allow a convenience fallback to mix public-source corpora and confidential reviewer content into the same uncontrolled retrieval context.

## 11. Infrastructure and Platform Security

### 11.1 Azure Security Baseline

The current Azure design already establishes these security controls:
- Azure Container Apps for frontend and backend isolation
- scheduler running as a sidecar container in the backend app
- user-assigned managed identity for Azure resource access
- Key Vault for secrets
- PostgreSQL Flexible Server for durable data
- separate storage accounts for public and confidential data
- Application Insights and Log Analytics for operational telemetry

### 11.2 Managed Identity First

Managed identity is the preferred access boundary for platform integrations. This should remain the default for:
- Key Vault access
- Azure OpenAI access where supported
- Azure resource control-plane access
- other Azure service integrations added later

Security principle:
- prefer RBAC and workload identity over embedded credentials, shared keys, or connection strings wherever the platform supports it

### 11.3 Network and Environment Segmentation

Minimum required environment segmentation:
- separate dev, pilot, and production environments
- distinct secrets per environment
- isolated databases and storage accounts per environment
- production-only stricter ingress, allowed origins, and identity settings

Target hardening for production:
- private endpoints or equivalent restricted network paths for PostgreSQL, Key Vault, and storage
- restricted inbound exposure for backend APIs
- network policies that prevent unnecessary east-west communication
- independent worker isolation if scheduler or background processing scale materially increases

## 12. Audit, Logging, and Detection

### 12.1 Audit Requirements

The application must record and preserve:
- workflow runs and step-level decisions
- candidate-rule approvals and rejections
- case decisions and escalation outcomes
- impact-alert actions and ownership changes
- model version, prompt version, translation lineage, and retrieval traces
- reviewer identity, thread id, and resume actions for AG-UI interactions

Audit records are evidence. They are not interchangeable with operational logs.

### 12.2 Logging and Telemetry Security

Operational telemetry must support incident detection without becoming an uncontrolled copy of regulated data.

Required controls:
- structured logs for security-relevant and operationally significant events
- correlation ids across API, workflow, retrieval, model, persistence, and notification paths
- minimization of confidential payloads in logs and traces
- log access limited to operationally authorized staff
- alerting on auth failures, workflow failures, stuck jobs, dependency degradation, and abnormal fallback usage

### 12.3 Security Monitoring Signals

The following signals should be treated as security-relevant:
- repeated failed login attempts
- administrator drill usage and feature-flag changes
- unusual growth in AG-UI resume or interrupt failures
- unexpected cross-region access patterns
- candidate-rule or case-decision actions outside normal role patterns
- abnormal increases in fallback retrieval or model timeouts

## 13. SDLC and Supply-Chain Security

Minimum software supply-chain controls:
- pin and review Python and frontend dependencies
- scan container images and dependencies in CI/CD
- protect deployment secrets in GitHub Actions or equivalent automation
- require review for infrastructure changes affecting auth, Key Vault, storage, network, or telemetry
- maintain separate deployment approvals for pilot and production environments

Recommended additional controls:
- SBOM generation for backend and frontend artifacts
- signed container images and trusted registry policy
- dependency update cadence with security triage SLAs
- secret scanning and IaC scanning in CI

## 14. Security Decisions and Control Matrix

| Area | Current baseline | Required production hardening |
|---|---|---|
| Authentication | signed password-session cookie | Entra ID or enterprise SSO, MFA, conditional access |
| Authorization | FastAPI role checks | add entitlement governance and periodic access review |
| Session security | `HttpOnly` cookie, signed token, configurable secure flag | secure cookies enforced, session rotation, logout hygiene, CSRF review |
| Data separation | public vs confidential storage separation designed and provisioned | enforce end-to-end regional isolation and retrieval policy boundaries |
| Secrets | env-driven, Key Vault in Azure baseline | remove hosted bootstrap credentials, use managed identity wherever possible |
| Rule governance | maker-checker and human approval required | retain approval evidence and dual-control administration |
| LLM control | prompt/model lineage, feature flags, fallback drills | stronger prompt-injection testing and confidential-data redaction guardrails |
| Observability | audit plus Application Insights and Log Analytics | add security alerts, retention policy review, and least-privilege log access |

## 15. Known Gaps and Residual Risks

The following risks are known in the current baseline and should remain visible:
- hosted authentication is not yet fully federated to Microsoft Entra ID
- current password bootstrap mode is acceptable for local development and narrow pilots only
- regional data-boundary modeling exists, but full multi-region runtime isolation is not yet complete
- AG-UI is session-oriented and still requires careful rollout gating and transport hardening
- scheduler execution is colocated with the backend Container App, which increases the operational blast radius of worker failures
- telemetry design is in place, but security-event operationalization still requires environment-specific alerting and response playbooks

## 16. Release Gate for Pilot and Production

The platform should not be considered ready for broader production exposure until the following are complete:
- federated enterprise authentication is enabled for hosted environments
- bootstrap credentials are disabled or exception-approved only for emergency break-glass use
- secure cookie settings, allowed origins, and environment-specific secrets are enforced
- audit, retrieval trace, and model lineage are validated end to end in the deployed environment
- confidential-data regional boundaries are verified in storage, retrieval, and workflow paths
- security monitoring and operational response playbooks are tested

## 17. Traceability

This security design is derived from and should be maintained alongside:
- `doc/Requirements-Analysis-Cross-Border-Investment-Compliance-Agent.md`
- `doc/System-Architecture-Design-Cross-Border-Investment-Compliance-Agent.md`
- `doc/Detailed-Technical-Design-Microsoft-Agent-Framework.md`
- `doc/Logging-Metrics-Observability-Design-BankComplianceAgent.md`
- `doc/Model-Governance-Evidence-BankComplianceAgent.md`
- `README.md`
- `backend/app/main.py`
- `backend/app/auth.py`
- `infra/azure/main.bicep`
