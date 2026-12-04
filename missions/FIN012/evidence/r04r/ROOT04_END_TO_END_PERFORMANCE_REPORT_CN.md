# ROOT-04R 端到端性能研究报告（中文）

FIN01.2 Owner Authorization & Performance Amendment v1.6
任务：ROOT-04R — MIOpen/MIGraphX 冷路径因果归因与产品级优化
平台：PLATFORM_REVISION_2（RX 7900 XTX / gfx1100 / 驱动 32.0.32029.2010 / WinML AMD GPU EP Framework 2 v2.2611.67.0，EP DLL 7.15.2611.126）
日期：2026-12-04（初版；数据填充后定稿）

> 状态标记：[已定] = 证据已闭合；[PENDING] = 本轮实验数据落地后填入。
> 本报告所有数字均来自真实物理运行证据（JSON 编号见文末索引），无估算冒充。

---

## 1. 执行摘要

1. **MIOpen 不是本平台 AMDGPU EP 冷启动的原因** [已定]。
   EP 包内不存在任何 MIOpen DLL；运行时模块普查（会话创建 51 个新模块、编译期再加载 migraphx_rocmlir.dll）零 MIOpen；MIOpen 缓存/锁产物零创建；编译跟踪内核符号普查 100% 为 `mlir_convolution*` / `channelwise_conv*`（ocr_det@64x64：744+279+155），无任何 MIOpen 生成内核。`MIOPEN_FIND_MODE=FAST` 阴性对照实测无操作（64.111s vs 基线 63.737s）。
   TEMP 中 2026-12-01 的 miopen-lockfiles 归因于 torch-ROCm wheel 栈（doclib small_backend 自动翻转事故窗口），与 EP 路径无关，EP 运行从未触碰。
   历史 gfx1151 平台的 FindDb 损坏/锁超时病理属于 MIOpen 直连栈，不可外推到本 EP 路径。

2. **冷路径的真实构成 [已定/半定量]**：MIGraphX 图编译（rocMLIR 代码生成 + hipRTC/COMGR 代码对象编译）+ **MIGraphX 自身 solution benchmarking（主导项）**。
   试点（64x64 冷，隔离缓存）：默认 63.737s → `MIGRAPHX_SKIP_BENCHMARKING=1` 13.134s（**−79.4%**）。即 benchmarking ≈ 50.6s，编译本体 ≈ 13.1s。6 形状全矩阵均值见 §4（已定：A 406.7s / E 87.4s / F 热 2.86s）。

3. **持久 MXR 缓存跨进程复用在当前平台完全有效 [已定]**：F03 历史结果在 PLATFORM_REVISION_2 上复现——ocr_det 6 形状冷 485.89s（F03: 488.747s）→ 热重启（新进程）2.948s（F03: 2.764s）。

4. **新文档触发编译的原因 [已定]**：生产 det 预处理是 /32 round-to-nearest 动态形状（F03.4 的 /128 resize-snap 因 IoU 门禁失败而默认关闭）；ocr_rec 宽度是 [320,2560] 区间裸整数且**上游本就零填充**。每个新 (h,w)/宽度 = 一次新编译（~65-88s）。生产缓存已积累 421 个 .mxr（32.9GB，日均增长 54→119→248）。

5. **产品化方案 [部分已验证]**：预热+校验已真实执行（§7）；P 臂已证 64x 跨重启收益（§9）；桶化奇偶校验门禁仍待执行。方案内容：离线预热（有限桶清单）+ 持久缓存 + 未命中时 skip-bench 两级策略 + 会话池=缓存预热（会话创建仅 0.02s，非瓶颈）。桶设计：det/seal pad-up /128（几何精确保持，待奇偶校验门禁）；rec 宽度 /128 桶 = 18 个（CTC 尾部填充理论上良性）。

## 2. 授权与门禁处置（Task 0）[已定]

- 所有者授权已记录：`OWNER_AUTHORIZATION_V16.json`（来源=聊天指令原文"我全部授权。"、日期、平台绑定、任务名册）。GPU 资源与工程名册的所有者侧确认全部关闭。
- 真实授权加载器核查（`src/fin01/authorization.py::gate_use` 实调用）：OmniDocBench-v1.6 仍 **DENIED fail-closed**，三轴均为独立审查事实（注册表 INDEPENDENTLY_REVIEWED、admission 记录、APPROVED+独立评审员）。所有者授权不能替代（加载器语义明文拒绝自审）。A04 审核包保持就绪。正式 v1.6 全量评测维持阻塞，本轮未读任何正式数据集页面。
- 全部最终资格裁决维持 NOT_GRANTED / REVIEW_PENDING。

