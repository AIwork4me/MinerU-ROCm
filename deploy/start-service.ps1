# start-service.ps1 — doclib service + (optionally) VLM engine, RC 1.1.0-rc.1
# Readiness-gated, heartbeat run-id, no system changes.
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent),
    [switch]$WithVLM     # boot the pinned prebuilt llama-server for standard/advanced
)
$ErrorActionPreference = "Stop"
$py = Join-Path $RepoRoot ".runtime\rc-venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
$runId = "rc-" + (Get-Date -Format "yyyyMMdd-HHmmss")

Write-Host "[$runId] starting doclib service (mineru server start)..."
& $py -m mineru.cli.server start 2>&1 | Select-Object -First 5
if ($LASTEXITCODE -ne 0) { Write-Error "doclib server start rc=$LASTEXITCODE"; exit 1 }

# readiness: poll the doclib endpoint file + basic-tier kinds (max 300s)
$deadline = (Get-Date).AddSeconds(300)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $ep = Join-Path $env:USERPROFILE ".mineru\doclib.endpoint.json"
    if (Test-Path $ep) {
        try {
            $j = Get-Content $ep -Raw | ConvertFrom-Json
            if ($j.port) {
                try {
                    $tiers = Invoke-RestMethod "http://127.0.0.1:$($j.port)/v1/tiers" -TimeoutSec 5
                    if ($tiers) { $ready = $true; break }
                } catch { }
            }
        } catch { }
    }
}
if (-not $ready) { Write-Error "doclib readiness timeout (300s)"; exit 2 }
Write-Host "[$runId] doclib READY."

if ($WithVLM) {
    Write-Host "[$runId] booting VLM engine (pinned prebuilt b9892 win-hip)..."
    $boot = @(
        "import subprocess,sys,pathlib,json,time,urllib.request",
        "root=pathlib.Path(sys.argv[1]); eng=root/'.runtime/upstream/llamacpp-b9892-win-hip/extracted'",
        "models=root/'.runtime/mineru/home/models/MinerU2.5-Pro-2605-1.2B-GGUF'",
        "args=[str(eng/'llama-server.exe'),'-m',str(models/'MinerU2.5-Pro-2605-1.2B-Q8_0.gguf'),'--mmproj',str(models/'mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf'),'-c','8192','-np','1','-ngl','all','-fa','on','--image-min-tokens','1024','--image-max-tokens','1600','--special','-a','mineru-pro','--host','127.0.0.1','--port','8801']",
        "log=(eng/'rc_vlm.log').open('a',encoding='utf-8')",
        "p=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,cwd=str(eng))",
        "(eng/'rc_vlm.pid').write_text(str(p.pid))",
        "t0=time.perf_counter()",
        "ok=False",
        "while time.perf_counter()-t0<240:",
        "    time.sleep(2)",
        "    try:",
        "        h=urllib.request.urlopen('http://127.0.0.1:8801/health',timeout=5)",
        "        if json.loads(h.read()).get('status')=='ok': ok=True; break",
        "    except Exception: pass",
        "print('VLM boot', 'OK' if ok else 'TIMEOUT', 'pid', p.pid)",
        "sys.exit(0 if ok else 3)"
    ) -join "`n"
    & $py -c $boot $RepoRoot
    if ($LASTEXITCODE -ne 0) { Write-Error "VLM boot failed"; exit 3 }
}
Write-Host "[$runId] service up. Run smoke-test.ps1 next."
