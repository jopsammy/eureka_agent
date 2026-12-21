# -*- coding: utf-8 -*-
"""Aggregate the 10-case bounded gate probe (R17_ORACLE_PROBE10).

Reads the runner's samples.jsonl + each case's run/stop_pilot.json and writes:
  - PROBE10_SUMMARY.json  (per-case fields + decision)
  - PROBE10.md            (human table)
  - SUMMARY.json          (additive: keeps the runner summary, adds `probe10`)

Read-only on the runner artifacts. Does not touch the stack.
"""
from __future__ import annotations

import io
import json
import os
import statistics

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs",
                   "R17_ORACLE_PROBE10")
SAMPLES = os.path.join(OUT, "samples.jsonl")
SUMMARY = os.path.join(OUT, "SUMMARY.json")
PROBE_JSON = os.path.join(OUT, "PROBE10_SUMMARY.json")
PROBE_MD = os.path.join(OUT, "PROBE10.md")

NO_FLIP = "no_terminal_dom_flip_observed"


def _json(path):
    with io.open(path, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def _jsonl(path):
    rows = []
    with io.open(path, "r", encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _case_rec(row):
    p = row.get("evidence_path")
    if p and os.path.isfile(p):
        try:
            return _json(p)
        except (OSError, ValueError):
            return {}
    return {}


def _no_flip_subclass(row, rec):
    if row.get("verdict") == "PASS":
        return None
    if str(row.get("reason") or "") != NO_FLIP:
        return "N/A(no_flip_observation)"
    tcount = row.get("terminal_count")
    treason = str(row.get("terminal_reason") or "")
    if tcount == 1 and treason in ("interrupted", "cancelled", "interrupt"):
        return "B_projection_not_updated"
    if treason == "completed" or tcount in (0, None):
        return "A_run_not_terminated"
    return "other"


def _gate_failure_class(row, rec):
    reason = str(row.get("reason") or "")
    gcls = rec.get("gate_class")
    gsub = rec.get("gate_subreason")
    if row.get("verdict") == "PASS":
        return "PASS"
    if reason.startswith("preflight_failed") or row.get("verdict") == "BLOCKED":
        return "BLOCKED/preflight(%s)" % reason
    if reason == "inner_timeout_mislabel":
        return "wall/inner_timeout_mislabel(pre_gate_infra_timeout)"
    if rec.get("tree_short_model"):
        return "gate_tree/tree_short_model(truth_cls=%s)" % (
            (rec.get("truth_at_gate_end") or {}).get("cls"))
    if gcls:
        return "%s/%s" % (gcls, gsub)
    return "other:%s" % reason


def main():
    rows = _jsonl(SAMPLES)
    cases = []
    for row in rows:
        rec = _case_rec(row)
        term = rec.get("terminal") or {}
        ev = (term.get("events") or [{}])[0] if isinstance(term, dict) else {}
        cases.append({
            "case_id": row.get("case_id"),
            "segment": row.get("segment"),
            "verdict": row.get("verdict"),
            "valid": bool(row.get("valid")),
            "reason": row.get("reason"),
            "invalid_class": row.get("invalid_class"),
            "gate_class": rec.get("gate_class"),
            "gate_subreason": rec.get("gate_subreason"),
            "gate_failure_class": _gate_failure_class(row, rec),
            "no_flip_subclass": _no_flip_subclass(row, rec),
            "t_ui": row.get("t_ui"),
            "t_ui_basis": row.get("t_ui_basis"),
            "flip_first_observed_at_s": rec.get("flip_first_observed_at_s"),
            "D_total_ms": row.get("D_total"),
            "identity_ms": row.get("identity_ms"),
            "identity_basis": row.get("identity_basis"),
            "identity_scope": row.get("identity_scope"),
            "identity_ok": row.get("identity_ok"),
            "pointer_mode": row.get("pointer_mode"),
            "dom_click_used": row.get("dom_click_used"),
            "trusted_n": row.get("trusted_n"),
            "terminal_count": row.get("terminal_count"),
            "terminal_reason": row.get("terminal_reason"),
            "max_node": row.get("max_node"),
            "polls": row.get("polls"),
            "wall_actual_s": row.get("wall_actual_s"),
            "poll_stats": rec.get("poll_stats"),
            "tree_short_model": rec.get("tree_short_model"),
            "truth_at_gate_end": rec.get("truth_at_gate_end"),
            "idle_marker": rec.get("idle_marker"),
            "root_dom_no_flip": row.get("root_dom_no_flip"),
            "flip_observe_window_s": rec.get("flip_observe_window_s"),
            "flip_observe_elapsed_s": rec.get("flip_observe_elapsed_s"),
            "reveal_probe": rec.get("reveal_probe"),
            "run_id_timeline": rec.get("run_id_timeline"),
            "view_mode_before_pause": rec.get("view_mode_before_pause"),
            "view_mode_at_pause": rec.get("view_mode_at_pause"),
            "adapter_status": row.get("adapter_status"),
            "adapter_wall_actual_s": row.get("adapter_wall_actual_s"),
        })

    valid = [c for c in cases if c["valid"]]
    d_total = [c["D_total_ms"] for c in valid if isinstance(c["D_total_ms"], (int, float))]
    by_gate = {}
    by_noflip = {}
    for c in cases:
        by_gate[c["gate_failure_class"]] = by_gate.get(c["gate_failure_class"], 0) + 1
        if c["no_flip_subclass"]:
            by_noflip[c["no_flip_subclass"]] = by_noflip.get(c["no_flip_subclass"], 0) + 1

    decision_threshold = 6
    run_n21 = len(valid) >= decision_threshold
    summary = {
        "schema": "r17rerunv4.oracle_probe10.v1",
        "batch": "R17_ORACLE_PROBE10",
        "attempts": len(cases),
        "valid_n": len(valid),
        "invalid_n": len(cases) - len(valid),
        "decision_threshold_valid_n": decision_threshold,
        "decision": ("PROCEED_N21" if run_n21 else "STOP_NO_N21"),
        "four_value_verdict": ("PASS" if run_n21 else "UNDECIDABLE"),
        "four_value_reason": (
            ("valid_n=%d >= %d" % (len(valid), decision_threshold)) if run_n21 else
            ("valid_n=%d < %d -> stop, do not run formal n21; "
             "no product red (product_anomaly_n=0)" % (len(valid), decision_threshold))),
        "valid_definition": ("verdict==PASS and pointer_mode==real and dom_click_used is False "
                             "and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted "
                             "is True and terminal_count==1 and D_total is not None and "
                             "max_node>=10 and identity_ms<=2 (CONTRACT_V4 §5)"),
        "D_total_ms": ({
            "n": len(d_total),
            "min": min(d_total), "p50": statistics.median(d_total),
            "max": max(d_total), "mean": round(sum(d_total) / len(d_total), 1),
        } if d_total else {"n": 0}),
        "by_gate_failure_class": by_gate,
        "by_no_flip_subclass": by_noflip,
        "cases": cases,
        "notes": [
            "Probe is bounded: runner stopped at 9/10 attempts because segment 2 ended on "
            "post_case_cdp_unrecovered (bounded recovery, not a product red).",
            "inner_timeout_mislabel = pre-gate infra timeout (CDP/UI setup/inject), not a "
            "product red; the gate fix is not implicated.",
            "tree_short_model = new hard gate held: short tree never turned into stop/PASS.",
            "Root DOM terminal flip is the only t_ui source (oracle fix preserved).",
        ],
    }
    with io.open(PROBE_JSON, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)

    # Additive merge into the runner SUMMARY.json (preserve all original keys).
    base = _json(SUMMARY) if os.path.isfile(SUMMARY) else {}
    base["probe10"] = {k: summary[k] for k in (
        "schema", "batch", "attempts", "valid_n", "invalid_n",
        "decision_threshold_valid_n", "decision", "four_value_verdict",
        "four_value_reason", "by_gate_failure_class", "by_no_flip_subclass",
        "D_total_ms", "notes")}
    with io.open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(base, fh, ensure_ascii=False, indent=1)

    lines = []
    lines.append("# R17_ORACLE_PROBE10 — gate fix bounded probe (10-case budget)\n")
    lines.append("**Decision: `%s` — %s**\n" % (summary["decision"],
                                                 summary["four_value_reason"]))
    lines.append("Instance `dev-70`; F40 adapter `--mdlt-gate hard`; manifest "
                 "`r17add_ui_normal_stop.md`; runner `run_r17_root_n21_v4.py "
                 "--batch-name R17_ORACLE_PROBE10 --max-attempts 10 --max-segments 2`.\n")
    lines.append("## Gate fix status\n")
    lines.append("- Gate budget anchored at inject.ok (60s); per-poll timeout split "
                 "ok/dom_error/cdp_error; idle guard requires root_k + seen-busy + "
                 "IDLE_CONFIRM_POLLS(3) and IDLE_CONFIRM_S is **uncalibrated** (record-only).")
    lines.append("- Tree-short hard gate held in S2-02: `UNDECIDABLE(tree_short_model)` "
                 "(no stop, no PASS).")
    lines.append("- Offline red-first `redfirst_gate_v4.json`: PASS (4/4 RED+GREEN).")
    lines.append("")
    lines.append("## Per-case table\n")
    lines.append("| # | case | verdict | valid | gate class | no-flip | t_ui(ms D_total) "
                 "| t_ui_basis | identity | terminal | max_node | wall |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, c in enumerate(cases, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, c["case_id"], c["verdict"], c["valid"],
            c["gate_failure_class"], c["no_flip_subclass"] or "-",
            ("%.1f" % c["D_total_ms"]) if isinstance(c["D_total_ms"], (int, float)) else "-",
            c["t_ui_basis"] or "-",
            ("%.3f" % c["identity_ms"]) if isinstance(c["identity_ms"], (int, float)) else "-",
            "%s/%s" % (c["terminal_count"], c["terminal_reason"]),
            c["max_node"], c["wall_actual_s"]))
    lines.append("")
    lines.append("## Classes\n")
    lines.append("- gate failure classes: `%s`" % json.dumps(by_gate, ensure_ascii=False))
    lines.append("- no-flip subclasses: `%s`" % json.dumps(by_noflip, ensure_ascii=False))
    lines.append("")
    lines.append("## No-flip taxonomy\n")
    lines.append("- **A_run_not_terminated**: kernel terminal=completed (or none) while the "
                 "DOM kept the run alive -> the stop did not terminate the run.")
    lines.append("- **B_projection_not_updated**: kernel terminal=1 interrupted but the root "
                 "DOM never flipped to a terminal value -> renderer projection lag.")
    lines.append("- **other**: no flip observation (pre-gate infra timeout), not a product red.")
    lines.append("")
    lines.append("## Evidence\n")
    lines.append("- `samples.jsonl` (runner), `SUMMARY.json` (runner + `probe10` block), "
                 "`PROBE10_SUMMARY.json`, per-case `<case>/run/stop_pilot.json`.")
    with io.open(PROBE_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(json.dumps({"decision": summary["decision"], "valid_n": summary["valid_n"],
                      "attempts": summary["attempts"],
                      "by_gate_failure_class": by_gate,
                      "by_no_flip_subclass": by_noflip,
                      "out": [PROBE_JSON, PROBE_MD]}, ensure_ascii=True))


if __name__ == "__main__":
    main()
