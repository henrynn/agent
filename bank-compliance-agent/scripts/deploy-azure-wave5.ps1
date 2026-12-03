param(
    [Parameter(Mandatory = $true)]
    [string]$ResourceGroup,
    [Parameter(Mandatory = $true)]
    [string]$EnvironmentName,
    [Parameter(Mandatory = $true)]
    [string]$Location,
    [Parameter(Mandatory = $true)]
    [string]$ContainerRegistryName,
    [string]$ImageTag = "wave5",
    [string]$BackendImage = "",
    [string]$FrontendImage = "",
    [string]$FrontendApiBaseUrl = "",
    [string]$AlertWebhookUrl = "",
    [bool]$DeploySchedulerWorker = $true,
    [int]$SchedulerPollIntervalSeconds = 60,
    [string[]]$ConfidentialDataRegions = @("apac-north", "apac-south"),
    [bool]$EnablePilotAuth = $true,
    [string]$AuthClientId = "",
    [string]$BootstrapAdminPassword = "",
    [string]$SessionSecret = "",
    [string]$PostgresAdminLogin = "bcadmin",
    [string]$PostgresDatabaseName = "bankcompliance",
    [string]$PostgresAdminPassword = "",
    [switch]$ProvisionAzureOpenAi,
    [string]$AzureOpenAiAccountName = "",
    [string]$AzureOpenAiDeploymentName = "gpt-45-review",
    [string]$AzureOpenAiModelName = "gpt-4.5",
    [string]$AzureOpenAiModelVersion = "",
    [string]$AzureOpenAiAccountSku = "S0",
    [string]$AzureOpenAiDeploymentSkuName = "Standard",
    [int]$AzureOpenAiDeploymentSkuCapacity = 10,
    [string]$AzureOpenAiApiVersion = "2025-03-01-preview",
    [string]$BackendEnvFile = "backend/.env",
    [string]$TemplateFile = "infra/azure/main.bicep"
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$env:AZURE_CORE_NO_COLOR = "1"

$root = Split-Path -Parent $PSScriptRoot
$templatePath = Join-Path $root $TemplateFile
$aoaiScriptPath = Join-Path $PSScriptRoot "provision-azure-openai.ps1"
$backendEnvPath = if ([System.IO.Path]::IsPathRooted($BackendEnvFile)) { $BackendEnvFile } else { Join-Path $root $BackendEnvFile }

function Get-EnvFileValue {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,
        [Parameter(Mandatory = $true)]
        [string]$Name
    )

    if (-not (Test-Path $Path)) {
        return $null
    }

    foreach ($line in Get-Content $Path) {
        if (-not $line) { continue }
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith('#') -or -not $trimmed.Contains('=')) {
            continue
        }
        $parts = $trimmed -split '=', 2
        if ($parts.Length -ne 2) {
            continue
        }
        if ($parts[0].Trim() -ne $Name) {
            continue
        }
        return $parts[1].Trim().Trim("'`"")
    }

    return $null
}

if (-not (Test-Path $templatePath)) {
    throw "Template not found: $templatePath"
}

if (-not (Test-Path $aoaiScriptPath)) {
    throw "Azure OpenAI script not found: $aoaiScriptPath"
}

if (-not $BootstrapAdminPassword) {
    $BootstrapAdminPassword = Get-EnvFileValue -Path $backendEnvPath -Name "BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD"
}

if (-not $SessionSecret) {
    $SessionSecret = Get-EnvFileValue -Path $backendEnvPath -Name "BANK_COMPLIANCE_SESSION_SECRET"
}

if (-not $BootstrapAdminPassword) {
    throw "Bootstrap admin password is required. Set -BootstrapAdminPassword or BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD in $backendEnvPath."
}

if (-not $SessionSecret) {
    throw "Session secret is required. Set -SessionSecret or BANK_COMPLIANCE_SESSION_SECRET in $backendEnvPath."
}

az group create --name $ResourceGroup --location $Location | Out-Null

