#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CMP3 probe: per-failure-class evidence for V7 + smoke8, plus prompt-variant check for V6/V7.

Read-only. Output: _harness/cmp3_attribution_probe.json
"""
import json, os, glob, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "runs")


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def prompt_variant_of(case_dir):
    p = os.path.join(case_dir, "run", "stop_pilot.json")
    if not os.path.exists(p):
        return "NO_STOP_PILOT"
    try:
        e = json.load(open(p, encoding="utf-8"))
    except Exception:
        return "UNREADABLE"
    return e.get("prompt_variant", "ABSENT_IN_STOP_PILOT")


def probe_prompt_variants(run_dir):
    c = collections.Counter()
    for d in sorted(glob.glob(os.path.join(run_dir, "*"))):
        if not os.path.isdir(d) or os.path.basename(d).startswith("_"):
            continue
        c[prompt_variant_of(d)] += 1
    return dict(c)


def v7_classes():
    run = os.path.join(RUNS, "R17_ROOT_N21V7")
    rows = json.load(open(os.path.join(run, "LEAF_P_CASE_ATTRIBUTION.json"), encoding="utf-8"))["rows"]
    by_case = {r["case_id"]: r for r in rows}
    samples = load_jsonl(os.path.join(run, "samples.jsonl"))
    out = collections.defaultdict(list)
    for s in samples:
        if s.get("valid") is True:
            continue
        cls = s.get("invalid_class")
        a = by_case.get(s["case_id"], {})
        ev = {
            "case_id": s["case_id"],
            "invalid_class": cls,
            "invalid_reason": s.get("invalid_reason"),
            "pointer_mode": s.get("pointer_mode"),
            "trusted_n": s.get("trusted_n"),
            "hit_inAnchor": s.get("hit_inAnchor"),
            "max_node": s.get("max_node"),
            "prompt_variant": a.get("prompt_variant"),
            "children": a.get("children"),
            "gate_class": a.get("gate_class"),
            "gate_subreason": a.get("gate_subreason"),
            "tree_short_reason": a.get("tree_short_reason"),
            "db_nodes_last": a.get("db_nodes_last"),
            "db_nodes_max": a.get("db_nodes_max"),
            "kernel_terminal_n": a.get("kernel_terminal_n"),
            "kernel_terminal_reason": a.get("kernel_terminal_reason"),
            "dom_end_state": a.get("dom_end_state"),
            "dom_end_error": a.get("dom_end_error"),
            "reveal_state": a.get("reveal_state"),
            "reveal_error": a.get("reveal_error"),
            "reveal_terminal_revealed": a.get("reveal_terminal_revealed"),
            "t_ui": a.get("t_ui"),
            "t_ui_basis": a.get("t_ui_basis"),
            "root_k_pending": a.get("root_k_pending"),
        }
        out[cls].append(ev)

    dom_flip_sub = collections.Counter()
    for ev in out.get("invalid(dom_flip_missing)", []):
        if ev["dom_end_error"]:
            dom_flip_sub["B_dom_read_timeout"] += 1
        elif ev["dom_end_state"] == "succeeded":
            dom_flip_sub["B_dom_succeeded"] += 1
        else:
            dom_flip_sub["other:" + str(ev["dom_end_state"])] += 1
    reveal_rescued = sum(
        1 for ev in out.get("invalid(dom_flip_missing)", [])
        if ev["reveal_terminal_revealed"] is True and ev["reveal_state"] == "cancelled"
    )
    return {k: out[k] for k in sorted(out)}, dict(dom_flip_sub), reveal_rescued


def main():
    v7_by_class, dom_flip_sub, reveal_rescued = v7_classes()
    result = {
        "schema": "cmp3_attribution_probe.v1",
        "v7_failure_classes": v7_by_class,
        "v7_dom_flip_missing_subdivision": dom_flip_sub,
        "v7_dom_flip_reveal_rescued_after_window": reveal_rescued,
        "prompt_variant_by_run_dir": {
            "V7": probe_prompt_variants(os.path.join(RUNS, "R17_ROOT_N21V7")),
            "SMOKE8": probe_prompt_variants(os.path.join(RUNS, "R17_PAR_SMOKE8")),
            "V6": probe_prompt_variants(os.path.join(RUNS, "R17_ROOT_N21V6")),
        },
    }
    out = os.path.join(ROOT, "_harness", "cmp3_attribution_probe.json")
    json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("WROTE", out)
    print("dom_flip_sub", dom_flip_sub, "reveal_rescued", reveal_rescued)
    print("prompt_variant", json.dumps(result["prompt_variant_by_run_dir"], ensure_ascii=False))


if __name__ == "__main__":
    main()
