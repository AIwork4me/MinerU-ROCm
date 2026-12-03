"""FIN012 A11 / ROOT-02 — PP-FormulaNet_plus-M Loop input layout trace.

The MIGraphX `loop` op's compute_shape requires ALL Loop inputs to be in
standard (row-major contiguous) layout (src/include/migraphx/op/loop.hpp:58
`check_shapes{inputs, *this}.standard().has_at_least(2)`). The EP failure
'standard: loop: Shapes are not in standard layout' therefore fires when an
ONNX input of a Loop node maps to a MIGraphX instruction carrying a
non-standard layout (transpose view / stride-0 broadcast).

This script walks the ONNX graph, finds Loop nodes, and traces each Loop
input back through producers, flagging ops whose MIGraphX lowering can yield
non-standard layouts without materialization:
  - Transpose               -> transpose view (non-standard strides)
  - Expand                  -> multibroadcast (stride-0 dims)
  - Squeeze/Unsqueeze on a transposed view
  - Reshape with permuted strides (input produced by Transpose)
  - binary math op that broadcasts a Loop-input-tensor (implicit stride-0)
It prints, per Loop, the full producer chain of every loop-carried input with
shapes, and a ranked suspect list.
"""
import sys
from collections import defaultdict

import onnx

MODEL = (r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\models"
         r"\MinerU-4_models_onnx\MFR\pp_formulanet_plus_m"
         r"\PP-FormulaNet_plus-M.onnx")

NONSTD_OPS = {"Transpose", "Expand", "Tile"}
PROPAGATING = {"Reshape", "Squeeze", "Unsqueeze", "Slice", "Gather", "Identity",
               "Add", "Sub", "Mul", "Div", "Concat"}


def tensor_shape(graph, name, init_names):
    vi = None
    for v in list(graph.value_info) + list(graph.output) + list(graph.input):
        if v.name == name:
            vi = v
            break
    if vi is None or not vi.type.tensor_type.HasField("shape"):
        return None
    dims = []
    for d in vi.type.tensor_type.shape.dim:
        dims.append(d.dim_value if d.HasField("dim_value") else d.dim_param or "?")
    return dims


def main():
    m = onnx.load(MODEL)
    g = m.graph
    producers = {}
    for n in g.node:
        for o in n.output:
            producers[o] = n
    inits = {i.name for i in g.initializer}

    loops = [n for n in g.node if n.op_type == "Loop"]
    print(f"graph: {len(g.node)} nodes, {len(loops)} Loop nodes, "
          f"{len(inits)} initializers")

    for lp in loops:
        print("=" * 78)
        print(f"Loop '{lp.name}' inputs: {list(lp.input)}")
        body = None
        for a in lp.attribute:
            if a.name == "body":
                body = a.g
        if body is None:
            print("  (no body attr)")
            continue
        # body graph inputs: [max_iter(optional), cond, carried deps...]
        body_inputs = [i.name for i in body.input]
        print(f"  body graph inputs: {body_inputs}")
        print(f"  body: {len(body.node)} nodes, outputs "
              f"{[o.name for o in body.output]}")

        # skip first two (iter, cond) per ONNX Loop spec when present
        deps = list(lp.input)
        if len(body_inputs) >= 2:
            carried = list(zip(body_inputs[2:], deps[2:]))
        else:
            carried = []

        for body_param, outer_input in carried:
            print(f"\n  -- carried input '{outer_input}' (body param "
                  f"'{body_param}')")
            # trace producer chain in OUTER graph
            chain = []
            cur = outer_input
            depth = 0
            while cur is not None and depth < 12:
                if cur in inits:
                    chain.append(("initializer", cur,
                                  tensor_shape(g, cur, inits)))
                    break
                node = producers.get(cur)
                if node is None:
                    chain.append(("graph-input", cur,
                                  tensor_shape(g, cur, inits)))
                    break
                chain.append((node.op_type, node.name,
                              tensor_shape(g, cur, inits)))
                cur = node.input[0] if node.input else None
                depth += 1
            for op, nm, shp in chain:
                flag = " <<< NONSTD-PRODUCER" if op in NONSTD_OPS else ""
                print(f"     [{op}] {nm} shape={shp}{flag}")

        # also scan body for layout-relevant ops feeding body outputs
        body_producers = {}
        for n in body.node:
            for o in n.output:
                body_producers[o] = n
        flagged = []
        for n in body.node:
            if n.op_type in NONSTD_OPS:
                flagged.append((n.op_type, n.name, list(n.input)))
        print(f"\n  body nonstd-layout op instances: {len(flagged)}")
        from collections import Counter
        print("  " + str(Counter(f[0] for f in flagged)))

    return 0


if __name__ == "__main__":
    sys.exit(main())
