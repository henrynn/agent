@description('Short environment name used in resource naming.')
@minLength(1)
param envName string

@description('Azure region for all resources.')
param location string = resourceGroup().location

@description('Backend container image for the FastAPI service.')
param backendImage string

@description('Optional Azure Container Registry name used by the container apps.')
param containerRegistryName string = ''

@description('Deploy a dedicated scheduler worker container app.')
param deploySchedulerWorker bool = true

@description('Scheduler worker poll interval in seconds.')
param schedulerPollIntervalSeconds int = 60

@description('Optional frontend container image. Leave empty to skip frontend deployment.')
param frontendImage string = ''

@description('Frontend API base URL. Required when frontendImage is provided.')
param frontendApiBaseUrl string = ''

@description('Optional outbound alert webhook URL for Wave 4 notification fan-out.')
@secure()
param alertWebhookUrl string = ''

@description('Confidential data regions that require isolated storage boundaries.')
param confidentialDataRegions array = [
  'apac-north'
  'apac-south'
]

@description('Enable Microsoft Entra-based pilot auth wiring for frontend and backend.')
param enablePilotAuth bool = true

@description('Optional Entra application client id used by the pilot frontend.')
param authClientId string = ''

@description('Bootstrap password for the built-in admin login.')
@secure()
param bootstrapAdminPassword string = ''

@description('Stable session signing secret for the backend auth cookie.')
@secure()
param sessionSecret string = ''

@description('PostgreSQL administrator login name.')
param postgresAdminLogin string = 'bcadmin'

@description('PostgreSQL administrator password.')
@secure()
param postgresAdminPassword string

@description('PostgreSQL database name used by the application.')
param postgresDatabaseName string = 'bankcompliance'

@description('Optional tenant id for Key Vault and Entra auth. Defaults to the current subscription tenant.')
param tenantId string = subscription().tenantId

@description('Optional Azure OpenAI endpoint used by GPT-backed case review agents.')
param azureOpenAiEndpoint string = ''

@description('Optional Azure OpenAI chat deployment name used by GPT-backed case review agents.')
param azureOpenAiChatDeployment string = ''

@description('Azure OpenAI API version used by GPT-backed case review agents.')
param azureOpenAiApiVersion string = '2025-03-01-preview'

@description('Authentication mode for Azure OpenAI. Use `default` for managed identity / developer credentials.')
@allowed([
  'default'
  'api_key'
])
param azureOpenAiAuthMode string = 'default'

@description('Optional Azure OpenAI resource ID used to assign RBAC for managed identity inference access.')
param azureOpenAiResourceId string = ''

@description('Timeout in seconds for Azure OpenAI chat completion requests.')
param azureOpenAiTimeoutSeconds int = 45

@description('Common tags applied to deployed resources.')
param tags object = {
  application: 'BankCompliance'
  wave: '5'
}

