# FIN01.2 Final Overnight Mission v1.8
## Full Benchmarking vs Skip-benchmarking Best Practices, Production Optimization & Final Product Qualification

---

# 0. Final Mission Directive

你现在担任本任务的 Principal AI Infrastructure Engineer、ROCm Performance Engineer、Document Intelligence Architect、Scientific Evaluation Engineer 和 Release Engineer。

本任务为 FIN01.2 最终收官 Mission，而非单独的 ROOT-04R 后续实验。

在机器所有者休息期间，持续自主执行，尽最大努力完成 FIN01.2 的全部原始目标、剩余任务和生产级验收。

以下既有任务全部继续生效：

- FIN01.2 Original Mission M00–M11。
- Continuation Order v1.1。
- Amendment v1.2–v1.7。
- Overnight Mission。
- Product Closure Mission v1.5。
- ROOT-04R Production Closure。

本次任务增加一个必须交付的独立成果：

**通过真实、全面、可复现的 A/B Test，确定 MinerU 中哪些模型及输入 Shape 适合 Full Benchmarking，哪些适合 Skip-benchmarking，并形成经过实证支持的最佳实践指南和可执行的生产调优策略。**

最终交付四项核心成果：

## Product A — Official Quality

Windows + RX 7900 XTX + ROCm 10.2 上的全量 OmniDocBench v1.6 官方评测结果。

## Product B — Performance Best Practices

MinerU Full Benchmarking vs Skip-benchmarking 完整评测、最优策略矩阵、生产缓存方案和开发者最佳实践。

## Product C — Agent-first Business Value

在无 Ground Truth Leakage、完整证据保障和真实 2B SLM 执行条件下，量化 Agent-first 的 Token、工具调用、正确率、时间及成本收益。

## Product D — Production Engineering Asset

一个 Finance JobBot 可以直接安装、稳定调用、版本化依赖、独立验核和回滚的 MinerU Release Candidate。

完整 GPU Enablement、ONNX 上游修复和科学研究仍然继续。

**Scientific research and stable engineering must be delivered separately.**

不得为了完成任务而降低科学标准、独立验收标准或生产质量标准。

---

# 1. Resume from Verified Checkpoints

## MinerU-ROCm

Repository：

https://github.com/AIwork4me/MinerU-ROCm

Branch：

mission/mineru-windows-gfx1100-rocm102-production-rc

Verified baseline：

bacf942a2dc807ae9ee0865a95a889ac9665581a

## Inclusive-JobBot

Repository：

https://github.com/AIwork4me/Inclusive-JobBot

Branch：

mission/fin012-mineru-production-qualified-integration

Verified baseline：

cbc30a26e2ad468b82a79be3f956cebe8e3e3ed2

启动后立即核实最新合法远端状态。

如已有新的有效提交，从最新状态继续。

禁止回退、覆盖或删除历史科研成果。

首先读取：

- AGENTS.md。
- MISSION_STATE.json。
- TASK_LEDGER.md。
- BLOCKERS.md。
- OVERNIGHT_RESUME.md。
- ENVIRONMENT_LOCK_V2.json。
- MODEL_LOCK.json。
- OWNER_AUTHORIZATION_V16.json。
- ROOT04 系列全部证据。
- ROOT04_PERFORMANCE_PREREGISTRATION.json。
- ROOT04_PRODUCTION_BUCKET_CONFIG.json。
- ROOT04_CACHE_MANIFEST.json。
- ROOT04_SESSION_POOL_QUEUE_DESIGN.md。
- 既有 RC Manifest。
- IJEVAL 独立评测及模型准入契约。

不要重复建设已完成的环境。

---

# 2. Frozen Platform

| Item | Configuration |
|---|---|
| Platform | FIN012_PLATFORM_REVISION_2 |
| OS | Native Windows |
| GPU | AMD Radeon RX 7900 XTX |
| Architecture | gfx1100 |
| VRAM | 24GB |
| Driver | Adrenalin 26.11.2 |
| Internal driver | 32.0.32029.2010 |
| ROCm | 10.2.0 |
| AMDGPU EP | WinML Framework 2 v2.2611.67.0 |
| EP DLL | 7.15.2611.126 |
| ONNX backend | AMDGPU EP / MIGraphX |
| VLM backend | Native HIP |
| MinerU | 4.2.3 |
| VLM | MinerU2.5-Pro-2605-1.2B Q8_0 |
| Production VLM engine | Official llama.cpp b9892 win-hip |
| General quality benchmark | OmniDocBench v1.6 FULL ONLY |

以实际环境身份和已冻结工件为准。

不进行未经必要性证明的驱动、系统及运行时升级。

---

# 3. Owner Authorization & Independent Governance

机器所有者此前已经明确授权：

“我全部授权。”

OWNER_AUTHORIZATION_V16.json 继续生效。

覆盖：

- GPU 物理实验。
- 正式质量评测的所有者批准。
- 2B SLM 物理实验的所有者批准。
- 性能调优。
- 源码修复。
- 缓存预热。
- RC 集成。
- 必要的隔离软件依赖安装。
- 长时间稳定性实验。

不再重复询问已经获得的所有者授权。

但必须区分：

1. Owner authorization。
2. Dataset admission。
3. Data-use authorization。
4. Independent reviewer approval。
5. Model Capability Passport。
6. GPU execution release。
7. Independent production qualification。

所有者授权不能自动替代独立数据许可审查、模型能力准入和独立质量认证。

不得通过伪造评审员身份、修改门禁字段、创建虚假 Passport 或绕过加载器获得 PASS。

立即执行真实授权加载器检查。

对于仍然缺少的独立批准，准备完整、最小化、可直接审阅的审核包。

如果外部审批暂时不可获得，不等待、不停止其他工程任务。

正式 Benchmark 或 Layer-2 阻塞时，立即调度其他合法任务。

---

# 4. Overnight Autonomous Execution

默认执行窗口：

10 小时。

最后 30 分钟用于验核、证据封存、GitHub 同步和晨报。

以实际机器使用预算为准。

建立持久化任务 DAG：

FIN012_FINAL_OVERNIGHT_DAG.json

每项任务包含：

- Task ID。
- Dependencies。
- Priority。
- Authorization。
- Required resources。
- Expected evidence。
- Timeout。
- Retry policy。
- Checkpoint。
- Status。
- Next action。

