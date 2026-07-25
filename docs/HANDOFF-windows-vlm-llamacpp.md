<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright 2026 AIwork4me -->

# Windows-HIP Phase 2 VLM / llama.cpp 交接

更新时间：2026-07-23（Asia/Shanghai）

## 1. 目标与不可变约束

目标是完成 MinerU2.5-Pro 在 Windows-HIP 上的正式验证：

1. 完成 150 页确定性分层 canary，正式跑 CDM/TEDS/Edit-distance；
2. 精度门通过后，运行 1,651 页全量；
3. 完成 Windows 正式评分、bundle/conformance 验证；
4. 提交并推送 `codex/windows-vlm-phase2`。

不可变约束：

- Phase 1 默认仍是 `pipeline`，Windows ONNX 默认仍走
  `onnxruntime-directml`；本任务不得改变这一默认。
- Phase 2 正式后端名称是 `vlm-llamacpp`，不得继续把 llama.cpp 结果
  伪装成 `vlm-vllm`。
- 固定 Q8_0、`-np 1`、8192 context、视觉 token 1024--1600、greedy
  sampling；本轮不尝试 Q6/Q4、减视觉 token、扩 context 或 `torch.compile`。
- 数据集/评分 revision 固定 `2b161d0`，GT SHA256 固定
  `a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496`。

## 2. 当前实时状态

150 页 canary 已于 2026-07-23 完成并通过推理、严格产物和正式评分门禁：

- `count=150, ok=150, fail=0, fallback=0`；
- 150 个 Markdown 均非空、严格 UTF-8、无 NUL；
- GT basename 与预测一一对应：missing=0，unexpected=0；
- 评分副本与原始预测逐文件 SHA256 一致；
- 总耗时 7,338.380 秒（122.31 分钟）；
- 平均 48.923 秒/页，中位数 33.983 秒/页，P95 154.637 秒；
- runner PID `44144` 已正常退出；
- llama-server PID `53924` 仍健康，`/health={"status":"ok"}`；
- 唯一截断警告仍是第 8 节记录的 8192-context 长页。

运行统计核验：

```powershell
$stats = Get-Content `
  "C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_canary150\predictions\_run_stats.json" `
  -Raw | ConvertFrom-Json
$stats | Select-Object count,ok,fail,fallback,engine
```

必须看到：

- `count=150`
- `ok=150`
- `fail=0`
- `fallback=0`
- `engine=vlm-llamacpp`

正式证据包：

```text
results/canary/windows-hip/vlm-llamacpp/
```

其中 `run_stats.json` SHA256 为
`5ad3b3239762518b7a721c946cc189aa26f96b835544c3a2a569da7f4431f241`。

## 3. 仓库、分支和工作树

仓库：

```text
C:\Users\rocm\Desktop\MinerU-ROCm
```

分支：

```text
codex/windows-vlm-phase2
```

起点：

```text
76fe461 (origin/main, tag v1.0.0)
```

当前改动尚未提交。不要 reset/checkout 掉它们。

主要改动：

- `src/mineru_rocm/backends/vlm.py`
  - 新增独立 `vlm-llamacpp` runtime；
  - 查询 `/health`、`/slots`、`/v1/models`、`/metrics`；
  - 把二进制/GGUF SHA256、build commit、slot/context、multimodal
    capability、最终吞吐写入 `_run_stats.json._extra`；
  - 保留 Transformers runtime 的 GPU parameter placement 证据。
- `src/mineru_rocm/dispatcher.py`
  - 注册 `vlm-llamacpp`；
  - 新增 llama.cpp provenance CLI 参数；
  - run 完成后抓最终 metrics；
  - metrics 抓取失败不会丢掉预测结果。
- `src/mineru_rocm/config.py`、`driver.py`、`cli.py`
  - 新后端和环境变量/CLI 参数。
- `scripts/serve_vlm_llamacpp_windows.ps1`
  - 固定正式 server profile，写 `launch.json`、PID、日志和文件哈希。
- `scripts/run_vlm_llamacpp_windows.ps1`
  - 正式 dispatcher 入口，支持 `-SkipExisting`。
- `scripts/create_windows_vlm_canary.py`
  - 生成确定性 150 页分层 canary。
