# collect-diagnostics.ps1 — redacted diagnostics bundle for RC support
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$Out = "$env:TEMP\mineru_rc_diagnostics"
)
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
# service state
Get-Process -Name "llama-server","python" -ErrorAction SilentlyContinue |
    Select-Object Id,ProcessName,StartTime |
    ConvertTo-Json | Out-File "$Out\processes.json" -Encoding utf8
# GPU state
Get-CimInstance Win32_VideoController |
    Select-Object Name,DriverVersion,DriverDate,AdapterRAM |
    ConvertTo-Json | Out-File "$Out\gpu.json" -Encoding utf8
# recent logs (doclib + vlm), redacted of local identity
$red = { param($t) $t -replace $env:USERNAME, "<user>" -replace [regex]::Escape($RepoRoot), "<repo>" }
foreach ($f in @(
    "$env:USERPROFILE\.mineru\logs\doclib.parse-server.stderr.log",
    "$RepoRoot\.runtime\upstream\llamacpp-b9892-win-hip\extracted\rc_vlm.log")) {
    if (Test-Path $f) {
        $tail = Get-Content $f -Tail 200 -ErrorAction SilentlyContinue | ForEach-Object { & $red $_ }
        $tail | Out-File "$Out\$(Split-Path $f -Leaf)" -Encoding utf8
    }
}
Write-Host "diagnostics bundle: $Out"
