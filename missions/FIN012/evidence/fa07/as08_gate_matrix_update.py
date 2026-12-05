"""AS08: update FIN012_FINAL_GATE_MATRIX.json G00-G17 with AS-window
statuses (execution / evidence / independent-review / qualification axes),
preserving v1.8/FA history inside each gate. Run AFTER AS05/AS07 verdicts
are known (passed as args)."""
import json
import pathlib
import sys

P = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\FIN012_FINAL_GATE_MATRIX.json")
AS05_VERDICT = sys.argv[1] if len(sys.argv) > 1 else "PENDING"
AS07_1H_VERDICT = sys.argv[2] if len(sys.argv) > 2 else "PENDING"
AS07_24H_STATE = sys.argv[3] if len(sys.argv) > 3 else "NOT_RUN"

d = json.loads(P.read_text(encoding="utf-8"))
g = d["gates_G00_G17"]


def set_gate(gid, status, axes):
    prev = g.get(gid)
    g[gid] = {
        "status": status,
        "status_axes": axes,
        "history": (prev if isinstance(prev, dict) else {"status": prev}),
    }


set_gate("G03", "PARTIAL", {
    "execution_status": "PARTIAL (3/8 production GPU route: ocr_det/seal_det/table_unet; per-crop shapes CPU-isolated - AS02 finding; historical 5/8 = component experiments only)",
    "evidence_status": "PASS (AS02_POLICY_WIRING.json + AS02_CELL_REVERIFY cold+warm + runtime ledger)",
    "independent_review_status": "REVIEW_PENDING (ocr_rec/table_cls semantic acceptance)",
    "qualification_status": "NOT_GRANTED"})
set_gate("G05", "PASS", {
    "execution_status": "PASS (four-tier awaited FA04 + AS01 smoke 34/34 + AS04 six-doc chain 6/6)",
    "evidence_status": "PASS (typed content/identity validation)",
    "independent_review_status": "REVIEW_PENDING",
    "qualification_status": "NOT_GRANTED"})
set_gate("G06", "BLOCKED", {
    "execution_status": "NOT_RUN (authorization)",
    "evidence_status": "N/A",
    "independent_review_status": "BLOCKED-auth (3 axes; AS06 package lists reviewer actions)",
    "qualification_status": "NOT_GRANTED"})
set_gate("G07", "BLOCKED", {
    "execution_status": "NOT_RUN (depends on G06)",
    "evidence_status": "N/A",
    "independent_review_status": "BLOCKED-auth",
    "qualification_status": "NOT_GRANTED"})
set_gate("G08", "PARTIAL", {
    "execution_status": "PARTIAL (five deterministic arms reproducible AS03 rerun; SLM arm blocked)",
    "evidence_status": "PASS (AS03_RERUN_TYPED.json)",
    "independent_review_status": "BLOCKED-admission (LFM3 passport NOT_ISSUED)",
    "qualification_status": "NOT_GRANTED"})
set_gate("G09", "PASS", {
    "execution_status": "PASS (AS00-06 evidence chain; full ledgers; reclassification in-artifact)",
    "evidence_status": "PASS",
    "independent_review_status": "REVIEW_PENDING (package AS06_REVIEW_PACKAGE.json)",
    "qualification_status": "NOT_GRANTED"})
set_gate("G10", "PASS", {
    "execution_status": "PASS (FA03 break-evens + AS02 cold/warm + 10x concurrency collapse quantified)",
    "evidence_status": "PASS",
    "independent_review_status": "REVIEW_PENDING",
    "qualification_status": "NOT_GRANTED"})
set_gate("G11", "RUNNING" if AS07_24H_STATE == "RUNNING" else "NOT_RUN", {
    "execution_status": AS07_24H_STATE + " (8h intermediate = snapshot of the single 24h run)" if AS07_24H_STATE == "RUNNING" else "NOT_RUN",
    "evidence_status": "SNAPSHOTS/hour_NN.json in-run" if AS07_24H_STATE == "RUNNING" else "N/A",
    "independent_review_status": "PENDING",
    "qualification_status": "NOT_GRANTED"})
set_gate("G12", "NOT_RUN" if AS07_24H_STATE != "RUNNING" else "RUNNING", {
    "execution_status": AS07_24H_STATE,
    "evidence_status": "runs/<24h-run-id>/ artifacts accumulate" if AS07_24H_STATE == "RUNNING" else "N/A",
    "independent_review_status": "PENDING",
    "qualification_status": "NOT_GRANTED"})
set_gate("G13", "PARTIAL", {
    "execution_status": "PARTIAL (recovery A live-proven AS01 design + FA08 historical A; product cancel API absent - consumer-abort no-zombie + product gap recorded)",
    "evidence_status": "PASS (red-green 7/7)",
    "independent_review_status": "PENDING",
    "qualification_status": "NOT_GRANTED"})
g14_status = "PASS" if AS05_VERDICT == "AS05_CLEAN_DEPLOYMENT_PASS" else "FAIL"
set_gate("G14", g14_status, {
    "execution_status": g14_status + " (AS05 two-stage frozen install incl. AMD whl-next runtime wheels; isolated service; restart; cache reuse; RC.3 rollback + RC.4 upgrade)",
    "evidence_status": "PASS" if g14_status == "PASS" else "FAIL (AS05_CLEAN_DEPLOYMENT.json)",
    "independent_review_status": "REVIEW_PENDING",
    "qualification_status": "NOT_GRANTED"})
set_gate("G15", "REVIEW_PENDING", {
    "execution_status": "PASS (unified package ready)",
    "evidence_status": "PASS (AS06_REVIEW_PACKAGE.json)",
    "independent_review_status": "PENDING (reviewer NOT_ASSIGNED; fail-closed enforced)",
    "qualification_status": "NOT_GRANTED"})
set_gate("G16", "PASS", {
    "execution_status": "PASS (AS04_CONSUMER_ACCEPTANCE_PASS: identity-bound conflict, 972/972 locator re-fetch, 11/11 oracle fields, 5/5 mutations, full ledger)",
    "evidence_status": "PASS",
    "independent_review_status": "REVIEW_PENDING",
    "qualification_status": "NOT_GRANTED"})
set_gate("G17", "NOT_RUN", {
    "execution_status": "NOT_RUN (release closure requires all gates + independent approval)",
    "evidence_status": "final report items assembled (AS08 section)",
    "independent_review_status": "PENDING",
    "qualification_status": "NOT_GRANTED - FIN012_MINERU_PRODUCTION_QUALIFIED_GO not granted"})

d["as_window_update"] = {
    "updated_local": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
    "as05_verdict": AS05_VERDICT,
    "as07_1h_verdict": AS07_1H_VERDICT,
    "as07_24h_state": AS07_24H_STATE,
    "note": "axes separated per mission AS08; v1.8/FA statuses preserved under history",
}
P.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print("gate matrix updated:", {k: v["status"] for k, v in g.items()})
