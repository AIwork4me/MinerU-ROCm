# Windows + ROCm（gfx1100 / RX 7900 XTX）上的 MinerU：MIGraphX 调优最佳实践

FIN01.2 交付物 F03（中文）。全部结论基于冻结平台 `FIN012_PLATFORM_REVISION_2`
（RX 7900 XTX、驱动 32.0.32029.2010 / Adrenalin 26.11.2、ROCm 10.2 用户态 wheel、
AMDGPU EP `Microsoft.WinML.AMD.GPU.EP.Framework.2` v2.2611.67.0、EP DLL
7.15.2611.126、MinerU 4.2.3）上的真实实验。Full/Skip A/B 证据：
`missions/FIN012/evidence/f02/`。

> **适用范围警告**：以上测量仅针对一块 GPU（RX 7900 XTX，RDNA3，gfx1100）。
> 未经重新资格认证（§15），不得外推到其他 Radeon GPU。八个 MinerU ONNX 模型
> 中的三个（layout、FormulaNet、SLANet）当前根本无法在该 EP 构建上运行（§2.4）。

---

## 1. 为什么 MIGraphX 第一次执行特别慢？

每一个**新的（模型，输入 Shape）组合**在首次推理返回前都会触发一次完整的
MIGraphX 编译。ocr_det 实测（R04R-04/05）：

| 项目 | 耗时 | 证据 |
|---|---:|---|
| Session 创建 | 0.02–0.06 s | `ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json` |
| 64×64 首次推理（Full Benchmarking） | 65.3 s | 同上 |
| — 其中编译器 pass（`MIGraphX_TIME_PASSES`） | 23.1 s | 274,807 行采集 |
| — 其中 benchmarking（A−E 因果差分） | ~50.6 s | R04R-04 A/E 臂 |
| 4000×2816（生产页尺寸）首次推理 | ~100–300 s | F02 矩阵（§6） |

Benchmarking = MIGraphX 为每个算子编译**候选解并在 GPU 上实测耗时以选最优**。
这是冷路径的主要成本，且随 Shape 尺寸增大而上升。

## 2. 当前 AMDGPU EP 路径与 MIOpen Auto-tuning 的区别

- 本 EP 路径**没有 MIOpen 参与**（四重证明，R04R-01：
  `ROOT04_BACKEND_ATTRIBUTION.json`）。`MIOPEN_FIND_MODE=FAST` 在此为空操作
  （B 臂负对照：n=3 计时完全一致）。
- MIOpen 把 kernel 选择缓存在自己的 solver DB；此处 MIGraphX 把编译产物持久化
  为 EP `cache_dir` 提供程序选项指向目录下的 **`.mxr` 文件**（通过
  `SessionOptions.add_provider_for_devices` 传入）。
- 因此调优是**按 Shape**发生的——不做桶化时，新页面尺寸就是一次新编译（§6）。

## 3. Full Benchmarking 与 Skip-benchmarking 的真实区别

设置（必须在 EP 注册之前）：

```powershell
$env:MIGRAPHX_SKIP_BENCHMARKING = "1"
```

MIGraphX 将选择**首个**解而非基准测试选出的最优解。实测（ocr_det，F03 六
Shape 集，n=3，R04R-04）：

| 指标 | Full | Skip | 差分 |
|---|---:|---:|---|
| 冷编译合计（6 Shape） | 406.7 s | 87.4 s | **−78.5%** |
| 热态推理（t_run4） | 未测得显著差异 | | |
| 输出一致性 | 6 个 Shape 中 5 个摘要集合按位一致；1920×1088 在两种策略下均为执行级非确定 | | |

seal_det：冷编译 −68.7%（368.4→115.1 s）。生产页尺寸（2784–4000 px）下
skip-bench **每个新 Shape 仍需 ~95–110 s**——skip 只降低、不消除计划外
miss 成本（`ROOT04_PRODUCTION_BUCKET_CONFIG.json` reality-check）。

**按模型×Shape 的 Full/Skip 计分表：见
`missions/FIN012/evidence/f02/FULL_VS_SKIP_SHAPE_SCORECARD.json`（F02.10）。**

## 4. 各模型适合什么策略？

