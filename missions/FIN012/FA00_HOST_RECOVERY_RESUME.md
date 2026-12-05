# FA00 Host Recovery — Persistent Recovery Entry

State: `FA00_HOST_RECOVERY_STATE.json` · Evidence: `evidence/fa00/FA00_FAULT_STATE_BASELINE.json`

## Where we are (2026-12-05 08:20 +08:00)

- Fault-state capture complete; all 5 fixed-input probe paths HEALTHY on the
  fault boot (no reboot performed): HIP kernels 720 GB/s, GEMM 87.2 TFLOPS,
  VLM 21.2 t/s, AMDGPU EP 2.94 ms, full MinerU parse 0.174–0.195 page/s
  (pre-fault baseline 0.17).
- The v1.8 MB-DEG "persistent degradation" is NOT REPRODUCED: the same
  doclib pid 18276 parses at baseline once the v1.8 concurrent runners
  (F06 spot, F09L1 five-arm) exited. Revised attribution: measurement under
  concurrent load. The 00:13:36 HIP fault itself remains a real single
  user-mode event (no TDR/WHEA; never reproduced).
- Owner reboot decision PENDING. No driver cleanup / reinstall / BIOS /
  hardware reset performed or requested.

## Resume commands (post-reboot verification, only if owner approves reboot)

```cmd
:: 1. fast probes (GPU probe needs the rocm102 venv where torch is healthy)
C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\rocm102\venv\Scripts\python.exe ^
  C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\fa00_probe_gpu.py

C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe ^
  C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\fa00_probe_ep.py

powershell -NoProfile -ExecutionPolicy Bypass -File ^
  C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\fa00_probe_vlm.ps1

:: 2. doclib probe REQUIRES the service up first (see below), then:
C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe ^
  C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\fa00_probe_doclib.py
```

## Restarting the doclib service after a reboot (production env)

```powershell
# env that the v1.8 server had (from doclib.log + hook):
$env:MINERU_HOME   = "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home"
$env:FIN012_AMDGPU_ROUTE = "1"
$env:FIN012_MIGX_CACHE_DIR = "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache"
$env:MINERU_MODEL_SMALL_BACKEND = "onnx"
$env:MINERU_MODEL_SOURCE = "auto"
Start-Process -WindowStyle Hidden -FilePath "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe" -ArgumentList "-m","mineru.doclib.app"
# readiness gate: GET http://127.0.0.1:15980/api/v1/server/status with
# Bearer token from %MINERU_HOME%\config.yaml (doclib.auth.token)
```

Stale-stack cleanup (needs owner approval to stop): pids 18276, 14276, 23832,
7228 (+ children 20548/12528/18568) hold 12.2 GB GPU commit from v1.8.

## Compare against (fault-boot numbers, 2026-12-05 08:0x)

| Probe | Fault-boot value |
|---|---|
| elementwise / reduction | 719.8 / 762.2 GB/s |
| GEMM fp16 8192 | 87.24 TFLOPS |
| VLM LFM3-1.7B Q8 gen | 21.2 t/s (prompt 85.5) |
| EP ocr_det@960² | 2.94 ms median |
| doclib parse 7p flash force | 35.97s / 40.2s wall |