## 3. 因果归因证据链（R04R-01/02/03）[已定]

| 问题 | 结论 | 关键证据 |
|---|---|---|
| EP 是否实际调用 MIOpen 卷积 | **否** | 包清单+模块普查+缓存零创建+内核符号普查+env 阴性对照 |
| 冷延迟来自 MIOpen Find/调优/内核编译多少 | **0（不适用）** | 同上 |
| MIGraphX 图编译+自身 benchmarking 占多少 | benchmarking ≈ 50.6s/shape；编译 ≈ 13.1s/shape（64x64） | A−E 因果差分 + TIME_PASSES 仪器化（细化见 §5） |
| 缓存层 L1–L7 | L1–L4（MIOpen 系）在本栈 ABSENT；L5=随包 problem_cache.json 3.2MB（含 gfx1100@48CU，只读）；L6=生产 MXR 缓存 421 文件/32.9GB；L7=纯内存 | ROOT04_CACHE_INVENTORY.json |
| 官方文档区分 | Find/PerfDb/kernel-comp（MIOpen，Linux 文档）与 MIGraphX graph-comp/benchmarking/MLIR/GEMM/缓存序列化/ORT 分区逐项映射；本 build 二进制无 GEMM 调优 env 字符串 | ROOT04_TUNING_MECHANISM_MAP.md + r04r02_official_doc_extract.md |

## 4. A/B 矩阵结果（R04R-04）[已定 → ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json]

| 臂（6 形状，n=3 均值） | ocr_det | seal_det |
|---|---|---|
| A 默认冷 | 406.656s [404.7-409.7] | 368.377s [366.4-370.5] |
| E skip-bench 冷 | **87.417s**（−78.5%） | **115.073s**（−68.7%） |
| benchmarking 差值（A−E） | 319.239s（53.2s/形状） | 253.304s（42.2s/形状） |
| F 冷填充 / 热重启 | 485.890s / **2.859s**（170.0x） | 432.984s / **3.425s**（126.4x） |
| G 冷填充 / 热重启（skip-bench） | 88.465s / 2.763s | 121.306s / 3.238s |
| 稳态（run4） | 2ms | 2ms |
| 会话创建 | 0.018s | 0.031s |

B 阴性对照（MIOPEN_FIND_MODE=FAST，64x64，n=3）：64.193s vs 基线 63.737/64.111 —— **无操作确认**。
C/D：不适用（EP 路径无 MIOpen，B 实证覆盖）。

**确定性发现**：A 臂同形状 3 次冷编译产生 3 个不同输出摘要（benchmark 计时噪声选不同解）；E/G 自洽（skip-bench 更确定）；64x64 全臂按位一致；1920×1088 执行级非确定（含热重启，F03 已知观察的延伸）；out_sum 各臂一致至 ~1e-3 相对。
**冷方差披露**：F_populate 485.9s vs A 均值 406.7s（同配置 ~19% 机器级方差，驱动 shader 缓存热效应；两者均报告，不择优）。

臂定义：A=默认冷（×3）；B=MIOPEN_FIND_MODE=FAST（阴性对照 ×3）；C/D=不适用（无 MIOpen 路径，附 B 实证）；E=SKIP_BENCHMARKING 冷（×3）；F=持久 MXR 热重启（×3）；G=skip-bench 持久 MXR（×3）。模型：ocr_det + seal_det；形状集=F03 六形状；隔离缓存；冻结身份。


## 5. 计时归因（R04R-05）[已定 → ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json]

仪器化运行（64x64 冷，隔离缓存，MIGRAPHX_TIME_PASSES/TRACE_COMPILE/TRACE_HIPRTC）：首推理 65.251s；会话创建 0.021s。
- 计时编译器 pass 总计 **23.1s**（13001 次调用）：optimize_module 9.93s（n=184，内嵌 MLIR 代码生成）、simplify_algebra 8.73s（n=196）、simplify_reshapes 1.43s。
- benchmarking 因果估计 **50.6s/形状**（A−E，n=3×2 模型）。
- hipRTC/MLIR 子拆分：**NOT_ESTABLISHED**（嵌于 optimize_module；TRACE 有事件无时间戳）；GEMM 调优：不适用（本 build 无该 env）。
- 非可加性披露：pass 计时与 benchmarking 估计不严格可加；65.25s 墙钟为唯一严格上界。

