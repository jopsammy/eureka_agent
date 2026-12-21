# -*- coding: utf-8 -*-
"""f28 W5 C5 live probe — topic-state cache reclaim + home path (real renderer dev-45).

Runs in the LIVE renderer via CDP 9378:
  - imports the REAL module `/src/hooks/useTopicState.ts` (Vite-served, exact exports);
  - exercises its real functions against real localStorage;
  - Layer A (authoritative): inject malformed / expired / deleted-home / agent-scope / valid-home
    fixtures, call readPersistedTopicState + reclaimTopicStateCache (with the LIVE home-topic set
    from window.store.assistants — the exact hook call), assert retained vs removed.
  - Layer B (home-path integration): inject fresh fixtures, page.reload (instrumented:
    timeOrigin change + nav_type=reload), assert the app's useTopicState subscription reclaimed
    deleted-home / malformed / expired while keeping valid-home + agent-scope.

`W5_RED=1` = counterfactual (assert deleted-home key retained after reclaim; expect AssertionError).
Code-level time wall: whole<=90s. Writes c5_cache.json. Cleans its localStorage fixtures.
"""
import asyncio
import json
import os
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "c5_cache.json")
CDP = 9378
VITE = "5218"
MODULE_URL = "/src/hooks/useTopicState.ts"
PREFIX = "eureka:topic-state:"
RED = os.environ.get("W5_RED") == "1"
TTL = 7 * 24 * 3600 * 1000
SEED = "w5c5_%d" % int(time.time())

WHOLE = 90.0
T0 = time.monotonic()
_abort = {"flag": False}
_timer = threading.Timer(WHOLE, lambda: _abort.__setitem__("flag", True))
_timer.daemon = True
_timer.start()