必须遵循：

- 单 GPU Lease。
- CPU-only 工作可并行。
- 不污染正式性能实验。
- 每个长任务具有 Heartbeat。
- 每个实验具有可恢复 Run ID。
- 原子化写入证据。
- 有界重试。
- 失败隔离。
- 可停止的持久化执行器。
- 真实进度与分母管理。

不得因为一个任务失败或 BLOCKED 就结束整个 Mission。

不得反复执行已经证明无效的实验。

对于 ROOT-01/02/03，默认采用有界探索窗口；若取得红转绿突破，可继续投入剩余资源。

对于 24h 稳定性测试，如果当前窗口不足，只能按照已批准的持续运行计划启动或保留真实进度，不能提前授予 PASS。

如果不存在可靠持续运行条件，安全停止并保存恢复入口。

---

# F00 — Exact-head Evidence Reconciliation

首先完成 Amendment v1.7 R17-00。

冻结 ROOT-04R 第一梯队的真实结论：

- 当前被测 AMDGPU EP 路径无 MIOpen 参与证据。
- MIGraphX Benchmarking 为主要冷路径开销。
- OCR Detection benchmarking 差分约 78.5%。
- Seal Detection benchmarking 差分约 68.7%。
- Flash 单文档 P0：2260.2s。
- P1：577.5s。
- P2：35.3s。
- PP：35.3s。
- 单文档跨重启持久缓存加速：64.0x。
- 68 个 Shape 预热验证。
- 43 个 MXR 清单。
- 1920×1088 存在执行级非确定性。
- 当前产品缓存约 32.9GB。
- 预热 Manifest 复算约 16.73GB。
- 最大 MXR 约 1.51GB，需核对报告中的 262MB 口径。

严格区分：

- 原始实测。
- 因果差分估计。
- 组件级结果。
- 文档级结果。
- Flash 路径。
- 完整四档位产品路径。
- 缓存命中分类。
- 产品性能门禁。

特别修复：

1. 10s 诊断阈值不得冒充 1.5s 热加载验收。
2. 68 个原预热 Shape 不等于最终桶化库存。
3. 历史 Layer-1 Oracle Leakage 必须保持诊断级裁决。
4. 历史 Demo 不能冒充完整 Finance JobBot 验收。
5. RC.1 仅为 HYBRID_ENGINEERING_RC。
6. 未部署队列设计不能报告为实际生产功能。

生成：

FIN012_FINAL_EVIDENCE_BASELINE.json

---

# F01 — Authorization Closure & Immediate Full Benchmark Dispatch

立即完成 R17-08/R17-09。

## F01.1 OmniDocBench

核查：

- A04 Review Package。
- Dataset admission。
- Independent reviewer。
- Authorization registry。
- 实际 gate_use 返回值。
- GPU execution release。
- Independent metric thresholds。

固定：

Dataset HF revision：

d386947f7fc3bafdcd756c8485845a2f43a19875

Evaluator commit：

2b161d010d2e3aff77a0edef359ea3a6411d23cd

GT SHA256：

a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496

正式独立 VLM Arm 具备全部前置条件时，立即启动：

Q3c — Standalone Native HIP VLM。

不等待 ROOT-01/02/03 或全部 Tuning Policy 研究完成。

若仍 DENIED：

保留 FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION。

不得读取未经授权的正式数据集内容开展调优或预测。

## F01.2 SLM Capability Passport

审阅 Inclusive-JobBot 已有 IJ-SLM、IJ-NANO、IJEVAL 研究证据。

候选模型：

- MiniCPM5-2B。
- LFM3-1.7B。
- Qwen3.5-2B。

优先复用已经具备充分能力证据的模型。

审阅已有物理实验、工具调用、任务规划及模型身份。

按照现行契约补齐必要的最小模型准入实验和审核包。

不得自签独立 Passport。

若模型合法准入且物理执行门禁生效，立即调度真实 Layer-2。

---

# F02 — Full Benchmarking vs Skip-bench Scientific Evaluation

这是本次过夜 Mission 必须重点完成的新任务。

最终必须回答：

**Which MinerU models and input shapes should use Full Benchmarking, and which should use Skip-benchmarking, based on measured quality, determinism, latency and lifecycle cost?**

不能仅提供理论分析。

必须进行真实物理 A/B Test。

## F02.1 Complete Model Inventory

覆盖全部八个 ONNX 模型：

| Model | Scope |
|---|---|
| OCR Detection | Mandatory |
| OCR Recognition | Mandatory |
| Seal Detection | Mandatory |
| Table Classification | Mandatory |
| Table UNet | Mandatory |
| PP-DocLayoutV2 | After GPU admission |
| PP-FormulaNet_plus-M | After GPU admission |
| SLANet-plus | After GPU admission |

Native HIP VLM 单独评测，标记：

MIGRAPHX_BENCHMARKING_NOT_APPLICABLE。

未通过 GPU 准入的 ONNX 模型，不得使用 CPU 结果冒充 AMDGPU EP 调优结果。

生成：

MINERU_TUNING_MODEL_INVENTORY.json

---

## F02.2 Actual Shape Distribution

使用合法开发文档及此前冻结的 71 文档名册。

必须收集实际 Pipeline 输入，而非仅使用随机 Tensor 或理论纸张尺寸。

统计：

- Model identity。
- Raw input shape。
- Preprocessed input shape。
- Final bucket。
- Shape frequency。
- Input aspect ratio。
- Document type。
- Page density。
- Crop count。
- Internal convolution configuration，若可观测。
- MXR key。
- Compile count。

重点覆盖：

- 普通发票。
- 长合同。
- 密集财务报表。
- 银行流水。
- 印章。
- 小文字。
- 密集表格。
- 跨页表格。
- 极端长宽比。
- 4000px 上限附近。

必须披露合成语料 Shape 分布偏差。

不得将 563/570 页同一 Shape 的历史分布当成真实生产分布。

如果缺少合法真实文档，用合成及已有授权开发文档完成阶段性研究，并明确覆盖限制。

---

## F02.3 Bucket Parity Qualification

执行 R17-01。

对比：

B0：原始动态 Shape。

B1：/64 pad-up。

B2：/128 pad-up。

