# FIN012 P0.01.D — reproducible x64 developer environment bring-up.
# Usage (from any shell):  powershell -NoProfile -ExecutionPolicy Bypass -File vsdev.ps1
# Prints tool versions and leaves the caller's environment untouched
# (child scope only). Pass -Stay to keep an interactive developer prompt.
param([switch]$Stay)

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (-not (Test-Path $vswhere)) { Write-Error "vswhere missing - VS Build Tools not installed"; exit 1 }

$vsRoot = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 `
           -property installationPath
if (-not $vsRoot) { Write-Error "no VS installation with MSVC x64/x86 tools found"; exit 1 }
Write-Host "VS root: $vsRoot"

$vcvars = Join-Path $vsRoot 'VC\Auxiliary\Build\vcvars64.bat'
if (-not (Test-Path $vcvars)) { Write-Error "vcvars64.bat not found at $vcvars"; exit 1 }

# Import the environment vcvars64.bat sets (cmd -> this session)
$envScript = "`"$vcvars`" & set"
$envOut = cmd /c $envScript
foreach ($line in $envOut) {
    if ($line -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        Set-Item -Path "Env:$($Matches[1])" -Value $Matches[2]
    }
}

Write-Host "--- tool identity ---"
foreach ($t in 'cl','link','cmake','ninja','clang','clang-cl','msbuild') {
    $c = Get-Command $t -ErrorAction SilentlyContinue
    if ($c) { Write-Host ("{0,-9} {1}" -f $t, $c.Source) } else { Write-Host ("{0,-9} NOT FOUND" -f $t) }
}
& cl /Bv 2>&1 | Select-Object -First 6
& cmake --version 2>&1 | Select-Object -First 1
& ninja --version 2>&1 | Select-Object -First 1
& clang --version 2>&1 | Select-Object -First 1

if ($Stay) { Write-Host 'developer environment active (this shell)' }
