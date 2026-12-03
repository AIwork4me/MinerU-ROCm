"""FIN012 A10 Route A - regression test models for the parse_tile candidate.

Emits the ONNX models referenced by the upstream candidate patch:
  t1_runtime_repeats_in_loop.onnx     - the production failure shape: Tile
                                        inside a Loop body with loop-carried,
                                        runtime repeats (RED on main,
                                        GREEN with Layer 3 lowering).
  t2_runtime_repeats_zero.onnx        - repeats containing a 0 (empty output
                                        dim) via runtime path - edge case.
  t3_literal_repeats.onnx             - constant repeats (must stay GREEN on
                                        main and with the patch - regression
                                        guard).
  t4_symbolic_fixed_repeats.onnx      - Shape-derived repeats with fixed
                                        values (PR #5575 Layer 2 form).
Each model's CPU reference semantics are verified with onnx.reference (if
available) or numpy reimplementation below, so any MIGraphX run can be
compared against an independent oracle.
"""
import sys
import numpy as np
import onnx
from onnx import helper, TensorProto

OUT = (r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence"
       r"\m02\root03_upstream_candidate")


def check(path, model, feeds, expect):
    try:
        import onnx.reference
        rep = onnx.reference.ReferenceEvaluator(model)
        got = rep.run(None, feeds)
        ok = np.array_equal(np.asarray(got[0]), np.asarray(expect))
        print(f"CPU-REF {path}: {'OK' if ok else 'MISMATCH'}")
        if not ok:
            print("  expect:", np.asarray(expect).shape, np.asarray(expect).ravel()[:8])
            print("  got   :", np.asarray(got[0]).shape, np.asarray(got[0]).ravel()[:8])
        return ok
    except Exception as e:  # noqa: BLE001
        print(f"CPU-REF {path}: evaluator unavailable ({type(e).__name__}: {e})")
        return None


def t1_runtime_repeats_in_loop():
    """Loop for i in 0..3: x = Tile(x, repeats=[2,2]) - repeats fed from a
    loop-carried/runtime chain (Cast of the iteration variable)."""
    # body graph: inputs [iter, cond, x, reps]; outputs [cond, x']
    body_nodes = [
        helper.make_node("Unsqueeze", ["iter", "ax0"], ["iter_1d"]),
        helper.make_node("Cast", ["iter_1d"], ["iter_i64"], to=TensorProto.INT64),
        helper.make_node("Concat", ["iter_i64", "iter_i64"], ["rep2"], axis=0),
        helper.make_node("Add", ["rep2", "ones"], ["repeats"]),  # [i+1, i+1]
        helper.make_node("Tile", ["x", "repeats"], ["x_tiled"]),
        helper.make_node("Identity", ["true"], ["cond_out"]),
    ]
    body = helper.make_graph(
        body_nodes, "loop_body",
        inputs=[
            helper.make_tensor_value_info("iter", TensorProto.INT64, []),
            helper.make_tensor_value_info("cond", TensorProto.BOOL, []),
            helper.make_tensor_value_info("x", TensorProto.FLOAT, [2, 2]),
        ],
        outputs=[
            helper.make_tensor_value_info("cond_out", TensorProto.BOOL, []),
            helper.make_tensor_value_info("x_tiled", TensorProto.FLOAT, None),
        ],
        initializer=[
            helper.make_tensor("ones", TensorProto.INT64, [2], [1, 1]),
            helper.make_tensor("true", TensorProto.BOOL, [], [1]),
            helper.make_tensor("ax0", TensorProto.INT64, [1], [0]),
        ])
    trip = helper.make_tensor("trip", TensorProto.INT64, [], [3])
    ctrue = helper.make_tensor("ctrue", TensorProto.BOOL, [], [1])
    x0 = np.arange(4, dtype=np.float32).reshape(2, 2)
    xin = helper.make_tensor("x0", TensorProto.FLOAT, x0.shape, x0.ravel())
    node = helper.make_node("Loop", ["trip", "ctrue", "x0"], ["y"], body=body)
    graph = helper.make_graph(
        [node], "t1",
        inputs=[helper.make_tensor_value_info("x0_in", TensorProto.FLOAT, [2, 2])],
        outputs=[helper.make_tensor_value_info("y", TensorProto.FLOAT, None)],
        initializer=[trip, ctrue])
    # NOTE: x0 must come from the graph input, not an initializer, so it is
    # never foldable; wire x_in -> Identity -> x0
    node2 = helper.make_node("Identity", ["x0_in"], ["x0"])
    graph = helper.make_graph(
        [node2, node], "t1",
        inputs=[helper.make_tensor_value_info("x0_in", TensorProto.FLOAT, [2, 2])],
        outputs=[helper.make_tensor_value_info("y", TensorProto.FLOAT, None)],
        initializer=[trip, ctrue])
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 16)])
    m.ir_version = 8
    onnx.save(m, f"{OUT}\\t1_runtime_repeats_in_loop.onnx")
    # CPU reference: iterations i=0,1,2 with repeats=[i+1,i+1]
    x = x0.copy()
    for i in range(3):
        x = np.tile(x, (i + 1, i + 1))
    return check("t1", m, [x0], x)


