# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
<#
.SYNOPSIS
Start the pinned MinerU2.5 llama.cpp HIP server on Windows.

.DESCRIPTION
The quality-verified profile is intentionally single-slot: Q8_0 text + Q8_0
mmproj, all layers on HIP, flash attention enabled, and 8192 tokens of context.
The script records hashes, the exact command, PID, health response, model list,
and startup logs in LogDir.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $BinaryDir,
    [Parameter(Mandatory = $true)]
    [string] $ModelDir,
    [string] $LogDir = "",
    [int] $Port = 8266,
    [string] $Alias = "mineru-pro"
)
$ErrorActionPreference = "Stop"

$server = Join-Path $BinaryDir "llama-server.exe"
$textModel = Join-Path $ModelDir "text-q8_0.gguf"
$mmproj = Join-Path $ModelDir "mmproj-q8_0.gguf"
foreach ($path in @($server, $textModel, $mmproj)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Required llama.cpp input not found: $path"
    }
}
if ([string]::IsNullOrWhiteSpace($LogDir)) {
    $LogDir = Join-Path $PSScriptRoot "..\tmp\llamacpp-windows-server"
}
$LogDir = [System.IO.Path]::GetFullPath($LogDir)
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$arguments = @(
    "-m", $textModel,
    "--mmproj", $mmproj,
    "-c", "8192",
    "-np", "1",
    "-ngl", "all",
    "-fa", "on",
    "--image-min-tokens", "1024",
    "--image-max-tokens", "1600",
    "--special",
    "-a", $Alias,
    "--host", "127.0.0.1",
    "--port", "$Port",
    "--metrics"
)
$stdout = Join-Path $LogDir "stdout.log"
$stderr = Join-Path $LogDir "stderr.log"
$process = Start-Process `
    -FilePath $server `
    -ArgumentList $arguments `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr `
    -PassThru

$ready = $false
for ($attempt = 0; $attempt -lt 120; $attempt++) {
    if ($process.HasExited) {
        break
    }
    try {
        $health = Invoke-RestMethod `
            -Uri "http://127.0.0.1:$Port/health" `
            -TimeoutSec 2
        $ready = $true
        break
    }
    catch {
        Start-Sleep -Seconds 1
        $process.Refresh()
    }
}
if (-not $ready) {
    Get-Content -LiteralPath $stderr -Tail 100 -ErrorAction SilentlyContinue
    throw "llama-server did not become healthy on port $Port"
}

$models = Invoke-RestMethod `
    -Uri "http://127.0.0.1:$Port/v1/models" `
    -TimeoutSec 10
$slots = Invoke-RestMethod `
    -Uri "http://127.0.0.1:$Port/slots" `
    -TimeoutSec 10
$savedErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$versionLines = @(& $server --version 2>&1)
$ErrorActionPreference = $savedErrorActionPreference
$version = ($versionLines | ForEach-Object { "$_" } |
    Where-Object { $_ -match "version:|built with" }) -join " | "
$launch = [ordered]@{
    schema_version = 1
    started_at_utc = [DateTime]::UtcNow.ToString("o")
    pid = $process.Id
    port = $Port
    alias = $Alias
    command = @($server) + $arguments
    binary = [ordered]@{
        path = $server
        sha256 = (Get-FileHash -LiteralPath $server -Algorithm SHA256).Hash.ToLowerInvariant()
        version = "$version"
    }
    text_model = [ordered]@{
        path = $textModel
        sha256 = (Get-FileHash -LiteralPath $textModel -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    mmproj = [ordered]@{
        path = $mmproj
        sha256 = (Get-FileHash -LiteralPath $mmproj -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    health = $health
    models = $models
    slots = $slots
}
$launch | ConvertTo-Json -Depth 12 |
    Set-Content -LiteralPath (Join-Path $LogDir "launch.json") -Encoding UTF8
Set-Content -LiteralPath (Join-Path $LogDir "llama-server.pid") `
    -Value "$($process.Id)" -Encoding ASCII

Write-Output "READY pid=$($process.Id) url=http://127.0.0.1:$Port/v1"
Write-Output "Evidence: $(Join-Path $LogDir 'launch.json')"
