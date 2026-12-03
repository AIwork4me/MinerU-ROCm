# FIN012 P0.01 deliverable — setup-build-toolchain.ps1
# Idempotent, official-channel toolchain setup (owner authorization: order
# v1.1 section 0.1 MB-005). Installs ONLY what is missing; prefers VS
# components; never third-party scripts. Requires an elevated shell (the
# winget bootstrapper elevates via UAC when run interactively).
param(
    [switch]$SkipVs,     # use when VS Build Tools already installed
    [switch]$AddLLVM,    # additionally install LLVM/Clang via winget
    [switch]$AddNinja    # additionally install Ninja via winget
)
$ErrorActionPreference = 'Stop'

function Test-Elevated {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    (New-Object Security.Principal.WindowsPrincipal $id).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)
}
$elevated = Test-Elevated
Write-Host "elevated: $elevated (UAC consent required for machine-wide installs)"

if (-not $SkipVs) {
    $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $hasMsvc = $false
    if (Test-Path $vswhere) {
        $hasMsvc = [bool](& $vswhere -latest -products * `
            -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath)
    }
    if ($hasMsvc) {
        Write-Host 'VS Build Tools with MSVC v143 already present - adding nothing'
    } else {
        # VCTools workload + recommended (brings MSVC v143, Win SDK, CMake, Ninja)
        winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --source winget `
            --accept-package-agreements --accept-source-agreements `
            --override "--quiet --wait --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
        if ($LASTEXITCODE -ne 0) { Write-Error "VS Build Tools install failed (exit $LASTEXITCODE)" }
    }
}

if ($AddLLVM -and -not (Get-Command clang -ErrorAction SilentlyContinue)) {
    winget install --id LLVM.LLVM --exact --source winget `
        --accept-package-agreements --accept-source-agreements
}
if ($AddNinja -and -not (Get-Command ninja -ErrorAction SilentlyContinue)) {
    winget install --id Ninja-build.Ninja --exact --source winget `
        --accept-package-agreements --accept-source-agreements
}

Write-Host 'setup done - run verify-build-toolchain.ps1 next'
