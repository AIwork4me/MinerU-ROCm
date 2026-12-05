"""FA07: clean isolated install chain for the rc.3 wheel.

Install -> Startup -> Validate (policy matrix + planner + scheduler import;
bundled policy sha check) -> Restart (fresh process, stateless re-init) ->
Rollback (uninstall, verify removal). The full Parse/Search/Read product
paths run against the LIVE doclib service via the same wheel's consumer
(IJB fin001) and were verified in FA04-B/C; this chain proves the ARTIFACT
installs and initializes cleanly in an isolated environment.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import venv

WHEEL = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\rc\dist"
    r"\mineru_rocm-1.2.0rc3-py3-none-any.whl")
OUT = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa07"
    r"\FA07_CLEAN_INSTALL_CHAIN.json")
POLICY_SHA = "b1c60470df44b65f3dfca58b582a4763e571095a025854111739ec7275627f87"

SMOKE = r"""
import hashlib, json, pathlib, sys
import mineru_rocm
from mineru_rocm.radeon_ep_perf import (ShapePlanner, TuningPolicyMatrix,
                                        CompileScheduler, CompileTicket)
pkg = pathlib.Path(mineru_rocm.__file__).parent
pol = pkg / "data" / "TUNING_POLICY_DECISION.json"
sha = hashlib.sha256(pol.read_bytes()).hexdigest()
assert sha == "%s", f"bundled policy sha mismatch: {sha}"
m = TuningPolicyMatrix.load(pol, expected_sha256="%s")
assert len(m._cells) == 13
assert m.model_review_pending("ocr_rec") and not m.production_admissible("ocr_rec", (48, 640))
sp = ShapePlanner()
assert sp.plan_det("ocr_det", 1000, 700).bucket_shape == (1000, 700)
assert sp.plan_rec(641).bucket_shape == (48, 641)
print(json.dumps({"version": mineru_rocm.__version__ if hasattr(mineru_rocm,'__version__') else "n/a",
                  "policy_sha16": sha[:16], "cells": len(m._cells), "SMOKE_OK": True}))
""" % (POLICY_SHA, POLICY_SHA)


def run(py, *args, **kw):
    return subprocess.run([str(py), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300, **kw)


def main():
    res = {"wheel": str(WHEEL), "started_local": time.strftime("%Y-%m-%dT%H:%M:%S")}
    import hashlib
    res["wheel_sha256"] = hashlib.sha256(WHEEL.read_bytes()).hexdigest()

    with tempfile.TemporaryDirectory(prefix="fa07_clean_") as td:
        vdir = pathlib.Path(td) / "venv"
        venv.create(vdir, with_pip=True)
        py = vdir / "Scripts" / "python.exe"

        # 1. INSTALL
        r = run(py, "-m", "pip", "install", "--no-index", str(WHEEL))
        res["install"] = {"rc": r.returncode, "tail": (r.stdout + r.stderr).strip()[-160:]}
        # PyYAML dep comes from index; allow fallback install with deps
        if r.returncode != 0:
            r = run(py, "-m", "pip", install := "install", str(WHEEL))
            res["install"] = {"rc": r.returncode, "tail": (r.stdout + r.stderr).strip()[-160:]}

        # 2. STARTUP + 3. VALIDATE (bundled policy sha + gates)
        r = run(py, "-c", SMOKE)
        res["startup_validate"] = {"rc": r.returncode, "out": (r.stdout or "").strip()[:300],
                                   "err": (r.stderr or "").strip()[-200:]}

        # 4. RESTART: fresh process re-initializes statelessly
        r2 = run(py, "-c", SMOKE)
        res["restart"] = {"rc": r2.returncode,
                          "identical_output": (r.stdout or "").strip() == (r2.stdout or "").strip()}

        # 5. ROLLBACK
        r3 = run(py, "-m", "pip", "uninstall", "-y", "mineru-rocm")
        gone = run(py, "-c", "import mineru_rocm")
        res["rollback"] = {"rc": r3.returncode,
                           "package_removed": gone.returncode != 0}

    ok = (res["install"]["rc"] == 0 and res["startup_validate"]["rc"] == 0
          and res["restart"]["rc"] == 0 and res["restart"]["identical_output"]
          and res["rollback"]["package_removed"])
    res["verdict"] = "CLEAN_INSTALL_CHAIN_PASS" if ok else "CHAIN_INCOMPLETE"
    res["parse_search_read_note"] = ("full product paths (parse/search/read) verified live in FA04-B/C "
                                     "against the doclib service via CLI/API/local-service/typed-gateway")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(res["verdict"])


if __name__ == "__main__":
    main()