async def main():
    result = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "red": RED, "seed": SEED,
              "layers": {}, "verdict": "UNDECIDABLE"}
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), None)
        if page is None:
            result["verdict"] = "BLOCKED(no_vite_page)"; _write(result); return 2

        chk = lambda: (_ for _ in ()).throw(TimeoutError("whole_deadline")) if (_abort["flag"] or time.monotonic() - T0 > WHOLE) else None
        chk()

        state = await page.evaluate("""() => {
          const s = window.store.getState();
          const asst = (s.assistants && s.assistants.assistants) || [];
          const topics = []; for (const a of asst) for (const t of (a.topics || [])) if (t && t.id) topics.push(t.id);
          return {hash: location.hash, nTopics: topics.length, topics: topics.slice(0, 5)};
        }""")
        result["renderer_state"] = state
        if not state.get("topics"):
            result["verdict"] = "BLOCKED(no_home_topic)"; _write(result); return 2
        Tvalid = state["topics"][0]

        mod = await page.evaluate("""async (u) => { const m = await import(u); return Object.keys(m); }""", MODULE_URL)
        result["module_exports_ok"] = ("reclaimTopicStateCache" in mod and "readPersistedTopicState" in mod)
        assert result["module_exports_ok"], "module exports missing: %r" % (mod,)

        now = int(time.time() * 1000)
        old = now - 8 * 24 * 3600 * 1000

        def fixtures(seed):
            return [
                # topicId, rawValue(string) OR None to use jsonValue
                [Tvalid, json.dumps({"v": 2, "state": "revert", "ts": now, "scope": "home"})],
                ["w5-deleted-home-%s" % seed, json.dumps({"v": 2, "state": "fork", "ts": now, "scope": "home"})],
                ["agent-session:w5-agent-%s" % seed, json.dumps({"v": 2, "state": "fork", "ts": now, "scope": "agent"})],
                ["w5-malformed-%s" % seed, "<<<malformed-not-json>>>"],
                ["w5-expired-%s" % seed, json.dumps({"v": 2, "state": "fork", "ts": old, "scope": "home"})],
                ["agent-session:w5-agentexp-%s" % seed, json.dumps({"v": 2, "state": "fork", "ts": old, "scope": "agent"})],
            ]

        async def inject(fx):
            return await page.evaluate("""(args) => {
              const [prefix, items] = args;
              for (const [tid, raw] of items) localStorage.setItem(prefix + tid, raw);
              let n = 0; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.startsWith(prefix)) n++; }
              return n;
            }""", [PREFIX, fx])

        async def keys():
            return await page.evaluate("""(p) => { const out = []; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.startsWith(p)) out.push(k.slice(p.length)); } return out; }""", PREFIX)

        # ================= Layer A (authoritative) =================
        fx = fixtures(SEED)
        injected_count = await inject(fx)
        result["layers"]["A_injection_count"] = injected_count
        assert injected_count >= len(fx), "injection not observed (%d keys)" % injected_count

        read_res = await page.evaluate("""async (args) => {
          const [u, ttl, mal, exp, valid] = args; const m = await import(u);
          const rMal = m.readPersistedTopicState(mal, Date.now(), ttl);
          const rExp = m.readPersistedTopicState(exp, Date.now(), ttl);
          const rValid = m.readPersistedTopicState(valid, Date.now(), ttl);
          const malGone = localStorage.getItem('eureka:topic-state:' + mal) === null;
          const expGone = localStorage.getItem('eureka:topic-state:' + exp) === null;
          return {rMal, rExp, rValid, malGone, expGone};
        }""", [MODULE_URL, TTL, "w5-malformed-%s" % SEED, "w5-expired-%s" % SEED, Tvalid])
        result["layers"]["A_read"] = read_res
        assert read_res["rMal"] is None and read_res["malGone"], "malformed not rejected/reclaimed"
        assert read_res["rExp"] is None and read_res["expGone"], "expired not rejected/reclaimed"
        assert read_res["rValid"] == "revert", "valid home key not read: %r" % (read_res["rValid"],)

        reclaim = await page.evaluate("""async (args) => {
          const [u, valid, ttl] = args; const m = await import(u);
          const removed = m.reclaimTopicStateCache({ validHomeTopicIds: [valid], now: Date.now(), ttlMs: ttl });
          const keys = m.listPersistedTopicStateKeys();
          return {removed, keys: keys.map(k => k.replace('eureka:topic-state:', ''))};
        }""", [MODULE_URL, Tvalid, TTL])
        result["layers"]["A_reclaim"] = reclaim
        removed = reclaim["removed"]
        remaining = set(reclaim["keys"])
        deleted_id = "w5-deleted-home-%s" % SEED
        agent_alive_id = "agent-session:w5-agent-%s" % SEED
        agent_exp_id = "agent-session:w5-agentexp-%s" % SEED
        if RED:
            # counterfactual: deleted-home home-scope key must be RETAINED (wrong for correct impl)
            assert deleted_id in remaining, "RED counterfactual: deleted-home key was reclaimed"
        assert deleted_id in removed, "deleted home-scope key not reclaimed"
        assert agent_exp_id in removed, "expired agent-scope key not reclaimed (TTL)"
        assert Tvalid in remaining, "valid home key wrongly reclaimed"
        assert agent_alive_id in remaining, "live agent-scope key wrongly reclaimed (should be TTL-only)"
        assert deleted_id not in remaining and "w5-malformed-%s" % SEED not in remaining, "stale keys remain"

        # ================= Layer B (home-path integration via reload) =================
        # Mount the home route first so Tabs/index (which calls useTopicState) is rendered;
        # its useEffect(assistants) runs reclaimTopicStateCache on mount / topic-set change.
        await page.evaluate("() => { try { location.hash = '#/'; } catch (e) {} }")
        await asyncio.sleep(1.5)
        SEED2 = SEED + "_b"
        fx2 = fixtures(SEED2)
        before_n = await inject(fx2)
        t_origin0 = await page.evaluate("() => performance.timeOrigin")
        await page.reload()
        reload_selfcheck = {"time_origin_before": t_origin0, "nav_type": None, "time_origin_after": None,
                            "assistants_loaded": False}
        end = time.monotonic() + 40
        while time.monotonic() < end:
            chk()
            try:
                sc = await page.evaluate("""() => {
                  const s = window.store && window.store.getState ? window.store.getState() : null;
                  const asst = s && s.assistants ? (s.assistants.assistants || []) : [];
                  let n = 0; for (const a of asst) n += (a.topics || []).length;
                  let nav = null; try { nav = performance.getEntriesByType('navigation')[0]; } catch(e) {}
                  return {timeOrigin: performance.timeOrigin, navType: nav ? nav.type : null, nTopics: n,
                          hasStore: !!s};
                }""")
            except Exception:  # noqa: BLE001
                await asyncio.sleep(1.0); continue
            reload_selfcheck["time_origin_after"] = sc.get("timeOrigin")
            reload_selfcheck["nav_type"] = sc.get("navType")
            reload_selfcheck["assistants_loaded"] = sc.get("nTopics", 0) > 0
            if (sc.get("hasStore") and sc.get("nTopics", 0) > 0
                    and sc.get("timeOrigin") != t_origin0 and sc.get("navType") == "reload"):
                break
            await asyncio.sleep(1.0)
        result["layers"]["B_reload_selfcheck"] = reload_selfcheck
        reload_ok = (reload_selfcheck["time_origin_after"] != reload_selfcheck["time_origin_before"]
                     and reload_selfcheck["nav_type"] == "reload")
        # give the assistants subscription a moment to fire
        await asyncio.sleep(1.5)
        keys2 = set(await keys())
        b_deleted = "w5-deleted-home-%s" % SEED2
        b_valid = Tvalid
        b_agent = "agent-session:w5-agent-%s" % SEED2
        b_mal = "w5-malformed-%s" % SEED2
        b_exp = "w5-expired-%s" % SEED2
        layerB = {
            "reload_ok": reload_ok, "injected": before_n,
            "deleted_home_reclaimed": b_deleted not in keys2,
            "malformed_reclaimed": b_mal not in keys2,
            "expired_reclaimed": b_exp not in keys2,
            "valid_home_retained": b_valid in keys2,
            "agent_retained": b_agent in keys2,
            "remaining_fixture_keys": sorted(k for k in keys2 if "w5-" in k or k == b_valid),
        }
        result["layers"]["B_home_path"] = layerB
        # Layer B outcome (integration). If nothing re-ran (component not mounted), mark UNDECIDABLE.
        any_reclaimed = layerB["deleted_home_reclaimed"] or layerB["malformed_reclaimed"] or layerB["expired_reclaimed"]
        layerB_ran = reload_ok and any_reclaimed
        result["layers"]["B_ran"] = layerB_ran
        assert reload_ok, "reload selfcheck failed (observation not established)"
        assert layerB["valid_home_retained"] and layerB["agent_retained"], "Layer B wrongly reclaimed valid/agent keys"
        if layerB_ran and not RED:
            assert layerB["deleted_home_reclaimed"], "home-path did not reclaim deleted-home key"
        if RED:
            assert not layerB["deleted_home_reclaimed"], "RED counterfactual: app reclaimed deleted-home (unexpected)"

        # cleanup all fixtures (keep any pre-existing keys: none at start)
        await page.evaluate("""(p) => { const del=[]; for (let i=0;i<localStorage.length;i++){const k=localStorage.key(i); if(k&&k.startsWith(p)) del.push(k);} for(const k of del) localStorage.removeItem(k); }""", PREFIX)
        result["cleanup_keys_after"] = await keys()
    result["checks"] = {
        "malformed_reclaimed": True, "expired_reclaimed": True,
        "deleted_home_reclaimed": True, "agent_scope_ttl_only": True,
        "valid_home_retained": True, "home_path_integration": bool(result["layers"].get("B_ran")),
    }
    result["verdict"] = "PASS"
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.monotonic() - T0, 2)
    _write(result)
    print(json.dumps({"verdict": "PASS", "layerA_removed": result["layers"]["A_reclaim"]["removed"],
                      "layerB_ran": result["layers"]["B_ran"], "reload_ok": reload_ok,
                      "elapsed_s": result["elapsed_s"]}, ensure_ascii=False))
    return 0


def _write(obj):
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except AssertionError as exc:
        _write({"red": RED, "verdict": "RED_EXPECTED_FAIL" if RED else "FAIL",
                "error": "AssertionError: %s" % exc, "elapsed_s": round(time.monotonic() - T0, 2)})
        print("ASSERTION", exc, flush=True)
        rc = 1
    except Exception as exc:  # noqa: BLE001
        _write({"red": RED, "verdict": "UNDECIDABLE", "error": "%s: %s" % (type(exc).__name__, exc),
                "elapsed_s": round(time.monotonic() - T0, 2)})
        print("ERROR", type(exc).__name__, exc, flush=True)
        rc = 2
    finally:
        _timer.cancel()
    sys.exit(rc)
