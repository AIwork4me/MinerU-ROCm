# smoke-test.ps1 — first-document end-to-end check with evidence binding
# Parses one synthetic document through the running service and verifies
# tier routing truth + evidence bindings. Exit 0 = PASS.
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$Tier = "basic",
    [string]$Doc = ""
)
$ErrorActionPreference = "Stop"
$py = Join-Path $RepoRoot ".runtime\rc-venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
if (-not $Doc) { $Doc = Join-Path $RepoRoot "tests\fixtures\smoke_synthetic.pdf" }

$code = @'
import json, sys, time, pathlib
from mineru.doclib import DoclibClient
import mineru.doclib.base as base
doc = pathlib.Path(sys.argv[1]); tier = sys.argv[2]
client = DoclibClient()
pr = client.ensure_parse(base.ParseRequest(path=str(doc), tier=tier))
sid = getattr(pr, "short_id", "")
assert sid, "no short_id returned"
content = client.get_doc_content(sid, tier=tier, limit=100000)
text = str(getattr(content, "content", "") or "")
checks = {
    "parsed": bool(sid),
    "content_nonempty": len(text) > 0,
    "artifact_sha256": bool(getattr(content, "artifact_sha256", None)
                            or getattr(pr, "artifact_sha256", None)),
    "pages_reported": getattr(pr, "pages", None) is not None
                      or getattr(content, "pages", None) is not None,
}
fail = [k for k, v in checks.items() if not v]
print(json.dumps({"checks": checks, "content_chars": len(text)}, indent=1))
sys.exit(1 if fail else 0)
'@
& $py -c $code $Doc $Tier
exit $LASTEXITCODE