**裁决：MIGRAPHX_PRIMARY_CAUSE**（冷路径全由 MIGraphX 内部构成：benchmarking + 编译 pass；新形状触发=动态形状词汇 CACHE_MISS；MIOpen 贡献为零——运行时+二进制+跟踪三重排除）。

## 6. 形状分布与桶设计（R04R-06）[已定]

- 合法合成开发语料（120 PDF / 570 页）：仅 3 个唯一 det 形状（563/570 = 4000×2816）。合成 lane 预热成本极低；但真实文档多样性未表征（正式语料形状挖掘被授权门禁正确阻止）。
- 标准纸张/幻灯片格式理论词汇表（200dpi 渲染 + /32 生产语义）：22 个唯一形状。
- ocr_rec：高度固定 48，宽度 [320,2560] 裸整数；上游 `resize_text_recognition_image` 本就零填充 → /128 pad-up 桶 = 18 个宽度桶。
- 桶策略：pad-up（不是 resize——resize-snap 已被 F03.4 IoU 门禁否决）保持几何精确；det 桶化必须通过预注册奇偶校验门禁（框数精确 + IoU≥0.90@90% + 小目标召回 + 印章/表格/金融字段保持）后才可启用。
- 配置：`ROOT04_PRODUCTION_BUCKET_CONFIG.json`（状态 PROPOSED_V1_PENDING_PARITY_VALIDATION）。

## 7. 离线预热与脚本（R04R-07）[已定——真实执行记录]

四个真实实现脚本（deploy/）：`prewarm-mineru.ps1`、`verify-performance-cache.ps1`、`profile-cold-start.ps1`、`profile-warm-start.ps1`（+ 引擎 `scripts/r04r/r04r07_prewarm.py`）。缓存身份绑定 11 元组。

**实际执行（2026-12-04，隔离缓存 `.runtime/fin001/r04r_prewarm_cache`，skip-bench 档）**：
- 预热：ocr_det 25 形状（首轮）+ seal_det 25 + ocr_rec 18 宽度桶 = **68 桶全编译**，产生 43 个新 .mxr（部分形状共享解），ROOT04_CACHE_MANIFEST.json 记录 43 条目（含每文件 sha256）。
- 大形状编译成本实测：2784–4000px 级 95–110s/形状（skip-bench 仍随规模扩展——见 §1.5 修正）；64x64 级 13.1s。
- **校验通过**：新进程全清单 **68/68 热**（ocr_det 0.48–0.63s；seal_det 0.65–4.4s——大 mxr 文件 IO 主导，seal 单文件可达 262MB）；清单 43/43 完好（0 缺失、0 摘要不匹配）。校验门 <10s 为原理性命中/未命中分隔（热载 ≤4.4s vs 真编译 ≥78s）。
- 生产采用路径：rc.2 集成 + 全 benchmark 档离线预热（时间预算 ~68 桶 × 1.5-2 倍 skip-bench 成本）→ 后续批次。

## 8. 会话池与生产队列（R04R-08）[已定-设计]

9 态模型映射到真实 mineru server（现状态 PENDING/PARSING/DONE/FAILED/SUPERSEDED + 包装层派生 ACCEPTED/QUEUED/COMPILING/VALIDATING/COMPLETE/TIMEOUT/CANCELLED）；COMPILING 检测=hook 编译事件旁路（首推理 >3s）；有界编译队列+形状分组+超时隔离；会话池证据=会话创建 0.02s ⇒ 池化即缓存预热。禁止 enqueue-as-completion。见 `ROOT04_SESSION_POOL_QUEUE_DESIGN.md`（如实披露：设计未部署）。

## 9. 产品 P0–P5 对照（R04R-09）[第一梯队已定]

同一文档 w04_crosstab_01（7 页），每臂独立进程/已知缓存状态：

| 臂 | 端到端延迟 | 新编译 | 状态 |
|---|---|---|---|
| P0 冷（默认） | 2260.2s | 36 | 隔离空缓存 |
| P1 冷（skip-bench） | **577.5s（−74.4%）** | 36 | 隔离空缓存 + MIGRAPHX_SKIP_BENCHMARKING=1 |
| P2 重启复用 | **35.3s（64.0x）** | 0 | 复用 P0 缓存，服务重启后 |
| PP 生产现状 | **35.3s** | 0 | 生产 421 文件缓存 |

