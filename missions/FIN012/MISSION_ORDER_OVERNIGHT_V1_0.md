# FIN01.2 Overnight Mission v1.0
## Autonomous Product Value Delivery, Full Quality Qualification & Release Candidate Closure

---

# 0. Mission Order

你现在担任本任务的 Principal AI Infrastructure Engineer、ROCm Software Engineer、Document Intelligence Architect、Scientific Evaluation Engineer 和 Release Engineer。

本任务为长时间自主执行 Mission。

在机器所有者休息期间，持续、高质量地推进 FIN01.2 Continuation Amendment v1.4 的全部剩余任务，并尽最大努力取得三个具有实际产品价值的结果：

## Deliverable A — Official Quality

获得 Windows + AMD Radeon RX 7900 XTX + ROCm 10.2 上可信的全量 OmniDocBench v1.6 评测成绩。

## Deliverable B — Agent-first Business Value

通过真实对照实验，量化 MinerU Agent-first 在保证完整、正确、可定位证据的前提下，能够为约 2B 的小模型节省多少 Token、工具调用成本、运行时间和资源消耗。

## Deliverable C — Reusable Product Asset

形成 Finance JobBot 可以通过版本化依赖直接集成的稳定、可复现、可安装、可回滚的 MinerU Release Candidate。

同时继续完成：

- ROOT-01/02/03/04。
- 完整 ONNX GPU Enablement。
- MIGraphX 上游修复候选。
- FIN01.2 M04–M11。
- 独立质量保障及生产级稳定性验证。

原 FIN01.2 Mission、Continuation Order v1.1、Amendment v1.2、v1.3 和 v1.4 全部继续生效。

本指令增加长时间自主执行、产品交付优先级、实验调度和故障恢复机制。

任何情况下不得降低原有科研标准、生产标准和独立授权要求。

**Scientific research and stable engineering must be delivered separately.**

---

# 1. Resume from Existing Checkpoints

## Primary Repository

https://github.com/AIwork4me/MinerU-ROCm

Branch：

`mission/mineru-windows-gfx1100-rocm102-production-rc`

已知基线：

`55bd29f57d930ca2020fbee3acf81025e8bd8191`

## Consumer Repository

https://github.com/AIwork4me/Inclusive-JobBot

Branch：

`mission/fin012-mineru-production-qualified-integration`

已知基线：

`ca0b5dff0a99915eaa7d72abba8c8645ef172b90`

首先检查真实 GitHub 远端状态。

如果存在更新的合法提交，从最新状态继续。

不得强制回退至上述历史基线。

必须审阅：

- AGENTS.md。
- MISSION_ORDER。
- Continuation Order v1.1。
- Amendment v1.2。
- Amendment v1.3。
- Amendment v1.4。
- MISSION_STATE.json。
- TASK_LEDGER.md。
- BLOCKERS.md。
- ENVIRONMENT_LOCK_V2.json。
- MODEL_LOCK.json。
- OFFICIAL_GENERATION_CONTRACT.json。
- BENCHMARK_READINESS_MATRIX.json。
- GPU_EXECUTION_PLAN.json。
- DATA_USE_AUTHORIZATION.json。
- IJEVAL 执行授权及独立验核契约。

继承已有可靠技术资产，不重复建设已经完成的平台环境。

---

# 2. Frozen Platform & Known Baseline

目标平台：

| Item | Configuration |
|---|---|
| OS | Native Windows |
| GPU | Radeon RX 7900 XTX |
| Architecture | gfx1100 |
| VRAM | 24GB |
| Driver | Adrenalin 26.11.2 |
| Internal Driver | 32.0.32029.2010 |
| ROCm | 10.2.0 |
| ONNX Backend | Windows ML AMDGPU EP |
| VLM Backend | Native HIP |
| MinerU | 4.2.3 |
| VLM | MinerU2.5-Pro-2605-1.2B |
| Quantization | Q8_0 GGUF |
| Production Engine | Official llama.cpp b9892 win-hip prebuilt |
| Development Engine | Source-built b9892 gfx1100 HIP |
| Benchmark | OmniDocBench v1.6 FULL ONLY |

已知成果：

- PLATFORM_REVISION_2 已冻结。
- MB-005 已关闭。
- MB-010 已关闭。
- MB-S01 已关闭。
- ROCm Development SDK 6/6。
- llama.cpp Native HIP 源码构建成功。
- Vision Encoder、LLM、mmproj 学习计算及 KV Cache 已获得 GPU 驻留证据。
- 19.11 MiB CPU Buffer 已归因为输入暂存。
- ONNX GPU Component Admission：5/8。
- VLM 新生成契约功能验收：11/12。
- Negative Controls：5/5。
- Content Oracle：29/29 tests。
- 四密集页面存在上下文容量边界。
- ROOT-03 已完成根因归因及未编译修复候选。
- ROOT-02 已消除部分 Loop Layout 拒绝，仍有 invalid vector subscript。
- ROOT-01 尚待真实输入下最小化复现。

以上均须以实际远端证据和最新状态为准。

不得直接将历史 PASS 继承为当前发布配置的独立资格认证。

---

# 3. Overnight Autonomous Execution Protocol

## 3.1 Execution Budget

读取任务启动时的实际本地时间。

建议默认采用：

- 10 小时自主执行窗口。
- 最后 30 分钟保留用于验核、提交、报告及恢复状态封存。

如果已有更明确的机器使用预算，以已有预算为准。

不要求在规定时间内人为制造全部 PASS。

优先完成能够真实交付产品价值的任务。

如果某个连续实验需要超过本执行窗口，仅在具备有效授权、可靠监督及停止机制时允许按既有运行计划继续，否则安全保存状态。

24h 稳定性测试不得使用缩短实验替代。

## 3.2 Autonomous Task Scheduler

建立：

`OVERNIGHT_TASK_DAG.json`

每个任务必须包含：

- task_id。
- priority。
- dependencies。
- execution_lane。
- required_resources。
- authorization。
- expected_deliverables。
- timeout_policy。
- retry_policy。
- checkpoint_policy。
- current_status。
- actual_progress。
- next_action。

任务状态：

