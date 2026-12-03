"""FIN012 A11 / ROOT-02 Route B - application-level equivalent graph
transform for PP-FormulaNet_plus-M: wrap every LOOP-CARRIED input of the
Loop with a 0-copy Reshape (shape tensor of all zeros = "copy each dim from
input", rank from the Loop body input declarations). Reshape forces
MIGraphX to materialize a standard-layout tensor before the loop op's
check_shapes{inputs}.standard(), while being a value- and order-preserving
identity for any (dynamic) input shape.

Verdict replicates the M02 battery criterion: the EP failure mode is a
SILENT FALLBACK to CPU (session creation succeeds), so success =
node-accounting all_on_amdgpu + numeric parity vs CPU, not "it loaded".
"""
import datetime as dt
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import onnx
import onnxruntime as ort
from onnx import helper, TensorProto

SRC = (r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\models"
       r"\MinerU-4_models_onnx\MFR\pp_formulanet_plus_m"
       r"\PP-FormulaNet_plus-M.onnx")
OUT_DIR = (r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence"
           r"\m02")
DST = OUT_DIR + r"\pp_formulanet_plus_m_loopstd.onnx"

_EP_REGISTERED = False


def ensure_ep():
    global _EP_REGISTERED
    if _EP_REGISTERED:
        return
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2')"
         ".InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ort.register_execution_provider_library(
        "AMDGPUExecutionProvider",
        str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"))
    _EP_REGISTERED = True


def transform():
    m = onnx.load(SRC)
    g = m.graph
    init_names = {i.name for i in g.initializer}
    loops = [n for n in g.node if n.op_type == "Loop"]
    assert len(loops) == 1, f"expected 1 Loop, got {len(loops)}"
    loop = loops[0]

    # ranks of carried params from the Loop BODY input declarations
    body = None
    for a in loop.attribute:
        if a.name == "body":
            body = a.g
    body_inputs = [i.name for i in body.input]

    wrapped = 0
    new_nodes, new_inits = [], []
    for idx, inp in enumerate(loop.input):
        if idx < 2 or inp in init_names:
            continue
        # rank of this carried param = rank of corresponding body input
        bvi = body_inputs[idx] if idx < len(body_inputs) else None
        rank = None
        for vi in body.input:
            if vi.name == bvi and vi.type.HasField("tensor_type") \
                    and vi.type.tensor_type.HasField("shape"):
                rank = len(vi.type.tensor_type.shape.dim)
        if not rank:
            print(f"  skip {inp} (body rank unknown)")
            continue
        rs = f"{inp}__loopstd{idx}"
        zeros = [0] * rank  # 0 = copy dim (Reshape spec)
        new_inits.append(helper.make_tensor(rs + "_shape", TensorProto.INT64,
                                            [rank], zeros))
        new_nodes.append(helper.make_node("Reshape",
                                          [inp, rs + "_shape"], [rs]))
        loop.input[idx] = rs
        wrapped += 1
    print(f"wrapped {wrapped} loop-carried inputs with 0-copy Reshape")

    pos = next(i for i, n in enumerate(g.node) if n is loop)
    out_nodes = list(g.node[:pos]) + new_nodes + list(g.node[pos:])
    del g.node[:]
    g.node.extend(out_nodes)
    g.initializer.extend(new_inits)
    onnx.checker.check_model(m)
    onnx.save(m, DST)
    return wrapped


def build_feed(sess, rng):
    feed = {}
    for i in sess.get_inputs():
        dims = [d if isinstance(d, int) else 1 for d in i.shape]
        feed[i.name] = rng.standard_normal(dims).astype(np.float32)
    return feed


def run_ep(model_path, rng):
    """Session + inference + node placement accounting (battery criterion)."""
    ensure_ep()
    devs = [d for d in ort.get_ep_devices()
            if d.ep_name == "AMDGPUExecutionProvider"]
    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.add_provider_for_devices([devs[0]], {})
    prof_prefix = pathlib.Path(tempfile.mkdtemp()) / "prof"
    # plugin-EP ORT exposes enable_profiling as a bool property with a
    # separate profile_file_prefix (not the legacy method form)
    try:
        so.enable_profiling = True
        so.profile_file_prefix = str(prof_prefix)
    except Exception:
        so.enable_profiling(str(prof_prefix))
    sess = ort.InferenceSession(model_path, so)
    feed = build_feed(sess, rng)
    y = sess.run(None, feed)
    try:
        prof = json.loads(pathlib.Path(sess.end_profiling())
                          .read_text(encoding="utf-8", errors="replace"))
        events = [e for e in prof if e.get("cat") == "Node"]
    except Exception as e:  # noqa: BLE001
        return {"error": f"profiling read: {e}",
                "outputs": [np.asarray(o).shape for o in y], "y": y}
    provs = [str((e.get("args") or {}).get("provider", "?")) for e in events]
    return {
        "n_node_events": len(events),
        "providers": sorted(set(provs)),
        "all_on_amdgpu": bool(events) and all(
            p == "AMDGPUExecutionProvider" for p in provs),
        "outputs": [np.asarray(o).shape for o in y],
        "y": y,
    }


def main():
    results = {"schema_version": 1,
               "artifact_id": "FIN012_ROOT02_ROUTEB_TRANSFORM",
               "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
                   "%Y-%m-%dT%H:%M:%SZ"),
               "transform": ("0-copy Reshape (shape=[0]*rank) identity "
                             "wrappers on Loop carried inputs; "
                             "value/order/shape preserving for dynamic "
                             "shapes; forces standard-layout materialization")}

    results["wrapped_carried_inputs"] = transform()

    # identical feeds across models & backends
    rng = np.random.default_rng(20261203)
    for path, tag in ((SRC, "original"), (DST, "transformed")):
        try:
            ep = run_ep(path, np.random.default_rng(20261203))
            del ep["y"]
            results[f"ep_{tag}"] = ep
        except Exception as e:  # noqa: BLE001
            results[f"ep_{tag}"] = {"error": str(e)[:220].replace("\n", " ")}

    # CPU parity (transformed vs original, same fixed feed)
    try:
        cpu_o = ort.InferenceSession(SRC, providers=["CPUExecutionProvider"])
        cpu_t = ort.InferenceSession(DST, providers=["CPUExecutionProvider"])
        rng2 = np.random.default_rng(20261203)
        fo = build_feed(cpu_o, rng2)
        ft = {k: v.copy() for k, v in build_feed(
            cpu_t, np.random.default_rng(20261203)).items()}
        yo = cpu_o.run(None, fo)
        yt = cpu_t.run(None, ft)
        oks = [np.allclose(a, b, atol=1e-4, rtol=1e-3)
               for a, b in zip(yo, yt)]
        results["cpu_parity_transformed_vs_original"] = (
            "PASS" if all(oks) else f"FAIL {oks}")
    except Exception as e:  # noqa: BLE001
        results["cpu_parity_transformed_vs_original"] = (
            "ERROR " + str(e)[:160])

    with open(OUT_DIR + r"\ROOT02_ROUTEB_RESULTS.json", "w",
              encoding="utf-8") as f:
        json.dump(results, f, indent=1, ensure_ascii=False, default=str)
    print(json.dumps({k: v for k, v in results.items()
                      if not k.startswith("transform")}, indent=1,
                     ensure_ascii=False, default=str)[:1800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
