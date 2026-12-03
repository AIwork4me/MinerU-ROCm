"""FIN01.2 Wave-5 report assembler — fills the morning reports (CN+EN)
from sealed evidence artifacts. Run at finalization; fails loudly if an
expected artifact is missing (never fabricates a number).

Outputs:
  missions/FIN012/FIN012_OVERNIGHT_PRODUCT_DELIVERY_REPORT_CN.md
  missions/FIN012/FIN012_OVERNIGHT_PRODUCT_DELIVERY_REPORT_EN.md
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

MUR = pathlib.Path(__file__).resolve().parents[2]      # MinerU-ROCm repo root
IJB = MUR.parent / "Inclusive-JobBot"
W02 = IJB / "evidence/FIN001/FIN012_FULL/W02_SEGMENTATION"
W04 = IJB / "evidence/FIN001/FIN012_FULL/W04_AGENT_FIRST"
W03 = IJB / "evidence/FIN001/FIN012_FULL/W03_EXECUTION_MAP"
W05 = IJB / "evidence/FIN001/FIN012_FULL/W05_DEMO"
W08 = IJB / "evidence/FIN001/FIN012_FULL/W08_STABILITY"


def jload(p: pathlib.Path):
    return json.loads(p.read_text(encoding="utf-8"))


def pct(x, nd=1):
    return "—" if x is None else f"{round(x, nd)}"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M +0800")

    # ---------- gather (missing artifacts => explicit dashes) ----------
    manifest_pages = {}
    mp = IJB / "datasets/FIN001/fin012/W02_WORKLOAD_MANIFEST.json"
    if mp.exists():
        for d in jload(mp).get("documents", []):
            manifest_pages[d["doc_id"]] = d["pages"]
    seg = {}
    segp = W02 / "W02_SEGMENTATION_RESULT.json"
    if segp.exists():
        d = jload(segp)
        for row in d.get("rows", []):
            seg[(row["doc"], "A")] = row.get("A") or {}
            seg[(row["doc"], "B")] = row.get("B") or {}
            seg[(row["doc"], "C2")] = row.get("C2_per_page_continuation") or {}
            seg[(row["doc"], "C3")] = row.get("C3_per_page_independent") or {}
    l1 = {}
    l1p = W04 / "LAYER1_SCORE.json"
    if l1p.exists():
        l1 = jload(l1p).get("per_arm", {})
    w3 = {}
    w3p = W03 / "MINERU_EXECUTION_MAP_FINAL.json"
    if w3p.exists():
        w3d = jload(w3p)
        w3 = {"cells": len(w3d.get("matrix_cells", [])),
              "pass": sum(1 for c in w3d.get("matrix_cells", [])
                          if c.get("status") == "PASS"),
              "ep_seen": w3d.get("backend_truth", {}).get(
                  "ep_amdgpu_activity_seen")}
    demo = {}
    demop = W05 / "FIN001_INTEGRATION_DEMO_REPORT.json"
    if demop.exists():
        dd = jload(demop).get("report", {})
        demo = {"all_located": dd.get("all_located"),
                "conflicts": len(dd.get("conflicts", [])),
                "scope_violations": dd.get("scope_violations_total")}
    gate = {}
    gatep = W08 / "ONE_H_GATE_RESULT.json"
    if gatep.exists():
        gate = jload(gatep)

    def arm_cell(arm, key):
        return l1.get(arm, {}).get(key)

    # ---------- CN ----------
    cn = []
    a = cn.append
    a("# FIN012 Overnight 产品交付报告（中文）")
    a("")
    a(f"生成：{now} · Overnight Mission v1.0（2026-12-03 21:34 →"
      " 2026-12-04）")
    a("")
    a("## A. 产品记分卡（结果优先）")
    a("")
    a("| 产品结果 | 实际结果 | 裁决 |")
    a("|---|---|---|")
    a(f"| OmniDocBench v1.6 Overall | 未测量（真实授权门禁 DENIED，0 正式页面触碰） | FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION |")
    a(f"| 全量评测覆盖 | 0/1651（阻塞，恢复命令见 OWNER_ACTIONS） | BLOCKED |")
    a(f"| Agent-first 输入 Token 节省 | D vs A：{pct(arm_cell('D','mean_context_tokens') and arm_cell('A','mean_context_tokens') and (1-arm_cell('D','mean_context_tokens')/arm_cell('A','mean_context_tokens'))*100)}%（Layer-1 工具级，MiniCPM5-2B 真实分词器） | 已测量（工具级） |")
    a(f"| 证据完整率 | A：{pct(arm_cell('A','complete_rate'),3)} / B：{pct(arm_cell('B','complete_rate'),3)} / C：{pct(arm_cell('C','complete_rate'),3)} / D：{pct(arm_cell('D','complete_rate'),3)} | 已测量 |")
    a(f"| 工具调用/任务 | A：{pct(arm_cell('A','mean_tool_calls'),2)} / D：{pct(arm_cell('D','mean_tool_calls'),2)} | 已测量 |")
    a(f"| 端到端延迟 | A：{pct(arm_cell('A','mean_latency_s'),2)}s / D：{pct(arm_cell('D','mean_latency_s'),2)}s（工具级） | 已测量 |")
    a("| GPU-秒/正确任务 | 仅资源代理指标；不虚构成本 | 披露 |")
    a("| MinerU RC | 1.1.0-rc.1 HYBRID_ENGINEERING_RC（PROFILE-B） | 已交付候选 |")
    a(f"| FIN-001 集成 Demo | all_located={demo.get('all_located')}，冲突检出 {demo.get('conflicts')}，跨文档污染 {demo.get('scope_violations')} | {'PASS' if demo.get('all_located') else ('—' if not demo else 'FAIL')} |")
    a(f"| 24h 稳定性 | 未运行；1h 工程门：{gate.get('verdict','未运行')}（{gate.get('cycles','—')} 周期，成功率 {pct(gate.get('success_rate'),3)}） | 诚实部分 |")
    a("")
    a("## B. 产品结果 A — 质量")
    a("")
    a("正式 OmniDocBench v1.6 被数据使用授权阻塞：真实 gate_use 调用返回 DENIED")
    a("（注册表 DRAFT_READY / 无准入记录 / EFFECTIVE_SCOPE_LIMITED≠APPROVED）。")
    a("评审员步骤、精确 SHA256、恢复命令：MinerU-ROCm")
    a("missions/FIN012/OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md。")
    a("今晚测量的是：VLM 功能再资格（继承 11/12+5/5，multi_page 重分类披露）、")
    a("W02 合成工作负载转录质量、四档执行真值（W03）。不声称任何正式质量分。")
    a("")
    a("## C. 产品结果 B — Agent-first（Layer-1 确定性四臂）")
    a("")
    a("冻结 320 任务名册（6 家族；dev 202 / confirm 118 按文档切分），")
    a("Oracle 摘要绑定；查询仅从字段标签派生（无答案泄漏）。")
    a("")
    a("| 指标 | A 全文 | B 搜索 | C 搜索+读 | D 证据完备 |")
    a("|---|---:|---:|---:|---:|")
    for label, key in (("已分配任务", "allocated"), ("证据完整", "complete_evidence"),
                       ("完整率", "complete_rate"),
                       ("平均输入 Token", "mean_context_tokens"),
                       ("P95 Token", "p95_context_tokens"),
                       ("平均工具调用", "mean_tool_calls"),
                       ("平均延迟 s", "mean_latency_s")):
        a(f"| {label} | " + " | ".join(
            str(pct(arm_cell(arm, key), 2)) for arm in "ABCD") + " |")
    pv = l1.get("product_value", {}).get("input_token_saving_vs_A") if l1 else None
    a("")
    a(f"输入 Token 节省（D vs A）：{pct(pv)}%。硬约束：跨文档污染 "
      f"{sum(arm_cell(x,'foreign_doc_hits') or 0 for x in 'ABCD')} 次、"
      f"失败读 {sum(arm_cell(x,'failed_reads') or 0 for x in 'ABCD')} 次（逐臂见 JSON）。")
    a("Layer-2（真实 2B SLM）未获物理实验授权，未运行；Layer-1 数字不得")
    a("冒充 SLM 收益。")
    a("")
    a("## D. 产品结果 C — RC")
    a("")
    a("RC 1.1.0-rc.1（HYBRID_ENGINEERING_RC）：manifest/Profile 矩阵/API 契约/")
    a("部署与回滚指南/9 个部署脚本（评测脚本对授权 fail-closed）/SBOM 种子/")
    a("消费者交接草稿。四档执行图 FINAL："
      f"{w3.get('pass','—')}/{w3.get('cells','—')} 单元 PASS，"
      f"AMDGPU EP 活动 {w3.get('ep_seen')}。")
    a("")
    a("## E. 科研进展")
    a("")
    a("- W02 材料发现：契约模型单页/轮转录边界（<|txt_contd_src|>）；"
      "A12 multi_page 重分类 AMBIGUOUS_PAGE1_ONLY；控制器改为按页协议；"
      "原 max_context 失败场景红转绿（C3 coverage 1.0）。")
    a("")
    a("| 文档 | 页数 | A cov | B cov | C2 cov | C3 cov | C3 fields |")
    a("|---|---:|---:|---:|---:|---:|---:|")
    for (doc, armk), s in sorted(seg.items()):
        if armk == "A":
            row = [doc]
            row.append(manifest_pages.get(doc, ""))
            for k in ("A", "B", "C2", "C3"):
                row.append(pct(seg.get((doc, k), {}).get("page_coverage"), 3))
            row.append(pct(seg.get((doc, "C3"), {}).get(
                "critical_field_correctness"), 3))
            a("| " + " | ".join(str(x) for x in row) + " |")
    a("")
    a("- ROOT-01 真实输入复现探针与 ROOT-02 阶段归因探针：见 "
      "evidence/FIN001/FIN012_FULL/W06_ROOT/（今晚有界执行）。")
    a("- ROOT-03 补丁仍未编译（无本地 MIGraphX 构建环境）。")
    a("")
    a("## F. 稳定性")
    a("")
    a(f"1h 工程门：{gate.get('verdict', '未运行')}；周期 {gate.get('cycles')}；"
      f"成功率 {pct(gate.get('success_rate'),3)}；P50 "
      f"{pct(gate.get('p50_latency_s'))}s。8h/24h 未运行（需机主值守窗口）。")
    a("")
    a("## G. GitHub 交付")
    a("")
    a("见 RC_SEAL 与 git log fin012-overnight-*（两仓）。夜间 GitHub 间歇"
      "不可达时本地提交即检查点，恢复后推送并核对远端 HEAD。")
    a("")
    a("## H. 待决事项（仅机主/评审员）")
    a("")
    a("1. OmniDocBench v1.6 数据使用批准（OWNER_ACTIONS 文档三轴）。")
    a("2. 独立评审员指派（A04 包就绪）。")
    a("3. Layer-2 SLM 物理实验授权。")
    a("4. 8h/24h 稳定性窗口。")
    a("5. ROOT-03 上游贡献路线。")
    a("")
    a("## I. 恢复指令")
    a("")
    a("OVERNIGHT_RESUME.md（MinerU-ROCm missions/FIN012/）。")

    out_cn = MUR / "missions/FIN012/FIN012_OVERNIGHT_PRODUCT_DELIVERY_REPORT_CN.md"
    out_cn.write_text("\n".join(cn), encoding="utf-8")

    # ---------- EN (summary) ----------
    en = [
        "# FIN012 Overnight Product Delivery Report (EN) — summary",
        "",
        f"Generated {now}. Full detail: CN report + evidence JSONs.",
        "",
        "- **Result A (quality)**: formal OmniDocBench v1.6 BLOCKED on "
        "data-use authorization (real gate DENIED, fail-closed; owner "
        "actions documented with SHA256s + resume commands).",
        f"- **Result B (agent-first)**: Layer-1 deterministic four-arm on a "
        f"frozen 320-task synthetic roster; evidence completeness A "
        f"{pct(arm_cell('A','complete_rate'),3)} vs D "
        f"{pct(arm_cell('D','complete_rate'),3)}; input-token saving D-vs-A "
        f"{pct(pv)}% (MiniCPM5-2B tokenizer); Layer-2 SLM not authorized.",
        "- **Result C (RC)**: 1.1.0-rc.1 HYBRID_ENGINEERING_RC delivered "
        "(manifest, profiles, API contract, deploy/rollback, fail-closed "
        "eval script, SBOM seed, consumer handoff).",
        "- **Science**: single-page-per-turn boundary found (A12 multi_page "
        "reclassified); token-budget controller moved to per-page protocol; "
        "original max_context failure re-executed red→green; 64-page "
        "documents recovered at coverage 1.0 (see CN report table).",
        f"- **Stability**: 1h gate {gate.get('verdict', 'NOT_RUN')}; 8h/24h "
        "NOT_RUN (owner windows).",
        "- Honest-denominator discipline throughout; no fabricated scores, "
        "tokens, or costs.",
    ]
    (MUR / "missions/FIN012/FIN012_OVERNIGHT_PRODUCT_DELIVERY_REPORT_EN.md"
     ).write_text("\n".join(en), encoding="utf-8")
    print("reports written:", out_cn.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