- READY。
- RUNNING。
- PASS。
- PARTIAL。
- FAIL。
- BLOCKED。
- NOT_RUN。
- REVIEW_PENDING。

每次任务完成、失败或阻塞后，自动选择下一项满足依赖及授权条件的最高优先级任务。

不得因为某一任务 BLOCKED 就结束整个 Mission。

## 3.3 GPU Resource Management

当前只有一张 RX 7900 XTX。

必须遵守 GPU Lease。

允许：

- CPU-only 测试。
- 源码审阅。
- 证据生成。
- Benchmark CPU scoring。
- Agent-first 数据集构建。
- RC packaging。
- 文档编写。

与 GPU 任务并行，前提是不会污染正式性能测量。

禁止多个未经协调的 GPU 实验同时占用显卡。

不得强行中断其他 Mission 的进程。

正式性能实验应隔离 CPU、磁盘及内存竞争。

CPU 评测器如显著影响 GPU Benchmark 性能，应暂缓或分开执行，并记录原因。

## 3.4 Long-running Job Supervision

所有长任务必须具有：

- Run ID。
- Worker identity。
- Heartbeat。
- Progress counter。
- Monotonic clock。
- Per-task timeout。
- Per-page timeout。
- Structured failure。
- Atomic checkpoint。
- Resume command。
- Safe cancellation。
- Resource cleanup。

优先复用仓库已有持久化执行器。

必要时实现可从 PowerShell 或独立进程恢复的 Runner。

不得依赖当前聊天上下文维持任务运行。

不得假设 Codex 退出或会话断开后，普通前台子进程仍然存活。

如果执行环境支持持久化后台进程，必须真实验证进程生命周期、退出状态、日志、停止机制及 GPU Lease。

## 3.5 Bounded Exploration

对尚未解决的技术问题：

- 优先尝试有明确证据支持的修复路线。
- 每次实验必须记录假设和结果。
- 不反复执行已经证明无效的实验。
- 无进展时切换至其他独立任务。
- ROOT-01/02/03 每轮探索建议设置 60–90 分钟的有界窗口。
- 若已取得可验证的红转绿突破，可根据剩余预算继续。

不得在一个复杂上游算子问题上消耗整个过夜执行窗口。

## 3.6 Retry Policy

对网络和临时服务错误：

- 有界指数退避。
- 保存下载或预测进度。
- 检查工件身份。
- 优先恢复可信缓存。
- 禁止无限重试。

对确定性模型故障：

- 保存完整失败。
- 不重复执行完全相同的无效配置。
- 进入根因分析或其他任务。

模型输出失败和质量失败必须保留，不得通过选择性重试掩盖首次失败率。

## 3.7 Human Interaction

除非涉及真正不可替代的机器所有者操作、独立评审、访问许可或安全风险，否则不主动等待人类回复。

机器所有者已授权的工具链、驱动安装等历史事项不需要重复询问。

但不得将本次过夜执行指令视为：

- 自动批准数据使用。
- 自动批准 GPU 物理实验。
- 自动批准独立质量资格认证。
- 自动批准 PR 合并。
- 自动批准正式生产发布。

需要独立授权时，生成完整审核包，然后继续所有不受该授权约束的任务。

---

# 4. W00 — Mission Control & Evidence Closure

首先完成 v1.4 A15/A16。

## W00.1 State reconciliation

核查所有状态文件和实际证据。

重点修复：

- A12 已完成但 Readiness Matrix 仍显示 BLOCKED。
- Dataset revision 与 Evaluator revision 混淆。
- 源码构建版本的等价性范围。
- 分割策略已设计但尚未实现。
- Full GPU 与 Hybrid Profile 混淆。
- 独立审核状态未同步。

固定：

Dataset HF revision：

`d386947f7fc3bafdcd756c8485845a2f43a19875`

Official Evaluator commit：

`2b161d010d2e3aff77a0edef359ea3a6411d23cd`

分别保存，不得混用。

## W00.2 Authorization preflight

实际调用现有授权加载器。

检查：

- OmniDocBench v1.6 evaluation purpose。
- Exact artifact digest。
- Effective data-use authorization。
- Independent reviewer。
- GPU execution authorization。
- Independent acceptance thresholds。
- Approved evaluation scope。

若仍返回 DENIED：

标记：

`FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION`

不得执行未经授权的正式数据推理。

立即生成：

`OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md`

明确列出：

- 缺少的授权。
- 需要批准的工件。
- Exact SHA256。
- 评测用途。
- 审核流程。
- 已准备好的运行命令。
- 授权生效后的恢复入口。

同时继续 Synthetic Engineering Lane。

## W00.3 Profiles

建立三个独立 Profile：

### PROFILE-A — Standalone HIP VLM

用于独立 VLM 质量及运行时能力验证。

### PROFILE-B — Explicit Hybrid Production Candidate

AMDGPU EP 已通过的 ONNX 组件 + 明确 CPU 路由 + Native HIP VLM。

用于四档位完整产品集成。

### PROFILE-C — Full GPU Research Candidate

全部必要学习模型 GPU 执行。

用于 ROOT 修复、上游贡献及最终 Full GPU 资格认证。

三个 Profile 的结果不得混用。

---

# 5. W01 — Priority Product Result A: Full OmniDocBench v1.6

本任务唯一通用文档质量 Benchmark：

**OmniDocBench v1.6 FULL。**

不执行 v1.5 或其他通用文档解析 Benchmark。

## W01.1 Final Standalone VLM configuration freeze

优先冻结 PROFILE-A。

使用已经完成资格验证的官方 prebuilt b9892。

复用新版 Generation Contract。

明确冻结：

- Model SHA256。
- mmproj SHA256。
- Engine SHA256。
- Chat Template。
- Block-specific Prompt。
- Layout Detection。
- Image Preprocessing。
- Vision Token Budget。
- Sampling。
- Stop Policy。
- Output Budget。
- OTSL → HTML。
- Formula serialization。
- Special token processing。
- Markdown generation。
- Failure policy。

必须验证正式 Benchmark Adapter 调用的是新版契约。

不得误用之前导致重复生成的单次 Extract-all Prompt。

