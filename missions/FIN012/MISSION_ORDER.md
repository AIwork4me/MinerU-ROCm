# MISSION FIN01.2 — MinerU Production-Grade Integration, Official Quality Alignment, Agent-first Qualification & Release Closure

## 0. Mission Order

你现在担任本任务的 Principal AI Infrastructure Engineer、ROCm Software Engineer、Document Intelligence Architect、Performance Engineer 和 Release Engineer。

你的任务是在真实物理 AMD Radeon GPU 上，完成 MinerU 的生产级适配、官方质量对齐、Agent-first 能力验核、性能优化和长期运行稳定性验证，最终形成可供 Inclusive-JobBot 可靠复用的版本化文档智能组件。

本任务要求实际执行，不接受仅提供设计方案、测试计划、安装说明、静态源码分析或者未经执行的测试脚本作为最终成果。

必须遵循：

> Optimization may be exploratory. Production execution must be deterministic and controlled. Product quality must be demonstrated by an independent assurance system.

科学研究与稳定工程分离交付。所有技术结论必须由真实、可复现、可追溯的实验支持。

遇到问题时，必须定位根因，尽可能修复，进行红转绿验证，并重新执行受影响的实验。禁止通过缩减测试范围、更换评测分母、静默切换后端或降低验收标准制造 PASS。

---

# 1. Mission Objective

在以下真实物理平台完成任务：

| 项目 | 强制要求 |
|---|---|
| Operating System | Native Windows |
| GPU | AMD Radeon RX 7900 XTX |
| GPU Architecture | gfx1100 / RDNA3 |
| VRAM | 24 GB |
| ROCm | 官方正式发布的 ROCm 10.2.0 |
| ONNX Inference | Windows ML 2.x + AMDGPU Execution Provider |
| VLM Inference | Native ROCm 10.2 HIP |
| Document Engine | MinerU 4.2.3 或经明确审查批准的兼容修订版本 |
| Agent Interface | MinerU Agent-first / Doclib |
| Official Quality Benchmark | OmniDocBench v1.6 FULL ONLY |
| Execution | Local-first，真实 AMD GPU |
| GitHub Owner | AIwork4me |

必须完整实现四个核心目标：

1. MinerU 在目标 Windows Radeon 平台上的完整适配。
2. 通过全量 OmniDocBench v1.6 验证文档解析质量，与可比的官方结果对齐。
3. 完整验核 MinerU Agent-first 接口、证据定位、证据读取和可靠上下文管理能力。
4. 完成生产级性能、长期稳定性、异常恢复、可复现部署与独立资格认证。

不需要执行 OmniDocBench v1.5、其他历史版本或其他通用文档解析 Benchmark。

允许使用小规模开发样例进行调试和根因分析，但所有正式通用质量结论必须来自全量 OmniDocBench v1.6。

不开展独立 PaddleOCR 引擎的适配和对比。MinerU 内部实际依赖的 OCR 模型组件仍必须完整适配和验核。

---

# 2. Repositories and Engineering Ownership

## 2.1 Primary engineering repository

https://github.com/AIwork4me/MinerU-ROCm

负责：

- MinerU 底层适配。
- Native Windows HIP VLM。
- Windows ML AMDGPU EP 集成。
- 模型、算子及运行时修复。
- OmniDocBench v1.6 全量评测。
- Agent-first 通用接口。
- 性能优化。
- 稳定性验证。
- 一键安装与部署。
- Release Candidate。

## 2.2 Consumer repository

https://github.com/AIwork4me/Inclusive-JobBot

负责：

- FIN-001 Finance JobBot 集成。
- Typed Document Gateway。
- 财务证据契约。
- IJEVAL 独立验核。
- FIN01.1 历史问题收口。
- FIN02/FIN03 下游交接。

重点审阅：

- PR #34。
- PR #35，已知基线 HEAD：0d605174c3aa6943250bb7700482693e9e307a3f。
- PR #36，FIN-001 v0.4.0 MinerU Agent-first Edition。
- reports/FIN001/FIN01_1_FINAL_REPORT_CN.md。
- evidence/FIN001/FIN011/。
- src/fin01/document_gateway.py。
- src/fin01/hw_admission_v2.py。
- src/fin01/authorization.py。
- src/fin01/data_loading.py。

## 2.3 Upstream and reusable assets

必须审阅并复用以下项目中经过验证的资产：

- https://github.com/opendatalab/MinerU
- https://github.com/opendatalab/OmniDocBench
- https://github.com/AIwork4me/OmniDocBench-ROCm
- https://github.com/AIwork4me/ultralytics-windows-radeon-ep
- https://github.com/ggml-org/llama.cpp
- https://github.com/ROCm/TheRock
- https://github.com/ROCm/AMDMIGraphX
- Microsoft 官方 Windows ML AMDGPU EP 文档。

对所有实际使用的仓库、模型和评测工具锁定不可变 commit、版本及 SHA256。

不能将 moving main、latest tag 或未经验证的下载地址作为最终可复现配置。

## 2.4 Delivery branches

建议创建：

MinerU-ROCm：

`mission/mineru-windows-gfx1100-rocm102-production-rc`

Inclusive-JobBot：

`mission/fin012-mineru-production-qualified-integration`

先核实仓库真实状态以及是否存在同名任务，避免覆盖其他执行者的工作。

不得修改其他 Mission 的研究分支，不得 force-push，不得重写历史，不得自行合并 PR 或创建正式生产发布。

---

# 3. Historical Evidence — Verify Before Reuse

以下为已知历史参考成果，必须重新核查其模型、版本、评测分母、Evaluator 和原始证据：

| Platform | Configuration | Overall |
|---|---|---:|
| Linux W7900 | MinerU 3.4 Pipeline | 86.48 |
| Windows gfx1151 | MinerU 3.4 Pipeline | 86.59 |
| Linux W7900 | MinerU2.5-Pro VLM / vLLM | 95.56 |
| Windows gfx1151 | MinerU2.5-Pro VLM / llama.cpp HIP | 95.46 |
| Historical upstream anchor | MinerU2.5-Pro VLM | 95.30 |

