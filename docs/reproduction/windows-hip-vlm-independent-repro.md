<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright 2026 AIwork4me -->

# Independent reproduction: MinerU2.5-Pro VLM llama.cpp HIP on Windows

This document is written **for an AI agent (Claude Code)** to execute. It is a
self-contained script of instructions. Read every section before acting; do
not skip verification steps.

## 0. What you are reproducing

Reproduce the **MinerU2.5-Pro VLM** result on **Windows + AMD GPU** using the
`vlm-llamacpp` backend. The target is the **full 1,651-page OmniDocBench v1.6
benchmark** against the pinned dataset revision `2b161d0`.

### Success criteria

| Gate | Criterion |
|---|---|
| Canary (150 pages) | 150/150 ok, 0 fail, 0 fallback; Overall >= 96.0 (indicative; the gate is only that it is not a gross regression) |
| Full (1,651 pages) | Overall within +/- 0.5 pp of **95.46**; text EditDist, formula CDM, table TEDS all present and > 0; 0 CDM timeout, 0 TEDS timeout |
| Bundle validation | `omnidocbench-rocm validate-bundle` passes; `omnidocbench-rocm conformance` returns CONFORMANT |

The formula for Overall:
```
((1 - text_EditDist_page_ALL) * 100 + formula_CDM_page_ALL * 100 + table_TEDS_page_ALL * 100) / 3
```
Use `page.ALL` aggregation, not `all.*` (sample-level). Reading-order EditDist is reported
separately and is NOT part of Overall.

The Linux vLLM primary anchor is 95.56 (platform CDM-scored; see `model_card.json`).
The Windows target 95.46 is the standalone-scored equivalent of the same prediction set.

### What this reproduction does NOT cover

- The Phase 1 pipeline (DirectML) result. That is a separate reproduction.
- Any other GPU architecture (this targets Strix Halo / Radeon 8060S; RDNA3
  dGPUs should also work but are not the validated config).

## 1. Hardware and OS requirements

- **GPU:** AMD Radeon with HIP support. The validated config is **AMD Ryzen AI
  MAX+ 395 (Radeon 8060S, Strix Halo, gfx1151)**. Radeon RX 7000 series
  (gfx1100/RDNA3) dGPUs are expected to work but have not been independently
  verified for this path.
- **RAM:** 32 GB minimum (GGUF models are ~2 GB; dataset is ~3 GB).
- **Disk:** ~30 GB free.
- **OS:** Windows 11 (or Windows 10 22H2+). The llama.cpp HIP build requires
  the AMD HIP SDK runtime (`amdhip64_7.dll`).

## 2. Reproduce the canary gate first (150 pages, ~2 hours)

Do the canary BEFORE the full 1,651-page run. If the canary fails, stop and
diagnose; do not waste ~14 hours on a full run that will also fail.

### 2.1 Clone the repositories

```powershell
mkdir C:\repro -Force
cd C:\repro

# A. MinerU-ROCm (the adapter, dispatcher, scripts, and scoring tooling)
git clone https://github.com/AIwork4me/MinerU-ROCm
cd MinerU-ROCm
git checkout main   # or the specific commit 339a5e5

# B. OmniDocBench scoring stack (dataset, CDM environment, scorer)
git clone https://github.com/AIwork4me/omnidocbench-amd-windows C:\repro\omnidocbench-amd-windows
```

### 2.2 Set up Python environments

You need TWO Python environments:

**Env A: Inference (Python 3.12, ROCm PyTorch).** Used to run the MinerU-ROCm
dispatcher against the llama.cpp server.

```powershell
conda create -n mineru-win-rocm python=3.12 pip -y
conda activate mineru-win-rocm

# Install AMD Windows ROCm 7.2.1 SDK
pip install --no-cache-dir `
  https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/rocm_sdk_core-7.2.1-py3-none-win_amd64.whl `
  https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/rocm_sdk_devel-7.2.1-py3-none-win_amd64.whl `
  https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/rocm_sdk_libraries_custom-7.2.1-py3-none-win_amd64.whl