必须确认评测产物是适用于官方 Evaluator 的最终解析结果，而不是未经处理的内部 OTSL、模型原始响应或诊断日志。

## W01.2 Runner preflight

在独立合成文档上完成：

- Runner 完整执行。
- Prediction manifest。
- Official scorer invocation path。
- Missing output accounting。
- Timeout。
- Resume。
- Artifact integrity。
- Failure preservation。
- Wrong-model negative control。
- Wrong-runtime negative control。
- Cache invalidation。
- Interrupted process recovery。

正式数据尚未获授权时，不得使用正式 Benchmark 页面执行预检。

## W01.3 Full evaluation priority

获得真实有效授权后，立即启动当前满足完整前置门禁的独立 VLM Arm。

即：

Q3c — Standalone Native HIP VLM。

完整名册：

1651/1651 pages。

这一实验不依赖 ROOT-01/02/03 全部修复。

不得因 ONNX 上游故障无条件推迟独立 VLM 全量评测。

随后根据剩余资源继续原 Mission 的正式矩阵：

| Arm | Configuration | Pages |
|---|---|---:|
| Q1 | CPU Reference Basic | 1651 |
| Q2 | Explicit Hybrid Basic | 1651 |
| Q3a | MinerU Standard | 1651 |
| Q3b | MinerU Advanced | 1651 |
| Q3c | Standalone Native HIP VLM | 1651 |
| Q4 | Independent same-model reference | 可获得时全量执行 |

各 Arm 必须分别满足自身的配置、集成、数据及 GPU 准入条件。

只有完全相同的执行路径及预测身份获得证明时，才允许按预注册规则复用同一预测集。

## W01.4 Full prediction execution

所有正式预测重新生成。

每一页必须记录：

- Page ID。
- Input SHA256。
- Output SHA256。
- Dataset identity。
- Model identity。
- Engine identity。
- Platform identity。
- Generation contract digest。
- Attempt ID。
- Finish reason。
- Latency。
- GPU telemetry。
- Failure category。
- Retry count。
- Prediction status。

执行过程中，采用原子化持久写入。

建议每 25 页保存一次进度摘要，但每页预测及 Attempt Ledger 必须独立持久化。

维护：

`FULL_BENCHMARK_PROGRESS.json`

包含：

- allocated。
- attempted。
- first_pass。
- completed。
- empty。
- failed。
- timed_out。
- truncated。
- recovered。
- remaining。

不得删除失败页。

不得人工修改预测。

不得复用旧平台预测。

不得根据正式 Ground Truth 反复调整模型参数。

如果实验中发现配置缺陷：

- 封存当前 Run。
- 记录真实失败。
- 在独立开发集上修复。
- 创建新 Run ID。
- 重新冻结受影响配置。
- 按原 Mission 规则执行正式全量复验。

不得拼接不同配置的预测得到一个虚假的 FULL score。

## W01.5 Official scoring

全量预测封存后执行：

- Official Text Edit Distance。
- Formula CDM。
- Table TEDS。
- Reading Order。
- Overall。
- 官方支持的其他指标及分类结果。

严格遵循官方缺失预测策略。

不得自行改变指标计算公式。

独立复算正式成绩并核查分母。

如果全量预测尚未完成：

只能发布 progress report 或明确标记的 partial diagnostic score。

不得将部分页面成绩作为完整 OmniDocBench v1.6 成绩。

## W01.6 Official comparison

至少比较：

| Reference | Historical Overall |
|---|---:|
| Official Leaderboard | 95.75 |
| Official Model Card | 95.72 |
| Linux W7900 historical | 95.56 |
| Windows gfx1151 historical | 95.46 |
| Historical Local Deployment | 95.30 |
| Current Windows RX 7900 XTX | Actual measured result |

必须复核这些参考的实际模型、数据集、Evaluator、量化及推理引擎可比性。

候选质量目标：

95.25 Overall。

该数值来自此前建议的 95.75 - 0.50 pp 容差，并非已经批准的强制标准。

未获得独立批准时保持 PROPOSED。

即使达到 95.25，也不得直接宣称与 BF16/vLLM 严格精度对齐。

## W01 Deliverables

- OMNIDOCBENCH_V16_FULL_REPORT_CN.md
- OMNIDOCBENCH_V16_FULL_REPORT_EN.md
- FULL_BENCHMARK_PROGRESS.json
- PREDICTION_MANIFEST.json
- PER_PAGE_RESULTS.jsonl
- METRIC_RESULT.json
- OFFICIAL_ALIGNMENT_REPORT.md
- FAILURE_ATLAS.json
- BENCHMARK_REPRODUCTION.md

---

# 6. W02 — Deterministic Long-document Segmentation

完整执行 v1.4 A17。

目标是解决四密集页面容量边界，让 MinerU 可以在实际企业长文档中可靠工作。

## W02.1 Token-budget-aware segmentation

实现确定性分割控制器。

必须根据真实输入计算：

```text
Available Output Budget
= Context Window
- Vision Tokens
- Text Prompt Tokens
- Template Tokens
- Safety Reserve
```

不得用固定页数替代真实 Token Budget。

必须支持：

- Page-level segmentation。
- Block-level segmentation。
- Adaptive split。
- Deterministic merge。
- Reading-order conservation。
- Cross-page table reconciliation。
- Source-bound Locator。
- Duplicate prevention。
- Failure recovery。
- Resume。

跨页表格合并不得依赖未经验核的金额推断。

## W02.2 Development workload

至少覆盖：

- 1-page document。
- 2-page document。
- 4-page dense document。
- 8-page document。
- 16-page document。
- 32-page document。
- 64-page document。

包括：

- 合同。
- 发票。
- 财务报表。
- 银行流水。
- 跨页表格。
- 补充协议。
- 公式。
- 正负金额。

所有数据必须是合成或经过授权的数据。

## W02.3 A/B/C experiment

对比：

A：未分割。

B：固定页数分割。

C：Token-budget-aware segmentation。

评测：

- Page coverage。
- Block coverage。
- Critical field correctness。
- Table cell correctness。
- Reading order。
- Duplicate field rate。
- Missing evidence rate。
- Peak VRAM。
- Tokens。
- End-to-end latency。

