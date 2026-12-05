# FA00-B fault-state native-HIP VLM probe: llama.cpp HIP build, fixed prompt/model.
# Uses the physically-admitted IJSDK rocm (HIP) llama-cli + LFM3-1.7B-Q8_0.
# Deterministic settings: temp 0, fixed seed, fixed n_predict. Re-run post-reboot.
$ErrorAction = "Stop"
$cli = "C:\Users\Rocm\Desktop\Job\IJSDK\runtime\llama-cpp\rocm\llama-cli.exe"
$model = "C:\Users\Rocm\Desktop\Job\IJSDK\models\ij_sdk\LFM3-1.7B-GGUF\LFM3-1.7B-Q8_0.gguf"
$out = "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw\probe_vlm.txt"
$prompt = "Count from 1 to 20, separated by commas."
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& $cli -m $model -p $prompt -n 96 -t 4 -c 2048 --temp 0 --seed 42 -ngl 99 --no-warmup --simple-io 2>&1 |
  Out-File "$out" -Encoding utf8
$sw.Stop()
@{ elapsed_s = [math]::Round($sw.Elapsed.TotalSeconds, 2); exit_code = $LASTEXITCODE; captured_local = (Get-Date -Format "yyyy-MM-ddTHH:mm:ss") } |
  ConvertTo-Json | Out-File "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw\probe_vlm.json" -Encoding utf8
Write-Output "VLM_PROBE_DONE exit=$LASTEXITCODE elapsed=$([math]::Round($sw.Elapsed.TotalSeconds,1))s"