重点复用 MinerU-ROCm 中已有的：

- llama.cpp Native Windows HIP 适配。
- 既往 b9892 相关配方及其 source pin。
- Vision encoder / mmproj 集成经验。
- 模型下载和哈希锁定。
- OmniDocBench v1.6 全量评测工具。
- 官方 CDM Evaluator 对接。
- Prediction Manifest。
- Evidence Bundle。
- AMD GPU Hardware Matrix。
- 平台适配和可复现文档。

禁止将历史 gfx1151 或 Linux W7900 的预测结果直接用于本次 gfx1100 正式评测。

所有正式预测必须由本次目标物理 GPU 重新生成。

---

# MISSION M00 — Historical Audit & Scientific Preregistration

## M00.1 仓库审计

检查：

- Git working tree。
- Local/remote HEAD。
- Open PR。
- 分支依赖关系。
- CI。
- AGENTS.md。
- 既有运行时和评测代码。
- 历史实验与证据完整性。

## M00.2 历史 FIN01.1 审计

必须核查以下已报告结果：

- ROCm 10.2 runtime sanity：11/11。
- AMDGPU EP ONNX 组件：5/8。
- 实际流水线 GPU 模型：3/8。
- Agent-native 接口：15/15。
- OCR 文档准入：58/60。
- 原生 XML：5/6。
- 合计：63/66。
- OCR Recognition：1.71x 组件级加速。
- 冷解析 P50：167.4s。
- 冷解析 P95：348.5s。
- 两份扫描合同超时。
- doclib 队列积压 137 个任务。
- Agent-first A/B/C 单样本检索缺失。
- VLM HIP：BLOCKED。
- 数据使用授权与证据索引缺失。

区分：

- PHYSICAL_VERIFIED。
- SOFTWARE_VERIFIED。
- HISTORICAL_REFERENCE。
- AUTHOR_REPORTED。
- UNVERIFIED。
- BLOCKED。
- NOT_RUN。

## M00.3 冻结实验设计

在正式评测前生成：

- MISSION_ORDER.md
- MISSION_STATE.json
- TASK_LEDGER.md
- BLOCKERS.md
- EXPERIMENT_PREREGISTRATION.md
- ACCEPTANCE_CRITERIA.json
- BENCHMARK_ROSTER.json
- MODEL_LOCK.json
- ENVIRONMENT_LOCK.json
- EVIDENCE_CONTRACT.json
- GPU_EXECUTION_PLAN.json
- DATA_USE_AUTHORIZATION.json

固定评测对象、模型身份、输入数据、分母、评测方法、阈值、实验变量和停止条件。

不得在看到正式评测结果之后调整验收标准。

需要独立评审批准的阈值必须标记为 PROPOSED，不能自行批准。

---

# MISSION M01 — Windows ROCm 10.2 Physical Platform Closure

## M01.1 官方平台预检

必须确认：

- Windows Edition / Build。
- GPU PCI Vendor ID / Device ID。
- gfx1100。
- DXGI Adapter LUID。
- HIP Device Identity。
- GPU VRAM。
- Adrenalin Driver Version。
- ROCm Core SDK Version。
- HIP Runtime Version。
- Windows ML Package Version。
- AMDGPU EP Version。
- MIGraphX Version。
- ONNX Runtime Version。
- PyTorch Version。
- Visual Studio C++ Build Tools。
- CMake / Ninja / Clang。

重点处理 FIN01.1 的：

- B-005：C++ 工具链缺失。
- B-010：官方驱动要求未满足。

从官方发布页面核实 ROCm 10.2 实际支持的驱动、Windows 版本及安装方式。

不得把之前的历史驱动版本或未经核验的版本号视为当前官方要求。

如需更新驱动、安装系统级工具链、重启或修改系统环境，必须遵守机器所有者授权。

未经授权不得执行破坏性系统修改。

## M01.2 ROCm 物理能力复验

至少完成：

- FP32 GEMM。
- FP16 GEMM。
- BF16 GEMM。
- Conv2D。
- SDPA。
- GPU memory allocation。
- HIP kernel execution。
- CPU 数值参考。
- 重复运行。
- Sustained GPU execution。
- Runtime DLL mapping。

记录实际加载的 ROCm/HIP DLL 路径与 SHA256。

必须证明真实 GPU 执行。

禁止仅凭 torch.cuda.is_available()、设备枚举或 DLL 文件存在判定 GPU PASS。

## M01.3 AMDGPU EP 验核

分别测试：

1. Windows ML Catalog。
2. Direct Registration。
3. DXGI LUID 与 EP Device Identity 一致性。
4. 模型实际节点归属。
5. CPU/GPU 数值一致性。
6. 多会话行为。
7. 重复启动和退出。
8. 错误设备选择负向测试。

Catalog 不可用但 Direct Registration 通过时，必须分别报告。

AMDGPU EP 成功不得被等同于 ROCm 10.2 HIP 成功。

---

# MISSION M02 — Complete MinerU ONNX GPU Enablement

## M02.1 源码级执行图

基于当前 MinerU 实际源码，完整追踪：

Document Input → Preprocessing → Layout → OCR Detection → OCR Recognition → Table Classification → Table Structure Recognition → Formula Recognition → Seal Detection → Postprocessing → Parsed Document。

列出所有学习模型、模型权重、调用位置、实际输入形状、数据类型、算子依赖和后端。

已知八个组件：

| Component | Historical GPU Status |
|---|---|
| OCR Recognition | PASS |
| OCR Detection | Fixed-shape PASS |
| Seal Detection | Fixed-shape PASS |
| Table Classification | PASS |
| Table UNet | PASS |
| Layout | BLOCKED |
| Formula Recognition | BLOCKED |
| SLANet | BLOCKED |

必须检查是否存在新增或遗漏组件。

不得人为将最终分母固定为八个，以掩盖实际流水线中的其他模型。

## M02.2 根因分析

重点解决：

### ROOT-01 — Layout native access violation

定位：