必须重新执行原 max_context 失败场景。

如果分割后仍无法完整恢复所有必要证据，保留 FAIL 或 INCOMPLETE_EVIDENCE。

---

# 7. W03 — Four-tier Product Integration

执行 v1.4 A18/A19。

验证 MinerU 4.2.3 的真实产品调用路径：

- Flash。
- Basic。
- Standard。
- Advanced。

实际覆盖：

- CLI。
- Python API。
- Local Service。
- Doclib。
- Typed Document Gateway。

## Mandatory checks

每种实际适用档位检查：

- Document ingestion。
- Model routing。
- Layout detection。
- OCR。
- VLM recognition。
- Table postprocessing。
- Formula postprocessing。
- Markdown。
- Document indexing。
- Search。
- Read。
- Locator。
- Error recovery。

生成明确的：

`MINERU_EXECUTION_MAP_FINAL.json`

逐组件说明：

- Model。
- Backend。
- CPU/GPU。
- Actual execution evidence。
- Fallback policy。
- Quality boundary。
- Performance boundary。

不能使用独立 llama-server 响应冒充 Standard 或 Advanced 完整产品结果。

所有 CPU 路由必须显式披露。

不得发生 silent fallback。

---

# 8. W04 — Priority Product Result B: Agent-first × 2B SLM

这是本次过夜 Mission 最重要的业务价值研究任务之一。

必须回答：

在保证完整、正确、可定位证据的情况下，MinerU Agent-first 是否能够让约 2B 的小模型以更少的 Token、更低的工具调用开销和更低的端到端成本完成专业文档任务？

不能预设结论。

必须用真实实验回答。

## W04.1 Freeze independent task roster

建立至少 300 个独立证据任务。

建议采用：

| Task Family | Slots |
|---|---:|
| Invoice field extraction | 50 |
| Contract clause extraction | 50 |
| Financial statement evidence | 50 |
| Cross-page table evidence | 50 |
| Multi-document reconciliation | 50 |
| Missing/conflicting/adversarial evidence | 50 |
| TOTAL | 300 |

这是建议的开发验核名册。

在正式执行前冻结，若已有独立批准的名册则优先沿用。

每个任务必须包含：

- Task ID。
- Source document identity。
- Required evidence set。
- Critical fields。
- Exact expected values。
- Page/block/cell coordinates。
- Oracle。
- Expected action。
- Acceptable abstention。
- Unsupported conditions。

同一源文档及变体不能跨开发和确认集泄漏。

真实金融数据使用必须获得对应授权。

数据授权未完成时，使用独立合成文档开展可重复研究。

不得将该 300 个证据任务冒充 FIN03 正式财务业务评测。

## W04.2 Four-arm experiment

使用相同文档、相同解析产物、相同任务和相同 SLM。

### Arm A — Full-context Baseline

将完整解析文档提供给模型。

记录实际 Token、上下文溢出及任务完成情况。

不能因超出上下文而静默删除内容。

### Arm B — Search-only

使用 MinerU Doclib Search 获取相关内容。

不允许额外隐藏补充全文。

### Arm C — Search + Locator + Bounded Read

通过 Search 找到候选证据，再执行真实 Locator Read。

记录成功读取及失败读取。

### Arm D — Deterministic Evidence-complete Retrieval

使用确定性 Evidence Coverage Controller。

包括：

- Scoped search。
- Locator validation。
- Required field tracking。
- Missing evidence detection。
- Bounded continuation。
- Cross-page evidence。
- Cross-document isolation。
- Conflict detection。
- Full-document recovery。
- Structured abstention。

不得通过预先注入 Oracle 答案获得优势。

Oracle 只用于验核，不能作为 Agent 的答案来源。

Arm D 不得冒充尚未完成的 Harness² 联合优化。

## W04.3 Two-layer qualification

### Layer 1 — Deterministic Tool Qualification

不使用 SLM。

执行全部 300 个证据任务，验证 A/B/C/D 工具策略。

这是 Agent-first 文档基础设施能力验核。

如果所有四个 Arm 均适用：

300 × 4 = 1,200 个逻辑实验槽位。

不适用项必须提前定义并保留原始分母。

必须记录：

- Required evidence coverage。
- Evidence precision。
- Locator validity。
- Critical field correctness。
- Context length。
- Tool calls。
- Retrieval latency。
- Failure recovery。

### Layer 2 — Real 2B SLM Consumer Qualification

依据 Inclusive-JobBot 已有 Capability Passport、模型准入及 IJEVAL 授权，选择一个已经获准的约 2B 模型。

候选模型：

- MiniCPM5-2B。
- LFM3-1.7B。
- Qwen3.5-2B。

不得为了增加模型数量而降低单模型实验完整性。

优先完成一个模型的四臂配对实验。

在正式模型实验前冻结：

- Exact model weights。
- Model digest。
- Tokenizer digest。
- Runtime。
- Quantization。
- Sampling。
- Context limit。
- Prompt。
- Tool schema。
- Task budget。
- Retry policy。
- Success oracle。

如 300 × 4 的真实模型实验能够在授权及资源窗口内完成，执行全部 1,200 个槽位。

如预计无法完成：

优先执行事先冻结、独立批准的分层子集，建议 60 或 120 个任务，每个任务执行完整四臂。

不得根据已经观察到的模型表现选择容易成功的样本。

剩余槽位保留 NOT_RUN，并持久化可继续执行的名册。

未经相应物理实验授权，不得启动真实 SLM GPU 推理。

只能报告 Layer 1 的工具级成果，不能冒充真实 SLM 收益。

## W04.4 Actual Token Accounting

采用目标 SLM 的真实 Tokenizer。

优先采集实际运行时 Token usage，并与 Tokenizer 复算交叉验证。

统计范围必须包括：

- System prompt。
- User prompt。
- Chat template。
- Tool schema。
- Tool arguments。
- Tool result。
- Search snippets。
- Locator Read。
- Repeated conversation history。
- Recovery requests。
- Model output。
- Retry tokens。

必须区分：

- Unique evidence tokens。
- Total input tokens。
- Total output tokens。
- Cached tokens。
- Uncached tokens。
- Total processed tokens。

不得将字符数当作 Token。