# Install ROCm PyTorch
pip install --no-cache-dir `
  https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/torch-2.9.1%2Brocm7.2.1-cp312-cp312-win_amd64.whl `
  https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/torchaudio-2.9.1%2Brocm7.2.1-cp312-cp312-win_amd64.whl `
  https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/torchvision-0.24.1%2Brocm7.2.1-cp312-cp312-win_amd64.whl

# Verify GPU is visible
python -c "import torch; assert torch.version.hip; print(torch.cuda.get_device_name(0))"

# Install MinerU-ROCm adapter (editable, no deps to avoid pulling public torch)
pip install -e C:\repro\MinerU-ROCm --no-deps

# Install omnidocbench-rocm publish tool
pip install "git+https://github.com/AIwork4me/OmniDocBench-ROCm.git@ce081dbd3848d84cb0622ceee57c8f054845fcf3#egg=omnidocbench-rocm"
```

**Env B: Scoring (Python 3.11).** Used by OmniDocBench CDM/TEDS scorer.
This env needs TeX Live, ImageMagick 7, and Ghostscript on PATH.

```powershell
conda create -n omnidocbench-scorer python=3.11 pip -y
conda activate omnidocbench-scorer

cd C:\repro\omnidocbench-amd-windows
pip install -r eval-infra\02-cdm-environment\requirements.txt
```

Verify the CDM environment:

```powershell
powershell -ExecutionPolicy Bypass -File eval-infra\02-cdm-environment\verify-windows.ps1
```

This must pass. If it fails, fix TeX Live / ImageMagick / Ghostscript before
continuing.

### 2.3 Download the OmniDocBench v1.6 dataset

```powershell
cd C:\repro\omnidocbench-amd-windows
powershell -ExecutionPolicy Bypass -File eval-infra\01-omnidocbench\setup.ps1
powershell -ExecutionPolicy Bypass -File eval-infra\01-omnidocbench\verify.ps1
```

Verify the GT file hash matches the pinned revision:

```powershell
$gt = "C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json"
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $gt).Hash.ToLowerInvariant()
if ($hash -ne "a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496") {
    throw "GT SHA256 mismatch: got $hash"
}
Write-Output "GT SHA256 verified: $hash"
```

If the hash does not match, the dataset revision is wrong. The scorer commit
and dataset revision must both be `2b161d0`. Check `setup.ps1` for the revision
pin.

### 2.4 Obtain the llama.cpp HIP binary (build b9892)

You need `llama-server.exe` built with HIP support, exactly build **b9892**
(commit `ee445f93d8a0a5033a46d1960e901ef5caec9a41`).

**Option A: Build from source (recommended for reproducibility)**

```powershell
git clone https://github.com/ggerganov/llama.cpp C:\repro\llama.cpp
cd C:\repro\llama.cpp
git checkout ee445f93d8a0a5033a46d1960e901ef5caec9a41

# Build with HIP enabled. You need:
# - CMake >= 3.20
# - Visual Studio 2022 with C++ desktop workload
# - AMD HIP SDK (same ROCm 7.2.1 used above)

mkdir build-hip
cd build-hip
cmake .. -G "Visual Studio 17 2022" -A x64 `
  -DGGML_HIP=ON `
  -DCMAKE_BUILD_TYPE=Release
cmake --build . --config Release -j

# The binary is at: build-hip\bin\Release\llama-server.exe
$binary = "C:\repro\llama.cpp\build-hip\bin\Release\llama-server.exe"
```

Verify the binary:

```powershell
& $binary --version
# Expected output includes: "version: 9892" and "built with Clang"
```

**Option B: Use a pre-built binary**

If provided a pre-built ZIP, verify its hash:

