param(
    [Parameter(Mandatory = $true)]
    [string]$ResourceGroup,
    [Parameter(Mandatory = $true)]
    [string]$EnvironmentName,
    [Parameter(Mandatory = $true)]
    [string]$Location,
    [Parameter(Mandatory = $true)]
    [string]$BackendImage,
    [string]$FrontendImage = "",
    [string]$FrontendApiBaseUrl = "",
    [string]$AlertWebhookUrl = "",
    [string]$TemplateFile = "infra/azure/main.bicep"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$templatePath = Join-Path $root $TemplateFile

if (-not (Test-Path $templatePath)) {
    throw "Template not found: $templatePath"
}

az group create --name $ResourceGroup --location $Location | Out-Null

$deploymentName = "bankcompliance-wave4-" + (Get-Date -Format "yyyyMMddHHmmss")

$params = @(
    "envName=$EnvironmentName"
    "location=$Location"
    "backendImage=$BackendImage"
    "alertWebhookUrl=$AlertWebhookUrl"
)

if ($FrontendImage) {
    $params += "frontendImage=$FrontendImage"
    $params += "frontendApiBaseUrl=$FrontendApiBaseUrl"
}

az deployment group create `
    --resource-group $ResourceGroup `
    --name $deploymentName `
    --template-file $templatePath `
    --parameters $params