B3：/256 pad-up。

禁止直接启用未经验证的 resize-snap。

检测模型保持原始几何比例，并正确裁剪 padding 区域。

评测：

- Detection count。
- Box IoU。
- Coordinate mapping。
- Precision/recall。
- Small-object recall。
- Edge detection。
- Seal detection。
- Table structure。
- OCR string equality。
- Critical financial fields。

OCR Recognition 重点验证：

- CTC trailing padding。
- 不同长度文本。
- 中文字符。
- 数字。
- 小数点。
- 负号。
- 币种。
- 置信度及最终字符串。

必须按照既有预注册质量门禁执行。

不得因为桶化能减少编译次数就降低内容质量标准。

最终冻结：

QUALIFIED_SHAPE_BUCKET_MATRIX.json

只有通过质量门禁的模型和桶，才能进入正式生产 Tuning Policy。

---

## F02.4 Preregistered Full/Skip Experiment Matrix

建立：

FULL_VS_SKIP_EXPERIMENT_PLAN.json

对每个已获得 GPU 准入的模型选择：

- 最常见 Shape。
- 中等频率 Shape。
- 大 Shape。
- 边界 Shape。
- 已知非确定性 Shape，适用时。

固定 Shape 模型必须覆盖其全部实际受支持输入配置。

动态 Shape 模型优先覆盖所有拟部署的生产桶。

如果时间不足以完成全部生产桶的双策略实验，必须：

1. 优先完整覆盖五个已准入模型。
2. 完成高频及边界 Shape 的双策略重复实验。
3. 保留剩余桶为 NOT_ESTABLISHED。
4. 不对未测桶发布未经验证的确定性推荐。

每组必须冻结：

- Model SHA256。
- Input SHA256。
- Exact Shape。
- Precision。
- GPU identity。
- Driver identity。
- EP DLL digest。
- Runtime identity。
- Compiler options。
- Cache policy。
- Tuning policy。

禁止混合不同模型、精度和输入配置。

---

## F02.5 Four-arm Tuning Experiment

### T-A — Full Benchmarking Cold

默认完整 Benchmarking。

使用隔离的冷 MXR Cache。

测量真实首次编译成本和生成的 Kernel/solution 身份。

### T-B — Skip-benchmarking Cold

在已验证的 Windows EP 路径中启用：

MIGRAPHX_SKIP_BENCHMARKING=1

其他条件与 T-A 保持一致。

### T-C — Full Benchmarking Warm

使用 T-A 对应的完整缓存。

分别验证：

- 同 Session。
- 新 Session。
- 新进程。
- 服务重启。
- 必要时主机重启。

### T-D — Skip-benchmarking Warm

使用 T-B 对应的缓存。

重复 T-C 的全部测试。

必须隔离 Full/Skip Cache Namespace。

不得假设底层 AMDGPU EP Cache Key 已包含 tuning policy。

不得用同一个 MXR 缓存验证两种编译策略。

如果环境变量为进程级配置，必须使用独立 Worker 或独立进程实现策略隔离。

不得在无法证明生效的情况下，声称同一进程可以逐请求动态切换策略。

---

## F02.6 Experimental Repetition & Measurement Discipline

每个关键 Model × Shape × Policy：

- 至少 3 次独立冷编译。
- 至少 3 次独立进程热加载。
- 稳态推理至少 100 次有效样本，或根据预注册的统计收敛条件增加样本。
- 对极昂贵编译保留明确预算及未执行状态。

采用配对、交替或预注册的随机化运行顺序，减少：

- GPU 温度。
- GPU Clock。
- Driver shader cache。
- OS filesystem cache。
- Background activity。
- Thermal throttling。

造成的偏差。

记录：

- Cold compile latency。
- Benchmarking overhead。
- First inference latency。
- Cache load latency。
- Warm inference latency。
- P50/P95/P99。
- GPU Clock。
- GPU utilization。
- Peak VRAM。
- Process RSS。
- Power，若可真实测量。
- MXR size。
- Number of cache artifacts。
- Cache hit/miss。
- Output SHA256。
- Actual provider attribution。

必须进行真实 GPU 同步或使用有效的运行时计时边界。

不得只测 API enqueue 时间。

---

## F02.7 Numerical & Semantic Quality Qualification

性能评测必须同时完成数值和内容验核。

至少包含：

- CPU reference。
- Original GPU reference。
- Full Benchmarking。
- Skip-benchmarking。
- Bucketed Full。
- Bucketed Skip。

报告：

- Max absolute error。
- Max relative error。
- Error percentiles。
- NaN/Inf。
- Output shape。
- Bitwise equality。
- Detection boxes。
- OCR text。
- Table structure。
- Critical financial values。

不得仅根据 out_sum 相近判断等价性。

重点研究 1920×1088 的执行级非确定性。

区分：

1. 编译阶段不同 solution selection。
2. 同一 solution 的执行级非确定性。
3. 浮点舍入差异。
4. 语义输出差异。
5. 实际金融关键字段变化。

如果只出现可接受的数值差异，必须依据原有独立质量契约裁决。

若出现关键字段、金额、检测或表格错误，对应策略不得进入生产。

不允许事后放宽质量标准。

---

## F02.8 Tuning Break-even Analysis

必须计算每个适用 Model × Shape 的调优投入回收次数。

定义：

C_full = Full Benchmarking 首次编译时间。

C_skip = Skip-benchmarking 首次编译时间。

L_full = Full Benchmarking 稳态推理延迟。

L_skip = Skip-benchmarking 稳态推理延迟。

当 L_skip > L_full 时：

Break-even invocations = (C_full - C_skip) / (L_skip - L_full)。

所有单位必须一致。

如果 Full Benchmarking 不具有稳定稳态性能优势，则报告：

NO_POSITIVE_TIME_BREAK_EVEN。

不能给出虚假的有限回收次数。

进一步建立生命周期成本模型：

Total lifecycle cost =

Offline tuning cost

+ Number of service restarts × Cache load cost

+ Number of inferences × Warm inference cost

+ Unexpected cache miss cost

+ Cache storage and maintenance cost。

至少比较：

- 一次性使用。
- 每日低频使用。
- 日常中频使用。
- 高频生产服务。
- 多次服务重启。
- 频繁模型版本更新。
- 多 Shape 长文档处理。

