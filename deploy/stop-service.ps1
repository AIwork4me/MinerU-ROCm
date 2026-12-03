# stop-service.ps1 — ordered shutdown with GPU release verification
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent)
)
$ErrorActionPreference = "Continue"
$py = Join-Path $RepoRoot ".runtime\rc-venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

# 1. stop VLM engine by pidfile (if RC-booted)
$vlmPid = Join-Path $RepoRoot ".runtime\upstream\llamacpp-b9892-win-hip\extracted\rc_vlm.pid"
if (Test-Path $vlmPid) {
    $proc = Get-Process -Id (Get-Content $vlmPid) -ErrorAction SilentlyContinue
    if ($proc) { Stop-Process -Id $proc.Id -Force; Write-Host "VLM engine stopped (pid $($proc.Id))" }
    Remove-Item $vlmPid -ErrorAction SilentlyContinue
}

# 2. stop doclib service
& $py -m mineru.cli.server stop 2>&1 | Select-Object -First 3

# 3. verify GPU release: no llama-server/python holding our engine dir
Start-Sleep -Seconds 3
$left = Get-Process -Name "llama-server" -ErrorAction SilentlyContinue
if ($left) {
    Write-Host "WARNING: llama-server processes remain: $($left.Id -join ',')" 
    exit 1
}
Write-Host "stopped; GPU released."
exit 0