- 0xC0000005。
- ONNX Runtime EP 分区。
- MIGraphX 编译或执行阶段。
- Tensor lifetime。
- Memory allocation。
- Stream synchronization。
- 输入形状及布局。

生成最小可复现模型或脚本。

### ROOT-02 — FormulaNet layout rejection

定位：

`Shapes are not in standard layout`

分析 Loop、子图、transpose、stride、non-contiguous tensor 以及 MIGraphX layout propagation。

### ROOT-03 — SLANet dynamic Tile

定位：

`PARSE_TILE: dynamic shape is not supported`

分析动态 shape 推导、Tile repeats 依赖、控制流和编译期约束。

### ROOT-04 — Dynamic-shape compilation pathology

解决 OCR Detection 和 Seal Detection 每种输入形状重复编译 36–63 秒的问题。

研究：

- Shape bucketing。
- 合法且数值等价的 padding。
- Dynamic shape support。
- Compilation cache。
- Compiled artifact reuse。
- Session pooling。
- Persistent runtime。

不得通过降低图像分辨率、遗漏检测框或修改模型语义来换取速度。

对于模型图改写，必须提供独立数值和任务级等价性验证。

## M02.3 红转绿验核

每个修复必须具有：

1. 原始失败复现。
2. 最小复现。
3. 源码根因。
4. 修复代码。
5. 修复前 FAIL。
6. 修复后 PASS。
7. 数值一致性。
8. 完整模型复验。
9. 真实文档复验。
10. 回归测试。

能形成上游贡献的问题，准备独立的 GitHub Issue 或 PR 候选材料。

目标：

所有实际需要的 ONNX 学习模型在 AMDGPU EP 上通过独立组件测试和真实流水线测试。

如果受上游能力限制无法完成，保留明确 BLOCKED，并提供可复现证据。

CPU 兼容路径可以作为明确标注的独立配置保留，但不能获得 FULL_GPU_GO。

---

# MISSION M03 — MinerU VLM Native ROCm 10.2 HIP Enablement

## M03.1 确认当前模型身份

依据 MinerU 4.2.3 官方源码和模型配置，确认：

- 当前推荐 VLM。
- Vision encoder。
- Multimodal projector。
- Language model。
- Tokenizer。
- Model conversion。
- GGUF 权重。
- Quantization。
- Context length。
- Vision resolution。
- 输出格式。

不得假设 MinerU 4.2.3 与历史 MinerU2.5-Pro 配置完全相同。

必须记录官方模型身份与实际运行模型身份。

## M03.2 复用已有 Windows HIP 实现

以 MinerU-ROCm 历史 Windows gfx1151 实现为技术起点，分析迁移到：

Windows + gfx1100 + ROCm 10.2 + 24GB VRAM。

优先使用经验证的 llama.cpp Native HIP 路线。

完成：

- HIP backend build。
- gfx1100 target。
- ROCm library linking。
- Vision encoder GPU placement。
- mmproj GPU placement。
- LLM layer placement。
- KV cache。
- Context memory。
- Multimodal input。
- Native service/API。

## M03.3 GPU Residency 验证

证明所有要求在 GPU 上执行的学习模型阶段均实际使用目标 GPU。

至少记录：

- Loaded HIP DLLs。
- Selected device。
- GPU layer placement。
- Vision encoder placement。
- mmproj placement。
- KV cache placement。
- GPU kernel activity。
- Peak VRAM。
- CPU usage。
- Model offload。
- Runtime logs。

禁止：

- Vulkan 替代 HIP。
- DirectML 替代 HIP。
- 远程推理。
- 静默 CPU model offload。
- 使用 mock output。
- 将文本预处理 CPU 活动误判为模型回退。

## M03.4 VLM 功能验核

完成：

- 普通文本。
- 中文文档。
- 英文文档。
- 复杂表格。
- 公式。
- 多栏布局。
- 扫描文档。
- 低质量图片。
- 高分辨率文档。
- 多页文档。
- 长输出。
- 最大可支持上下文。
- 重复执行。

记录模型实际支持边界。

必须在 M03 通过后才可进入正式 VLM 全量质量评测。

---

# MISSION M04 — Complete MinerU Pipeline Integration

集成实际 MinerU 源码支持的全部目标质量档位。

逐一验证：

- Flash。
- Basic。
- Standard。
- Advanced。

上述档位名称、实际含义及调用关系必须以当前版本源码为准。

不允许自行虚构上游接口或档位能力。

形成：

`MINERU_EXECUTION_MAP.json`

每个档位必须明确：

- 实际调用的模型。
- 实际运行后端。
- 文档类型。
- 输入输出契约。
- CPU/GPU routing。
- Cache behavior。
- Timeout。
- Retry。
- Recovery。
- Unsupported scenarios。

必须支持：

- Local CLI。
- Local Python API。
- Local MinerU Service。
- Doclib。
- Agent-native Tool Gateway。

将 FIN01.1 中位于 .runtime 或 site-packages 的临时 routing hook 转化为正式受版本管理、可测试、可安装、可回滚的工程实现。

不得继续依赖未提交、不可复现的本地临时修改。

---

# MISSION M05 — FULL OmniDocBench v1.6 Official Quality Alignment

这是本次任务最重要的正式质量验收。

## M05.1 官方基准对齐

仅执行 OmniDocBench v1.6。

必须核查：

- 官方数据集来源。
- Dataset Revision。
- Ground Truth SHA256。
- 完整页面名册。
- 官方 Evaluation Commit。
- CDM Evaluator。
- Metric Definition。
- Normalization。
- Missing Prediction Policy。
- Official Model Reference。

历史 v1.6 名册为 1,651 页。必须通过官方数据和固定 revision 核实实际数量。

如果实际数量不同，必须明确解释原因并冻结正确名册，不得任意选择分母。

## M05.2 正式实验矩阵

至少完成：

| Arm | Backend | Scope |
|---|---|---|
| Q0 | 官方参考结果 | 同版本、同模型、可比性审计 |
| Q1 | CPU Reference Pipeline | 全量 v1.6 |
| Q2 | Windows AMDGPU EP Pipeline | 全量 v1.6 |
| Q3 | Windows ROCm 10.2 HIP VLM | 全量 v1.6 |
| Q4 | Same-model independent reference | 用于精度归因；可获得时执行 |