| 模型 | 研究 Shape | 实测裁决 | 冷编译 full -> skip | 热态 p50 (full/skip) | 回收次数 |
|---|---|---|---|---|---|
| ocr_det | 960x1344、1920x1088 | SKIP_BENCHMARK_OFFLINE | 67.0 -> 15.5 s（-77%）/ 68.1 -> 16.8 s（-75%） | ~0.004 / ~0.004 s | 无实际回收点 |
| ocr_det | 2496x3456、4000x2816 | SKIP_BENCHMARK_ON_DEMAND | 79.5 -> 26.4 s（-67%）/ 84.2 -> 30.4 s（-64%） | ~0.005 / ~0.005 s | 无实际回收点 |
| seal_det | 960x1344 .. 2496x3456 | SKIP_BENCHMARK_ON_DEMAND | 63 -> 22（-65%）.. 102 -> 61（-40%） | ~0.002-0.008 s | 1.18万-8.05万次 |
| seal_det | 4000x2816 | FULL_BENCHMARK_OFFLINE（唯一 full 胜出格：回收 7.4k 次） | 115.5 -> 74.0 s（-36%） | ~0.006 / ~0.006 s | 7,440 次 |
| ocr_rec | 48x{640,1280,2560} | SKIP（REVIEW_FLAGGED：cpu-ref 1.1-1.7e-5 对 5.9e-6 电池包络，跨臂一致） | ~49 -> ~15 s（-70%） | 0.002-0.005 s | 10.86万次 |
| table_cls | 224x224 固定 | SKIP（同上 REVIEW_FLAGGED） | 23.5 -> 3.4 s（-86%） | <0.002 s | 20.1万次 |
| table_unet | 512x512 | SKIP_BENCHMARK_ON_DEMAND | 41.5 -> ~7 s（按 skip 冷编译模式估计） | <0.002 s | 13.5万次 |
| layout/mfr/slanet | - | NOT_ADMITTED_GPU（上游） | - | - | - |
| VLM | 不适用 | MIGRAPHX_BENCHMARKING_NOT_APPLICABLE | - | - | - |

生命周期网格：skip 在 90/91 个场景获胜（one_off .. version_churn）；full 仅在
seal_det@4000x2816@prod_high 胜出。确定性：det 模型在两种策略下均出现每轮
执行级非确定（摘要级；对 CPU 约 1e-6，包络 7.4e-4）；ocr_rec 的 skip 跨编译
自洽而 full 每次编译变化。缓存：EP 键对策略不敏感（T-X 在 skip 环境下热加载了
full 缓存）；full/skip 命名空间必须隔离。计分表：
`FULL_VS_SKIP_SHAPE_SCORECARD.json`、`FULL_VS_SKIP_MODEL_SCORECARD.json`，
决策矩阵 `TUNING_POLICY_DECISION.json`（policy_version f02-2026-12-04）。

## 5. 为什么不能只看首次编译速度

热态延迟、确定性与缓存体积都可能不同。决策优先级（任务令冻结）：
**内容正确性 > 确定性 > 用户实际等待 > 生命周期成本 > 存储**。是否值得
为更快的稳态而接受更慢的编译，由回收次数计算决定（§7）。

## 6. 如何选择有限 Shape Buckets

- **实测裁决（F02.3，2026-12-05）：pad-up 桶化在本 EP 构建上未通过全部
  预注册等价门禁**——ocr_det 在 /64、/128 下框数保持但匹配框中心偏移超过
  4 px 门禁（补零扰动卷积边界特征）；seal_det 丢框/多框；ocr_rec 宽度补齐
  **破坏 CTC 解码**（如 `价税合计(大写) 5099.33 元…` -> `价社合计大)50993元车13%…`）
  ——预期的尾部 blank 良性不成立。更早的 **resize-snap** 变体也已未通过
  IoU≥0.90@90% 门禁（F03.4）。
- 结论：本平台上**只有精确 Shape 库存是合格缓解手段**（R04R-07 的 68 桶
  精确预热继续有效）；`ShapePlanner` 默认精确路由，pad-up 需显式证据引用
  才能启用。
- 门禁与数据：`QUALIFIED_SHAPE_BUCKET_MATRIX.json`（逐 seed det 行被控制台
  截断；门禁布尔值基于全量数据计算）。

## 7. 调优投入回收次数的计算

```
C_full  = Full 首次编译 (s)           C_skip = Skip 首次编译 (s)
L_full  = Full 热态 p50 (s)           L_skip = Skip 热态 p50 (s)
Break-even = (C_full − C_skip) / (L_skip − L_full)   [仅当 L_skip > L_full]
```
若 Full 无稳定热态优势：报告 `NO_POSITIVE_TIME_BREAK_EVEN`——不得虚构有限
回收次数。按 Shape 数值：`TUNING_BREAK_EVEN_ANALYSIS.json`（含场景敏感性
网格；业务频率为显式假设，非实测流量）。

## 8. 离线预热（首要缓解手段）

```powershell
cd <repo>
deploy\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache            # 实测策略
deploy\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache -Resume    # 跳过已完成桶
deploy\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache -ProgressOnly
```
脚本读取 `missions/FIN012/evidence/f02/TUNING_POLICY_DECISION.json`（按
（模型，桶）的实测裁决）——策略绝不硬编码。每个桶在其策略命名空间内编译；
未准入桶被跳过并记录。证据：实测 68 桶预热（ocr 25 + seal 25 + rec 18），
缓存 17.5 GB，新进程 68/68 全热（R04R-07）。

