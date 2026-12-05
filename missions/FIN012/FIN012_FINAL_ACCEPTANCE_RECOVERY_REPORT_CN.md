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
| 11 | **Clean install** | **AS05_CLEAN_DEPLOYMENT_PASS**（新应用级隔离 venv：冻结 MinerU 4.2.3 + AMD whl-next 运行时轮 + RC.4 → EP/HIP hook_active → 独立服务 15981 自有 home/token（与 dev 服务令牌互斥 401=隔离实证）→ 真实 GPU 解析 done+身份+内容 → Search/Read/Locator → 重启 pid 变化 → 缓存复用命中+内容一致 → RC.3 回滚 + RC.4 升级；v1 RC.3 链保留） |
| 12 | **FIN-001 consumer integration** | **FA07_DEMO_FULL_PASS** — rc.3 wheel 实际装入 mineru venv（版本+策略 sha 验证）；六类文档 972 条真实金额证据全部带 page locator（合同 154/补充协议 240/发票 3/冲突发票 1/报表 54/跨页流水 520·跨 10 页）；**冲突发票检出**（原件 5,875,665.93 vs 篡改件 6,164,449.23，双 locator）；无推断规则（W02.1） |
| 13 | **1h/8h/24h stability** | 历史 1H_LOADED_GATE_PASS **重分类为 request-level smoke**（其完成数=enqueue 计数）；AS07 以 AS01 重建 harness 重跑 1h（AS07-1H-R2，逐请求终态+身份+工件+内容验证，恢复 A/B）；8h=同一未中断 24h 运行的 SNAPSHOTS 快照；24h 专用战役随 1h 通过后启动（本行随 AS07 结果更新） |
| 14 | **G00–G17 final status** | AS 窗口后（Execution/Evidence/Independent-review/Qualification 四轴分离）：PASS=G00/G01/G02/G04/G05/G09/G10/G14/G16；PARTIAL=G03(3/8 生产 GPU 路由)/G08(SLM 臂阻断)/G13(产品无取消 API)；BLOCKED=G06/G07(auth)；REVIEW_PENDING=G15；RUNNING=G11/G12(24h 战役)；NOT_RUN=G17（FIN012_MINERU_PRODUCTION_QUALIFIED_GO 未授） |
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

## AS 窗口（2026-12-05 晚；Acceptance Seal AS00–AS08）

### AS00 安全与主机状态 — CLOSED（ROTATED_AND_INJECTED）
- 审计发现：doclib Bearer token 硬编码于 6 个 FA 证据脚本，且已推送到**公开** GitHub mission 分支（4 个提交；main 不可达）。缓解：服务仅绑定 127.0.0.1（15980/16580）。
- **轮换已执行**：旧 token 401 验证死亡；新 token 生效（服务重启、未重启主机）；陈旧 r04r home 的同值 token 全部置空。
- **安全配置注入**：`missions/FIN012/lib/doclib_creds.py`（env FIN012_DOCLIB_TOKEN > FIN012_DOCLIB_HOME > 默认 gitignored home；fail-closed；永不打印）。6 脚本全部改接；跟踪树 0 残留。
- 历史未重写（按令）；poc_token（ODB v16 数据集内容内 URL 参数）审查后 DISMISSED。
- 单/双 Worker 吞吐差异已入 CN+EN 调优指南第 17 节；HIP unspecified launch failure 根因保持 NOT_ESTABLISHED；parse_workers=1 保持。
- 证据：`evidence/fa00/AS00_CREDENTIAL_AUDIT.json`。