不得只统计最后一次模型调用。

不得忽略重试和恢复消耗。

## W04.5 Product Value Metrics

至少计算：

### Input Token Saving

```text
Input Token Saving %
= (A Input Tokens - D Input Tokens)
  / A Input Tokens × 100
```

### Total Token Saving

```text
Total Token Saving %
= (A Total Tokens - D Total Tokens)
  / A Total Tokens × 100
```

### Complete Evidence Set Rate

```text
Complete Evidence Set Rate
= Tasks with all required evidence
  / All allocated tasks
```

同时报告仅在已完成任务中的证据完整率。

不得通过排除失败任务改善总体指标。

### First-attempt Success Rate

```text
First-attempt Success Rate
= Correct tasks on first attempt
  / All allocated tasks
```

### End-to-end Latency Improvement

```text
Latency Improvement %
= (Baseline Latency - Candidate Latency)
  / Baseline Latency × 100
```

### Tool Call Overhead

分别记录：

- Model calls。
- Search calls。
- Read calls。
- Parse calls。
- Failed calls。
- Retry calls。
- Total calls。
- Tool execution milliseconds。

不得预设 Agent-first 必然减少工具调用次数。

如果 Agent-first 增加工具调用，但大幅减少 Token 和端到端运行时间，应如实体现这个权衡。

### Cost per Correct Task

```text
Cost per Correct Task
= Total campaign execution cost
  / Number of correct completed tasks
```

本地运行至少提供：

- GPU-seconds per correct task。
- CPU-seconds per correct task。
- Process wall-time。
- Token consumption。
- Tool execution time。
- Energy consumption，若能真实测量。
- Electricity cost，若存在明确价格假设。

没有可信功耗、价格或设备折旧依据时，不得虚构人民币或美元成本。

可以分别报告资源成本代理指标。

若正确完成任务数为零，则该成本不可定义，不能填写零。

## W04.6 Paired Statistical Comparison

必须采用同一任务上的配对比较。

分别报告：

- 全量已分配任务结果。
- 四臂共同成功任务的效率对比。
- 各 Arm 失败和拒答情况。
- 平均值。
- Median。
- P95。
- Bootstrap confidence intervals。
- 关键任务族分组结果。

共同成功任务分析仅用于解释效率差异，不能替代全量任务质量比较。

### Hard quality constraints

- Critical field false acceptance：0 observed。
- Cross-document contamination：0 observed。
- Invalid Locator acceptance：0 observed。
- Declared success must include complete required evidence。

同时必须报告正常任务完成率。

不能通过拒绝所有任务获得安全 PASS。

在有限样本中零错误不等于已经证明总体错误率为零。

## W04.7 Suggested research hypotheses

以下为待验证假设，并非必须达到的预设结论：

- Agent-first 有机会显著减少长文档输入 Token。
- 确定性 Evidence Coverage 比 Search-only 更可靠。
- Search + Locator 可能增加工具调用次数。
- 减少上下文可以改善 2B SLM 的任务完成能力。
- Agent-first 在长文档上的收益可能高于短文档。

必须允许实验推翻任何假设。

## W04.8 Executive product comparison

最终必须输出以下表格的真实实测结果：

| Metric | A Full-context | B Search-only | C Search+Read | D Evidence-complete |
|---|---:|---:|---:|---:|
| Allocated tasks | | | | |
| Executed tasks | | | | |
| First-pass correct | | | | |
| Complete evidence rate | | | | |
| Critical field accuracy | | | | |
| Average input tokens | | | | |
| Total tokens/task | | | | |
| Input token saving | | | | |
| Model calls/task | | | | |
| Tool calls/task | | | | |
| P50 latency | | | | |
| P95 latency | | | | |
| GPU-seconds/correct task | | | | |
| Cost/correct task | | | | |

必须用自然语言回答：

1. Agent-first 节省了多少 Token？
2. 是否牺牲了必要证据？
3. 是否提高了任务正确率？
4. 工具调用次数增加还是减少？
5. 端到端成本增加还是减少？
6. 对 2B SLM 有什么实际价值？
7. 哪些任务适合采用 Agent-first？
8. 哪些任务必须回到全文或扩大检索范围？

## W04 Deliverables

- AGENT_FIRST_300_TASK_ROSTER.jsonl
- AGENT_FIRST_ORACLE_LOCK.json
- AGENT_FIRST_ABCD_RESULTS.jsonl
- SLM_CONSUMER_RUN_MANIFEST.json
- TOKEN_ACCOUNTING_REPORT.json
- TOOL_COST_REPORT.json
- PAIRED_STATISTICAL_ANALYSIS.json
- AGENT_FIRST_PRODUCT_VALUE_REPORT_CN.md
- AGENT_FIRST_PRODUCT_VALUE_REPORT_EN.md

---

# 9. W05 — Priority Product Result C: MinerU Release Candidate

构建可供 Finance JobBot 集成的版本化 MinerU 工程资产。

优先使用已经具备真实运行证据的 PROFILE-B。

FULL_GPU_PROFILE 继续独立研发。

不得将 Hybrid Candidate 命名为已经合格的 Full GPU Release。

## W05.1 Release candidate identity

建立正式 RC Manifest。

版本号遵循 MinerU-ROCm 当前版本治理规则。

不要擅自与已有 release tag 冲突。

必须冻结：

- Package version。
- Source commit。
- Artifact digest。
- Model digest。
- Platform identity。
- Runtime identity。
- Driver。
- ONNX routing。
- HIP backend。
- Generation contract。
- Segmentation policy。
- Gateway schema。
- Known limitations。
- Qualification status。

## W05.2 Production API

提供稳定、类型化、可版本管理的接口：

- documents.find。
- documents.parse。
- documents.search。
- documents.read。
- documents.inspect。
- documents.status。

保持与现有 Finance JobBot Gateway 契约兼容。

必须验证：

- Input validation。
- Output schema。
- Error schema。
- Authorization。
- Timeout。
- Cancellation。
- Idempotency。
- Retry。
- Evidence completeness。
- Locator validity。
- Source attribution。

所有证据必须绑定：

