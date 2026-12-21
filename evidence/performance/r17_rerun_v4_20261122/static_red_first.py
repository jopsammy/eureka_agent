# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf H -- STATIC red-first proof for the real-pointer harness rewrite.

What this proves (static, no dev stack):
  1) THE CRITERION CAN GO RED: a DOM `.click()` result (trusted_n == 0) can never satisfy the
     KPI real-pointer PASS criterion. We record the factual result AND run a counterfactual
     `assert kpi_real_pointer_pass(dom) is True` which MUST raise AssertionError. A "masquerade"
     dict (pointer_mode=real but trusted_n<2 or hit off-target) is also rejected.
  2) THE REWRITTEN KPI ACTION FUNCTIONS DO NOT CALL DOM `.click()`: each of
     node_select_real / terminate_action_real / confirm_real_click / new_chat_real /
     hardened_send_real must call `rp.real_click(` and contain ZERO DOM `.click(` direct calls
     (substring `rp.real_click(` is excluded on purpose).
  3) NO KPI CALL SITE STILL EVALUATES THE RETIRED DOM-CLICK CONSTANTS
     (CONFIRM / ACTION_JS / NEW_CHAT_JS / node_click_js / HARDENED_SEND_JS).
  4) build_tree_r17.py / stop_pilot_r17.py pause + terminate/confirm still use rp.real_click.

What this does NOT prove (and must not be reported as proven):
  * The runtime RED/GREEN pair (rp_v3.red_first_proof) requires a live dev stack + CDP. With no
    stack this run is `UNDECIDABLE(no_stack_yet)`. Do not fabricate runtime results.

Run:
  python test_reports/r17_rerun_v4_20261122/static_red_first.py
  # writes static_red_first_result.json next to this script, exit 0 iff all static checks pass.

Recompute (one-liner):
  python -c "import json;d=json.load(open(r'test_reports/r17_rerun_v4_20261122/static_red_first_result.json',encoding='utf-8'));print(d['overall'],d['red_first_static'],d['static_checks'])"