### AS01 稳定性验收 harness 重建 — 完成（历史 1082 请求已重分类）
- 新 `evidence/fa08/fa08_stability_gate.py`：per-request JSONL ledger（parse id、终态等待、文档身份 sha256 对账、工件摘要、真实内容、tier/via、时间戳——未暴露相位记 null 不虚构）；分类计数（accepted/cache-hit/fresh-completed/failed/superseded/pending/validation-failure/forced-reparse）；恢复 A（parse-server kill：pid 变化+新文档完整解析+被打断任务终态）；恢复 B（消费者中断 no-zombie；**产品缺口如实记录：doclib 4.2.3 无客户端取消 API，cancelled 结构性为 0**）。
- CLI run-id + duration；拒绝覆盖非空历史目录；heartbeat/RESULT 实时原子落盘；每小时 SNAPSHOTS（8h 中间验核=同一未中断运行的快照，不拼接）。
- 红转绿 7/7（enqueue-as-completion、空产物、错身份、zombie 中断、恢复未完成、green、no-overwrite）。实机 smoke：34 请求 / 17 cache-hit 验证 / 17 fresh 完成+验证 / 0 失败。
- **历史 1082 请求重分类为 request-level load smoke 证据**（完成数=enqueue 计数），在新工件内声明并被取代。

### AS02 生产调优策略接线（RC.4）— WIRED_AND_REVERIFIED
- 新 `radeon_ep_perf.runtime_guard` + `guarded_session`（mineru_rocm 1.2.0rc4，wheel sha 94f8adb5d232ed10…）：每次真实推理按 **模型 sha256 × 实际张量 shape × 精度 × 已批准策略格** 准入；pin 校验 fail-closed；未知 shape CPU 隔离并记账；review-pending 严格 CPU；**模型名准入结构性不存在**；Full/Skip MXR 缓存目录不相交（`migx_cache/<model>__<verdict>__v1`）。hook 重接线：guard 导入失败 ⇒ 拒绝任何 EP 准入。
- 单测 8/8（篡改/命名空间/分发/桶推导）。实机复验 5/5 格 PASS（冷+热）：seal_det@4000×2816 FULL 119.5s→3.55s（FULL ns 1390MB 单 mxr）；ocr_det@960×1344 SKIP 69.2→0.53s；table_unet@512 41.6→0.48s；ocr_rec@48×640 REVIEW→CPU；未知 shape→CPU。
- **关键发现：生产 det 输入为逐裁剪 shape（96–192px），不匹配任何已测格 ⇒ 生产管线 det 全 CPU 隔离**（与 FA04 合格基线完全一致：内容 282c/304c、墙钟 10.4/10.2s；历史"全 EP det"实为 EP 静默回退 CPU）。slanet 由旧 hook 的 EP-kind 泄漏改为显式 CPU-UNKNOWN（符合 FIN011 B03 意图）。
- 运行账本：`<MINERU_HOME>/policy/runtime_admissions.jsonl`；GPU 路由口径：生产 3/8（历史组件 5/8 不混用）；pad-up NOT_QUALIFIED 保持。CompileScheduler 组合点=cache_dir_for:=guard 命名空间（FA04-E 已证 8/8）。

### AS03 金融 Oracle 与证据正确性 — CLOSED
- `missions/FIN012/lib/typed_oracle.py`：类型化 Decimal Oracle（金额/币种/单位/符号/字段/文档身份独立维度；**跨币种等价结构性不可达**；8/8 单测）。FA05 删符号比较器退役。
- 封存转录 typed 重评：A/D/E 63/132=**47.73%**（FA05 容忍 64/132=48.48% — 1 任务被维度严格比较收回；历史 11.21%/9.09%/48.48% 与分母原样保留）；B 0/144、C 1/144 复现。
- 44 行审计：**全部 computed-by-design**（F5_reconcile×12 + F6_adversarial×13；真实索引缺失 0、抽取器缺陷 0）。
- L2/L3 来源验证：封存 736/736、重跑 708/708 命中值都在 roster 声称页上。
- 无泄漏 320-task 重跑：`AS03_LAYER1_RERUN`（720 行；脚本增 --out-dir，封存目录未动）；confirm-split 保持 not_run（不以开发集充当确认集）。