- `eval/windows_vlm_canary150.manifest.json`
  - 可提交的 canary 身份、页列表和分布。
- `tests/test_windows_vlm_canary.py` 及现有测试增量。
- `docs/windows-vlm-phase2.md`、`docs/HANDOFF-windows-hip.md`
  - Phase 2 文档尚需在全量结果出来后补最终数字。

本轮已经验证：

```text
pytest: 176 passed, 1 skipped
targeted tests: 42 passed
ruff: All checks passed
scripts/check_repo.py: clean
git diff --check: clean
```

重新执行：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path
& C:\Users\rocm\miniconda3\python.exe -m pytest -q
& C:\Users\rocm\miniconda3\python.exe -m ruff check src scripts tests
& C:\Users\rocm\miniconda3\python.exe scripts\check_repo.py
git diff --check
```

## 4. 固定输入和哈希

llama.cpp ZIP：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\llama-b9892-bin-win-hip-radeon-x64.zip
SHA256 c2e358f184b2fd6b6fd1236b11352b954d52dee2f09aac6a9e83d0cd488db54f
```

llama.cpp：

```text
build b9892
commit ee445f93d8a0a5033a46d1960e901ef5caec9a41
llama-server.exe SHA256 aaf567c3f717614370e013e3e28e0a668c9c77a00b11f65932c273f98f121c68
```

精确源码已 checkout 到：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\llama.cpp-b9892-src
```

原始 Hugging Face 模型：

```text
opendatalab/MinerU2.5-Pro-2605-1.2B
revision bff20d4ae2bf202df9f45284b4d43681555a97ed
model.safetensors SHA256 abf8681ca63b8dec7b67de257af47b821f179442f72998d0696ae2ed9232a5f0
```

GGUF 是从上述固定 revision 本地转换的，不是第三方 GGUF：

```text
C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892\text-q8_0.gguf
SHA256 b07100c2f069bca4495b137c193de3fe38c715ed42ebea08267a5c6ad3210b07

C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892\mmproj-q8_0.gguf
SHA256 fc798865739c21f740de2c6d836e761d3a567c9b0c8b95daf469dc0c54641179
```

OmniDocBench：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json
revision 2b161d0
SHA256 a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496
```

## 5. 已完成的性能/正确性证据

### 5.1 同一页 Transformers vs llama.cpp

同一 HTML5 Canvas 页：

- Windows ROCm Transformers：368.912 秒；
- llama.cpp HIP Q8：10.938 秒；
- 加速：33.73x；
- Markdown 仅多一个空行，内容一致。

独立新后端契约验证：

```text
C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_contract_single\output\_run_stats.json
```

结果：

- `engine=vlm-llamacpp`
- `count=1, ok=1, fail=0, fallback=0`
- 12.106 秒
- run stats 内含二进制/GGUF 哈希、b9892 commit、1 slot × 8192、
  multimodal capability 和吞吐。

进程实际加载：

- `ggml-hip.dll`
- `amdhip64_7.dll`
- `rocblas.dll`
- `libhipblas.dll`
- `libhipblaslt.dll`

所以这条 VLM 路径是本机 Radeon 8060S 的 HIP/rocBLAS 后端，不是 CPU
fallback，也不是 DirectML。

### 5.2 原始 10 页 smoke

```text
C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_phase2_llamacpp_q8_smoke10\output
```

- 10/10 成功，0 fail，0 fallback；
- 总计 319.444 秒；
- 平均 31.944 秒；
- 中位数 27.108 秒；
- min 2.959，max/p95(nearest) 83.250 秒。

正式 10 页 CDM 结果：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench\result\mineru_vlm_llamacpp_q8_smoke10_quick_match_metric_result.json
```

- Text Edit distance：0.0076669741
- Formula CDM：0.972
- Table TEDS：1.000
- 子集 Overall：98.81
- CDM 25 samples，0 timeout/exception
- TEDS 1 sample，0 timeout/error

### 5.3 并发负结果

`-np 4` 已实测证伪：

- 单槽生成约 179 tok/s；
- 四槽并发总生成吞吐降到约 22.7 tok/s；
- 已完成三页虽与单槽逐字节一致，但明显更慢。

正式运行必须保持 `-np 1`。不要重复试 `-np 4`。

### 5.4 torch.compile 负结果

Windows ROCm 环境没有 Triton。最小 GPU `torch.compile(...,
backend="inductor")` 探针超过 184.8 秒仍未结束，已手动停止。不要把
`torch.compile` 放回本轮关键路径。

## 6. 150 页 canary 身份

生成器：

```text
scripts/create_windows_vlm_canary.py
```

可提交 manifest：

```text
eval/windows_vlm_canary150.manifest.json
SHA256 872f5efa250257314f8a262d28a4ba399be4cc65500441ebc225329f223581ec
```

物化 GT：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json
SHA256 3baa1588bd23c9e605b2f2cee05cd3df684358064543475a5d4ddc0af8399258
```

