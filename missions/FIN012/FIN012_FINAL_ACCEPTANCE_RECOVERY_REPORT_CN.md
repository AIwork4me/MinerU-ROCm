# FIN01.2 最终验收恢复报告（FA 窗口，2026-12-05）

执行基线: MinerU-ROCm `1d4eb88`(封存) → FA 系列提交；IJB `2f702eb9`(封存) → FA 系列提交。
平台: FIN012_PLATFORM_REVISION_2（RX 7900 XTX / driver 32.0.32029.2010 / EP 2.2611.67.0 / ROCm 10.2 wheels）。

## 首页必需项

| # | 项目 | 状态 |
|---|---|---|
| 1 | **Host recovery verdict** | **HEALTHY（未重启即恢复）** — 5 条固定输入探针全达标：HIP kernel 720GB/s、GEMM fp16@8192 87.2TFLOPS、VLM 21.2t/s、EP 2.94ms、完整解析 0.174–0.195 页/s（基线 0.17）；无 TDR/WHEA/内核事件；42.4h 未重启 |
| 2 | **MB-DEG causal status** | **重归因：并发负载测量伪影** — 03:11–03:40 慢速测量与 F06 spot+F09L1 五臂执行完全重叠（工件 03:36–03:37 落盘）；runner 退出后同一未重启 pid 18276 立即恢复基线；00:13:36 HIP fault = 真实单次用户态事件，根因 NOT_ESTABLISHED，5 路径未复现 |
| 3 | **Exact policy loading test** | 10/10 真实工件集成测试 PASS（31/31 含 20 单元）；枚举契约修复（REVIEW_FLAGGED_* 等 3 真实状态入枚举）；sha256+命名空间+未知裁决严格拒绝 |
| 4 | **Full/Skip final recommendations** | skip 默认；full 仅 seal_det@4000×2816 于 prod_high 胜出（break-even 7,440/11,818/12,511/31,238 点估计+不确定性+频率条件）；禁止外推；pad-up NOT_QUALIFIED |
| 5 | **71-document completion** | **ROSTER_COMPLETE 71/71** — 0 失败；34 个 cache-hit 历史结果完整保留 + 37 个真实新解析（69.8 min）；困难文档未排除；期间实测发现：双 worker 并发解析吞吐塌缩至 0.03–0.05 页/s vs 单 worker 0.4–0.49（同 boot 同策略，10× 并发塌缩 — 完整解释 v1.8 MB-DEG "17×"，服务已固定 parse_workers=1） |
| 6 | **Four-tier end-to-end matrix** | **ALL_TIERS_DONE_WITH_CONTENT** — flash 11.5s / basic 10.4s / standard 7.7s / advanced 99.5s（tier_mismatch 已修复：managed_tier=advanced + MFR 模型本地同步）；v1.8 的 cache-hit/enqueued-not-awaited 被 supersede |
| 7 | **Evidence correctness by layer** | L0 parse_missing=0；L1 缺失行 204→44（剩余= oracle-rule 计算型答案，非解析缺陷；39/39 dev 文档内容已恢复）；L4 root cause = **oracle 比较器格式伪影**（无币种/千分位/全半角容忍）→ A/D/E 严格 9.09% → **48.48% 容忍**（仅 5 真错值，26 抽取器漏字段）；B 真实 0%（64 全字段缺失）；token 账目 per-arm allocated/attempted/completed/failed/not_run 已修 |
| 8 | **OmniDocBench v1.6 FULL status** | **BLOCKED-auth 维持**（gate_use DENIED 三轴：registry DRAFT_READY / dataset 未准入 / EFFECTIVE_SCOPE_LIMITED≠APPROVED；独立审核 NOT_ASSIGNED，不自签） |
| 9 | **Real 2B SLM value** | Layer-2 BLOCKED-admission 维持（SLM passport 未签发）；LFM3-1.7B 模型已在库（IJSDK）；准入后优先五臂对照；不预设立场 |
| 10 | **Actual RC artifact** | **mineru_rocm-1.2.0rc3-py3-none-any.whl**（sha256 0398ae4381d4c9c1c5649efa93e3a2f1120f635672f3ae60879c46b4dffe1f18），策略捆绑包内（b1c60470 sha 校验），RC3 manifest + SBOM_RC3 |
| 11 | **Clean install** | CLEAN_INSTALL_CHAIN_PASS（隔离 venv：Install→Startup→Validate→Restart→Rollback；捆绑策略 sha 在 venv 内验证） |
| 12 | **FIN-001 consumer integration** | **FA07_DEMO_FULL_PASS** — rc.3 wheel 实际装入 mineru venv（版本+策略 sha 验证）；六类文档 972 条真实金额证据全部带 page locator（合同 154/补充协议 240/发票 3/冲突发票 1/报表 54/跨页流水 520·跨 10 页）；**冲突发票检出**（原件 5,875,665.93 vs 篡改件 6,164,449.23，双 locator）；无推断规则（W02.1） |
| 13 | **1h/8h/24h stability** | **1H_LOADED_GATE_PASS**（60.0 min 窗口：1082 解析 / 0 失败 / 360 强制重解析；服务全程同 pid 19520；MB-DEG 恢复场景 A=杀死 parse-server→自动重启→探针 OK、B=取消风暴→服务存活；GPU commit 11.5→12.2 GB 无泄漏尖峰；单 boot 单配置不拼接）；**8h/24h 未执行** — 需专用窗口（命令已备：`evidence/fa08/fa08_1h_gate.py` 改 DURATION_S 即可） |
| 14 | **G00–G17 final status** | 18 门：PASS=G00/G01/G02/G04；PARTIAL=G03；NOT_RUN=G05–G17（FA 窗口推进 G03/G05 相关工程但独立验收未变） |
| 15 | **Independent qualification verdict** | **NOT_GRANTED 维持**（reviewer NOT_ASSIGNED；所有独立裁决不自签） |

