# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf P -- measure the REAL inject_robust step latencies (dev-70, CDP).

Purpose: calibrate the phased-injection timeouts. This is an INSTRUMENT measurement, not an
MDLT case verdict: it never submits a prompt (no run is created).

Measured per sample (default N=12, >=10 required):
  * focus        : Runtime.evaluate(FOCUS_CLEAR_JS) wall      (recoverable pre-step)
  * insertText   : Input.insertText round-trip               (recoverable pre-step)
  * readback     : Runtime.evaluate(COMPOSER_STATE_JS)       (recoverable pre-step)
  * enter        : Input.dispatchKeyEvent x3 on an EMPTY composer (submit-path transport).
                   An empty composer must not submit; a kernel session delta is checked
                   BEFORE/AFTER and any increase aborts the measurement (anomaly).

Output: `_harness/measure_inject_timings.json` (p50/p95/max + calibration N = worst x 3).

CLI: python measure_inject_timings.py [--n 12] [--cdp-port 9403]
Exit 0 iff the measurement completed (not a product verdict).
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
ROOT = r"D:\eureka_agent"
OUT_PATH = os.environ.get("R17_INJECT_TIMING_OUT",
                          os.path.join(HERE, "measure_inject_timings.json"))
# Keep the CDP page cache inside this leaf's write surface (never another leaf's file).
os.environ.setdefault(
    "R17_CDP_CACHE",
    os.path.join(os.path.dirname(os.path.dirname(HERE)), "runs", "LEAF_P_BOOT",
                 "cdp_page_cache.json"))

PROBE_TEXT = "R17-INJ-TIMING-PROBE-" + ("x" * 2200)  # ~ prompt-sized insert


def _dist(vals):
    xs = sorted(float(v) for v in vals if v is not None)
    if not xs:
        return {"n": 0, "p50": None, "p95": None, "max": None, "min": None}

    def pct(p):
        if len(xs) == 1:
            return xs[0]
        k = (len(xs) - 1) * p
        lo = int(k)
        hi = min(lo + 1, len(xs) - 1)
        return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)

    return {"n": len(xs), "p50": round(pct(0.50), 1), "p95": round(pct(0.95), 1),
            "max": round(xs[-1], 1), "min": round(xs[0], 1)}


async def _timed(coro_factory, timeout):
    t0 = time.monotonic()
    try:
        res = await asyncio.wait_for(coro_factory(), timeout=timeout)
        return round((time.monotonic() - t0) * 1000, 1), res, None
    except asyncio.TimeoutError:
        return round((time.monotonic() - t0) * 1000, 1), None, "timeout_%ss" % timeout
    except Exception as exc:  # noqa: BLE001
        return (round((time.monotonic() - t0) * 1000, 1), None,
                "%s:%s" % (type(exc).__name__, str(exc)[:140]))


async def _kernel_session_count(L):
    try:
        rows = await asyncio.to_thread(L.kernel_sessions, 400)
        return len(rows or [])
    except Exception:  # noqa: BLE001
        return None