```powershell
$expectedSha = "aaf567c3f717614370e013e3e28e0a668c9c77a00b11f65932c273f98f121c68"
$actualSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $binary).Hash.ToLowerInvariant()
if ($actualSha -ne $expectedSha) {
    Write-Warning "Binary SHA256 differs from the reference build. This may produce different results."
    Write-Warning "Expected: $expectedSha"
    Write-Warning "Got:      $actualSha"
}
```

### 2.5 Obtain the MinerU2.5-Pro GGUF files

You need two GGUF files converted from the pinned model revision
`bff20d4ae2bf202df9f45284b4d43681555a97ed` of
`opendatalab/MinerU2.5-Pro-2605-1.2B`:

| File | SHA256 |
|---|---|
| `text-q8_0.gguf` | `b07100c2f069bca4495b137c193de3fe38c715ed42ebea08267a5c6ad3210b07` |
| `mmproj-q8_0.gguf` | `fc798865739c21f740de2c6d836e761d3a567c9b0c8b95daf469dc0c54641179` |

**Option A: Convert from the original HuggingFace model**

```powershell
# Download the model from HuggingFace
pip install huggingface_hub
python -c "
from huggingface_hub import snapshot_download
snapshot_download('opendatalab/MinerU2.5-Pro-2605-1.2B',
    revision='bff20d4ae2bf202df9f45284b4d43681555a97ed',
    local_dir='C:/repro/models/MinerU2.5-Pro-2605-1.2B')
"

# Verify the safetensors file
$hash = (Get-FileHash -Algorithm SHA256 `
    -LiteralPath "C:\repro\models\MinerU2.5-Pro-2605-1.2B\model.safetensors").Hash.ToLowerInvariant()
if ($hash -ne "abf8681ca63b8dec7b67de257af47b821f179442f72998d0696ae2ed9232a5f0") {
    throw "model.safetensors SHA256 mismatch"
}

# Convert to GGUF using llama.cpp convert script + quantization tools.
# Build llama.cpp first (see 2.4 Option A), then:
cd C:\repro\llama.cpp

# Convert the HF model to FP16 GGUF
python convert_hf_to_gguf.py `
  C:\repro\models\MinerU2.5-Pro-2605-1.2B `
  --outtype f16 `
  --outfile C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\model-f16.gguf

# Convert the vision projector
python convert_hf_to_gguf.py `
  C:\repro\models\MinerU2.5-Pro-2605-1.2B `
  --outtype f16 `
  --outfile C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\mmproj-f16.gguf `
  --mmproj

# Quantize text model to Q8_0
.\build-hip\bin\Release\llama-quantize.exe `
  C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\model-f16.gguf `
  C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\text-q8_0.gguf `
  Q8_0

# Quantize mmproj to Q8_0
.\build-hip\bin\Release\llama-quantize.exe `
  C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\mmproj-f16.gguf `
  C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\mmproj-q8_0.gguf `
  Q8_0
```

**Option B: Use pre-converted GGUF files**

If provided GGUF files, verify their hashes before use:

```powershell
$textHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $textModelPath).Hash.ToLowerInvariant()
$mmHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $mmprojPath).Hash.ToLowerInvariant()

if ($textHash -ne "b07100c2f069bca4495b137c193de3fe38c715ed42ebea08267a5c6ad3210b07") {
    Write-Warning "text-q8_0.gguf hash differs. This will produce different results."
}
if ($mmHash -ne "fc798865739c21f740de2c6d836e761d3a567c9b0c8b95daf469dc0c54641179") {
    Write-Warning "mmproj-q8_0.gguf hash differs. This will produce different results."
}
```

### 2.6 Create the canary subset (150 pages)

```powershell
cd C:\repro\MinerU-ROCm
conda activate mineru-win-rocm

python scripts\create_windows_vlm_canary.py `
  --full-gt C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json `
  --manifest eval\windows_vlm_canary150.manifest.json `
  --subset-json C:\repro\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json `
  --images-source C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\images `
  --images-out C:\repro\omnidocbench-amd-windows\tmp\windows_vlm_canary150_images

