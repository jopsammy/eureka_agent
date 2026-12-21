# -*- coding: utf-8 -*-
"""f28 W5 live leaf: MDLT v2 preflight on dev-45 (offset 45).

Adapted from f28 residual_live preflight_dev34. Real UI only for eureka toggle (already on
=> no click). Route is RECORDED but non-blocking for this leaf (C5 cache runs on the home
route where Tabs/index mounts useTopicState; C3/C6 are bridge-side via the private bridge).
Writes preflight.json + selfcheck_preflight.json. Never mutates store/localStorage.
"""
import asyncio
import json
import os
import sys
import time

import psutil
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402
from pw_prewarm import prewarm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CDP = 9378
VITE = "5218"
API = 23378
TAG = "dev-45"
OUT_PRE = os.path.join(HERE, "preflight.json")
OUT_SC = os.path.join(HERE, "selfcheck_preflight.json")
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-45.json"
KCFG = os.path.expanduser(r"~\.config\opencode\opencode.json")
EUREKA_WAIT_S = 40
T0 = time.time()


def ts():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def mem_free_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def listen_owner(port):
    owners = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                owners.add(c.pid)
    except Exception:  # noqa: BLE001
        pass
    return sorted(owners)


def load_kernel_cfg():
    out = {"path": KCFG, "exists": os.path.exists(KCFG), "providers": [],
           "default_model": None, "apiKey_present": False}
    try:
        with open(KCFG, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for pid, pv in (cfg.get("provider") or {}).items():
            pv = pv or {}
            opts = pv.get("options") or {}
            key = pv.get("apiKey") or opts.get("apiKey") or ""
            out["providers"].append({"id": pid, "has_apiKey": bool(key)})
            out["apiKey_present"] = out["apiKey_present"] or bool(key)
        out["default_model"] = cfg.get("model")
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)[:160]
    return out