"""
from __future__ import annotations

import ast
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.abspath(os.path.join(HERE, "..", "r17", "_harness"))
PROBE = os.path.join(HARNESS, "probe_r17.py")
BUILD = os.path.join(HARNESS, "build_tree_r17.py")
STOP = os.path.join(HARNESS, "stop_pilot_r17.py")

KPI_FUNCS = ("node_select_real", "terminate_action_real", "confirm_real_click",
             "new_chat_real", "hardened_send_real")

FORBIDDEN_CALLSITES = (
    "cdp.eval(node_click_js",
    "cdp.eval(ACTION_JS",
    "cdp.eval(CONFIRM",
    "cdp.eval(NEW_CHAT_JS",
    "cdp.eval(HARDENED_SEND_JS",
)

RETIRED_MARKERS = (
    "SEND_BTN_JS_CONTRAST_ONLY",
    "CONFIRM_JS_CONTRAST_ONLY",
    "NEW_CHAT_JS_CONTRAST_ONLY",
    "HARDENED_SEND_SETUP_JS",
)


def dom_click_hits(src):
    """All `.click(` occurrences EXCEPT `rp.real_click(` (which is the real-pointer arm)."""
    hits = []
    for m in re.finditer(r"\.click\(", src or ""):
        prefix = src[max(0, m.start() - 5):m.start()]
        if prefix.endswith("real"):
            continue
        hits.append(src[max(0, m.start() - 50):m.end() + 8])
    return hits


def kpi_real_pointer_pass(res):
    """The exact PASS criterion for a KPI real-pointer action (mirrors rp_v3 semantics)."""
    res = res or {}
    return (res.get("pointer_mode") == "real"
            and int(res.get("trusted_n") or 0) >= 2
            and (res.get("hit") or {}).get("inAnchor") is True
            and res.get("dom_click_used") is False)


def _func_source(text, name):
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)) and node.name == name:
            seg = ast.get_source_segment(text, node)
            return seg or ""
    return ""


def _const_raw_value(text, name):
    """Return the raw-string body assigned to `name = r\"\"\"...\"\"\"` (single line form)."""
    m = re.search(r"^\s*%s\s*=\s*r?\"\"\"(.*?)\"\"\"\s*$" % re.escape(name), text, re.M)
    return m.group(1) if m else None


def main(argv):
    probe_src = open(PROBE, encoding="utf-8").read()
    build_src = open(BUILD, encoding="utf-8").read()
    stop_src = open(STOP, encoding="utf-8").read()

    checks = {}

    # ---- 1) KPI action functions: real click present, DOM click absent ----
    proof_arm = _func_source(probe_src, "_real_click_proof")
    checks["proof_arm_uses_rp_real_click"] = (
        "rp.real_click(" in proof_arm and not dom_click_hits(proof_arm))
    per_func = {}
    for name in KPI_FUNCS:
        seg = _func_source(probe_src, name)
        per_func[name] = {
            "found": bool(seg),
            # KPI helpers may either call rp.real_click directly or go through _real_click_proof.
            "uses_real_pointer_path": ("rp.real_click(" in seg
                                       or "_real_click_proof(" in seg),
            "dom_click_hits": dom_click_hits(seg),
        }
    checks["kpi_funcs_all_real_pointer"] = all(
        v["found"] and v["uses_real_pointer_path"] and not v["dom_click_hits"]
        for v in per_func.values())

    # ---- 2) retired constants exist and no KPI call site still evaluates them ----
    present_markers = {m: (m in probe_src) for m in RETIRED_MARKERS}
    checks["retired_markers_present"] = all(present_markers.values())
    forbidden_hits = {p: (p in probe_src) for p in FORBIDDEN_CALLSITES}
    checks["no_forbidden_kpi_callsites"] = not any(forbidden_hits.values())

    # HARDENED_SEND_SETUP_JS must be click-free (the click moved into hardened_send_real).
    hard_setup = _const_raw_value(probe_src, "HARDENED_SEND_SETUP_JS")
    checks["hardened_send_setup_is_click_free"] = bool(
        hard_setup is not None and ".click(" not in hard_setup)

    # ---- 3) build_tree / stop_pilot real-pointer paths intact ----
    checks["build_tree_pause_real_pointer"] = (
        "rp.real_click(cdp, rp.PAUSE_SEL" in build_src)
    checks["stop_pilot_pause_real_pointer"] = (
        "rp.real_click(cdp, rp.PAUSE_SEL" in stop_src)
    checks["stop_pilot_terminate_chain_real_pointer"] = all(
        s in stop_src for s in (
            "rp.real_click(cdp, node_sel",
            "rp.real_click(cdp, act_sel",
            "rp.real_click(cdp, confirm_sel",
        ))

    # ---- 4) static red-first criterion self-proof (pure, no stack) ----
    dom_result = {"pointer_mode": "dom_click", "trusted_n": 0,
                  "hit": {"inAnchor": True}, "dom_click_used": True}
    masquerade = {"pointer_mode": "real", "trusted_n": 0,
                  "hit": {"inAnchor": True}, "dom_click_used": False}
    off_target = {"pointer_mode": "real", "trusted_n": 2,
                  "hit": {"inAnchor": False}, "dom_click_used": False}
    real_result = {"pointer_mode": "real", "trusted_n": 2,
                   "hit": {"inAnchor": True}, "dom_click_used": False}

    red_factual = (kpi_real_pointer_pass(dom_result) is False)
    counterfactual_raised = False
    try:
        assert kpi_real_pointer_pass(dom_result) is True, (
            "RED counterfactual: DOM .click() must not satisfy kpi_real_pointer_pass")
    except AssertionError:
        counterfactual_raised = True
    masquerade_rejected = (kpi_real_pointer_pass(masquerade) is False
                           and kpi_real_pointer_pass(off_target) is False)
    green_passed = (kpi_real_pointer_pass(real_result) is True)

    red_first_static = {
        "criterion": "pointer_mode=='real' AND trusted_n>=2 AND hit.inAnchor AND NOT dom_click_used",
        "red_target": dom_result,
        "red_factual_not_pass": red_factual,
        "red_counterfactual_assert_raised": counterfactual_raised,
        "red_counterfactual_assert_text":
            "assert kpi_real_pointer_pass(dom) is True  # must raise",
        "masquerade_rejected": masquerade_rejected,
        "green_target": real_result,
        "green_passed": green_passed,
        "pair_ok": bool(red_factual and counterfactual_raised and green_passed
                        and masquerade_rejected),
    }
    checks["static_red_first_pair_ok"] = red_first_static["pair_ok"]

    runtime = {
        "status": "UNDECIDABLE(no_stack_yet)",
        "why": "no dev stack / CDP 9333+N available in this leaf run; runtime RED/GREEN not run",
        "reuse": "rp_v3.red_first_proof(cdp): RED = DOM click => trusted_n==0 + counterfactual "
                 "assert trusted_n>=2 raises; GREEN = real pointer => trusted_n>=2 + hit.inAnchor",
        "do_not_fabricate": True,
    }

    stack_checklist = [
        "P0 preflight via test_reports/_harness/test_entry_adapter.py (recipe_id+version, hard gate)",
        "open live CDP (dev offset) and run rp_v3.red_first_proof(cdp); require pair_ok=True",
        "run the KPI terminate flow; assert R17_ACTION_PROOFS[*].pointer_mode=='real'",
        "assert every recorded action_proof has trusted_n>=2, hit_target=True, dom_click_used=False",
        "assert no action_proof has pointer_mode=='dom_click' for a KPI action",
        "negative control: force a DOM click arm once; assert it is NOT counted (trusted_n==0)",
        "record run-scoped evidence under <evidence-dir>/<case-id>/ and close P3",
    ]

    overall = "PASS" if all(checks.values()) else "FAIL"
    out = {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "leaf": "R17-RERUN-V4 leaf H (test instrument, real-pointer rewrite)",
        "paths": {"probe": PROBE, "build_tree": BUILD, "stop_pilot": STOP},
        "overall_static": overall,
        "note": "overall_static==PASS is a STATIC code-contract result only; it is NOT a runtime "
                "PASS. Runtime red-first stays UNDECIDABLE until a stack exists.",
        "static_checks": checks,
        "kpi_funcs": per_func,
        "retired_markers": present_markers,
        "forbidden_callsites_found": forbidden_hits,
        "red_first_static": red_first_static,
        "runtime_red_first": runtime,
        "stack_self_check_checklist": stack_checklist,
    }
    out_path = os.path.join(HERE, "static_red_first_result.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"out": out_path, "overall_static": overall,
                      "pair_ok": red_first_static["pair_ok"],
                      "checks": checks}, ensure_ascii=False))
    return 0 if overall == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
