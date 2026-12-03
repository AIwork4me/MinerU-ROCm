# FIN012 P0.01.E — toolchain qualification runner (TC01-TC04; TC05 via -WithHip)
# Must run inside a VS x64 developer environment (vcvars64/VsDevCmd) so that
# cl/link/cmake/ninja/clang are on PATH. Emits CPP_TOOLCHAIN_QUALIFICATION.json.
param(
    [string]$OutDir = "$PSScriptRoot\results",
    [switch]$WithHip,           # also run TC05 (requires hipcc available)
    [string]$HipCompiler = "hipcc",
    [string]$ClangPath = "clang++"   # wheel clang++ recommended (see verify script)
)
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$results = [ordered]@{
    schema_version = 1
    artifact_id    = 'FIN012_CPP_TOOLCHAIN_QUALIFICATION'
    generated_utc  = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    developer_env  = @{
        cl     = (Get-Command cl -ErrorAction SilentlyContinue).Source
        link   = (Get-Command link -ErrorAction SilentlyContinue).Source
        cmake  = (Get-Command cmake -ErrorAction SilentlyContinue).Source
        ninja  = (Get-Command ninja -ErrorAction SilentlyContinue).Source
        clang  = (Get-Command clang -ErrorAction SilentlyContinue).Source
        INCLUDE = $env:INCLUDE
        LIB      = $env:LIB
    }
    tests = @()
}

function Add-Test([string]$Id, [bool]$Pass, [string]$Detail) {
    $results.tests += [ordered]@{ id = $Id; pass = $Pass; detail = $Detail }
    $verdict = 'FAIL'; if ($Pass) { $verdict = 'PASS' }
    Write-Host ("{0} {1}: {2}" -f $verdict, $Id, $Detail)
}

function Run-Exe([string]$Path, [string]$ExpectPrefix) {
    $p = Start-Process -FilePath $Path -NoNewWindow -Wait -PassThru `
         -RedirectStandardOutput "$Path.stdout" -RedirectStandardError "$Path.stderr"
    $out = (Get-Content "$Path.stdout" -Raw -ErrorAction SilentlyContinue)
    if ($p.ExitCode -eq 0 -and $out -and $out.TrimStart().StartsWith($ExpectPrefix)) {
        return @{ pass = $true; detail = ($out.Trim() -replace '\r?\n', ' | ') }
    }
    return @{ pass = $false; detail = "exit=$($p.ExitCode) out=$out" }
}

# TC01 — MSVC C++20
& cl /nologo /std:c++20 /EHsc /W4 "$PSScriptRoot\tc01_cpp20.cpp" /Fe:"$OutDir\tc01.exe" 2>&1 |
    Out-File "$OutDir\tc01_build.log"
if ($LASTEXITCODE -eq 0) {
    $r = Run-Exe "$OutDir\tc01.exe" 'TC01_OK'
    Add-Test 'TC01_cpp20_msvc' $r.pass $r.detail
} else { Add-Test 'TC01_cpp20_msvc' $false (Get-Content "$OutDir\tc01_build.log" -Raw) }

# TC02 — Windows SDK API
& cl /nologo /std:c++20 /EHsc /W4 "$PSScriptRoot\tc02_winsdk.cpp" /Fe:"$OutDir\tc02.exe" `
    /link advapi32.lib user32.lib 2>&1 | Out-File "$OutDir\tc02_build.log"
if ($LASTEXITCODE -eq 0) {
    $r = Run-Exe "$OutDir\tc02.exe" 'TC02_OK'
    Add-Test 'TC02_winsdk' $r.pass $r.detail
} else { Add-Test 'TC02_winsdk' $false (Get-Content "$OutDir\tc02_build.log" -Raw) }

# TC03 — CMake + Ninja
& cmake -S $PSScriptRoot -B "$OutDir\tc03_build" -G Ninja -DCMAKE_BUILD_TYPE=Release 2>&1 |
    Out-File "$OutDir\tc03_configure.log"
if ($LASTEXITCODE -eq 0) {
    & cmake --build "$OutDir\tc03_build" 2>&1 | Out-File "$OutDir\tc03_build.log"
    if ($LASTEXITCODE -eq 0) {
        $r = Run-Exe "$OutDir\tc03_build\tc03.exe" 'TC03_OK'
        Add-Test 'TC03_cmake_ninja' $r.pass $r.detail
    } else { Add-Test 'TC03_cmake_ninja' $false 'build failed' }
} else { Add-Test 'TC03_cmake_ninja' $false (Get-Content "$OutDir\tc03_configure.log" -Raw) }

# TC04 — Clang/LLVM
& $ClangPath -std=c++20 -Werror "$PSScriptRoot\tc04_clang.cpp" -o "$OutDir\tc04.exe" 2>&1 |
    Out-File "$OutDir\tc04_build.log"
if ($LASTEXITCODE -eq 0) {
    $r = Run-Exe "$OutDir\tc04.exe" 'TC04_OK'
    Add-Test 'TC04_clang' $r.pass $r.detail
} else { Add-Test 'TC04_clang' $false (Get-Content "$OutDir\tc04_build.log" -Raw) }

# TC05 — HIP kernel on gfx1100 vs CPU reference (explicit offload arch:
# hipcc's default target is gfx906-class, which will not run on gfx1100)
if ($WithHip) {
    & $HipCompiler --offload-arch=gfx1100 -O2 "$PSScriptRoot\tc05_hip.hip" -o "$OutDir\tc05.exe" 2>&1 |
        Out-File "$OutDir\tc05_build.log"
    if ($LASTEXITCODE -eq 0) {
        # runtime needs amdhip64_7.dll etc. from the rocm102 wheels; derive
        # the bin dirs from the hipcc location itself (.../_rocm_sdk_core/bin)
        $coreBin = Split-Path $HipCompiler
        $libsBin = $coreBin -replace '_rocm_sdk_core\\bin$', '_rocm_sdk_libraries\bin'
        $env:PATH = "$coreBin;$libsBin;$env:PATH"
        $r = Run-Exe "$OutDir\tc05.exe" 'TC05_OK'
        Add-Test 'TC05_hip_gfx1100' $r.pass $r.detail
    } else { Add-Test 'TC05_hip_gfx1100' $false (Get-Content "$OutDir\tc05_build.log" -Raw) }
}

$results | ConvertTo-Json -Depth 6 | Out-File "$OutDir\CPP_TOOLCHAIN_QUALIFICATION.json" -Encoding utf8
Write-Host "wrote $OutDir\CPP_TOOLCHAIN_QUALIFICATION.json"
$failed = @($results.tests | Where-Object { -not $_.pass }).Count
$code = 0; if ($failed -gt 0) { $code = 1 }
exit $code
