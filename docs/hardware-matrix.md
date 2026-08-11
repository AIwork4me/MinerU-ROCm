# Hardware matrix

These entries describe completed benchmark runs on specific hardware and
software paths. They are evidence records, not general support claims for an
AMD architecture, ROCm release, or vendor product.

| Platform | Hardware | Architecture | Workload / software path | OmniDocBench v1.6 Overall | Producer evidence | Central platform review |
|---|---|---|---|---:|---|---|
| `linux-rocm` | Radeon PRO W7900, 48 GB | `gfx1100` | MinerU2.5-Pro VLM; vLLM ROCm, bf16, one GPU | 95.56 | `evidence-complete` ([card](../model_card.json), [bundle](../results/omnidocbench/v16/linux-rocm/README.md)) | — |
| `linux-rocm` | Ryzen AI MAX+ 395 / Radeon 8060S, shared memory | `gfx1151` | MinerU2.5-Pro VLM; ROCm 7.14 + vLLM 0.21.0, bf16 | **95.59** | `evidence-complete` (external; [summary](https://github.com/Ting-Ruei/ryzen-ai-max-395-test-lab/blob/9e7f168879e96527d82865220c918eebe2b8d3ab/results/mineru-3.4.4/omnidocbench/README.md), [manifest](https://github.com/Ting-Ruei/ryzen-ai-max-395-test-lab/blob/9e7f168879e96527d82865220c918eebe2b8d3ab/results/mineru-3.4.4/omnidocbench/manifest.yaml)) | — |
| `linux-rocm` | Radeon PRO W7900, 48 GB | `gfx1100` | MinerU 3.4.4 pipeline; PyTorch ROCm | 86.48 | `evidence-complete` ([card](../model_card.pipeline.json), [bundle](../results/omnidocbench/v16/linux-rocm/README.md)) | — |
| `windows-hip` | Ryzen AI MAX+ 395 / Radeon 8060S, shared memory | `gfx1151` | MinerU 3.4.4 pipeline; Windows ROCm PyTorch + DirectML | 86.59 | `evidence-complete` ([card](../model_card.pipeline.windows-hip.json), [bundle](../results/omnidocbench/v16/windows-hip/README.md)) | — |
| `windows-hip` | Ryzen AI MAX+ 395 / Radeon 8060S, shared memory | `gfx1151` | MinerU2.5-Pro VLM; llama.cpp HIP Q8_0 | 95.46 | `evidence-complete` ([card](../model_card.windows-hip.json), [bundle](../results/omnidocbench/v16/windows-hip/README.md)) | — |

## Trust model

This table uses the central ROCmDoc split between producer evidence and
platform review. The authoritative terminology and criteria live in
[`ROCMDOC_STANDARD.md`](https://github.com/AIwork4me/OmniDocBench-ROCm/blob/main/contracts/ROCMDOC_STANDARD.md),
especially section 8. Producer evidence describes the submitted result bundle;
platform review is a separate record owned by the central platform. Here,
`evidence-complete` is an informational compatibility projection from the
repository's existing provenance-complete legacy results and bundles, not a
canonical v2 producer-assurance record or a central platform-review outcome.
`—` means this repository does not claim or link a central `platform_review`
record.

External entries are producer-attested. Inclusion means the submitted
immutable evidence is sufficient for listing; it does not mean this repository
independently re-ran inference or scoring. It does not imply official support
from AMD, MinerU, or OpenDataLab, and is not a controlled hardware ranking.

Legacy model-card badges remain for compatibility only and are not used as the
trust source for this table.

## Windows execution detail

- PyTorch 2.9.1+rocm7.2.1 reported HIP 7.2.53211 and the Radeon 8060S GPU.
- DirectML executed 3336 `model.onnx`, 486 table-classifier, and 634 `unet`
  runs with zero runtime fallback.
- `slanet-plus.onnx` executed 511 times through the documented CPU override
  because its ONNX control-flow graph is incompatible with DirectML 1.24.4.

See the platform model cards and the bundle README files under
`results/omnidocbench/v16/` for exact submetrics and artifact paths. To propose
another AMD GPU result, follow [Community benchmarks](community-benchmarks.md).
