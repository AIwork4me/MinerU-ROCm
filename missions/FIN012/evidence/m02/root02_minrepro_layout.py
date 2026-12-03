"""FIN012 A11 / ROOT-02 - minimal reproducers for the Loop standard-layout
failure ('standard: loop: Shapes are not in standard layout',
check_shapes.hpp / loop.hpp:58 check_shapes{inputs}.standard()).

Each model is a Loop whose loop-carried input is produced by a different
ONNX op class; MIGraphX lowers some of them to non-standard layout
instructions (transpose views, stride-0 broadcasts). Running each on the
production AMDGPU EP isolates which producer class triggers the failure;
CPU EP must PASS all (ORT CPU materializes layouts).

  m1_transpose_input  - carried input = Transpose output (transpose view)
  m2_expand_input     - carried input = Expand output (multibroadcast)
  m3_constofshape_dyn - carried input = ConstantOfShape with dynamic shape
                        (mfr pattern: shape derived from graph input Shape)
  m4_concat_transpose - carried input = Concat of two Transpose outputs
  m5_clean_control    - carried input = plain Add of graph input (standard)
"""
import pathlib
import subprocess
import sys

import numpy as np
import onnx
import onnxruntime as ort
from onnx import helper, TensorProto

OUT = (r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence"
       r"\m02\root02_minrepro")

# Loop body shared by all: y = x + 1 (elementwise, standard-friendly)
def make_body(shape):
    nodes = [
        helper.make_node("Add", ["x", "one_f"], ["xp1"]),
        helper.make_node("Identity", ["true"], ["cond_out"]),
    ]
    return helper.make_graph(
        nodes, "body",
        inputs=[
            helper.make_tensor_value_info("iter", TensorProto.INT64, []),
            helper.make_tensor_value_info("cond", TensorProto.BOOL, []),
            helper.make_tensor_value_info("x", TensorProto.FLOAT, shape),
        ],
        outputs=[
            helper.make_tensor_value_info("cond_out", TensorProto.BOOL, []),
            helper.make_tensor_value_info("xp1", TensorProto.FLOAT, shape),
        ],
        initializer=[
            helper.make_tensor("one_f", TensorProto.FLOAT, [1], [1.0]),
            helper.make_tensor("true", TensorProto.BOOL, [], [1]),
        ])


def wrap_loop(prefix_nodes, name, in_shape=(2, 2), carried_shape=(2, 2),
              out_shape=(2, 2)):
    node_loop = helper.make_node("Loop", ["trip", "ctrue", "x0"], ["y"],
                                 body=make_body(carried_shape))
    graph = helper.make_graph(
        prefix_nodes + [node_loop], name,
        inputs=[helper.make_tensor_value_info("x_in", TensorProto.FLOAT,
                                              list(in_shape))],
        outputs=[helper.make_tensor_value_info("y", TensorProto.FLOAT,
                                               list(out_shape))],
        initializer=[
            helper.make_tensor("trip", TensorProto.INT64, [], [2]),
            helper.make_tensor("ctrue", TensorProto.BOOL, [], [1]),
        ])
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 16)])
    m.ir_version = 8
    onnx.save(m, fr"{OUT}\{name}.onnx")


def build_all():
    # m1: x0 = Transpose(x_in) -> carried input is a transpose view
    wrap_loop([helper.make_node("Transpose", ["x_in"], ["x0"], perm=[1, 0])],
              "m1_transpose_input")
    # m2: x0 = Expand(x_in, [2,2]) - multibroadcast view (shape preserved
    # so the carried shape matches the body)
    wrap_loop([helper.make_node("Expand", ["x_in", "shape2_2"], ["x0"])],
              "m2_expand_input")
    # m3: x0 = Reshape(x_in, [4,1]) - layout-changing but MIGraphX-lowered
    # as a standard reshape (control for "shape-changing but standard")
    wrap_loop([helper.make_node("Reshape", ["x_in", "xs_r"], ["x0"])],
              "m3_reshape_4x1", carried_shape=(4, 1), out_shape=(4, 1))
    # m4: x0 = Concat(Transpose(x_in), Transpose(x_in))
    n1 = helper.make_node("Transpose", ["x_in"], ["xt"], perm=[1, 0])
    wrap_loop([n1,
               helper.make_node("Concat", ["xt", "xt"], ["x0"], axis=0)],
              "m4_concat_transpose", carried_shape=(4, 2), out_shape=(4, 2))
    # m5: clean control: x0 = Add(x_in, one) - standard layout all the way
    wrap_loop([helper.make_node("Add", ["x_in", "one_g"], ["x0"])],
              "m5_clean_control")


def extra_initializers():
    # m2 needs shape2_2; m3 needs xs_r; m5 needs one_g - patch after save
    for name, tensor in {
        "m2_expand_input": helper.make_tensor("shape2_2", TensorProto.INT64,
                                              [2], [2, 2]),
        "m3_reshape_4x1": helper.make_tensor("xs_r", TensorProto.INT64,
                                             [2], [4, 1]),
        "m5_clean_control": helper.make_tensor("one_g", TensorProto.FLOAT,
                                               [1], [1.0]),
    }.items():
        p = fr"{OUT}\{name}.onnx"
        m = onnx.load(p)
        m.graph.initializer.append(tensor)
        onnx.save(m, p)


def run_all():
    results = {}
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2')"
         ".InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ort.register_execution_provider_library(
        "AMDGPUExecutionProvider",
        str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"))
    devs = [d for d in ort.get_ep_devices()
            if d.ep_name == "AMDGPUExecutionProvider"]
    x = np.arange(4, dtype=np.float32).reshape(2, 2)
    for name in ["m1_transpose_input", "m2_expand_input",
                 "m3_reshape_4x1", "m4_concat_transpose",
                 "m5_clean_control"]:
        feeds = {"x_in": x}
        # CPU baseline
        try:
            s = ort.InferenceSession(fr"{OUT}\{name}.onnx",
                                     providers=["CPUExecutionProvider"])
            got = s.run(None, feeds)[0]
            cpu = f"PASS {got.shape}"
        except Exception as e:  # noqa: BLE001
            cpu = f"ERROR {str(e)[:80]}"
        # AMDGPU EP
        try:
            so = ort.SessionOptions(); so.log_severity_level = 3
            so.add_provider_for_devices([devs[0]], {})
            s2 = ort.InferenceSession(fr"{OUT}\{name}.onnx", so)
            got2 = s2.run(None, feeds)[0]
            ep = f"PASS {got2.shape}"
        except Exception as e:  # noqa: BLE001
            msg = str(e).replace("\n", " ")
            ep = "RED: " + msg[:140]
        results[name] = {"cpu": cpu, "amdgpu_ep": ep}
        print(f"{name}\n  CPU : {cpu}\n  EP  : {ep}")
    return results


if __name__ == "__main__":
    import os, json, datetime as dt
    os.makedirs(OUT, exist_ok=True)
    build_all()
    extra_initializers()
    res = run_all()
    out_json = fr"{OUT}\ROOT02_MINREPRO_RESULTS.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"schema_version": 1,
                   "artifact_id": "FIN012_ROOT02_MINREPRO",
                   "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
                       "%Y-%m-%dT%H:%M:%SZ"),
                   "results": res}, f, indent=1, ensure_ascii=False)
    print("wrote", out_json)
