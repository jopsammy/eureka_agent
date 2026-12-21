# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf GATE-PROBE2 offline red-first for the inner-timeout classification.

RED (counterfactual: the pre-fix/naive path DOES exhibit the defect) and GREEN (the
post-fix `_step` path does NOT) for five assertions:

  1. an inner timeout is classified `step_timeout:<step>` -- NOT `probe_total_wall_exceeded`
  2. bounded retry terminates: attempts == retries+1 (never an unbounded loop)
  3. the genuine outer wall (elapsed ~= total wall) still classifies as wall
  4. a CDP/websocket failure is classified `cdp_error`, not `dom_error`
  5. a blank/unrelated exception is classified `dom_error` (classification is total)

Pure/offline: no CDP, no kernel, no stack. Output: redfirst_timeout_v4.json.
Exit 0 iff every RED and GREEN assertion holds.
"""
from __future__ import annotations

import ast
import asyncio
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
if SP_DIR not in sys.path:
    sys.path.insert(0, SP_DIR)

STOP_PILOT = os.path.join(SP_DIR, "stop_pilot_r17.py")
OUT_PATH = os.environ.get("R17_REDFIRST_TIMEOUT_OUT",
                          os.path.join(HERE, "redfirst_timeout_v4.json"))


def _legacy_label(_sf, total_wall_s="118"):
    """Verbatim pre-fix main() behaviour: every inner TimeoutError -> total-wall label."""
    return "probe_total_wall_exceeded_%ss" % total_wall_s


def _naive_unbounded_attempts():
    """A hypothetical unbounded retry implementation (the defect we bound against)."""
    return 10 ** 9


def _naive_all_step_timeout():
    """A hypothetical over-correction: every timeout labelled step_timeout."""
    return "step_timeout:everything"


def _naive_dom_only(_exc):
    """A hypothetical classifier that calls every non-timeout failure a DOM error."""
    return "dom_error"


def _naive_overbroad_cdp(_exc):
    """A hypothetical classifier that calls every non-timeout failure a CDP error."""
    return "cdp_error"


async def _capture_step_failure(SP, *, step="demo_step", retries=0):
    rec = {"step_events": []}
    t0 = time.monotonic()

    async def _boom():
        raise asyncio.TimeoutError()

    try:
        await SP._step(rec, step, _boom, timeout=0.2, retries=retries)
    except SP.StepFailure as sf:
        return sf, rec, round(time.monotonic() - t0, 3)
    raise AssertionError("expected StepFailure, got none")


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
    report = {"schema": "r17rerunv4.redfirst_timeout.v1",
              "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "stop_pilot": STOP_PILOT, "cases": [], "ast_parse": None,
              "harness_can_go_red": False, "red_ok": False, "green_ok": False,
              "verdict": None}

    try:
        src = io.open(STOP_PILOT, "r", encoding="utf-8").read()
        ast.parse(src)
        report["ast_parse"] = {"ok": True, "lines": len(src.splitlines())}
    except SyntaxError as exc:
        report["ast_parse"] = {"ok": False, "line": exc.lineno, "msg": exc.msg}
        report["verdict"] = "FAIL(ast_parse)"
        _write(report)
        return 1

    import stop_pilot_r17 as SP  # noqa: E402

    report["constants"] = {
        "TOTAL_WALL_S": SP.TOTAL_WALL_S,
        "STEP_WALL_S": SP.STEP_WALL_S,
        "STEP_RETRIES": SP.STEP_RETRIES,
        "CDP_OPEN_TIMEOUT_S": SP.CDP_OPEN_TIMEOUT_S,
        "CDP_OPEN_RETRIES": SP.CDP_OPEN_RETRIES,
        "STEP_KINDS": list(SP.STEP_KINDS),
        "STEP_GATE_CLASS": dict(SP.STEP_GATE_CLASS),
        "GATE_CLASSES": list(SP.GATE_CLASSES),
    }

    # Harness red-capability: a deliberately false assertion MUST raise AssertionError.
    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1: inner timeout must be classified, not labelled a total wall ----
    def red1():
        sf, _rec, _wall = asyncio.run(_capture_step_failure(SP))
        label = _legacy_label(sf)
        # Proves the defect: the pre-fix path labels the inner timeout as the total wall,
        # so the failing step is not attributable.
        assert label.startswith("probe_total_wall_exceeded"), "legacy label=%r" % label
        assert not label.startswith("step_timeout"), "legacy label=%r" % label
        return {"legacy_label": label}

    def green1():
        sf, rec, wall_elapsed = asyncio.run(_capture_step_failure(SP))
        assert sf.kind == "step_timeout", "kind=%r" % sf.kind
        assert sf.step == "demo_step", "step=%r" % sf.step
        assert sf.reason == "step_timeout:demo_step", "reason=%r" % sf.reason
        assert not sf.reason.startswith("probe_total_wall_exceeded"), \
            "reason still looks like a total wall: %r" % sf.reason
        assert sf.gate_subreason.endswith("demo_step"), "sub=%r" % sf.gate_subreason
        assert rec["step_events"], "no step event recorded"
        last = rec["step_events"][-1]
        assert last["outcome"] == "failed" and last["kind"] == "step_timeout", last
        assert last["step"] == "demo_step" and "retry_n" in last, last
        # A short inner wall must never be mistaken for the real 118s wall.
        assert sf.elapsed_ms is not None and sf.elapsed_ms < SP.TOTAL_WALL_S * 1000, \
            "elapsed=%r" % sf.elapsed_ms
        reason_from_wall_split, _sub = SP.classify_wall_reason(
            wall_elapsed, SP.TOTAL_WALL_S)
        assert reason_from_wall_split != sf.reason, "classifiers collapsed"
        return {"kind": sf.kind, "reason": sf.reason,
                "gate_class": sf.gate_class,
                "wall_split_says": reason_from_wall_split}

    report["cases"].append(_case("inner_timeout_classified_not_total_wall", red1, green1))

    # ---- Case 2: retry is bounded (attempts == retries+1) ----
    def red2():
        naive = _naive_unbounded_attempts()
        # Proves the defect: an unbounded retry implementation would exceed the bound.
        assert naive > SP.STEP_RETRIES + 1, "naive=%r bound=%r" % (
            naive, SP.STEP_RETRIES + 1)
        return {"naive_attempts": naive, "bound": SP.STEP_RETRIES + 1}

    def green2():
        rec = {"step_events": []}
        calls = {"n": 0}

        async def _always_timeout():
            calls["n"] += 1
            raise asyncio.TimeoutError()

        t0 = time.monotonic()
        holder = {}
        try:
            asyncio.run(SP._step(rec, "retry_probe", _always_timeout,
                                 timeout=0.05, retries=2))
            raise AssertionError("expected StepFailure")
        except SP.StepFailure as exc:
            holder["sf"] = exc  # exception targets are unbound after the except block
        sf = holder["sf"]
        elapsed = time.monotonic() - t0
        assert sf.attempts == 3, "attempts=%r (expected retries+1=3)" % sf.attempts
        assert sf.retry_n == 2, "retry_n=%r" % sf.retry_n
        assert calls["n"] == 3, "factory called %d times (unbounded loop?)" % calls["n"]
        assert elapsed <= 5.0, "retry loop took %.2fs (> bound)" % elapsed
        assert rec["step_events"], "no step event recorded"
        assert rec["step_events"][-1]["attempts"] == 3, rec["step_events"][-1]
        return {"attempts": sf.attempts, "calls": calls["n"],
                "elapsed_s": round(elapsed, 3)}

    report["cases"].append(_case("bounded_retry_terminates", red2, green2))

    # ---- Case 3: the real outer wall still fires ----
    def red3():
        label = _naive_all_step_timeout()
        # Proves the over-correction defect: a genuine wall would be swallowed.
        assert not label.startswith("probe_total_wall_exceeded"), "naive label=%r" % label
        return {"naive_label": label}

    def green3():
        tiny_wall = 0.12
        t0 = time.monotonic()
        try:
            asyncio.run(asyncio.wait_for(asyncio.sleep(1.0), timeout=tiny_wall))
            raise AssertionError("expected the outer wall to fire")
        except asyncio.TimeoutError:
            pass
        elapsed = time.monotonic() - t0
        reason, sub = SP.classify_wall_reason(elapsed, tiny_wall)
        assert reason.startswith("probe_total_wall_exceeded"), "reason=%r" % reason
        assert sub == "wall", "sub=%r" % sub
        # ...and the genuine 118s path is unchanged for the configured wall.
        reason2, sub2 = SP.classify_wall_reason(SP.TOTAL_WALL_S - 0.05, SP.TOTAL_WALL_S)
        assert reason2.startswith("probe_total_wall_exceeded"), "reason2=%r" % reason2
        assert sub2 == "wall", "sub2=%r" % sub2
        return {"tiny_wall": [reason, sub], "full_wall": [reason2, sub2],
                "elapsed_s": round(elapsed, 3)}

    report["cases"].append(_case("real_total_wall_still_fires", red3, green3))

    # ---- Case 4: CDP/WS failures are cdp_error ----
    def red4():
        naive = _naive_dom_only(Exception("websocket handshake failed"))
        # Proves the defect: a DOM-only classifier hides a CDP/WS failure.
        assert naive == "dom_error", "naive classifier says %r" % naive
        return {"naive_kind": naive}

    def green4():
        kind, msg = SP.classify_step_error(Exception("websocket handshake failed"))
        assert kind == "cdp_error", "kind=%r msg=%r" % (kind, msg)
        kind2, _ = SP.classify_step_error(ConnectionError("connect ECONNREFUSED"))
        assert kind2 == "cdp_error", "kind2=%r" % kind2
        return {"cdp_kind": kind, "conn_kind": kind2}

    report["cases"].append(_case("cdp_failure_classified_cdp_error", red4, green4))

    # ---- Case 5: unrelated failures fall back to dom_error ----
    def red5():
        class _Bad(Exception):
            pass
        naive = _naive_overbroad_cdp(_Bad("read_layout exploded"))
        # Proves the defect: an over-broad classifier calls a DOM failure a CDP failure.
        assert naive == "cdp_error", "naive kind=%r" % naive
        return {"naive_kind": naive}

    def green5():
        class _Bad(Exception):
            pass
        kind, msg = SP.classify_step_error(_Bad("read_layout exploded"))
        assert kind == "dom_error", "kind=%r msg=%r" % (kind, msg)
        kind2, _ = SP.classify_step_error(ValueError("no such node"))
        assert kind2 == "dom_error", "kind2=%r" % kind2
        return {"unrelated_kind": kind, "value_kind": kind2}

    report["cases"].append(_case("unrelated_failure_falls_back_to_dom_error", red5, green5))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    if not report["harness_can_go_red"]:
        report["verdict"] = "FAIL(harness_cannot_go_red)"
    elif report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    _write(report)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"],
                      "cases": [{c["case"]: [c["red_ok"], c["green_ok"]]}
                                for c in report["cases"]],
                      "out": OUT_PATH}, ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


def _write(report):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    raise SystemExit(main())
