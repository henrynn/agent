param(
    [int]$PollIntervalSeconds = 60,
    [switch]$Once,
    [string]$JobTypes = ""
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$command = @(
    "Set-Location '$root'"
    "`$envFile = Join-Path '$root' 'backend/.env'"
    "if (Test-Path `$envFile) { Get-Content `$envFile | ForEach-Object { if (-not `$_ -or `$_ -match '^[#\s]') { return }; `$parts = `$_ -split '=', 2; if (`$parts.Length -eq 2) { Set-Item -Path (\"Env:{0}\" -f `$parts[0]) -Value `$parts[1] } } }"
    "python -m backend.app.scheduler_worker --poll-interval-seconds $PollIntervalSeconds"
) -join "; "
if ($Once) {
    $command += " --once"
}
if ($JobTypes) {
    $command += " --job-types '$JobTypes'"
}

$shell = Get-Command pwsh -ErrorAction SilentlyContinue
if (-not $shell) {
    $shell = Get-Command powershell -ErrorAction Stop
}

Start-Process -FilePath $shell.Source -ArgumentList @("-NoExit", "-Command", $command) | Out-Null
Write-Host "Scheduler worker started from $root"