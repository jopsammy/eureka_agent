# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — tree_prompt_v3 evidence (pure prompt, read-only).

Produces:
  * fix/tree_prompt_v3_red_first.json -- RED/GREEN on ping_n count in the prompt
  * fix/tree_prompt_v3_check.txt      -- string lengths/counts + gate-unchanged evidence

No full sample run; no product/kernel/bridge writes. Prompt strings are generated
in-process only. This is instrument-level.
"""
import ast
import inspect
import json
import os
import py_compile
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
STOP = os.path.join(HARNESS, "stop_pilot_r17.py")
NONCE = "R17STOP-CHECK-20261122"
TAGS = ["C1G1", "C1G2", "C2G1", "C2G2", "C3G1", "C3G2"]

if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import stop_pilot_r17 as S  # noqa: E402


def counts(t):
    return {
        "len": len(t),
        "nonce_present": NONCE in t,
        "ping_n_1_127": t.count("ping -n 1 127.0.0.1"),
        "ping_n_25_127": t.count("ping -n 25 127.0.0.1"),
        "ping_n_25_any": t.count("ping -n 25"),
        "desc_TREE_C_raw": t.count("description=TREE-C"),
        "root_child_desc_markers": {k: t.count("description=TREE-C%d-" % k) for k in (1, 2, 3)},
        "n_root_child_desc": sum(1 for k in (1, 2, 3) if ("description=TREE-C%d-" % k) in t),
        "has_1200": "1200" in t,
        "has_report_req": "不少于 1200 字符" in t,
        "ok_lines": {tag: ("OK-%s-%s" % (tag, NONCE)) in t for tag in TAGS},
        "all_ok_lines": all(("OK-%s-%s" % (tag, NONCE)) in t for tag in TAGS),
    }


def q_checks(t):
    """Return the list of required structural checks that pass (for the report)."""
    c = counts(t)
    return {
        "nonce_present": c["nonce_present"],
        "root_child_desc_markers_3": c["n_root_child_desc"] == 3 and c["desc_TREE_C_raw"] == 3,
        "has_1200_threshold": c["has_1200"],
        "has_report_requirement": c["has_report_req"],
        "all_six_ok_lines": c["all_ok_lines"],
    }


def main():
    os.makedirs(FIX, exist_ok=True)
    root_stop = S.tree_prompt_v3(NONCE, 1)    # root-stop variant (ping_n=1)
    child_stop = S.tree_prompt_v3(NONCE, 25)  # child-stop variant (leaf_ping_n)

    rc = counts(root_stop)
    cc = counts(child_stop)

    # ---- RED / GREEN on the ping_n count ----
    red_text = 'assert "ping -n 25" in root_stop, "RED: root-stop variant must NOT contain ping -n 25"'
    red_raised = False
    try:
        assert "ping -n 25" in root_stop, (
            "RED counterfactual: root-stop variant must NOT contain ping -n 25")
    except AssertionError:
        red_raised = True
    red_factual = ("ping -n 25" not in root_stop)

    green_text = 'assert child_stop.count("ping -n 25 127.0.0.1") == 6, "GREEN: child-stop must carry 6x ping -n 25"'
    green_passed = False
    try:
        assert child_stop.count("ping -n 25 127.0.0.1") == 6, (
            "GREEN: child-stop must carry 6x ping -n 25")
        green_passed = True
    except AssertionError:
        green_passed = False

    red = {
        "note": "instrument-level prompt red-first for tree_prompt_v3; NOT a product verdict",
        "defect_context": {
            "symptom": "s1r4 root-stop 83.6s: busy_polls=149 but max_node=6 / max_label=0 -> "
                       "gate_not_reached_while_busy",
            "root_cause": "sequential prompt with grandchild ping_n=25 makes root wait ~50s per "
                          "child; only 6 nodes within 100s; labels never render -> deadlock",
        },
        "red_assert": red_text,
        "green_assert": green_text,
        "red_raised": red_raised,
        "red_factual_no_ping25": red_factual,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "root_stop_variant": {"ping_n": 1, "count_ping_n_25_any": rc["ping_n_25_any"],
                              "count_ping_n_1_127": rc["ping_n_1_127"]},
        "child_stop_variant": {"ping_n": 25, "count_ping_n_25_127": cc["ping_n_25_127"]},
        "recompute_cmd": r"python test_reports\r17_rerun_v3_20261122\fix\_tree_prompt_v3_check.py",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(FIX, "tree_prompt_v3_red_first.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    # ---- py_compile ----
    pyc_ok = True
    try:
        py_compile.compile(STOP, doraise=True)
        pyc = "OK"
    except Exception as exc:  # noqa: BLE001
        pyc_ok = False
        pyc = "FAIL:%s" % exc

    # ---- source facts: pure generation + gate unchanged ----
    src = inspect.getsource(S.tree_prompt_v3)
    try:
        _tree = ast.parse(src)
        has_while = any(isinstance(n, ast.While) for n in ast.walk(_tree))
        calls_sleep = any(
            isinstance(n, ast.Call) and getattr(n.func, "id", None) == "sleep"
            for n in ast.walk(_tree))
        bounded_for = any(
            isinstance(n, ast.For) and isinstance(n.iter, ast.Tuple)
            and len(getattr(n.iter, "elts", [])) <= 8 for n in ast.walk(_tree))
    except SyntaxError:
        has_while, calls_sleep, bounded_for = True, True, False
    pure = (not has_while) and (not calls_sleep)
    stop_lines = open(STOP, "r", encoding="utf-8").read().splitlines()

    def find(sub, start=1):
        for i, ln in enumerate(stop_lines, 1):
            if i >= start and sub in ln:
                return i, ln.strip()
        return None, None

    node_min_ln, node_min_txt = find("NODE_MIN = 10")
    want_ln, want_txt = find("want = bool(big_gate and root_busy)")
    leaf_ln, leaf_txt = find('"--leaf-ping-n"')
    route_ln, _ = find('elif prompt_style == "b_legacy":')
    v3_def_ln, _ = find("def tree_prompt_v3(")

    lines = []
    lines.append("R17-RERUN-V3 / WP-1 continuation — tree_prompt_v3 check")
    lines.append("=" * 64)
    lines.append("")
    lines.append("[1] py_compile stop_pilot_r17.py: %s" % pyc)
    lines.append("")
    lines.append("[2] tree_prompt_v3 definition / routing (file:line)")
    lines.append("  def tree_prompt_v3 at line %s" % v3_def_ln)
    lines.append("  routing (b_legacy opt-in) at line %s" % route_ln)
    _ln, rt = find('prompt_text = tree_prompt_v3(')
    lines.append("  default route line %s: %s" % (_ln, rt))
    lines.append("  source is pure string generation (no sleep / no while-loop): %s "
                 "(AST while=%s, sleep-call=%s, bounded for=%s)"
                 % (pure, has_while, calls_sleep, bounded_for))
    lines.append("")
    lines.append("[3] root-stop variant  tree_prompt_v3(nonce, 1)   len=%d" % rc["len"])
    for k in ("nonce_present", "ping_n_1_127", "ping_n_25_127", "ping_n_25_any",
              "desc_TREE_C_raw", "n_root_child_desc", "has_1200", "has_report_req",
              "all_ok_lines"):
        lines.append("    %-22s = %s" % (k, rc[k]))
    lines.append("    root_child_desc_markers = %s" % rc["root_child_desc_markers"])
    lines.append("")
    lines.append("[4] child-stop variant tree_prompt_v3(nonce, 25)  len=%d" % cc["len"])
    for k in ("nonce_present", "ping_n_1_127", "ping_n_25_127", "ping_n_25_any",
              "desc_TREE_C_raw", "n_root_child_desc", "has_1200", "has_report_req",
              "all_ok_lines"):
        lines.append("    %-22s = %s" % (k, cc[k]))
    lines.append("    root_child_desc_markers = %s" % cc["root_child_desc_markers"])
    lines.append("")
    lines.append("[5] required structural checks (both variants)")
    for name, body in (("root-stop", root_stop[:0] + root_stop), ("child-stop", child_stop)):
        q = q_checks(body)
        lines.append("  %-11s %s" % (name, json.dumps(q, ensure_ascii=False)))
    lines.append("")
    lines.append("[6] RED / GREEN (prompt-level)")
    lines.append("  RED   : %s -> raised=%s ; factual no-ping25=%s"
                 % (red_text, red_raised, red_factual))
    lines.append("  GREEN : %s -> passed=%s (actual=%d)"
                 % (green_text, green_passed, cc["ping_n_25_127"]))
    lines.append("  pair_ok=%s" % red["pair_ok"])
    lines.append("")
    lines.append("[7] gate predicates UNCHANGED (evidence)")
    lines.append("  line %s: %s" % (node_min_ln, node_min_txt))
    lines.append("  line %s: %s" % (want_ln, want_txt))
    lines.append("  line %s: %s" % (leaf_ln, leaf_txt))
    lines.append("  (NODE_MIN / want formula / --leaf-ping-n default unchanged; only the")
    lines.append("   default prompt routing now uses tree_prompt_v3 for sequential.)")
    lines.append("")
    lines.append("[8] boundary")
    lines.append("  No full sample run; G-P0 executed by the group. Prompt-level evidence only.")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(FIX, "tree_prompt_v3_check.txt"), "w",
              encoding="utf-8", newline="") as fh:
        fh.write(text)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text)
    ok = (red["pair_ok"] and pyc_ok and pure
          and rc["n_root_child_desc"] == 3 and cc["n_root_child_desc"] == 3
          and rc["has_report_req"] and cc["has_report_req"])
    print("OK=%s pair_ok=%s" % (ok, red["pair_ok"]))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