物化图片：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_images
```

算法：

- 按 `data_source` 做 Hamilton 最大余数比例分配；
- 每类内按 `SHA256("windows-vlm-canary150-v1:" + image_path)` 排序；
- 共 150 页，确定性且可重建。

覆盖：

- 10 类 `data_source`；
- 5 种 language；
- 5 种 layout；
- `equation_hard=8`、`layout_hard=8`、`table_hard=13`、`v1.5=121`；
- 多种表格、彩色背景、水印、模糊扫描和形变问题。

重新物化命令：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
& C:\Users\rocm\miniconda3\python.exe scripts\create_windows_vlm_canary.py `
  --full-gt C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json `
  --manifest eval\windows_vlm_canary150.manifest.json `
  --subset-json C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json `
  --images-source C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\images `
  --images-out C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_images
```

## 7. server、运行和恢复命令

正式 server profile：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\serve_vlm_llamacpp_windows.ps1 `
  -BinaryDir C:\Users\rocm\Desktop\omnidocbench-amd-windows\llama-b9892-bin-win-hip-radeon-x64 `
  -ModelDir C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892 `
  -LogDir C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_full1651_server `
  -Port 8266
```

脚本固定参数：

```text
-c 8192
-np 1
-ngl all
-fa on
--image-min-tokens 1024
--image-max-tokens 1600
--special
-a mineru-pro
--metrics
```

canary 的前台/恢复命令：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\run_vlm_llamacpp_windows.ps1 `
  -Python C:\Users\rocm\Desktop\MinerU-ROCm\.venv\Scripts\python.exe `
  -ImagesDir C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_images `
  -OutDir C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_canary150\predictions `
  -BinaryPath C:\Users\rocm\Desktop\omnidocbench-amd-windows\llama-b9892-bin-win-hip-radeon-x64\llama-server.exe `
  -TextModelPath C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892\text-q8_0.gguf `
  -MmprojPath C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892\mmproj-q8_0.gguf `
  -SkipExisting
```

只在恢复时加 `-SkipExisting`；正常全新正式跑不要加。

停止 server 时只按已核验 PID 停止，禁止宽泛 kill：

```powershell
$server = Get-CimInstance Win32_Process |
  Where-Object {
    $_.Name -eq "llama-server.exe" -and
    $_.CommandLine -match "--port 8266"
  }
$server | Select-Object ProcessId,CommandLine
$server | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

## 8. 已知 canary 异常：一个长块达到 8192 context

唯一截断页：

```text
jiaocaineedrop_jiaocai_needrop_en_377.jpg
```

输出：

```text
C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_canary150\predictions\jiaocaineedrop_jiaocai_needrop_en_377.md
```

现象：

- 双页长篇中文正文；
- Markdown 32,733 字节；
- 最后一个长文本块在 8192 context 处截断；
- 没有重复循环；
- client 日志仅一次：
  `The response was truncated due to length limit.`

处理结论：

- Linux vLLM 正式基线同样固定 `--max-model-len 8192`；
- `MinerUClient` 对 HTTP backend 明确使用
  `allow_truncated_content=True`；
- 因此为精度对齐保持 8192，不应临时扩到 16384；
- canary 正式评分会量化这一页的影响。

若后续出现大量截断、重复或评分明显下降，再停止全量并调查；不要因为
这唯一一页改变冻结配置。

## 9. canary 完成后的验证和评分

### 9.1 严格验证

已通过：

```text
[OK] valid=150/150
```

附加严格检查结果：

```text
GT=150, Markdown=150, missing=0, unexpected=0
empty=0, UTF-8 decode error=0, NUL=0
source/score copy SHA256 mismatch=0
stats entries=150, non-ok stats=0
```

评分目录必须只复制 Markdown。不要把 `_run_stats.json` 放入评分目录，否则
`mineru-rocm score` 会因 `unexpected_file` 拒绝评分：

```powershell
$src = "C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_canary150\predictions"
$dst = "C:\Users\rocm\Desktop\omnidocbench-amd-windows\predictions\mineru2_5_llamacpp_windows_canary150_score"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Get-ChildItem -LiteralPath $src -Filter "*.md" -File |
  ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $dst -Force }
