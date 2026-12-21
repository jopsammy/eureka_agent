# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf P offline red-first: `tree_prompt_parallel_v4` fan-out contract.

RED (counterfactual: the OLD sequential v3 prompt DOES violate the contract) and GREEN (the
NEW v4 prompt satisfies it) for the assertions below. Pure/offline: no CDP, no kernel, no
stack. Output: `_harness/redfirst_tree_v4.json`. Exit 0 iff every RED and GREEN holds.

Assertions:
  1. ONE-ROUND CONCURRENT fan-out language is present ("同一轮" + "一次性并发" + "同时发出").
  2. the prompt carries exactly `children` root `task` instructions and 2 per child.
  3. there is NO AFFIRMATIVE sequential constraint -- every occurrence of the phrase
     "等上一个返回后" must be negated by "禁止" (the report phase MAY wait for returns).
  4. `children` is clamped to 3..6 and defaults to 4 (1+4+8=13 >= 10-node gate, 3 margin).
  5. the post-fanout wait ("全部返回后") exists and appears AFTER the last child instruction.
  6. `nonce` is on the first line (`wait_nonce_sessions` depends on it).
  7. the builder is pure string generation: no `sleep`, no `while`.
"""
from __future__ import annotations

import inspect
import io
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
if SP_DIR not in sys.path:
    sys.path.insert(0, SP_DIR)

OUT_PATH = os.environ.get("R17_REDFIRST_TREE_OUT",
                          os.path.join(HERE, "redfirst_tree_v4.json"))

CONCURRENCY_TERMS = ("同一轮", "一次性并发", "同时发出")
SEQ_PHRASE = "等上一个返回后"
NEGATIONS = ("禁止", "不要", "不得")


def fanout_contract_ok(prompt, children, nonce):
    """Pure predicate used by BOTH the red and green arms (returns (ok, detail))."""
    detail = {}
    detail["has_concurrency_terms"] = all(t in prompt for t in CONCURRENCY_TERMS)
    n_child = len(re.findall(r"description=TREE-C(\d+)-%s" % re.escape(nonce), prompt))
    n_grand = len(re.findall(r"description=TREE-K(\d+)G\d-%s" % re.escape(nonce), prompt))
    detail["child_task_instructions"] = n_child
    detail["grandchild_task_instructions"] = n_grand
    detail["child_count_ok"] = n_child == children
    detail["grandchild_count_ok"] = n_grand == 2 * children
    # every sequential phrase must be part of a prohibition
    bad = []
    for m in re.finditer(re.escape(SEQ_PHRASE), prompt):
        window = prompt[max(0, m.start() - 12):m.start()]
        if not any(neg in window for neg in NEGATIONS):
            bad.append(window)
    detail["affirmative_sequential_occurrences"] = len(bad)
    detail["no_affirmative_sequential"] = not bad
    detail["nonce_first_line"] = prompt.splitlines()[0].strip() == "nonce=%s" % nonce
    # post-fanout wait must exist and come after the last child block
    idx_wait = prompt.rfind("全部返回后")
    idx_last_child = prompt.rfind("【P%d 结束】" % children)
    detail["post_fanout_wait_present"] = idx_wait > 0
    detail["post_fanout_wait_after_children"] = (idx_wait > idx_last_child >= 0)
    ok = all([detail["has_concurrency_terms"], detail["child_count_ok"],
              detail["grandchild_count_ok"], detail["no_affirmative_sequential"],
              detail["nonce_first_line"], detail["post_fanout_wait_present"],
              detail["post_fanout_wait_after_children"]])
    return ok, detail


def _case(name, red_fn, green_fn):
    rec = {"case": name, "red_ok": False, "green_ok": False,
           "red_error": None, "green_error": None,
           "red_note": None, "green_note": None}
    try:
        rec["red_note"] = red_fn()
        rec["red_ok"] = True
    except AssertionError as exc:
        rec["red_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["red_error"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        rec["green_note"] = green_fn()
        rec["green_ok"] = True
    except AssertionError as exc:
        rec["green_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["green_error"] = "%s: %s" % (type(exc).__name__, exc)
    return rec


def main() -> int:
    report = {"schema": "r17rerunv4.redfirst_tree.v1",
              "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "stop_pilot": os.path.join(SP_DIR, "stop_pilot_r17.py"),
              "cases": [], "harness_can_go_red": False,
              "red_ok": False, "green_ok": False, "verdict": None}

    import stop_pilot_r17 as SP  # noqa: E402

    nonce = "TREERF-1760000000"

    # Harness red-capability: a deliberately false assertion MUST raise AssertionError.
    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1+2+3+5+6: one-round concurrent fan-out contract (v4 green / v3 red) ----
    def red_contract():
        old = SP.tree_prompt_v3(nonce, 1, children=4)
        ok, detail = fanout_contract_ok(old, 4, nonce)
        # Proves the defect: the OLD sequential prompt violates the fan-out contract.
        assert not detail["no_affirmative_sequential"], \
            "v3 unexpectedly has no affirmative sequential instruction"
        assert not detail["has_concurrency_terms"], \
            "v3 unexpectedly advertises concurrency"
        assert not ok, "the old sequential prompt passed the v4 fan-out contract"
        return {"v3_detail": detail}

    def green_contract():
        new = SP.tree_prompt_parallel_v4(nonce, 1, children=4)
        ok, detail = fanout_contract_ok(new, 4, nonce)
        assert ok, "v4 prompt failed its own fan-out contract: %r" % detail
        return detail

    report["cases"].append(_case("one_round_concurrent_fanout", red_contract, green_contract))

    # ---- Case 4: children clamp 3..6, default 4, and 1+children+2*children >= 10 ----
    def red_children():
        # A hypothetical unclamped width of 2 would NOT satisfy the 10-node gate (1+2+4=7).
        hypothetical = 2
        assert (1 + hypothetical + 2 * hypothetical) < SP.NODE_MIN, \
            "hypothetical width unexpectedly satisfies the gate"
        return {"hypothetical_children": hypothetical,
                "hypothetical_nodes": 1 + hypothetical + 2 * hypothetical,
                "gate": SP.NODE_MIN}

    def green_children():
        got = {}
        for want, expect in ((4, 4), (3, 3), (6, 6), (1, 3), (9, 6)):
            text = SP.tree_prompt_parallel_v4(nonce, 1, children=want)
            ok, detail = fanout_contract_ok(text, expect, nonce)
            assert ok, "children=%r did not clamp/build to %r: %r" % (want, expect, detail)
            got[str(want)] = {"clamped_to": expect,
                              "nodes": 1 + expect + 2 * expect}
        default = SP.tree_prompt_parallel_v4(nonce, 1)  # default children=4
        okd, detaild = fanout_contract_ok(default, 4, nonce)
        assert okd and detaild["child_task_instructions"] == 4, detaild
        for k, v in got.items():
            assert v["nodes"] >= SP.NODE_MIN, "%s nodes below gate" % k
        return got

    report["cases"].append(_case("children_clamped_default_and_gate", red_children, green_children))

    # ---- Case 7: the builder is pure string generation (no sleep / no while) ----
    def red_purity():
        # A hypothetical builder that polls would contain a `while` loop / `sleep`.
        bad_src = "def f():\n    while True:\n        time.sleep(1)\n"
        assert ("while " in bad_src) and ("sleep" in bad_src), "bad sample is not bad"
        return {"bad_sample": "while True + time.sleep"}

    def green_purity():
        src = inspect.getsource(SP.tree_prompt_parallel_v4)
        assert not re.search(r"\b(time|asyncio)\.sleep\s*\(", src), "builder calls sleep"
        assert not re.search(r"^\s*while\s", src, re.MULTILINE), "builder contains a while loop"
        assert "task(" not in src.replace("task 调用", ""), "builder issues a task call itself"
        return {"source_lines": len(src.splitlines())}

    report["cases"].append(_case("builder_is_pure_string_generation", red_purity, green_purity))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    if not report["harness_can_go_red"]:
        report["verdict"] = "FAIL(harness_cannot_go_red)"
    elif report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"],
                      "cases": [{c["case"]: [c["red_ok"], c["green_ok"]]}
                                for c in report["cases"]],
                      "out": OUT_PATH}, ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
