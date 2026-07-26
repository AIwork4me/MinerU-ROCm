# Hardware matrix

These entries describe completed, evidence-backed runs. They are not general
support claims for untested AMD architectures.

**Status legend** (defined in `docs/reproducibility-attestation.md`):
`community-tested` (run by the repo maintainers on the listed stack),
`independently-reproduced` (reproduced by a separate operator per the
attestation), `experimental` (override/patch/single-machine, not extrapolable),
`not-tested`, `unsupported`. Every row is `community-tested` unless stated.

| Platform | Hardware | Backend | Software path | OmniDocBench v1.6 | Status |
|---|---|---|---|---:|---|
| `linux-rocm` | Radeon PRO W7900, gfx1100, 48 GB | MinerU2.5-Pro VLM | vLLM ROCm, bf16, one GPU | 95.56 | `community-tested` |
| `linux-rocm` | Radeon PRO W7900, gfx1100, 48 GB | MinerU 3.4.4 pipeline | PyTorch ROCm | 86.48 | `community-tested` |
| `windows-hip` | Ryzen AI MAX+ 395 / Radeon 8060S, shared memory | MinerU 3.4.4 pipeline | Windows ROCm PyTorch + DirectML | 86.59 | `community-tested` |
| `windows-hip` | Ryzen AI MAX+ 395 / Radeon 8060S, shared memory | MinerU2.5-Pro VLM | llama.cpp HIP (`vlm-llamacpp`) | 95.46 | `community-tested` |

> These configurations are community-tested on the explicitly listed hardware
> and software versions. They do not represent generic AMD GPU support, MinerU
> upstream support guarantees, or AMD product certification. Other RDNA3 /
> RDNA4 GPUs and ROCm versions are `not-tested`, not `should work`.

## Windows execution detail

- PyTorch 2.9.1+rocm7.2.1 reported HIP 7.2.53211 and the Radeon 8060S GPU.
- DirectML executed 3336 `model.onnx`, 486 table-classifier, and 634 `unet`
  runs with zero runtime fallback.
- `slanet-plus.onnx` executed 511 times through the documented CPU override
  because its ONNX control-flow graph is incompatible with DirectML 1.24.4.

See the platform model cards and the bundle README files under
`results/omnidocbench/v16/` for exact submetrics and artifact paths.
