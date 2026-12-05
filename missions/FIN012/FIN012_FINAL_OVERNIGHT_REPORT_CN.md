# FIN01.2 Final Overnight Mission v1.8 — 晨报（结果优先）

生成：2026-12-05 晨（v1.8 过夜执行；本地 +0800）。执行窗口内全部结论基于
FIN012_PLATFORM_REVISION_2 冻结平台。所有 qualification 仍为 NOT_GRANTED
（独立评审 NOT_ASSIGNED；本报告为执行侧证据）。

## A. Official Quality（OmniDocBench v1.6 FULL）

| 指标 | 官方参考 | 实际 Windows Radeon | 裁决 |
|---|---:|---:|---|
| Overall | 95.75 / 95.72（历史可核对参考） | 未测 | **BLOCKED（授权）** |
| Text Edit Distance | — | 未测 | BLOCKED |
| Formula CDM | — | 未测 | BLOCKED |
| Table TEDS | — | 未测 | BLOCKED |
| Reading Order | — | 未测 | BLOCKED |
| 评估页数 | 1651 | 0 | BLOCKED |

**阻塞原因（真实、fail-closed）**：`src/fin01/authorization.py::gate_use` 本夜
两次实跑均 DENIED（registry `review_status=DRAFT_READY`；数据集未入准入注册表；
effective 记录 `EFFECTIVE_SCOPE_LIMITED`）。`FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION`
保持。数据集/评测器/GT 身份已冻结（d386947f / 2b161d0 / a45cd84b…），
执行器与恢复命令见 `OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md`。
SLM Layer-2 同样 BLOCKED_ON_MODEL_ADMISSION（无独立 Passport；候选排序
LFM3-1.7B > Qwen3.5-2B > MiniCPM5-2B，证据审阅 `evidence/f01/SLM_PASSPORT_EVIDENCE_REVIEW.json`）。

## B. Full vs Skip 最佳实践（本次过夜核心科研成果）

| 模型 | Full 冷编译 | Skip 冷编译 | Full 热态 | Skip 热态 | 回收次数 | 推荐策略 |
|---|---:|---:|---:|---:|---:|---|
| OCR Detection | 66.6–85.4 s | 15.5–30.5 s | ≈full=skip | ≈full=skip | 无实际回收点 | **SKIP（默认 OFFLINE；大 Shape ON_DEMAND）** |
| OCR Recognition | ~49 s | ~15 s | 2–5 ms | 2–5 ms | 108.6k | **SKIP（REVIEW_FLAGGED：cpu-ref 1.1–1.7e-5）** |
| Seal Detection | 62–117 s | 22–77 s | 2–8 ms | 2–8 ms | 7.4k–80.5k | **SKIP ON_DEMAND；唯一例外 4000×2816 = FULL OFFLINE** |
| Table Classification | 23.5 s | 3.4 s | <2 ms | <2 ms | 201k | **SKIP（REVIEW_FLAGGED 同上）** |
| Table UNet | 41.5 s | ~7 s | <2 ms | <2 ms | 135k | **SKIP ON_DEMAND** |
| Layout | — | — | — | — | — | NOT_ADMITTED_GPU（上游） |
| FormulaNet | — | — | — | — | — | NOT_ADMITTED_GPU（上游） |
| SLANet | — | — | — | — | — | NOT_ADMITTED_GPU（上游） |

Shape 级完整明细：`FULL_VS_SKIP_SHAPE_SCORECARD.json`（17 格；
表内为同 Shape 同策略可比数据，非跨 Shape 均值）。

**关键科学发现**：
1. **生命周期 90/91 场景 skip 胜出**（one_off→version_churn 敏感性网格）；
   full 唯一胜出格 seal@4000×2816@prod_high（be=7,440 次）。
2. **确定性分类**（DETERMINISM_ROOT_CAUSE_REPORT.md）：det 模型在两种策略下
   均为每轮执行级非确定（同会话 7/7 摘要不同；对 CPU 误差 1.0–3.9e-6，
   远低于 7.4e-4 包络）——历史上"1920×1088 非确定"实为 det 图的普遍行为；
   ocr_rec 的 skip 跨编译自洽（1 摘要）而 full 每次编译变化（3 摘要）；
   full/skip 摘要集合恒不相交（不同解选择，数值均在包络内）。
