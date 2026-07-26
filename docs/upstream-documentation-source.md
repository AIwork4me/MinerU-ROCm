# Upstream documentation source — MinerU AMD/ROCm community contribution

> **Purpose.** This is the **fact source** for a community docs-only contribution
> to upstream [`opendatalab/MinerU`](https://github.com/opendatalab/MinerU)
> (`docs/zh/usage/acceleration_cards/AMD.md`, issue
> [#5288](https://github.com/opendatalab/MinerU/issues/5288)). It is **not** the
> PR itself and is **not** an official-support claim. Every row below traces to
> immutable evidence in [`AIwork4me/MinerU-ROCm`](https://github.com/AIwork4me/MinerU-ROCm).

## 1. Support nature

- **community-maintained** — this repo is maintained by AIwork4me, independent of
  the MinerU Team / OpenDataLab / AMD.
- **community-tested** — every configuration below was run end-to-end by the
  repo maintainers on the listed hardware/software. Status terms are defined in
  [`docs/reproducibility-attestation.md`](reproducibility-attestation.md).
- **not** official MinerU support, **not** an AMD product certification, and
  **not** extrapolable to unlisted AMD GPUs, ROCm versions, or MinerU releases.
- **Validated with MinerU 3.4.4.** MinerU 4.x / 4.0 alpha has **not** been
  validated; results must not be extrapolated to untested MinerU releases.

## 2. Validated matrix (immutable evidence)

Every row links to a committed `metric_result.json` at the immutable tag
**`v1.1.0`** (commit `339a5e5`). Independence level is `repeat run` (Linux,
maintainer) or `second-machine reproduction` (Windows, same team) — **not**
third-party independent reproduction (see the attestation).

| GPU | gfx | OS | ROCm/HIP | PyTorch | MinerU | Backend | Path | Overall | Status | Evidence (v1.1.0) |
|---|---|---|---|---|---|---|---|---:|---|---|
| Radeon PRO W7900 (48 GB) | gfx1100 | Linux | 7.2 | 2.9.1+rocm7.2 | 3.4.4 | pipeline | linux-rocm | 86.48 | community-tested | [metric_result](https://github.com/AIwork4me/MinerU-ROCm/blob/v1.1.0/results/omnidocbench/v16/linux-rocm/mineru-pipeline_v16_quick_match_cdm_metric_result.json) |
| Radeon PRO W7900 (48 GB) | gfx1100 | Linux | 7.2 | 2.9.1+rocm7.2 | 3.4.4 (+vl_utils 1.0.5) | vlm-vllm | linux-rocm | 95.56 | community-tested | [metric_result](https://github.com/AIwork4me/MinerU-ROCm/blob/v1.1.0/results/omnidocbench/v16/linux-rocm/mineru2.5_v16_quick_match_cdm_metric_result.json) |
| Ryzen AI MAX+ 395 / Radeon 8060S (Strix Halo) | gfx1151 | Windows | 7.2.1 (HIP 7.2.53211) | 2.9.1+rocm7.2.1 | 3.4.4 | pipeline | windows-hip | 86.59 | community-tested | [metric_result](https://github.com/AIwork4me/MinerU-ROCm/blob/v1.1.0/results/omnidocbench/v16/windows-hip/mineru-pipeline_v16_quick_match_cdm_metric_result.json) |
| Ryzen AI MAX+ 395 / Radeon 8060S (Strix Halo) | gfx1151 | Windows | 7.2.1 (HIP 7.2.53211) | llama.cpp HIP b9892 | 3.4.4 (+vl_utils 1.0.5) | vlm-llamacpp | windows-hip | 95.46 | community-tested | [metric_result](https://github.com/AIwork4me/MinerU-ROCm/blob/v1.1.0/results/omnidocbench/v16/windows-hip/mineru2.5_v16_quick_match_cdm_metric_result.json) |

Official contextual anchors (upstream README "Local Deployment" table, read from
the `master` branch — the upstream commit was **not** pinned, so these are a
community-verified reference, not an immutable citation): pipeline **86.47**,
vlm-engine **95.30**.

## 3. Minimal install + smoke test

```bash
pip install -e ".[dev]"                                   # GPU-free core + tooling
python scripts/smoke_test.py --check-only                 # imports + CLI + test data (no GPU)
python scripts/smoke_test.py                              # adds the GPU-free smoke-backend inference (Level 3)
```

The GPU runtime (ROCm PyTorch, MinerU models, vLLM-on-ROCm) is a separate,
larger environment pinned in `REPRO.yaml` — see `docs/reproducibility.md` and
`docs/smoke-test.md`. A ROCm PyTorch exposes `torch.cuda.*` for the AMD GPU; that
is expected, not NVIDIA CUDA.

## 4. Known limitations (must accompany any upstream citation)

- **MinerU version boundary:** validated with 3.4.4 only; MinerU 4.x not validated.
- **GPU range:** gfx1100 (W7900, RDNA3) and gfx1151 (Strix Halo, RDNA3.5) only.
  Other RDNA3/RDNA4 GPUs and ROCm versions are `not-tested`, not "should work".
- **Single GPU:** each benchmark used 1 GPU (no tensor parallel); the W7900 host
  has 4 GPUs but `gpu_count_per_benchmark = 1`.
- **Windows/Linux:** the Windows VLM uses llama.cpp HIP (`vlm-llamacpp`), not
  vLLM; the Windows pipeline uses Windows ROCm PyTorch + DirectML with a
  documented `slanet-plus.onnx` CPU override.
- **Override:** the VLM (vLLM-on-ROCm) build required
  `HSA_OVERRIDE_GFX_VERSION=11.0.0` on gfx1100; the pipeline backend did not.
- **Reproducibility level:** `artifact-manifested` + `environment-pinned`, **not**
  byte-exact (`table_sha256` and canary GT SHAs are `not_recorded`; see
  `REPRO.yaml` `reproducibility.limitations`).
- **VLM determinism:** the VLM (vLLM, bf16) shows run-to-run inference drift that
  was not separately isolated; only the scoring delta was attributed.
- **No GPU CI:** public CI runs static + dry-run checks only
  (`smoke_test.py --check-only`); GPU runtime verification is a human step.
- **Benchmark scope:** OmniDocBench v1.6 full 1651 pages. Empty outputs: 2/1651
  VLM, 0–1/1651 pipeline.

## 5. Immutable references

- **Already-frozen evidence (result bundles, model cards):** linked at the
  immutable tag `v1.1.0` in §2.
- **Canonical sources updated by this qualification branch** — pin to the next
  release tag after merge:
  - [`REPRO.yaml`](../REPRO.yaml) — lock (validated_software, reproducibility.level, reproduction attestation).
  - [`docs/reproducibility-attestation.md`](reproducibility-attestation.md) — status terms + independence levels + who-ran-what.
  - [`docs/reproducibility.md`](reproducibility.md) — full ROCm recipe.
  - [`docs/smoke-test.md`](smoke-test.md) + [`scripts/smoke_test.py`](../scripts/smoke_test.py) — portable smoke test.
  - [`scripts/generate_evidence_manifest.py`](../scripts/generate_evidence_manifest.py) + [`evidence/evidence-manifest.json`](../evidence/evidence-manifest.json) — committed-evidence SHA-256 manifest.

> **TODO (post-merge):** replace the repo-relative links above with
> `https://github.com/AIwork4me/MinerU-ROCm/blob/<release-tag>/…` once this
> branch is merged and a new release tag is cut. Do **not** cite a tag that does
> not yet exist. (Current branch HEAD: `244e909`.)

## 6. Drafted upstream section

A staged draft of the AMD.md section for the upstream PR lives at
[`docs/upstream-pr/AMD.md.section.zh.md`](upstream-pr/AMD.md.section.zh.md). It
should be refreshed against this document before submission (it currently cites
the standalone 95.46 and pre-Phase-2 wording).