对于 Standard 和 Advanced：

如果实际对应不同模型、不同解析策略或产生不同预测结果，则分别进行全量评测。

如果只是别名或完全相同的执行路径，必须由源码和配置身份证明后才允许复用相同的预测结果。

Flash 和原生 XML 路径单独进行适用性与功能验核；不能将不适用的路径混入官方 OCR 精度对比。

对于无法获得完全相同模型和推理引擎的官方对照，必须明确报告：

- Official headline comparison。
- Same-model alignment。
- Same-engine numerical parity。
- Cross-engine quality comparison。

四者不能互相替代。

## M05.3 全量重新生成

所有正式 Arm 必须重新生成目标实验的全部预测。

要求：

- 每页唯一 ID。
- 原始输入 SHA256。
- Prediction SHA256。
- Model identity。
- Runtime identity。
- Backend identity。
- Per-page latency。
- Failure status。
- Retry count。
- Peak VRAM。
- Prediction manifest。

禁止：

- 复用历史预测作为本次新实验结果。
- 删除失败页面。
- 人工修改预测。
- 只评估成功页面。
- 使用 subset score 宣称 full score。
- 使用 Ground Truth 优化正式预测。
- 在正式确认集上反复调参。

允许精确身份绑定的断点续跑。

失败与重试必须保留原始记录；重试恢复后的结果与首次成功率分别报告。

## M05.4 官方指标

完整计算官方 v1.6 Evaluator 所支持的全部正式指标，包括：

- Overall。
- Text Edit Distance。
- Formula CDM。
- Table TEDS。
- Reading Order Edit Distance。
- 其他官方规定的子指标。
- Document-category breakdown。
- Language breakdown。
- Failure breakdown。

严格遵循官方指标方向、归一化方法及聚合公式。

不得自行发明 Overall 公式。

## M05.5 官方质量对齐门禁

建议预注册目标：

- 完整名册执行覆盖率 100%。
- 所有缺失、空白、失败预测按官方规则计入。
- 与严格可比官方参考的 Overall 差值不低于 -0.5 个百分点。
- 关键子指标不出现未经解释的显著退化。
- AMDGPU EP 与相同模型 CPU Reference 的差异通过预注册容差验核。

上述数值为建议验收阈值，需要独立评审在正式确认实验之前批准。

如果同版本官方成绩无法获得，不得引用其他版本成绩宣布 OFFICIAL_PRECISION_ALIGNED。

如果采用量化 VLM，而官方使用 BF16/FP16，必须对量化差异进行独立归因。

## M05.6 差异根因分析

针对明显低于参考结果的页面开展：

- 输入预处理差异。
- 图像分辨率差异。
- Prompt 差异。
- Decoding 参数差异。
- Quantization。
- Vision encoder。
- Tokenizer。
- HIP kernel 数值误差。
- 表格序列化。
- Formula CDM。
- Evaluator 版本。
- 缺失预测。
- 阅读顺序。

必须区分：

- 模型原生能力不足。
- AMD 后端计算差异。
- 量化差异。
- 推理引擎差异。
- 输出后处理问题。
- Evaluator 问题。

修复后，最终发布配置必须重新执行完整评测。

## M05 Deliverables

- OMNIDOCBENCH_V16_FULL_REPORT_CN.md
- OMNIDOCBENCH_V16_FULL_REPORT_EN.md
- OFFICIAL_ALIGNMENT_REPORT.md
- PER_PAGE_RESULTS.jsonl
- METRIC_RESULT.json
- PREDICTION_MANIFEST.json
- DATASET_IDENTITY.json
- FAILURE_ATLAS.json
- QUALITY_REGRESSION_REPORT.md
- REPRODUCTION_COMMANDS.md

正式报告必须提供：

历史成绩、本次目标平台成绩、官方可比参考、差值、子指标、失败分母、硬件身份及可比性限制。

---

# MISSION M06 — Agent-first Capability & Evidence Qualification

本 Mission 不仅测试 API 是否能够调用成功，更需要证明它能够可靠地向 2B SLM 提供完成岗位任务所需的完整、正确、可定位证据。

## M06.1 Agent-native Capability Atlas

对当前 MinerU 源码支持的真实能力进行完整盘点。

至少覆盖：

- Document registration。
- Document discovery。
- Find。
- Parse。
- Search。
- Read。
- Locator。
- Page retrieval。
- Block retrieval。
- Bounded continuation。
- Pagination。
- Cross-page evidence。
- Cache identity。
- Cache invalidation。
- Quality tier selection。
- Status。
- Structured error。
- Cancellation / recovery。

区分：

- 原生 MinerU 能力。
- Gateway 封装能力。
- 本项目新增能力。
- 当前不支持能力。

## M06.2 Typed Document Gateway

完善 Finance JobBot 所需文档工具：

- finance.documents.find
- finance.documents.parse
- finance.documents.search
- finance.documents.read
- finance.documents.inspect
- finance.documents.status

工具命名可以根据现有正式契约调整。

所有 Evidence 至少绑定：

- Source document hash。
- Parse artifact hash。
- Parser version。
- Quality tier。
- Page。
- Block / bounding box。
- Raw value。
- Normalized value。
- Locator。
- Coverage status。

## M06.3 证据级可靠性测试

建立冻结的独立测试集，建议不少于 300 个证据检索任务，包含正常任务、困难任务、异常任务和负向测试。

覆盖：

- 合同金额。
- 发票金额。
- 税额。
- 税率。
- 表格单元格。
- 跨页表格。
- 付款期限。
- 补充协议。
- 条款覆盖与反转。
- 多处相同金额。
- 正负金额。
- 币种。
- 小数精度。
- 同名实体。
- 多文档关联。
- 无证据问题。
- 无效 Locator。
- 过期 Locator。
- 缓存污染。
- 跨文档证据污染。
- 文档内 Prompt Injection。
- 错误文档选择。
- 截断和续读。

