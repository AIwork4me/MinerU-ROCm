# Known gaps

Track the open items for `MinerU-ROCm` here. Promotion from `community-tested`
to `independently-reproduced` requires these to be resolved or explicitly scoped
(see `docs/reproducibility-attestation.md`). This list covers the pipeline path
(MinerU 3.4); VLM-path gaps are tracked separately.

- **ONNX tables run on CPU on Linux ROCm.** The RapidOCR / RapidTable ONNX
  models in the pipeline use the CPU execution provider on the tested Linux
  ROCm build. Output is correct but slower; an optional ONNX Runtime ROCm EP
  path is not wired up here.
- **`MINERU_FORMULA_CH_SUPPORT` must stay off.** Setting it to `true` pulls
  native PaddlePaddle-GPU, which has no ROCm wheel for this stack. Keep it
  `false` and use the fallback formula renderer.
- **Windows-HIP VLM is `community-tested`.** Both Phase 1 pipeline (Overall
  86.59) and Phase 2 VLM llama.cpp HIP (Overall 95.46, same prediction set as
  the Linux vLLM platform-CDM 95.56) are complete on Strix Halo with conformant
  CDM bundles. Not `independently-reproduced` (see
  `docs/reproducibility-attestation.md`).

## Deferred upstream-readiness backlog

These items do not invalidate the committed full-set result bundles:

- **Canary subset** is not materialized. The corresponding lock fields remain
  explicitly deferred. Build it with `mineru-rocm canary materialize` and a
  stratified manifest when picked up.
- **`pipeline_weights.table_sha256`** is not recorded. Table sub-models remain
  pinned by the `PDF-Extract-Kit-1.0` revision `ed6b654c`; record a
  representative file SHA when picked up.
- **`environment.inference.hip_visible_devices.pipeline`** is not recorded in
  the historic Linux run manifest. The benchmark used one of four equivalent
  W7900 GPUs; `gpu_count_per_benchmark: 1` is the load-bearing fact.
- **`gpu-smoke.yml`** is not present because a safe self-hosted gfx1100 runner
  topology has not been established.
- **Windows-HIP VLM** is `community-tested` (Overall 95.46, Phase 2 complete); the pipeline result is `community-tested` (Overall 86.59, Phase 1 complete). Promotion to `independently-reproduced` is pending a separate-operator reproduction per `docs/reproducibility-attestation.md`.