业务频率未经真实测量时，以明确假设及敏感性分析呈现。

不得虚构实际客户请求量。

如果置信区间无法证明收益，判决为 INCONCLUSIVE，不强行选出赢家。

---

## F02.9 Tuning Policy Decision Matrix

为每个已评测 Model × Shape 给出以下裁决之一：

- FULL_BENCHMARK_OFFLINE。
- SKIP_BENCHMARK_OFFLINE。
- SKIP_BENCHMARK_ON_DEMAND。
- REUSE_EXISTING_QUALIFIED_CACHE。
- EXPLICIT_COMPATIBILITY_ROUTE。
- NOT_QUALIFIED。
- INCONCLUSIVE。

选择顺序：

第一优先级：内容正确性。

第二优先级：确定性及可靠性。

第三优先级：用户实际端到端等待。

第四优先级：生命周期成本。

第五优先级：资源与缓存体积。

必须允许如下结论：

- 某些模型始终适合 Skip-bench。
- 某些高频 Shape 值得 Full Benchmarking。
- 某些 Shape 的 Full/Skip 性能没有显著区别。
- 某些 Full Benchmarking solution 不符合质量要求。
- 某些 Skip-bench solution 不符合质量要求。
- 某些模型尚不支持 AMDGPU EP。

任何结论均须有真实实验依据。

不得事先指定哪个模型必须使用 Full 或 Skip。

---

## F02.10 Mandatory Best Practices Scorecard

最终输出一张可以直接供开发者参考的表格：

| Model | Shape/Bucket | Full Compile | Skip Compile | Full Warm | Skip Warm | Full MXR | Skip MXR | Quality | Determinism | Break-even | Recommendation |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|---|

对所有八个 ONNX 模型给出状态。

对于每个已准入模型，至少给出有实测支持的适用条件和策略推荐。

对未测或未准入部分明确标记。

同时输出模型级汇总：

| Model | Recommended Default | Full-bench Conditions | Skip-bench Conditions | Exceptions | Evidence |
|---|---|---|---|---|---|

---

# F03 — Developer Best Practices Guide

根据 F02 实际结果，编写高质量中英文开发者最佳实践。

文件：

docs/performance/MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_CN.md

docs/performance/MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_EN.md

指南必须回答：

1. 为什么 MIGraphX 第一次执行可能特别慢？
2. 为什么当前 AMDGPU EP 路径与 MIOpen Auto-tuning 不同？
3. Full Benchmarking 和 Skip-benchmarking 的真实区别是什么？
4. 各模型适合什么策略？
5. 为什么不能只看首次编译速度？
6. 如何选择有限 Shape Buckets？
7. 如何计算调优投入回收次数？
8. 如何离线预热？
9. 如何验证缓存确实复用？
10. 如何避免缓存无限增长？
11. 如何应对首次出现的新 Shape？
12. 如何在驱动、EP 或模型更新后安全重建缓存？
13. 如何处理非确定性？
14. 如何定位分钟级性能问题？
15. 如何在其他 Radeon GPU 上重新资格认证？

必须提供真实可用的：

- PowerShell 命令。
- Full Benchmarking 示例。
- Skip-bench 示例。
- Cache verification。
- 性能分析命令。
- 环境变量支持范围。
- 推荐生产配置。
- 常见错误及解决方法。
- 真实 A/B Test 数据。
- 已知限制。

面向普通开发者编写，强调 frictionless deployment。

不得将 RX 7900 XTX 的实测结果直接推广至所有 Radeon GPU。

同时提供机器可读策略：

MINERU_TUNING_BEST_PRACTICES.json

该策略必须包含 Model、Shape、适用条件、推荐 Policy、质量门禁、证据引用及版本身份。

指南与实际生产配置必须保持一致。

---

# F04 — Production Cache & Radeon EP Performance Manager

完整执行 R17-02/R17-03/R17-05。

## F04.1 Cache Integrity

修复现有预热及验证实现。

Verify 必须是独立验核行为。

不允许：

- 验证时自动修复原缓存。
- 验证时覆盖原 Manifest。
- 将新编译生成的 MXR 加入原验核清单。
- 仅通过耗时推断 Cache Hit。

必须分离：

CACHE_INTEGRITY_PASS。

CACHE_REUSE_PASS。

CACHE_LATENCY_PASS。

对验证前后的缓存文件及编译事件执行差分。

如 EP 无法在缺失缓存时禁止编译，使用隔离副本执行验证，并记录任何新增或变化工件。

## F04.2 Cache Lifecycle

实现：

- Runtime-derived identity。
- Model digest。
- Shape identity。
- Policy identity。
- Versioned cache namespace。
- Atomic manifest。
- Disk budget。
- Per-model quota。
- Stale cache isolation。
- Corruption quarantine。
- Eviction。
- Safe rebuild。
- Concurrent access protection。

核查实际 MXR 文件体积及报告差异。

不允许删除其他 Mission 的有效缓存。

不得无条件将全部缓存打包进用户发行包。

## F04.3 Performance Manager

在 MinerU-ROCm 内完成模块化实现：

- ShapePlanner。
- TuningPolicy。
- CacheManager。
- PrewarmEngine。
- CompileScheduler。
- PerformanceObserver。

暂不创建新的独立仓库。

必须实际调用 F02 产生的最佳策略矩阵。

不得硬编码未经评测的最佳策略。

如果某个 Shape 未被准入：

采用经批准的保守路由、结构化拒绝或隔离编译。

不得静默回退。

## F04.4 Offline Prewarm

对最终选定生产桶执行真实预热。

不是机械地将所有桶设为 Full Benchmarking。

按实测推荐策略选择。

记录：

- Prewarm cost。
- Per-model cost。
- Cache footprint。
- Manifest。
- Cross-process reuse。
- Cross-service reuse。
- Compilation count。
- Integrity。

预热后必须执行独立验证。

修复四个部署脚本及其绝对路径依赖。

支持：

- Resume。
- Progress。
- Verify-only。
- Explicit repair。
- Policy selection。
- Runtime discovery。

---

# F05 — ROOT-04R Production Performance Closure

完成 Amendment v1.7 剩余全部性能任务。

继续原 P0–P5 矩阵：

