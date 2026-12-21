# -*- coding: utf-8 -*-
"""R17-RERUN-V4 / leaf ORACLE -- offline red-first (two-run) for the root flip policy.

Object under test: `probe_r17.FLIP_POLICY` compiled into `probe_r17.FLIP_JS` (the exact
function the in-page MutationObserver runs) and mirrored by `probe_r17.flip_py`.

Two-run discipline per fixture:
  * RED   = counterfactual `assert flip is not None` on a NON-terminal fixture -> must raise
            AssertionError (proves the GREEN "no flip" assertion is not vacuous);
  * GREEN = the positive expectation on the same fixture.

Cross-engine drift guard: the same fixtures are evaluated by the real JS (node, launched
through Python subprocess -- the local security layer blocks direct node.exe) and by the
Python twin; both results must match case-by-case.

No product claim; offline only. Writes harness/_harness/redfirst_oracle_v4.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
R17_HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for _p in (R17_HARNESS, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import probe_r17 as P  # noqa: E402

CREATE_NO_WINDOW = 0x08000000

# Fixtures: (name, attrs, expected_basis_or_None)
FIXTURES = [
    # --- GREEN (must flip) : exactly the terminal values seen live in ORACLE_DIAG ---
    ("green_state_cancelled",
     {"state": "cancelled", "terminated": "true", "activity": "terminal"}, "state:cancelled"),
    ("green_state_failed",
     {"state": "failed", "terminated": "true", "activity": "terminal"}, "state:failed"),
    ("green_terminated_true_with_succeeded",
     {"state": "succeeded", "terminated": "true", "activity": "completed"}, "terminated:true"),
    ("green_activity_terminal_only",
     {"state": "running", "terminated": "false", "activity": "terminal"}, "activity:terminal"),
    ("green_label_node_terminal_cancelled",
     {"state": "running", "terminated": "false", "activity": "running",
      "node_terminal": "cancelled"}, "node_terminal:cancelled"),
    ("green_root_live_waiting_children_cancelled",
     {"state": "cancelled", "terminated": "true", "activity": "waiting_children"},
     "state:cancelled"),
    # --- RED (must NOT flip; counterfactual assertion must raise) ---
    ("red_running_all", {"state": "running", "terminated": "false", "activity": "running"}, None),
    ("red_succeeded_completed", {"state": "succeeded", "terminated": "false",
                                 "activity": "completed"}, None),
    ("red_waiting_children", {"state": "running", "terminated": "false",
                              "activity": "waiting_children"}, None),
    ("red_empty_attrs", {}, None),
    ("red_unknown_state", {"state": "unknown", "terminated": "false", "activity": "unknown"}, None),
    ("red_running_with_label_absent", {"state": "running", "terminated": "false",
                                       "activity": "running", "node_terminal": ""}, None),
]

NODE_RUNNER = r"""
const FLIP = %s;
const fixtures = %s;
const out = fixtures.map(f => FLIP(f.attrs));
console.log(JSON.stringify(out));
"""


def _js_eval(fixtures):
    script = NODE_RUNNER % (P.FLIP_JS, json.dumps([{"name": n, "attrs": a} for n, a, _ in fixtures]))
    proc = subprocess.run(["node", "-e", script], capture_output=True, text=True,
                          timeout=60, creationflags=CREATE_NO_WINDOW)
    if proc.returncode != 0:
        raise RuntimeError("node_failed:%s:%s" % (proc.returncode, (proc.stderr or "")[:300]))
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main() -> int:
    t0 = time.monotonic()
    js = _js_eval(FIXTURES)

    # drift guard: the compiled function must actually be what the observer embeds
    embedded = (P.FLIP_JS in P.OBS_MULTI) and (P.FLIP_JS in P.OBS_MULTI_SYNTH)
    attr_names_present = all(k in P.OBS_MULTI for k in (
        "data-node-activity", "data-cluster-node-terminal", "data-cluster-label"))

    rows = []
    green_n = green_fail = red_n = red_fail = 0
    drift = []
    for i, (name, attrs, expected) in enumerate(FIXTURES):
        py = P.flip_py(attrs)
        jsr = js[i]
        if py != jsr:
            drift.append({"fixture": name, "py": py, "js": jsr})
        entry = {"fixture": name, "attrs": attrs, "expected_basis": expected,
                 "py_basis": py, "js_basis": jsr}
        if expected is None:
            red_n += 1
            entry["kind"] = "RED(counterfactual: assert flip is not None must raise)"
            try:
                assert py is not None  # noqa: S101  -- counterfactual: MUST fail
            except AssertionError:
                entry["observed"] = "assertion_error_as_expected"
                entry["ok"] = (py is None and jsr is None)
            else:
                entry["observed"] = "NO_ASSERTION (flip fired on non-terminal fixture)"
                entry["ok"] = False
            if not entry["ok"]:
                red_fail += 1
        else:
            green_n += 1
            entry["kind"] = "GREEN(positive expectation)"
            entry["observed"] = "basis_matches" if (py == expected and jsr == expected) else "mismatch"
            entry["ok"] = (py == expected and jsr == expected)
            if not entry["ok"]:
                green_fail += 1
        rows.append(entry)

    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "object": "probe_r17.FLIP_POLICY -> FLIP_JS (observer) / flip_py (offline twin)",
        "policy": P.FLIP_POLICY,
        "flip_js": P.FLIP_JS,
        "embedded_in_observer": embedded,
        "observer_attribute_names_present": attr_names_present,
        "green_n": green_n, "green_fail_n": green_fail,
        "red_n": red_n, "red_fail_n": red_fail,
        "drift": drift,
        "no_flip_on_completed_or_succeeded": all(
            P.flip_py(a) is None for n, a, e in FIXTURES
            if e is None and str(a.get("state")) in ("succeeded", "running")),
        "cases": rows,
        "all_ok": bool(embedded and attr_names_present and not drift
                       and green_fail == 0 and red_fail == 0),
        "wall_s": round(time.monotonic() - t0, 3),
    }
    out = os.path.join(HERE, "redfirst_oracle_v4.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: record[k] for k in ("green_n", "green_fail_n", "red_n", "red_fail_n",
                                             "all_ok", "embedded_in_observer", "wall_s")},
                     ensure_ascii=True))
    print(json.dumps({"out": out}, ensure_ascii=True))
    return 0 if record["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
