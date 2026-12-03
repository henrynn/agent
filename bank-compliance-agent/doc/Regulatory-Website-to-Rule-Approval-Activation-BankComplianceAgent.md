# Regulatory Website to Rule Approval Activation for BankComplianceAgent

This diagram maps the current BankCompliance project flow from regulatory websites through candidate-rule generation, human approval, rule activation, and downstream impact handling.

```mermaid
flowchart LR
  subgraph S["1. Regulatory Sources"]
    W["Regulatory website / circular / PDF / attachment"]
    R["Source Registry\nMonitored source configuration"]
  end

  subgraph I["2. Ingestion and Normalization"]
    F["RegulatoryUpdateWorkflow\nFetchSourceContent"]
    N["NormalizeDocument\nExtract text and segment content"]
    O["Local Object Storage\nraw + normalized artifacts"]
    D["document_segment"]
    T["translation_artifact\noriginal + translated lineage"]
  end

  subgraph K["3. Knowledge and Evidence"]
    KB["Foundry IQ Gateway\nKnowledge-base partition resolution"]
    RT["retrieval_trace\nGrounding and citation trace"]
    PR["prior rule + policy overlay\nExisting rule baseline"]
  end

  subgraph A["4. AI Candidate Rule Drafting"]
    WA["RegulatoryWatchAgent\nMateriality and routing"]
    LA["LegalReasoningAgent\nObligation extraction"]
    CA["PolicyConflictAgent\nConflict and escalation detection"]
    MA["RuleMappingAgent\nMap obligations to candidate rule"]
  end

  subgraph G["5. Governance and Approval"]
    U["regulatory_update\nTracked update event"]
    CR["candidate_rule\nDraft governed rule"]
    RVW["candidate_rule_review\nReviewer package"]
    AG["AG-UI session + interrupt\nHuman review workspace"]
    HR["Compliance / Legal reviewer"]
  end

  subgraph P["6. Activation and Downstream Effects"]
    RVS["rule_version\nApproved rule version"]
    SCH["Scheduler\nEffective-date activation"]
    PI["Portfolio Impact Workflow\nCase and portfolio impact"]
    ALT["Alerts / tasks / audit trail"]
  end

  W --> F
  R --> F
  F --> N
  F --> O
  N --> D
  N --> O
  N -. "Non-English sources" .-> T

  N --> KB
  PR --> KB
  KB --> RT

  N --> WA
  D --> LA
  T --> LA
  RT --> LA
  RT --> CA
  PR --> CA
  LA --> MA
  CA --> MA
  WA --> U
  MA --> CR
  RT --> RVW
  T --> RVW
  CR --> RVW
  U --> RVW

  RVW --> AG
  AG --> HR
  HR -->|"approve / draft / schedule"| RVS
  HR -->|"reject / request changes"| CR

  RVS --> SCH
  SCH -->|"effective_from reached"| PI
  RVS --> PI
  PI --> ALT
```

## Notes

- AI produces a governed `candidate_rule`, not an immediately active production rule.
- Human approval is the control boundary before a `rule_version` is created or scheduled.
- Translation lineage, retrieval traces, and policy overlays stay attached to the review package for auditability.
- Once activated, the rule can drive downstream portfolio impact analysis, alerts, tasks, and audit events.
