# FIN01.2 Owner Authorization & Performance Amendment v1.6
## MIOpen Auto-tuning, MIGraphX Cold Compilation & Production Cache Architecture

> Received verbatim in chat 2026-12-04. Recorded unmodified per campaign order-recording
> convention (same as MISSION_ORDER_OVERNIGHT_V1_0.md). Do not edit; corrections go in a
> successor order.

---

# 0. Owner Authorization

机器所有者已经明确表示：

“我全部授权。”

本次授权覆盖 FIN01.2 原始 Mission、Amendment v1.1–v1.5、Overnight Mission 中待执行的所有合法工程与科研任务。

具体包括：

- OmniDocBench v1.6 全量评测的项目所有者批准。
- 目标 RX 7900 XTX 的 GPU 资源使用批准。
- Layer-1 Agent-first 实验。
- Layer-2 真实 2B SLM 物理实验。
- MIOpen Auto-tuning。
- MIGraphX 编译与性能调优。
- Shape Bucketing。
- Persistent Cache。
- Session Pool。
- ROCm C++ 源码构建。
- ROOT-01/02/03/04 根因修复。
- MinerU Release Candidate 构建。
- FIN-001 Consumer Integration。
- 1h / 8h / 24h 稳定性实验。
- 必要的隔离开发环境及合法软件依赖安装。

不再重复询问已明确批准的项目所有者授权事项。

将本授权绑定至当前 Mission、目标硬件和具体实验名册。

生成：

OWNER_AUTHORIZATION_V16.json

记录授权来源、范围、日期、适用平台及相关任务。

项目所有者授权不能替代第三方数据许可证、独立评审员资格或 IJEVAL 中明确要求的独立批准。

立即核查真实授权加载器。

对于仅缺少机器所有者批准的门禁，按正式契约完成关闭。

对于仍需要独立审查的门禁，准备准确审核材料并保留 fail-closed。

不得自行伪造独立批准、修改授权加载器绕过检查或提升未获认证的资格状态。

---

# 1. Mission Priority

继续 FIN01.2 Product Closure Mission v1.5 的全部任务。

将 ROOT-04 升级为：

ROOT-04R — MIOpen/MIGraphX Cold-path Causal Attribution & Production Optimization。

本轮必须回答：

MIOpen Auto-tuning 是否是当前 MinerU Windows AMDGPU EP 分钟级冷启动和动态 Shape 编译延迟的主要原因？

不得预设答案。

必须通过真实物理实验、日志、源码及缓存差分建立因果证据。

同时继续三个产品目标：

1. Full OmniDocBench v1.6。
2. Agent-first real 2B SLM product value。
3. Versioned MinerU Release Candidate。

---

# R04R-00 — Historical Evidence Recovery

读取此前已经完成的 F03 实验：

- F03_EPCACHE_COLD_ocr_det.json。
- F03_EPCACHE_WARM_ocr_det.json。
- F03_EPCACHE_COLD_seal_det.json。
- F03_EPCACHE_WARM_seal_det.json。
- f03_ep_cache_probe.py。
- f03_cache_prewarm.py。
- fin012_amdgpu_hook.py。

历史结果：

OCR Detection：

- 6 shapes cold: 488.747s。
- Populated MXR cache: 2.764s。
- Speedup: 176.8x。

Seal Detection：

- 6 shapes cold: 442.371s。
- Populated MXR cache: 3.399s。
- Speedup: 130.1x。

保留 1920×1088 的非按位重复性观察。

上述结果属于历史组件级证据。

在 PLATFORM_REVISION_2 上重新验证，不得直接作为当前正式产品成绩。

同时审阅：

https://github.com/AIwork4me/omnidocbench-amd-windows/blob/main/docs/benchmarks/mineru-sample81-gate-2026-08-01.md

调查之前 Windows ROCm/MIOpen FindDb 文件锁、数据库损坏及新 Shape 调优问题是否在当前平台出现。

---

# R04R-01 — Backend Identity & Actual Library Attribution

首先确定实际 AMDGPU EP 调用了哪些计算库。

获取：

- AMDGPU EP DLL identity。
- MIGraphX version。
- MIOpen DLL identity，若存在。
- rocBLAS。
- hipBLASLt。
- hipRTC。
- COMGR。
- 其他实际编译组件。

必须证明：

