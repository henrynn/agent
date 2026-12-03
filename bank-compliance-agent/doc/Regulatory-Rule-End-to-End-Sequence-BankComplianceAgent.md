# Regulatory Rule End-to-End Sequence

## Scope
This document shows the current runtime sequence for how a regulatory source page is turned into a candidate rule, how human review fits in, and when a rule actually becomes active.

## High-Level Flow

```mermaid
flowchart LR
    A["Regulatory Website<br/>Official Source"] --> B["Fetch<br/>Ingestion Worker"]
    B --> C["Segment / Normalize<br/>HTML to structured text sections"]
    C --> D["Extract Obligations<br/>obligations, prohibitions, thresholds, conditions"]
    D --> E["Build Candidate Rule<br/>normalized logic + citations + version delta"]
    E --> F["Human Approval<br/>review, reject, request changes, or schedule activation"]
    F --> G["Rule Version<br/>approved / scheduled / active"]

    H["Evidence kept throughout:<br/>source URL, citation IDs, language, effective date, lineage"] -.-> C
    H -.-> D
    H -.-> E
    H -.-> F
```

## End-to-End Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Admin or Scheduler Trigger
    participant API as FastAPI / Store
    participant Scheduler as SchedulerService
    participant Registry as SourceRegistryRepository
    participant Workflow as RegulatoryUpdateWorkflow
    participant Source as Official Regulatory Web Source
    participant Storage as Object Storage
    participant Foundry as Foundry IQ Gateway
    participant Watch as RegulatoryWatchAgent
    participant Reason as LegalReasoningAgent
    participant Conflict as PolicyConflictAgent
    participant Mapping as RuleMappingAgent
    participant Repo as PersistenceRepository
    actor Reviewer as Human Reviewer
    participant Activation as RuleActivation Scheduler

    Admin->>API: POST /api/admin/scheduler/jobs/regulatory-ingestion/run-now
    API->>Scheduler: run_regulatory_ingestion(force?)
    Scheduler->>Registry: list_sources()
    Scheduler->>Workflow: supports_source(source_id)
    Scheduler->>Workflow: run_for_source(source_id, force)

    Workflow->>Registry: list_sources() / find source metadata
    alt Fixture-backed source
        Workflow->>Workflow: load REGULATORY_FIXTURES[source_id]
    else Live source
        Workflow->>Source: GET https://official_domain/section_locator
        Source-->>Workflow: HTML response
        Workflow->>Workflow: extract text, title, summary, segments
        Workflow->>Workflow: synthesize live fixture payload
    end

    Workflow->>Workflow: compute content fingerprint
    Workflow->>Repo: list_source_run_statuses()
    alt Fingerprint unchanged and not force
        Workflow-->>Scheduler: status = unchanged
        Scheduler-->>API: scheduled run marked skipped
    else New or forced content
        Workflow->>Storage: write raw document
        Workflow->>Storage: write normalized segments
        Workflow->>Foundry: resolve_knowledge_base(jurisdiction)
        Workflow->>Foundry: build retrieval traces

        Workflow->>Watch: analyze(fixture)
        Watch-->>Workflow: severity, confidence, watch tags, summary
        Workflow->>Reason: analyze(fixture)
        Reason-->>Workflow: obligations, rationale
        Workflow->>Conflict: analyze(fixture)
        Conflict-->>Workflow: conflict flags, policy checks
        Workflow->>Mapping: analyze(fixture, obligations, conflict flags)
        Mapping-->>Workflow: candidate rule title, normalized logic, version comparison, reviewer notes

        Workflow->>Repo: save_workflow(...)
        Workflow->>Repo: save_ingestion_run(...)
        Workflow->>Repo: save_document_record(...)
        Workflow->>Repo: replace_document_segments(...)
        Workflow->>Repo: replace_extracted_obligations(...)
        Workflow->>Repo: save_regulatory_update(status = candidate_rule_created)
        Workflow->>Repo: save_candidate_rule(status = awaiting_review)
        Workflow->>Repo: save_candidate_rule_review(...)
        Workflow->>Repo: save_session(...)
        Workflow->>Repo: save_interrupt(status = pending)
        Workflow-->>Scheduler: status = completed
        Scheduler-->>API: dispatch completed
    end

    Reviewer->>API: GET /api/reviews/candidate-rules/{candidate_rule_id}
    API->>Repo: get_candidate_rule_review(candidate_rule_id)
    Repo-->>Reviewer: review package with citations, logic, conflict flags, decisions

    Reviewer->>API: POST /api/reviews/candidate-rules/{candidate_rule_id}/decision
    API->>Repo: record_candidate_rule_decision(decision, comment, effective_from)
    alt reject or request_changes
        Repo->>Repo: update candidate_rule status = rejected or changes_requested
        Repo->>Repo: resolve interrupt and append audit event
    else approve
        Repo->>Repo: update candidate_rule status = approved
        Repo->>Repo: create rule_version rv_<candidate_rule_id> with status = approved
        Repo->>Repo: resolve interrupt and append audit event
    else approve_as_draft
        Repo->>Repo: update candidate_rule status = draft_approved
        Repo->>Repo: create rule_version rv_<candidate_rule_id> with status = draft_approved
        Repo->>Repo: resolve interrupt and append audit event
    else schedule_activation
        Repo->>Repo: update candidate_rule status = scheduled
        Repo->>Repo: create rule_version rv_<candidate_rule_id> with status = scheduled
        Repo->>Repo: resolve interrupt and append audit event
    end

    opt Scheduled activation path
        Activation->>Repo: list_due_rule_versions(now)
        Repo-->>Activation: rule versions with status = scheduled and effective_from <= now
        Activation->>Repo: activate_rule_version(rule_version_id, activated_at)
        Repo->>Repo: update rule_version status = active
        Repo->>Repo: update candidate_rule status = active
        Activation->>Repo: append rule_activation audit event
    end
```

## Operational Notes
- The current regulatory rule path is deterministic. The runtime does not currently call an LLM in this flow.
- Live-source pages are converted into a fixture-shaped payload before agent processing.
- A rule entering the database as `candidate_rule` does not mean it is live.
- Human review is required before production activation.
- Only `schedule_activation` enters the scheduler-driven activation path that turns a rule version from `scheduled` into `active`.