采用符合许可及用途授权的数据和独立合成文档。

该专项是 Agent-first 能力验核，不引入额外通用 OCR Benchmark，也不替代 FIN03 的正式财务业务评测。

## M06.4 A/B/C/D 对照实验

在相同文档、相同解析产物和冻结证据要求下比较：

- Arm A：Full parsed document context。
- Arm B：Search-only。
- Arm C：Search + Locator + Bounded Read。
- Arm D：Deterministic evidence-complete retrieval policy。

Arm D 使用明确、版本化、可审计的证据覆盖和恢复策略。

不在本 Mission 中冒充 FIN06 的 Harness² 联合优化成果。

测试：

1. Evidence Recall。
2. Evidence Precision。
3. Locator Accuracy。
4. Critical Field Accuracy。
5. Complete Evidence Set Rate。
6. Cross-document Contamination Rate。
7. Context Characters。
8. Actual Token Count。
9. Tool Calls。
10. Retrieval Latency。
11. P50/P95。
12. Recovery Rate。

实际 Token 数必须采用固定目标 SLM Tokenizer，不允许将字符数直接当作 Token 数。

必须修复 FIN01.1 中搜索没有显式绑定目标文档、Locator 读取未成功时使用截断字符串回退等实验可信度问题。

搜索范围、返回结果文档身份、原始证据和后续读取必须完整绑定。

## M06.5 证据覆盖控制

实现并验核确定性 Evidence Coverage Controller：

- 明确任务所需证据。
- 记录已覆盖证据。
- 检测缺失证据。
- 检查跨页和补充条款。
- 必要时扩大搜索范围。
- 必要时继续 Locator 读取。
- 必要时切换至完整文档覆盖。
- 无法证明覆盖时返回结构化 INCOMPLETE_EVIDENCE。

硬约束：

不得以减少上下文为理由遗漏关键证据。

建议验收目标：

- 已声明成功任务的必需证据覆盖率：100%。
- 关键字段错误接受：0。
- 跨文档证据污染：0。
- 错误 Locator 被接受：0。
- 未授权访问：0。
- 所有分母中的拒答、未完成和失败如实计入。

不得通过无条件拒绝所有任务满足安全指标。必须另外评估正常任务覆盖率和完成率。

## M06.6 2B SLM Consumer Validation

在独立授权允许的条件下，选择已经完成相应准入的 2B-class SLM 进行真实 Agent 工具调用测试。

候选包括：

- MiniCPM5-2B。
- LFM3-1.7B。
- Qwen3.5-2B。

选择模型必须依据现有 Capability Passport 与 IJEVAL 授权。

固定模型、Tokenizer、Runtime、Sampling、工具契约和任务预算。

比较：

- Full-context Agent。
- Search-only Agent。
- Evidence-aware Agent。

必须真实记录：

- Task completion。
- 正确证据使用。
- 工具调用成功率。
- 输入 Token。
- 输出 Token。
- 调用次数。
- 交互轮数。
- Latency。
- Error recovery。

如未获得 SLM GPU 实验授权，只能完成确定性接口和检索实验，并将 SLM Consumer Qualification 标为 BLOCKED。

不得模拟模型结果作为真实实验。

---

# MISSION M07 — Performance Engineering & Optimization

## M07.1 Performance Profiling

区分：

- Cold start。
- Warm start。
- Model loading。
- EP compilation。
- Preprocessing。
- GPU inference。
- VLM Prefill。
- VLM Decode。
- Postprocessing。
- Document serialization。
- Doclib indexing。
- Search。
- Locator read。
- Queue waiting。

测量：

- P50/P95/P99。
- Pages/s。
- Documents/min。
- TTFT。
- Decode tok/s。
- GPU utilization。
- CPU utilization。
- Peak VRAM。
- Process RSS。
- Compilation count。
- Cache hit rate。
- Queue depth。
- Timeout rate。

## M07.2 根因级性能优化

重点解决：

- 动态输入重复编译。
- 多模型反复加载。
- 不必要的 CPU/GPU tensor copy。
- GPU kernel launch overhead。
- 多会话冲突。
- Doclib 队列积压。
- 缓存失效。
- GPU memory fragmentation。
- VLM context memory。
- Long-document processing。

每项优化必须采用相同任务负载进行 Before/After 实验。

分别报告：

- Component-level speedup。
- End-to-end speedup。
- Throughput improvement。
- Latency improvement。
- VRAM improvement。
- Quality impact。

不得将 OCR Recognition 的 1.71x 加速宣传为完整 MinerU Pipeline 加速。

## M07.3 推荐工程性能目标

在 M00 冻结代表性工作负载和 SLA。

建议：

- 热启动 Basic 单页 P95：不超过 5 秒。
- 已定义的典型四页合同 Basic P95：不超过 15 秒。
- 已缓存文档 Search/Read P95：不超过 500ms。
- 已知重复编译问题得到消除或明确限制。
- 无无限等待的 GPU 调用。
- 所有请求均具有明确超时和终止行为。
- 不发生 VRAM OOM 导致的服务永久不可用。

上述是建议目标，并非已验证的性能承诺。

必须按照文档类型、页数、图像分辨率和质量档位分别报告，不能用简单文本页面代表复杂扫描合同。

未达到目标时继续定位和优化；无法达到则明确报告性能边界。

任何改变预测质量的性能优化都必须重新进入 M05 质量门禁。

---

# MISSION M08 — Production Stability, Stress & Recovery

## M08.1 Continuous Soak

完成真实连续运行：

- 1h Engineering Gate。
- 8h Stability Qualification。
- 24h Production Stability Qualification。

8h 与 24h 必须是完整连续运行的实际实验。

不能将多次短时运行累加为 24h Soak PASS。

预注册：

- Workload mix。
- Request arrival rate。
- Document category。
- Page count。
- Model/tier mix。
- Concurrency。
- Cache profile。
- Max request budget。
- Monitoring interval。
- Stop condition。

同时记录有效工作量，禁止仅保持服务空闲来宣称稳定性通过。

