# FIN01.2 Continuation Order v1.1
## Platform Closure, Evidence Integrity, Official Quality Alignment & Full Production Qualification

---

# 0. Owner Directive

你现在担任本任务的 Principal AI Infrastructure Engineer、ROCm Software Engineer、Document Intelligence Architect、Performance Engineer 和 Release Engineer。

继续执行原始 FIN01.2 Mission，在 Windows + AMD Radeon RX 7900 XTX + ROCm 10.2 平台完成 MinerU 的完整适配、官方质量对齐、Agent-first 能力验核和生产级稳定性验证。

本次为原 Mission 的正式续执行指令。

原 Mission 中未被本指令明确修改的技术要求、质量门禁、授权约束、独立验核要求和工程治理规则全部继续生效。

## 0.1 Explicit Machine Owner Authorization

机器所有者现明确授权解除以下两个阻塞项：

### MB-005 — C++ Toolchain Installation

授权在目标 Windows 物理主机上安装、配置和验证：

- Visual Studio 2022 Build Tools。
- MSVC v143 C++ x64/x86 Toolchain。
- Windows SDK。
- CMake。
- Ninja。
- Clang / LLVM。
- ROCm HIP C++ 编译所需的官方开发工具。
- llama.cpp、MIGraphX 和相关最小复现所必需的构建依赖。

允许执行必要的管理员级安装操作。

### MB-010 — Official AMD GPU Driver Upgrade

授权将 AMD Radeon RX 7900 XTX 的驱动升级至 AMD 官方 ROCm 10.2.0 Compatibility Matrix 所要求的正式驱动版本。

当前已核查的官方目标版本为：

AMD Software: Adrenalin Edition 26.11.2。

必须在实际安装前重新核实 AMD 官方发布页面、目标设备支持范围、驱动包签名及版本身份。

授权范围包括：

- 从 AMD 官方渠道下载适用驱动。
- 安装官方驱动。
- 执行必要的系统重启。
- 验证安装结果。
- 修复由驱动更新引起的应用级运行时兼容问题。
- 在安装失败时执行事先准备好的安全回滚流程。

对于上述两项明确授权的操作，不需要重复向机器所有者申请相同权限。

但本授权不包括：

- Windows 操作系统升级、降级或重装。
- BIOS / GPU Firmware 刷写。
- 删除其他 Mission 的运行环境或证据。
- 禁用 Windows 安全机制。
- 使用来源不明或未签名驱动。
- 修改其他 GPU 实验的历史身份。
- 未经批准的外部服务或数据传输。
- 绕过 IJEVAL 的独立物理实验授权。
- 自行批准生产发布。

如果系统权限、远程连接或安装程序需要所有者实际交互，必须记录具体阻塞，并提供明确的操作指令。

不得假装已经完成无法执行的系统操作。

---

# 1. Resume Existing Mission — Do Not Restart

从以下已有远端分支继续：

## Primary Repository

https://github.com/AIwork4me/MinerU-ROCm

Branch:

`mission/mineru-windows-gfx1100-rocm102-production-rc`

已知基线：

`a725fb966d3894f5e2947fc56d6c1f86ea0f1b32`

## Consumer Repository

https://github.com/AIwork4me/Inclusive-JobBot

Branch:

`mission/fin012-mineru-production-qualified-integration`

已知基线：

`e63ee98dc002de213358bfb3281427f6ad8cbee1`

首先核查实际远端 HEAD、最新提交和未完成工作。

如果分支已经存在后续合法提交，从最新可验证状态继续，不得强制回退至上述基线。

读取：

- AGENTS.md。
- MISSION_ORDER.md。
- MISSION_STATE.json。
- TASK_LEDGER.md。
- BLOCKERS.md。
- ENVIRONMENT_LOCK.json。
- MODEL_LOCK.json。
- EVIDENCE_CONTRACT.json。
- ACCEPTANCE_CRITERIA.json。
- GPU_EXECUTION_PLAN.json。
- DATA_USE_AUTHORIZATION.json。
- BENCHMARK_ROSTER.json。
- MINERU_EXECUTION_MAP.json。

保留全部历史实验结果、失败证据及原始判决。

不重新执行与当前变更无关、且已经具有可靠证据的 CPU-only 工作。

但是，驱动、运行时、编译器或模型配置变化后，所有受影响的物理资格认证必须重新执行。

---

# PRIORITY 0 — Platform Closure & Authorized Host Remediation

## P0.00 — Pre-change Safety, GPU Lease & Recovery Preparation

在任何系统级修改之前，完成以下工作：

### A. GPU ownership

检查当前物理 GPU 的实际占用，包括：

- IJ-SLM。
- IJ-NANO。
- IJ-H2。
- IJEVAL。
- FIN01.2。
- llama-server。
- MinerU managed workers。
- 其他 Python/HIP/GPU 进程。

必须遵循仓库已有的 GPU Lease 和执行授权机制。

如果其他任务正在使用 GPU：

- 不得强行中断。
- 不得直接 kill 其他 Mission 的进程。
- 不得在运行中的实验期间升级驱动。
- 先保存本 Mission 状态，并继续可独立完成的 CPU-only 工作。

获得合法维护窗口后执行环境升级。

### B. Environment snapshot

完整保存升级前的平台身份：

- Windows OS Edition / Build。
- GPU PCI Vendor / Device ID。
- gfx1100。
- DXGI LUID。
- AMD Driver Version。
- ROCm Version。
- HIP Runtime。
- WinML Version。
- AMDGPU EP Version。
- MIGraphX Version。
- ONNX Runtime。
- Python。
- PyTorch。
- llama.cpp。
- 已加载 DLL。
- 现有工具链。
- 相关环境变量。

记录所有关键工件 SHA256。

区分系统级环境与各 Mission 的应用级隔离环境。

### C. Recovery preparation

完成：