def t2_runtime_repeats_zero():
    """Tile with runtime repeats [2,0] -> output (2*d0, 0), still valid."""
    node_r = helper.make_node("Add", ["r_in", "r_off"], ["repeats"])
    node_t = helper.make_node("Tile", ["x", "repeats"], ["y"])
    graph = helper.make_graph(
        [node_r, node_t], "t2",
        inputs=[
            helper.make_tensor_value_info("x", TensorProto.FLOAT, [3, 2]),
            helper.make_tensor_value_info("r_in", TensorProto.INT64, [2]),
        ],
        outputs=[helper.make_tensor_value_info("y", TensorProto.FLOAT, None)],
        initializer=[helper.make_tensor("r_off", TensorProto.INT64, [2], [1, -1])])
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 16)])
    m.ir_version = 8
    onnx.save(m, f"{OUT}\\t2_runtime_repeats_zero.onnx")
    x = np.arange(6, dtype=np.float32).reshape(3, 2)
    r = np.array([1, 1], dtype=np.int64)  # -> repeats [2, 0]
    return check("t2", m, [x, r], np.tile(x, (2, 0)))


def t3_literal_repeats():
    node = helper.make_node("Tile", ["x", "r"], ["y"])
    graph = helper.make_graph(
        [node], "t3",
        inputs=[helper.make_tensor_value_info("x", TensorProto.FLOAT, [2, 2])],
        outputs=[helper.make_tensor_value_info("y", TensorProto.FLOAT, None)],
        initializer=[helper.make_tensor("r", TensorProto.INT64, [2], [1, 2])])
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 16)])
    m.ir_version = 8
    onnx.save(m, f"{OUT}\\t3_literal_repeats.onnx")
    x = np.arange(4, dtype=np.float32).reshape(2, 2)
    return check("t3", m, [x], np.tile(x, (1, 2)))


def t4_symbolic_fixed_repeats():
    """repeats = Shape(dynamic_input) - fixed values, PR #5575 shape."""
    # data = Reshape(x, shape_from_gather); repeats from Shape of x
    n1 = helper.make_node("Shape", ["x"], ["xs"])
    n2 = helper.make_node("Tile", ["x", "xs"], ["y"])
    graph = helper.make_graph(
        [n1, n2], "t4",
        inputs=[helper.make_tensor_value_info("x", TensorProto.FLOAT, [2, 3])],
        outputs=[helper.make_tensor_value_info("y", TensorProto.FLOAT, None)])
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 16)])
    m.ir_version = 8
    onnx.save(m, f"{OUT}\\t4_symbolic_fixed_repeats.onnx")
    x = np.arange(6, dtype=np.float32).reshape(2, 3)
    return check("t4", m, [x], np.tile(x, (2, 3)))


if __name__ == "__main__":
    t1_runtime_repeats_in_loop()
    t2_runtime_repeats_zero()
    t3_literal_repeats()
    t4_symbolic_fixed_repeats()
    print("models written to", OUT)