# Expected output:
#   selected=150 subset_sha256=<hash> manifest=eval\windows_vlm_canary150.manifest.json
```

Verify the canary manifest was generated:

```powershell
$manifest = Get-Content eval\windows_vlm_canary150.manifest.json -Raw | ConvertFrom-Json
if ($manifest.expected_count -ne 150) { throw "Canary count mismatch" }
Write-Output "Canary manifest: $($manifest.expected_count) pages, $($manifest.data_source_quotas.Count) sources"
```

### 2.7 Start the llama.cpp server

```powershell
cd C:\repro\MinerU-ROCm

powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\serve_vlm_llamacpp_windows.ps1 `
  -BinaryDir C:\repro\llama.cpp\build-hip\bin\Release `
  -ModelDir C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF `
  -LogDir C:\repro\tmp\canary-server `
  -Port 8266

# Expected output:
#   READY pid=<number> url=http://127.0.0.1:8266/v1
#   Evidence: C:\repro\tmp\canary-server\launch.json
```

If the server does not become healthy within 120 seconds, check:
- `C:\repro\tmp\canary-server\stderr.log` for errors
- That `amdhip64_7.dll` is on PATH or in the binary directory
- That the GGUF file paths are correct

Verify the server is running correctly:

```powershell
$health = Invoke-RestMethod -Uri "http://127.0.0.1:8266/health" -TimeoutSec 5
if ($health.status -ne "ok") { throw "Server not healthy" }

$models = Invoke-RestMethod -Uri "http://127.0.0.1:8266/v1/models" -TimeoutSec 5
$modelNames = $models.data | ForEach-Object { $_.id }
if ("mineru-pro" -notin $modelNames) { throw "Model 'mineru-pro' not found. Found: $modelNames" }

$slots = Invoke-RestMethod -Uri "http://127.0.0.1:8266/slots" -TimeoutSec 5
if ($slots.Count -eq 0) { throw "No slots available" }

Write-Output "Server healthy. Model: mineru-pro. Slots: $($slots.Count)"
```

### 2.8 Run the canary inference (150 pages)

```powershell
cd C:\repro\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path

powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\run_vlm_llamacpp_windows.ps1 `
  -Python C:\repro\MinerU-ROCm\.venv\Scripts\python.exe `
  -ImagesDir C:\repro\omnidocbench-amd-windows\tmp\windows_vlm_canary150_images `
  -OutDir C:\repro\tmp\canary-predictions `
  -BinaryPath C:\repro\llama.cpp\build-hip\bin\Release\llama-server.exe `
  -TextModelPath C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\text-q8_0.gguf `
  -MmprojPath C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\mmproj-q8_0.gguf
```

This will take ~2 hours. When it finishes, verify:

```powershell
$stats = Get-Content C:\repro\tmp\canary-predictions\_run_stats.json -Raw | ConvertFrom-Json
Write-Output "count=$($stats.count) ok=$($stats.ok) fail=$($stats.fail) fallback=$($stats.fallback) engine=$($stats.engine)"
```

Must see: `count=150 ok=150 fail=0 fallback=0 engine=vlm-llamacpp`

Also verify every Markdown file is non-empty UTF-8:

```powershell
$mdFiles = Get-ChildItem C:\repro\tmp\canary-predictions -Filter "*.md" -File
if ($mdFiles.Count -ne 150) { throw "Expected 150 Markdown files, got $($mdFiles.Count)" }
$empty = $mdFiles | Where-Object { $_.Length -eq 0 }
if ($empty.Count -gt 0) { throw "$($empty.Count) empty Markdown files" }
Write-Output "All 150 Markdown files non-empty"
```

### 2.9 Strict validation of canary predictions

```powershell
cd C:\repro\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path

& .\.venv\Scripts\python.exe -m mineru_rocm.cli validate `
  --gt-json C:\repro\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json `
  --pred-dir C:\repro\tmp\canary-predictions