- 关键配置备份。
- 现有驱动包的可用回滚来源确认。
- 可行时创建系统还原点。
- 检查可用磁盘空间。
- 确认管理员权限。
- 检查远程 SSH / VS Code / RDP 恢复路径。
- 保存两仓库未提交工作。
- Push 当前合法 checkpoint。
- 核实 local HEAD 与 remote HEAD。

不得将系统还原点视为唯一恢复保障。

### D. Reboot resume

创建持久化恢复文件：

`missions/FIN012/HOST_REMEDIATION_RESUME.md`

以及：

`missions/FIN012/HOST_REMEDIATION_STATE.json`

明确记录：

- 当前阶段。
- 已完成安装。
- 下一条执行命令。
- 待执行验收。
- 重启后的恢复入口。
- 回滚路径。
- 当前 Git commit。

必须确保即使重启导致 Codex 会话断开，也能在新会话中准确恢复。

不得依赖当前聊天上下文作为唯一状态存储。

### Deliverables

- HOST_PRE_CHANGE_SNAPSHOT.json
- HOST_REMEDIATION_PLAN.md
- HOST_REMEDIATION_STATE.json
- HOST_REMEDIATION_RESUME.md
- HOST_ROLLBACK_PLAN.md
- GPU_MAINTENANCE_LEASE.json

---

## P0.01 — Resolve MB-005: Install Complete C++ Toolchain

机器所有者已经授权此项安装。

必须实际执行，不接受仅生成安装说明。

### A. Toolchain discovery

首先检查已有安装，避免重复安装和破坏现有环境：

- vswhere。
- Visual Studio Installer。
- cl.exe。
- link.exe。
- MSBuild。
- Windows SDK。
- cmake。
- ninja。
- clang。
- clang-cl。
- HIP 编译工具。

使用官方安装渠道，优先采用 Microsoft Visual Studio Installer 或官方 winget package。

### B. Install Visual Studio 2022 Build Tools

可采用以下命令作为安装起点，必须先核对实际 package ID、安装状态及兼容版本：

```powershell
winget show --id Microsoft.VisualStudio.2022.BuildTools --exact
```

安装示例：

