# -*- coding: utf-8 -*-
"""R16.5 C4 red-first bundle (two-run RED/GREEN).

New file. Proves the C4 judgements are non-trivial BEFORE they are used to report green:
  * D_DOM computation: a wrong expected value must raise AssertionError (RED);
    the positive value must pass (GREEN).
  * missing faces must be null + null_reason (never 0): a counterfactual 0 read must raise.
  * the prior-run gate: a terminal fact whose endedAt < current run start is INACTIVE
    (rememberTerminalFact supersedes it) -> counterfactual 'active' must raise.
  * the dual-source pairing: terminal(truth.db) + idle(frame_delta.log) forms ONE ordered
    sequence for the prepared cases; a missing terminal must NOT pair.
  * live injection discriminability is recorded per case (invalid state vocabulary must not
    create the consumer `evt` mark; valid state must) -- see case.json.selfcheck.inject_echo.

Output: test_reports/r16_5/_harness/redfirst_c4.json
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import c4_prepare_r13_5 as PREP  # noqa: E402

OUT = HERE / "redfirst_c4.json"


def _metric(a, b):
    if a is None or b is None:
        return None, "missing_%s" % ("t_commit" if b is None else "t_ui")
    return round(float(a) - float(b), 1), None


def prior_run_active(ended_ms, run_start_ms):
    """Mirror of terminalFacts.ts: endedMs < knownRun => prior run => NOT active."""
    if ended_ms is None or run_start_ms is None:
        return True
    return ended_ms >= run_start_ms


def run():
    checks = []

    def check(name, mode, fn):
        try:
            fn()
            ok = (mode == "GREEN")
            detail = None if ok else "expected AssertionError in RED, none raised"
        except AssertionError as exc:
            ok = (mode == "RED")
            detail = str(exc)[:200]
        except Exception as exc:  # noqa: BLE001
            ok = False
            detail = "%s:%s" % (type(exc).__name__, str(exc)[:160])
        checks.append({"name": name, "mode": mode, "ok": bool(ok), "detail": detail})

    good = {"t_commit": 1300.0, "t_ui": 1400.0, "t_paint": 1320.0, "t_store_post": 1250.0}
    expected = {"D_DOM_MO": 100.0, "D_DOM_paint": 20.0, "D_commit": 50.0}

    def green_good():
        assert _metric(good["t_ui"], good["t_commit"])[0] == expected["D_DOM_MO"]
        assert _metric(good["t_paint"], good["t_commit"])[0] == expected["D_DOM_paint"]
        assert _metric(good["t_commit"], good["t_store_post"])[0] == expected["D_commit"]

    def red_wrong_expected():
        assert _metric(good["t_ui"], good["t_commit"])[0] == 999.0, "intentional wrong D_DOM"

    def red_missing_commit_not_zero():
        v, why = _metric(1400.0, None)
        fake = 0.0 if v is None else v
        assert fake == 100.0, "fail-open: missing t_commit read as %r" % fake

    def green_missing_null():
        v, why = _metric(1400.0, None)
        assert v is None and "missing_t_commit" in (why or ""), (v, why)

    def red_prior_run_active():
        # recorded 2026-11-14 endedAt vs a run that started "now" -> prior run
        assert prior_run_active(1794588478190.0, 1794588478190.0 + 10_000.0) is True, \
            "intentional wrong: prior-run fact treated as active"

    def green_prior_run_inactive():
        assert prior_run_active(1794588478190.0, 1794588478190.0 + 10_000.0) is False

    def red_pair_missing_terminal():
        seq, paired = PREP.pair_sequence(None, {"t": 1.0})
        assert paired is True, "intentional wrong: missing terminal paired"

    def green_pair_ready():
        payload = PREP.read_json(PREP.REPLAY_DIR / "r13_5_replay_cases.json", {}) or {}
        cases = payload.get("cases") or []
        assert len(cases) >= 9, "prepared cases < 9: %d" % len(cases)
        c = cases[0]
        assert c.get("paired") is True
        seq = c.get("sequence") or []
        assert len(seq) >= 2 and seq[0]["type"] == "session.terminal"
        assert seq[-1].get("status") == "idle" and seq[-1]["src"] == "frame_delta.log"

    def green_idle_parse_real():
        # the real parser must find the idle line for a prepared child kernel id
        payload = PREP.read_json(PREP.REPLAY_DIR / "r13_5_replay_cases.json", {}) or {}
        c = (payload.get("cases") or [{}])[0]
        logp = PREP.RAW_DIR / ("%s.frame_delta.log" % c.get("case"))
        wrote = logp.read_text(encoding="utf-8", errors="replace").splitlines()
        hits = PREP.parse_idle_lines(wrote, c.get("child_kernel"))
        assert hits and hits[0]["status"] == "idle" and hits[0]["line"] > 0

    # ---- live injection discriminability (only when the 9 live cases exist) ----------
    live_cases = sorted((HERE.parent / "arms" / "C4" / "cases").glob("c4_*/case.json"))

    def green_live_negative_injection():
        n = 0
        for f in live_cases:
            c = json.loads(f.read_text(encoding="utf-8"))
            echo = (c.get("selfcheck") or {}).get("inject_echo") or {}
            assert echo.get("neg_invalid_state_created_evt") is False, \
                "%s: invalid state vocabulary created the consumer evt mark" % f.parent.name
            assert echo.get("valid_state_created_evt") is True, \
                "%s: valid state vocabulary did not reach the consumer" % f.parent.name
            n += 1
        assert n >= 9, "expected >=9 live replay cases, got %d" % n

    def red_live_negative_counterfactual():
        c = json.loads(live_cases[0].read_text(encoding="utf-8"))
        echo = (c.get("selfcheck") or {}).get("inject_echo") or {}
        assert echo.get("neg_invalid_state_created_evt") is True, \
            "intentional wrong: invalid state vocabulary was accepted"

    if live_cases:
        check("GREEN_live_negative_injection_rejected", "GREEN", green_live_negative_injection)
        check("RED_live_negative_counterfactual", "RED", red_live_negative_counterfactual)

    check("GREEN_metric_values", "GREEN", green_good)
    check("RED_wrong_expected", "RED", red_wrong_expected)
    check("RED_missing_commit_not_zero", "RED", red_missing_commit_not_zero)
    check("GREEN_missing_null_reason", "GREEN", green_missing_null)
    check("RED_prior_run_active", "RED", red_prior_run_active)
    check("GREEN_prior_run_inactive", "GREEN", green_prior_run_inactive)
    check("RED_pair_missing_terminal", "RED", red_pair_missing_terminal)
    check("GREEN_pair_ready", "GREEN", green_pair_ready)
    check("GREEN_idle_parse_real", "GREEN", green_idle_parse_real)

    red = [c for c in checks if c["mode"] == "RED"]
    green = [c for c in checks if c["mode"] == "GREEN"]
    out = {
        "round": "R16.5", "node": "N4e", "arm": "C4", "generated_at":
            time.strftime("%Y-%m-%dT%H:%M:%S"),
        "red": len(red), "green": len(green),
        "red_ok": all(c["ok"] for c in red), "green_ok": all(c["ok"] for c in green),
        "all_ok": all(c["ok"] for c in checks),
        "checks": checks,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    r = run()
    print(json.dumps({k: r[k] for k in ("red", "green", "red_ok", "green_ok", "all_ok")},
                     ensure_ascii=False, indent=1))
    raise SystemExit(0 if r["all_ok"] else 1)
