# ROOT-03 upstream fix research — 2026-12-03 (A10 Route A)

Research agent report condensed; full sources cited inline. Repo fact:
upstream lives at **ROCm/AMDMIGraphX** (default branch `develop`); the
older `ROCm/MIGraphX` name 404s.

## Upstream state of parse_tile.cpp

- develop@2026-12-03 `parse_tile::parse()` still does
  `args[1]->eval()` + `check_arg_empty(...)` → throws
  `PARSE_TILE: dynamic shape is not supported` for any non-literal repeats.
- File history: only 3 commits ever (created 2020 refactor #699; license
  2022; 2026-01-13 #4385 switched lowering to `op::builder::add("tile")`).
  **No dynamic-repeats support has landed.**
- Two OPEN PRs (both 2026-11-18, klin-amd), neither fixes the SLANet case:
  - **#5575** "Read ONNX Tile repeats from sym_eval when eval is empty" —
    covers repeats derived from `Shape()` of a dynamic input with FIXED
    values; explicitly still throws for runtime values.
  - **#5574** "Parse ONNX Tile of a dynamic input" — dynamic INPUT with
    constant repeats, via concat-of-copies in the op builder.
- Gap: inside a Loop body, repeats is a submodule PARAMETER — eval() is
  empty and (without symbolic shapes) sym_eval() too. **Runtime-valued
  repeats need a lowering or a runtime op.**

## Available runtime building blocks (develop)

`gather` (dynamic output shape from indices), `dynamic_range`
(runtime length), `broadcast_with_dims` (runtime dims; GPU host-read
precedent #5531), `concat` (dynamic shape compute), `dimensions_of`,
`allocate`/`fill`, 2-input `reshape`, pointwise arithmetic. There is NO
runtime `tile` op.

## Candidate (see 0001-*.patch in root03_upstream_candidate/)

Three-layer dispatch: literal → sym_eval-fixed (rebased #5575) →
**Layer 3 runtime lowering** into `dimensions_of → mul/concat →
dynamic_range → div/mod unravel → gather → allocate/2-input reshape`,
all inside the enclosing module so Loop bodies re-evaluate repeats each
iteration. `repeats[i]==0` → empty output. Status: CANDIDATE, NOT
COMPILED (no local MIGraphX build env); regression models + CPU oracles
included (t1 red/green pair verified against the production EP:
t1 CPU PASS (12,12) vs AMDGPU EP exact production PARSE_TILE error;
t2 zero-repeat, t3 literal, t4 symbolic-fixed all CPU PASS).

## EP-embedded MIGraphX version

The shipping ORT AMDGPU EP plugin (WinML-serviced, KB5136903 → plugin
2.2611.1.0) embeds a develop-branch snapshot (onnxruntime-ep-amdgpu
build script pins `git checkout develop`), post-2.19, pre-2026-11-18.
No public manifest maps Adrenalin 26.11.2 to an exact hash. ⇒ per the
amendment: upstream candidate success ≠ production EP fixed; the two
statuses are tracked separately.

## Sources

- https://github.com/ROCm/AMDMIGraphX/blob/develop/src/onnx/parse_tile.cpp
- https://github.com/ROCm/AMDMIGraphX/pull/5575, /pull/5574, /pull/4385
- https://github.com/ROCm/AMDMIGraphX/blob/develop/src/onnx/parse_{expand,range,constant_of_shape}.cpp
- https://github.com/ROCm/AMDMIGraphX/blob/develop/src/include/migraphx/op/{gather,dynamic_range,broadcast_with_dims,dimensions_of,reshape}.hpp
- https://github.com/onnxruntime/onnxruntime-ep-amdgpu (+ build_migraphx_ep_standalone.sh)
- https://support.microsoft.com/en-us/servicing/os/windows/ai-components/2026/11/kb5136903-windows-11-24h2-25h2-26h2-ml-model
- https://onnx.ai/onnx/operators/onnx__Tile.html