- Source document SHA256。
- Parse artifact SHA256。
- Parser version。
- Tier。
- Page。
- Block。
- Bounding box 或 native path。
- Raw value。
- Normalized value。
- Validation status。
- Coverage status。

## W05.3 Versioned consumer dependency

Inclusive-JobBot 通过以下任一种不可变方式消费 MinerU-ROCm：

- Immutable Git commit。
- Versioned package。
- Digest-bound artifact。

禁止复制底层实现，形成第二套不可维护的 MinerU。

完成：

- Dependency pin。
- Installation。
- Local service startup。
- Gateway integration。
- Contract test。
- Actual document parsing。
- Evidence retrieval。
- Error recovery。
- Upgrade。
- Rollback。

## W05.4 Finance JobBot end-to-end scenario

使用合法授权的合成文档，完成一个可展示给企业的端到端 Demo。

建议包含：

- 多页销售合同。
- 补充协议。
- 发票。
- 财务报表或交易明细。
- 至少一项冲突证据。
- 至少一项跨页证据。

实际调用 MinerU：

Find → Parse → Search → Read → Locator → Evidence Validation。

再由 Finance JobBot 的确定性业务工具，在既有契约允许范围内完成计算或证据汇总。

财务计算使用 Decimal 及版本化业务规则。

必须保留完整证据链。

不能宣称一次 Demo 就证明 Finance JobBot 达到了 99% 业务正确率。

## W05.5 Frictionless deployment

提供真实可用的：

- setup-windows.ps1
- check-environment.ps1
- start-service.ps1
- smoke-test.ps1
- run-mineru.ps1
- eval-omnidocbench-v16.ps1
- run-agent-demo.ps1
- collect-diagnostics.ps1
- stop-service.ps1

在新的应用级隔离环境中真实验证：

- 安装。
- 模型身份检查。
- 启动。
- 第一份文档解析。
- Agent-first 查询。
- 正常退出。
- 重启恢复。

不得依赖手工修改 site-packages。

不得在默认启动脚本中自动升级系统驱动。

## W05.6 Release quality

完成：

- Unit tests。
- Integration tests。
- Contract tests。
- Security tests。
- Cache integrity。
- Authorization negative controls。
- Windows CI。
- Linux CPU-only CI。
- Evidence verification。
- Dependency lock。
- License review。
- SBOM。
- README。
- Known issues。
- Rollback documentation。

尚未完成独立质量验收时，仅发布候选工件和 Draft PR，不授予正式生产 GO。

## W05 Deliverables

- RELEASE_CANDIDATE_MANIFEST.json
- RELEASE_NOTES.md
- SBOM.json
- SUPPORTED_PROFILE_MATRIX.md
- API_CONTRACT.md
- DEPLOYMENT_GUIDE.md
- ROLLBACK_GUIDE.md
- FIN012_MINERU_CONSUMER_HANDOFF.md
- FIN001_INTEGRATION_DEMO_REPORT.md

---

# 10. W06 — Parallel Research Track: ROOT-01/02/03/04

继续执行 v1.4 A20。

研究主线不能被放弃，但应采用有界探索，不得无条件阻塞产品交付。

## ROOT-03 — Dynamic Tile

当前补丁尚未完成编译及运行。

必须：

- 核实对应 MIGraphX 源码身份。
- 检查 patch applicability。
- 构建最小可执行候选。
- 验证 runtime dynamic repeats。
- 验证 Loop carried state。
- 验证 zero repeats。
- 验证 invalid negative repeats。
- 验证 integer overflow。
- 验证动态内存分配。
- 执行 t1–t4 及新增边界回归。

并行研究 SLANet 合法等价图转换。

完整证明转换不改变模型语义、表格结构、输出顺序和关键单元格。

未编译执行的候选不得称为上游修复完成。

## ROOT-02 — FormulaNet

继续定位：

`invalid vector subscript`

必须：

- 捕获真实调用栈。
- 定位具体源码。
- 最小复现。
- 检查 Loop carried input。
- 检查 shape/layout。
- 解释为何前一 Reshape 路径消除第一个拒绝后暴露新问题。
- 完成红转绿。
- 复验完整模型。

CPU parity PASS 不等于 GPU qualification PASS。

必须证明全部必要学习节点实际使用 AMDGPU EP。

## ROOT-01 — Layout

使用实际图像预处理生成的真实输入 Tensor。

优先复现：

`0xC0000005`

收集：

- Crash dump。
- Stack trace。
- Input identity。
- EP partition。
- Operator attribution。
- Minimal reproducer。

区分 EP、MIGraphX、ORT、HIP 和模型图的责任边界。

## ROOT-04 — Detection/Seal performance

复验：

- Dynamic shape compilation。
- Shape bucketing。
- Cache identity。
- Persistent compilation cache。
- Session reuse。
- Detection parity。
- Real-document quality。

重点验证此前 OCR Detection 和 Seal Detection 36–63 秒重复编译问题是否已在最终候选配置中消除。

## Upstream contribution policy

形成：

- Minimal reproducible example。
- Regression test。
- Source-level diagnosis。
- Patch candidate。
- Before/After evidence。
- Maintainer-oriented explanation。

如果已经获得正式上游修复资格，可以准备独立 PR。

未经授权不自动合并，不替换签名生产 DLL。

---

# 11. W07 — Final Performance Qualification

基于最终候选 Profile 执行。

必须区分：

- Standalone HIP VLM。
- Explicit Hybrid MinerU。
- Full GPU Candidate。

测量：

- Cold startup。
- Warm startup。
- Model load。
- EP compile。
- Preprocessing。
- Vision encoding。
- Prefill。
- Decode。
- TTFT。
- Pages/s。
- Documents/min。
- End-to-end latency。
- P50/P95/P99。
- Peak VRAM。
- Process RSS。
- GPU utilization。
- Queue depth。
- Timeout rate。

禁止将单个模型速度作为完整 Pipeline 性能。

禁止将缓存命中速度冒充首次解析性能。

必须保留真实失败和等待成本。

如执行了性能优化，进行同输入、同模型、同精度、同配置的 Before/After 对照。

正式预测配置变化时，重新执行受影响的质量评测。

---

# 12. W08 — Production Stability & Fault Recovery