P0：原始冷缓存。

P1：Skip-bench 冷缓存。

P2：持久缓存跨重启复用。

P3：经过质量验核的有限 Shape Buckets。

P4：基于实测策略的离线预热。

P5：完整生产候选。

如需新增 Arm，必须在执行前登记，不得覆盖既有 Arm 的实验语义。

另外建立生产策略对比：

U0：全部适用模型 Full Benchmarking。

U1：全部适用模型 Skip-bench。

U2：F02 决策得到的混合最佳策略。

三种策略使用相同合法输入、相同最终模型及相同质量验收。

分别报告：

- Offline tuning cost。
- Cache footprint。
- Cold startup。
- Warm startup。
- End-to-end latency。
- P50/P95/P99。
- Throughput。
- Unexpected shape miss。
- Quality。
- Determinism。
- Lifecycle cost。

混合策略未必优于统一策略，必须允许真实实验否定该假设。

首先复验：

w04_crosstab_01。

随后完成冻结的 71 文档名册。

必须恢复此前由于冷编译导致未完成的长文档。

不得只挑选容易解析的短文档。

记录首次成功率、完成率、失败、超时和全部原始分母。

重点复核 T1–T6 性能目标：

- 已预热 Shape 无重复完整编译。
- 跨服务重启正常复用缓存。
- 无分钟级稳态阻塞。
- Warm single-page P95 ≤ 5s。
- Typical 4-page P95 ≤ 15s。
- Cached evidence retrieval P95 ≤ 500ms。

原目标的独立审批状态保持真实。

未达到时报告 FAIL 或 PARTIAL。

不得以平均值替代 P95。

---

# F06 — Full Four-tier Runtime Qualification

完整执行 R17-06。

真实验证：

- Flash。
- Basic。
- Standard。
- Advanced。

通过：

- CLI。
- Python API。
- Local Service。
- Doclib。
- Typed Gateway。

解决：

- Managed-engine health probe。
- MINERU_HOME isolation。
- Flash torch fp16 HIP 崩溃。
- Backend auto-flip。
- Worker crash。
- Orphan process。
- Queue stall。
- CLI encoding failure。
- Cache routing。
- Service shutdown。

必须逐档位记录：

- Actual execution graph。
- Model identity。
- AMDGPU EP nodes。
- Native HIP VLM。
- Explicit CPU routing。
- Tuning policy。
- Cache identity。
- Actual latency。

不能以 Flash 64x 结果代替 Basic、Standard、Advanced 的实际性能。

## Queue implementation

从设计进入真实实现。

状态机至少覆盖：

ACCEPTED → QUEUED → COMPILING/PARSING → VALIDATING → COMPLETE。

以及 FAILED、TIMEOUT、CANCELLED、INCOMPLETE。

必须实现真实：

- Heartbeat。
- Worker isolation。
- Bounded compile queue。
- Backpressure。
- Safe cancellation。
- Timeout cleanup。
- GPU release。
- Retry quarantine。
- Restart recovery。

不能在 sess.run 返回后才将历史耗时当成实时 COMPILING 状态。

不可中断 Native 调用必须使用可靠进程隔离。

状态变化不能代替实际资源清理。

---

# F07 — OmniDocBench v1.6 FULL Official Quality

唯一正式通用文档质量 Benchmark：

OmniDocBench v1.6 FULL。

全部 1651 页。

不执行其他 OmniDocBench 版本。

不增加其他通用 OCR Benchmark。

## F07.1 Priority Independent VLM Arm

正式授权和预注册条件满足后，优先启动：

Q3c Standalone Native HIP VLM。

必须经过真实完整文档解析适配路径：

- Layout。
- Block-specific prompts。
- Vision preprocessing。
- Single-page independent turns。
- OCR/VLM recognition。
- OTSL → HTML。
- Formula postprocessing。
- Reading order。
- Official prediction serialization。

不得使用简单全文转录结果冒充完整文档解析结果。

## F07.2 Full Evaluation Matrix

继续：

Q1 — CPU Reference Basic。

Q2 — Explicit Hybrid AMDGPU EP Basic。

Q3a — MinerU Standard。

Q3b — MinerU Advanced。

Q3c — Standalone Native HIP VLM。

Q4 — Independent same-model reference，若可获得。

每个正式 Arm 必须单独冻结配置。

只有原契约明确证明配置和预测身份等价时才允许复用。

最终 Tuning Policy、Bucket 或运行时发生影响质量的变化时，重新执行受影响正式 Arm。

## F07.3 Official Scoring

全部预测重新生成。

记录：

- 1651 页完整分母。
- Per-page input/output identity。
- Failed。
- Empty。
- Truncated。
- Timeout。
- Retry。
- Latency。
- GPU attribution。

使用官方 Evaluator。

独立复算：

- Overall。
- Text Edit Distance。
- Formula CDM。
- Table TEDS。
- Reading Order。
- 官方其他支持指标。

比较已核实的官方 95.75、95.72 及历史 Linux/Windows 参考成绩。

明确模型精度、量化、推理引擎和评测身份差异。

95.25 为原建议候选门槛，未经独立审批不得称为正式标准。

禁止使用正式确认集进行反复性能或质量调参。

部分预测不得称为 FULL Benchmark。

若因独立授权仍然 BLOCKED，必须保存准备完成的执行器及直接恢复命令。

---

# F08 — Oracle Isolation & Evidence-native Retrieval

完整执行 v1.5 和 R17-10。

历史 320-task Layer-1 存在 Ground Truth Leakage。

不得直接复用旧执行器产生正式商业价值结论。

## F08.1 Oracle Isolation

Runner 不允许访问：

- Expected answer。
- Expected amount。
- Expected action。
- Expected abstention。
- Ground Truth locator。

执行时仅允许访问真实用户任务、合法文档、语义字段要求及工具契约。

独立 Oracle 仅在执行证据封存后评分。

必须进行泄漏负向测试：

- 修改预期答案，Runner 行为不变。
- 删除 Oracle，Runner 仍可执行。
- 修改 expected_action，不改变运行决策。
- 交换正确金额，不改变检索停止条件。
- Oracle mutation 正确影响评分。
- 执行进程无法读取独立答案工件。

## F08.2 Evidence-native Retrieval

完成：

