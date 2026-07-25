# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
<#
.SYNOPSIS
Run MinerU2.5 through a local llama.cpp HIP server on Windows.

.DESCRIPTION
Writes one Markdown file per image plus an auditable `_run_stats.json` whose
engine is `vlm-llamacpp`. The paths passed here are hashed by the adapter and
stored in run stats. Use -SkipExisting to resume an interrupted run safely.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Python,
    [Parameter(Mandatory = $true)]
    [string] $ImagesDir,
    [Parameter(Mandatory = $true)]
    [string] $OutDir,
    [Parameter(Mandatory = $true)]
    [string] $BinaryPath,
    [Parameter(Mandatory = $true)]
    [string] $TextModelPath,
    [Parameter(Mandatory = $true)]
    [string] $MmprojPath,
    [string] $ServerUrl = "http://127.0.0.1:8266/v1",
    [string] $ModelName = "mineru-pro",
    [string] $BuildCommit = "ee445f93d8a0a5033a46d1960e901ef5caec9a41",
    [switch] $SkipExisting
)
$ErrorActionPreference = "Stop"

foreach ($path in @($Python, $BinaryPath, $TextModelPath, $MmprojPath)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Required file not found: $path"
    }
}
if (-not (Test-Path -LiteralPath $ImagesDir -PathType Container)) {
    throw "Images directory not found: $ImagesDir"
}
$baseUrl = $ServerUrl.TrimEnd("/")
if ($baseUrl.EndsWith("/v1")) {
    $baseUrl = $baseUrl.Substring(0, $baseUrl.Length - 3)
}
$health = Invoke-RestMethod -Uri "$baseUrl/health" -TimeoutSec 10
if ($health.status -ne "ok") {
    throw "llama.cpp server is not healthy at $ServerUrl"
}

$repoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$env:PYTHONPATH = Join-Path $repoRoot "src"
$venvScripts = Join-Path $repoRoot ".venv\Scripts"
$env:PATH = "$venvScripts;$env:PATH"
$arguments = @(
    "-m", "mineru_rocm.dispatcher",
    "--img-dir", $ImagesDir,
    "--out-dir", $OutDir,
    "--platform", "windows-hip",
    "--backend", "vlm-llamacpp",
    "--server-url", $ServerUrl,
    "--api-model-name", $ModelName,
    "--llamacpp-binary-path", $BinaryPath,
    "--llamacpp-text-model-path", $TextModelPath,
    "--llamacpp-mmproj-path", $MmprojPath,
    "--llamacpp-build-commit", $BuildCommit
)
if ($SkipExisting) {
    $arguments += "--skip-existing"
}

& $Python @arguments
if ($LASTEXITCODE -ne 0) {
    throw "MinerU llama.cpp dispatcher exited $LASTEXITCODE"
}
