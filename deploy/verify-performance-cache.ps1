# verify-performance-cache.ps1 - FIN01.2 R04R-07 cache verification (REAL implementation)
# 1) manifest integrity: every ROOT04_CACHE_MANIFEST.json entry's mxr file exists and
#    its sha256 still matches;
# 2) cross-process warm reuse: fresh python process re-runs the whole inventory against
#    the cache; every shape must be warm (< 1.5 s first inference).
#
# Usage: .\verify-performance-cache.ps1 -CacheDir D:\mineru\migx_cache
param(
    [Parameter(Mandatory = $true)][string]$CacheDir,
    [string]$Models = "ocr_det,seal_det,ocr_rec",
    [string]$VenvPython = ""   # auto-discovered when empty (F04.4)
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$repo = Split-Path -Parent $PSScriptRoot

# ---- runtime discovery (F04.4: no absolute-path dependency) ----
function Find-MineruPython {
    param([string]$Explicit)
    if ($Explicit -and (Test-Path $Explicit)) { return $Explicit }
    $candidates = @(
        (Join-Path $repo ".venv\Scripts\python.exe"),
        "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe",
        "$env:USERPROFILE\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
    )
    foreach ($c in $candidates) { if (Test-Path $c) { return $c } }
    $g = Get-Command python -ErrorAction SilentlyContinue
    if ($g) { return $g.Source }
    throw "no python runtime found; pass -VenvPython explicitly"
}
$py = Find-MineruPython $VenvPython
$manifestPath = Join-Path $repo "missions\FIN012\evidence\r04r\ROOT04_CACHE_MANIFEST.json"
if (-not (Test-Path $manifestPath)) { throw "manifest not found: $manifestPath (run prewarm first)" }
$manifest = Get-Content $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json

# --- manifest integrity ---
$missing = 0; $digestMismatch = 0; $checked = 0
foreach ($e in $manifest.entries) {
    $f = Join-Path $CacheDir $e.mxr_file
    if (-not (Test-Path $f)) { $missing++; continue }
    $checked++
    $h = (Get-FileHash $f -Algorithm SHA256).Hash.ToLower()
    if ($h -ne $e.mxr_sha256.ToLower()) { $digestMismatch++ }
}
Write-Host ("MANIFEST: entries={0} checked={1} missing={2} digest_mismatch={3}" -f $manifest.entries.Count, $checked, $missing, $digestMismatch)
if ($missing -gt 0 -or $digestMismatch -gt 0) { throw "cache integrity FAILED (missing=$missing mismatch=$digestMismatch)" }

# --- cross-process warm reuse (fresh process = production-restart semantics) ---
$engine = Join-Path $repo "scripts\r04r\r04r07_prewarm.py"
& $py $engine --cache-dir $CacheDir --models $Models --verify-only
if ($LASTEXITCODE -ne 0) { throw "warm-reuse verification FAILED (a shape was not warm)" }
Write-Host "VERIFY OK: manifest digests intact; full inventory warm across a fresh process."