3. **EP 缓存键对调优策略不敏感**（T-X 诊断：skip 环境热加载 full 缓存，
   0 新编译）→ Full/Skip 命名空间隔离为强制要求。
4. ocr_rec 揭示 per-node CPU fallback（length-1 pooling 轴；输出有限且确定；
   已披露）。
5. 预注册纪律事件：launch-1 探针输入规格缺陷被捕获并清除（INCIDENTS.md）。

**端到端与缓存（w04_crosstab_01, 7 页, flash 档, 单文档口径）**：
P0 冷 2260.2s / P1 skip 冷 577.5s / P2 重启复用 35.3s（64x）/
PP 生产缓存 40.3s（本夜复测，0 新编译，56x）。
缓存总量 ~55 GiB（产品 30.66 GiB/421 文件；预热 16.3 GiB/68；
单文件最大 1.51 GB——已修正旧报告 262MB 口径）。
四档位完整产品路径性能与 71 文档名册见 §D 与 F05 工件。

**最佳实践指南**：`docs/performance/MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_CN.md`
（+EN +机器可读 `MINERU_TUNING_BEST_PRACTICES.json`，17 条策略）。

## C. Agent-first 价值

| 指标 | Full-context | Evidence-first | 差值 |
|---|---:|---:|---:|
| 正确任务率 | 11.21%（A，n=107） | 11.21%（E，n=107） | 0 |
| 完整证据率 | 同上口径 | 同上口径 | — |
| 实际输入 Token（均值） | 1,444 | 1,786 | **+23.7%（无优势）** |
| 总 Token | 输入为主 | 输入为主 | — |
| 工具调用（均值） | 0 | 8.63 | +8.63 |
| P95 延迟 | 未单列（读取级） | 未单列（读取级） | — |
| GPU 秒/正确任务 | 解析缓存摊销 | 解析缓存摊销 | — |
| 成本/正确任务 | 与 Token 成正比 | 与 Token 成正比 | 更高 |

**GT 隔离后的 Layer-1 真实结论（144/320 任务 × A–E，684 有效行）**：确定性
抽取器给出保守下限；配对对比下 evidence-first 在已覆盖的短文档子集上
**没有 Token 优势**（与历史（含泄漏）结论一致且更 stark）；search-only
臂（B/C）在该抽取器下 0%。Agent-first 的商业价值结论必须等待 Layer-2
真实 SLM 实验（BLOCKED_ON_MODEL_ADMISSION）。工具级与真实 SLM 实验明确
区分；36 个读取错误行保留在证据中。

**隔离修复（F08）**：历史 320-task Layer-1 的 GT 泄漏（expected 进入停止条件
与 found 判定）已修复——GT 剥离加载 + 标签驱动抽取 + 6/6 负向对照 PASS
（变更预期答案→转写逐字节不变；删除 Oracle→仍可执行；预期动作突变→决策不变；
金额对调→读取次数不变；Oracle 突变→评分改变；审计钩子阻断答案文件打开）。
新五臂（A/B/C/D/E）在隔离 runner 上重执行，E 臂=结构化证据优先+自适应路由
（路线归因）。历史 320-task 结果维持 DIAGNOSTIC-GRADE。真实 2B SLM 实验
BLOCKED_ON_MODEL_ADMISSION（工具级与真实 SLM 实验明确区分）。

## D. Production RC

| 能力 | 实际结果 | 裁决 |
|---|---|---|
| RC 版本 | 1.2.0-rc.2（HYBRID_ENGINEERING_RC + Radeon EP Performance Manager） | 已封装（seal 提交绑定） |
| 四档位运行时 | 4/4 档请求+读取通道验证（flash/basic 缓存命中 done；standard/advanced 入队未等待——服务退化态，如实披露） | PARTIAL |
| 实测调优策略 | 17 格决策矩阵（skip 默认；seal@4000×2816 唯一 full） | 已冻结 |
| 干净安装 | 本窗口未执行独立干净安装（NOT_RUN；脚本+runtime discovery 就绪） | NOT_RUN |
| 缓存验核 | 全命名空间 INTEGRITY_PASS（只读摘要校验） | PASS |
| 队列可靠性 | 模块级 9 态+心跳+有界队列（20 单测 PASS）；doclib 布线未含 | PARTIAL |
| FIN-001 集成 | immutable commit 钉扎；完整 Demo 重执行 BLOCKED（授权链） | PARTIAL |
| 1h 稳定性 | NOT_RUN（服务退化态下测量无意义；见退化发现） | NOT_RUN |
| 8h / 24h 稳定性 | NOT_RUN（需专门窗口） | NOT_RUN |
| 独立保障 | F13 gate matrix 生成；评审 NOT_ASSIGNED | REVIEW_PENDING |
| FIN01.2 最终裁决 | **不授予**（独立生产资格认证未发生） | NOT_GRANTED |