- P0→P1：同 36 个编译，节省 1682.7s ≈ 46.7s/编译（与 §4 benchmarking 因果估计一致）。
- P0→P2：持久缓存跨服务重启 = **主导性产品收益（64x，零重复编译）**；热态 35.3s/7 页 ≈ 5.0s/页。
- PP：当前生产缓存已对本文档提供热行为（昨夜已解析）。
- 口径披露：四臂均为 tier=flash（进程内管线，同一 FIN012 hook/模型/cache_dir）；历史 1659.5s 为 tier=basic（托管引擎——其健康探测握手在隔离 home 失败，引擎本身正常）；层级差异计入 P0 与历史值的差值，不归因性能。
- **未执行（排期披露）**：P3（桶化）待奇偶校验门禁；P4/P5（离线全量预热+组合候选）待 §7 预热补全与 rc.2 集成；71 文档全名册与 W04 320 任务 NOT_RUN 复验排期为后续批次（本轮单文档复验已锁定因果结构）。

## 10. 产品验收预注册（R04R-10）[已定]

T1–T6 目标与反通胀规则（单模型 100x 不得冒充文档级加速等）已在 P0–P5 执行前冻结：`ROOT04_PERFORMANCE_PREREGISTRATION.json`。

## 11. v1.5 三产品目标状态（R04R-11）[已定-诚实]

- OmniDocBench v1.6 全量（1651/1651 页）：**BLOCKED-授权门禁**（fail-closed 保持；独立评审员未指派；A04 包就绪）。
- Layer-2 真实 2B SLM A/B/C/D/E：所有者 GPU 授权已记录，但候选 2B 模型（MiniCPM5-2B/LFM3-1.7B/Qwen3.5-2B）**无 Capability Passport/准入记录** → BLOCKED_ON_MODEL_ADMISSION（M06.6 要求模型准入独立于所有者同意）。本轮未执行、未模拟。
- MinerU RC：1.1.0-rc.1 已交付；clean-install 验证仍 PENDING；本轮性能工件（桶配置/预热脚本/清单）为 rc.2 候选输入 [PENDING rc 更新状态]。

## 12. 最终科学问题回答（汇总）

1. EP 是否实际调用 MIOpen？——**否**（五重独立证据）。
2. 冷路径中 MIOpen Find/调优/内核编译占多少？——**0**（不适用）。
3. MIGraphX 图编译与自身 benchmarking 占多少？——benchmarking ≈ 50.6s + 编译 ≈ 13.1s / 64x64 shape（6 形状均值：benchmarking 53.2s/形状 ocr、42.2s/形状 seal）。
4. 为何持久缓存开启后新文档仍触发编译？——动态形状词汇（det /32 round、rec 裸整数宽度）持续产生新 .mxr 键；缓存本身工作正常（复用已验证）。
5. 离线调优+有限桶+持久缓存能否消除在线重复编译？——对已见/桶内形状**能**（P2=35.3s、零编译、跨服务重启）；桶外新形状仍需一次编译（P1：skip-bench 使文档级冷延迟 −74.4%；注意大形状 skip-bench 仍需 ~95-110s/形状，见 §7 修正）。
6. MinerU 端到端实际加速多少？——本对照文档 **64.0x**（2260.2s→35.3s，持久缓存跨重启）；未计划 miss 时 **3.9x**（2260.2→577.5s，skip-bench）。这是文档级数字，非单模型组件数字。
7. 能否成为可复用 Windows Radeon 开发者工程资产？——机制图谱+预热/校验/剖析脚本+缓存身份契约+清单均为可迁移工件；跨设备发布需按目标机重新资格验核（禁令保持）。

## 13. 证据索引

- missions/FIN012/OWNER_AUTHORIZATION_V16.json；MISSION_ORDER_V1_6_AMENDMENT.md（原文）
- missions/FIN012/evidence/r04r/：V16_AUTH_PREFLIGHT.json、R04R00_HISTORICAL_RECOVERY.json、ROOT04_BACKEND_ATTRIBUTION.json、r04r01_console.log、r04r02_official_doc_extract.md、ROOT04_TUNING_MECHANISM_MAP.md、ROOT04_CACHE_INVENTORY.json、ROOT04_SHAPE_DISTRIBUTION.json、ROOT04_PRODUCTION_BUCKET_CONFIG.json、ROOT04_SESSION_POOL_QUEUE_DESIGN.md、ROOT04_PERFORMANCE_PREREGISTRATION.json、ab/*.json（矩阵）、ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json、ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json、ROOT04_CACHE_MANIFEST.json
- 脚本：scripts/r04r/（probe/attribution/distribution/prewarm/assemble/timing）、deploy/*.ps1
- IJB：scripts/fin001/r04r09_p_arms.py、evidence/FIN001/FIN012_FULL/R04R09_P_ARMS/*.json
