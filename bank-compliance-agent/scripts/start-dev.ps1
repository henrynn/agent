param(
    [string]$BackendHost = "127.0.0.1",
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5173
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$backendPath = Join-Path $root "backend"
$frontendPath = Join-Path $root "frontend"

if (-not (Test-Path $backendPath)) {
    throw "Backend directory not found: $backendPath"
}

if (-not (Test-Path $frontendPath)) {
    throw "Frontend directory not found: $frontendPath"
}

$shell = Get-Command pwsh -ErrorAction SilentlyContinue
if (-not $shell) {
    $shell = Get-Command powershell -ErrorAction Stop
}

$backendCommand = @(
    "Set-Location '$backendPath'"
    "`$envFile = Join-Path '$backendPath' '.env'"
    "`$envArgs = if (Test-Path `$envFile) { '--env-file .env' } else { '' }"
    "python -m uvicorn app.main:app --reload --host $BackendHost --port $BackendPort `$envArgs"
) -join "; "

$frontendCommand = @(
    "Set-Location '$frontendPath'"
    "`$env:VITE_API_BASE_URL = 'http://${BackendHost}:${BackendPort}'"
    "npm run frontend:dev -- --host $BackendHost --port $FrontendPort"
) -join "; "

Start-Process -FilePath $shell.Source -ArgumentList @("-NoExit", "-Command", $backendCommand) | Out-Null
Start-Process -FilePath $shell.Source -ArgumentList @("-NoExit", "-Command", $frontendCommand) | Out-Null

Write-Host "Backend started at http://${BackendHost}:${BackendPort}"
Write-Host "Frontend started at http://${BackendHost}:${FrontendPort}"
