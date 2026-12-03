# Rollback Guide — MinerU-ROCm RC 1.1.0-rc.1

## What an RC upgrade touches

| Layer | Changed by RC | Rollback action |
|---|---|---|
| MinerU-ROCm source | git commit pin | `git checkout <previous pin>` in both repos |
| Python env | `.runtime\rc-venv` (isolated) | recreate venv at previous commit (or delete) |
| Models | NOTHING — digest-pinned, shared | none |
| VLM engine binary | NOTHING — prebuilt pin `aaf567c3…` unchanged | none |
| AMDGPU EP / MIGraphX | NOTHING — system-serviced, untouched | none |
| Driver/ROCm | NEVER touched by RC scripts | n/a |
| Parse cache | keyed by (doc, tier, parser_version) | old artifacts remain valid; no migration |

## Procedure

```powershell
# 1. stop services cleanly (GPU release verified)
deploy\stop-service.ps1
# 2. repoint both repos to the previous consumer-verified commit
cd MinerU-ROCm;  git checkout <PREV_RC_COMMIT>
cd Inclusive-JobBot; git checkout <PREV_CONSUMER_COMMIT>
# 3. recreate the venv at that commit (isolated; ~minutes)
python -m venv .runtime\rc-venv; .runtime\rc-venv\Scripts\pip install -e .
# 4. verify
deploy\check-environment.ps1; deploy\smoke-test.ps1
```

Data safety: evidence artifacts and parse caches are append-only and
version-keyed; rolling back never mutates them. Evidence produced by the RC
stays attributable to its parser_version and artifact digests.

## Failure containment

- Smoke-test failure after upgrade → automatic guidance: stop service,
  rollback (above), report diagnostics bundle (`collect-diagnostics.ps1`).
- Never force-push, never rewrite evidence history.