```

验证：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path
& .\.venv\Scripts\python.exe -m mineru_rocm.cli validate `
  --gt-json C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json `
  --pred-dir $dst
```

### 9.2 正式 CDM/TEDS/Edit-distance

Windows 必须显式设置 `PYTHONUTF8=1`，否则 OmniDocBench 子进程会按系统
GBK 打开 UTF-8 GT，并在非 ASCII 内容处触发 `UnicodeDecodeError`：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path
$env:PYTHONUTF8 = "1"
& .\.venv\Scripts\python.exe -m mineru_rocm.cli score `
  --gt-json C:\Users\rocm\Desktop\omnidocbench-amd-windows\tmp\windows_vlm_canary150_gt.json `
  --pred-dir C:\Users\rocm\Desktop\omnidocbench-amd-windows\predictions\mineru2_5_llamacpp_windows_canary150_score `
  --label mineru2.5-llamacpp-windows-canary150 `
  --omnidocbench-repo C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench `
  --venv-python C:\Users\rocm\Desktop\omnidocbench-amd-windows\.venv\Scripts\python.exe
```

结果 basename：

```text
mineru2_5_llamacpp_windows_canary150_score_quick_match
```

结果目录：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench\result
```

最终结果：

| 指标 | Windows llama.cpp 150 页 | Linux vLLM 1,651 页锚点 | 非配对子集差值 |
|---|---:|---:|---:|
| Overall | 96.6513 | 95.4636 | +1.1877 pp |
| Text EditDist ↓ | 0.02643 | 0.03602 | -0.00959 |
| Formula CDM ↑ | 0.97469 | 0.96456 | +0.01013 |
| Table TEDS ↑ | 0.95127 | 0.93537 | +0.01591 |
| Reading-order EditDist ↓ | 0.09954 | 0.12365 | -0.02411 |

评分健康性：

- page match 150 页，quick-match timeout=0，page timeout=0；
- CDM 285 samples，timeout=0，error=0，exception=0；
- TEDS 54 samples，timeout=0，error=0，exception=0；
- 结果文件 SHA256：
  `cb80478a71dc0bf18340f2cbd61b090105dcfec6749684dccbcd26220f5ff8f0`。

### 9.3 质量门

canary 推理/评分门已通过：

- 150/150，fail=0，fallback=0；
- strict validation 通过；
- Text/CDM/TEDS 都存在且大于 0；
- 无 page/CDM/TEDS timeout、error 或 exception；
- 三项精度指标均优于仓库中 Linux vLLM 1,651 页聚合锚点。

重要统计口径：150 页分层 canary 与 Linux 1,651 页锚点不是同页、同规模
配对样本，因此不能把两者的 Overall 差值机械套入 ±0.5 pp 等价门。这里的
96.65 证明没有明显精度崩塌，允许进入全量；真正的精度对齐判定必须在
Windows 1,651 页全量评分后，与 Linux 1,651 页锚点 95.4636 比较，门限仍为
±0.5 pp（即 `[94.9636, 95.9636]`）。

## 10. 通过 canary 后的提交顺序

为了让全量 provenance 指向真实产生预测的代码，先提交“实现 + canary
身份/结果”，再跑全量：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
git status --short
git diff --check
$env:PYTHONPATH = (Resolve-Path .\src).Path
& C:\Users\rocm\miniconda3\python.exe -m pytest -q
& C:\Users\rocm\miniconda3\python.exe -m ruff check src scripts tests
& C:\Users\rocm\miniconda3\python.exe scripts\check_repo.py
```

把 canary 的 metric/run summary/stats/manifest 复制到例如：

```text
results/canary/windows-hip/vlm-llamacpp/
```