var baseName = toLower('bc${envName}')
var workspaceName = '${baseName}-law'
var appInsightsName = '${baseName}-appi'
var publicStorageName = take('bc${uniqueString(resourceGroup().id, envName)}st', 24)
var envResourceName = '${baseName}-cae'
var backendAppName = '${baseName}-backend'
var frontendAppName = '${baseName}-frontend'
var identityName = '${baseName}-id'
var keyVaultName = take('${baseName}kv${uniqueString(resourceGroup().id, envName)}', 24)
var postgresServerName = take('bc${envName}pg${uniqueString(resourceGroup().id, envName)}', 63)
var deployFrontend = !empty(frontendImage)
var usePrivateRegistry = !empty(containerRegistryName)
var confidentialStorageAccountNames = [for (region, i) in confidentialDataRegions: confidentialStores[i].name]
var confidentialStorageAccountsCsv = join(confidentialStorageAccountNames, ',')
var acrPullRoleDefinitionId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
var cognitiveServicesOpenAiUserRoleDefinitionId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd')
var azureOpenAiSubscriptionId = empty(azureOpenAiResourceId) ? '' : split(azureOpenAiResourceId, '/')[2]
var azureOpenAiResourceGroupName = empty(azureOpenAiResourceId) ? '' : split(azureOpenAiResourceId, '/')[4]
var azureOpenAiAccountName = empty(azureOpenAiResourceId) ? '' : split(azureOpenAiResourceId, '/')[8]
var backendUrl = 'https://${backendApp.properties.configuration.ingress.fqdn}'
var resolvedFrontendApiBaseUrl = empty(frontendApiBaseUrl) ? backendUrl : frontendApiBaseUrl
var frontendOrigin = 'https://${frontendAppName}.${containerEnv.properties.defaultDomain}'
var backendCorsAllowedOrigins = deployFrontend ? [
  frontendOrigin
] : [
  'http://localhost:5173'
  'http://127.0.0.1:5173'
]
var postgresConnectionString = 'host=${postgresServer.properties.fullyQualifiedDomainName} port=5432 dbname=${postgresDatabaseName} user=${postgresAdminLogin} password=${postgresAdminPassword} sslmode=require'
var schedulerContainer = {
  name: 'scheduler'
  image: backendImage
  command: [
    'python'
    '-m'
    'app.scheduler_worker'
    '--poll-interval-seconds'
    string(schedulerPollIntervalSeconds)
  ]
  env: [
    {
      name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
      value: applicationInsights.properties.ConnectionString
    }
    {
      name: 'BANK_COMPLIANCE_DATABASE_URL'
      secretRef: 'database-url'
    }
    {
      name: 'BANK_COMPLIANCE_INITIALIZE_DEMO_RUNTIME'
      value: 'false'
    }
    {
      name: 'BANK_COMPLIANCE_PUBLIC_STORAGE_ACCOUNT'
      value: publicStorage.name
    }
    {
      name: 'BANK_COMPLIANCE_CONFIDENTIAL_STORAGE_ACCOUNTS'
      value: confidentialStorageAccountsCsv
    }
    {
      name: 'BANK_COMPLIANCE_ALERT_WEBHOOK_URL'
      value: alertWebhookUrl
    }
    {
      name: 'BANK_COMPLIANCE_ALLOWED_REGIONS'
      value: join(confidentialDataRegions, ',')
    }
    {
      name: 'BANK_COMPLIANCE_IDENTITY_CLIENT_ID'
      value: backendIdentity.properties.clientId
    }
    {
      name: 'BANK_COMPLIANCE_KEY_VAULT_URI'
      value: keyVault.properties.vaultUri
    }
    {
      name: 'BANK_COMPLIANCE_ENABLE_PILOT_AUTH'
      value: string(enablePilotAuth)
    }
    {
      name: 'BANK_COMPLIANCE_AUTH_CLIENT_ID'
      value: authClientId
    }
    {
      name: 'BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD'
      value: bootstrapAdminPassword
    }
    {
      name: 'BANK_COMPLIANCE_SESSION_SECRET'
      value: sessionSecret
    }
    {
      name: 'BANK_COMPLIANCE_SESSION_COOKIE_SECURE'
      value: 'true'
    }
    {
      name: 'AZURE_OPENAI_ENDPOINT'
      value: azureOpenAiEndpoint
    }
    {
      name: 'AZURE_OPENAI_CHAT_DEPLOYMENT'
      value: azureOpenAiChatDeployment
    }
    {
      name: 'AZURE_OPENAI_API_VERSION'
      value: azureOpenAiApiVersion
    }
    {
      name: 'AZURE_OPENAI_AUTH_MODE'
      value: azureOpenAiAuthMode
    }
    {
      name: 'AZURE_OPENAI_TIMEOUT_SECONDS'
      value: string(azureOpenAiTimeoutSeconds)
    }
    {
      name: 'AZURE_CLIENT_ID'
      value: backendIdentity.properties.clientId
    }
  ]
  resources: {
    cpu: json('0.25')
    memory: '0.5Gi'
  }
}

