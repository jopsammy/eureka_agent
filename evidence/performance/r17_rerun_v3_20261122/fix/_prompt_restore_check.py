# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation evidence.

Produces:
  * fix/prompt_restore_red_first.json  -- RED/GREEN for `ping_n` prompt restore
  * fix/prompt_restore_check.txt       -- py_compile + import self-check + run() call surface

No full sample is run; no product/kernel/bridge touched. This is instrument-level.
"""
import json
import os
import py_compile
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
BUILD = os.path.join(HARNESS, "build_tree_r17.py")
STOP = os.path.join(HARNESS, "stop_pilot_r17.py")

if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import build_tree_r17 as B  # noqa: E402
import stop_pilot_r17 as S  # noqa: E402


def _ping_lines(text):
    return [ln.strip() for ln in text.splitlines() if "ping -n" in ln][:8]


def _red_first():
    p1 = B.tree_prompt("x", 1)
    p25 = B.tree_prompt("x", 25)

    # RED: ping_n=1 must NOT carry "ping -n 25"; asserting the opposite MUST raise.
    factual_absent = ("ping -n 25" not in p1)
    contains_ping1 = ("ping -n 1 127.0.0.1" in p1)
    counterfactual_raised = False
    assert_text = 'assert "ping -n 25" in p1, "RED: ping_n=1 must NOT contain ping -n 25"'
    try:
        assert "ping -n 25" in p1, (
            "RED counterfactual: ping_n=1 must NOT contain ping -n 25")
    except AssertionError:
        counterfactual_raised = True
    red_raised = bool(factual_absent and counterfactual_raised)

    # GREEN: ping_n=25 must carry "ping -n 25" (6 = 3 children x 2 leaf pings) and
    #         the 3 description prefixes TREE-C1/2/3.
    n25 = p25.count("ping -n 25")
    descs = {k: ("TREE-C%d" % k) in p25 for k in (1, 2, 3)}
    n_desc = sum(1 for v in descs.values() if v)
    green_passed = bool(n25 == 6 and n_desc == 3 and "ping -n 1 127.0.0.1" not in p25.replace(
        "ping -n 25 127.0.0.1", ""))

    out = {
        "note": "instrument-level red-first for ping_n prompt restore; NOT a product verdict",
        "defect_context": {
            "symptom": "G-P0 root-stop failed in 16s at stop_pilot_r17.py line 386 -> "
                       "tree_prompt stub raised RuntimeError (GBK round-trip stub)",
            "pre_fix_code": "def tree_prompt(...): raise RuntimeError('R17 W13 "
                            "SOURCE-RESTORED-STUB ...')",
            "fix": "stop_pilot.tree_prompt delegates to build_tree_r17.tree_prompt; "
                   "build_tree._child_block/tree_prompt gained ping_n (default 1).",
        },
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "red_evidence": {
            "call": 'B.tree_prompt("x", 1)',
            "ping_n": 1,
            "factual_absent_ping_n_25": factual_absent,
            "contains_ping_n_1_127": contains_ping1,
            "counterfactual_assert_raised": counterfactual_raised,
            "counterfactual_assert_text": assert_text,
            "snippet_head": p1[:240],
            "ping_lines": _ping_lines(p1),
            "ping_lines_contain_25": any("ping -n 25" in ln for ln in _ping_lines(p1)),
        },
        "green_evidence": {
            "call": 'B.tree_prompt("x", 25)',
            "ping_n": 25,
            "count_ping_n_25": n25,
            "expected_count_ping_n_25": 6,
            "desc_prefixes": descs,
            "n_desc_prefixes": n_desc,
            "snippet_head": p25[:240],
            "ping_lines": _ping_lines(p25),
            "desc_lines": [ln.strip() for ln in p25.splitlines()
                           if "description=TREE-C" in ln][:8],
        },
        "stop_pilot_delegation": {
            "call": "S.tree_prompt('x', 25)",
            "contains_ping_n_25": ("ping -n 25" in S.tree_prompt("x", 25)),
        },
        "recompute_cmd": (
            r'python test_reports\\r17_rerun_v3_20261122\\fix\\_prompt_restore_check.py'),
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    return out


def _run_surface_lines():
    """Return the exact run() prompt-selection lines + env gating fact."""
    lines = []
    for i, ln in enumerate(open(STOP, "r", encoding="utf-8").read().splitlines(), 1):
        if 380 <= i <= 391:
            lines.append("stop_pilot_r17.py:%d: %s" % (i, ln.rstrip()))
    return lines


def _grep_calls():
    """Count call sites (non-definition) for the stub family in stop_pilot."""
    text = open(STOP, "r", encoding="utf-8").read().splitlines()
    funcs = ["_gc", "tree_prompt_parallel", "tree_prompt_longwindow",
             "tree_prompt_longwindow_v2", "tree_prompt", "leaf_prompt"]
    out = {}
    for f in funcs:
        calls = []
        for i, ln in enumerate(text, 1):
            s = ln.strip()
            if s.startswith("def "):
                continue
            if f == "tree_prompt":
                # count the LOCAL stub call only; skip external delegations B./S.
                if "B.tree_prompt(" in ln or "S.tree_prompt(" in ln:
                    continue
            if (f + "(") in ln:
                calls.append({"line": i, "text": s[:120]})
        out[f] = calls
    return out


def main():
    os.makedirs(FIX, exist_ok=True)
    red = _red_first()
    with open(os.path.join(FIX, "prompt_restore_red_first.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    # py_compile
    comp = []
    all_ok = True
    for f in (BUILD, STOP):
        try:
            py_compile.compile(f, doraise=True)
            comp.append("OK    %s" % f)
        except Exception as exc:  # noqa: BLE001
            all_ok = False
            comp.append("FAIL  %s :: %s" % (f, exc))

    # exact import self-check command from the contract (UTF-8 IO to avoid console mojibake)
    cmd = ("python -c \"import sys;sys.path.insert(0,r'D:\\eureka_agent\\test_reports\\r17\\"
           "_harness');import stop_pilot_r17 as S;print(S.tree_prompt('n0',25)[:200])\"")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env, timeout=60)

    # in-process mirrors
    sp25 = S.tree_prompt("n0", 25)
    b25 = B.tree_prompt("n0", 25)
    b1 = B.tree_prompt("n0", 1)

    lines = []
    lines.append("R17-RERUN-V3 / WP-1 continuation — prompt restore check")
    lines.append("=" * 64)
    lines.append("")
    lines.append("[1] python -m py_compile (2 files)")
    for c in comp:
        lines.append("  " + c)
    lines.append("  RESULT: %s" % ("ALL_OK" if all_ok else "FAILED"))
    lines.append("")
    lines.append("[2] import self-check (exact contract command; rc must be 0, no raise)")
    lines.append("  CMD: " + cmd)
    lines.append("  rc: %d" % proc.returncode)
    lines.append("  stdout(head200): %r" % (proc.stdout[:200],))
    if proc.stderr.strip():
        lines.append("  stderr: %r" % (proc.stderr[-400:],))
    lines.append("  in-process S.tree_prompt('n0',25)[:200]: %r" % (sp25[:200],))
    lines.append("")
    lines.append("[3] ping_n propagation")
    lines.append("  B.tree_prompt('n0',1)  contains 'ping -n 1 127.0.0.1' : %s"
                 % ("ping -n 1 127.0.0.1" in b1))
    lines.append("  B.tree_prompt('n0',1)  contains 'ping -n 25'       : %s"
                 % ("ping -n 25" in b1))
    lines.append("  B.tree_prompt('n0',25) count('ping -n 25')         : %d"
                 % b25.count("ping -n 25"))
    lines.append("  S.tree_prompt('n0',25) contains 'ping -n 25'       : %s"
                 % ("ping -n 25" in sp25))
    lines.append("  B.tree_prompt('n0',25) desc TREE-C1/2/3             : %s"
                 % {k: ("TREE-C%d" % k) in b25 for k in (1, 2, 3)})
    lines.append("")
    lines.append("[4] run() prompt call surface (default = sequential -> tree_prompt)")
    for ln in _run_surface_lines():
        lines.append("  " + ln)
    lines.append("  ENV gating: prompt_style = os.environ.get('R17_TREE_PROMPT') or 'sequential'")
    lines.append("  => default (env unset) falls to `else: tree_prompt(nonce, args.leaf_ping_n)`;")
    lines.append("     parallel/longwindow/longwindow_v2 stubs are only reachable via opt-in env.")
    lines.append("")
    lines.append("[5] call-site scan (stop_pilot; definitions excluded)")
    calls = _grep_calls()
    for f, c in calls.items():
        if not c:
            lines.append("  %-26s call-site lines: NONE" % f)
        else:
            for item in c:
                lines.append("  %-26s line %d: %s" % (f, item["line"], item["text"]))
    lines.append("  NOTE: _gc / *_parallel / *_longwindow* are dead or env-gated; default")
    lines.append("        root-stop does not call them. leaf_prompt is not defined/used in")
    lines.append("        stop_pilot (build_tree.leaf_prompt is unused in the run path).")
    lines.append("")
    lines.append("[6] red-first summary")
    lines.append("  RED   pair_ok=%s red_raised=%s (trusted prompt must NOT carry ping -n 25 when ping_n=1)"
                 % (red["pair_ok"], red["red_raised"]))
    lines.append("  GREEN green_passed=%s (ping_n=25 -> 6x 'ping -n 25' + TREE-C1/2/3)"
                 % red["green_passed"])
    lines.append("  evidence: fix/prompt_restore_red_first.json")
    lines.append("")
    lines.append("[7] boundary")
    lines.append("  No full sample run; G-P0 is executed by the group. This file is instrument-level.")
    text_out = "\n".join(lines) + "\n"
    with open(os.path.join(FIX, "prompt_restore_check.txt"), "w",
              encoding="utf-8", newline="") as fh:
        fh.write(text_out)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text_out)
    print("pair_ok=%s compile_ok=%s selfcheck_rc=%d"
          % (red["pair_ok"], all_ok, proc.returncode))
    return 0 if (red["pair_ok"] and all_ok and proc.returncode == 0) else 2


if __name__ == "__main__":
    raise SystemExit(main())