```powershell
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --source winget --accept-package-agreements --accept-source-agreements --override "--quiet --wait --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

如果机器已有 Visual Studio 2022 Build Tools，优先通过官方 Installer 补充缺失组件，而不是重复安装。

如 winget 不可用，使用 Microsoft 官方 Visual Studio 2022 Build Tools bootstrapper。

官方参考：

https://learn.microsoft.com/en-us/visualstudio/install/use-command-line-parameters-to-install-visual-studio?view=vs-2022

https://learn.microsoft.com/en-us/visualstudio/install/workload-component-id-vs-build-tools

必须实际记录：

- Installer source。
- Installer version。
- Authenticode signature。
- Installer SHA256。
- 安装参数。
- Exit code。
- Installer logs。
- 已安装组件及版本。

安装成功必须由组件发现及真实编译验证确认。

不能仅凭安装进程退出码判定 PASS。

### C. Required components

检查并安装实际需要的：

- MSVC v143 x64/x86 Build Tools。
- Windows SDK。
- C++ CMake tools。
- CMake。
- Ninja。
- LLVM / Clang。
- Clang-cl（如果构建路线需要）。
- Python build dependencies。

如 VS 自带 CMake、Ninja 或 LLVM 已经满足要求，优先复用。

如仍缺失，从对应项目官方发布渠道或核实后的 winget package 安装。

不允许直接执行来源不明的互联网安装脚本。

### D. Developer shell validation

通过 vswhere 定位 VS 2022 安装位置。

使用官方 VsDevCmd.bat 或 vcvars64.bat 建立 x64 Developer Environment。

验证：

```powershell
cl /Bv
cmake --version
ninja --version
clang --version
```

同时验证：

- Compiler executable path。
- Linker。
- Windows SDK headers。
- Windows SDK libraries。
- INCLUDE / LIB。
- CMake compiler detection。
- Ninja build generation。
- HIP compiler/toolchain discovery。

不要要求普通 PowerShell 全局 PATH 必须包含 cl.exe。

应提供可复现的 Developer Environment 启动脚本。

### E. Real compilation qualification

至少完成五项真实构建验核：

TC01：C++17 或 C++20 最小程序编译、链接、运行。

TC02：Windows SDK API 最小程序编译、链接、运行。

TC03：CMake + Ninja 完整 configure/build/run。

TC04：Clang/LLVM 最小程序编译与运行。

TC05：真实 HIP kernel 编译、链接、在 gfx1100 执行并与 CPU 参考比对。

TC05 可以在 P0.02 驱动更新及重启后完成最终复验。

对于 HIP SDK 或 ROCm 开发组件，必须以 ROCm 10.2 官方安装文档和实际编译依赖为准。

不得将只有 runtime DLL、没有可用编译器的环境判定为 HIP C++ Toolchain Ready。

### F. llama.cpp source build

使用已经锁定的 llama.cpp b9892 源码身份作为第一条可比构建路线。

首先审阅其官方构建配置，再完成：

- Source checkout。
- Dependency discovery。
- Native Windows CMake configure。
- HIP backend configuration。
- gfx1100 architecture targeting。
- Release build。
- 必要的 Debug / diagnostic build。
- llama-server startup。
- Device enumeration。
- Multimodal smoke test。

优先复用 MinerU-ROCm 既有 Windows HIP 适配资产。

不得随意修改 llama.cpp 源码或使用未经核实的 CMake option。

如果官方 prebuilt 与自行构建结果存在差异，分别保留两个实验身份：

- HIP_PREBUILT_REFERENCE。
- HIP_SOURCE_BUILD_CANDIDATE。

不能因为成功编译就替换已经验证的 prebuilt。

新的源码构建必须完成数值、功能、性能与质量验核后才能成为正式候选配置。

### G. Close MB-005

只有满足以下条件，才允许关闭 MB-005：

- MSVC、SDK、CMake、Ninja、LLVM 所需工具真实可用。
- C++ 编译、链接及执行通过。
- HIP 编译和真实 gfx1100 kernel 执行通过。
- 可复现构建脚本已提交。
- 编译器、SDK、依赖及环境身份已冻结。

如完整 llama.cpp 源码构建仍失败，将其作为单独工程阻塞，不得隐瞒。

### Deliverables

- CPP_TOOLCHAIN_INSTALLATION.json
- CPP_TOOLCHAIN_LOCK.json
- CPP_TOOLCHAIN_QUALIFICATION.json
- HIP_COMPILER_QUALIFICATION.json
- LLAMA_CPP_SOURCE_BUILD_REPORT.md
- BUILD_REPRODUCTION.md
- setup-build-toolchain.ps1
- verify-build-toolchain.ps1

---

## P0.02 — Resolve MB-010: Official AMD Driver Upgrade

机器所有者已经授权此项升级。

### A. Verify current official support

核实 AMD 官方 ROCm 10.2.0 Compatibility Matrix：

https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html

目标：

- Windows。
- AMD Radeon RX 7900 XTX。
- gfx1100。
- ROCm 10.2.0。
- Compute workload。

当前预期驱动：

AMD Software: Adrenalin Edition 26.11.2。

此前驱动：

`32.0.21030.2001`

历史记录中的目标 Windows Driver Store 版本：

`32.0.32029.2010`

上述内部版本号必须以 AMD 官方发布信息和安装包实际元数据重新确认，不可机械继承。

不得使用最新驱动作为唯一选择依据。

必须使用官方 ROCm 10.2 Compatibility Matrix 所要求且适用目标硬件的正式驱动。

### B. Windows version boundary

当前主机此前报告：

- Windows Build 26300.9974。
- Display Version 26H2。

官方 ROCm 10.2 矩阵列出的 Windows 版本为 Windows 11 25H2。

必须重新核实实际 OS 身份。

注意：某些 Windows 注册表或兼容性 API 可能返回过时 ProductName，不得仅凭单个字段确定真实 OS。

本任务不授权 Windows 降级、升级或重装。

因此：

- 如果驱动可以正常安装，继续进行实际验核。
- 官方 OS 支持范围仍存在差异时，保留 MB-011。
- 不得将“实际工作正常”写成“完整官方认证平台”。
- 不得通过修改兼容性检查绕过驱动安装限制。

### C. Official driver acquisition

仅允许使用：

- AMD 官方下载页面。
- AMD 官方文档指向的发布包。
- 可验证的 AMD 官方 CDN。

记录：

- Official release URL。
- Package URL。
- Driver marketing version。
- Internal driver version。
- File size。
- SHA256。
- Authenticode status。
- Signer。
- Target GPU support。
- Target OS support。
- Download timestamp。

优先验证官方发布签名。

来源或签名异常时立即停止安装。

### D. Driver installation

在 GPU maintenance lease 生效、其他任务已安全退出、回滚路径准备完成之后执行。

优先使用 AMD 官方支持的正常升级流程。

根据实际安装包和官方文档确认：

- 是否支持 silent installation。
- 是否需要管理员权限。
- 是否需要重启。
- 是否需要交互确认。

不得虚构 AMD Installer 的命令行参数。

如官方安装程序不支持已核实的静默安装方式，允许使用官方图形安装流程，并记录具体操作及结果。

默认不执行 Factory Reset、不使用 DDU、不删除其他版本的驱动工件。

除非正常升级失败且另有必要授权，否则避免破坏性清理。

### E. Controlled reboot

安装需要重启时：

1. 确认恢复状态已经写入磁盘并同步 Git。
2. 确认没有其他任务正在使用 GPU。
3. 确认回滚路径。
4. 记录重启原因。
5. 执行经过授权的系统重启。
6. 重启后从持久化状态继续。

如果当前 Codex 或远程 SSH 会话在重启后无法自动恢复，应留下完整 resume 指令，不能伪造 post-reboot 验证结果。

### F. Post-install verification

重新检测：

- AMD GPU PCI identity。
- Device Manager status。
- Driver Version。
- Driver Store package。
- DXGI adapter list。
- DXGI LUID。
- HIP device identity。
- GPU memory。
- ROCm runtime。
- WinML EP registration。
- Loaded runtime DLL。
- AMDGPU EP。
- MIGraphX。

可使用 CIM、PnPUtil、DXGI API、HIP device API 以及项目已有的物理设备验证工具交叉确认。

不得只依赖单一 PowerShell 查询。

检查：

- Windows 是否自动替换刚安装的驱动。
- 是否存在残留驱动导致 DLL 混用。
- 是否出现 DXGI 重复枚举。
- 是否错误选择 Intel iGPU 或虚拟显示设备。
- 是否发生 HIP runtime 与 EP runtime ABI 混用。

如驱动安装失败或 GPU 无法正常使用，按照已准备的官方回滚流程恢复。

### G. Close MB-010

只有在以下条件满足后才能关闭 MB-010：

- 目标正式驱动已经真实安装并在使用。
- 重启后版本保持一致。
- GPU 正常工作。
- ROCm 10.2 物理验核通过。
- AMDGPU EP 基础验核通过。
- 新环境身份完整冻结。

MB-011 操作系统支持范围差异必须单独报告，不能随驱动升级自动关闭。

### Deliverables

- AMD_DRIVER_OFFICIAL_REQUIREMENTS.json
- AMD_DRIVER_PACKAGE_PROVENANCE.json
- AMD_DRIVER_INSTALLATION_LOG.json
- AMD_DRIVER_POST_REBOOT_VERIFICATION.json
- HOST_ROLLBACK_STATUS.json
- DRIVER_COMPATIBILITY_REPORT.md

---

## P0.03 — Freeze New Platform Identity

驱动升级、工具链安装及重启完成后，建立全新的环境身份：

`FIN012_PLATFORM_REVISION_2`

生成：

`ENVIRONMENT_LOCK_V2.json`

保留历史 ENVIRONMENT_LOCK，不得覆盖。

新身份至少包含：

- OS。
- Driver。
- GPU。
- DXGI LUID。
- ROCm。
- HIP。
- WinML。
- AMDGPU EP。
- MIGraphX。
- ONNX Runtime。
- Compiler。
- Windows SDK。
- CMake。
- Ninja。
- LLVM。
- Python。
- PyTorch。
- llama.cpp。
- Loaded DLL SHA256。
- Model identity。
- Source commit。
- Configuration digest。

所有后续正式实验必须引用新 Platform Revision。

### Historical evidence impact assessment

生成：

`PLATFORM_CHANGE_IMPACT_MATRIX.json`

逐项判断旧结果是否可以继续作为当前配置的正式证据：

- ROCm physical sanity。
- AMDGPU EP。
- ONNX components。
- HIP VLM。
- Numerical parity。
- Performance。
- Determinism。
- Stability。
- Cache reuse。
- Benchmark predictions。

驱动变化前的物理性能、数值和稳定性证据原则上只能作为历史参考。

未经当前环境复验，不得继续作为新平台正式 PASS。

不得修改旧结果。

---

## P0.04 — Full Physical Requalification

在新平台身份下重新执行受影响的正式物理验核。

### ROCm

- 原有 11/11 sanity checks。
- FP32 / FP16 / BF16。
- Conv2D。
- SDPA。
- HIP kernel。
- CPU numeric reference。
- Bitwise repeatability。
- 10 分钟持续计算。
- Runtime DLL provenance。

### AMDGPU EP

- Catalog。
- Direct Registration。
- DXGI LUID / EP identity。
- Node-level GPU attribution。
- CPU/GPU numeric parity。
- Multi-session。
- 5 次独立进程重启。
- Negative device identity controls。

### ONNX

重新执行全部必要组件的准入实验。

重点检查驱动升级是否已经改善：

- PP-DocLayoutV2 access violation。
- FormulaNet non-standard layout。
- SLANet dynamic Tile。
- OCR Detection / Seal Detection dynamic compilation。

如果升级后故障消失，必须通过受控 Before/After 对照证明。

不得未经因果验证就宣称某个驱动版本修复了上游问题。

### HIP VLM

重新执行：

- Device detection。
- Actual kernel execution。
- Vision encoder。
- mmproj。
- Language model。
- KV cache。
- Multimodal parsing。
- 13 个既有功能场景。
- Independent content oracle。
- CPU/GPU differential。

### Priority 0 acceptance

只有完成真实安装、重启、新平台冻结及必要物理复验后，才允许发布：

`FIN012_PLATFORM_REMEDIATION_COMPLETE`

如果 MB-005 或 MB-010 仍有未解决部分，保留真实状态。

不允许通过修改状态文件直接制造闭环。

---

# PRIORITY 1 — Evidence & Measurement Integrity

本阶段修复独立审阅发现的六个关键问题。

## C01 — HIP Residency Evidence Closure

此前 M03_VLM_VERIFICATION.json 中存在：

- device_lines 为空。
- offload_lines 为空。
- kv_lines 为空。
- hip_device_detected=false。
- all_layers_gpu=false。
- 最终 m03_3_residency=true。

必须通过真实实验解决这一证据不一致。

补充：

- 完整、经过脱敏的启动日志。
- Vision encoder placement。
- mmproj placement。
- LLM layer placement。
- KV cache placement。
- 实际 HIP kernel execution。
- Loaded runtime DLL SHA256。
- 当前物理 GPU identity。
- 当前配置的 CPU/GPU differential。

必要时使用已经安装的 C++ 工具链，对 llama.cpp 增加最小化、可审阅的诊断代码。

不得仅凭 -ngl 99、设备枚举、显存占用或 DLL 加载证明所有学习模型在 GPU 上执行。

无法证明的部分标记 NOT_ESTABLISHED。

---

## C02 — VLM Functional Oracle Hardening

保留历史 13/13 功能冒烟结果，增加独立内容 Oracle：

- 完整文字内容。
- 表格结构。
- 表格关键单元格。
- 财务金额。
- 公式语义与序列化。
- 多页文档完整性。
- 页面覆盖率。
- 长输出完整性。
- EOS。
- Finish reason。
- Output truncation。
- Repeat determinism。

不得仅凭“利润表”“NPV”“合计”等关键词命中判定完整任务成功。

重点分析此前部分场景输出达到 800 或 1500 Token 的情况。

确认是否为：

- 正常 EOS。
- 达到 max_tokens。
- Context overflow。
- Server truncation。
- 模型提前停止。
- 序列化失败。

对长干扰上下文导致立即 EOS 的现象，进行源码及模型行为因果分析。

区分：

- 模型能力边界。
- Prompt template。
- Vision token allocation。
- Context budget。
- Inference engine。
- Runtime backend。

---

## C03 — Performance Telemetry Integrity

修复已经发现的异常值：

`gen_tok_s = 190000000.0`

必须使用：

- 高精度单调计时器。
- Independent wall-clock。
- Raw server timing。
- Actual token accounting。
- Request ID。
- Cache state。
- GPU telemetry。

分别统计：

- Vision encoding。
- Prefill。
- Decode。
- TTFT。
- Cached prompt。
- Uncached prompt。
- End-to-end latency。

禁止：

- 除以接近零的计时值产生虚假吞吐。
- 将缓存命中当成完整推理速度。
- 用单次异常最快值作为正式成绩。
- 使用硬编码或推测值填充缺失性能数据。

采用真实重复实验验证计时器正确性。

---

## C04 — Authorization & Evidence Integrity

完成 OmniDocBench v1.6 的正式数据授权闭环。

锁定：

HF dataset revision：

`d386947f7fc3bafdcd756c8485845a2f43a19875`

Official evaluator commit：

`2b161d010d2e3aff77a0edef359ea3a6411d23cd`

历史页面名册：

1651 pages。

必须重新核查：

- Ground Truth SHA256。
- Per-page SHA256。
- Dataset license。
- Code license。
- Underlying content restrictions。
- Evaluation purpose。
- Redistribution limitations。

修复当前授权注册表中的占位摘要。

不得将 GitHub 代码仓库 Apache-2.0 自动等同于所有数据工件的使用授权。

通过真实授权加载器测试 EFFECTIVE_SCOPE_LIMITED 是否得到正确消费。

如果正式授权机制不接受当前记录，必须按独立评审流程修复，不得通过直接读取文件绕过。

GPU phase-specific authorization 和 GPU Lease 同样必须真实生效。

机器所有者批准安装驱动及工具链，不等于独立评测授权已经自动获得。

同时修复机器状态文件中 PASS 与 REVIEW_PENDING 混用造成的判决歧义。

分别记录：

- execution_status。
- evidence_status。
- independent_review_status。
- qualification_status。

---

## C05 — Official Reference Audit

核实官方 OmniDocBench v1.6 排行榜 MinerU2.5-Pro 95.75 成绩对应的：

- Exact model revision。
- Model weights。
- Dataset revision。
- Evaluator revision。
- Precision。
- Quantization。
- Inference engine。
- Prompt。
- Decoding configuration。
- Metric columns。

区分：

- 95.75 Leaderboard Reference。
- 95.30 Historical Local Deployment Reference。
- 95.56 Linux W7900 Historical Result。
- 95.46 Windows gfx1151 Historical Result。

不能混淆不同模型、不同引擎、不同权重精度的质量成绩。

将 95.75 作为候选官方质量挑战目标。

严格可比性未建立时，仅报告 Cross-engine Quality Comparison。

不得宣布 Strict Precision Alignment。

---

## C06 — Final Evidence Integrity

修复历史发现的：

- Evidence Index 不完整。
- Dataset authorization bypass。
- Resume identity 不完整。
- XBRL Tuple 误判风险。
- 原始日志泄露本地路径。
- 缺少专项 CI。

使用当前完整证据重新生成最终索引。

旧证据保留，不改写历史。

对于已公开的敏感路径历史残留，形成明确风险报告，由所有者决定是否需要进一步仓库历史治理。

不得自行 force-push 或改写历史。

### Priority 1 gate

完成后生成：

`FIN012_EVIDENCE_MEASUREMENT_INTEGRITY_REPORT.md`

以及独立的：

`FIN012_BENCHMARK_PRECONDITION_MATRIX.json`

所有正式 Benchmark 前置门禁通过后，才允许启动正式确认实验。

---

# PRIORITY 2 — M02.2 Source-level ONNX Root Cause Closure

利用已经安装的 C++ 工具链，重新攻克 AMDGPU EP 的四类已知问题。

不要简单重复前一轮组件测试。

必须深入源码、构建最小复现、执行可审阅修复及红转绿验证。

## ROOT-01 — PP-DocLayoutV2 Native Access Violation

故障：

`0xC0000005`

分析：

- ONNX Runtime graph partition。
- EP capability negotiation。
- MIGraphX compilation。
- Tensor shape/layout。
- Memory allocation。
- Tensor lifetime。
- Stream synchronization。
- DLL ABI。
- Runtime compatibility。

利用 Debug build、符号信息、调用栈和最小 ONNX 图定位故障。

区分：

- AMDGPU EP。
- MIGraphX。
- HIP Runtime。
- ONNX Runtime。
- Model graph。
- Driver。

必须形成可复现因果证据。

## ROOT-02 — FormulaNet Non-standard Layout

故障：

`Shapes are not in standard layout`

重点分析：

- Loop。
- Control-flow subgraph。
- Transpose。
- Stride。
- Non-contiguous tensors。
- MIGraphX layout propagation。
- Operator lowering。

验证合法布局转换或上游修复能否保持模型语义。

## ROOT-03 — SLANet Dynamic Tile

故障：

`PARSE_TILE: dynamic shape is not supported`

分析：

- Tile repeats。
- Dynamic shape propagation。
- Shape inference。
- Subgraph dependency。
- Operator lowering。
- Compile-time constraints。

如进行模型图转换，必须提供：

- 原始图。
- 转换图。
- 转换规则。
- 独立数值等价性。
- 真实表格结构一致性。
- Boundary tests。

## ROOT-04 — Dynamic-shape Compilation

针对 OCR Detection 和 Seal Detection 的重复编译问题，复验并优化：

- Shape bucketing。
- Shape snapping。
- Padding。
- Dynamic shape support。
- Persistent MIGraphX cache。
- Session reuse。
- Worker lifecycle。
- Cache invalidation。

必须确保：

- 检测框完整性。
- 坐标映射正确。
- 不遗漏小目标。
- 不降低模型精度。
- 不破坏文档版面结构。

### Mandatory root-cause evidence

每个问题必须形成：

1. Historical failure。
2. Fresh reproduction on new driver。
3. Minimal reproducer。
4. Source-level attribution。
5. Proposed fix。
6. Red test。
7. Green test。
8. Numeric parity。
9. Complete model execution。
10. Real-document regression。
11. Performance impact。
12. Upstream contribution disposition。

如果需要修改 AMDGPU EP 或 MIGraphX：

- 使用合法可获得的公开源码。
- 独立构建候选组件。
- 不直接替换受签名保护的正式 MSIX DLL。
- 不绕过驱动或软件签名验证。
- 保留正式发行版与开发候选版的区别。

对于无法取得的闭源代码或无法自主构建的上游组件，不得虚构源码级修复。

应准备可交给 AMD Maintainer 的最小复现和高质量 Issue/PR 候选。

### Acceptance

目标为所有真实使用的 ONNX 学习模型获得 GPU 准入。

当前已知 8 个组件必须完整覆盖。

如发现新增组件，按真实执行图扩展分母。

未达到全部组件 GPU 准入时：

- 保留明确 CPU-compatible profile。
- 记录每个 CPU 路由。
- 不授予 FULL_GPU_GO。

---

# PRIORITY 3 — M04.2 Four-tier Physical Runtime Closure

完整验证 MinerU 4.2.3 的四种实际运行档位：

| Tier | Effort |
|---|---|
| Flash | flash |
| Basic | medium |
| Standard | high |
| Advanced | xhigh |

基于实际源代码和运行时追踪确认以上映射。

分别验证：

- CLI。
- Python API。
- Local Service。
- Doclib。
- Typed Document Gateway。

必须区分：

- 独立 llama.cpp VLM Server。
- 完整 MinerU Standard Pipeline。
- 完整 MinerU Advanced Pipeline。

Standard 与 Advanced 虽共享部分模型，但 effort 不同，必须独立验核。

不得因共用模型便假设两种档位的预测结果完全相同。

将临时 site-packages routing hook 转化为：

- 版本化工程实现。
- 可安装组件。
- 可测试模块。
- 明确配置。
- 可回滚交付。

完整验证：

- Backend routing。
- Component placement。
- Cache identity。
- Queue。
- Timeout。
- Worker lifecycle。
- Recovery。
- Error reporting。
- Document completeness。

生成：

`MINERU_EXECUTION_MAP_V2.json`

以及：

`FOUR_TIER_PHYSICAL_QUALIFICATION.json`

只有真实 CLI/API/Service/Doclib/Gateway 调用和完整输出验核通过，才允许关闭 G05。

---

# PRIORITY 4 — M05.2–M05.6 Full OmniDocBench v1.6

本 Mission 唯一正式通用文档质量 Benchmark：

**OmniDocBench v1.6 FULL。**

不执行 v1.5 或其他通用文档解析 Benchmark。

## Q0 — Official Reference

完成官方 95.75 参考的可比性审计。

## Q1 — CPU Reference Basic

完整 1651 页。

## Q2 — AMDGPU EP Basic

完整 1651 页。

必须明确：

- FULL_GPU。
- GPU/CPU explicit hybrid。

两种配置不能混为一谈。

## Q3a — MinerU Standard + Native HIP VLM

完整 1651 页。

## Q3b — MinerU Advanced + Native HIP VLM

完整 1651 页。

## Q3c — Standalone Native HIP VLM

按照原 Mission 的独立 VLM 参考设计执行。

用于隔离 VLM 推理引擎能力与完整 MinerU Pipeline 的差异。

## Q4 — Independent Same-model Reference

按照可获得的相同模型、权重及引擎配置执行独立对照。

无法获得时如实标记 NOT_RUN，不得制造不存在的对照结果。

### Formal evaluation requirements

- 所有正式执行 Arm 全量重新生成预测。
- 使用冻结的 1651 页名册。
- 不删除失败页面。
- 不复用旧驱动、旧配置或其他 GPU 的预测结果。
- 不使用历史结果冒充本次正式结果。
- 不修改 Ground Truth。
- 不根据正式确认集结果反复调参。
- 保留 first-attempt 与 retry 结果。
- 保存完整 prediction manifest。
- 保存逐页输入及输出哈希。
- 使用官方 Evaluator 和官方缺失预测策略。
- 保存真实逐页耗时与失败原因。
- 执行完整指标计算。

至少报告：

- Overall。
- Text Edit Distance。
- Formula CDM。
- Table TEDS。
- Reading Order。
- 官方支持的其他指标及子类别。

任何优化改变最终预测配置之后，必须重新验收受影响的正式 Arm。

### Official alignment

质量容差必须在正式确认实验之前获得独立批准。

原 Mission 建议 Overall 不低于严格可比官方参考 0.5 个百分点以上的负差值，即允许退化不超过 0.5 pp。

如果参考为 95.75，则相应候选目标为不低于 95.25。

但该阈值必须满足模型、评测版本、引擎和精度可比性要求，并经过预注册审批。

不允许仅凭达到 95.25 就自行授予官方精度对齐资格。

### Deliverables

- OMNIDOCBENCH_V16_FULL_REPORT_CN.md
- OMNIDOCBENCH_V16_FULL_REPORT_EN.md
- OFFICIAL_ALIGNMENT_REPORT.md
- PER_PAGE_RESULTS.jsonl
- METRIC_RESULT.json
- PREDICTION_MANIFEST.json
- FAILURE_ATLAS.json
- QUALITY_REGRESSION_REPORT.md
- REPRODUCTION_COMMANDS.md

---

# PRIORITY 5 — M06/M07 Agent-first & Performance Qualification

继续完成原 Mission 的全部 M06 和 M07。

## Agent-first

至少建立 300 个经过冻结的证据检索任务。

采用符合许可及用途授权的数据，以及具有独立 Oracle 的合成文档。

对比：

- A：Full-context。
- B：Search-only。
- C：Search + Locator + Bounded Read。
- D：Deterministic Evidence-complete Retrieval。

D 为确定性证据覆盖策略，不能冒充 FIN06 的 Harness² 联合优化成果。

评测：

- Evidence Recall。
- Evidence Precision。
- Locator Accuracy。
- Critical Field Accuracy。
- Complete Evidence Set Rate。
- Cross-document Contamination。
- Actual Token Count。
- Tool Calls。
- Retrieval Latency。
- Recovery Rate。

必须修复：

- Search 未绑定目标文档。
- Locator 读取失败后以截断字符串冒充结果。
- 跨文档缓存污染。
- 不完整证据被错误接受。
- 过期 Locator。
- 上下文截断。
- 文档内 Prompt Injection。

所有声明成功的任务必须证明所需证据完整。

同时报告拒答率、未完成率和正常任务完成率，避免通过无条件拒绝制造安全 PASS。

在获得相应授权后，完成真实 2B-class SLM Consumer Test。

## Performance

完整测量：

- Cold startup。
- Warm startup。
- Model load。
- EP compilation。
- GPU inference。
- VLM vision encoding。
- Prefill。
- Decode。
- TTFT。
- Pages/s。
- Documents/min。
- P50/P95/P99。
- Peak VRAM。
- Process RSS。
- Queue depth。
- Cache hit rate。
- Timeout rate。

必须在新驱动和最终候选配置下完成。

重点区分：

- Component-level acceleration。
- End-to-end acceleration。

不得将单个 OCR 模型的提速冒充整个 MinerU Pipeline 提速。

性能优化必须进行同输入、同模型、同精度、同配置的 Before/After 对照。

所有优化均需要验证质量无不可接受退化。

---

# PRIORITY 6 — M08 Production-grade Stability

继续完成原 Mission 全部 M08。

必须真实执行：

- 1h Engineering Gate。
- 8h Continuous Stability。
- 24h Continuous Production Stability。

24h 必须是最终候选配置下的连续真实工作负载。

不得使用多个短时实验相加代替。

不得仅让服务保持空闲。

预注册：

- Workload mix。
- Document type。
- Page counts。
- Tier mix。
- Request arrival rate。
- Concurrency。
- Cache state。
- Resource budget。
- Monitoring interval。
- Stop conditions。

测试并发：

- 1。
- 2。
- 4。
- 8。

确定安全并发上限。

验证：

- Queue backpressure。
- Timeout。
- Cancellation。
- Worker crash。
- Server restart。
- GPU resource release。
- OOM recovery。
- Cache corruption。
- Invalid document。
- Interrupted request。
- Idempotent retry。
- Crash-safe resume。
- Atomic output。
- Orphan process cleanup。

特别关闭历史问题：

- 137 项 Doclib queue backlog。
- 不可中断 GPU 调用。
- Worker 无法终止。
- 重复编译。
- GPU memory leak。
- Stale parsing state。

24h 稳定性验收至少报告：

- 实际有效工作量。
- 成功率。
- 失败及恢复。
- 置信区间。
- 非预期进程崩溃数。
- GPU/CPU 使用量。
- VRAM 趋势。
- RSS 趋势。
- Queue depth。
- P95/P99 latency trend。

建议运行可靠性目标 99.9%，须使用冻结的正式验收标准和适当的统计证据。

该指标不代表文档准确率或财务业务正确率。

---

# PRIORITY 7 — M09/M10/M11 Independent Release Closure

继续完成原 Mission 的：

- M09 Independent Assurance。
- M10 Developer Experience。
- M11 FIN-001 Consumer Integration。

## Independent assurance

重点验核：

- GPU identity。
- Platform identity。
- Dataset authorization。
- Benchmark denominator。
- Prediction integrity。
- Evaluator identity。
- Numeric parity。
- Evidence recall。
- Stability telemetry。
- Cache integrity。
- Negative controls。
- Complete evidence index。

独立评审未完成时保留 REVIEW_PENDING。

执行者不得自任独立评审员。

## Developer experience

交付真实可用的：

- setup-windows.ps1
- setup-build-toolchain.ps1
- check-environment.ps1
- start-service.ps1
- smoke-test.ps1
- run-mineru.ps1
- eval-omnidocbench-v16.ps1
- run-agent-demo.ps1
- collect-diagnostics.ps1

提供应用级隔离安装、版本冻结、可复现构建和回滚。

驱动安装涉及系统级授权，应作为明确的可选预检与安装流程，不能让普通一键启动脚本未经用户同意自动升级驱动。

优化 README，展示：

- Supported hardware。
- Tested drivers。
- ROCm。
- WinML / AMDGPU EP。
- Four-tier support。
- Native HIP VLM。
- Full OmniDocBench v1.6 results。
- Agent-first example。
- Performance。
- Stability。
- Known limitations。
- Upstream contributions。

## FIN-001 consumer integration

在 Inclusive-JobBot 中通过不可变 commit 或版本化依赖消费 MinerU-ROCm。

重新执行此前冻结的：

- 60 份 OCR 文档。
- 6 份原生 XML。

实际数据用途授权未完成时，不得执行受限数据实验。

可先完成合成镜像和授权门禁验核。

必须保留历史 63/66 结果。

重点复验：

- 两份超时合同。
- 航空客票 XBRL Tuple。
- 中文合同补充协议。
- 财务金额。
- 表格结构。
- 多页证据。
- Agent-first retrieval。
- Source attribution。

原生 XML 和 OCR 结果分别报告。

交付：

`FIN012_MINERU_CONSUMER_HANDOFF.md`

为 FIN02 和 FIN03 提供经过版本锁定的文档智能基础组件。

---

# 8. Updated Execution Order

严格遵循依赖关系：

P0.00 — Maintenance preparation。

P0.01 — C++ Toolchain installation。

P0.02 — Official driver installation。

P0.03 — New platform identity。

P0.04 — Physical requalification。

P1 — Evidence integrity closure。

P2 — ONNX root-cause closure。

P3 — Four-tier physical integration。

P4 — Full OmniDocBench v1.6。

P5 — Agent-first and performance。

P6 — Production stability。

P7 — Independent release and FIN-001 integration。

允许 CPU-only 工作并行。

对于独立 VLM 全量参考，可以在其新平台、模型、运行时及证据身份全部冻结，且正式实验授权生效后先行执行。

但任何后续配置变化均需重新判断对应结果的有效性。

不允许为了节约时间跳过最终发布配置的正式全量验收。

---

# 9. Final Gate Matrix

必须逐项维护：

| Gate | Requirement |
|---|---|
| H00 | Host remediation authorization and preparation |
| H01 | C++ Toolchain installed |
| H02 | HIP source compilation qualification |
| H03 | Official AMD driver installed |
| H04 | Post-reboot platform verified |
| H05 | New platform identity frozen |
| H06 | Physical requalification |
| G00 | Environment and provenance |
| G01 | ROCm 10.2 physical runtime |
| G02 | AMDGPU EP component qualification |
| G03 | Complete ONNX GPU pipeline |
| G04 | Native HIP VLM qualification |
| G05 | Four-tier MinerU pipeline |
| G06 | Full OmniDocBench v1.6 |
| G07 | Official quality alignment |
| G08 | Agent-native tools |
| G09 | Evidence completeness |
| G10 | Performance qualification |
| G11 | 8h continuous stability |
| G12 | 24h continuous stability |
| G13 | Fault recovery |
| G14 | Reproducible installation |
| G15 | Independent assurance |
| G16 | FIN-001 consumer acceptance |
| G17 | Release closure |

新增 H00–H06 为本次授权的主机环境收口门禁。

所有门禁必须具有机器可读证据。

不得通过总结脚本自行提升资格认证状态。

只有全部必要门禁通过并获得独立评审批准，才可以授予：

`FIN012_MINERU_PRODUCTION_QUALIFIED_GO`

如果仍存在上游组件 BLOCKED，则根据实际配置发布有限范围的候选版结论。

明确区分：

- FULL_GPU profile。
- Explicit Hybrid profile。
- HIP VLM profile。
- Experimental source-build profile。
- Independently qualified release profile。

---

# 10. GitHub Delivery and Checkpoint Discipline

继续使用现有两个 Mission 分支。

对于底层适配、官方评测、Agent-first 和稳定性，主要交付至：

AIwork4me/MinerU-ROCm。

对于 FIN-001 消费端契约与 IJEVAL 集成，主要交付至：

AIwork4me/Inclusive-JobBot。

每个阶段完成后：

1. 执行相关真实测试。
2. 更新 TASK_LEDGER.md。
3. 更新 MISSION_STATE.json。
4. 更新 BLOCKERS.md。
5. 更新 Evidence Index。
6. 执行敏感数据扫描。
7. 执行适用的专项 CI。
8. 提交小粒度 Git commit。
9. Push。
10. 核实 local HEAD 与 remote HEAD。
11. 生成可从全新会话恢复的 HANDOFF。

禁止：

- Force-push。
- 历史重写。
- 未经授权合并 PR。
- 未经批准发布正式 Release。
- 未经授权提交模型权重、原始数据或敏感日志。

所有未完成独立资格认证的 PR 保持 Draft 或明确候选状态。

---

# 11. Mandatory Final Report

生成：

`FIN012_MINERU_PRODUCTION_QUALIFICATION_FINAL_REPORT_CN.md`

英文版：

`FIN012_MINERU_PRODUCTION_QUALIFICATION_FINAL_REPORT_EN.md`

必须包含：

## A. Executive Verdict

一句话明确回答 MinerU 是否已经能够在目标平台成熟使用。

## B. Owner-authorized Host Remediation

报告：

- MB-005 是否真正关闭。
- MB-010 是否真正关闭。
- MB-011 是否仍然存在。
- 工具链版本。
- 新旧驱动对比。
- 重启情况。
- 回滚状态。
- 新平台身份。

## C. GPU Component Matrix

所有 ONNX 与 VLM 学习组件的执行位置、真实 GPU 证据和最终判决。

## D. Source-level Root Cause Atlas

所有问题的根因、最小复现、修复、红转绿、上游贡献。

## E. Full OmniDocBench v1.6

全部正式实验 Arm 的完整质量成绩、官方参考、差值、子指标和可比性限制。

## F. Agent-first Qualification

证据完整性、Locator、实际 Token 消耗、检索质量及 2B SLM 集成。

## G. Performance

真实冷启动、热启动、P50/P95/P99、吞吐、VRAM 和优化前后对比。

## H. Stability

1h、8h、24h、并发、故障注入和恢复。

## I. Independent Assurance

授权、评测完整性、证据索引、负向控制和独立评审状态。

## J. Developer Experience

一键安装、一键启动、一键解析和一键评测。

## K. FIN-001 Consumer Readiness

明确可以依赖的正式能力及仍受限的能力。

## L. GitHub Delivery

两个仓库的：

- Branch。
- Commit SHA。
- PR URL。
- CI Run URL。
- Evidence URL。
- Test summary。
- Merge recommendation。

## M. Complete Gate Matrix

H00–H06 与 G00–G17 逐项报告。

不得省略任何 FAIL、BLOCKED、NOT_RUN 或 REVIEW_PENDING。

## N. Remaining Risks

明确未解决的上游问题、平台兼容性边界、业务限制及下一步工作。

---

# 12. Non-negotiable Principles

- No fake installation.
- No fake PASS.
- No fake GPU evidence.
- No silent backend fallback.
- No unauthorized GPU dispatch.
- No unauthorized dataset use.
- No denominator shrinking.
- No benchmark cherry-picking.
- No historical prediction reuse as new results.
- No unsupported precision-alignment claim.
- No stale-platform evidence promotion.
- No self-approved independent qualification.
- No destructive system modification beyond granted scope.
- No production-ready claim without sufficient evidence.
- No additional general-purpose OCR benchmark beyond OmniDocBench v1.6.

---

# 13. Start Execution Now

机器所有者已经明确批准安装必要的 C++ 工具链、升级官方 AMD GPU 驱动以及必要的系统重启。

立即执行 Priority 0。

不要再次询问已经明确批准的 MB-005 与 MB-010 授权事项。

完成平台升级后，重新冻结环境身份并执行受影响的真机验核。

遇到任何问题，必须深入源码和运行时定位根因，在授权范围内完成修复和真实验证。

如果某一外部依赖暂时无法解除，明确记录 BLOCKED，并继续其他独立工作。

继续完成 Priority 1–7 和原 FIN01.2 Mission 的全部适用任务。

最终交付：

**A production-grade, evaluation-backed, AMD GPU-native, Agent-first and independently qualified MinerU release candidate for Windows + RX 7900 XTX + ROCm 10.2.**

最终用真实、可复现、可独立验核的证据回答：

**Can developers and Finance JobBot reliably use MinerU on Windows Radeon with confidence?**