resource containerRegistry 'Microsoft.ContainerRegistry/registries@2023-07-01' existing = if (usePrivateRegistry) {
  name: containerRegistryName
}

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: workspaceName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

resource applicationInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
  }
}

resource publicStorage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: publicStorageName
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  tags: tags
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
  }
}

resource confidentialStores 'Microsoft.Storage/storageAccounts@2023-05-01' = [for region in confidentialDataRegions: {
  name: take('bc${uniqueString(resourceGroup().id, envName, region)}cf', 24)
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  tags: union(tags, {
    boundary: region
    dataClass: 'confidential'
  })
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
  }
}]

resource backendIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
  tags: tags
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    tenantId: tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enabledForTemplateDeployment: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    publicNetworkAccess: 'Enabled'
  }
}

resource postgresServer 'Microsoft.DBforPostgreSQL/flexibleServers@2023-12-01-preview' = {
  name: postgresServerName
  location: location
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  tags: tags
  properties: {
    administratorLogin: postgresAdminLogin
    administratorLoginPassword: postgresAdminPassword
    version: '16'
    availabilityZone: ''
    storage: {
      storageSizeGB: 32
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    network: {
      publicNetworkAccess: 'Enabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
  }
}

resource postgresDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-12-01-preview' = {
  name: '${postgresServer.name}/${postgresDatabaseName}'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource postgresAllowAzureServices 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-12-01-preview' = {
  name: '${postgresServer.name}/AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource postgresAdminSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: '${keyVault.name}/bankcompliance-postgres-admin-password'
  properties: {
    value: postgresAdminPassword
  }
}

resource postgresConnectionSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: '${keyVault.name}/bankcompliance-postgres-connection-string'
  properties: {
    value: postgresConnectionString
  }
}

resource containerEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: envResourceName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

resource backendApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: backendAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${backendIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      registries: usePrivateRegistry ? [
        {
          server: containerRegistry.properties.loginServer
          identity: backendIdentity.id
        }
      ] : []
      secrets: [
        {
          name: 'database-url'
          value: postgresConnectionString
        }
      ]
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
        corsPolicy: {
          allowCredentials: true
          allowedOrigins: backendCorsAllowedOrigins
          allowedMethods: [
            'GET'
            'POST'
            'OPTIONS'
          ]
          allowedHeaders: [
            'Content-Type'
            'Authorization'
            'X-Demo-User'
            'X-Demo-Roles'
            'X-Demo-Jurisdictions'
            'X-Demo-Region'
          ]
          exposeHeaders: []
          maxAge: 3600
        }
      }
    }
    template: {
      containers: concat([
        {
          name: 'backend'
          image: backendImage
          env: [
            {
              name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
              value: applicationInsights.properties.ConnectionString
            }
            {
              name: 'BANK_COMPLIANCE_DATABASE_URL'
              secretRef: 'database-url'
            }
            {
              name: 'BANK_COMPLIANCE_INITIALIZE_DEMO_RUNTIME'
              value: 'false'
            }
            {
              name: 'BANK_COMPLIANCE_PUBLIC_STORAGE_ACCOUNT'
              value: publicStorage.name
            }
            {
              name: 'BANK_COMPLIANCE_CONFIDENTIAL_STORAGE_ACCOUNTS'
              value: confidentialStorageAccountsCsv
            }
            {
              name: 'BANK_COMPLIANCE_ALERT_WEBHOOK_URL'
              value: alertWebhookUrl
            }
            {
              name: 'BANK_COMPLIANCE_ALLOWED_REGIONS'
              value: join(confidentialDataRegions, ',')
            }
            {
              name: 'BANK_COMPLIANCE_IDENTITY_CLIENT_ID'
              value: backendIdentity.properties.clientId
            }
            {
              name: 'BANK_COMPLIANCE_KEY_VAULT_URI'
              value: keyVault.properties.vaultUri
            }
            {
              name: 'BANK_COMPLIANCE_ENABLE_PILOT_AUTH'
              value: string(enablePilotAuth)
            }
            {
              name: 'BANK_COMPLIANCE_AUTH_CLIENT_ID'
              value: authClientId
            }
            {
              name: 'BANK_COMPLIANCE_CORS_ORIGINS'
              value: join(backendCorsAllowedOrigins, ',')
            }
            {
              name: 'BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD'
              value: bootstrapAdminPassword
            }
            {
              name: 'BANK_COMPLIANCE_SESSION_SECRET'
              value: sessionSecret
            }
            {
              name: 'BANK_COMPLIANCE_SESSION_COOKIE_SECURE'
              value: 'true'
            }
            {
              name: 'AZURE_OPENAI_ENDPOINT'
              value: azureOpenAiEndpoint
            }
            {
              name: 'AZURE_OPENAI_CHAT_DEPLOYMENT'
              value: azureOpenAiChatDeployment
            }
            {
              name: 'AZURE_OPENAI_API_VERSION'
              value: azureOpenAiApiVersion
            }
            {
              name: 'AZURE_OPENAI_AUTH_MODE'
              value: azureOpenAiAuthMode
            }
            {
              name: 'AZURE_OPENAI_TIMEOUT_SECONDS'
              value: string(azureOpenAiTimeoutSeconds)
            }
            {
              name: 'AZURE_CLIENT_ID'
              value: backendIdentity.properties.clientId
            }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
        }
      ], deploySchedulerWorker ? [schedulerContainer] : [])
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
    }
  }
}