# Expected: [OK] valid=150/150
```

### 2.10 Score the canary

```powershell
cd C:\repro\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path
$env:PYTHONUTF8 = "1"   # REQUIRED on Windows or OmniDocBench subprocesses
                         # will decode UTF-8 GT as GBK and crash.

& .\.venv\Scripts\python.exe -m mineru_rocm.cli score `
  --gt-json C:\repro\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json `
  --pred-dir C:\repro\tmp\canary-predictions `
  --label mineru2.5-llamacpp-canary150-repro `
  --omnidocbench-repo C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench `
  --venv-python C:\repro\omnidocbench-amd-windows\.venv\Scripts\python.exe
```

**Canary gate check:**
- `text_EditDist` < 0.05
- `formula_CDM` > 0.90
- `table_TEDS` > 0.85
- Overall > 96.0

If any of these fail, stop. Diagnose before proceeding to the full run.

### 2.11 If canary fails: diagnosis checklist

1. Server healthy? `Invoke-RestMethod http://127.0.0.1:8266/health`
2. GGUF hashes match? Compare against the pinned hashes in 2.5.
3. llama.cpp build commit correct? `llama-server.exe --version` should show `ee445f93`.
4. `PYTHONUTF8=1` set during scoring? If not, CDM subprocesses crash on non-ASCII.
5. Empty Markdown files? Check `_run_stats.json` for fail entries.
6. AMD HIP runtime loaded? Check `C:\repro\tmp\canary-server\stderr.log` for
   `ggml_hip` or `amdhip64` load errors.

## 3. Full 1,651-page reproduction (~14 hours)

Only proceed if the canary gate passed.

### 3.1 Restart the server (fresh context)

```powershell
# Stop the old server
$old = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq "llama-server.exe" -and $_.CommandLine -match "--port 8266"
}
$old | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

# Start a fresh server
cd C:\repro\MinerU-ROCm
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\serve_vlm_llamacpp_windows.ps1 `
  -BinaryDir C:\repro\llama.cpp\build-hip\bin\Release `
  -ModelDir C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF `
  -LogDir C:\repro\tmp\full1651-server `
  -Port 8266
```

### 3.2 Run the full 1,651-page inference

```powershell
cd C:\repro\MinerU-ROCm

powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\run_vlm_llamacpp_windows.ps1 `
  -Python C:\repro\MinerU-ROCm\.venv\Scripts\python.exe `
  -ImagesDir C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\images `
  -OutDir C:\repro\tmp\full1651-predictions `
  -BinaryPath C:\repro\llama.cpp\build-hip\bin\Release\llama-server.exe `
  -TextModelPath C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\text-q8_0.gguf `
  -MmprojPath C:\repro\models\MinerU2.5-Pro-2605-1.2B-GGUF\mmproj-q8_0.gguf
```

This will take ~14 hours. Run it in a way that survives disconnection
(e.g., a persistent terminal or background job).

To resume if interrupted: add `-SkipExisting` to the command above. The
dispatcher will skip pages whose `.md` already exists and is non-empty.

### 3.3 Verify the full run

```powershell
$stats = Get-Content C:\repro\tmp\full1651-predictions\_run_stats.json -Raw | ConvertFrom-Json
Write-Output "count=$($stats.count) ok=$($stats.ok) fail=$($stats.fail) fallback=$($stats.fallback) engine=$($stats.engine)"
```

Must see: `count=1651 engine=vlm-llamacpp`. `ok` should be 1649-1651. Up to 2
failures (empty predictions on cover/decoration pages with no GT text) are
expected and acceptable.

Also check that `_run_stats.json._extra` contains:
- `llamacpp_binary_sha256`
- `llamacpp_text_model_sha256`
- `llamacpp_mmproj_sha256`
- `llamacpp_build_commit`
- `llamacpp_metrics`

```powershell
$extra = $stats._extra
$required = @("llamacpp_binary_sha256", "llamacpp_text_model_sha256",
    "llamacpp_mmproj_sha256", "llamacpp_build_commit", "llamacpp_metrics")
foreach ($key in $required) {
    if (-not $extra.$key) { Write-Warning "Missing _extra key: $key" }
}
```