$azureOpenAi = $null
if ($ProvisionAzureOpenAi) {
    if (-not $AzureOpenAiAccountName) {
        $AzureOpenAiAccountName = ("bc{0}aoai" -f $EnvironmentName).ToLowerInvariant()
    }

    $azureOpenAiJson = & $aoaiScriptPath `
        -ResourceGroup $ResourceGroup `
        -Location $Location `
        -AccountName $AzureOpenAiAccountName `
        -DeploymentName $AzureOpenAiDeploymentName `
        -ModelName $AzureOpenAiModelName `
        -ModelVersion $AzureOpenAiModelVersion `
        -AccountSku $AzureOpenAiAccountSku `
        -DeploymentSkuName $AzureOpenAiDeploymentSkuName `
        -DeploymentSkuCapacity $AzureOpenAiDeploymentSkuCapacity `
        -ApiVersion $AzureOpenAiApiVersion `
        -BackendEnvFile $BackendEnvFile
    $azureOpenAi = $azureOpenAiJson | ConvertFrom-Json
}

$acrJson = az acr create --name $ContainerRegistryName --resource-group $ResourceGroup --location $Location --sku Basic --admin-enabled false --query "{name:name,loginServer:loginServer}" -o json
$acr = $acrJson | ConvertFrom-Json

if (-not $PostgresAdminPassword) {
    $PostgresAdminPassword = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | ForEach-Object { [char]$_ })
}

if (-not $BackendImage) {
    az acr build --registry $acr.name --image "bankcompliance-backend:$ImageTag" --file (Join-Path $root "infra/containers/backend.Dockerfile") $root --no-logs | Out-Null
    $BackendImage = "$($acr.loginServer)/bankcompliance-backend:$ImageTag"
}

if (-not $FrontendImage) {
    az acr build --registry $acr.name --image "bankcompliance-frontend:$ImageTag" --file (Join-Path $root "infra/containers/frontend.Dockerfile") $root --no-logs | Out-Null
    $FrontendImage = "$($acr.loginServer)/bankcompliance-frontend:$ImageTag"
}

$backendImage = $BackendImage

$deploymentName = "bankcompliance-wave5-" + (Get-Date -Format "yyyyMMddHHmmss")
$parameterFile = Join-Path ([System.IO.Path]::GetTempPath()) ("bankcompliance-azure-" + [System.Guid]::NewGuid().ToString() + ".json")
$parameterObject = @{
    '$schema' = 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#'
    contentVersion = '1.0.0.0'
    parameters = @{
        envName = @{ value = $EnvironmentName }
        location = @{ value = $Location }
        backendImage = @{ value = $backendImage }
        containerRegistryName = @{ value = $acr.name }
        alertWebhookUrl = @{ value = $AlertWebhookUrl }
        deploySchedulerWorker = @{ value = $DeploySchedulerWorker }
        schedulerPollIntervalSeconds = @{ value = $SchedulerPollIntervalSeconds }
        confidentialDataRegions = @{ value = $ConfidentialDataRegions }
        enablePilotAuth = @{ value = $EnablePilotAuth }
        authClientId = @{ value = $AuthClientId }
        bootstrapAdminPassword = @{ value = $BootstrapAdminPassword }
        sessionSecret = @{ value = $SessionSecret }
        postgresAdminLogin = @{ value = $PostgresAdminLogin }
        postgresAdminPassword = @{ value = $PostgresAdminPassword }
        postgresDatabaseName = @{ value = $PostgresDatabaseName }
        frontendImage = @{ value = $FrontendImage }
        frontendApiBaseUrl = @{ value = $FrontendApiBaseUrl }
        azureOpenAiEndpoint = @{ value = if ($azureOpenAi) { $azureOpenAi.endpoint } else { "" } }
        azureOpenAiChatDeployment = @{ value = if ($azureOpenAi) { $azureOpenAi.deploymentName } else { "" } }
        azureOpenAiApiVersion = @{ value = if ($azureOpenAi) { $azureOpenAi.apiVersion } else { $AzureOpenAiApiVersion } }
        azureOpenAiAuthMode = @{ value = if ($azureOpenAi) { "default" } else { "default" } }
    }
}

$parameterObject | ConvertTo-Json -Depth 8 | Set-Content -Path $parameterFile -Encoding utf8

$outputs = az deployment group create `
    --resource-group $ResourceGroup `
    --name $deploymentName `
    --template-file $templatePath `
    --parameters "@$parameterFile" `
    --query properties.outputs -o json

Remove-Item $parameterFile -ErrorAction SilentlyContinue

$deploymentOutputs = $outputs | ConvertFrom-Json

if ($azureOpenAi -and $deploymentOutputs.managedIdentityPrincipalId.value) {
    $aoaiAccountId = az cognitiveservices account show --name $azureOpenAi.accountName --resource-group $ResourceGroup --query id -o tsv
    $existingRole = az role assignment list --assignee-object-id $deploymentOutputs.managedIdentityPrincipalId.value --scope $aoaiAccountId --query "[?roleDefinitionName=='Cognitive Services OpenAI User'] | [0].id" -o tsv
    if (-not $existingRole) {
        az role assignment create --assignee-object-id $deploymentOutputs.managedIdentityPrincipalId.value --assignee-principal-type ServicePrincipal --role "Cognitive Services OpenAI User" --scope $aoaiAccountId | Out-Null
    }
}

Write-Host "Backend URL: $($deploymentOutputs.backendUrl.value)"
if ($deploymentOutputs.frontendUrl.value) {
    Write-Host "Frontend URL: $($deploymentOutputs.frontendUrl.value)"
}
Write-Host "PostgreSQL Server: $($deploymentOutputs.postgresServerFqdn.value)"
Write-Host "Key Vault URI: $($deploymentOutputs.keyVaultUri.value)"
if ($azureOpenAi) {
    Write-Host "Azure OpenAI Endpoint: $($azureOpenAi.endpoint)"
    Write-Host "Azure OpenAI Deployment: $($azureOpenAi.deploymentName)"
    Write-Host "Backend .env: $($azureOpenAi.backendEnvFile)"
}