## M08.2 Concurrent Stress

至少测试：

- Concurrency 1。
- Concurrency 2。
- Concurrency 4。
- Concurrency 8。

根据 RX 7900 XTX 24GB 的实际资源和服务架构，确定安全并发上限。

超过安全容量时必须提供 backpressure、排队或结构化拒绝，而不能无限堆积任务。

## M08.3 Fault Injection

至少覆盖：

- Invalid document。
- Corrupted PDF。
- Truncated image。
- Oversized image。
- Unsupported format。
- Password-protected PDF。
- Invalid locator。
- Cache corruption。
- Worker crash。
- Service restart。
- Client disconnect。
- Request timeout。
- Queue saturation。
- Out-of-memory。
- Disk full。
- Missing model。
- Wrong model hash。
- Backend unavailable。
- GPU context failure。
- Process cancellation。
- Partial output。
- Duplicate request。
- Stale request。
- Interrupted benchmark。

在受控隔离环境中执行，不得损坏主机或其他任务数据。

## M08.4 Recovery

验证：

- Bounded retry。
- Idempotency。
- Atomic output commit。
- Durable request state。
- Crash-safe resume。
- Orphan worker cleanup。
- Queue cleanup。
- GPU resource release。
- Service restart。
- Cache consistency。
- No duplicate effects。

重点修复之前 FIN01.1 出现的 137 项队列积压、GPU 调用卡死、进程无法正常终止等现象。

## M08.5 Stability Gate

建议验收要求：

- 24h 内非预期服务崩溃：0。
- Silent backend fallback：0。
- 数据或证据污染：0。
- 不可恢复的死锁：0。
- 无失控队列增长。
- 无持续性内存泄漏趋势。
- 有效任务完成率至少 99.9%，需同时报告样本量与置信区间。
- 故障恢复与正常服务性能均符合冻结 SLA。

99.9% 为运行可靠性目标，不代表 OCR 或财务业务准确率。

---

# MISSION M09 — Independent Assurance & Evidence Trust

必须使用 IJEVAL 的独立验核思想、授权链和已有可复用组件。

研究执行者不能自行承担独立发布批准角色。

## M09.1 修复 FIN01.1 已知可信度缺陷

至少处理：

1. B07 直接读取数据，可能绕过授权加载器。
2. 数据使用授权未完成。
3. XBRL Tuple 可能被错误判定为重复 Fact。
4. Evidence Index 不完整。
5. B08 检索未绑定文档范围。
6. B07 的 PASS 判定仅证明非空输出。
7. Resume 仅通过文件路径识别已有 PASS。
8. 缺少 FIN01 专项 CI。

对于 XBRL：

使用 Arelle 或其他独立规范验证路径，结合财政部正式 Taxonomy/XSD 进行交叉验证。

保留历史判决，发布新的更正或补充证据。

未经独立验证不得将合法 Tuple 归因为官方样例缺陷。

## M09.2 Independent Evaluation

必须独立完成：

- Benchmark roster conservation。
- Dataset hash verification。
- Prediction hash verification。
- Evaluator identity。
- Official metric recomputation。
- Missing output accounting。
- GPU identity verification。
- Backend execution verification。
- Independent numeric oracle。
- Evidence recall oracle。
- Cache identity verification。
- Failure ledger verification。
- Stability telemetry verification。

## M09.3 Negative Controls

故意构造：

- CPU fallback 被标记为 GPU。
- 错误 GPU。
- 错误模型。
- 错误 ROCm 版本。
- 篡改预测。
- 篡改指标。
- 删除失败样本。
- 重复成功样本。
- 伪造完整分母。
- 无效授权。
- 过期缓存。
- 错误 Locator。
- 历史结果冒充新结果。
- 中断后错误复用 PASS。
- 跨文档证据污染。

要求所有预注册的关键负向控制均被检测和拒绝。

## M09.4 Evidence Closure

建立完整：

`FINAL_EVIDENCE_INDEX.json`

包括 M00–M11 全部关键产物。

每个证据记录：

- Artifact path。
- SHA256。
- File size。
- Producer commit。
- Execution run ID。
- Hardware identity。
- Runtime identity。
- Source inputs。
- Verification status。
- Independent reviewer status。

Evidence Index 必须在全部实验结束后生成并复验。

禁止将尚未纳入索引的 B05–B08 类证据宣称为已完整封存。

## M09.5 Qualification

独立评审未完成时，最终结论必须保留 REVIEW_PENDING。

通过 CPU CI 不代表通过真实 GPU 资格认证。

通过真实 GPU 不代表通过官方质量对齐。

通过官方质量对齐不代表通过 Agent-first 业务可靠性或生产稳定性。

---

# MISSION M10 — Frictionless Developer Experience & Release Candidate

最终成果必须具备高品质开源项目的开发者体验。

## M10.1 One-command Experience

提供实际有效的一键命令或脚本，实现：

- Environment preflight。
- Dependency setup。
- Model download。
- Model hash verification。
- GPU qualification。
- Service start。
- CLI parse。
- Agent-first demo。
- OmniDocBench v1.6 evaluation。
- Health check。
- Diagnostics collection。

例如：

- setup-windows.ps1
- check-environment.ps1
- run-mineru.ps1
- start-service.ps1
- smoke-test.ps1
- eval-omnidocbench-v16.ps1
- run-agent-demo.ps1
- collect-diagnostics.ps1

名称遵循项目已有约定。

脚本必须真正可用，不能是只包含 TODO 的 stub。

## M10.2 Clean Installation

在新的应用级隔离环境中验证完整安装、模型下载、启动和首次解析。

不得依赖开发者预先修改 site-packages、手工复制 DLL 或配置未记录的环境变量。

不得破坏现有任务使用的运行环境。

如未获得第二台物理主机，不得声称完成跨机器物理验收。

## M10.3 Documentation

优化 MinerU-ROCm README：

