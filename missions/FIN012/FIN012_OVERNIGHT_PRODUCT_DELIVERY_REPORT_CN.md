# FIN012 Overnight 产品交付报告（中文）

生成：2026-12-04 04:52 +0800 · Overnight Mission v1.0（2026-12-03 21:34 → 2026-12-04）

## A. 产品记分卡（结果优先）

| 产品结果 | 实际结果 | 裁决 |
|---|---|---|
| OmniDocBench v1.6 Overall | 未测量（真实授权门禁 DENIED，0 正式页面触碰） | FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION |
| 全量评测覆盖 | 0/1651（阻塞，恢复命令见 OWNER_ACTIONS） | BLOCKED |
| Agent-first 输入 Token 节省 | D vs A：-10.5%（Layer-1 工具级，MiniCPM5-2B 真实分词器） | 已测量（工具级） |
| 证据完整率 | A：0.269 / B：0.156 / C：0.1 / D：0.191 | 已测量 |
| 工具调用/任务 | A：0.0 / D：2.52 | 已测量 |
| 端到端延迟 | A：0.03s / D：0.17s（工具级） | 已测量 |
| GPU-秒/正确任务 | 仅资源代理指标；不虚构成本 | 披露 |
| MinerU RC | 1.1.0-rc.1 HYBRID_ENGINEERING_RC（PROFILE-B） | 已交付候选 |
| FIN-001 集成 Demo | all_located=True，冲突检出 13，跨文档污染 0 | PASS |
| 24h 稳定性 | 未运行；1h 工程门：未运行（— 周期，成功率 —） | 诚实部分 |

## B. 产品结果 A — 质量

正式 OmniDocBench v1.6 被数据使用授权阻塞：真实 gate_use 调用返回 DENIED
（注册表 DRAFT_READY / 无准入记录 / EFFECTIVE_SCOPE_LIMITED≠APPROVED）。
评审员步骤、精确 SHA256、恢复命令：MinerU-ROCm
missions/FIN012/OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md。
今晚测量的是：VLM 功能再资格（继承 11/12+5/5，multi_page 重分类披露）、
W02 合成工作负载转录质量、四档执行真值（W03）。不声称任何正式质量分。

## C. 产品结果 B — Agent-first（Layer-1 确定性四臂）

冻结 320 任务名册（6 家族；dev 202 / confirm 118 按文档切分），
Oracle 摘要绑定；查询仅从字段标签派生（无答案泄漏）。

| 指标 | A 全文 | B 搜索 | C 搜索+读 | D 证据完备 |
|---|---:|---:|---:|---:|
| 已分配任务 | 320 | 320 | 320 | 320 |
| 证据完整 | 86 | 50 | 32 | 61 |
| 完整率 | 0.27 | 0.16 | 0.1 | 0.19 |
| 平均输入 Token | 571.9 | 225.7 | 235.0 | 631.8 |
| P95 Token | 4783 | 1203 | 1264 | 4838 |
| 平均工具调用 | 0.0 | 0.87 | 1.63 | 2.52 |
| 平均延迟 s | 0.03 | 0.06 | 0.11 | 0.17 |

输入 Token 节省（D vs A）：—%。硬约束：跨文档污染 673 次、失败读 0 次（逐臂见 JSON）。
Layer-2（真实 2B SLM）未获物理实验授权，未运行；Layer-1 数字不得
冒充 SLM 收益。

## D. 产品结果 C — RC

RC 1.1.0-rc.1（HYBRID_ENGINEERING_RC）：manifest/Profile 矩阵/API 契约/
部署与回滚指南/9 个部署脚本（评测脚本对授权 fail-closed）/SBOM 种子/
消费者交接草稿。四档执行图 FINAL：3/12 单元 PASS，AMDGPU EP 活动 False。

## E. 科研进展

- W02 材料发现：契约模型单页/轮转录边界（<|txt_contd_src|>）；A12 multi_page 重分类 AMBIGUOUS_PAGE1_ONLY；控制器改为按页协议；原 max_context 失败场景红转绿（C3 coverage 1.0）。

| 文档 | 页数 | A cov | B cov | C2 cov | C3 cov | C3 fields |
|---|---:|---:|---:|---:|---:|---:|
| w02_bankflow_32p | 32 | 0.0 | 0.5 | 0.688 | 1.0 | 1.0 |
| w02_contract_16p | 16 | 0.0 | 0.5 | 0.812 | 1.0 | 1.0 |
| w02_contract_64p | 64 | 0.0 | 0.5 | 0.781 | 1.0 | 1.0 |
| w02_crosstab_08p | 8 | 0.125 | 0.5 | 0.375 | 1.0 | 1.0 |
| w02_invoice_01p | 1 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| w02_max_context_04p | 4 | 0.25 | 0.5 | 0.5 | 1.0 | 1.0 |
| w02_statement_02p | 2 | 0.5 | 0.5 | 1.0 | 1.0 | 1.0 |
| w02_statement_08p | 8 | 0.125 | 0.5 | 0.75 | 1.0 | 1.0 |

- ROOT-01 真实输入复现探针与 ROOT-02 阶段归因探针：见 evidence/FIN001/FIN012_FULL/W06_ROOT/（今晚有界执行）。
- ROOT-03 补丁仍未编译（无本地 MIGraphX 构建环境）。

## F. 稳定性

1h 工程门：未运行；周期 None；成功率 —；P50 —s。8h/24h 未运行（需机主值守窗口）。

## G. GitHub 交付

见 RC_SEAL 与 git log fin012-overnight-*（两仓）。夜间 GitHub 间歇不可达时本地提交即检查点，恢复后推送并核对远端 HEAD。

## H. 待决事项（仅机主/评审员）

1. OmniDocBench v1.6 数据使用批准（OWNER_ACTIONS 文档三轴）。
2. 独立评审员指派（A04 包就绪）。
3. Layer-2 SLM 物理实验授权。
4. 8h/24h 稳定性窗口。
5. ROOT-03 上游贡献路线。

## I. 恢复指令

OVERNIGHT_RESUME.md（MinerU-ROCm missions/FIN012/）。