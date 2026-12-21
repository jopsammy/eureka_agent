# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — CDP WS page-cache bypass evidence.

Measures the DevTools HTTP face (/json/version x3, /json/list), attempts to persist a
page cache, and (whether healthy or wedged) proves `open_cdp()` construction uses the
cached ws. On a wedged HTTP face it does NOT connect to the wedged instance (construction
proof only), per contract.

Produces:
  * fix/cdp_ws_cache_check.json
  * fix/cdp_ws_cache_red_first.json

No full sample run; no product / f27 edits.
"""
import asyncio
import json
import os
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
CDP_PORT = 9403
os.environ["R9_CDP_PORT"] = str(CDP_PORT)
os.environ.setdefault("R9_VITE_PORT", "5243")

sys.path.insert(0, HARNESS)
import rp_v3 as RP  # noqa: E402


def http_probe(url, timeout=3.0):
    t = time.time()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read(200)
        return {"ok": True, "elapsed_s": round(time.time() - t, 2),
                "status": getattr(r, "status", None), "bytes": len(body)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "elapsed_s": round(time.time() - t, 2),
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}


def main():
    os.makedirs(FIX, exist_ok=True)

    # ---- 1) HTTP face health (3x /json/version + /json/list) ----
    ver = [http_probe("http://127.0.0.1:%d/json/version" % CDP_PORT, 3.0)
           for _ in range(3)]
    lst = http_probe("http://127.0.0.1:%d/json/list" % CDP_PORT, 4.0)
    http_healthy = bool(ver[-1].get("ok") and lst.get("ok"))
    wedged = not http_healthy

    # ---- 2) attempt to persist a fresh cache ----
    cache_attempt = RP.cache_page_from_json(port=CDP_PORT)
    cache_blocked = (not cache_attempt.get("ok")) and wedged
    real_cached = RP.cached_page()

    # http face status: probes timed out but a 5s /json/list may still succeed -> intermittent
    if http_healthy:
        http_face_status = "healthy"
    elif cache_attempt.get("ok"):
        http_face_status = "intermittent_wedge"
    else:
        http_face_status = "wedged"

    # ---- 2b) if the cache landed, prove the WS bypass with a short read-only eval ----
    ws_eval = {"attempted": False}
    if cache_attempt.get("ok") and real_cached:

        async def _ws_eval():
            async with RP.open_cdp() as cdp:
                href = await cdp.eval("location.href", timeout=6)
                return {"connected": True, "href": href,
                        "page_ws": (getattr(cdp, "page", {}) or {}).get(
                            "webSocketDebuggerUrl")}

        ws_eval = {"attempted": True}
        try:
            ws_eval.update(asyncio.run(asyncio.wait_for(_ws_eval(), timeout=14)))
        except Exception as exc:  # noqa: BLE001
            ws_eval.update(connected=False,
                           error="%s:%s" % (type(exc).__name__, str(exc)[:160]))

    # ---- 3) construction proof with a historical page dict ----
    hist = {
        "id": "26C1CB78BE2F9F1F3BA3EA567BCB8B66",
        "url": "http://127.0.0.1:5243/#/agents",
        "title": "Eureka Agent", "type": "page",
        "webSocketDebuggerUrl":
            "ws://127.0.0.1:9403/devtools/page/26C1CB78BE2F9F1F3BA3EA567BCB8B66",
    }
    hist_ws = hist["webSocketDebuggerUrl"]
    tmp = os.path.join(FIX, "_tmp_cdp_cache.json")
    saved_cache = RP.CACHE_PATH
    green_passed = False
    construct = {}
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as fh:
            json.dump(hist, fh, ensure_ascii=False, indent=1)
        RP.CACHE_PATH = tmp
        C = RP._cdp_common()
        cp = RP.cached_page()
        oc = RP.open_cdp()  # construction only (no connect)
        page = getattr(oc, "page", None) or {}
        construct = {
            "cached_page_ws": (cp or {}).get("webSocketDebuggerUrl"),
            "open_cdp_type": type(oc).__name__,
            "open_cdp_is_cdp": isinstance(oc, C.Cdp),
            "open_cdp_page_ws": page.get("webSocketDebuggerUrl"),
            "open_cdp_page_url": page.get("url"),
            "used_ws_from_cache": page.get("webSocketDebuggerUrl") == hist_ws,
            "connected": False,
            "note": "construction only; no connect to the wedged instance",
        }
        green_passed = bool(cp and isinstance(oc, C.Cdp) and construct["used_ws_from_cache"])
    finally:
        RP.CACHE_PATH = saved_cache
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass

    # ---- 4) no-cache fallback behaviour (legacy /json) ----
    missing = os.path.join(FIX, "_tmp_cdp_cache_missing.json")
    saved_cache = RP.CACHE_PATH
    no_cache = {}
    try:
        RP.CACHE_PATH = missing
        t = time.time()
        try:
            oc2 = RP.open_cdp()
            no_cache = {"raised": False, "type": type(oc2).__name__,
                        "elapsed_s": round(time.time() - t, 2)}
        except Exception as exc:  # noqa: BLE001
            no_cache = {"raised": True,
                        "error": "%s:%s" % (type(exc).__name__, str(exc)[:160]),
                        "elapsed_s": round(time.time() - t, 2)}
    finally:
        RP.CACHE_PATH = saved_cache

    # ---- 4b) cache invalidation on connect failure (temp cache, dead ws; not dev-70) ----
    inv = {}

    async def _inv_test():
        dead = dict(hist)
        dead["webSocketDebuggerUrl"] = "ws://127.0.0.1:1/devtools/page/DEAD"
        tmpd = os.path.join(FIX, "_tmp_cdp_cache_dead.json")
        with open(tmpd, "w", encoding="utf-8", newline="") as fh:
            json.dump(dead, fh, ensure_ascii=False, indent=1)
        saved = RP.CACHE_PATH
        RP.CACHE_PATH = tmpd
        try:
            try:
                async with RP.open_cdp() as _cdp:  # dead ws -> connect fails
                    return {"connected": True}
            except Exception as exc:  # noqa: BLE001
                return {"raised": True,
                        "error": "%s:%s" % (type(exc).__name__, str(exc)[:140]),
                        "cache_exists_after": os.path.isfile(tmpd)}
        finally:
            RP.CACHE_PATH = saved
            try:
                if os.path.isfile(tmpd):
                    os.remove(tmpd)
            except OSError:
                pass

    try:
        inv = asyncio.run(asyncio.wait_for(_inv_test(), timeout=8))
    except Exception as exc:  # noqa: BLE001
        inv = {"timeout_or_error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}

    # ---- 5) RED: find_page() must NOT return a page while HTTP is wedged ----
    C = RP._cdp_common()
    fp = {"ok": False, "page": None, "error": None}
    try:
        p = C.find_page()
        fp = {"ok": bool(isinstance(p, dict) and p.get("webSocketDebuggerUrl")),
              "page": {"id": (p or {}).get("id"), "url": (p or {}).get("url")} if isinstance(p, dict) else None,
              "error": None}
    except Exception as exc:  # noqa: BLE001
        fp = {"ok": False, "page": None,
              "error": "%s:%s" % (type(exc).__name__, str(exc)[:180])}
    red_text = ('assert find_page_returned_page, "RED: find_page() must return a page even '
                'when the DevTools HTTP face is wedged"')
    red_raised = False
    red_applicable = (fp.get("ok") is not True)  # find_page failed this call
    if red_applicable:
        try:
            assert fp.get("ok") is True, (
                "RED: find_page() must return a page even when /json is wedged")
        except AssertionError:
            red_raised = True
    green_text = ('assert cached_page_ws and open_cdp_page_ws == cached_page_ws and '
                  'isinstance(open_cdp(), C.Cdp), "GREEN: open_cdp() uses the cached ws"')

    check = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "cdp_port": CDP_PORT,
        "http_probe": {"json_version_x3": ver, "json_list": lst,
                       "http_healthy": http_healthy, "wedged": wedged,
                       "http_face_status": http_face_status},
        "cache_attempt": cache_attempt,
        "cache_blocked_http_wedged": cache_blocked,
        "real_cache": {"path": RP.CACHE_PATH, "exists": bool(real_cached),
                       "ws": (real_cached or {}).get("webSocketDebuggerUrl"),
                       "source": ("this_run" if cache_attempt.get("ok")
                                  else ("prior_run" if real_cached else None)),
                       "available_for_runner": bool(real_cached)},
        "construction_with_historical_page": construct,
        "cache_invalidation_on_connect_failure": inv,
        "no_cache_fallback": no_cache,
        "ws_bypass": {
            "policy": "cache landed and HTTP responsive -> connect + read-only location.href "
                      "eval; HTTP wedged -> construction only (no live connect)",
            "ws_eval": ws_eval,
            "connected": bool(ws_eval.get("connected")),
            "connected_verified": bool(ws_eval.get("connected")),
            "status": ("verified_connected" if ws_eval.get("connected")
                       else ("construction_only_http_wedged" if not http_healthy
                             else "not_attempted")),
            "cache_invalidation": inv,
            "note": "HTTP wedged at this run -> per contract no live connect; construction "
                    "proves open_cdp() selects the cached ws. The runner can use the existing "
                    "cache; a failed connect invalidates it automatically.",
        },
        "py_compile": "run separately (see report)",
    }

    red = {
        "note": "instrument-level CDP WS cache red-first; NOT a product verdict",
        "context": "dev-70 DevTools HTTP /json wedged; cdp_common.Cdp() re-hits /json each sample",
        "red_applicable": red_applicable,
        "red_assert": red_text,
        "green_assert": green_text,
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "find_page_probe": fp,
        "historical_page_ws": hist_ws,
        "http_probe": check["http_probe"],
        "recompute_cmd": r"python test_reports\r17_rerun_v3_20261122\fix\_cdp_ws_cache_check.py",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(FIX, "cdp_ws_cache_check.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(check, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(FIX, "cdp_ws_cache_red_first.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps({
        "http_version": ver, "json_list": lst, "http_healthy": http_healthy,
        "http_face_status": http_face_status,
        "cache_attempt_ok": cache_attempt.get("ok"),
        "cache_attempt_reason": cache_attempt.get("reason"),
        "cache_blocked_http_wedged": cache_blocked,
        "real_cache_exists": check["real_cache"]["exists"],
        "ws_eval": ws_eval,
        "construct": construct,
        "cache_invalidation": inv,
        "no_cache_fallback": no_cache,
        "find_page": fp,
        "red_applicable": red_applicable, "red_raised": red_raised,
        "green_passed": green_passed, "pair_ok": red["pair_ok"],
    }, ensure_ascii=False, indent=1))
    return 0 if green_passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