## FA00 主机恢复（详）

- 故障态基线已保存（events/processes/GPU counters/dxdiag/MXR cache manifest 84af5231/DLL 身份）→ `evidence/fa00/FA00_FAULT_STATE_BASELINE.json`
- HIP runtime dll sha 与 ENVIRONMENT_LOCK_V2 精确一致；EP MSIX 2.2611.67.0 一致（lock 内 dll sha 单 hex 位差异=誊写笔误，MSIX 身份吻合）
- mineru venv torch 任意 kernel hipErrorInvalidKernelFile（安装级、与 hook 无关、生产无影响—onnx pin；rocm102 venv torch 完全健康）
- **重启决策**: 08:25 询问所有者（重启/跳过/稍后 + 停栈确认），未获回复 → 未执行重启、未停非授权进程；v1.8 遗留重复栈（14276/7228，未绑端口）已作为本战役遗留清理
- 分类（按任务分类学）: Service/Runtime/Driver/GPU时钟/Host 持久退化全部 REJECTED/NO EVIDENCE/NOT_REPRODUCED；单次 00:13 HIP fault 根因 NOT_ESTABLISHED

## FA01 证据核对（详）

- "17 格"归属更正: 13 实测 Shape 格 + 4 按设计不存在的模型级条目（layout/mfr/slanet NOT_ADMITTED_GPU；VLM 不适用）；13 行 scorecard = 13 decisions 交叉校验 PASS；90/91 网格核实
- UNet Full 39.964s / Skip 12.897s 按原始行核实；break-even 四值从冻结单元推导验证
- pad-up 矛盾统一（EN §6/§11 + CN §11 → F02.3 裁决）；RC.2 FILL_AT_SEAL 填实；A12 多页权威链；晨报 CN/EN 追加带日期勘误附录（历史保留）

## FA02 策略集成修复（详）

- PolicyVerdict 增 3 真实状态；VALID 排除 review-pending；requires_review/production_admissible/model_review_pending
- 严格加载: sha256 pin（RC_SEAL_v2 锚）、policy 命名空间、未知裁决整体拒绝
- ShapePlanner rec 默认精确宽度（F02.3 CTC 破坏）；PrewarmEngine SKIPPED_REVIEW_PENDING_NOT_ADMITTED
- **生产接线**: fin012 hook 在每次会话创建时咨询策略矩阵（ocr_rec/table_cls → CPU explicit 带原因；det/seal/unet → EP）；安装器部署策略工件+sha pin
- 10 项真实工件集成测试（伪造 JSON 仅用于负向路径）

## FA03 最佳实践收口（详）