async def main():
    pf = {"phase": "W5", "asOf": ts(), "tag": TAG,
          "targets": {"cdp": CDP, "vite": VITE, "api": API},
          "items": {}, "verdict": None, "blocked_code": None,
          "notes": ["route recorded, non-blocking for this leaf"]}
    sc = {"asOf": ts(), "tag": TAG}
    try:
        pw_res = await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
        sc["prewarm"] = {"ok": True, "woken": pw_res.get("woken"), "errors": pw_res.get("errors")}
    except Exception as e:  # noqa: BLE001
        sc["prewarm"] = {"ok": False, "error": "%s: %s" % (type(e).__name__, str(e)[:160])}

    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        sc["pages"] = [p.url for p in pages]
        sc["page_url"] = page.url
        try:
            await page.bring_to_front()
        except Exception:  # noqa: BLE001
            pass

        try:
            rp = json.load(open(RP, "r", encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            rp = {"_err": str(e)}
        st = await page.evaluate("""async () => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          let status=null; try { status = await window.api.apiServer.getStatus(); } catch(e){ status={err:String(e)}; }
          return { renderer_apiPort: s ? s.runtime.apiServerActualPort : null, getStatus: status };
        }""")
        rp_api = (rp.get("ports") or {}).get("api") if isinstance(rp, dict) else None
        gs = st.get("getStatus") or {}
        main_port = (gs.get("config") or {}).get("port") if isinstance(gs, dict) and isinstance(gs.get("config"), dict) else (gs.get("port") if isinstance(gs, dict) else None)
        actual_owner = listen_owner(API)
        renderer_api = st.get("renderer_apiPort")
        port_ok = (rp_api == API and renderer_api == API and main_port == API and len(actual_owner) > 0)
        pf["items"]["port_reconcile"] = {
            "runtime_ports_api": rp_api, "renderer_apiServerActualPort": renderer_api,
            "main_getStatus_config_port": main_port, "actual_listen_owners": actual_owner,
            "all_equal": port_ok}
        if not port_ok:
            pf["blocked_code"] = "port_mismatch"

        api_key = ((gs.get("config") or {}) if isinstance(gs, dict) else {}).get("apiKey") or ""
        hdr = {"x-api-key": api_key} if api_key else {}
        api_probe = {}
        for path in ("/health", "/v1/agents"):
            try:
                r = requests.get("http://127.0.0.1:%d%s" % (API, path), timeout=5, headers=hdr)
                api_probe[path] = {"status": r.status_code, "body_head": r.text[:160]}
            except Exception as e:  # noqa: BLE001
                api_probe[path] = {"status": None, "error": str(e)[:160]}
        pf["items"]["agent_api"] = api_probe
        api_ok = api_probe.get("/health", {}).get("status") == 200 and api_probe.get("/v1/agents", {}).get("status") == 200
        if pf["blocked_code"] is None and not api_ok:
            pf["blocked_code"] = "agent_api"

        before = await page.evaluate("""() => { const s=window.store.getState(); const sw=document.querySelector('[data-madoka-switch]');
            return { madokaEnabled: s.settings.madokaEnabled, state: sw?sw.getAttribute('data-madoka-state'):null,
                     phase: sw?sw.getAttribute('data-madoka-phase'):null, visible: sw?sw.offsetParent!==null:false, hash: location.hash }; }""")
        eu = {"before": before, "clicked": False, "method": None, "after": None}
        if not before.get("madokaEnabled"):
            t_click = time.time()
            click_res = await page.evaluate("""() => {
              const c = Array.from(document.querySelectorAll('[data-madoka-switch]'));
              const sw = c.find(e=>e.offsetParent!==null) || c[0];
              if (!sw) return {found:false};
              const t = sw.querySelector('[role="switch"]') || sw; t.click();
              return {found:true, tag:t.tagName}; }""")
            eu["clicked"] = bool(click_res.get("found"))
            eu["method"] = "ui_click[data-madoka-switch]"
            while time.time() - t_click < EUREKA_WAIT_S:
                cur = await page.evaluate("""() => { const s=window.store.getState(); const sw=document.querySelector('[data-madoka-switch]');
                    return { madokaEnabled: s.settings.madokaEnabled, hash: location.hash }; }""")
                eu["after"] = cur
                if cur.get("madokaEnabled"):
                    break
                await asyncio.sleep(1.0)
        else:
            eu["method"] = "already_on"
            eu["after"] = before
        pf["items"]["eureka"] = eu
        eureka_on = bool((eu.get("after") or {}).get("madokaEnabled"))
        if pf["blocked_code"] is None and not eureka_on:
            pf["blocked_code"] = "eureka_off"

        route = await page.evaluate("() => ({hash: location.hash, url: location.href})")
        pf["items"]["route"] = route  # recorded, non-blocking

        kcfg = load_kernel_cfg()
        eureka_agents = []
        try:
            rr = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=5, headers=hdr)
            if rr.status_code == 200:
                for a in (rr.json().get("data", []) or []):
                    if a.get("type") == "eureka":
                        eureka_agents.append({"id": a.get("id"), "model": a.get("model")})
        except Exception:  # noqa: BLE001
            pass
        prov_ok = bool(kcfg.get("apiKey_present")) and len(eureka_agents) > 0
        pf["items"]["provider_config"] = {"kernel_apiKey_present": kcfg.get("apiKey_present"),
                                          "default_model": kcfg.get("default_model"),
                                          "eureka_agents": eureka_agents, "ok": prov_ok}
        if pf["blocked_code"] is None and not prov_ok:
            pf["blocked_code"] = "provider_config"

        ui = await page.evaluate("""() => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const main = tas[0];
          let enabled = 0;
          if (main) { const box=main.closest('div'); const scope=box?(box.parentElement||box):document;
            enabled = Array.from(scope.querySelectorAll('button')).filter(b=>b.offsetParent!==null && !b.disabled).length; }
          return { textareas_visible: tas.length, has_main_textarea: !!main,
                   send_buttons_enabled: enabled, hash: location.hash,
                   toast: (document.querySelector('.ant-message-notice-error,.ant-notification-notice-error')||{}).innerText||null };
        }""")
        pf["items"]["input"] = ui
        # Leaf-scoped: this leaf's cases do NOT inject prompts (C3/C6 are bridge-side via the
        # private bridge; C5 is a read-only cache-reclaim test driven by reload). The send
        # button being disabled on /agents with no active conversation is recorded but NOT
        # blocking (see notes). A prompt-injection leaf must keep this blocking.
        input_ok = ui.get("has_main_textarea") and ui.get("textareas_visible", 0) > 0 and not ui.get("toast")
        pf["items"]["input"]["send_enabled_note"] = "non-blocking for cache/bridge leaf"
        if pf["blocked_code"] is None and not input_ok:
            pf["blocked_code"] = "ui_not_ready"

        free = mem_free_mb()
        probe_rss = round(psutil.Process().memory_info().rss / 1048576, 1)
        res = {"free_mb": free, "free_ok": free >= 6144, "probe_rss_mb": probe_rss,
               "probe_rss_ok": probe_rss < 1024}
        pf["items"]["resource"] = res
        if pf["blocked_code"] is None and not (res["free_ok"] and res["probe_rss_ok"]):
            pf["blocked_code"] = "resource"
        sc["evaluate_ok"] = True
        sc["elapsed_s"] = round(time.time() - T0, 1)

    pf["verdict"] = "PASS" if pf["blocked_code"] is None else "BLOCKED"
    with open(OUT_PRE, "w", encoding="utf-8") as f:
        json.dump(pf, f, ensure_ascii=False, indent=2)
    with open(OUT_SC, "w", encoding="utf-8") as f:
        json.dump(sc, f, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": pf["verdict"], "blocked_code": pf["blocked_code"],
                      "port": pf["items"].get("port_reconcile"),
                      "agent_api": {k: v.get("status") for k, v in pf["items"].get("agent_api", {}).items()},
                      "eureka": (pf["items"].get("eureka") or {}).get("after"),
                      "route": pf["items"].get("route"),
                      "provider_ok": (pf["items"].get("provider_config") or {}).get("ok"),
                      "input": pf["items"].get("input"),
                      "resource": pf["items"].get("resource")}, ensure_ascii=False, indent=2))
    return 0 if pf["verdict"] == "PASS" else 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:  # noqa: BLE001
        print("PREFLIGHT_EXCEPTION", type(e).__name__, str(e)[:300])
        rc = 4
    sys.exit(rc)
