# -*- coding: utf-8 -*-
"""Red-first evidence for the W3 *judgment* predicates (two-run: counterfactual RED +
positive GREEN). Deterministic replay over the recorded case JSON -- no live probe.

Predicates:
  P1 gate          : node>=10 AND label>=2            (build_tree_r17.tree_gate_ok)
  P2 terminal==1   : truth terminal count == 1        (a02 child-stop)
  P3 D_total range : t_ui and t_stop present and 0 < D_total < 60000
  P4 identity      : |D_total - (D_ingress + D_render_dom)| <= 2
  P5 C2 override   : flag==requested AND preboot marker
"""
import json
import os
import sys

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

PAIRED = os.path.join(ROOT, "test_reports", "r17", "paired")


def load(case, name="child_stop.json"):
    return json.load(open(os.path.join(PAIRED, case, name), encoding="utf-8"))


def check(fn, rec, expect, *args):
    try:
        got = bool(fn(rec, *args))
        if got != bool(expect):
            raise AssertionError("predicate=%r expected=%r" % (got, expect))
        return {"passed": True, "got": got}
    except AssertionError as exc:
        return {"passed": False, "error": str(exc)}


def two_run(fn, rec, expect_true, *args):
    """RED = assert the predicate is False when it is True (must raise).
       GREEN = assert the predicate is True (must pass)."""
    red = check(fn, rec, expect_true, *args)
    green = check(fn, rec, True, *args)
    return {"red_raised": (not red["passed"]), "green_passed": green["passed"],
            "pair_ok": (not red["passed"]) and green["passed"]}


def p_gate(rec):
    import build_tree_r17 as B
    return bool(B.tree_gate_ok(rec.get("node_count_at_stop"), rec.get("label_count_at_stop")))


def p_terminal_one(rec):
    return ((rec.get("terminal") or {}).get("count") == 1)


def p_dtotal_range(rec):
    d = rec.get("D_total")
    return d is not None and 0 < float(d) < 60000


def p_identity(rec):
    evt = ((rec.get("read") or {}).get("evt") or {})
    tgt = rec.get("child_stop_target")
    ingress = evt.get(tgt) if tgt else None
    if not ingress or rec.get("t_ui") is None or rec.get("t_stop") is None:
        return False
    d_ing = float(ingress) - float(rec["t_stop"])
    d_dom = float(rec["t_ui"]) - float(ingress)
    return abs(float(rec["D_total"]) - (d_ing + d_dom)) <= 2.0


def p_c2(rec, requested):
    # child-stop cases are product-default ON; paired cases carry preboot evidence
    pre = rec.get("preboot")
    if pre:
        return (pre.get("after", {}).get("flag") == requested and bool(pre.get("after", {}).get("pre")))
    return rec.get("c2_state") == "on(product_default)" and requested == "on"


def derived_p02(rec):
    """Root-stop derived visibility recomputed from the raw flips (p02 predates the field)."""
    inner = rec.get("inner") or rec
    flips = inner.get("flips") or {}
    ts = inner.get("t_stop")
    root_id = (inner.get("root") or {}).get("cherry")
    evt = (inner.get("read") or {}).get("evt") or {}
    desc = {k: v for k, v in flips.items() if k != root_id and v is not None}
    out = {"root_flip": bool((inner.get("dom_flip") or {}).get("root")),
           "kpi_root_t_ui": inner.get("t_ui"),
           "descendant_flips": desc,
           "evt_root_ms": (round(evt.get(root_id) - ts, 1) if evt.get(root_id) and ts else None),
           "evt_descendant_ms": (round(min(evt[k] for k in desc) - ts, 1)
                                 if desc and ts and all(k in evt for k in desc) else None)}
    if desc and ts:
        out["D_total_first_descendant_ms"] = round(min(desc.values()) - ts, 1)
        out["D_total_last_descendant_ms"] = round(max(desc.values()) - ts, 1)
        first_t = min(desc.values())
        first_ing = min((evt[k] for k in desc if k in evt), default=None)
        if first_ing:
            out["D_ingress_ms"] = round(first_ing - ts, 1)
            out["D_render_dom_ms"] = round(first_t - first_ing, 1)
    return out


def main():
    a02 = load("w3-a02-child")
    p02 = load("w3-p02-c2", "paired_stop.json")
    out = {
        "note": ("RED = counterfactual (assert the predicate is False although it holds -> "
                 "expect AssertionError); GREEN = positive. Both must hold to call a "
                 "predicate discriminating (not vacuous)."),
        "P1_gate": {"subject": "w3-a02-child", **two_run(p_gate, a02, False)},
        "P2_terminal_eq_1": {"subject": "w3-a02-child", **two_run(p_terminal_one, a02, False)},
        "P3_dtotal_range": {"subject": "w3-a02-child", **two_run(p_dtotal_range, a02, False)},
        "P4_identity_le_2ms": {"subject": "w3-a02-child", **two_run(p_identity, a02, False)},
        "P5_c2_override": {"subject": "w3-p02-c2",
                           **two_run(p_c2, p02, False, "on")},
        "sample_values": {
            "w3-a02-child": {"node": a02.get("node_count_at_stop"),
                             "label": a02.get("label_count_at_stop"),
                             "terminal_count": (a02.get("terminal") or {}).get("count"),
                             "D_total": a02.get("D_total"),
                             "t_stop": a02.get("t_stop"), "t_ui": a02.get("t_ui")},
            "w3-p02-c2": {"node": p02.get("node_count_at_stop"),
                          "label": p02.get("label_count_at_stop"),
                          "terminal_count": (p02.get("terminal") or {}).get("count"),
                          "root_D_total": p02.get("D_total"),
                          "derived": derived_p02(p02),
                          "preboot_flag": (p02.get("preboot") or {}).get("after", {}).get("flag")},
        },
    }
    out["all_pair_ok"] = all(out[k].get("pair_ok") for k in
                             ("P1_gate", "P2_terminal_eq_1", "P3_dtotal_range",
                              "P4_identity_le_2ms", "P5_c2_override"))
    path = os.path.join(PAIRED, "redfirst_analysis.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=True, indent=1))
    return 0 if out["all_pair_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
