# -*- coding: utf-8 -*-
"""Summarize a V4 run dir: per-case pointer/terminal/F1 fields + P0 pointer bar."""
import json
import os
import sys


def load_jsonl(path):
    rows = []
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    return rows


def pointer_bar(s):
    """P0/D light bar: real pointer evidence + terminal evidence (not full CONTRACT_V4)."""
    trusted_ok = int(s.get("trusted_n") or 0) >= 2
    anchor_ok = s.get("hit_inAnchor") is True
    dom_ok = s.get("dom_click_used") is False
    term_ev = (s.get("terminal_count") is not None and int(s.get("terminal_count") or 0) >= 1)
    return {"trusted_ge2": trusted_ok, "hit_inAnchor": anchor_ok,
            "dom_click_false": dom_ok, "terminal_evidence": term_ev,
            "p0_pointer_ok": bool(trusted_ok and anchor_ok and dom_ok and term_ev)}


def main():
    run_dir = sys.argv[1]
    rows = load_jsonl(os.path.join(run_dir, "samples.jsonl"))
    out = {"run_dir": run_dir, "n": len(rows), "cases": []}
    p0_ok = 0
    for s in rows:
        pb = pointer_bar(s)
        if pb["p0_pointer_ok"]:
            p0_ok += 1
        out["cases"].append({
            "case_id": s.get("case_id"),
            "verdict": s.get("verdict"), "valid": s.get("valid"),
            "invalid_class": s.get("invalid_class"), "invalid_reason": s.get("invalid_reason"),
            "pointer_mode": s.get("pointer_mode"), "trusted_n": s.get("trusted_n"),
            "trusted_types": s.get("trusted_types"),
            "hit_inAnchor": s.get("hit_inAnchor"),
            "dom_click_used": s.get("dom_click_used"),
            "t_stop": s.get("t_stop"), "t_ui": s.get("t_ui"),
            "t_ui_basis": s.get("t_ui_basis"), "D_total": s.get("D_total"),
            "identity_ms": s.get("identity_ms"), "identity_scope": s.get("identity_scope"),
            "terminal_count": s.get("terminal_count"),
            "terminal_reason": s.get("terminal_reason"),
            "pre_stop_root_terminal_reason": s.get("pre_stop_root_terminal_reason"),
            "natural_completion": s.get("natural_completion"),
            "root_dom_no_flip": s.get("root_dom_no_flip"),
            "root_dom_state_at_flip": s.get("root_dom_state_at_flip"),
            "max_node": s.get("max_node"), "max_label": s.get("max_label"),
            "fs_exit_for_pause_reason": s.get("fs_exit_for_pause_reason"),
            "p0": pb,
        })
    out["p0_pointer_ok_n"] = p0_ok
    out["p0_pass_ge_2_of_3"] = p0_ok >= 2
    summ = os.path.join(run_dir, "SUMMARY.json")
    if os.path.isfile(summ):
        S = json.load(open(summ, encoding="utf-8"))
        out["summary"] = {k: S.get(k) for k in
                          ("verdict", "verdict_reason", "valid_n", "invalid_n",
                           "invalid_by_class", "natural_completion_n",
                           "natural_completion_cases", "D_total_ms", "identity_ms",
                           "identity_scope", "count_attempted", "product_anomaly_n")}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