1. MIOpen DLL 是否加载。
2. MIOpen 是否实际参与当前 ONNX 模型的卷积计算。
3. 是否调用 Find APIs。
4. 是否调用 Immediate APIs。
5. 是否调用 CompileSolution。
6. 哪些卷积由 MLIR、CK 或其他实现执行。

仅加载 DLL 不代表实际调用该库。

使用当前 Windows 平台可用的：

- Runtime logs。
- Process module inspection。
- Supported profiling/tracing。
- ETW。
- Debugger。
- Source-level analysis。
- 必要的隔离诊断构建。

不得修改受签名保护的正式生产 EP DLL。

生成：

ROOT04_BACKEND_ATTRIBUTION.json

---

# R04R-02 — Official Technical Research

审阅与当前版本对应的官方文档及源码：

https://rocm.docs.amd.com/projects/MIOpen/en/latest/how-to/find-and-immediate.html

https://rocm.docs.amd.com/projects/MIOpen/en/latest/reference/env_variables.html

https://rocm.docs.amd.com/projects/AMDMIGraphX/en/latest/how-to/model-performance-tuning.html

https://rocm.docs.amd.com/projects/AMDMIGraphX/en/develop/reference/MIGraphX-dev-env-vars.html

必须区分：

- MIOpen Find。
- MIOpen PerfDb tuning。
- MIOpen kernel compilation。
- MIGraphX graph compilation。
- MIGraphX kernel benchmarking。
- MLIR compilation。
- GEMM tuning。
- Cache serialization/deserialization。
- ORT partitioning。

官方 Linux 文档中的参数不能未经真机验证便认定适用于 Windows AMDGPU EP。

生成：

ROOT04_TUNING_MECHANISM_MAP.md

---

# R04R-03 — Cache Inventory & Windows Path Audit

独立识别以下缓存层：

L1：MIOpen System FindDb。

L2：MIOpen User FindDb。

L3：MIOpen PerfDb。

L4：MIOpen Kernel Cache。

L5：MIGraphX Problem Cache。

L6：AMDGPU EP Persistent MXR Cache。

L7：ORT Session / in-memory runtime cache。

对每层记录：

- Actual cache location。
- Creation timestamp。
- File identity。
- Cache key。
- Read/write permissions。
- Process ownership。
- Lock state。
- Hit/miss。
- File growth。
- Persistence across process restart。
- Persistence across service restart。

检查：

- 不同 Worker 是否共享正确缓存。
- MSIX 沙箱或服务账户是否影响目录权限。
- 是否出现 stale locks。
- 是否出现数据库损坏。
- 是否重复使用临时目录。
- 是否发生缓存版本冲突。

不得直接清空其他 Mission 使用的全局缓存。

所有冷缓存实验使用独立目录或可恢复快照。

---

# R04R-04 — MIOpen & MIGraphX Causal A/B Test

使用 OCR Detection、Seal Detection 以及实际受影响的其他 ONNX 模型。

冻结：

- Model SHA256。
- Input Tensor SHA256。
- Shape。
- Precision。
- GPU。
- Driver。
- Runtime。
- EP DLL identity。

对每个实验使用独立、已知状态的缓存目录。

## Experiment A — Default cold path

默认 MIOpen / MIGraphX 配置。

所有可控缓存为冷状态。

记录首次 Session 创建、首次推理、编译、调优及后续推理耗时。

## Experiment B — MIOpen FAST Find

在确认当前实际 MIOpen 版本支持后：

MIOPEN_FIND_MODE=FAST

其他条件保持不变。

测量 Find 时间、编译时间和最终稳态性能。

## Experiment C — MIOpen Pre-tuned Database

使用增量调优或当前版本正式支持的机制预先填充 User FindDb / PerfDb。

保留相同 MIGraphX 冷缓存条件。

验证仅预先提供 MIOpen 调优信息能节省多少时间。

## Experiment D — MIOpen Kernel Cache

使用已填充的 MIOpen Kernel Cache。

MIGraphX MXR Cache 保持冷状态。

区分 Solver Search 与 Kernel JIT 的贡献。

## Experiment E — MIGraphX Skip Benchmarking

若实际版本支持：

MIGRAPHX_SKIP_BENCHMARKING=1

保持 MIOpen 配置、数据库和缓存状态与对照一致。

测量 MIGraphX 自身 Benchmarking 的贡献。

