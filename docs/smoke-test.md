# Smoke test

A fast, portable way to confirm a successful MinerU-ROCm install **without**
running the full OmniDocBench benchmark. It works on CI without an AMD GPU
(`--check-only`) and on a real GPU host (full run).

```bash
python scripts/smoke_test.py --check-only     # CI / no GPU: imports + CLI + test data, no inference
python scripts/smoke_test.py                  # GPU host: adds the smoke-backend inference (Level 3)
python scripts/smoke_test.py --level 4 --vlm-url http://127.0.0.1:8265/v1   # optional VLM health check
```

Exit code is `0` when every run level is `OK` (or `SKIP` with a reason); `1` on
any `FAIL`. Use `--json` for machine-readable output.

## Levels

| Level | What it checks | GPU? |
|---|---|---|
| 0 — environment | OS, Python, `mineru_rocm` version, torch + HIP version, GPU name, `torch.cuda.is_available()`, device count, upstream `mineru` version (if installed). Informational. | no |
| 1 — device | `torch.cuda.is_available()` / `device_count()` / `get_device_name(0)`. Fails (full mode) if no AMD GPU is visible. | yes |
| 2 — owned CLI | `mineru-rocm --help` + `mineru-rocm doctor`; advisory `mineru --version` (warns if ≠ the validated 3.4.4). | no |
| 3 — inference | Minimal inference via the **GPU-free `smoke` backend** (the adapter contract: one placeholder `.md` per image). Confirms the install end-to-end. | no |
| 4 — VLM (optional) | Health-checks an OpenAI-compatible VLM endpoint at `--vlm-url/models`. **No assumption** of vLLM or llama.cpp. | no |

### Why `torch.cuda.*` on an AMD GPU

A ROCm PyTorch mirrors the CUDA Python surface, so `torch.cuda.is_available()`
and `torch.cuda.get_device_name(0)` report the **AMD** GPU. This is expected —
it is **not** evidence that NVIDIA CUDA is in use. Level 0 prints `hip` (the
ROCm/HIP version) alongside the cuda booleans to make this explicit.

## Paths

The smoke test takes **no machine-private path**. Use `--img-dir` (default
`examples/`) and `--out-dir` (default: a fresh temp dir). Nothing is hardcoded
to `/root/...` or any user home.

## Interpreting results

- **Green `--check-only`** → the package imports, the CLI works, and the test
  data + adapter are present. This is the install-success signal for CI and for
  users who do not (yet) have a GPU. It is **not** a GPU runtime verification.
- **Green full run (Level 3)** → additionally, the adapter contract runs
  end-to-end and produces non-empty output. The `smoke` backend writes
  placeholder text, **not real OCR** — real OCR is the OmniDocBench benchmark
  (`reproduce.md`, `reproduce.pipeline.md`), which is the advanced verification.
- **Level 1 FAIL** → no AMD GPU is visible to the installed ROCm PyTorch. Fix
  the runtime (ROCm driver, `HSA_OVERRIDE_GFX_VERSION`, `HIP_VISIBLE_DEVICES`)
  before running GPU levels.

## Validated MinerU version

The smoke test references MinerU **3.4.4** (the validated version, pinned in
`REPRO.yaml` `validated_software`). MinerU 4.x has not been validated; if
`mineru --version` reports something else, the smoke test warns but does not
fail (the boundary is documented, not enforced at install time).