async def measure(n, cdp_port, deadline_s=180.0):
    os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
    os.environ.setdefault("no_proxy", "127.0.0.1,localhost")
    sys.path.insert(0, SP_DIR)
    import f02deep_common_r17 as L  # noqa: E402
    import rp_v3 as rp  # noqa: E402

    rep = {"schema": "r17rerunv4.inject_timing.v1",
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "cdp_port": cdp_port,
           "n": n, "samples": [], "dists": {}, "calibration": {},
           "notes": [], "ok": False, "abort": None}

    seed = await asyncio.to_thread(rp.cache_page_from_json, cdp_port, "#/agents")
    rep["cache_seed"] = {"ok": seed.get("ok"), "reason": seed.get("reason"),
                         "url": str(seed.get("url") or "")[:120]}
    if not seed.get("ok"):
        rep["abort"] = "cache_seed_failed"
        return rep

    t_start = time.monotonic()
    async with rp.open_cdp() as cdp:
        ui0 = await L.snap(cdp) or {}
        rep["composer_present"] = bool(ui0.get("textareaPresent"))
        if not rep["composer_present"]:
            rep["abort"] = "composer_absent"
            return rep

        k_before_all = await _kernel_session_count(L)
        rep["kernel_sessions_before"] = k_before_all

        for i in range(n):
            if time.monotonic() - t_start > deadline_s:
                rep["abort"] = "deadline"
                break
            s = {"i": i + 1}
            ms, res, err = await _timed(
                lambda: cdp.eval(L.FOCUS_CLEAR_JS, timeout=6), 7)
            s["focus_ms"] = ms
            s["focus_ok"] = bool((res or {}).get("ok")) and err is None
            s["focus_err"] = err
            if not s["focus_ok"]:
                rep["samples"].append(s)
                continue
            ms, res, err = await _timed(
                lambda: cdp.cmd("Input.insertText", {"text": PROBE_TEXT}, timeout=6), 7)
            s["insert_ms"] = ms
            s["insert_err"] = err
            ms, res, err = await _timed(
                lambda: cdp.eval(L.C.COMPOSER_STATE_JS, timeout=6), 7)
            s["readback_ms"] = ms
            s["readback_len"] = (res or {}).get("value_len")
            s["readback_err"] = err
            s["readback_ok"] = (err is None
                                and s["readback_len"] is not None
                                and s["readback_len"] >= int(len(PROBE_TEXT) * 0.98))
            # clear for the next sample
            await _timed(lambda: cdp.eval(L.FOCUS_CLEAR_JS, timeout=6), 7)

            # Enter transport on an EMPTY composer (must not submit).
            ms, res, err = await _timed(lambda: cdp.eval(L.C.COMPOSER_STATE_JS, timeout=6), 7)
            s["pre_enter_len"] = (res or {}).get("value_len")
            enter_calls = []
            t_enter0 = time.monotonic()
            for kind, extra in (
                ("rawKeyDown", {"text": "\r", "unmodifiedText": "\r"}),
                ("char", {"text": "\r", "unmodifiedText": "\r"}),
                ("keyUp", {}),
            ):
                params = {"type": kind, "key": "Enter", "code": "Enter",
                          "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
                params.update(extra)
                _ms, _r, _e = await _timed(
                    lambda p=params: cdp.cmd("Input.dispatchKeyEvent", p, timeout=6), 7)
                enter_calls.append({"type": kind, "ms": _ms, "err": _e})
            s["enter_ms"] = round((time.monotonic() - t_enter0) * 1000, 1)
            s["enter_calls"] = enter_calls
            rep["samples"].append(s)
            # safety: empty-composer Enter must not create a session
            await asyncio.sleep(0.6)
            k_now = await _kernel_session_count(L)
            rep["kernel_sessions_after_enter"] = k_now
            if (k_before_all is not None and k_now is not None
                    and k_now > k_before_all):
                rep["abort"] = "unexpected_session_created_by_empty_enter"
                rep["kernel_delta"] = k_now - k_before_all
                break

        # leave the composer clean
        await _timed(lambda: cdp.eval(L.FOCUS_CLEAR_JS, timeout=6), 7)
        ui1 = await L.snap(cdp) or {}
        rep["composer_present_after"] = bool(ui1.get("textareaPresent"))

    ok_samples = [s for s in rep["samples"] if s.get("focus_ok")]
    rep["dists"] = {
        "focus": _dist([s.get("focus_ms") for s in ok_samples]),
        "insertText": _dist([s.get("insert_ms") for s in ok_samples]),
        "readback": _dist([s.get("readback_ms") for s in ok_samples]),
        "enter": _dist([s.get("enter_ms") for s in ok_samples]),
    }
    # Calibration: N = measured worst-case (max) x safety factor 3, floored (s).
    cal = {}
    for k, floor in (("focus", 2.0), ("insertText", 2.0), ("readback", 2.0), ("enter", 3.0)):
        mx = rep["dists"][k]["max"]
        if mx is None:
            cal[k] = {"calibrated_s": None, "reason": "no_samples"}
            continue
        val = round(max(mx / 1000.0 * 3.0, floor), 1)
        cal[k] = {"measured_max_ms": mx, "safety_factor": 3.0, "floor_s": floor,
                  "calibrated_s": val}
    pre_sum = sum((cal[k]["calibrated_s"] or 0.0) for k in ("focus", "insertText", "readback"))
    cal["pre_phase_total_s"] = round(pre_sum, 1)
    cal["submit_reserve_s"] = max(cal["enter"]["calibrated_s"] or 0.0, 6.0)
    cal["total_wall_s"] = round(cal["pre_phase_total_s"] + cal["submit_reserve_s"] + 4.0, 1)
    rep["calibration"] = cal
    rep["ok"] = (len(ok_samples) >= 10 and rep["abort"] is None)
    if len(ok_samples) < 10:
        rep["abort"] = rep["abort"] or "insufficient_samples(%d)" % len(ok_samples)
    return rep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--cdp-port", type=int, default=9403)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    rep = asyncio.run(measure(a.n, a.cdp_port))
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": rep.get("ok"), "abort": rep.get("abort"),
                      "n_ok": sum(1 for s in rep.get("samples") or [] if s.get("focus_ok")),
                      "dists": rep.get("dists"),
                      "calibration": rep.get("calibration"),
                      "out": OUT_PATH}, ensure_ascii=True))
    return 0 if rep.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