resource containerRegistryPullAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (usePrivateRegistry) {
  name: guid(containerRegistry.id, backendIdentity.id, 'AcrPull')
  scope: containerRegistry
  properties: {
    principalId: backendIdentity.properties.principalId
    roleDefinitionId: acrPullRoleDefinitionId
    principalType: 'ServicePrincipal'
  }
}

module azureOpenAiUserAssignment 'modules/assign-openai-role.bicep' = if (azureOpenAiAuthMode == 'default' && !empty(azureOpenAiResourceId)) {
  name: 'assign-openai-user-role'
  scope: resourceGroup(azureOpenAiSubscriptionId, azureOpenAiResourceGroupName)
  params: {
    azureOpenAiAccountName: azureOpenAiAccountName
    principalId: backendIdentity.properties.principalId
    roleDefinitionId: cognitiveServicesOpenAiUserRoleDefinitionId
  }
}

resource frontendApp 'Microsoft.App/containerApps@2024-03-01' = if (deployFrontend) {
  name: frontendAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${backendIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      registries: usePrivateRegistry ? [
        {
          server: containerRegistry.properties.loginServer
          identity: backendIdentity.id
        }
      ] : []
      ingress: {
        external: true
        targetPort: 80
        transport: 'auto'
      }
    }
    template: {
      containers: [
        {
          name: 'frontend'
          image: frontendImage
          env: [
            {
              name: 'VITE_API_BASE_URL'
              value: resolvedFrontendApiBaseUrl
            }
            {
              name: 'VITE_ENABLE_PILOT_AUTH'
              value: string(enablePilotAuth)
            }
            {
              name: 'VITE_AUTH_CLIENT_ID'
              value: authClientId
            }
          ]
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
    }
  }
}

output backendUrl string = backendUrl
output frontendUrl string = deployFrontend ? 'https://${frontendApp.properties.configuration.ingress.fqdn}' : ''
output schedulerWorkerMode string = deploySchedulerWorker ? 'sidecar' : 'disabled'
output postgresServerFqdn string = postgresServer.properties.fullyQualifiedDomainName
output postgresDatabaseName string = postgresDatabase.name
output publicStorageAccountName string = publicStorage.name
output confidentialStorageAccountNames array = confidentialStorageAccountNames
output managedIdentityClientId string = backendIdentity.properties.clientId
output managedIdentityPrincipalId string = backendIdentity.properties.principalId
output keyVaultUri string = keyVault.properties.vaultUri
