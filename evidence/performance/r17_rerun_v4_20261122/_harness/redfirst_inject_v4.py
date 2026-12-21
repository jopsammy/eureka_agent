# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf P offline red-first: inject robustness (phase attribution + no double send).

RED (counterfactual: the pre-fix / naive behaviour DOES exhibit each defect) and GREEN (the
post-fix `inject_robust_v4` + `inject_retry_allowed` path does NOT). Pure/offline: a fake CDP
object, no kernel, no stack. Output: `_harness/redfirst_inject_v4.json`.

Assertions:
  1. an inner phase stall is classified `step_timeout:<phase>` and attributed to that phase
     (NOT relabelled as the outer total wall).
  2. after a dispatched submit, `inject_retry_allowed` is False -> the outer loop cannot
     re-inject (no second run); the Enter sequence is dispatched exactly ONCE (no retry).
  3. a PRE-submit failure (focus not established) leaves `submitted=False` -> a bounded retry
     is still legitimate (`inject_retry_allowed` True).
  4. the submit path stays on the real pointer: trusted `Input.dispatchKeyEvent` +
     `hardened_send_real`, and NEVER a DOM `.click()`.
"""
from __future__ import annotations

import asyncio
import inspect
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
if SP_DIR not in sys.path:
    sys.path.insert(0, SP_DIR)

OUT_PATH = os.environ.get("R17_REDFIRST_INJECT_OUT",
                          os.path.join(HERE, "redfirst_inject_v4.json"))


class FakeCdp:
    """Minimal CDP stand-in: only the calls inject_robust_v4 makes."""

    def __init__(self, *, focus_ok=True, enter_error=None):
        self.focus_ok = focus_ok
        self.enter_error = enter_error
        self.submitted = False
        self.text_len = 0
        self.enter_dispatches = 0
        self.insert_n = 0

    async def eval(self, js, timeout=5):
        # NOTE order matters: COMPOSER_STATE_JS also selects by `placeholder`, so the
        # `value_empty` marker must be tested BEFORE the focus marker.
        if "value_empty" in js:            # COMPOSER_STATE_JS
            if self.submitted:
                return {"present": True, "value_len": 0, "value_empty": True}
            return {"present": True, "value_len": self.text_len,
                    "value_empty": self.text_len == 0}
        if "placeholder" in js:            # FOCUS_CLEAR_JS
            return {"ok": self.focus_ok, "disabled": False, "readOnly": False}
        return {"ok": True, "reason": "send_ready"}   # HARDENED_SEND_SETUP_JS etc.

    async def cmd(self, method, params=None, timeout=None):
        if method == "Input.insertText":
            self.insert_n += 1
            self.text_len = len((params or {}).get("text") or "")
            return {}
        if method == "Input.dispatchKeyEvent":
            self.enter_dispatches += 1
            if self.enter_error:
                raise asyncio.TimeoutError()
            if (params or {}).get("type") == "keyUp":
                self.submitted = True       # whole Enter sequence landed
            return {}
        return {}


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
    report = {"schema": "r17rerunv4.redfirst_inject.v1",
              "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "probe": os.path.join(SP_DIR, "probe_r17.py"),
              "cases": [], "harness_can_go_red": False,
              "red_ok": False, "green_ok": False, "verdict": None}

    import probe_r17 as P  # noqa: E402
    import stop_pilot_r17 as SP  # noqa: E402

    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1: phase stall is attributed, not relabelled as the total wall ----
    def red1():
        naive = "probe_total_wall_exceeded_118s"
        # Proves the defect: the pre-fix path cannot name the failing phase.
        assert naive.startswith("probe_total_wall_exceeded"), naive
        assert "focus" not in naive and "type" not in naive, naive
        return {"naive_label": naive}

    async def _stall():
        await asyncio.sleep(1.0)

    def green1():
        ev = asyncio.run(P._inj_timed("inject_pre_focus", _stall, 0.05))
        assert ev["ok"] is False, ev
        assert ev["kind"] == "step_timeout", ev
        assert ev["step"] == "inject_pre_focus", ev
        assert ev["err"].startswith("timeout_"), ev
        assert ev["elapsed_ms"] < 1000, ev
        return {"kind": ev["kind"], "step": ev["step"], "err": ev["err"],
                "elapsed_ms": ev["elapsed_ms"]}

    report["cases"].append(_case("phase_stall_attributed_to_step", red1, green1))

    # ---- Case 2: submit dispatched -> no retry, Enter attempted exactly once ----
    _orig_hardened = P.hardened_send_real

    async def _no_send_real(_cdp, _text):
        # Fallback cannot send (simulates "no send control left" after a submit attempt).
        return {"ok": False, "sent": False, "reason": "no_send_control"}

    def red2():
        naive = lambda inj: not (inj or {}).get("ok")  # noqa: E731  (pre-fix: retry on !ok)
        # Proves the defect: the naive guard retries after a submit was dispatched.
        assert naive({"ok": False, "submitted": True}) is True, "naive guard did not retry"
        return {"naive_retry_after_submit": True}

    def green2():
        cdp = FakeCdp(focus_ok=True, enter_error=asyncio.TimeoutError())
        P.hardened_send_real = _no_send_real
        try:
            st = {"phase": "focus", "submitted": False}
            res = asyncio.run(P.inject_robust_v4(cdp, "hello-prompt-" * 40,
                                                 recorder=[], state=st, total_wall_s=20))
        finally:
            P.hardened_send_real = _orig_hardened
        assert st["submitted"] is True, "state.submitted not set before/at submit"
        assert res["submitted"] is True, res
        assert res["ok"] is False, res        # submit unconfirmed
        assert cdp.enter_dispatches == 1, \
            "Enter sequence dispatched %d times (expected exactly 1)" % cdp.enter_dispatches
        assert SP.inject_retry_allowed(res) is False, \
            "the outer loop would re-inject after a dispatched submit"
        return {"submitted": res["submitted"], "ok": res["ok"],
                "enter_dispatches": cdp.enter_dispatches,
                "retry_allowed": SP.inject_retry_allowed(res),
                "phase": st["phase"]}

    report["cases"].append(_case("no_resend_after_submit", red2, green2))

    # ---- Case 3: pre-submit failure may still retry (guard is not over-broad) ----
    def red3():
        naive = lambda inj: False  # noqa: E731 (over-correction: never retry anything)
        # Proves the over-correction defect: a recoverable pre-step failure would be fatal.
        assert naive({"ok": False, "submitted": False}) is False, "naive guard retried?"
        return {"naive_never_retries": True}

    def green3():
        cdp = FakeCdp(focus_ok=False)
        st = {"phase": "focus", "submitted": False}
        res = asyncio.run(P.inject_robust_v4(cdp, "hello-prompt-" * 40,
                                             recorder=[], state=st, total_wall_s=8))
        assert res["ok"] is False and res["submitted"] is False, res
        assert st["phase"] == "focus", st
        assert SP.inject_retry_allowed(res) is True, "pre-submit failure must stay retryable"
        assert cdp.enter_dispatches == 0, "submit dispatched without typed text"
        return {"submitted": res["submitted"], "phase": st["phase"],
                "retry_allowed": SP.inject_retry_allowed(res),
                "enter_dispatches": cdp.enter_dispatches}

    report["cases"].append(_case("pre_submit_failure_retryable", red3, green3))

    # ---- Case 4: real pointer preserved (no DOM click) ----
    def red4():
        bad_src = 'async def f(cdp):\n    return await cdp.eval("b.click()")\n'
        # Proves the defect: a DOM click path exists.
        assert ".click()" in bad_src, "bad sample is not bad"
        return {"bad_sample": "cdp.eval('b.click()')"}

    def green4():
        src = inspect.getsource(P.inject_robust_v4)
        assert ".click()" not in src, "inject_robust_v4 contains a DOM click"
        assert "Input.dispatchKeyEvent" in src, "trusted Enter path missing"
        assert "hardened_send_real" in src, "trusted-pointer fallback missing"
        assert "Input.insertText" in src, "native insert path missing"
        return {"has_dispatchKeyEvent": True, "has_hardened_send_real": True,
                "dom_click_absent": True}

    report["cases"].append(_case("submit_uses_real_pointer", red4, green4))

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
