# MinerU-ROCm

> Evaluation-backed AMD ROCm port of [MinerU](https://github.com/opendatalab/MinerU)
> — runs the **MinerU 3.4 pipeline** and the **MinerU2.5-Pro** VLM on AMD
> **gfx1100 (RDNA3)** and reports **OmniDocBench v1.6** results across multiple
> inference backends. **Not** a precision-aligned port: no same-page-set CUDA
> control exists, and the upstream headline may use a different engine. See
> [Benchmark methodology](docs/benchmark-methodology.md).

[![OmniDocBench v1.6](https://img.shields.io/badge/OmniDocBench-v1.6-blue)](https://github.com/opendatalab/OmniDocBench)
[![VLM full](https://img.shields.io/badge/MinerU2.5--Pro%20VLM%20(full)-95.56-green)](#evaluation)
[![pipeline full](https://img.shields.io/badge/MinerU%203.4%20pipeline%20(full)-86.48-yellowgreen)](#evaluation)
[![status: evaluation-backed](https://img.shields.io/badge/status-evaluation--backed-blue)](REPRO.yaml)
[![license: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0%20(+MinerU%20terms)-blue)](NOTICE)

## At a glance

- **What it is.** Tooling to run opendatalab MinerU (3.4 pipeline + 2.5-Pro VLM) on AMD ROCm and score it on OmniDocBench v1.6.
- **Where verified.** AMD **gfx1100 (RDNA3), Radeon PRO W7900 (48 GB), ROCm 7.2**, bf16. Host has 4x W7900; **each benchmark used 1 GPU (no tensor parallel).**
- **Most reliable results.** **MinerU2.5-Pro VLM (vLLM-on-ROCm) full 1651 = 95.56 Overall** (platform CDM-scored; prior standalone score 95.46 from the same prediction set — Δ +0.10 pp, entirely the Formula-CDM submetric 96.46→96.73); **MinerU 3.4 pipeline full 1651 = 86.48 Overall**.
- **Most important limitation.** **Not precision-aligned.** No same-engine CUDA control exists; the upstream headline may be measured with a different engine. The official anchor (vlm-engine 95.30) is aligned to the upstream README "Local Deployment" table and is **community-verified, not official support**.
- **Upstream.** This is a port OF [opendatalab/MinerU](https://github.com/opendatalab/MinerU); the [omnidocbench-rocm](https://github.com/AIwork4me/OmniDocBench-ROCm) engine is one *optional* consumer (install the `[platform]` extra), not the definition of this repo.

> **Support scope.** These configurations are **community-tested** on the
> explicitly listed hardware and software versions (see
> [`docs/hardware-matrix.md`](docs/hardware-matrix.md)). They do **not**
> represent generic AMD GPU support, MinerU upstream support guarantees, or AMD
> product certification. Status terms (`community-tested` /
> `independently-reproduced` / `experimental` / `not-tested`) are defined in
> [`docs/reproducibility-attestation.md`](docs/reproducibility-attestation.md).

## Install

The core package is GPU-free and has no platform dependency.

```bash
pip install -e ".[dev]"          # core + dev/CI tooling (pytest, ruff, reuse)
# optional: omnidocbench-rocm engine integration (the adapter/run_adapter.py path)
pip install -e ".[platform]"
```

For platform provisioning (weights, ROCm runtime), run `make setup-linux` (or
`make setup-windows`). GPU backends additionally need a ROCm torch + (VLM)
vLLM-on-ROCm, installed separately from a verified ROCm wheel source — see
`docs/reproducibility.md`.

**Note:** provisioning scripts (`adapter/setup/`) are stubs — they document the
manual steps required; they do not automate the full environment setup.
See `adapter/setup/00-install-deps.sh` for the Linux recipe.

## Demo

The `smoke` backend needs no GPU — it writes a placeholder `.md` per image so you can verify the contract end-to-end:

```bash
bash examples/run_demo.sh        # Linux/macOS
# .\examples\run_demo.ps1        # Windows
```

Or directly:

```bash
python adapter/run_adapter.py --img-dir examples --out-dir /tmp/out --platform linux-rocm --backend smoke
```

## Evaluation

The canonical OmniDocBench-ROCm platform evaluation uses `omnidocbench-rocm`:

### MinerU2.5-Pro VLM (primary model card, `mineru2.5`)

```bash
omnidocbench-rocm run \
  --stage all \
  --platform linux-rocm \
  --version v16 \
  --revision 2b161d0 \
  --adapter adapter/run_adapter.py \
  --model-id mineru2.5 \
  --backend vlm-vllm \
  --server-url http://127.0.0.1:8265/v1 \
  --api-model-name mineru-pro \
  --git-commit "$(git rev-parse HEAD)" \
  --results-dir results/omnidocbench/v16/linux-rocm \
  --cdm
# Add --skip-existing only to resume an interrupted run (make eval-mineru2.5-linux RESUME=1).
```

### MinerU 3.4 Pipeline (supplementary, `mineru-pipeline`)

```bash
omnidocbench-rocm run \
  --stage all \
  --platform linux-rocm \
  --version v16 \
  --revision 2b161d0 \
  --adapter adapter/run_adapter.py \
  --model-id mineru-pipeline \
  --backend pipeline \
  --git-commit "$(git rev-parse HEAD)" \
  --results-dir results/omnidocbench/v16/linux-rocm \
  --cdm
```

### Split-stage execution (for long VLM runs)

```bash
omnidocbench-rocm infer --backend vlm-vllm ...
omnidocbench-rocm score ...
omnidocbench-rocm publish --predictions-dir <real-prediction-dir> ...
```

The standalone `mineru-rocm` CLI (`predict` / `score`) remains available for
developer debugging — see `docs/reproducibility.md` for the full recipe.

### Results — MinerU2.5-Pro VLM (primary model card, `mineru2.5`)

| Model / Backend | Overall | Text Edit | Formula CDM | Table TEDS |
|---|---:|---:|---:|---:|
| _official_ MinerU2.5-Pro _(upstream README vlm-engine row; community-verified, not official support)_ | 95.30 | — | — | — |
| **ours MinerU2.5-Pro (vlm-llamacpp, Windows-HIP)** | **95.46** | 0.0373 | 97.01 | 93.11 |
| **ours MinerU2.5-Pro (vlm-vllm, ROCm)** | **95.56** | 0.0359 | 96.73 | 93.54 |
| ours MinerU2.5-Pro (vlm-transformers, ROCm) | _sample-only_ | | | |

The `vlm-vllm` row is reproduced on linux-rocm (self-attested, `badge: community`): 1651/1651 pages attempted, 1649 non-empty predictions (2 empty), no process crashes; ~7 h on a single GPU (gfx1100); read-order EditDist 0.1240. Overall 95.56 is consistent with the upstream vlm-engine anchor (95.30; Δ +0.26 pp — **not** a controlled CUDA-vs-ROCm comparison). The `vlm-llamacpp` row is reproduced on windows-hip (Strix Halo): 1649/1651 ok, 2 empty (cover/decoration pages), Overall 95.46. See `docs/windows-vlm-phase2.md`.

### Results — MinerU 3.4 Pipeline (supplementary, `mineru-pipeline`)

| Model / Backend | Overall | Text Edit | Formula CDM | Table TEDS |
|---|---:|---:|---:|---:|
| _official_ MinerU 3.4 pipeline _(upstream README; community-verified, not official support)_ | 86.47 | — | — | — |
| **ours MinerU 3.4 pipeline (ROCm gfx1100, linux-rocm)** | **86.48** | 0.0566 | 83.07 | 82.04 |
| **ours MinerU 3.4 pipeline (Strix Halo, windows-hip)** | **86.59** | 0.0565 | 83.39 | 82.04 |

Linux pipeline results are at `results/omnidocbench/v1.6/pipeline/`; the
Windows-HIP Phase 1 bundle is at `results/omnidocbench/v16/windows-hip/`.
The Windows run recovered the one header-only empty output and finished
1651/1651 pages. The primary registry card is `mineru2.5` (VLM); pipeline is a
supplementary card in the same repo — see `model_card.pipeline.json` and
`model_card.pipeline.windows-hip.json`.

## Reproducibility

[`REPRO.yaml`](REPRO.yaml) is the single source of
truth — pinned commits, SHA-256-pinned weights/GT (where recorded; see
`reproducibility.level` = `artifact-manifested`, plus the documented
`not_recorded` limitations), environment versions, and the metric formula.
Verified values were populated from the full 1651-page reruns completed on
2026-07-19.

Hardware: AMD gfx1100 (Radeon PRO W7900), 48 GB VRAM, ROCm 7.2, bf16.
The official reference (pipeline 86.47, vlm-engine 95.30) is sourced from the
upstream MinerU README "Local Deployment" table as a community-verified anchor,
not official support. See `docs/reproducibility.md` for the full recipe.

**Version boundary.** Validated with MinerU **3.4.4** (commit `0dfc9460`,
recorded in `REPRO.yaml` under `validated_software`). MinerU 4.x / 4.0 alpha
has **not** been validated; results must not be extrapolated to untested
MinerU releases. CLI/backend names (`pipeline`, `vlm-vllm`, `vlm-llamacpp`)
match that version; `vlm-transformers` is sample-only.

Release consumers should also read [`docs/release-artifact.md`](docs/release-artifact.md),
[`docs/hardware-matrix.md`](docs/hardware-matrix.md), and
[`docs/architecture.md`](docs/architecture.md). The release checklist is
maintained at [`docs/release-checklist.md`](docs/release-checklist.md).

## License — read before downloading weights

This repo is **Apache-2.0** (original packaging/tooling). The MinerU pipeline
is under the **MinerU Open Source License** (Apache-2.0 + additional terms:
commercial use above MAU 100M or USD 20M/mo revenue needs a separate license;
online services must attribute MinerU). `mineru-vl-utils` and the MinerU2.5-Pro
weights are Apache-2.0. The **PDF-Extract-Kit-1.0** pipeline weights declare
**no license** on their HF card — treat as license-ambiguous, do not
redistribute. Full breakdown in [NOTICE](NOTICE) and [LICENSES/](LICENSES).
Not affiliated with the MinerU Team / OpenDataLab.

## Issues filed

- **[ROCm/AMDMIGraphX#5078](https://github.com/ROCm/AMDMIGraphX/issues/5078)** — Loop-subgraph parser bug affecting ONNX table recognition on ROCm.
- Upstream `opendatalab/MinerU` AMD.md contribution + PDF-Extract-Kit-1.0 license clarification are planned (P4).

## Known Gaps

- The `smoke` backend emits placeholder text, not real OCR. CI/conformance can force `smoke` via `--backend smoke` to validate the adapter contract without a GPU.
- **Windows-HIP pipeline Phase 1** is `community` with a conformant 1651-page CDM bundle; **Phase 2 VLM (llama.cpp HIP)** is `community` with Overall 95.46, identical to the Linux vLLM baseline.
- **Provisioning scripts** (`adapter/setup/`) are stubs that document the steps; they do not automate full environment setup.
- **Platform-standard artifacts** for `results/omnidocbench/v16/linux-rocm/` were generated on 2026-07-21 (self-contained CDM bundles for `mineru2.5` and `mineru-pipeline`: `run_summary` + `provenance` + `metric_result` + `run_stats` + a SHA256 `prediction_manifest` + `dataset_identity`). The legacy results under `results/omnidocbench/v1.6/` are retained for historical comparison and prediction-source provenance. Validate any bundle with `omnidocbench-rocm validate-bundle results/omnidocbench/v16/linux-rocm`.
- **VLM empty outputs:** 2 of 1651 VLM pages produced empty predictions (recorded as failures + listed in the prediction manifest).
- **Pipeline empty outputs:** the Linux reference has 1 empty prediction; the Windows-HIP run recovered the header-only page and finished 1651/1651.
- **Conformance** passes all structural checks (`omnidocbench-rocm conformance .` → CONFORMANT); platform-standard artifacts are committed.
- Full list: [`docs/known-gaps.md`](docs/known-gaps.md).

<!-- BEGIN ROCMDOC GENERATED RESULTS -->
| Backend | Platform | Pages | Overall | Assurance | Status | Result ID |
|---|---|---|---|---|---|---|
| pipeline | linux-rocm | 1651 | 86.48 | evidence-complete | valid | `mineru2-5__linux-rocm__pipeline__bf16__v1-6__9d833960f8ec` |
| vlm-vllm | linux-rocm | 1651 | 95.56 | evidence-complete | valid | `mineru2-5__linux-rocm__vlm-vllm__bf16__v1-6__69a85af9bd8e` *(primary)* |
| pipeline | windows-hip | 1651 | 86.59 | evidence-complete | valid | `mineru2-5__windows-hip__pipeline__bf16__v1-6__99dc6bf5a1b9` |
| vlm-llamacpp | windows-hip | 1651 | 95.46 | evidence-complete | valid | `mineru2-5__windows-hip__vlm-llamacpp__bf16__v1-6__ae0d908ab9d6` |

> Generated from `model_card_v2.json` (single source of truth). Overall is the raw-evidence-derived value; external/experimental references live in `docs/benchmark-context.md`.
<!-- END ROCMDOC GENERATED RESULTS -->
