param(
    [Parameter(Mandatory = $true)]
    [string]$ResourceGroup,
    [Parameter(Mandatory = $true)]
    [string]$Location,
    [Parameter(Mandatory = $true)]
    [string]$AccountName,
    [string]$DeploymentName = "gpt-45-review",
    [string]$ModelName = "gpt-4.5",
    [string]$ModelVersion = "",
    [string]$ModelFormat = "OpenAI",
    [string]$AccountSku = "S0",
    [string]$DeploymentSkuName = "Standard",
    [int]$DeploymentSkuCapacity = 10,
    [string]$ApiVersion = "2025-03-01-preview",
    [string]$BackendEnvFile = "backend/.env",
    [switch]$SkipEnvWrite
)

$ErrorActionPreference = "Stop"
$env:AZURE_CORE_NO_COLOR = "1"

$root = Split-Path -Parent $PSScriptRoot
$envFilePath = if ([System.IO.Path]::IsPathRooted($BackendEnvFile)) { $BackendEnvFile } else { Join-Path $root $BackendEnvFile }

function Get-JsonOutput {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Command
    )

    $output = & $Command[0] $Command[1..($Command.Length - 1)]
    if (-not $output) {
        return $null
    }
    return $output | ConvertFrom-Json
}

function Get-ModelSelection {
    param(
        [Parameter(Mandatory = $true)]
        [array]$Models,
        [Parameter(Mandatory = $true)]
        [string]$DesiredModel,
        [Parameter(Mandatory = $true)]
        [string]$DesiredFormat,
        [string]$DesiredVersion
    )

    $matching = @($Models | Where-Object {
        $_.name -eq $DesiredModel -and $_.format -eq $DesiredFormat
    })

    if ($DesiredVersion) {
        $matching = @($matching | Where-Object { $_.version -eq $DesiredVersion })
    }

    if (-not $matching.Count) {
        $available = $Models | Where-Object { $_.format -eq $DesiredFormat } | Select-Object -First 10 -Property name, version
        $availableJson = $available | ConvertTo-Json -Depth 4
        throw "No Azure OpenAI model matched name '$DesiredModel' format '$DesiredFormat' version '$DesiredVersion'. Available samples: $availableJson"
    }

    return $matching | Sort-Object version -Descending | Select-Object -First 1
}

$account = $null
try {
    $account = Get-JsonOutput -Command @(
        "az", "cognitiveservices", "account", "show",
        "--name", $AccountName,
        "--resource-group", $ResourceGroup,
        "-o", "json"
    )
} catch {
    $account = $null
}

if (-not $account) {
    $account = Get-JsonOutput -Command @(
        "az", "cognitiveservices", "account", "create",
        "--name", $AccountName,
        "--resource-group", $ResourceGroup,
        "--location", $Location,
        "--kind", "OpenAI",
        "--sku", $AccountSku,
        "--custom-domain", $AccountName,
        "-o", "json"
    )
}

$models = Get-JsonOutput -Command @(
    "az", "cognitiveservices", "account", "list-models",
    "--name", $AccountName,
    "--resource-group", $ResourceGroup,
    "-o", "json"
)

$selectedModel = Get-ModelSelection -Models $models -DesiredModel $ModelName -DesiredFormat $ModelFormat -DesiredVersion $ModelVersion

$deployment = $null
try {
    $deployment = Get-JsonOutput -Command @(
        "az", "cognitiveservices", "account", "deployment", "show",
        "--name", $AccountName,
        "--resource-group", $ResourceGroup,
        "--deployment-name", $DeploymentName,
        "-o", "json"
    )
} catch {
    $deployment = $null
}

if (-not $deployment) {
    $deployment = Get-JsonOutput -Command @(
        "az", "cognitiveservices", "account", "deployment", "create",
        "--name", $AccountName,
        "--resource-group", $ResourceGroup,
        "--deployment-name", $DeploymentName,
        "--model-name", $selectedModel.name,
        "--model-version", $selectedModel.version,
        "--model-format", $selectedModel.format,
        "--sku-name", $DeploymentSkuName,
        "--sku-capacity", "$DeploymentSkuCapacity",
        "-o", "json"
    )
}

$endpoint = if ($account.properties.endpoint) { $account.properties.endpoint } else { "https://$AccountName.openai.azure.com/" }

if (-not $SkipEnvWrite) {
    $envContent = @(
        "AZURE_OPENAI_ENDPOINT=$endpoint"
        "AZURE_OPENAI_CHAT_DEPLOYMENT=$DeploymentName"
        "AZURE_OPENAI_API_VERSION=$ApiVersion"
        "AZURE_OPENAI_AUTH_MODE=default"
    ) -join [Environment]::NewLine

    Set-Content -Path $envFilePath -Value ($envContent + [Environment]::NewLine) -Encoding utf8
}

[pscustomobject]@{
    accountName = $AccountName
    deploymentName = $DeploymentName
    endpoint = $endpoint
    modelName = $selectedModel.name
    modelVersion = $selectedModel.version
    modelFormat = $selectedModel.format
    apiVersion = $ApiVersion
    backendEnvFile = $envFilePath
} | ConvertTo-Json -Depth 5