### 3.4 Strict validation of the full predictions

```powershell
cd C:\repro\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path

# Copy only .md files to a clean scoring directory (do NOT include _run_stats.json)
$scoreDir = "C:\repro\tmp\full1651-score-input"
New-Item -ItemType Directory -Force -Path $scoreDir | Out-Null
Get-ChildItem C:\repro\tmp\full1651-predictions -Filter "*.md" -File |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $scoreDir -Force }

& .\.venv\Scripts\python.exe -m mineru_rocm.cli validate `
  --gt-json C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json `
  --pred-dir $scoreDir

# Expected: [OK] valid=1651/1651
```

### 3.5 Score the full run

```powershell
cd C:\repro\MinerU-ROCm
$env:PYTHONUTF8 = "1"

& .\.venv\Scripts\python.exe -m mineru_rocm.cli score `
  --gt-json C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json `
  --pred-dir C:\repro\tmp\full1651-score-input `
  --label mineru2.5-llamacpp-full1651-repro `
  --omnidocbench-repo C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench `
  --venv-python C:\repro\omnidocbench-amd-windows\.venv\Scripts\python.exe
```

The result file will be at:
```
C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench\result\mineru2_5_llamacpp_full1651_repro_quick_match_cdm_metric_result.json
```

**Full run gate:**

Read the metric result and extract the `page.ALL` values:

```powershell
$resultPath = "C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench\result\mineru2_5_llamacpp_full1651_repro_quick_match_cdm_metric_result.json"
$result = Get-Content $resultPath -Raw | ConvertFrom-Json
$textEdit = $result.text_block.page.Edit_dist.ALL
$formulaCDM = $result.display_formula.page.CDM.ALL
$tableTEDS = $result.table.page.TEDS.ALL
$overall = ((1 - $textEdit) * 100 + $formulaCDM * 100 + $tableTEDS * 100) / 3
Write-Output "Overall = $overall"
Write-Output "Text EditDist = $textEdit"
Write-Output "Formula CDM = $formulaCDM"
Write-Output "Table TEDS = $tableTEDS"
```

| Check | Pass condition |
|---|---|
| Overall | `[94.96, 95.96]` (95.46 +/- 0.5 pp) |
| Text EditDist | Present and > 0 |
| Formula CDM | Present and > 0 |
| Table TEDS | Present and > 0 |
| CDM timeout | 0 |
| TEDS timeout | 0 |

If the Overall is outside +/- 0.5 pp of 95.46: do NOT claim "aligned precision."
Report the delta with both `metric_result.json` files side by side.

### 3.6 Publish the evidence bundle

```powershell
cd C:\repro\MinerU-ROCm
conda activate mineru-win-rocm

$sourceCommit = git rev-parse HEAD
$resultPath = "C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench\result\mineru2_5_llamacpp_full1651_repro_quick_match_cdm_metric_result.json"

omnidocbench-rocm publish `
  --model-id mineru2.5 `
  --platform windows-hip `
  --version v16 `
  --cdm `
  --backend vlm-llamacpp `
  --run-stats C:\repro\tmp\full1651-predictions\_run_stats.json `
  --metric-result $resultPath `
  --predictions-dir C:\repro\tmp\full1651-predictions `
  --results-dir C:\repro\MinerU-ROCm\results\omnidocbench\v16\windows-hip-repro `
  --git-commit $sourceCommit `
  --prediction-source-commit $sourceCommit `
  --adapter-command "powershell scripts/run_vlm_llamacpp_windows.ps1 -backend vlm-llamacpp -platform windows-hip" `
  --server-url http://127.0.0.1:8266/v1 `
  --api-model-name mineru-pro `
  --dataset-manifest C:\repro\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json `
  --dataset-revision 2b161d0 `
  --gt-sha256 a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496
```

