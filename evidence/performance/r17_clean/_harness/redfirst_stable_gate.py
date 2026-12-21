# -*- coding: utf-8 -*-
"""R17-CLEAN red-first proof for the anti-oscillation stability predicate.

Reproducible proof that the gate predicate added in build_tree_r17.py can go RED
(counterfactual AssertionError) and GREEN (forward pass), and that it rejects the
node=1<->10 oscillation / one-shot cases while accepting a sustained window.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.abspath(os.path.join(HERE, "..", "..", "r17", "_harness"))
sys.path.insert(0, HARNESS)

import build_tree_r17 as B  # noqa: E402


def main():
    rf = B.red_first()
    cases = {
        "sustained_3": B.stable_gate_ok([1, 1, 1], 3),          # True
        "sustained_after_start": B.stable_gate_ok([0, 1, 1, 1], 3),  # True
        "oscillation": B.stable_gate_ok([1, 0, 1, 0, 1], 3),    # False
        "one_shot": B.stable_gate_ok([1, 0, 0, 0], 3),          # False
        "short": B.stable_gate_ok([1, 1], 3),                   # False
        "need1": B.stable_gate_ok([1], 1),                      # True
        "node9_not_counted": B.tree_gate_ok(9, 4),              # False
        "node0_not_counted": B.tree_gate_ok(0, 4),              # False
    }
    expected = {
        "sustained_3": True, "sustained_after_start": True, "oscillation": False,
        "one_shot": False, "short": False, "need1": True,
        "node9_not_counted": False, "node0_not_counted": False,
    }
    checks = {k: (cases[k] == expected[k]) for k in cases}
    out = {
        "red_first": rf,
        "cases": cases,
        "expected": expected,
        "checks": checks,
        "all_pass": bool(rf.get("pair_ok") and all(checks.values())),
        "harness": HARNESS,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
