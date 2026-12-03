# FIN01.2 Continuation Amendment v1.2 — Post-remediation Integrity Closure

继续当前 PLATFORM_REVISION_2 的物理重新验核，保留所有现有任务与证据，不重新启动整个 Mission。

完成当前 ONNX Component Battery、VLM Requalification 和 TC05 后，额外执行以下强制修复。

## A01 — Financial Amount Oracle Integrity

修复 vlm_content_oracle.py 中 digits-only canonicalization 和 substring matching 造成的财务金额误判。

使用 Decimal、严格数值边界、正负号、币种、单位及字段绑定。

必须增加负向回归测试：

- 1234.56 vs 123456。
- 100.00 vs 1000.0。
- 500.00 vs -500.00。
- 100.00 vs 2100.00。
- 相同金额出现在错误字段。
- 相同金额出现在错误币种。
- 表格中的金额行列错位。

确保合法格式转换得到正确接受，而数值语义变化必须被拒绝。

## A02 — Independent Content Oracle Hardening

修复 scenario_verdict() 中可能出现的：

- Empty oracle PASS。
- Vacuous truth PASS。
- SERVER_TRUNCATION PASS。
- UNKNOWN_FINISH PASS。
- 表格结构错误但单元格存在时的 PASS。
- 多页文档只命中一个关键词时的 PASS。

每个场景必须定义明确、非空且适用的独立 Oracle。

验证完整表格行列、关键单元格坐标、公式语义、多页文档覆盖及输出完整性。

增加 Mutation Tests，主动删除关键字段、修改金额、交换表格行列、截断页面，证明评测器能够检测真实错误。

## A03 — Strict HIP Residency Closure

当前 m03_3_residency 判定仍不足以证明完整 VLM GPU 驻留。

使用已经安装的 C++ 工具链及锁定的 llama.cpp 源码，补齐：

- Vision Encoder GPU placement。
- mmproj GPU placement。
- All required LLM layers GPU placement。
- KV Cache Backend。
- Actual HIP kernel execution。
- Current-platform CPU/GPU differential。

必须让上述证据参与正式 Gate 判定。

缺少任何必要证据时，FULL_GPU_RESIDENCY 不得 PASS。

完成源码构建候选版与官方 prebuilt 的独立对照；未经验证不得自动替换正式运行配置。

## A04 — Governance Closure

当前 OmniDocBench v1.6 授权加载器仍返回 DENIED。

完成独立评审所需的材料，申请真实授权。

不得绕过现有 fail-closed gate。

在正式授权生效前，继续使用合成文档执行全部可独立完成的工程任务。

## A05 — State and Evidence Hygiene

同步更新两个仓库的：

- HOST_REMEDIATION_STATE.json。
- HOST_REMEDIATION_RESUME.md。
- BLOCKERS.md。
- MISSION_STATE.json。
- TASK_LEDGER.md。
- EVIDENCE_INDEX。

清理已经过时的 active blocker 和 reboot-pending 状态，但保留历史记录。

核查仓库中提交的编译产物、exe、obj、CMakeCache、安装日志及构建目录。

应保留可复现源码、必要构建证据和工件哈希；不必要的构建缓存与二进制产物通过正常后续提交移除，并加入适用的 .gitignore。

检查日志及编译工件是否包含本地绝对路径或敏感身份。

禁止自行重写 Git 历史。

## A06 — New-platform Root Cause Closure

对新旧驱动下三个 ONNX 故障进行受控比较。

如果故障仍然存在，立即进入原 P2 源码级根因攻克。

如果故障消失，必须复验模型身份、输入形状、EP DLL、节点归属和数值等价性，才能确认驱动升级产生的实际影响。

完成 A01–A06 后继续原 FIN01.2 Continuation Order v1.1。

唯一通用文档质量 Benchmark 仍为全量 OmniDocBench v1.6。

所有正式预测必须由最终冻结的新平台候选配置重新生成。

真实证据优先于 PASS 数量。
