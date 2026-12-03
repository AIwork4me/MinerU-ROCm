# FIN012 A07.3 — ROCm 10.2 Development SDK qualification runner (SDK01-SDK06).
# Compiles against the rocm-sdk-devel wheel tree inside the given venv, runs on
# gfx1100 hardware, emits ROCM102_DEVELOPMENT_SDK_QUALIFICATION.json.
# Self-imports the MSVC vcvars64 environment (cl/link/cmake/ninja).
param(
    [Parameter(Mandatory = $true)]
    [string]$VenvPath,                       # rocm102-devel venv root
    [string]$OutDir = "$PSScriptRoot\results"
)
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

# --- import MSVC developer environment (vcvars64) into this process ----------
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vsRoot  = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
$vcvars  = Join-Path $vsRoot 'VC\Auxiliary\Build\vcvars64.bat'
$envOut  = cmd /c "`"$vcvars`" & set"
foreach ($line in $envOut) {
    if ($line -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { Set-Item "Env:$($Matches[1])" $Matches[2] }
}

# --- locate SDK trees inside the venv ---------------------------------------
# Layout facts (verified 2026-12-03): core/libraries/devel expand to
# _rocm_sdk_* dirs; the device-gfx1100 wheel layers its gfx1100 kernels INTO
# _rocm_sdk_libraries (.kpack, TensileLibrary, *.hsaco) - no separate dir.
$sp     = Join-Path $VenvPath 'Lib\site-packages'
$devel  = Join-Path $sp '_rocm_sdk_devel'
$core   = Join-Path $sp '_rocm_sdk_core'
$libs   = Join-Path $sp '_rocm_sdk_libraries'
foreach ($d in @($devel, $core, $libs)) {
    if (-not (Test-Path $d)) { Write-Host "FATAL missing SDK dir: $d"; exit 2 }
}
$kpack = Join-Path $libs '.kpack\blas_lib_gfx1100.kpack'
if (-not (Test-Path $kpack)) { Write-Host "FATAL missing gfx1100 kpack: $kpack"; exit 2 }

# runtime PATH: devel bin (hipcc, clang), core bin, libraries bin (DLLs)
$env:PATH = "$devel\bin;$core\bin;$libs\bin;$env:PATH"
$bitcode = Join-Path $devel 'lib\llvm\amdgcn\bitcode'
if (Test-Path $bitcode) { $env:HIP_DEVICE_LIB_PATH = $bitcode }

$results = [ordered]@{
    schema_version = 1
    artifact_id    = 'FIN012_ROCM102_DEVELOPMENT_SDK_QUALIFICATION'
    generated_utc  = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    venv           = $VenvPath
    sdk_dirs       = @{ devel = $devel; core = $core; libraries = $libs; gfx1100_kpack = $kpack }
    hip_device_lib_path = $env:HIP_DEVICE_LIB_PATH
    tests          = @()
}

function Add-Test([string]$Id, [bool]$Pass, [string]$Detail) {
    $results.tests += [ordered]@{ id = $Id; pass = $Pass; detail = $Detail }
    $verdict = 'FAIL'; if ($Pass) { $verdict = 'PASS' }
    Write-Host ("{0} {1}: {2}" -f $verdict, $Id, $Detail)
}

function Run-Exe([string]$Path, [string]$ExpectMarker) {
    $p = Start-Process -FilePath $Path -NoNewWindow -Wait -PassThru `
         -RedirectStandardOutput "$Path.stdout" -RedirectStandardError "$Path.stderr"
    $out = (Get-Content "$Path.stdout" -Raw -ErrorAction SilentlyContinue)
    # module inventories print before the verdict line; require the marker
    # anywhere in the output plus a zero exit code
    if ($p.ExitCode -eq 0 -and $out -and $out.Contains($ExpectMarker)) {
        return @{ pass = $true; detail = ($out.Trim() -replace '\r?\n', ' | ') }
    }
    return @{ pass = $false; detail = "exit=$($p.ExitCode) out=$out" }
}

# --- rocm-sdk CLI (official post-install checks per A07.1) -------------------
$rocmSdkCli = Join-Path $VenvPath 'Scripts\rocm-sdk.exe'
if (Test-Path $rocmSdkCli) {
    foreach ($sub in @('init', 'targets', 'test')) {
        $logFile = Join-Path $OutDir "rocm_sdk_$sub.log"
        & $rocmSdkCli $sub 2>&1 | Out-File $logFile
        $code = $LASTEXITCODE
        Add-Test "ROCM_SDK_CLI_$sub" ($code -eq 0) ((Get-Content $logFile -Raw) -replace '\r?\n', ' | ')
    }
} else {
    Add-Test 'ROCM_SDK_CLI' $false 'rocm-sdk.exe not found in venv Scripts'
}

# --- SDK01/SDK05 — HIP kernel via devel hipcc, gfx1100, CPU parity -----------
$hipcc = Join-Path $devel 'bin\hipcc.bat'
if (-not (Test-Path $hipcc)) { $hipcc = Join-Path $devel 'bin\hipcc.exe' }
& $hipcc --offload-arch=gfx1100 -O2 "$PSScriptRoot\sdk01_hip_kernel.hip" -o "$OutDir\sdk01.exe" 2>&1 |
    Out-File "$OutDir\sdk01_build.log"
