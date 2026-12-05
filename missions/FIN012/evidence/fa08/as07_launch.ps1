# AS07 launcher: runs the AS01-rebuilt stability gate detached with the full
# FA02 service env (survives session exits; evidence lands under runs/<id>/).
# Usage: powershell -File as07_launch.ps1 <run-id> <duration-s>
param(
    [Parameter(Mandatory = $true)][string]$RunId,
    [Parameter(Mandatory = $true)][int]$DurationS
)
$env:MINERU_HOME             = 'C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home'
$env:FIN012_AMDGPU_ROUTE     = '1'
$env:FIN012_MIGX_CACHE_DIR   = 'C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache'
$env:MINERU_MODEL_SMALL_BACKEND = 'onnx'
$env:MINERU_MODEL_SOURCE     = 'auto'
$py = 'C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe'
$gate = 'C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08\fa08_stability_gate.py'
$log = "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08\runs\$RunId-launch.log"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
Start-Process -FilePath $py `
    -ArgumentList '-I', $gate, '--run-id', $RunId, '--duration-s', $DurationS `
    -WorkingDirectory 'C:\Users\Rocm\Desktop\Job\MinerU-ROCm' `
    -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError "$log.err"
Write-Output "launched $RunId duration=$DurationS log=$log"