## Experiment F — Persistent MXR Cache

使用已经填充的 AMDGPU EP cache_dir。

重新启动进程并执行相同 Shape。

验证 MXR 跨进程复用。

## Experiment G — Combined Optimization

MIOpen 预调优 + Kernel Cache + MIGraphX MXR Cache。

测量可实现的最佳受控冷启动和热启动性能。

上述实验必须根据实际可控缓存层建立正交或单变量对照。

不能通过同时清空多个缓存，再将全部差异归因给 MIOpen。

如某些缓存层无法独立控制，必须明确因果识别限制。

每个关键配置至少执行 3 次独立重复，资源允许时增加重复次数。

---

# R04R-05 — Real Timing Attribution

对每次运行采集：

- ORT session creation time。
- Graph partition time。
- Graph optimization time。
- MIGraphX compile time。
- MIOpen Find time。
- MIOpen tuning time。
- MIOpen kernel compilation time。
- HIPRTC compilation time。
- MLIR compilation time。
- GEMM tuning time。
- MXR load time。
- Cache lookup time。
- First inference time。
- Steady-state inference time。

使用真实时间戳和调用证据。

避免将嵌套调用的耗时重复相加。

不能观测的阶段标记 NOT_ESTABLISHED。

不得按猜测分配耗时比例。

最终生成：

ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json

明确裁决：

- MIOPEN_PRIMARY_CAUSE。
- MIOPEN_CONTRIBUTING_CAUSE。
- MIGRAPHX_PRIMARY_CAUSE。
- CACHE_MISS_PRIMARY_CAUSE。
- MULTI_FACTOR_CAUSE。
- INSUFFICIENT_EVIDENCE。

根据实际证据选择，不得预设。

---

# R04R-06 — Shape Distribution & Finite Buckets

收集合法开发文档的真实输入 Shape 分布。

重点覆盖：

- OCR Detection。
- Seal Detection。
- Table Classification。
- Table UNet。
- 其他动态 Shape 学习模型。

检查当前 /32 对齐为何仍形成大量不同 Shape。

记录：

- Unique input shapes。
- Unique internal convolution configurations。
- Unique MXR files。
- Compile count。
- Cache hit rate。
- Shape frequency。
- Compilation time per shape。

基于真实分布设计有限 Shape Buckets。

比较不同 bucket granularity，例如：

- 32。
- 64。
- 128。
- 256。

根据模型输入语义确定采用 padding、resize 或其他合法转换。

必须验证：

- Detection box correctness。
- Coordinate remapping。
- Small object recall。
- Seal detection。
- Table structure。
- Critical financial field preservation。

不得为了减少 Shape 数量而牺牲关键文档质量。

---

# R04R-07 — Offline Auto-tuning & Precompilation

在完成因果实验之后，设计可生产部署的预调优流程。

目标是将 Auto-tuning 和昂贵的图编译从业务请求路径移至安装、初始化或受控维护阶段。

实现：

- Shape inventory。
- Finite buckets。
- MIOpen FindDb / PerfDb prepopulation，适用时。
- Kernel Cache prepopulation。
- MIGraphX persistent MXR precompilation。
- Session pool initialization。
- Cache validation。
- Cache recovery。
- Cache invalidation。

必须提供：

prewarm-mineru.ps1

verify-performance-cache.ps1

profile-cold-start.ps1

profile-warm-start.ps1

所有脚本必须真实执行，而非占位实现。

Cache Identity 至少绑定：

- GPU architecture。
- Driver。
- ROCm。
- AMDGPU EP。
- MIGraphX。
- MIOpen。
- Model SHA256。
- Shape bucket。
- Precision。
- Compiler options。
- Tuning policy。

不允许跨不兼容平台盲目复用缓存。

不允许将本机调优缓存未经资格验核直接发布给所有 Radeon 设备。

---

# R04R-08 — Session Pool & Production Queue

解决 Doclib 串行 Worker 及编译阻塞问题。

必须区分：

- ACCEPTED。
- QUEUED。
- COMPILING。
- PARSING。
- VALIDATING。
- COMPLETE。
- FAILED。
- TIMEOUT。
- CANCELLED。

禁止 enqueue-as-completion。

设计：

- Session pooling。
- Cache-aware scheduling。
- Shape grouping。
- Bounded compilation queue。
- Worker recovery。
- Backpressure。
- Compilation timeout。
- Safe shutdown。