if ($LASTEXITCODE -eq 0) {
    $r = Run-Exe "$OutDir\sdk01.exe" 'SDK01_OK'
    Add-Test 'SDK01_hip_kernel_compile_run' $r.pass $r.detail
} else { Add-Test 'SDK01_hip_kernel_compile_run' $false (Get-Content "$OutDir\sdk01_build.log" -Raw) }

# --- SDK02 — hipBLAS GEMM via cl + devel headers/imports ---------------------
# plain cl lacks hipcc's implicit platform define; hip_runtime.h requires it
& cl /nologo /std:c++20 /EHsc /W4 /D__HIP_PLATFORM_AMD__=1 `
    "$PSScriptRoot\sdk02_hipblas_gemm.cpp" `
    /I"$devel\include" /Fe:"$OutDir\sdk02.exe" `
    /link "$devel\lib\hipblas.lib" "$devel\lib\amdhip64.lib" psapi.lib 2>&1 |
    Out-File "$OutDir\sdk02_build.log"
if ($LASTEXITCODE -eq 0) {
    $r = Run-Exe "$OutDir\sdk02.exe" 'SDK02_OK'
    Add-Test 'SDK02_hipblas_gemm' $r.pass $r.detail
} else { Add-Test 'SDK02_hipblas_gemm' $false (Get-Content "$OutDir\sdk02_build.log" -Raw) }

# --- SDK03 — rocBLAS GEMM via cl + devel headers/imports ---------------------
& cl /nologo /std:c++20 /EHsc /W4 /D__HIP_PLATFORM_AMD__=1 `
    "$PSScriptRoot\sdk03_rocblas_gemm.cpp" `
    /I"$devel\include" /Fe:"$OutDir\sdk03.exe" `
    /link "$devel\lib\rocblas.lib" "$devel\lib\amdhip64.lib" psapi.lib 2>&1 |
    Out-File "$OutDir\sdk03_build.log"
if ($LASTEXITCODE -eq 0) {
    $r = Run-Exe "$OutDir\sdk03.exe" 'SDK03_OK'
    Add-Test 'SDK03_rocblas_gemm' $r.pass $r.detail
} else { Add-Test 'SDK03_rocblas_gemm' $false (Get-Content "$OutDir\sdk03_build.log" -Raw) }

# --- SDK04 — CMake discovery through exported config packages ---------------
& cmake -S $PSScriptRoot -B "$OutDir\sdk04_build" -G Ninja -DCMAKE_BUILD_TYPE=Release `
    -DCMAKE_PREFIX_PATH="$devel" 2>&1 | Out-File "$OutDir\sdk04_configure.log"
if ($LASTEXITCODE -eq 0) {
    & cmake --build "$OutDir\sdk04_build" 2>&1 | Out-File "$OutDir\sdk04_build.log"
    if ($LASTEXITCODE -eq 0) {
        $r = Run-Exe "$OutDir\sdk04_build\sdk04.exe" 'SDK04_OK'
        Add-Test 'SDK04_cmake_discovery' $r.pass $r.detail
    } else { Add-Test 'SDK04_cmake_discovery' $false (Get-Content "$OutDir\sdk04_build.log" -Raw) }
} else { Add-Test 'SDK04_cmake_discovery' $false (Get-Content "$OutDir\sdk04_configure.log" -Raw) }

# --- SDK06 — loaded runtime DLL identity + SHA256 ----------------------------
$dllIdentities = @()
$dllPaths = @()
foreach ($exe in @("$OutDir\sdk01.exe", "$OutDir\sdk02.exe", "$OutDir\sdk03.exe")) {
    $stdout = "$exe.stdout"
    if (Test-Path $stdout) {
        Get-Content $stdout | ForEach-Object {
            if ($_ -match '^MODULE\[[^]]+\] (.+)$') {
                $p = $Matches[1]
                if ($p -match '_rocm_sdk_' -and $p -match '\.dll$') { $dllPaths += $p }
            }
        }
    }
}
$dllPaths = $dllPaths | Sort-Object -Unique
foreach ($p in $dllPaths) {
    $h = (Get-FileHash $p -Algorithm SHA256).Hash.ToLower()
    $dllIdentities += [ordered]@{ path = $p; sha256 = $h }
}
$results.loaded_runtime_dlls = $dllIdentities
Add-Test 'SDK06_loaded_dll_identity' ($dllIdentities.Count -ge 2) `
    ("{0} distinct rocm DLLs hashed from live module lists" -f $dllIdentities.Count)

$results | ConvertTo-Json -Depth 6 | Out-File "$OutDir\ROCM102_DEVELOPMENT_SDK_QUALIFICATION.json" -Encoding utf8
Write-Host "wrote $OutDir\ROCM102_DEVELOPMENT_SDK_QUALIFICATION.json"
$failed = @($results.tests | Where-Object { -not $_.pass }).Count
exit ([int]($failed -gt 0))
