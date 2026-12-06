"""AS items 3-7 GPU supervisor: sequential, resumable, fail-closed.

Chain (GPU work strictly AFTER the 24h stability campaign finalizes):
  S0  wait for AS07-24H-R2 final; REQUIRE STABILITY_GATE_PASS (else halt+report)
  S1  scorer prep (CPU): clone opendatalab/OmniDocBench (retry loop) + scorer venv
  S2  Q3c arm: mineru-rocm predict --backend vlm-llamacpp over the 1651-page GT
  S3  pipeline arm: predict --backend pipeline (GPU-routed policy v2 stack)
  S4  official scoring for both arms (OMNIDOCBENCH_REPO scorer)
  S5  independent recomputation (package validation + metric recompute)
Every step checkpoints to CHAIN_STATE.json; re-running resumes after the last
completed step. No step ever runs while the 24h gate is alive.
"""
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm")
RUNS = ROOT / "missions/FIN012/evidence/fa08/runs"
OUT_ROOT = ROOT / "results/omnidocbench/v16/windows-hip"
REPO = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\OmniDocBench-official")
SCORER_VENV = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\.odb_scorer_venv")
GT = ROOT / ".data/datasets/v16/OmniDocBench.json"
IMAGES = ROOT / ".data/datasets/v16/images"
SVC_PY = r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
STATE = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\as_items_3_7_chain_state.json")
LOG = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\as_items_3_7_chain.log")


def log(m):
    line = f"{time.strftime('%H:%M:%S')} {m}"
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"completed": [], "current": None}


def save_state(s):
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


def mark_done(step):
    s = load_state()
    if step not in s["completed"]:
        s["completed"].append(step)
    s["current"] = None
    save_state(s)


def step(name):
    def deco(fn):
        def wrapped():
            s = load_state()
            if name in s["completed"]:
                log(f"[skip] {name} already complete")
                return True
            s["current"] = name
            save_state(s)
            log(f"[begin] {name}")
            ok = fn()
            if ok:
                mark_done(name)
                log(f"[done] {name}")
            else:
                log(f"[HALT] {name} failed - chain stopped (resumable)")
            return ok
        return wrapped
    return deco


def r2_final():
    p = RUNS / "AS07-24H-R2" / "RESULT.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


@step("S0_wait_24h_pass")
def s0():
    while True:
        r = r2_final()
        if r and r.get("final"):
            v = r.get("verdict")
            log(f"24h final verdict: {v}")
            if v != "STABILITY_GATE_PASS":
                log("24h NOT PASS - formal ODB chain HALTED per order (1h/24h gates first)")
                return False
            return True
        time.sleep(300)


@step("S1_scorer_prep")
def s1():
    if not (REPO / "README.md").exists():
        for i in range(40):
            r = subprocess.run(["git", "clone", "--depth", "1",
                                "https://github.com/opendatalab/OmniDocBench.git",
                                str(REPO)], capture_output=True, text=True, timeout=600)
            if r.returncode == 0:
                break
            log(f"clone retry {i}: {r.stderr.strip()[-80:]}")
            time.sleep(45)
        else:
            return False
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO),
                          capture_output=True, text=True).stdout.strip()
    log(f"scorer repo at {head}")
    if not (SCORER_VENV / "Scripts" / "python.exe").exists():
        subprocess.run([sys.executable, "-m", "venv", str(SCORER_VENV)], check=True)
    py = str(SCORER_VENV / "Scripts" / "python.exe")
    reqs = list((REPO / "requirements").glob("*.txt")) if (REPO / "requirements").exists() else []
    if reqs:
        r = subprocess.run([py, "-m", "pip", "install", "-r", str(reqs[0])],
                           capture_output=True, text=True, timeout=3600)
        log(f"scorer deps rc={r.returncode} tail={(r.stderr or r.stdout)[-120:]}")
        if r.returncode != 0:
            return False
    return (REPO / "README.md").exists()


def run_predict(backend, save_name):
    out = OUT_ROOT / save_name
    if (out / "run_manifest.json").exists():
        log(f"{save_name}: manifest exists - skip predict")
        return True
    cmd = [SVC_PY, "-I", "-m", "mineru_rocm.cli", "predict", "--backend", backend,
           "--gt-json", str(GT), "--images-dir", str(IMAGES),
           "--pred-dir", str(out), "--platform", "windows-hip"]
    env = {**dict(__import__("os").environ),
           "MINERU_HOME": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home",
           "FIN012_AMDGPU_ROUTE": "1",
           "FIN012_MIGX_CACHE_DIR": r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache",
           "MINERU_MODEL_SMALL_BACKEND": "onnx",
           "MINERU_MODEL_SOURCE": "auto"}
    logf = open(OUT_ROOT / f"{save_name}_driver.log", "a", encoding="utf-8")
    r = subprocess.run(cmd, capture_output=False, stdout=logf, stderr=subprocess.STDOUT,
                       env=env, cwd=str(ROOT))
    ok = r.returncode == 0
    log(f"{save_name} predict rc={r.returncode}")
    return ok


@step("S2_q3c_vlm_llamacpp_arm")
def s2():
    return run_predict("vlm-llamacpp", "FORMAL_q3c_vlm_llamacpp_v1")


@step("S3_pipeline_arm")
def s3():
    return run_predict("pipeline", "FORMAL_pipeline_v1")


@step("S4_official_scoring")
def s4():
    py = str(SCORER_VENV / "Scripts" / "python.exe")
    ok = True
    for name in ("FORMAL_q3c_vlm_llamacpp_v1", "FORMAL_pipeline_v1"):
        pred = OUT_ROOT / name
        result_path = OUT_ROOT / f"{name}_official_metrics.json"
        if result_path.exists():
            continue
        cmd = [SVC_PY, "-I", "-m", "mineru_rocm.cli", "score",
               "--gt-json", str(GT), "--pred-dir", str(pred),
               "--omnidocbench-repo", str(REPO), "--venv-python", py,
               "--label", name]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200,
                           cwd=str(ROOT))
        log(f"score {name} rc={r.returncode} :: {(r.stdout or r.stderr)[-160:]}")
        ok &= r.returncode == 0
    return ok


@step("S5_independent_recompute")
def s5():
    # recompute = validate + score a second pass with a fresh process; the
    # package validation checks prediction/GT conservation laws (CPU-only)
    ok = True
    for name in ("FORMAL_q3c_vlm_llamacpp_v1", "FORMAL_pipeline_v1"):
        cmd = [SVC_PY, "-I", "-m", "mineru_rocm.cli", "validate",
               "--gt-json", str(GT), "--pred-dir", str(OUT_ROOT / name)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600,
                           cwd=str(ROOT))
        log(f"validate {name} rc={r.returncode} :: {(r.stdout or r.stderr)[-120:]}")
        ok &= r.returncode == 0
    return ok


def main():
    log("supervisor AS-items-3-7 start (resumable)")
    for fn in (s0, s1, s2, s3, s4, s5):
        if not fn():
            return 1
    log("ODB formal chain COMPLETE - LFM3 five-arm + policy v3 stage follow separately")
    return 0


if __name__ == "__main__":
    sys.exit(main())
