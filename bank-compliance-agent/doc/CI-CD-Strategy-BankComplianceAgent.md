# CI/CD Strategy for BankCompliance

## Objectives

- Keep pull requests fast: validate backend behavior, frontend compilation, and infrastructure syntax before merge.
- Build once and promote the same container images across environments.
- Use Azure federated identity instead of long-lived Azure credentials.
- Preserve the current deployment contract around Azure Container Apps, Azure Database for PostgreSQL, Key Vault, and managed-identity Azure OpenAI.

## Visual Overview

### CI/CD Architecture

```mermaid
flowchart LR
  Dev[Developer]
  PR[Pull Request]
  Main[main branch]

  subgraph GitHub[GitHub]
    CI[ci.yml\nBackend tests\nFrontend build\nBicep validation]
    CD[deploy.yml\nImage publish\nAzure deploy]
    EnvDev[GitHub Environment\ndev]
    EnvStage[GitHub Environment\nstaging]
    EnvProd[GitHub Environment\nprod]
  end

  subgraph Azure[Azure]
    ACR[Azure Container Registry\nImmutable backend/frontend images]
    CA[Azure Container Apps\nbackend + scheduler + frontend]
    DB[PostgreSQL]
    KV[Key Vault]
    AOAI[Azure OpenAI\nManaged identity]
  end

  Dev --> PR
  PR --> CI
  CI --> Main
  Main --> CD
  CD --> ACR
  CD --> EnvDev
  EnvDev --> CA
  CA --> DB
  CA --> KV
  CA --> AOAI
  CD -. manual promote .-> EnvStage
  CD -. manual promote .-> EnvProd
  EnvStage --> CA
  EnvProd --> CA
```

### Release Path

```mermaid
flowchart TD
  A[Feature branch] --> B[Open PR to main]
  B --> C[ci.yml runs]
  C -->|Pass| D[Merge to main]
  C -->|Fail| B
  D --> E[deploy.yml auto-runs for dev]
  E --> F[Publish sha-tagged images to ACR]
  F --> G[Deploy same images to dev]
  G --> H[Validate in dev]
  H --> I[Manual dispatch to staging\nwith existing image_tag]
  I --> J[Approval gates]
  J --> K[Deploy same images to staging]
  K --> L[Manual dispatch to prod\nwith same image_tag]
  L --> M[Stricter approval gates]
  M --> N[Deploy same images to prod]
```

## Delivery Model

The repository now uses a two-layer GitHub Actions model:

1. `ci.yml`
   - Runs on pull requests, pushes to `main`, and manual dispatch.
   - Validates backend tests with `python -m unittest discover -s backend/tests`.
   - Validates the frontend build with `npm ci` and `npm run build` in `frontend/`.
   - Compiles `infra/azure/main.bicep` to catch infrastructure syntax drift early.

2. `deploy.yml`
   - Automatically deploys `main` to the `dev` GitHub Environment.
   - Supports manual promotion to `dev`, `staging`, or `prod` through `workflow_dispatch`.
   - Publishes immutable backend and frontend images to ACR first.
   - Deploys those exact image references through `scripts/deploy-azure-wave5.ps1`.

### Pipeline Responsibilities

```mermaid
flowchart LR
  subgraph CI[ci.yml]
    CI1[Python unit tests]
    CI2[Frontend production build]
    CI3[Bicep compile validation]
  end

  subgraph CD[deploy.yml]
    CD1[Azure OIDC login]
    CD2[publish-images.ps1]
    CD3[Resolve backend/frontend image refs]
    CD4[deploy-azure-wave5.ps1]
  end

  CI -->|merge gate| CD
  CD1 --> CD2 --> CD3 --> CD4
```

## Promotion Strategy

- `feature/*` or short-lived branches:
  - open PRs into `main`
  - CI runs only
- `main`:
  - CI runs
  - CD automatically publishes `sha-<12>` backend/frontend images
  - CD automatically deploys those images to `dev`
- `staging` and `prod`:
  - triggered manually from `deploy.yml`
  - pass an existing `image_tag` to promote the exact artifact already validated in `dev`
  - rely on GitHub Environment approval rules for change control

This keeps release control aligned with the product design: the same app/runtime shape is promoted forward instead of rebuilding from a later commit during production release.

### Promotion Topology

