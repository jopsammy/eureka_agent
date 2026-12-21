# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — tree_prompt_v3 (children + 3-segment report) evidence.

Produces:
  * fix/tree_prompt_v3b_check.txt      -- counts/lengths + pure-generation + route evidence
  * fix/tree_prompt_v3b_red_first.json -- RED/GREEN on ping_n + 4-child + self-check ping

No full sample run; prompt strings generated in-process only.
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
NONCE = "R17STOP-V3B-20261122"

if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)
import stop_pilot_r17 as S  # noqa: E402


def counts(t, children):
    return {
        "len": len(t),
        "nonce_present": NONCE in t,
        "n_children_param": children,
        "desc_TREE_C_raw": t.count("description=TREE-C"),
        "root_child_desc_markers": {k: t.count("description=TREE-C%d-" % k)
                                    for k in range(1, children + 1)},
        "n_root_child_desc": sum(
            1 for k in range(1, children + 1)
            if ("description=TREE-C%d-" % k) in t),
        "grandchild_ok_instructions": t.count("完成后只回复 OK-C"),
        "ok_c_occurrences": t.count("OK-C"),
        "ping_n_1_127": t.count("ping -n 1 127.0.0.1"),
        "ping_n_1_any": t.count("ping -n 1 "),
        "ping_n_25_127": t.count("ping -n 25 127.0.0.1"),
        "ping_n_25_any": t.count("ping -n 25"),
        "has_3_segments": ("分 3 段" in t and "第 1 段" in t
                           and "第 2 段" in t and "第 3 段" in t),
        "has_ge_400": ("≥400" in t),
        "has_400_chars_phrase": ("不少于 400 字符" in t),
        "has_selfcheck_ping_phrase": ("先自己真实执行一次 bash 命令" in t
                                      and "只执行一次" in t),
    }