完成原 Mission M08。

优先在最终 Profile 冻结后启动：

- 1h Engineering Gate。
- 8h Stability Gate。
- 24h Production Stability Gate。

必须使用真实持续负载。

如果今晚无法完成 24h：

- 可以在符合授权及资源约束的前提下启动正式连续实验。
- 记录真实开始时间。
- 记录连续运行进度。
- 记录完成任务数量。
- 保存 Heartbeat。
- 保留停止和恢复机制。

只能标记 RUNNING 或 PARTIAL。

不得提前授予 24H_STABILITY_GO。

如果实验被中断，不得将不同时间段累加冒充连续运行。

## Fault injection

至少覆盖：

- Worker crash。
- Service restart。
- Invalid document。
- Malformed PDF。
- Cache corruption。
- Timeout。
- Cancellation。
- Queue saturation。
- OOM recovery。
- Wrong model digest。
- Invalid Locator。
- Unauthorized document。
- Interrupted output。
- Duplicate request。
- Stale state。

故障注入必须使用隔离测试资源。

不得故意破坏真实主机或其他任务。

重点验证：

- Atomic output。
- Idempotent retry。
- Queue backpressure。
- Orphan worker cleanup。
- GPU resource release。
- Crash-safe resume。

---

# 13. W09 — Independent Assurance

严格遵循 IJEVAL。

必须独立验证：

- Dataset identity。
- Model identity。
- Platform identity。
- Runtime identity。
- Benchmark completeness。
- Prediction manifest。
- Missing prediction policy。
- Official metric recomputation。
- Token accounting。
- Evidence Oracle。
- GPU execution。
- Backend routing。
- Authorization。
- Stability telemetry。

至少执行负向控制：

- Wrong GPU。
- Wrong model。
- Wrong driver identity。
- CPU fallback disguised as GPU。
- Deleted failed pages。
- Duplicate successful pages。
- Corrupted predictions。
- Wrong evaluator revision。
- Forged token usage。
- Wrong financial amount。
- Wrong currency。
- Missing critical evidence。
- Cross-document contamination。
- Stale Locator。
- Unapproved dataset。
- False stability duration。

任何独立审核仍未完成的结果保留 REVIEW_PENDING。

不得自行创建虚假的独立审核员或批准记录。

---

# 14. Overnight Scheduling Strategy

任务执行优先级如下。

## Wave 0 — Launch Preparation

- W00。
- State reconciliation。
- Authorization check。
- Profile freeze。
- Runner readiness。
- Persistent checkpoints。

## Wave 1 — First High-value GPU Campaign

如果正式授权及配置前置门禁全部通过：

优先执行 W01 Q3c 的完整 1651 页预测。

同时允许无干扰的 CPU 工作：

- W02 分割策略开发。
- W04 300-task roster。
- Oracle。
- Deterministic A/B/C/D tool evaluation。
- W05 RC packaging。
- ROOT 源码审阅。

如果正式授权仍为 DENIED：

不空等。

立即转入：

- W02。
- W03。
- W04 Layer 1。
- W05。
- W06。

## Wave 2 — Agent-first Physical Experiment

在满足真实 SLM 准入及物理授权条件后：

优先完成一个约 2B 模型的配对 A/B/C/D 实验。

如资源允许，执行完整 300-task roster。

否则使用预先冻结的分层子集，继续保留全量任务的恢复能力。

## Wave 3 — Product Candidate Closure

完成：

- W03。
- W05。
- W07。
- W08。

优先形成版本化、可真实部署的 Hybrid Engineering Candidate。

不得因 Full GPU Research 尚未完成而停止可独立完成的集成工作。

## Wave 4 — Full GPU Research

根据 GPU Lease 和剩余时间继续 ROOT-01/02/03/04。

取得新修复时执行红转绿及独立模型验核。

不要把未经完整验收的研究补丁直接注入已经冻结的产品 RC。

## Wave 5 — Finalization

在自主执行窗口结束之前：

- 停止启动无法安全收口的新实验。
- 保存当前运行进度。
- 封存证据。
- 执行测试。
- 执行敏感数据扫描。
- 更新任务账本。
- 更新独立 Gate Matrix。
- Commit。
- Push。
- 核查 remote HEAD。
- 生成完整 Morning Report。

只有具备合法运行计划、持久化监督及停止机制的长任务，才允许在会话结束后继续运行。

---

# 15. Mandatory Checkpoint Discipline

每个任务结束或发生重要状态变化时：

1. 更新 MISSION_STATE.json。
2. 更新 TASK_LEDGER.md。
3. 更新 BLOCKERS.md。
4. 保存原始证据。
5. 生成工件 SHA256。
6. 执行适用测试。
7. 执行敏感数据扫描。
8. 创建小粒度 Git commit。
9. 在网络可用时 Push。
10. 验证 local/remote HEAD。
11. 更新 OVERNIGHT_RESUME.md。

长时间 Benchmark 中，不要求每页提交 Git，但必须逐页持久化本地预测和 Attempt Ledger。

定期提交进度及可合法再分发的证据摘要。

不得提交：

- 模型权重。
- 无再分发授权的原始 Benchmark 数据。
- 含敏感内容的预测。
- 本地绝对路径。
- 用户身份。
- 凭据。
- 不必要的编译缓存。
- 巨型原始日志。

网络中断时保留本地合法 checkpoint。

不得因 GitHub 暂时不可达而丢弃实验结果。

---

# 16. Final Product Acceptance Matrix

最终必须分别给出以下裁决。

| Product Gate | Acceptance |
|---|---|
| O01 | Final platform and model identity |
| O02 | Standalone VLM generation contract |
| O03 | Full OmniDocBench v1.6 |
| O04 | Official quality comparison |
| O05 | Deterministic document segmentation |
| O06 | Four-tier runtime |
| O07 | Agent-first 300-task tool qualification |
| O08 | Real 2B SLM consumer experiment |
| O09 | Actual Token savings established |
| O10 | Tool overhead established |
| O11 | Cost per correct task established |
| O12 | Versioned Release Candidate |
| O13 | Clean installation and startup |
| O14 | FIN-001 real integration |
| O15 | Performance qualification |
| O16 | 1h/8h/24h stability |
| O17 | Full GPU enablement |
| O18 | Independent assurance |
| O19 | GitHub delivery |

