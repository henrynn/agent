# BankCompliance Architecture Diagram

This diagram is synthesized from the current architecture baseline and detailed technical design.

```mermaid
flowchart LR
    classDef user fill:#EAF3FF,stroke:#0078D4,color:#000,stroke-width:1.5px;
    classDef exp fill:#FFF4CE,stroke:#F7630C,color:#000,stroke-width:1.5px;
    classDef app fill:#DFF6DD,stroke:#107C10,color:#000,stroke-width:1.5px;
    classDef data fill:#E8DAEF,stroke:#5C2D91,color:#000,stroke-width:1.5px;
    classDef ops fill:#F3F2F1,stroke:#605E5C,color:#000,stroke-width:1.5px;

    User[Reviewer Browser]:::user
    Sources[Official Sources\nSource Registry\nAsia Core + Global Overlay]:::user

    subgraph Experience[Experience Layer]
        Frontend[React Reviewer Workbench\nOverview / Regulatory Watch / Case Queue / Workspace / Impact / Audit]:::exp
    end

    subgraph Azure[Azure Container Apps Runtime]
        subgraph BackendCA[Backend Container App]
            Api[FastAPI API Gateway\nREST APIs + Admin APIs]:::app
            Agui[AG-UI Session Endpoints\nresume / continuity / fallback-first]:::app
            Store[DemoStore Composition Root\nworkflow + persistence + audit + scheduler]:::app
            Workflow[Workflow Host\nRegulatory Update\nProposal Assessment\nPortfolio Impact]:::app
            Agents[Agent Host\nRegulatory Watch / Legal Reasoning / Policy Conflict / Risk / Alert]:::app
            Governance[Governance Controls\napproval gates / feature flags / pilot readiness]:::app
            AuditSvc[Audit Service]:::app
            Scheduler[Scheduler Service\nrun-now / due-job dispatch / retries]:::app
        end

        subgraph DataPlane[Knowledge and Data Services]
            FIQ[Foundry IQ Gateway\npartition resolution + retrieval trace\nfallback to Azure AI Search path]:::data
            Repo[Persistence Repository]:::data
            Postgres[(Azure Database for PostgreSQL)]:::data
            PublicStorage[(Public Regulatory Storage)]:::data
            ConfidentialStorage[(Confidential Storage\nper allowed region)]:::data
            OpenAI[Azure OpenAI]:::data
        end

        subgraph Ops[Security and Operations]
            Identity[Managed Identity]:::ops
            KeyVault[Azure Key Vault]:::ops
            AppInsights[Application Insights]:::ops
            LogAnalytics[Log Analytics]:::ops
        end
    end

    User --> Frontend
    Frontend --> Api
    Frontend -. live session continuity .-> Agui
    Agui --> Store
    Api --> Store

    Sources --> Workflow
    Scheduler --> Workflow
    Store --> Workflow
    Store --> Repo
    Store --> AuditSvc
    Store --> Scheduler
    Workflow --> Agents
    Workflow --> FIQ
    Workflow --> Repo
    Workflow --> Governance
    Workflow --> AuditSvc

    Repo --> Postgres
    Workflow --> PublicStorage
    Workflow --> ConfidentialStorage
    Agents -. optional GPT-backed assessment .-> OpenAI
    FIQ --> OpenAI

    Api --> Identity
    Identity --> KeyVault
    Identity --> OpenAI
    Workflow --> AppInsights
    Scheduler --> AppInsights
    AppInsights --> LogAnalytics
    Api --> AuditSvc
    AuditSvc --> Repo
```

## Diagram intent

- Reviewer access flows through the React workbench into FastAPI APIs and AG-UI session endpoints.
- FastAPI composes deterministic control services through `DemoStore`, which orchestrates workflows, persistence, audit, and scheduler behavior.
- The three implemented workflow domains are regulatory update, proposal assessment, and portfolio impact.
- Reasoning is isolated in agent modules, while approval, persistence, and governance remain deterministic.
- Foundry IQ is the knowledge boundary for partition-aware retrieval and traceability, with  Azure OpenAI support.
- Azure runtime uses Container Apps, PostgreSQL, storage accounts, Key Vault, managed identity, and telemetry services.