1. What is MinerU-ROCm。
2. Supported Hardware。
3. Supported Windows/ROCm/EP Versions。
4. Quick Start。
5. Full Pipeline。
6. VLM Native HIP。
7. Agent-first Example。
8. OmniDocBench v1.6 Results。
9. Performance。
10. Production Stability。
11. Known Limitations。
12. Reproducibility。
13. Troubleshooting。
14. Upstream Contributions。
15. License。

明确已验证配置与未验证配置。

不能通过漂亮的 Badge 替代真实证据。

## M10.4 Release Candidate

生成：

- RELEASE_CANDIDATE_MANIFEST.json
- SBOM。
- Dependency Lock。
- Model Lock。
- Hardware Compatibility Matrix。
- Known Issues。
- Release Notes。
- Reproduction Guide。
- Upgrade Guide。
- Rollback Guide。
- Security and License Report。

所有软件、模型及数据许可须分别核验。

未经明确再分发授权的模型权重、原始数据和敏感日志不得提交至 GitHub。

---

# MISSION M11 — Inclusive-JobBot FIN-001 Consumer Integration

本 Mission 的最终目标是让 Finance JobBot 能够直接消费已经版本化、经过验核的 MinerU 组件。

## M11.1 Versioned Dependency

Inclusive-JobBot 必须通过以下任一经过验证的形式依赖 MinerU-ROCm：

- Immutable Git commit。
- Versioned package。
- Digest-bound release artifact。

不得复制出另一套需要独立维护的底层 MinerU 实现。

## M11.2 Typed Consumer Contract

接通：

- Document registration。
- Document parse。
- Search。
- Read。
- Locator。
- Evidence coverage。
- Native structured-data route。
- Failure handling。
- Authorization gate。

所有财务证据均绑定原始文档、解析身份、Locator、值及完整性状态。

## M11.3 Consumer Acceptance

重新执行 FIN01.1 冻结的 60 份 OCR 文档和 6 份原生 XML 测试。

必须保留历史 63/66 结果，创建新版本实验，不得改写历史证据。

重点复验：

- 两个超时扫描合同。
- 官方航空客票 XML。
- 中文合同补充条款。
- 发票关键金额。
- 财务报表净利润。
- 跨页证据。
- 缓存一致性。
- Agent-first 检索完整性。

在解析冒烟判定之外，增加：

- Page completeness。
- Field correctness。
- Table structure correctness。
- Critical evidence completeness。
- Source attribution。

原生 XML 独立报告，不能混入 OCR 精度。

## M11.4 FIN02/FIN03 Handoff

提供：

`FIN012_MINERU_CONSUMER_HANDOFF.md`

明确：

- 合格 MinerU 版本。
- 可用模型及档位。
- GPU backend。
- API。
- Document Gateway。
- Evidence Contract。
- Performance Envelope。
- Resource Requirements。
- Known Limitations。
- Qualification Certificate。
- Unsupported Scenarios。
- Upgrade and Rollback。

本 Mission 不负责完成 FIN03 的 500 个 Ledger-first 业务任务，也不负责证明 Finance JobBot 已达到 99% 一次性业务正确率。

本 Mission 的职责是交付一个可信的文档智能基础设施。

---

# 4. Execution Discipline

按照以下顺序执行：

M00 → M01 → M02/M03 → M04 → M05/M06/M07 → M08 → M09 → M10 → M11。

允许 CPU-only 工作并行。

同一物理 GPU 必须遵守仓库已有 GPU Lease、IJEVAL Authorization 和实验预算约束。

未经授权不得执行物理实验。

允许分阶段申请授权，不要求所有实验一次性获得批准。

当某一工作流 BLOCKED 时：

1. 记录根因和证据。
2. 尝试可授权的解决路径。
3. 明确尚缺少的权限或依赖。
4. 继续执行不依赖该阻塞的其他任务。
5. 不得将 BLOCKED 转换为 PASS。
6. 不得因单个问题放弃整个 Mission。

正式实验配置发生变化时，必须判断哪些既有结果已失效，并重新执行受影响的验收。

每完成一个 Mission：

- 执行相关测试。
- 更新 TASK_LEDGER。
- 更新 MISSION_STATE。
- 更新 BLOCKERS。
- 提交可复现证据。
- 执行敏感数据扫描。
- 提交小粒度 Git commit。
- 在允许的情况下推送到 GitHub。
- 验证 local HEAD 与 remote HEAD 一致。

---

# 5. Mandatory CI

建立专项 CI，不允许仅依赖已有 Factory CPU Workflow。

至少包括：

- Windows CPU contract tests。
- Linux CPU contract tests。
- Evidence validation。
- Benchmark denominator checks。
- Dataset authorization tests。
- Prediction manifest tests。
- Agent-first contract tests。
- Backend identity negative controls。
- Resume and cache integrity tests。
- Security and privacy scan。
- License checks。
- Release manifest verification。

Hosted CI 无物理 AMD GPU 时必须明确标为 CPU-only。

GPU 验收通过真实目标主机单独完成，并提交可独立复核的证据。

---

# 6. Final Acceptance Gates

建立以下相互独立的发布判决：

| Gate | Requirement |
|---|---|
| G00 | Environment & provenance |
| G01 | ROCm 10.2 physical runtime |
| G02 | AMDGPU EP component qualification |
| G03 | Complete ONNX GPU pipeline |
| G04 | Native HIP VLM qualification |
| G05 | Full MinerU pipeline |
| G06 | OmniDocBench v1.6 FULL evaluation |
| G07 | Official quality alignment |
| G08 | Agent-native tool qualification |
| G09 | Evidence completeness |
| G10 | Performance qualification |
| G11 | 8h stability |
| G12 | 24h stability |
| G13 | Fault recovery |
| G14 | Reproducible installation |
| G15 | Independent evaluation assurance |
| G16 | Finance JobBot consumer acceptance |
| G17 | Release closure |

每个 Gate 只允许采用项目正式定义的状态，例如：

- PASS。
- PARTIAL。
- FAIL。
- BLOCKED。
- NOT_RUN。
- REVIEW_PENDING。

建议最终发布裁决：