- Document-scoped Search。
- Page read。
- Block read。
- Table read。
- Cell read。
- Clause read。
- Source-bound Locator。
- Document identity。
- Evidence deduplication。
- Missing evidence detection。
- Conflict detection。
- Cross-document isolation。
- Adaptive context routing。

禁止全局 Top-K 后过滤冒充真正 Scoped Search。

禁止将全文头部读取冒充页级定位。

未知文档身份必须拒绝。

## F08.3 Long-document Integration

将 C3 逐页独立协议真正集成至产品 Pipeline。

验证：

- 1–64 页。
- 完整页面覆盖。
- 实际内容完整性。
- 关键金融字段。
- 跨页表格。
- 补充协议。
- 阅读顺序。
- 重复检测。
- 缺页检测。
- 原始 Locator。

不能仅依赖合成页面 Marker 获得内容 PASS。

---

# F09 — Agent-first Real 2B SLM Product Value

完整完成原始 Agent-first 科研目标。

历史 320-task roster 可作为重新分类后的开发及诊断集。

建立未发生答案泄漏的独立确认集。

原 188 NOT_RUN 对应文档必须复验，不能忽略困难样本。

## Five-arm Comparison

A：Full-context。

B：Search-only。

C：Search + Precise Locator + Bounded Read。

D：Deterministic Evidence Coverage Controller。

E：Structured Evidence-first + Adaptive Routing。

同一模型、同一任务、同一文档、同一解析工件。

## Layer 1

完成至少 300 个独立证据任务的工具级配对实验。

原冻结的 320-task 开发名册尽可能完整复验。

新确认集按照 IJEVAL 正式规则冻结。

## Layer 2

在获得真实模型 Passport、GPU 执行批准及独立名册准入后：

选择一个约 2B 模型，完成真实五臂对照。

优先完整执行一个模型，不盲目扩展模型数量。

若资源不足，使用预先冻结的分层子集，保持全部适用 Arm 配对。

剩余任务保留 NOT_RUN。

禁止使用字符数冒充 Token。

必须统计：

- Actual input tokens。
- Actual output tokens。
- Tool schema tokens。
- Tool result tokens。
- History tokens。
- Retry tokens。
- Model calls。
- Tool calls。
- GPU-seconds。
- End-to-end latency。
- Correct task rate。
- Complete evidence rate。
- Correct abstention。
- Cost per correct task。

分别报告：

- Short documents：1–2 页。
- Medium documents：4–8 页。
- Long documents：16–32 页。
- Very long documents：64 页及以上。

所有金额、币种、单位及字段归属使用独立 Oracle 验核。

Declared success 必须具备完整必要证据。

不得通过拒绝所有任务获得安全 PASS。

采用配对统计和置信区间。

最终必须回答：

1. Agent-first 节省多少真实输入 Token？
2. 总 Token 是否减少？
3. 工具调用成本是否增加？
4. 正确率是否改善？
5. 必要证据是否完整？
6. 每个正确任务的成本是否降低？
7. 哪些长文档和岗位任务最适合 Evidence-first？
8. 哪些短文档应该采用 Full-context？

不得预设 Agent-first 必然优于全文输入。

---

# F10 — Full GPU Enablement & Upstream Research

继续 ROOT-01/02/03。

ROOT-01：

- 真实图像预处理。
- im_shape。
- scale_factor。
- 完整 Feed。
- Crash dump。
- 最小复现。
- 源码级归因。
- 红转绿。

ROOT-02：

- invalid vector subscript。
- Loop carried state。
- Shape/layout。
- 实际调用栈。
- 最小复现。
- 完整模型数值等价性。

ROOT-03：

- Dynamic Tile runtime repeats。
- 候选补丁实际编译。
- Runtime test。
- Loop semantics。
- Zero/negative repeats。
- Overflow。
- Allocation safety。
- SLANet 完整模型 GPU 准入。
- 等价图转换。
- 实际表格质量。

三个模型一旦通过 GPU 准入，立即纳入 F02 Full/Skip Benchmarking 实验。

上游贡献必须具有：

- 最小复现。
- 源码级解释。
- 可编译修复候选。
- Regression tests。
- Before/After evidence。

未经验证的研究补丁不得直接替换正式生产 EP。

不得因为 Hybrid RC 可工作而放弃完整 GPU Enablement。

但不允许这些科研任务无条件阻塞已满足前置门禁的产品交付。

---

# F11 — Release Candidate Final Integration

完成 R17-11。

保留 RC.1。

按照版本治理规则形成 RC.2 或其他合法的新候选版本。

必须具有真实：

- Package version。
- Immutable source commit。
- Build artifact。
- Artifact SHA256。
- Model lock。
- Runtime lock。
- Tuning policy lock。
- Bucket lock。
- Cache manifest。
- Gateway version。
- Known limitations。

集成：

- Radeon EP Performance Manager。
- Qualified Full/Skip policy。
- Offline prewarm。
- Cache verification。
- Production queue。
- Four-tier runtime。
- Deterministic segmentation。
- Structured evidence index。
- Typed document gateway。

## Clean installation

必须在新的隔离应用环境执行真实安装。

验证：

- Dependency installation。
- Environment verification。
- Model identity。
- Startup。
- First document。
- Prewarm。
- Service restart。
- Cached inference。
- Evidence query。
- Graceful shutdown。
- Upgrade。
- Rollback。

不得依赖开发机器绝对路径。

不得手工修改 site-packages 后声称一键安装成功。

## Finance JobBot Consumer

通过不可变 Git commit、版本化 package 或 digest-bound artifact 消费 MinerU。

完成原始完整 Demo：

- 合同。
- 补充协议。
- 发票。
- 同身份冲突发票。
- 财务报表。
- 跨页银行流水。

验证：

- Exact financial values。
- Field identity。
- Currency。
- Unit。
- Valid source document。
- Valid page/block/cell。
- Complete evidence。
- Conflict handling。
- Missing-evidence handling。

不能仅凭 all_located=True 判定消费者通过。

原 FIN01.1 的 60 OCR + 6 XML 名册在对应数据授权生效后重新验核。

## Release engineering

完成：

- Windows CI。
- Linux CPU-only CI。
- Unit tests。
- Integration tests。
- Contract tests。
- Security tests。
- Negative controls。
- SBOM。
- Dependency lock。
- License review。
- Deployment guide。
- Best Practices Guide。
- Rollback。
- Consumer handoff。

