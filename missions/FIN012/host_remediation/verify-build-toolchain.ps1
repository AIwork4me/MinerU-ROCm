# FIN012 P0.01 deliverable — verify-build-toolchain.ps1
# Non-destructive verification: locates the toolchain, runs the developer-env
# bring-up, executes TC01-TC04 (add -WithHip for TC05 once HIP SDK compile
# tools are confirmed) and reports PASS/FAIL per test.
# Exit 0 only if every selected test passes.
param(
    [switch]$WithHip,
    [string]$HipCompiler = 'hipcc',
    [string]$ClangPath = 'clang++'
)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot

# import developer environment (vcvars64) in this process
& powershell -NoProfile -ExecutionPolicy Bypass -File "$here\vsdev.ps1" | Tee-Object "$here\logs\vsdev_bringup.log"
# re-import into THIS session (vsdev.ps1 above printed identity only)
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vsRoot  = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
$vcvars  = Join-Path $vsRoot 'VC\Auxiliary\Build\vcvars64.bat'
$envOut  = cmd /c "`"$vcvars`" & set"
foreach ($line in $envOut) {
    if ($line -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { Set-Item "Env:$($Matches[1])" $Matches[2] }
}

& powershell -NoProfile -ExecutionPolicy Bypass -File "$here\toolchain_qual\run_tc_qual.ps1" `
    -OutDir "$here\toolchain_qual\results" -ClangPath $ClangPath `
    $(if ($WithHip) { '-WithHip' }) $(if ($WithHip) { '-HipCompiler'; $HipCompiler })
exit $LASTEXITCODE