Validate the bundle:

```powershell
omnidocbench-rocm validate-bundle `
  C:\repro\MinerU-ROCm\results\omnidocbench\v16\windows-hip-repro
```

Expected: passes without errors.

## 4. Comparison and sign-off

### 4.1 Side-by-side comparison

Compare your result against the reference at
`results/omnidocbench/v16/windows-hip/mineru2.5_v16_quick_match_cdm_metric_result.json`
in the MinerU-ROCm repo.

| Metric | Reference (Strix Halo, b9892) | Your reproduction | Delta |
|---|---:|---:|---:|
| Overall | 95.46 | _your value_ | _compute_ |
| Text EditDist | 0.03734 | _your value_ | _compute_ |
| Formula CDM | 0.97008 | _your value_ | _compute_ |
| Table TEDS | 0.93105 | _your value_ | _compute_ |
| Reading-order EditDist | 0.1225 | _your value_ | _compute_ |

### 4.2 Report

When done, report:
1. The Overall and all submetrics from your run.
2. The SHA256 of your `llama-server.exe`.
3. The SHA256 of your GGUF files (text + mmproj).
4. The GPU model and HIP driver version.
5. The full command line used for inference.
6. Whether the result is within +/- 0.5 pp of 95.46.
7. Any anomalies (context truncations, empty outputs, timeouts).

## 5. Frozen configuration

These values are **not negotiable** for a valid reproduction:

| Parameter | Value |
|---|---|
| Model | `opendatalab/MinerU2.5-Pro-2605-1.2B` @ `bff20d4ae` |
| Quantization | Q8_0 (text + mmproj) |
| Context size | 8192 |
| Parallel slots | 1 (`-np 1`) |
| GPU layers | all (`-ngl all`) |
| Flash attention | on (`-fa on`) |
| Visual tokens | 1024-1600 |
| Sampling | greedy (temperature=0, top_k=1) |
| Dataset | OmniDocBench v1.6 @ `2b161d0` |
| GT SHA256 | `a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496` |
| llama.cpp | Build b9892, commit `ee445f93d8a0a5033a46d1960e901ef5caec9a41` |
| Scorer Python | 3.11 with `PYTHONUTF8=1` |
| Overall formula | `((1 - text_EditDist) * 100 + formula_CDM * 100 + table_TEDS * 100) / 3` using `page.ALL` |

## 6. Known anomaly

One page (`jiaocaineedrop_jiaocai_needrop_en_377.jpg`) contains a long
double-page text block that hits the 8192 context limit. The last block is
truncated. This matches the Linux vLLM baseline behavior (also capped at
`--max-model-len 8192`). Do not expand context to 16384 to "fix" this; the
canary score already accounts for it and the full-run gate tolerates it.

## 7. If something goes wrong

1. **Server won't start:** Check that `amdhip64_7.dll` is findable. On a clean
   machine you may need to install the AMD HIP SDK runtime (not the full ROCm
   SDK). Copy `amdhip64_7.dll` and `rocblas.dll` next to `llama-server.exe` as a
   fallback.
2. **`UnicodeDecodeError` during scoring:** You forgot `$env:PYTHONUTF8 = "1"`.
   This is the #1 cause of Windows scoring failures.
3. **Overall far from 95.46:** Diff a few sample `.md` files against the
   reference predictions. Check that the quantization is Q8_0 (not Q4/Q6).
   Check that `-fa on` (flash attention) is enabled. Check that sampling is
   greedy. If the GGUF was converted from a different HF revision, the results
   will differ.
4. **Many empty outputs:** The server may be returning errors. Check
   `stderr.log` for CUDA/HIP errors. Try a single-page test by invoking
   the dispatcher with one image.
5. **HIP/GPU not detected by llama.cpp:** Run `llama-server.exe` without
   `-WindowStyle Hidden` and watch the startup log. It should print the HIP
   device name. If it says "no GPU found" or falls back to CPU, the HIP
   runtime is not properly installed.