def main():
    os.makedirs(FIX, exist_ok=True)
    root_stop = S.tree_prompt_v3(NONCE, 1, children=4)
    child_stop = S.tree_prompt_v3(NONCE, 25, children=3)
    rc = counts(root_stop, 4)
    cc = counts(child_stop, 3)

    # ---- RED / GREEN ----
    red_text = 'assert "ping -n 25" in root_stop, "RED: root-stop variant must NOT contain ping -n 25"'
    red_raised = False
    try:
        assert "ping -n 25" in root_stop, (
            "RED counterfactual: root-stop variant must NOT contain ping -n 25")
    except AssertionError:
        red_raised = True
    green_text = ('assert root_stop.count("description=TREE-C") == 4 and '
                  'root_stop.count("ping -n 1 127.0.0.1") >= 9, '
                  '"GREEN: root-stop needs 4 children + >=9 ping -n 1"')
    green_passed = False
    try:
        assert (root_stop.count("description=TREE-C") == 4
                and root_stop.count("ping -n 1 127.0.0.1") >= 9), (
            "GREEN: root-stop needs 4 children + >=9 ping -n 1")
        green_passed = True
    except AssertionError:
        green_passed = False

    red = {
        "note": "instrument-level prompt evidence for tree_prompt_v3(children=4); NOT a product verdict",
        "defect_context": {
            "symptom": "s1r6: max_node=8, root went idle first -> invalid(root_idle_before_gate)",
            "cause": "3-child tree under-shoots the 10-node gate under model-following jitter; "
                     "final report ended too fast",
            "fix": "root-stop children=4 (13 sessions); root self-check ping + 3-segment >=400 "
                   "char final report to keep streaming while nodes register",
        },
        "red_assert": red_text,
        "green_assert": green_text,
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "root_stop_counts": rc,
        "child_stop_counts": cc,
        "recompute_cmd": r"python test_reports\r17_rerun_v3_20261122\fix\_tree_prompt_v3b_check.py",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(FIX, "tree_prompt_v3b_red_first.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    # py_compile
    pyc_ok = True
    try:
        py_compile.compile(STOP, doraise=True)
        pyc = "OK"
    except Exception as exc:  # noqa: BLE001
        pyc_ok = False
        pyc = "FAIL:%s" % exc

    # pure generation: no While, no sleep(), every For bounded (tuple or range())
    src = inspect.getsource(S.tree_prompt_v3)
    tree = ast.parse(src)
    has_while = any(isinstance(n, ast.While) for n in ast.walk(tree))
    calls_sleep = any(isinstance(n, ast.Call) and getattr(n.func, "id", None) == "sleep"
                      for n in ast.walk(tree))

    def iter_kind(node):
        it = node.iter
        if isinstance(it, ast.Tuple):
            return "tuple"
        if isinstance(it, ast.Call) and getattr(it.func, "id", None) == "range":
            return "range()"
        if isinstance(it, ast.Name):
            return "bounded-local"
        return "unknown"

    for_nodes = [n for n in ast.walk(tree) if isinstance(n, ast.For)]
    iter_kinds = [iter_kind(n) for n in for_nodes]
    for_bounded = all(k != "unknown" for k in iter_kinds)
    pure = (not has_while) and (not calls_sleep) and for_bounded

    stop_lines = open(STOP, "r", encoding="utf-8").read().splitlines()

    def find(sub, start=1):
        for i, ln in enumerate(stop_lines, 1):
            if i >= start and sub in ln:
                return i, ln.strip()
        return None, None

    def_ln, _ = find("def tree_prompt_v3(")
    route_ln, _ = find("children=(4 if args.mode ==")
    route2_ln, route2 = find("nonce, 1 if args.mode ==")
    node_min_ln, node_min_txt = find("NODE_MIN = 10")
    want_ln, want_txt = find("want = bool(big_gate and root_busy)")
    leaf_ln, leaf_txt = find('"--leaf-ping-n"')

    lines = []
    lines.append("R17-RERUN-V3 / WP-1 continuation — tree_prompt_v3 (children + 3-seg) check")
    lines.append("=" * 72)
    lines.append("")
    lines.append("[1] py_compile stop_pilot_r17.py: %s" % pyc)
    lines.append("[2] pure string generation: %s (no while=%s, no sleep-call=%s, "
                 "for bounded=%s, n_for=%d, iter_kinds=%s)"
                 % (pure, not has_while, not calls_sleep, for_bounded, len(for_nodes),
                    iter_kinds))
    lines.append("[3] definition/routing")
    lines.append("  def tree_prompt_v3 at line %s" % def_ln)
    lines.append("  route (children=...) line %s: %s" % (route_ln,
                 (stop_lines[route_ln - 1].strip() if route_ln else None)))
    lines.append("  route (ping_n=...) line %s: %s" % (route2_ln, route2))
    lines.append("")
    lines.append("[4] root-stop variant  tree_prompt_v3(nonce, 1, children=4)  len=%d" % rc["len"])
    for k in ("nonce_present", "desc_TREE_C_raw", "n_root_child_desc",
              "grandchild_ok_instructions", "ok_c_occurrences",
              "ping_n_1_127", "ping_n_25_127", "ping_n_25_any",
              "has_3_segments", "has_ge_400", "has_400_chars_phrase",
              "has_selfcheck_ping_phrase"):
        lines.append("    %-30s = %s" % (k, rc[k]))
    lines.append("    root_child_desc_markers = %s" % rc["root_child_desc_markers"])
    lines.append("")
    lines.append("[5] child-stop variant tree_prompt_v3(nonce, 25, children=3)  len=%d" % cc["len"])
    for k in ("nonce_present", "desc_TREE_C_raw", "n_root_child_desc",
              "grandchild_ok_instructions", "ok_c_occurrences",
              "ping_n_1_127", "ping_n_25_127",
              "has_3_segments", "has_ge_400", "has_400_chars_phrase"):
        lines.append("    %-30s = %s" % (k, cc[k]))
    lines.append("    root_child_desc_markers = %s" % cc["root_child_desc_markers"])
    lines.append("")
    lines.append("[6] expected-count assertions")
    checks = {
        "root_desc_TREE_C==4": rc["desc_TREE_C_raw"] == 4,
        "root_grandchild_ok_instr==8": rc["grandchild_ok_instructions"] == 8,
        "root_ping_n_1_127==9 (8 grandchild + 1 root self-check)": rc["ping_n_1_127"] == 9,
        "root_has_no_ping_n_25": rc["ping_n_25_any"] == 0,
        "child_desc_TREE_C==3": cc["desc_TREE_C_raw"] == 3,
        "child_grandchild_ok_instr==6": cc["grandchild_ok_instructions"] == 6,
        "child_ping_n_25_127==6": cc["ping_n_25_127"] == 6,
    }
    for k, v in checks.items():
        lines.append("    %-50s %s" % (k, v))
    lines.append("")
    lines.append("[7] RED / GREEN")
    lines.append("  RED   : %s -> raised=%s" % (red_text, red_raised))
    lines.append("  GREEN : %s -> passed=%s" % (green_text, green_passed))
    lines.append("  pair_ok=%s" % red["pair_ok"])
    lines.append("")
    lines.append("[8] gate predicates UNCHANGED (evidence)")
    lines.append("  line %s: %s" % (node_min_ln, node_min_txt))
    lines.append("  line %s: %s" % (want_ln, want_txt))
    lines.append("  line %s: %s" % (leaf_ln, leaf_txt))
    lines.append("")
    lines.append("[9] boundary")
    lines.append("  No full sample run; G-P0 executed by the group. Prompt-level evidence only.")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(FIX, "tree_prompt_v3b_check.txt"), "w",
              encoding="utf-8", newline="") as fh:
        fh.write(text)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text)
    ok = (red["pair_ok"] and pyc_ok and pure and all(checks.values()))
    print("OK=%s pair_ok=%s" % (ok, red["pair_ok"]))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