```mermaid
flowchart LR
    IMG[ACR image\nsha-xxxxxxxxxxxx]
    DEV[dev\nauto deploy]
    STAGE[staging\nmanual promote]
    PROD[prod\nmanual promote]

    IMG --> DEV
    IMG --> STAGE
    IMG --> PROD

    DEV -. validate .-> STAGE
    STAGE -. approve .-> PROD
```

## Required GitHub Environments

Create three GitHub Environments:

- `dev`
- `staging`
- `prod`

Recommended protection rules:

- `dev`: no approval required
- `staging`: at least one approver
- `prod`: at least two approvers and restricted branch deployment

## Required Secrets

Set these secrets on each GitHub Environment:

- `AZURE_CLIENT_ID`
- `AZURE_TENANT_ID`
- `AZURE_SUBSCRIPTION_ID`
- `POSTGRES_ADMIN_PASSWORD`
- `ALERT_WEBHOOK_URL`

Use Azure workload identity federation for the Azure login action. Do not store client secrets.

## Required Variables

Set these GitHub Environment variables:

- `AZURE_RESOURCE_GROUP`
- `AZURE_ENVIRONMENT_NAME`
- `AZURE_LOCATION`
- `AZURE_CONTAINER_REGISTRY_NAME`
- `FRONTEND_API_BASE_URL` (optional; leave empty to use backend ingress URL)
- `DEPLOY_SCHEDULER_WORKER`
- `SCHEDULER_POLL_INTERVAL_SECONDS`
- `CONFIDENTIAL_DATA_REGIONS`
- `ENABLE_PILOT_AUTH`
- `AUTH_CLIENT_ID`
- `POSTGRES_ADMIN_LOGIN`
- `POSTGRES_DATABASE_NAME`
- `AZURE_OPENAI_ACCOUNT_NAME`
- `AZURE_OPENAI_DEPLOYMENT_NAME`
- `AZURE_OPENAI_MODEL_NAME`
- `AZURE_OPENAI_MODEL_VERSION`
- `AZURE_OPENAI_API_VERSION`
- `AZURE_OPENAI_DEPLOYMENT_SKU_NAME`
- `AZURE_OPENAI_DEPLOYMENT_SKU_CAPACITY`

### Configuration Ownership Map

```mermaid
flowchart TD
  subgraph GitHubEnv[GitHub Environment Configuration]
    Vars[Variables\nresource group\nenvironment name\nlocation\nACR name\nfeature toggles\nAOAI metadata]
    Secrets[Secrets\nAzure OIDC ids\nPostgres password\nalert webhook]
  end

  Vars --> Deploy[deploy.yml]
  Secrets --> Deploy
  Deploy --> Script[scripts/deploy-azure-wave5.ps1]
  Script --> AzureResources[Container Apps + Postgres + Key Vault + AOAI wiring]
```

## Workflow Behavior Notes

- `scripts/publish-images.ps1` creates or reuses the target ACR and publishes both container images.
- `scripts/deploy-azure-wave5.ps1` now accepts `-BackendImage` and `-FrontendImage`, so deployment no longer has to rebuild images.
- Manual promotion can reuse a previously deployed tag by setting `image_tag` in `deploy.yml`.
- `provision_azure_openai` should normally stay off for standard application releases; use it only when the AOAI deployment itself needs to change.

## Rollout Sequence

1. Merge the workflow files.
2. Configure GitHub Environments and workload identity federation in Azure.
3. Add the required environment variables and secrets.
4. Trigger `deploy.yml` manually to `dev` once to validate Azure login and parameter wiring.
5. After the first successful `dev` run, enable automatic `main` to `dev` deployment.
6. Add staging/prod approvals and promote a known-good `image_tag` forward.

### Rollout Sequence Diagram

```mermaid
sequenceDiagram
  participant Eng as Engineering
  participant GH as GitHub Actions
  participant ACR as Azure Container Registry
  participant Azure as Azure Deployment
  participant Env as GitHub Environment Approvals

  Eng->>GH: Merge workflow files
  Eng->>GH: Configure environment vars and secrets
  Eng->>GH: Trigger deploy.yml to dev
  GH->>ACR: Build and publish backend/frontend images
  GH->>Azure: Deploy image refs to dev
  Eng->>Azure: Validate dev runtime
  Eng->>GH: Manually trigger staging with same image_tag
  Env->>GH: Approve staging deployment
  GH->>Azure: Deploy same image refs to staging
  Eng->>GH: Manually trigger prod with same image_tag
  Env->>GH: Approve prod deployment
  GH->>Azure: Deploy same image refs to prod
```