## 9. 如何验证缓存确实被复用

```powershell
deploy\verify-performance-cache.ps1 -CacheDir D:\mineru\migx_cache
```
三个**相互独立**的门禁（绝不只凭耗时推断命中）：
`CACHE_INTEGRITY_PASS`（清单 sha256 匹配）、`CACHE_REUSE_PASS`（隔离副本
重跑期间零新增 `.mxr`）、`CACHE_LATENCY_PASS`（热态首推理 ≤ 1.5 s——T2
验收门禁；诊断口径的 <10 s 不是验收）。

## 10. 如何避免缓存无限增长

- 每个（模型，Shape，策略命名空间）一个 `.mxr`：生产页尺寸下单个文件可达
  **1.51 GB**（实测最大值；旧报告的 “262 MB” 只描述小型 A/B 研究缓存——
  F00 已更正）。
- 产品缓存实测 30.66 GiB / 421 文件；预热库存 16.3 GiB / 68 文件
  （`CACHE_FOOTPRINT_REPORT.json`）。
- 使用按模型配额 + LRU 逐出 + 过期/损坏隔离
  （`mineru_rocm.radeon_ep_perf.CacheManager.enforce_budget/quarantine`）。
- Full 与 Skip 缓存**必须**放在不相交目录：无证据表明 EP 缓存键包含调优
  策略（F02 T-X 诊断）。

## 11. 凌晨三点出现全新 Shape 怎么办

选项（按顺序）：(1) 命中已预热的**精确 Shape 库存**——无事发生（pad-up 桶
在本平台**未获资格**，见 §6）；(2) 计划外
miss——以 `MIGRAPHX_SKIP_BENCHMARKING=1` 编译（大 Shape ~95–110 s，向调用
方披露；队列状态 COMPILING），随后可选地离线重新资格认证进 Full 命名空间；
(3) 超出管线合同（>4000 px 侧边）的 Shape 直接拒绝，绝不静默 resize。

## 12. 驱动 / EP / 模型更新后如何安全重建缓存

缓存身份 = {GPU 架构、驱动、EP 包、EP DLL 版本、模型 sha256、Shape 桶、
精度、编译器选项、调优策略}（`ROOT04_PRODUCTION_BUCKET_CONFIG.json` 绑定
元组）。任一组件变化 → 新命名空间版本（`v2`），旧命名空间保留至新命名空间
通过验证后再隔离——绝不原地删除。一条命令重建：对新版本根目录带 `-Resume`
预热。

## 13. 如何处理非确定性

- 单元格内按位确定性：检查每格 `unique_digests == 1`（F02 行记录了第
  1,2,3,5,10,25,50,100 次运行的摘要）。
- 1920×1088 在两种策略下（含热态）均出现检测模型执行级非确定性——发布任何
  按位一致声明前先分类：编译解选择差异 vs 执行级非确定 vs 浮点舍入 vs 语义
  变化（任务令 F02.7 分类法）。
- 若金融字段发生变化 → 无论速度如何，该策略/桶不得进入生产。

## 14. 如何定位分钟级性能问题

1. 新 Shape 编译？→ 观察缓存目录 `.mxr` 文件数（文件级编译证据；绝不只看
   耗时）。
2. `MIGraphX_TIME_PASSES=1 / TRACE_COMPILE=1` 插桩运行做 pass 级归因
   （R04R-05 模式）。
3. 用因果探针做冷/热 A/B（`deploy\profile-cold-start.ps1` /
   `profile-warm-start.ps1`）——隔离缓存目录，绝不碰生产缓存。
4. 注意驱动着色器缓存与文件系统缓存预热：交叉安排各臂，不要跨重启平均。

## 15. 在其他 Radeon GPU 上重新资格认证

逐 GPU 重复：EP 8 点验证、组件准入电池（各模型对 CPU 的等价性）、在**你的**
Shape 分布上重跑 F02 四臂矩阵、桶等价门禁、然后预热。使跨机可移植性失效的
身份项：gfx 架构、驱动、EP 包/DLL、MIGraphX 构建。

## 16. 已知限制（如实）

- 仅研究单块 GPU；无跨 Radeon 结论。
- Shape 分布证据存在合成语料偏差（563/570 与 377/377 页集中于 4000×2816）
  ——真实语料再资格认证为长期事项。
- 3/8 ONNX 模型未 GPU 准入（上游 EP 缺陷；ROOT-01/02/03）。
- 主机重启缓存持久性单元格本窗口 NOT_RUN（服务重启持久性已证：单文档
  64.0×，P2 臂）。
- Full-bench 离线预热档（P4）本窗口未重跑。

机器可读策略：`missions/FIN012/evidence/f02/MINERU_TUNING_BEST_PRACTICES.json`。
English version: `MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_EN.md`.