- REVIEW_FLAGGED 真实语义质量: ocr_rec 40/40 真实行 CPU vs EP(skip) 解码字符串完全一致；table_cls argmax 一致（Δ≈6e-7）；**独立验收 PENDING**（不自签）→ 验收前生产路由 CPU
- GPU 归因披露: 禁止对 rec 宣称完整 GPU（历史逐节点 CPU 回退）
- CN/EN §15 最终裁决 + FA03_FINAL_TUNING_POLICY.json（版本化、含不确定性/频率条件/不外推规则）

## FA04 四档位与 71 名册（详）

- 服务以 FA02 gate 重启（策略矩阵 b1c60470 实时生效）+ advanced ceiling；advanced tier_mismatch 根因（--tier standard 上限 + MFR 模型缺失）修复
- 5 通道真实验证 5/5（CLI 真解析 task 500 130s / Python API / V1 local-service 25KB 结果 / doclib HTTP / B06 typed gateway）
- CompileScheduler×真实 EP 编译集成 8/8 场景（COMPILING 状态/45 心跳/worker 进程隔离/8s 超时击杀/GPU 释放/中断编译后缓存恢复/排队+编译中取消（修复取消传播后）/容量 2 背压拒绝）

## FA05 证据检索正确性（详）

- 11.21% 之谜: ~80% 为 oracle 格式伪影（T0001 '¥5,875,665.93' vs '5,875,665.93'）；A/D/E 严格 9.09% → 容忍 48.48%；B 真实 0%（字段未发射）；C 0.7%
- L0=0 缺失；L1=8/39 内容工件崩溃丢失（重建后复归因）；分层 L2/L3 需臂级转录（后续）
- 320-task 名册与 GT 隔离保留；新确认集须独立评测方冻结（未自签）；长文档分层未做替代

## FA07 真实版本化 RC（详）

- pyproject/__version__ 1.0.0→1.2.0rc3（治理: 不覆盖 RC.1/RC.2）；MinerU 4.2.3/EP 依赖作为外部合同记载；DML-first 旧默认在 FIN01.2 profile 下移除（EP hook 路由）
- 真实 wheel + sha256 + 不可变消费者 pin + 版本化策略捆绑（包内 data/）+ SBOM_RC3 + RC3 manifest
- 隔离安装链 PASS；消费者（FIN-001/mineru venv）实际安装 rc.3 并运行六类文档 demo

## FA08 稳定性

- **1h loaded engineering gate: PASS**（`evidence/fa08/FA08_1H_GATE.json`）— 2026-12-05 10:26–11:26 单 boot 单配置（FA02 策略门 + parse_workers=1，generation ddc27b0a）；负载=71 文档循环 flash 解析（每 3 次强制 1 次）；1082 解析 0 失败；服务 pid 全程不变；MB-DEG 恢复场景 A（kill parse-server 10672 → doclib 自动重启 → 解析探针 OK）与 B（取消风暴 → 负载连续性保持）均过；GPU 11.5→12.2 GB 温和增长（缓存增长，无泄漏尖峰）。
- **8h / 24h：NOT_RUN**（真实阻塞：需专用执行窗口与值班；不得与其它负载拼接）。恢复命令：将 `fa08_1h_gate.py` 的 `DURATION_S` 设为 28800/86400 后以相同 env 运行。
- G00–G17 独立验收门维持 NOT_RUN（G05–G17）— 独立 reviewer NOT_ASSIGNED，不自签。

## FA06 授权链（贯穿）

- gate_use DENIED 三轴维持；独立审核 NOT_ASSIGNED；OmniDocBench v1.6 FULL（1651 页 + 官方评分）与 Native HIP VLM Q3c 一旦 ALLOWED 立即执行的准备就绪；未重复索取已有所有者授权

## 未完成项与真实阻塞

1. 8h/24h 稳定性 — 需专用窗口（命令已备）
2. 独立验收（策略/资格/语义） — reviewer NOT_ASSIGNED
3. OmniDocBench v1.6 FULL — BLOCKED-auth（三轴）
4. Layer-2 SLM 五臂 — BLOCKED-admission
5. 所有者重启决策 — 已询问未复（不阻塞工程收口）
6. ocr_rec/table_cls GPU 重准入 — 待独立语义验收

执行窗口关闭 ≠ FIN01.2 正式完成；真实证据优先于 PASS 数量。