同时更新：

- `docs/windows-vlm-phase2.md`
- `docs/HANDOFF-windows-hip.md`
- README 中 Windows VLM 状态

然后提交：

```powershell
git add docs eval scripts src tests results/canary
git commit -m "feat(windows-hip): add validated llama.cpp VLM backend"
$sourceCommit = git rev-parse HEAD
```

不要在 canary 质量门前提交“已验证”措辞。

## 11. 1,651 页全量

全量图片：

```text
C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\images
```

建议唯一输出目录：

```text
C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651
```

重启一个干净 server，并把 `launch.json` 放在：

```text
C:\Users\rocm\Desktop\MinerU-ROCm\tmp\windows_vlm_llamacpp_full1651_server
```

全量前台命令：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\run_vlm_llamacpp_windows.ps1 `
  -Python C:\Users\rocm\Desktop\MinerU-ROCm\.venv\Scripts\python.exe `
  -ImagesDir C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\images `
  -OutDir C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651 `
  -BinaryPath C:\Users\rocm\Desktop\omnidocbench-amd-windows\llama-b9892-bin-win-hip-radeon-x64\llama-server.exe `
  -TextModelPath C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892\text-q8_0.gguf `
  -MmprojPath C:\Users\rocm\Models\MinerU2.5-Pro-2605-1.2B-GGUF\bff20d4ae2bf202df9f45284b4d43681555a97ed-llama-b9892\mmproj-q8_0.gguf
```

用 `Start-Process` 后台运行时，必须把 stdout/stderr 重定向到独立日志并
保存 PID，模式可参考：

```text
tmp/start_windows_vlm_canary150.ps1
```

全量完成门：

- 1,651 Markdown；
- `_run_stats.json count=1651`；
- `ok=1651, fail=0, fallback=0`；
- `engine=vlm-llamacpp`；
- `_extra` 中 binary/text/mmproj SHA、build commit、slot、models、metrics
  完整；
- strict validation 通过。

若只有少数失败：

1. 复制失败页到独立输入目录；
2. 在同一冻结配置下逐页重跑；
3. 核验输出后合并；
4. 最后用 `-SkipExisting` 重建完整 `_run_stats.json`；
5. 不得用不同量化/不同 context 偷换失败页。

## 12. 全量正式评分

建议先生成并保留固定 scoring config：

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
$env:PYTHONPATH = (Resolve-Path .\src).Path
& .\.venv\Scripts\python.exe -c @"
from pathlib import Path
from mineru_rocm.scoring import write_eval_config
write_eval_config(
    gt_json=r'C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json',
    pred_dir=r'C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651',
    out_yaml=Path(r'C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651_scoring.yaml'),
)
"@
```

然后调用 scorer：

```powershell
$env:PYTHONUTF8 = "1"
Push-Location C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench
try {
  & C:\Users\rocm\Desktop\omnidocbench-amd-windows\.venv\Scripts\python.exe `
    .\pdf_validation.py `
    --config C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651_scoring.yaml
} finally {
  Pop-Location
}
```

预期 basename：

```text
mineru2_5_llamacpp_windows_full1651_quick_match
```

必须检查：

- `*_metric_result.json`
- `*_run_summary.json`
- `*_stage_execution.json`
- Text Edit distance
- Formula CDM
- Table TEDS / TEDS structure-only
- Reading-order Edit distance
- CDM/TEDS timeout/exception count

Overall：

```text
((1 - text_EditDist) * 100 + formula_CDM * 100 + table_TEDS * 100) / 3
```

Windows full Overall 应与 Linux vLLM 95.56 在 ±0.5 pp 内，否则不得发布
“对齐精度”结论。

## 13. 发布 bundle 和 Windows 卡片

实现 commit SHA（第 10 节的 `$sourceCommit`）是
`--prediction-source-commit`。最终 evidence commit 在 bundle 完成后再做。

