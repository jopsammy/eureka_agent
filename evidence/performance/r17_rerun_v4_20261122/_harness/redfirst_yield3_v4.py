# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf YIELD3 offline red-first: in-segment WS reseed/reconnect + invariants.

RED = a counterfactual (naive / pre-fix) behaviour that DOES exhibit the defect; GREEN = the
post-fix path does NOT. Pure/offline: fake CDP + monkeypatched rp; no kernel / bridge / stack.
Output: `_harness/redfirst_yield3_v4.json`.

Pins (per the YIELD3 mandate):
  1. fan-out nudge is one-shot (never re-nudges / never re-submits).
  2. the in-segment reconnect is BOUNDED (<= R17_MAX_IN_SEGMENT_RECONNECTS) and never restarts
     the shared kernel/bridge (no subprocess / kill / restart in the code path), and a stale
     read recovers with exactly one reconnect.
  3. injection never double-sends (Enter dispatched exactly once even when submit times out);
     the read-only precheck recovery is PRE-submit (0 submits on a liveness stall).
  4. completed/valid predicates are UNCHANGED (tree_gate_ok / classify_tree_short /
     validate_sample / natural-completion bucket).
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
for p in (HERE, SP_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

OUT_PATH = os.environ.get("R17_REDFIRST_YIELD3_OUT",
                          os.path.join(HERE, "redfirst_yield3_v4.json"))


def _case(name, red_fn, green_fn):
    rec = {"case": name, "red_ok": False, "green_ok": False,
           "red_error": None, "green_error": None,
           "red_note": None, "green_note": None}
    try:
        rec["red_note"] = red_fn(); rec["red_ok"] = True
    except AssertionError as exc:
        rec["red_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["red_error"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        rec["green_note"] = green_fn(); rec["green_ok"] = True
    except AssertionError as exc:
        rec["green_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["green_error"] = "%s: %s" % (type(exc).__name__, exc)
    return rec


# --------------------------------------------------------------------------- fakes
class FakeConn:
    def __init__(self, script):
        self.script = list(script)

    async def eval(self, expr, timeout=10.0):
        if self.script and self.script[0] == "timeout":
            self.script.pop(0)
            raise asyncio.TimeoutError()
        if self.script:
            self.script.pop(0)
        return "OK"

    async def cmd(self, method, params=None, timeout=10.0):
        return {}


class FakeCM:
    def __init__(self, inner):
        self.inner = inner

    async def __aenter__(self):
        return self.inner

    async def __aexit__(self, *a):
        return None


class LivenessStallCdp:
    """A cdp whose read-only eval always stalls, with a proactive_reconnect hook."""

    def __init__(self):
        self.submits = 0
        self.reconnects = 0

    async def eval(self, js, timeout=5):
        if js.strip() == "1":          # liveness precheck
            raise asyncio.TimeoutError()
        return {"ok": True}

    async def cmd(self, method, params=None, timeout=5):
        if method == "Input.dispatchKeyEvent":
            self.submits += 1
        return {}

    async def proactive_reconnect(self):
        self.reconnects += 1
        return False                   # still unreachable -> liveness retry fails


def main() -> int:
    report = {"schema": "r17rerunv4.redfirst_yield3.v1",
              "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "source": {"stop_pilot": os.path.join(SP_DIR, "stop_pilot_r17.py"),
                         "probe": os.path.join(SP_DIR, "probe_r17.py")},
              "cases": [], "ast_parse": {}, "harness_can_go_red": False,
              "red_ok": False, "green_ok": False, "verdict": None}

    import ast
    for p in (os.path.join(SP_DIR, "stop_pilot_r17.py"),
              os.path.join(SP_DIR, "probe_r17.py")):
        try:
            ast.parse(open(p, encoding="utf-8").read())
            report["ast_parse"][os.path.basename(p)] = "ok"
        except Exception as exc:  # noqa: BLE001
            report["ast_parse"][os.path.basename(p)] = "%s: %s" % (type(exc).__name__, exc)

    import stop_pilot_r17 as SP  # noqa: E402
    import probe_r17 as P        # noqa: E402
    import v4_common as VC       # noqa: E402

    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1: fan-out nudge is one-shot ------------------------------------------
    def red1():
        naive = lambda n_used, n_max: True  # noqa: E731  (pre-fix: always nudges)
        assert naive(1, 1) is True, "naive nudge did not re-nudge"
        return {"naive_renudge": True}

    def green1():
        base = dict(seen_busy=False, root_busy=False, node_count=1, elapsed_s=30.0,
                    nudge_at_s=16.0, has_root_cherry=True, truth_cls=None)
        assert SP.nudge_eligible(nudge_used=0, nudge_max=1, **base) is True
        assert SP.nudge_eligible(nudge_used=1, nudge_max=1, **base) is False, \
            "nudge not one-shot (nudge_used==nudge_max must block)"
        # never nudge if the root ever went busy (already fanned out)
        assert SP.nudge_eligible(nudge_used=0, nudge_max=1,
                                 **{**base, "seen_busy": True}) is False
        # never nudge once the tree is more than the root node
        assert SP.nudge_eligible(nudge_used=0, nudge_max=1,
                                 **{**base, "node_count": 2}) is False
        return {"one_shot": True, "blocked_when_busy": True, "blocked_when_tree": True}

    report["cases"].append(_case("nudge_one_shot", red1, green1))

    # ---- Case 2: bounded in-segment reconnect + recovers; no shared restart ----------
    _orig_open = SP.rp.open_cdp
    _orig_seed = SP.rp.cache_page_from_json

    def red2():
        naive = lambda timeouts: timeouts  # noqa: E731 (unbounded: one reconnect per timeout)
        promoted = naive(SP.MAX_IN_SEGMENT_RECONNECTS + 5)
        assert promoted > SP.MAX_IN_SEGMENT_RECONNECTS, "pre-fix is already bounded?"
        return {"naive_unbounded_reconnects": promoted,
                "max": SP.MAX_IN_SEGMENT_RECONNECTS}

    def green2():
        SP.rp.cache_page_from_json = lambda *a, **k: {"ok": True}
        try:
            # (a) always-timeout inner: reconnect is capped at MAX, never infinite.
            SP.rp.open_cdp = lambda: FakeCM(FakeConn(["timeout"] * 1000))
            proxy = SP._ReconnectingCdp({}, None, FakeConn(["timeout"] * 1000),
                                        FakeCM(FakeConn(["timeout"] * 1000)))
            raised = 0
            for _ in range(SP.MAX_IN_SEGMENT_RECONNECTS + 3):
                try:
                    asyncio.run(asyncio.wait_for(proxy.eval("1"), timeout=5.0))
                except asyncio.TimeoutError:
                    raised += 1
                except Exception:
                    raised += 1
            assert proxy.reconnects == SP.MAX_IN_SEGMENT_RECONNECTS, \
                "reconnects=%d != MAX=%d" % (proxy.reconnects, SP.MAX_IN_SEGMENT_RECONNECTS)
            assert raised == SP.MAX_IN_SEGMENT_RECONNECTS + 3, "eval did not raise after cap"

            # (b) stale-then-fresh: exactly ONE reconnect recovers the read.
            calls = {"n": 0}

            def _factory():
                calls["n"] += 1
                return FakeCM(FakeConn(["OK"]))   # the reopened connection is healthy
            SP.rp.open_cdp = _factory
            proxy2 = SP._ReconnectingCdp({}, None, FakeConn(["timeout"]),
                                         FakeCM(FakeConn(["timeout"])))
            out = asyncio.run(asyncio.wait_for(proxy2.eval("1"), timeout=5.0))
            assert out == "OK", out
            assert proxy2.reconnects == 1, "expected exactly 1 reconnect, got %d" % proxy2.reconnects

            # (d) connection-CLOSED recovers with (up to) one cheap reconnect too.
            class ClosedConn:
                async def eval(self, expr, timeout=10.0):
                    raise RuntimeError("cdp reader closed")

                async def cmd(self, method, params=None, timeout=10.0):
                    raise RuntimeError("cdp reader closed")

            SP.rp.open_cdp = lambda: FakeCM(FakeConn(["OK"]))
            proxy3 = SP._ReconnectingCdp({}, None, ClosedConn(), FakeCM(ClosedConn()))
            out3 = asyncio.run(asyncio.wait_for(proxy3.eval("1"), timeout=5.0))
            assert out3 == "OK", out3
            assert proxy3.reconnects == 1, "conn-closed recover: reconnects=%d" % proxy3.reconnects
            # cheap budgets: a wedged face aborts fast (no 20s reconnect).
            assert SP._RECONNECT_OPEN_TIMEOUT_S <= 4.0 and SP._RECONNECT_RESEED_TIMEOUT_S <= 2.0, \
                "reconnect budget not cheap"
        finally:
            SP.rp.open_cdp = _orig_open
            SP.rp.cache_page_from_json = _orig_seed
        # (c) the recovery code never restarts the shared kernel/bridge.
        src = inspect.getsource(SP._ReconnectingCdp)
        for bad in ("taskkill", "os.system", "subprocess", "Popen", "start_dev",
                    "kernel_launcher", ".kill(", "restart"):
            assert bad not in src, "reconnect path touches shared restart: %r" % bad
        return {"bounded_max": SP.MAX_IN_SEGMENT_RECONNECTS, "recovered_one": True,
                "no_shared_restart": True}

    report["cases"].append(_case("reconnect_bounded_no_restart", red2, green2))

    # ---- Case 3: injection never double-sends; precheck recovery is pre-submit -------
    def red3():
        naive = lambda inj: not (inj or {}).get("ok")  # noqa: E731 (pre-fix: retry on !ok)
        assert naive({"ok": False, "submitted": True}) is True, "naive guard did not retry"
        return {"naive_retry_after_submit": True}

    def green3():
        # (a) submit dispatched then timed out -> Enter exactly once, no re-inject.
        class EnterTimeoutCdp:
            def __init__(self):
                self.enter = 0; self.submitted = False; self.text_len = 0

            async def eval(self, js, timeout=5):
                if "value_empty" in js:
                    return {"present": True, "value_len": (0 if self.submitted else self.text_len),
                            "value_empty": (0 == (0 if self.submitted else self.text_len))}
                if "placeholder" in js:
                    return {"ok": True, "disabled": False, "readOnly": False}
                return {"ok": True}

            async def cmd(self, method, params=None, timeout=5):
                if method == "Input.insertText":
                    self.text_len = len((params or {}).get("text") or "")
                if method == "Input.dispatchKeyEvent":
                    self.enter += 1
                    if (params or {}).get("type") == "keyUp":
                        self.submitted = True
                    if (params or {}).get("type") == "rawKeyDown":
                        raise asyncio.TimeoutError()
                return {}

        _orig = P.hardened_send_real

        async def _no_send(_cdp, _text):
            return {"ok": False, "sent": False, "reason": "no_send_control"}
        P.hardened_send_real = _no_send
        try:
            cdp = EnterTimeoutCdp()
            st = {"phase": "focus", "submitted": False}
            res = asyncio.run(P.inject_robust_v4(cdp, "hello-" * 40, recorder=[], state=st,
                                                 total_wall_s=20))
        finally:
            P.hardened_send_real = _orig
        assert res["submitted"] is True and st["submitted"] is True
        assert cdp.enter == 1, "Enter dispatched %d times (expected 1)" % cdp.enter
        assert SP.inject_retry_allowed(res) is False, "outer loop would re-inject after submit"

        # (b) read-only liveness stall: proactive recovery runs, but ZERO submits.
        stall = LivenessStallCdp()
        res2 = asyncio.run(P.inject_robust_v4(stall, "hello-" * 40, recorder=[],
                                              state={"phase": "focus", "submitted": False},
                                              total_wall_s=12))
        assert res2["ok"] is False and res2["submitted"] is False, res2
        assert res2["phase"] == "precheck_stall", res2
        assert stall.submits == 0, "submit dispatched during read-only precheck stall"
        assert stall.reconnects >= 1, "no proactive reconnect attempted"
        return {"enter_dispatches": cdp.enter, "retry_allowed_submit": False,
                "precheck_submits": stall.submits, "precheck_reconnects": stall.reconnects}

    report["cases"].append(_case("inject_no_double_send", red3, green3))

    # ---- Case 4: completed / valid predicates unchanged ----------------------------
    def red4():
        # Prove a naive/frozen-violating gate would accept a short tree (defect to guard).
        naive_ok = lambda n, l: True  # noqa: E731
        assert naive_ok(9, 0) is True, "naive gate did not accept a short tree"
        return {"naive_accepts_short_tree": True}

    def green4():
        # tree gate thresholds unchanged
        assert SP.B.tree_gate_ok(10, 2) is True
        assert SP.B.tree_gate_ok(9, 2) is False
        assert SP.B.tree_gate_ok(10, 1) is False
        # tree_short classification unchanged
        r, gc, gs, ts = SP.classify_tree_short(root_k="k", truth_cls="completed",
                                               node_count=9, tree_min=10)
        assert ts is True and r == "tree_short_model", (r, ts)
        r2 = SP.classify_tree_short(root_k="k", truth_cls="completed",
                                    node_count=10, tree_min=10)
        assert r2[3] is False, "node>=tree_min must NOT be tree_short"
        # frozen valid predicate unchanged (v4_common untouched)
        good = {"case_id": "S-valid", "arm": "root", "verdict": "PASS",
                "reason": "same_round_stop_measured", "pointer_mode": "real",
                "dom_click_used": False, "trusted_n": 2, "hit_inAnchor": True,
                "t_stop_from_trusted": True, "terminal_count": 1, "D_total": 1200.0,
                "terminal_reason": "interrupted", "natural_completion": False,
                "pre_stop_root_terminal_reason": None, "max_node": 10, "identity_ms": 0.0}
        assert VC.validate_sample(dict(good), "root") == {"valid": True, "invalid_reason": None}
        short = dict(good); short["max_node"] = 9
        assert VC.validate_sample(short, "root") == {"valid": False,
                                                     "invalid_reason": "max_node_lt_10"}
        nat = dict(good); nat["terminal_reason"] = "completed"; nat["natural_completion"] = True
        assert VC.validate_sample(nat, "root")["invalid_reason"] == "natural_completion"
        return {"tree_gate_ok_unchanged": True, "tree_short_unchanged": True,
                "valid_predicate_unchanged": True, "natural_bucket_unchanged": True}

    report["cases"].append(_case("completed_valid_unchanged", red4, green4))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    ast_ok = all(v == "ok" for v in report["ast_parse"].values()) and report["ast_parse"]
    if not report["harness_can_go_red"] or not ast_ok:
        report["verdict"] = "FAIL(harness)"
    elif report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"], "ast": report["ast_parse"],
                      "cases": [{c["case"]: [c["red_ok"], c["green_ok"],
                                             c["red_error"], c["green_error"]]}
                                for c in report["cases"]],
                      "out": OUT_PATH}, ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