---

# F12 — Production Stability & Reliability

在最终候选配置冻结后执行：

- 1h Engineering Gate。
- 8h Continuous Stability Gate。
- 24h Production Stability Gate。

必须持续执行真实负载。

分别记录：

- Actual start time。
- Actual elapsed time。
- Workload count。
- Completed。
- Failed。
- Timeout。
- Queue depth。
- Cache misses。
- Recompiles。
- GPU memory。
- Process memory。
- Worker recovery。
- Resource leak。

故障注入包括：

- Service restart。
- Worker crash。
- Unexpected shape。
- Compile timeout。
- Cache corruption。
- Missing cache。
- Disk budget exhaustion。
- OOM recovery。
- Queue saturation。
- Cancellation。
- Wrong model。
- Stale locator。
- Unauthorized document。
- Cross-document contamination。

不能用空闲服务或多个不连续短实验拼接成 24h PASS。

如果本次过夜窗口不足，诚实报告已完成时长。

候选配置发生重大改变时，必须重新判断既有稳定性证据的适用性。

---

# F13 — Independent Assurance & FIN01.2 Final Closure

完整执行原 M09–M11。

独立验核：

- Platform。
- Dataset。
- Model。
- Runtime。
- Tuning policy。
- Shape policy。
- Cache identity。
- GPU attribution。
- Benchmark denominator。
- Official score recomputation。
- Numerical parity。
- Content Oracle。
- Agent-first evidence。
- Token accounting。
- Queue reliability。
- Installation。
- Consumer integration。
- Stability。

必须继续保持独立批准与执行者分离。

按原 FIN01.2 G00–G17 契约给出最终裁决。

另外按 Profile 分别报告：

- VLM_ENGINE_PHYSICAL_GO。
- VLM_FUNCTIONAL_GO。
- OFFICIAL_QUALITY_ALIGNMENT_GO。
- TUNING_BEST_PRACTICES_ESTABLISHED。
- PRODUCTION_PERFORMANCE_GO。
- AGENT_FIRST_TOOL_QUALIFIED。
- SLM_CONSUMER_VALUE_ESTABLISHED。
- HYBRID_ENGINEERING_RC。
- HYBRID_PROFILE_QUALIFIED_GO。
- FULL_GPU_PROFILE_QUALIFIED_GO。
- FIN001_CONSUMER_GO。
- STABILITY_GO。
- PRODUCTION_QUALIFIED。

新增标签必须与正式治理契约协调。

只有原 Mission 的全部必要门禁真实满足，并完成独立批准后，才允许授予：

FIN012_MINERU_PRODUCTION_QUALIFIED_GO。

不得以任务完成数量代替独立生产资格认证。

---

# 5. Overnight Scheduling Strategy

采用动态任务调度，不采用机械串行任务列表。

## Wave 0 — Mission Control

立即完成：

- F00。
- F01。
- Baseline reconciliation。
- Authorization check。
- Experiment preregistration。
- Disk and GPU preflight。

## Wave 1 — Highest-value GPU Campaign

如果独立 VLM 正式评测已满足全部门禁：

优先启动 F07 Q3c 全量预测。

同时进行不会干扰 GPU 实验的 CPU-only 工程任务。

如果仍然 BLOCKED：

立即执行 F02 Bucket Parity 及 Full/Skip Benchmarking。

## Wave 2 — Best Practices Breakthrough

完成：

- 五个已准入 ONNX 模型的关键配置对照。
- Full/Skip 数值与语义质量。
- Determinism。
- Break-even。
- Cache size。
- Policy decision。

优先覆盖全部五个模型，再扩展动态 Shape 的实验深度。

不允许在单个模型上耗尽全部预算。

完成 F03 中英文最佳实践。

## Wave 3 — Production Optimization

完成：

- F04 Performance Manager。
- Qualified cache prewarm。
- F05 P3/P4/P5。
- U0/U1/U2 策略比较。
- 71 文档解析复验。
- F06 四档位运行时。

## Wave 4 — Agent-first & Consumer

完成：

- F08 Oracle isolation。
- Evidence-native retrieval。
- F09 Layer-1。
- 满足准入条件时执行 Layer-2。
- F11 RC packaging。
- Clean installation。
- FIN-001 consumer integration。

## Wave 5 — Final Qualification

冻结候选。

执行：

- Final quality regressions。
- Stability。
- Independent assurance。
- GitHub delivery。
- Final reports。

F10 上游科研通过有界窗口持续推进。

任何任务在等待授权、网络或依赖时，自动选择下一项合法 READY 任务。

不要因为外部阻塞空耗整个夜间窗口。

---

# 6. Mandatory Deliverables

## Scientific Performance Assets

- FULL_VS_SKIP_EXPERIMENT_PLAN.json
- MINERU_TUNING_MODEL_INVENTORY.json
- MINERU_ACTUAL_SHAPE_DISTRIBUTION.json
- QUALIFIED_SHAPE_BUCKET_MATRIX.json
- FULL_VS_SKIP_RAW_RESULTS.jsonl
- FULL_VS_SKIP_MODEL_SCORECARD.json
- FULL_VS_SKIP_SHAPE_SCORECARD.json
- TUNING_BREAK_EVEN_ANALYSIS.json
- TUNING_POLICY_DECISION.json
- DETERMINISM_ROOT_CAUSE_REPORT.md
- CACHE_FOOTPRINT_REPORT.json
- CACHE_LIFECYCLE_MANIFEST.json

## Developer Assets

- MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_CN.md
- MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_EN.md
- MINERU_TUNING_BEST_PRACTICES.json
- Radeon EP Performance Manager
- prewarm-mineru.ps1
- verify-performance-cache.ps1
- profile-cold-start.ps1
- profile-warm-start.ps1

## Product Evidence

