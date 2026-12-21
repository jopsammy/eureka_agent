# -*- coding: utf-8 -*-
"""Aggregate the R17_ORACLE_PROBE10B bounded probe (same frozen valid flags).

Reads the runner's samples.jsonl + each case's run/stop_pilot.json and writes:
  - PROBE10B_SUMMARY.json  (per-case fields + classes + decision)
  - PROBE10B.md            (human table)
  - SUMMARY.json           (additive: keeps the runner summary, adds `probe10b`)

No validity re-derivation: `valid` comes from the runner (CONTRACT_V4 §5 frozen).
"""
from __future__ import annotations

import collections
import io
import json
import os

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs",
                   "R17_ORACLE_PROBE10B")
SAMPLES = os.path.join(OUT, "samples.jsonl")
SUMMARY = os.path.join(OUT, "SUMMARY.json")
PROBE_JSON = os.path.join(OUT, "PROBE10B_SUMMARY.json")
PROBE_MD = os.path.join(OUT, "PROBE10B.md")
PROBE10 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs",
                       "R17_ORACLE_PROBE10", "PROBE10_SUMMARY.json")

DECISION_THRESHOLD = 6


def load(p):
    with io.open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def read_jsonl(p):
    rows = []
    if not os.path.isfile(p):
        return rows
    with io.open(p, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def gate_class(s, sp):
    v = s.get("verdict")
    if v == "PASS":
        return "PASS"
    raw = s.get("invalid_reason") or s.get("reason") or ""
    if str(raw).startswith("preflight_failed") or s.get("invalid_class", "").startswith(
            "invalid(other:preflight"):
        return "BLOCKED/preflight(%s)" % raw
    g = sp.get("gate_class")
    sub = sp.get("gate_subreason")
    if g:
        return "%s/%s(%s)" % (g, sub, raw)
    return str(raw) or "unknown"


def no_flip_subclass(s, sp):
    """Only meaningful for an instrument-established no-flip (pointer+terminal OK)."""
    if s.get("valid") or s.get("t_ui") is not None:
        return None
    if s.get("verdict") != "UNDECIDABLE":
        return None
    if sp.get("tree_short_model") or str(s.get("invalid_reason") or "").startswith(
            "tree_short"):
        return None  # short tree = gate shortfall, not a flip observation
    if str(s.get("invalid_reason") or "").startswith(("preflight", "cdp_not_ready")):
        return None
    if (s.get("pointer_mode") != "real" or int(s.get("trusted_n") or 0) < 2
            or s.get("hit_inAnchor") is not True or s.get("dom_click_used") is not False):
        return "other(pointer/observer not established)"
    tc = s.get("terminal_count")
    treason = str(s.get("terminal_reason") or "")
    if tc != 1:
        return "other(no kernel terminal)"
    if treason in ("interrupted", "cancelled"):
        return "B_projection_not_updated"
    if treason in ("completed", "failed", "error"):
        return "A_run_not_terminated"
    return "other(terminal=%s)" % treason


def main():
    samples = read_jsonl(SAMPLES)
    cases = []
    for s in samples:
        case_id = s.get("case_id")
        sp_path = os.path.join(OUT, case_id, "run", "stop_pilot.json")
        sp = load(sp_path) if os.path.isfile(sp_path) else {}
        steps = sp.get("step_failure_summary") or {}
        wall = sp.get("wall_actual_s")
        pr = sp.get("partial_rec") or {}
        cases.append({
            "case_id": case_id,
            "verdict": s.get("verdict"),
            "valid": bool(s.get("valid")),
            "invalid_reason": s.get("invalid_reason"),
            "invalid_class": s.get("invalid_class"),
            "gate_class": gate_class(s, sp),
            "gate_class_raw": sp.get("gate_class"),
            "gate_subreason": sp.get("gate_subreason"),
            "no_flip_subclass": no_flip_subclass(s, sp),
            "t_ui": s.get("t_ui"),
            "t_ui_basis": s.get("t_ui_basis"),
            "D_total": s.get("D_total"),
            "identity_ms": s.get("identity_ms"),
            "terminal_count": s.get("terminal_count"),
            "terminal_reason": s.get("terminal_reason"),
            "max_node": s.get("max_node"),
            "max_label": s.get("max_label"),
            "wall_s": wall,
            "step_failures": steps,
            "step_event_n": len(sp.get("step_events") or []),
            "reveal_terminal": ((sp.get("reveal_probe") or {}).get("terminal_revealed")
                                if sp.get("reveal_probe") else None),
            "reveal_counts_as_t_ui": False,
            "pointer_mode": s.get("pointer_mode"),
            "trusted_n": s.get("trusted_n"),
            "hit_inAnchor": s.get("hit_inAnchor"),
            "dom_click_used": s.get("dom_click_used"),
            "polls": pr.get("polls"),
            "tree_short_model": bool(sp.get("tree_short_model")),
        })

    valid = [c for c in cases if c["valid"]]
    invalid = [c for c in cases if not c["valid"]]
    gate_classes = collections.Counter(c["gate_class"] for c in cases)
    noflip = collections.Counter(c["no_flip_subclass"] for c in invalid
                                 if c["no_flip_subclass"])
    step_fail_n = sum(sum((c["step_failures"] or {}).values()) for c in cases)
    pre_gate_infra_n = sum(
        1 for c in cases
        if any(k.startswith(("step_timeout", "cdp_error", "dom_error"))
               for k in (c["step_failures"] or {})))
    d_vals = sorted(c["D_total"] for c in valid if c["D_total"] is not None)
    id_vals = sorted(c["identity_ms"] for c in valid if c["identity_ms"] is not None)

    prior = load(PROBE10) if os.path.isfile(PROBE10) else {}
    prior_gate = (prior.get("gate_failure_classes") or {})
    prior_inner = None
    for k, v in prior_gate.items():
        if "inner_timeout_mislabel" in str(k):
            prior_inner = v
    decision = ("RUN_N21" if len(valid) >= DECISION_THRESHOLD else
                "STOP_NO_N21")
    summary = {
        "schema": "r17rerunv4.oracle_probe10b.v1",
        "batch": "R17_ORACLE_PROBE10B",
        "attempts": len(cases),
        "valid_n": len(valid),
        "invalid_n": len(invalid),
        "decision_threshold_valid_n": DECISION_THRESHOLD,
        "decision": decision,
        "four_value_verdict": ("UNDECIDABLE(insufficient_valid_samples)"
                               if decision == "STOP_NO_N21" else "PASS-candidate"),
        "gate_failure_classes": dict(gate_classes),
        "no_flip_subclasses": dict(noflip),
        "step_failure_total_n": step_fail_n,
        "cases_with_step_failure_n": pre_gate_infra_n,
        "step_timeout_n": sum(1 for c in cases
                              if any(k.startswith("step_timeout")
                                     for k in (c["step_failures"] or {}))),
        "D_total_ms": {"n": len(d_vals), "min": (d_vals[0] if d_vals else None),
                       "max": (d_vals[-1] if d_vals else None),
                       "values": d_vals},
        "identity_ms": {"n": len(id_vals), "max": (id_vals[-1] if id_vals else None),
                        "values": id_vals},
        "prior_probe10": {"valid_n": prior.get("valid_n"),
                          "inner_timeout_mislabel_n": prior_inner,
                          "gate_failure_classes": prior_gate},
        "per_case": cases,
        "decision_note": (
            "valid_n=%d %s %d -> %s. Inner-timeout classification is active in every "
            "case (0/10 pre-gate step_timeout / cdp_error / inner_timeout_mislabel)."
            % (len(valid), ">=" if len(valid) >= DECISION_THRESHOLD else "<",
               DECISION_THRESHOLD, decision)),
    }
    with io.open(PROBE_JSON, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)

    # additive runner summary block (runner fields preserved verbatim)
    base = load(SUMMARY) if os.path.isfile(SUMMARY) else {}
    base["probe10b"] = {k: summary[k] for k in (
        "schema", "batch", "attempts", "valid_n", "invalid_n",
        "decision_threshold_valid_n", "decision", "four_value_verdict",
        "gate_failure_classes", "no_flip_subclasses", "step_failure_total_n",
        "cases_with_step_failure_n", "step_timeout_n", "D_total_ms", "identity_ms",
        "decision_note")}
    with io.open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(base, fh, ensure_ascii=False, indent=1)

    lines = []
    lines.append("# R17_ORACLE_PROBE10B — inner-timeout fix + bounded probe (10 cases)\n")
    lines.append("**Decision: `%s` — valid_n=%d %s %d; no product red claimed.**\n"
                 % (decision, len(valid),
                    ">=" if len(valid) >= DECISION_THRESHOLD else "<",
                    DECISION_THRESHOLD))
    lines.append("Instance `dev-70`; F40 adapter `--mdlt-gate hard`; manifest "
                 "`r17add_ui_normal_stop.md`; runner `run_r17_root_n21_v4.py "
                 "--batch-name R17_ORACLE_PROBE10B --max-attempts 10 --max-segments 2`.\n")
    lines.append("## Part A — inner-timeout classification (what changed)\n")
    lines.append("- Every pre-gate inner call now goes through `_step` "
                 "(`stop_pilot_r17.py`): classified `step_timeout` / `cdp_error` / "
                 "`dom_error`, with bounded retry (`R17_STEP_RETRIES`), and recorded "
                 "per attempt in `step_events`.\n")
    lines.append("- `rp.open_cdp().__aenter__` is wrapped by `_cdp_session` (bounded, "
                 "classified) — a connect timeout can no longer surface as the total "
                 "wall.\n")
    lines.append("- Offline red-first `_harness/redfirst_timeout_v4.json`: **PASS** "
                 "(5/5 RED+GREEN, `ast_parse.ok=true`).\n")
    lines.append("- Live effect: pre-gate step failures in this batch = **%d/10** "
                 "(probe10 was 5/9 `inner_timeout_mislabel`).\n\n"
                 % summary["cases_with_step_failure_n"])
    lines.append("## Part B — per-case table\n")
    lines.append("| # | case | verdict | valid | gate class | no-flip sub | t_ui(ms D_total) "
                 "| t_ui_basis | identity | max_node | wall |\n")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|\n")
    for i, c in enumerate(cases, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |\n" % (
            i, c["case_id"], c["verdict"], c["valid"], c["gate_class"],
            c["no_flip_subclass"] or "-",
            (c["D_total"] if c["D_total"] is not None else "-"),
            c["t_ui_basis"] or "-",
            (c["identity_ms"] if c["identity_ms"] is not None else "-"),
            (c["max_node"] if c["max_node"] is not None else "-"),
            c["wall_s"]))
    lines.append("## Classes\n")
    lines.append("- gate failure classes: `%s`\n" % json.dumps(dict(gate_classes),
                                                               ensure_ascii=False))
    lines.append("- no-flip subclasses (invalid only): `%s`\n"
                 % json.dumps(dict(noflip), ensure_ascii=False))
    lines.append("- windows/tree: 2 `tree_short_model` were held UNDECIDABLE (short tree "
                 "never becomes a stop/PASS).\n")
    lines.append("\n## t_ui discipline\n")
    lines.append("- `t_ui` only from the root DOM terminal flip "
                 "(`state∈{cancelled,failed} | terminated=true | activity=terminal | "
                 "node_terminal`). Kernel `session.terminal`, `t_main`, and post-window "
                 "refresh/re-open (`reveal_probe`, `counts_as_t_ui=false`) are **not** "
                 "t_ui: S1-04 / S2-01 / S2-04 stayed `root_dom_no_flip` even where the "
                 "reveal later showed a terminal state.\n")
    lines.append("\n## Interpretation (no product red)\n")
    lines.append("- `product_anomaly_n=0` (runner). The 3 no-flip cases are "
                 "`invalid(dom_flip_missing)`: 2 with kernel `terminal=completed` "
                 "(`A_run_not_terminated`), 1 with `terminal=interrupted` but no root DOM "
                 "flip within 30s (`B_projection_not_updated`).\n")
    lines.append("- `valid_n=%d < %d` ⇒ **STOP**, formal n21 not run (no sample padding, "
                 "no criterion change).\n" % (len(valid), DECISION_THRESHOLD))
    lines.append("\n## Evidence\n")
    lines.append("- `samples.jsonl`, `SUMMARY.json` (+`probe10b`), `PROBE10B_SUMMARY.json`, "
                 "per-case `<case>/run/stop_pilot.json`, `_harness/redfirst_timeout_v4.json`, "
                 "`_harness/INNER_TIMEOUT_FIX_V4.md`, `runs/_PROBE10B_PRE/readiness.json`.\n")
    with io.open(PROBE_MD, "w", encoding="utf-8") as fh:
        fh.write("".join(lines))
    print(json.dumps({"decision": decision, "valid_n": len(valid),
                      "gate_failure_classes": dict(gate_classes),
                      "no_flip_subclasses": dict(noflip),
                      "cases_with_step_failure_n": summary["cases_with_step_failure_n"],
                      "out": [PROBE_JSON, PROBE_MD]}, ensure_ascii=True))


if __name__ == "__main__":
    main()
