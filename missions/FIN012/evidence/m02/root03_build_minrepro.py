#!/usr/bin/env python3
"""ROOT-03 minimal reproducer GENERATOR (binary .onnx is gitignored; regenerate).

Builds the 20-line Loop+dynamic-repeats-Tile graph that reproduces the
production slanet-plus failure through the AMDGPU EP:

    C:\\j\\AMDMIGraphX\\src\\onnx\\checks.cpp:35: check_arg_empty:
    PARSE_TILE: dynamic shape is not supported

Run under the winml venv (has onnx + onnxruntime-windowsml):
    .runtime/winml/venv/Scripts/python.exe missions/FIN012/evidence/m02/root03_build_minrepro.py [out.onnx]

CPU reference: output grows per iteration (tile repeats = iter+1 on dims 0/1),
final shape (6,6,2,2) for trip=3.
"""
from __future__ import annotations

import sys

import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto

OUT = (sys.argv[1] if len(sys.argv) > 1 else
       r"missions\FIN012\evidence\m02\root03_minrepro_dynamic_tile_in_loop.onnx")

body_in = [
    helper.make_tensor_value_info("iter", TensorProto.INT64, []),
    helper.make_tensor_value_info("cond", TensorProto.BOOL, []),
    helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 1, 2, 2]),
]
nodes = [
    helper.make_node("Unsqueeze", ["iter", "ax0"], ["iter_u"], name="Unsqueeze.iter"),
    helper.make_node("Cast", ["iter_u"], ["iter_f"], to=TensorProto.FLOAT, name="Cast.iter"),
    helper.make_node("Add", ["iter_f", "one_f"], ["rep_f"], name="Add.rep"),
    helper.make_node("Cast", ["rep_f"], ["rep_i"], to=TensorProto.INT64, name="Cast.rep"),
    helper.make_node("Concat", ["rep_i", "rep_i", "one_i", "one_i"], ["repeats"],
                     axis=0, name="Concat.repeats"),
    helper.make_node("Tile", ["x", "repeats"], ["y"], name="Tile.dynamic"),
    helper.make_node("Identity", ["cond"], ["cond_out"], name="Cond.pass"),
]
body = helper.make_graph(nodes, "resize_loop_body", body_in,
    [helper.make_tensor_value_info("cond_out", TensorProto.BOOL, []),
     helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 1, "dim_y", "dim_y"])])
loop = helper.make_node("Loop", ["trip", "true", "x0"], ["yf"], body=body, name="Loop.0")
graph = helper.make_graph([loop], "root03_minrepro",
    [helper.make_tensor_value_info("x0", TensorProto.FLOAT, [1, 1, 2, 2])],
    [helper.make_tensor_value_info("yf", TensorProto.FLOAT, [1, 1, "dim_y", "dim_y"])],
    initializer=[
        numpy_helper.from_array(np.array(3, dtype=np.int64), "trip"),
        numpy_helper.from_array(np.array(True), "true"),
        numpy_helper.from_array(np.array([0], dtype=np.int64), "ax0"),
        numpy_helper.from_array(np.array([1.0], dtype=np.float32), "one_f"),
        numpy_helper.from_array(np.array([1], dtype=np.int64), "one_i"),
    ])
m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 16)])
m.ir_version = 8
onnx.save(m, OUT)
onnx.checker.check_model(m)
print("wrote + checker OK:", OUT)

import onnxruntime as ort  # noqa: E402  CPU semantic reference
sess = ort.InferenceSession(OUT, providers=["CPUExecutionProvider"])
x = np.arange(4, dtype=np.float32).reshape(1, 1, 2, 2)
out = sess.run(None, {"x0": x})[0]
assert out.shape == (6, 6, 2, 2), out.shape
print("CPU reference OK:", out.shape)
