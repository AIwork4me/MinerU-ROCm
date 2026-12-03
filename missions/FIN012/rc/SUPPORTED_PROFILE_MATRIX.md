# Supported Profile Matrix — MinerU-ROCm RC 1.1.0-rc.1

Per EXECUTION_PROFILES.json (frozen W00.3). Results NEVER mix profiles.

| | PROFILE-A Standalone HIP VLM | PROFILE-B Explicit Hybrid Production | PROFILE-C Full GPU Research |
|---|---|---|---|
| Purpose | independent VLM quality/runtime capability | four-tier product integration (flash/basic/standard/advanced) | ROOT fixes, upstream contribution, full-GPU qualification |
| VLM engine | prebuilt b9892 win-hip `aaf567c3…` | prebuilt b9892 win-hip `aaf567c3…` (R10 http-client route) | source-built `38582d16` (A/B-parity proven under G1–G5 only) |
| VLM model | MinerU2.5-Pro-2605-1.2B Q8_0 (MODEL_LOCK) | same | same |
| Generation contract | OFFICIAL_GENERATION_CONTRACT (A12.1) | same | same |
| ONNX pipeline | not part of profile | 5 GPU (EP) + 3 CPU-explicit | aspirational 8/8 (currently 5/8) |
| CPU usage disclosure | 19.11 MiB input staging (upstream rule, A09) | 3 ONNX components CPU-explicit, every artifact declares | research-patch dependent |
| Segmentation | W02 controller (per-page protocol) | W02 controller integrated | same |
| Formal benchmark | BLOCKED (authorization) | BLOCKED (authorization) | BLOCKED (authorization) |
| Quality status | VLM_EVALUATED (functional 11/12* + 5/5 negatives) | **HYBRID_ENGINEERING_RC (this release)** | FULL_GPU_RESEARCH_CANDIDATE |

\* A12 `multi_page` reclassified AMBIGUOUS_PAGE1_ONLY (see FINDING_SINGLE_PAGE_PER_TURN.md); page-2 transcription was never demonstrated by that scenario.

## Four-tier routing (PROFILE-B)

| Tier | Layout | OCR det/rec | Formula (mfr) | Table structure (slanet) | VLM recognition |
|---|---|---|---|---|---|
| flash | CPU-explicit | AMDGPU EP | CPU-explicit | CPU-explicit | not used |
| basic | CPU-explicit | AMDGPU EP | CPU-explicit | CPU-explicit | not used |
| standard | CPU-explicit | AMDGPU EP | CPU-explicit | CPU-explicit | Native HIP (prebuilt b9892) |
| advanced | CPU-explicit | AMDGPU EP | CPU-explicit | CPU-explicit | Native HIP (per-block contract prompts) |

FINAL map with per-route execution evidence: `MINERU_EXECUTION_MAP_FINAL.json` (W03, this run).