**新增稳定性发现（MB-DEG 候选）**：00:13 HIP 'unspecified launch failure'
（MIGraphX compile_ops）杀死服务后，解析吞吐从 0.17 page/s 退化为
0.010 page/s（~17×，热缓存），服务重启不能恢复；主机级复位未自主执行
（所有者决定）。71 文档名册停在 39/71。

## 后续（晨报正文之后）
G00–G17 Gate Matrix（FIN012_FINAL_GATE_MATRIX.json）· 科学发现与负证据 ·
exact-head 证据索引 · GitHub 提交链接 · 剩余独立批准清单 · 精确恢复命令。

（未完成项以真实状态标注；本报告不含任何虚构 PASS。）

---

## FA01 勘误附录（2026-12-05，日间窗口；历史正文保持原样）

以冻结可信源重新核对（`evidence/fa01/FA01_EXACT_HEAD_RECONCILIATION.json`）：

1. **"17 格"归属更正**：`FULL_VS_SKIP_SHAPE_SCORECARD.json` 实为 **13 行**；
   17 = `MINERU_TUNING_BEST_PRACTICES.json` 的 17 条策略 = **13 个实测 Shape 格
   + 4 个模型级条目**（layout/mfr/slanet NOT_ADMITTED_GPU；VLM 不适用
   MIGraphX 基准）。四个"缺失单元"并非缺失测量，而是**按设计不存在**。
2. **90/91 生命周期网格核实**：91 行，90 skip / 1 full（seal_det@4000×2816
   仅 prod_high 场景）。频率为显式假设，非实测流量。
3. **OCR Det 大 Shape 有限 break-even（点估计，含不确定性）**：
   ocr_det@4000×2816 ≈ **12,511** 次；ocr_det@2496×3456 ≈ **31,238** 次
   （基于 Δ稳态 p50 仅 1.7 ms——数量级参考，非两位精度）；
   seal_det@4000×2816 ≈ **7,440**；seal_det@2496×3456 ≈ **11,818**。
   seal@4000 唯一 full 胜出格**不能**外推为"其他 Shape 永远不适合 Full"。
4. **Table UNet 实测**：Full 39.964 s / Skip 12.897 s（n=3），已按原始行核实。
5. **Pad-up 矛盾修正**：EN 指南 §6 原推荐 pad-up /128 与 ocr_rec 18 桶词表
   （F02.3 前文本）与 CN §6 "pad-up 未通过门禁" 矛盾——EN §6/§11 与
   CN §11 已统一为 F02.3 裁决（仅精确 Shape 库存合格）。
6. **RC.2 Manifest**：`<FILL_AT_SEAL>` 占位已按实际状态填写（1h 门禁
   NOT_RUN 及原因），见 `rc/RELEASE_CANDIDATE_MANIFEST_RC2.json`。
7. **G00–G17 现状**：18 门；PASS=G00/G01/G02/G04；PARTIAL=G03；
   NOT_RUN=G05–G17。
8. **A12 多页历史容量描述（权威链）**：A09 19.11MiB 输入暂存实测 →
   A12 因单图/轮物证（`<|txt_contd_src|>`）重分类 → VLM 功能再资格：
   2 图多页在官方合同下 PASS（N4 跨页证据 PASS）；≥4 密集页为**真实容量
   边界**而非生成缺陷。正确表述：默认单图/轮；2 图多页合同合法；≥4 密集页
   为披露的容量边界。
9. 全部历史负面证据保留（pad-up 门禁失败、确定性报告、T-X 缓存键、
   rec CPU 节点、REVIEW_FLAGGED 包络、39/71 名册）。