- MINERU_GFX1100_AMDGPU_EP_FULL_GPU_GO
- MINERU_GFX1100_ROCM102_HIP_VLM_GO
- MINERU_OMNIDOCBENCH_V16_FULL_EVALUATED
- MINERU_OFFICIAL_QUALITY_ALIGNMENT_GO
- MINERU_AGENT_FIRST_QUALIFICATION_GO
- MINERU_PERFORMANCE_GO
- MINERU_24H_STABILITY_GO
- MINERU_RELEASE_CANDIDATE_GO
- FIN012_MINERU_CONSUMER_GO

以上标签须与仓库正式治理契约协调，不能由总结脚本自行授予权限。

只有全部必要 Gate 通过，并获得独立验收批准后，才允许授予：

`FIN012_MINERU_PRODUCTION_QUALIFIED_GO`

否则根据真实情况给出限定范围的 GO、PARTIAL 或 BLOCKED。

---

# 7. GitHub Delivery

至少准备以下独立、易审阅的交付单元，可根据实际依赖组织为 stacked PR：

## PR-A — Native Windows AMD GPU Enablement

Repository: AIwork4me/MinerU-ROCm

包含：

- ROCm 10.2。
- AMDGPU EP。
- ONNX component fixes。
- VLM HIP。
- Pipeline integration。

## PR-B — Official OmniDocBench v1.6 Qualification

Repository: AIwork4me/MinerU-ROCm

包含：

- 全量评测。
- 官方对齐。
- 预测清单。
- 可复现评分。
- 差异根因分析。

## PR-C — Agent-first, Performance & Production Stability

Repository: AIwork4me/MinerU-ROCm

包含：

- Agent-first qualification。
- Evidence retrieval。
- Performance。
- Soak。
- Fault recovery。
- Developer Experience。
- Release Candidate。

## PR-D — FIN01.2 Consumer Integration

Repository: AIwork4me/Inclusive-JobBot

包含：

- Versioned dependency。
- Document Gateway。
- 数据授权收口。
- IJEVAL。
- 财务文档专项复验。
- FIN02/FIN03 handoff。

未完成验收的工作必须以 Draft PR 或明确的候选状态提交。

每个 PR 必须具有清晰的变更范围、测试证据、未解决问题、复现方法、依赖关系和回滚方法。

PR 描述采用自然段落，不要进行人为硬换行。

---

# 8. Final Report

全部可执行任务完成后，生成：

`FIN012_MINERU_PRODUCTION_QUALIFICATION_FINAL_REPORT_CN.md`

以及英文版摘要。

最终报告必须包含：

## A. Executive Verdict

一句话说明：

MinerU 是否已经能够在 Windows + RX 7900 XTX + ROCm 10.2 上完整、可靠、可复现地使用。

## B. Hardware and Software Identity

完整平台、驱动、运行时、模型与 commit。

## C. Component Qualification Matrix

全部 ONNX 和 VLM 学习组件的执行后端、数值一致性、性能和最终判决。

## D. OmniDocBench v1.6 FULL Results

表格展示：

| Metric | Official Reference | CPU Reference | Windows AMDGPU EP | Windows ROCm HIP | Delta | Verdict |

必须说明每列的模型身份与可比性。

## E. Agent-first Capability Atlas

全部 API、证据准确率、召回率、Locator、Token 消耗、性能和边界。

## F. Performance Report

冷启动、热启动、端到端速度、P95/P99、VRAM、吞吐及优化前后对比。

## G. Production Stability Report

1h、8h、24h、并发、故障注入、异常恢复及运行可靠性。

## H. Root Cause Atlas

所有问题必须记录：

- Symptom。
- Root cause。
- Source location。
- Reproducer。
- Fix。
- Before/After。
- Regression test。
- Upstream disposition。

## I. Independent Assurance

所有评测数据、评测器、授权、证据封存和独立审阅状态。

## J. Developer Experience

从新环境到成功解析第一份文档的真实步骤与命令。

## K. FIN-001 Readiness

说明 Finance JobBot 可以正式依赖哪些能力，还有哪些限制。

## L. GitHub Delivery

列出：

- Repository。
- Branch。
- Commit SHA。
- PR URL。
- CI Run URL。
- Test results。
- Evidence links。
- Merge recommendation。

## M. Final Gate Table

G00–G17 逐项给出判决，不得省略任何未完成项目。

## N. Remaining Risks

列出：

- 未解决技术问题。
- 官方上游依赖。
- 授权问题。
- 质量差异。
- 稳定性问题。
- 下一步建议。

---

# 9. Non-negotiable Principles

1. No fake PASS.
2. No fake GPU evidence.
3. No silent fallback.
4. No denominator shrinking.
5. No benchmark cherry-picking.
6. No reuse of historical predictions as new results.
7. No unapproved system modifications.
8. No unauthorized GPU dispatch.
9. No unauthorized data use.
10. No self-approved independent qualification.
11. No force-push or history rewriting.
12. No production-ready claim without complete evidence.
13. No substitution of software CI for physical GPU tests.
14. No substitution of document parse success for document accuracy.
15. No substitution of component acceleration for end-to-end acceleration.
16. No context reduction at the expense of required evidence.
17. No additional general-purpose OCR benchmarks beyond OmniDocBench v1.6.

---

# 10. Start Execution Now

立即启动 M00–M11。

先审阅真实 GitHub 状态、当前机器环境、既有 GPU 授权以及所有可复用资产。

不要重复完成已经被可靠证明的工程工作，但必须在新的目标配置下重新执行正式物理资格认证和全量质量评测。

遇到技术障碍时必须深入源码，进行根因分析和修复，完成真正的工程闭环。

在授权允许的范围内，连续完成所有可执行任务。对于无法自行解除的外部阻塞，保留真实裁决并完成其他独立工作。

最终交付一个：

**Evaluation-backed, AMD GPU-native, Agent-first, reproducible, independently qualified MinerU production release candidate for Windows Radeon.**

以真实证据回答最终问题：

**Can developers and Finance JobBot reliably use MinerU on Windows + AMD Radeon RX 7900 XTX + ROCm 10.2 with confidence?**