## 15. FA03 最终裁决（2026-12-05；机器可读版 `missions/FIN012/evidence/fa03/FA03_FINAL_TUNING_POLICY.json`）

**默认策略**：Skip-benchmarking 为本平台默认性能候选；Full-benchmarking 仅用于
通过质量验核且具有真实生命周期收益的配置。

**大 Shape 有限 break-even（点估计 + 不确定性 + 频率条件）**：

| 格 | break-even（次） | 依据 |
|---|---|---|
| seal_det@4000×2816 | ≈ 7,440 | ΔC=41.7s / Δp50=5.6ms |
| seal_det@2496×3456 | ≈ 11,818 | ΔC=41.4s / Δp50=3.5ms |
| ocr_det@4000×2816 | ≈ 12,511 | ΔC=53.8s / Δp50=4.3ms |
| ocr_det@2496×3456 | ≈ 31,238 | ΔC=53.1s / Δp50=1.7ms |

不确定性：3 样本编译均值与单批稳态 p50；ocr_det 两格的 Δp50 仅 1.7–4.3 ms，
只具数量级参考意义。使用时必须连同业务频率（缓存生命周期内的真实调用次数）
一起陈述；91 行敏感性网格（显式假设）为频率参考。**seal@4000×2816 是唯一
full 胜出格（仅 prod_high 场景），不得外推为"其他 Shape 永远不适合 Full"。**

**REVIEW_FLAGGED 语义质量处理（FA03 实测）**：
- ocr_rec 3 格 + table_cls 1 格数值包络超标（1.1e-5..1.7e-5 vs 5.9e-6 等）。
- **真实语义质量**：ocr_rec 40/40 真实文本行（crosstab+invoice 前 2 页，
  640/1280 两个宽度桶）CPU vs AMDGPU-EP(skip) **解码字符串完全一致**；
  table_cls 真实表格区域 argmax 一致（Δ≈6e-7）。证据：
  `evidence/fa03/FA03_REVIEW_FLAGGED_SEMANTIC_CHECK.json`、
  `FA03_TABLE_CLS_SEMANTIC_CHECK.json`。
- **独立验收 PENDING**（不可自签）。验收通过前，生产路由严格走 CPU
  （FA02 网关；hook 记录拒绝原因）：ocr_rec、table_cls → CPU；
  ocr_det / seal_det / table_unet → AMDGPU EP。

**GPU 归因披露（禁止对 rec 宣称完整 GPU）**：
ocr_det/seal_det/table_unet = EP GPU；ocr_rec = CPU（历史：EP 路径存在
逐节点 CPU 回退，长度 1 池化轴，F02 事故记录；全节点 GPU 归因从未建立）；
table_cls = CPU；layout/mfr/slanet = CPU（上游 EP 准入失败）；VLM = 原生
HIP llama.cpp 通道。

**部署命令（FA02 后）**：
```
python scripts/fin001/install_fin012_hook.py     # 安装 hook + 策略工件(sha pin)
# 服务环境:
FIN012_AMDGPU_ROUTE=1
FIN012_MIGX_CACHE_DIR=<repo>/MinerU-ROCm/migx_cache
MINERU_HOME=<runtime home>
# FIN012_POLICY_ARTIFACT 可选，默认 <MINERU_HOME>/policy/TUNING_POLICY_DECISION.json
MINERU_MODEL_SMALL_BACKEND=onnx  MINERU_MODEL_SOURCE=auto
```
缓存命名空间：按 (model, policy, version) 不相交（T-X：EP 缓存键不编码
调优策略）；策略工件 sha256 锚定 RC_SEAL_v2 locks
（b1c60470df44b65f…）。

## 17. 解析并发：单 Worker 是本平台的唯一合格生产配置（AS00/AS01）

FA04-D 实测（同一次开机、同一策略、同一 71 文档名册）：

| 配置 | 稳态吞吐 |
|---|---|
| `parse_workers: 1` | 0.40–0.49 parse/s |
| `parse_workers: 2`（并发提交） | 0.03–0.05 parse/s |

双 Worker 并发塌缩约 **10×**，且该现象完全解释 v1.8 MB-DEG 的 17× 退化
（当时并发 F06/F09L1 负载叠加）。机制归因：两个 parse 进程争用同一
MIGraphX/EP 编译缓存与 GPU 内存带宽，冷编译互逐（驱逐—重编译循环）。

**生产规则**：
1. 服务配置保持 `parse_workers: 1`（本轮起固定）。
2. 客户端也不得并发提交多个 fresh parse 后弃之不顾——排队背压是正确行为，
   并发提交只会放大冷编译互逐。
3. 任何吞吐对比必须标注 worker 数与提交模式（历史 1082 请求负载证据即
   request-level smoke，不代表完成吞吐，见 AS01 重分类）。
