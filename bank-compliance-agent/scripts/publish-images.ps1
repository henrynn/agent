param(
    [Parameter(Mandatory = $true)]
    [string]$ResourceGroup,
    [Parameter(Mandatory = $true)]
    [string]$Location,
    [Parameter(Mandatory = $true)]
    [string]$ContainerRegistryName,
    [string]$ImageTag = "wave5",
    [switch]$SkipBackend,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$env:AZURE_CORE_NO_COLOR = "1"

$root = Split-Path -Parent $PSScriptRoot

az group create --name $ResourceGroup --location $Location | Out-Null

$acrJson = az acr create --name $ContainerRegistryName --resource-group $ResourceGroup --location $Location --sku Basic --admin-enabled false --query "{name:name,loginServer:loginServer}" -o json
$acr = $acrJson | ConvertFrom-Json

if (-not $SkipBackend) {
    az acr build --registry $acr.name --image "bankcompliance-backend:$ImageTag" --file (Join-Path $root "infra/containers/backend.Dockerfile") $root --no-logs | Out-Null
}

if (-not $SkipFrontend) {
    az acr build --registry $acr.name --image "bankcompliance-frontend:$ImageTag" --file (Join-Path $root "infra/containers/frontend.Dockerfile") $root --no-logs | Out-Null
}

[ordered]@{
    imageTag = $ImageTag
    backendImage = "$($acr.loginServer)/bankcompliance-backend:$ImageTag"
    frontendImage = "$($acr.loginServer)/bankcompliance-frontend:$ImageTag"
    registryName = $acr.name
    registryLoginServer = $acr.loginServer
} | ConvertTo-Json