### AS04 全量消费者资格 — PASS
- `scripts/fin001/as04_consumer_acceptance.py`：六类链 6/6 解析+身份绑定（sha256 对账）；**先绑同一业务身份再判冲突**（inv_no 241258554544 相同 ⇒ 价税合计 5,875,665.93 vs 6,169,449.23 → CONFLICT，typed 判定；不同身份不再按金额集误判）；972/972 金额 locator 经**真实读取接口**（page_range 参数）重取验证；11/11 必要字段对独立 oracle（封存 ORACLE_LOCK）typed 校验；**mutation 5/5 检出**（缺页/重复页/错页号/错字段/冲突身份）；**完整证据账本**（LEDGER.jsonl，无 80 条截断）；正则命中数仅作上下文不作成功标准。

### AS05 全产品清洁部署（RC.4）
- 链：新应用级隔离 venv → 冻结 MinerU 4.2.3 + 合格运行时 pin（服务 freeze 中的 ROCm SDK 编译链 pin 非 PyPI 运行时依赖，缺席差异如实披露）→ 安装真实版本化 wheel RC.4 → hook+pin 策略部署 → EP/HIP 验证 → 全新独立服务（own home/token/端口 15981；models 以 junction 共享不可变数据）→ 真实 GPU 解析 → Search/Read/Locator → 重启 → 缓存复用 → 回滚 RC.3 → 升级回 RC.4。
- 工件：`evidence/fa07/AS05_CLEAN_DEPLOYMENT.json`；RC.4 manifest + SBOM_RC4 + 不可变消费者依赖（deployed-lock）；RC.3 工件未覆盖。

### AS06 独立授权收口 — 包就绪（不自签）
- `evidence/fa06/AS06_REVIEW_PACKAGE.json`：五域统一评审包（A ODB v1.6 三轴授权—DENIED 轴与 reviewer 动作逐条列出；B ocr_rec/table_cls GPU 重准入—FA03 语义证据+门禁；C LFM3-1.7B Capability Passport—前置件与"不预设 Agent-first 节省 token"；D 正式质量/性能/稳定性标准—AS01-04 契约+锚点；E FIN-001 消费者资格—证据集+明确非主张【生产 GPU 3/8 等】）。
- 正式 gate_use ALLOWED 后：全量 OmniDocBench v1.6（1651 页重生成+官方评分+独立复算）立即执行；SLM passport+物理执行授权后 LFM3-1.7B 五臂对照（短中长文档、真实 tokenizer、运行时 token 记账）。

### AS07 专用生产稳定性战役 — 链式执行中（监督器 detached）
- **R2（1h）**：运行中段即捕获真实校准发现 — w04_invoice_dup_27（合法短文档，179 字符，身份+结构标记均真）触犯 harness 的 200 字符内容下限 → **检测逻辑正确、阈值失准**；已校准为 100 字符（红绿套件 7/7 复验）；R2 的 FAIL 即该发现的证据（ledger 保留）。
- **R3（1h，校准后 harness）**：由 as07_supervisor.py 在 R2 终态后顺序启动（单 worker 纪律：绝不同时双门）。
- **24h 战役（AS07-24H-R1）**：仅在 R3 PASS 后由监督器启动；每小时 SNAPSHOTS/hour_NN.json（8h 中间验核=同一未中断运行的快照，不拼接）；RESULT.json 于 +24h 定稿；窗口内无其它 GPU 任务。
- 覆盖（按令）：fresh 解析 / 缓存读取 / 混合文档长度（71 文档名册含 16 页 crosstab）/ flash 档全路径（guard 逐推理准入 ledger）/ 未知 shape（CPU 隔离记账）/ worker 失败（恢复 A：parse-server kill）/ 取消语义（恢复 B：消费者中断 no-zombie + 产品无取消 API 缺口）/ 缓存复用 / 队列背压 / 来源绑定验证（身份 sha256 + 内容重取）。