每个 Gate 必须提供：

- Status。
- Exact evidence reference。
- Scope。
- Remaining blockers。
- Independent review status。

不得因为部分实验成功而授予整个产品 Mission GO。

最终产品判决必须区分：

- VLM_EVALUATED。
- AGENT_FIRST_TOOL_QUALIFIED。
- SLM_CONSUMER_VALUE_ESTABLISHED。
- HYBRID_ENGINEERING_RC。
- HYBRID_PROFILE_QUALIFIED。
- FULL_GPU_RESEARCH_CANDIDATE。
- FULL_GPU_PROFILE_QUALIFIED。
- FIN001_CONSUMER_READY。
- PRODUCTION_QUALIFIED。

以上候选标签必须与仓库正式治理体系协调。

---

# 17. Morning Report — Three Product Results First

最终生成：

`FIN012_OVERNIGHT_PRODUCT_DELIVERY_REPORT_CN.md`

英文摘要：

`FIN012_OVERNIGHT_PRODUCT_DELIVERY_REPORT_EN.md`

报告必须采用结果优先的方式。

不要将大量环境安装日志放在报告首页。

## A. Executive Product Scorecard

首页直接回答：

| Product Result | Actual Result | Verdict |
|---|---|---|
| OmniDocBench v1.6 Overall | | |
| Full benchmark coverage | | |
| Agent-first input Token saving | | |
| Agent-first total Token saving | | |
| Evidence completeness | | |
| First-attempt correct rate | | |
| Tool calls/task | | |
| GPU-seconds/correct task | | |
| End-to-end latency | | |
| MinerU RC version | | |
| FIN-001 integration | | |
| 24h stability | | |

未完成项目填写真实状态和已执行进度。

不得填写估算成绩冒充实测结果。

## B. Product Result A — Quality

展示：

- 官方参考。
- 当前实测。
- 全量分母。
- 子指标。
- 差异。
- 失败原因。
- 可比性限制。

## C. Product Result B — Agent-first

展示 A/B/C/D 完整实验结果。

必须用数字说明：

- 节省多少输入 Token。
- 节省多少总 Token。
- 工具调用是否增加。
- 是否保持完整证据。
- 任务正确率变化。
- 端到端性能变化。
- 成本变化。
- 对 2B SLM 的真实价值。

分别报告工具级实验与真实 SLM 实验。

## D. Product Result C — Release Candidate

展示：

- RC identity。
- 支持的四档位。
- GPU/CPU routing。
- API。
- 一键安装命令。
- 一键启动命令。
- Agent-first Demo。
- FIN-001 集成。
- 已知限制。
- 回滚方式。

## E. Scientific Research Progress

展示：

- ROOT-01。
- ROOT-02。
- ROOT-03。
- ROOT-04。
- Source-level root cause。
- Red-to-green tests。
- Full-model qualification。
- Upstream contribution candidates。

区分根因定位和真实修复。

## F. Stability

分别报告：

- 1h。
- 8h。
- 24h。
- Fault recovery。
- Concurrency。
- Workload volume。
- 成功率。
- 实际运行时间。
- 尚未完成的长实验。

## G. GitHub Delivery

两个仓库分别列出：

- Branch。
- Local HEAD。
- Remote HEAD。
- PR URL。
- CI Run。
- Tests。
- Evidence links。
- Release candidate manifest。
- Merge recommendation。

## H. Pending Decisions

仅列出真正需要机器所有者或独立评审员处理的事项。

每项必须说明：

- 为什么无法自动完成。
- 已经尝试的路线。
- 需要的具体批准。
- 批准后的恢复命令。
- 影响的产品成果。

## I. Resume Instructions

提供能够在全新 Codex 会话中恢复的明确指令。

不得依赖当前会话记忆。

---

# 18. Non-negotiable Rules

- No fake PASS.
- No fake GPU evidence.
- No fake benchmark scores.
- No fake Token savings.
- No fake tool-call savings.
- No fabricated financial cost.
- No silent CPU fallback.
- No denominator shrinking.
- No unauthorized dataset use.
- No unauthorized GPU dispatch.
- No GT-informed confirmation tuning.
- No historical predictions as new results.
- No invalid experiment mixing.
- No empty-workload stability PASS.
- No self-approved independent qualification.
- No unauthorized production release.
- No force-push.
- No history rewriting.
- No additional general-purpose OCR benchmarks beyond OmniDocBench v1.6.
- No repeated environment construction without evidence of necessity.

Evidence completeness is a hard constraint.

A smaller context is valuable only when all necessary evidence remains available.

A release candidate is valuable only when another developer can reproduce, install and consume it.

Scientific results must be independently verifiable.

---

# 19. Start Overnight Execution Now

立即继续 FIN01.2。

先完成 W00。

在正式数据授权、GPU 授权、配置冻结和独立评测前置门禁全部满足时，优先启动 1651 页 OmniDocBench v1.6 Native HIP VLM 全量评测。

同时推进 Agent-first 300-task evidence qualification、确定性文档分割、四档位集成和版本化 Release Candidate。

不要因为 ROOT-01/02/03 尚未修复而停止所有产品工程。

不要因为数据授权尚未生效而停止所有合成文档研究和产品集成。

不要因为一个任务失败而结束整个过夜 Mission。

持续选择下一项合法、可执行、具有最高产品价值的任务。

所有问题必须尽可能进行源码级根因分析、修复、红转绿和真实验证。

在执行窗口结束时，以真实证据和可复现资产回答以下三个问题：

1. How accurate is MinerU on Windows Radeon RX 7900 XTX with ROCm 10.2 on the FULL OmniDocBench v1.6 benchmark?

2. How much token consumption, tool overhead and end-to-end cost can MinerU Agent-first save for a 2B-class SLM while preserving complete and correct evidence?

3. Can Finance JobBot consume a stable, versioned, reproducible MinerU release candidate today, and under which qualified profile?

最终交付产品成果，而不仅仅是更多研究日志。

真实证据优先于 PASS 数量。

立即开始执行。