```powershell
cd C:\Users\rocm\Desktop\MinerU-ROCm
$tool = "C:\Users\rocm\miniconda3\envs\mineru-win-rocm\Scripts\omnidocbench-rocm.exe"
& $tool publish `
  --model-id mineru2.5 `
  --platform windows-hip `
  --version v16 `
  --cdm `
  --backend vlm-llamacpp `
  --run-stats C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651\_run_stats.json `
  --metric-result C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\OmniDocBench\result\mineru2_5_llamacpp_windows_full1651_quick_match_metric_result.json `
  --predictions-dir C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651 `
  --results-dir C:\Users\rocm\Desktop\MinerU-ROCm\results\omnidocbench\v16\windows-hip `
  --git-commit $sourceCommit `
  --prediction-source-commit $sourceCommit `
  --adapter-command "powershell scripts/run_vlm_llamacpp_windows.ps1 -backend vlm-llamacpp -platform windows-hip" `
  --server-url http://127.0.0.1:8266/v1 `
  --api-model-name mineru-pro `
  --scoring-config C:\Users\rocm\Desktop\MinerU-ROCm\tmp\mineru2_5_llamacpp_windows_full1651_scoring.yaml `
  --dataset-manifest C:\Users\rocm\Desktop\omnidocbench-amd-windows\eval-infra\01-omnidocbench\data\OmniDocBench.json `
  --dataset-revision 2b161d0 `
  --gt-sha256 a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496
```

创建独立 VLM Windows 卡片（建议
`model_card.windows-hip.json`），不要覆盖
`model_card.pipeline.windows-hip.json`。卡片至少包含：

- model_id `mineru2.5`
- platform `windows-hip`
- backend `vlm-llamacpp`
- Q8_0 text/mmproj
- llama.cpp b9892 / commit
- Radeon 8060S / Strix Halo
- Windows ROCm 7.2.1
- Overall 和全部 submetrics
- bundle 文件路径
- community badge

验证：

```powershell
& $tool validate-bundle `
  C:\Users\rocm\Desktop\MinerU-ROCm\results\omnidocbench\v16\windows-hip `
  --model-card C:\Users\rocm\Desktop\MinerU-ROCm\model_card.windows-hip.json

& $tool conformance C:\Users\rocm\Desktop\MinerU-ROCm
```

注意：同一 Windows bundle 目录已经有 Phase 1 pipeline 文件；publish
必须追加 `mineru2.5_*`，不能删除或覆盖 `mineru-pipeline_*`。

## 14. 最终文档、提交和推送

全量结果出来后更新：

- `README.md` Windows VLM 行；
- `docs/windows-vlm-phase2.md`；
- `docs/HANDOFF-windows-hip.md`；
- `reproducibility.lock.yaml` 的
  `benchmark.windows_hip.full_1651.vlm`；
- root `model_card.json` 的 Windows badge/artifact 指针（保留 Linux 成绩）；
- 新 `model_card.windows-hip.json`；
- `results/omnidocbench/v16/windows-hip/README.md`；
- canary/full evidence。

最终验证：

```powershell
git diff --check
$env:PYTHONPATH = (Resolve-Path .\src).Path
& C:\Users\rocm\miniconda3\python.exe -m pytest -q
& C:\Users\rocm\miniconda3\python.exe -m ruff check src scripts tests
& C:\Users\rocm\miniconda3\python.exe scripts\check_repo.py
& C:\Users\rocm\miniconda3\envs\mineru-win-rocm\Scripts\omnidocbench-rocm.exe conformance .
git status --short
```

然后提交 evidence：

```powershell
git add README.md docs eval scripts src tests results `
  model_card.json model_card.windows-hip.json reproducibility.lock.yaml
git commit -m "results(windows-hip): publish MinerU2.5 llama.cpp validation"
git push -u origin codex/windows-vlm-phase2
```

推送后核验：

```powershell
git status --short
git log -3 --oneline --decorate
git ls-remote --heads origin codex/windows-vlm-phase2
```

## 15. 不要做的事

- 不要改变 Phase 1 默认 DirectML；
- 不要把 llama.cpp 标成 `vlm-vllm`；
- 不要用 `-np 4`；
- 不要切 Q4/Q6 或降低视觉 token；
- 不要把 context 临时扩为 16384；
- 不要使用第三方 GGUF；
- 不要在 canary 门失败时直接跑 1,651 页；
- 不要 reset/checkout 掉当前未提交工作；
- 不要宽泛终止所有 Python/llama 进程；
- 不要把 full 预测 Markdown 全部提交进 Git；bundle 只提交 manifest、
  stats、metrics、provenance 和规定的 sample。