对于未知 Shape：

优先使用合法 bucket。

如果仍需编译，进入明确的受控编译状态。

不得无限阻塞其他文档。

如采用 CPU compatibility route，必须显式披露，不得静默回退。

---

# R04R-09 — Full Production Performance A/B Test

使用同一组完整文档进行正式对照。

P0：原始配置。

P1：MIOpen FAST 或其他经验证的低冷启动配置。

P2：Persistent Cache。

P3：Finite Shape Buckets。

P4：Offline Auto-tuning + Precompilation。

P5：Combined Production Candidate。

必须同时报告：

- Clean installation first-run cost。
- Offline prewarm total cost。
- Cold service startup with cache。
- First document latency。
- Warm document latency。
- P50/P95/P99。
- Pages/s。
- Documents/min。
- Compile count per 100 pages。
- Cache hit rate。
- Peak VRAM。
- Queue waiting time。
- Content quality。
- Numerical parity。

重点复验：

w04_crosstab_01 — 历史 1659.5s。

以及原 W04 320-task roster 中导致大量 NOT_RUN 的文档。

必须证明优化能改善真实 MinerU 产品路径。

单模型 100x 首次推理加速不能直接冒充完整文档 100x 加速。

---

# R04R-10 — Product Acceptance

建议预注册以下产品性能目标：

- 已预编译 Shape 的在线请求不再执行重复完整调优。
- 服务重启后缓存正常复用。
- 稳态请求不发生分钟级等待。
- Warm single-page P95 ≤ 5s。
- Typical four-page document P95 ≤ 15s。
- Cached evidence retrieval P95 ≤ 500ms。

以上是候选产品目标。

按照原有独立验收流程冻结。

如未达到目标，必须报告实际结果、剩余瓶颈和下一步优化方案。

任何性能优化不得破坏：

- GPU attribution。
- Document quality。
- Evidence completeness。
- Financial field accuracy。
- Source-bound locator。
- Cache integrity。
- Authorization。
- Determinism requirements。

---

# R04R-11 — Continue v1.5 Three Product Results

本次所有者授权已明确。

立即核查并处理已有待批准事项。

正式门禁真实通过后：

优先启动全量 OmniDocBench v1.6，1651/1651 pages。

继续完成 Oracle Isolation、Evidence-native Retrieval 和真实 Layer-2 2B SLM A/B/C/D/E 实验。

完成新版 MinerU RC 的实际 clean installation、版本化 Finance JobBot 集成和稳定性验收。

ROOT-04R 性能研究不得无条件阻塞已具备独立准入条件的正式 VLM Benchmark。

禁止增加其他通用 OCR Benchmark。

---

# Mandatory Deliverables

- OWNER_AUTHORIZATION_V16.json
- ROOT04_BACKEND_ATTRIBUTION.json
- ROOT04_TUNING_MECHANISM_MAP.md
- ROOT04_CACHE_INVENTORY.json
- ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json
- ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json
- ROOT04_SHAPE_DISTRIBUTION.json
- ROOT04_PRODUCTION_BUCKET_CONFIG.json
- ROOT04_CACHE_MANIFEST.json
- ROOT04_END_TO_END_PERFORMANCE_REPORT_CN.md
- ROOT04_END_TO_END_PERFORMANCE_REPORT_EN.md
- prewarm-mineru.ps1
- verify-performance-cache.ps1
- profile-cold-start.ps1
- profile-warm-start.ps1

所有证据必须提交至对应 GitHub Mission 分支，并核实 local/remote HEAD。

---

# Final Scientific Questions

必须用真实证据回答：

1. Does the Windows AMDGPU EP actually call MIOpen for the affected ONNX convolutions?
2. How much of the cold-path latency comes from MIOpen Find, tuning and kernel compilation?
3. How much comes from MIGraphX graph compilation and its own kernel benchmarking?
4. Why does a new document trigger additional compilation even when persistent cache is enabled?
5. Can offline tuning, finite Shape Buckets and persistent caches eliminate repeated online compilation?
6. What is the actual end-to-end speedup for MinerU?
7. Can this solution become a reusable Windows Radeon developer engineering asset?

立即执行。

Do not disable tuning blindly.

Move expensive tuning out of the production request path when evidence supports it.

Measure first, establish causality, optimize, requalify, and deliver.