- OMNIDOCBENCH_V16_FULL_REPORT_CN.md
- OMNIDOCBENCH_V16_FULL_REPORT_EN.md
- FOUR_TIER_QUALIFICATION_MATRIX.json
- PRODUCTION_71_DOCUMENT_RESULTS.jsonl
- AGENT_FIRST_ABCD_E_RESULTS.jsonl
- AGENT_FIRST_2B_PRODUCT_VALUE_REPORT.md
- RELEASE_CANDIDATE_MANIFEST.json
- CLEAN_INSTALL_REPORT.json
- FIN001_CONSUMER_QUALIFICATION.json
- STABILITY_REPORT.json
- INDEPENDENT_ASSURANCE_MATRIX.json

## Mission Governance

- FIN012_FINAL_OVERNIGHT_DAG.json
- FIN012_FINAL_EVIDENCE_BASELINE.json
- FIN012_FINAL_GATE_MATRIX.json
- FIN012_FINAL_OVERNIGHT_REPORT_CN.md
- FIN012_FINAL_OVERNIGHT_REPORT_EN.md
- FIN012_FINAL_RESUME.md

未完成交付物必须明确标记真实状态。

不得用只有标题的空文件冒充已完成成果。

复用已有合法工件时，记录真实引用和摘要，避免无意义复制。

---

# 7. Final Morning Report

晨报必须结果优先。

首页分为四张计分表。

## A. Official Quality

| Metric | Official | Actual Windows Radeon | Verdict |
|---|---:|---:|---|
| Overall | | | |
| Text Edit Distance | | | |
| Formula CDM | | | |
| Table TEDS | | | |
| Reading Order | | | |
| Pages evaluated | 1651 | | |

## B. Full vs Skip Best Practices

| Model | Full Compile | Skip Compile | Full Warm | Skip Warm | Break-even | Recommended Strategy |
|---|---:|---:|---:|---:|---:|---|
| OCR Detection | | | | | | |
| OCR Recognition | | | | | | |
| Seal Detection | | | | | | |
| Table Classification | | | | | | |
| Table UNet | | | | | | |
| Layout | | | | | | |
| FormulaNet | | | | | | |
| SLANet | | | | | | |

模型级结果必须关联 Shape 级完整明细，不得用不同 Shape 的不可比均值给出推荐。

另外报告：

- 最佳实际端到端速度。
- P0–P5。
- U0/U1/U2。
- 71 文档完成率。
- 缓存总体积。
- 预热时间。
- 非计划 Shape miss。
- 跨重启复用。
- 最佳实践指南链接。

## C. Agent-first Value

| Metric | Full-context | Evidence-first | Difference |
|---|---:|---:|---:|
| Correct task rate | | | |
| Complete evidence rate | | | |
| Actual input tokens | | | |
| Total tokens | | | |
| Tool calls | | | |
| P95 latency | | | |
| GPU-seconds/correct task | | | |
| Cost/correct task | | | |

明确区分工具级实验与真实 SLM 实验。

## D. Production RC

| Capability | Actual Result | Verdict |
|---|---|---|
| RC version | | |
| Four-tier runtime | | |
| Qualified tuning policy | | |
| Clean installation | | |
| Cache verification | | |
| Queue reliability | | |
| FIN-001 integration | | |
| 1h stability | | |
| 8h stability | | |
| 24h stability | | |
| Independent assurance | | |
| Final FIN01.2 verdict | | |

晨报之后提供：

- G00–G17 Gate Matrix。
- Scientific findings。
- Negative evidence。
- Exact-head evidence index。
- GitHub commit links。
- PR links，若已合法创建。
- CI results。
- Local/remote HEAD。
- Remaining independent approvals。
- Exact resume commands。

---

# 8. Mandatory GitHub & Evidence Discipline

每个重要阶段结束时：

1. 更新 Mission State。
2. 更新任务账本。
3. 保存原始证据。
4. 计算工件 SHA256。
5. 执行适用回归测试。
6. 敏感信息扫描。
7. 小粒度 Git commit。
8. Push。
9. 验证 remote HEAD。
10. 更新恢复文档。

不得提交：

- 模型权重。
- 巨型 MXR 缓存。
- 无再分发授权的原始数据。
- 未授权预测内容。
- 凭据。
- 用户本地身份。
- 不必要的绝对路径。
- 编译缓存。

禁止 force-push。

禁止擅自合并 PR 或正式发布未经批准的生产版本。

网络暂时中断时，保留本地合法提交并进行有界恢复。

---

# 9. Non-negotiable Scientific Principles

No fake PASS.

No ground truth leakage.

No fake GPU attribution.

No unauthorized benchmark execution.

No self-approved independent qualification.

No benchmark cherry-picking.

No denominator shrinking.

No empty-workload stability.

No hidden CPU fallback.

No enqueue-as-completion.

No unverified Shape bucket in production.

No fabricated cache hit.

No assumption that Full Benchmarking is always better.

No assumption that Skip-bench is always sufficient.

No performance optimization at the expense of document correctness.

No partial OmniDocBench score presented as FULL.

No 64x single-document result generalized to all workloads.

No unsupported production-ready claims.

所有性能优化必须以真实业务正确性作为前提。

所有最佳实践必须以真实可复现实验证据作为基础。

---

# 10. Start Final Overnight Mission Now

立即从 F00 和 F01 开始。

继续并完成 FIN01.2 Amendment v1.7 的全部剩余工作。

将 Full Benchmarking vs Skip-benchmarking 作为必须完成的独立科学研究和开发者交付成果。

不要直接对全部 Shape 机械执行 Full Benchmarking。

通过实测确定：

- 哪些模型值得 Full Benchmarking。
- 哪些 Shape 值得 Full Benchmarking。
- 哪些模型使用 Skip-bench 更合理。
- 哪些策略更确定。
- 哪些策略更节省磁盘。
- 哪些策略生命周期成本最低。
- 哪些策略会损害质量。
- 如何构建最优生产配置。

将实验结论真正写入可执行的 Tuning Policy。

在全部必要授权门禁生效后，立即获得完整 OmniDocBench v1.6 成绩和真实 2B SLM Agent-first 收益。

完成稳定、版本化、真实可安装的 MinerU Release Candidate。

最终不是再交付一份新的任务清单，而是尽最大努力完成 FIN01.2 整体目标，并对每一个尚未完成的门禁给出精确证据、阻塞原因和恢复入口。

Measure.

Compare.

Establish causality.

Protect quality.

Select the optimal policy.

Integrate.

Qualify.

Deliver.

真实证据优先于 PASS 数量。

立即开始过夜执行。