$ErrorActionPreference = "SilentlyContinue"
$out = "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw"

# 1. Process inventory with command lines (GPU-relevant)
$procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'minieru|mineru|doclib|llama|hip|rocm|onnx|migraph|f09|server' -or $_.Name -match 'python|llama' } |
  Select-Object ProcessId,ParentProcessId,Name,CreationDate,@{n='Cmd';e={$_.CommandLine}}
$procs | ConvertTo-Json -Depth 3 | Out-File "$out\process_inventory.json" -Encoding utf8

# 2. GPU engine + memory performance counters (per-adapter VRAM via GPU adapter memory)
Get-Counter '\GPU Process Memory(*)\Total Committed' -SampleInterval 1 -MaxSamples 1 |
  Select-Object -ExpandProperty CounterSamples |
  Where-Object { $_.CookedValue -gt 100MB } |
  Select-Object InstanceName, @{n='CommittedMB';e={[math]::Round($_.CookedValue/1MB,1)}} |
  ConvertTo-Json | Out-File "$out\gpu_mem_counters.json" -Encoding utf8

# 3. GPU utilization counters (engine groups)
Get-Counter '\GPU Engine(*)\Utilization Percentage' -SampleInterval 1 -MaxSamples 3 |
  Select-Object -ExpandProperty CounterSamples |
  Where-Object { $_.CookedValue -gt 1 } |
  Select-Object InstanceName, @{n='UtilPct';e={[math]::Round($_.CookedValue,2)}} |
  ConvertTo-Json | Out-File "$out\gpu_util_counters.json" -Encoding utf8

# 4. dxdiag full telemetry snapshot
dxdiag /t "$out\dxdiag_snapshot.txt"
Write-Output "HOST_CAPTURE_DONE"
