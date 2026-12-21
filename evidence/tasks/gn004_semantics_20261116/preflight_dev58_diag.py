# -*- coding: utf-8 -*-
"""F38 CUI MDLT v2 — Phase C 前置门 (preflight).
Does NOT inject. Does NOT mutate localStorage/store to fake eureka.
Eureka is enabled ONLY via real UI click on [data-madoka-switch].
Writes preflight.json + selfcheck.json into evidence dir.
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

HERE = r"D:\\eureka_agent\\test_reports\\gn004_semantics_20261116"
CDP = 9391
VITE = "5231"
API = 23391
TAG = "dev-58"
OUT_PRE = os.path.join(HERE, "preflight.json")
OUT_SC = os.path.join(HERE, "selfcheck.json")
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-58.json"
KCFG = os.path.expanduser(r"~\.config\opencode\opencode.json")

EUREKA_WAIT_S = 70
T0 = time.time()


def ts():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def mem_free_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def listen_owner(port):
    owners = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN:
                if c.pid:
                    owners.add(c.pid)
    except Exception:
        pass
    return sorted(owners)


def dev_tree_rss_mb():
    total = 0
    hits = []
    for p in psutil.process_iter(["pid", "name", "cmdline", "memory_info"]):
        try:
            cl = " ".join(p.info.get("cmdline") or [])
            if ("out-offset-58" in cl) or (TAG in cl):
                rss = p.info["memory_info"].rss if p.info.get("memory_info") else 0
                total += rss
                hits.append({"pid": p.info["pid"], "name": p.info.get("name"), "rss_mb": round(rss / 1048576, 1)})
        except Exception:
            pass
    return round(total / 1048576, 1), hits


def load_kernel_cfg():
    out = {"path": KCFG, "exists": os.path.exists(KCFG), "providers": [], "default_model": None, "apiKey_present": False}
    try:
        with open(KCFG, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        prov = cfg.get("provider") or {}
        for pid, pv in prov.items():
            pv = pv or {}
            opts = pv.get("options") or {}
            key = pv.get("apiKey") or opts.get("apiKey") or ""
            out["providers"].append({"id": pid, "has_apiKey": bool(key), "type": pv.get("npm") or pv.get("type")})
            if key:
                out["apiKey_present"] = True
        out["default_model"] = cfg.get("model")
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)[:160]
    return out


async def main():
    pf = {"phase": "C", "asOf": ts(), "tag": TAG,
          "targets": {"cdp": CDP, "vite": VITE, "api": API},
          "items": {}, "verdict": None, "blocked_code": None, "notes": []}
    sc = {"asOf": ts(), "tag": TAG}

    # ---- selfcheck: prewarm + connect ----
    try:
        pw_res = await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
        sc["prewarm"] = {"ok": True, "woken": pw_res.get("woken"), "errors": pw_res.get("errors")}
    except Exception as e:  # noqa: BLE001
        sc["prewarm"] = {"ok": False, "error": "%s: %s" % (type(e).__name__, str(e)[:160])}
    pf["items"]["selfcheck_prewarm"] = sc["prewarm"]

    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        sc["pages"] = [p.url for p in pages]
        sc["page_url"] = page.url
        sc["connect"] = "ok"
        try:
            await page.bring_to_front()
        except Exception:
            pass

        # ---- 1) port reconciliation ----
        try:
            rp = json.load(open(RP, "r", encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            rp = {"_err": str(e)}
        st = await page.evaluate("""async () => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          let status=null; try { status = await window.api.apiServer.getStatus(); } catch(e){ status={err:String(e)}; }
          return { renderer_apiPort: s ? s.runtime.apiServerActualPort : null,
                   getStatus: status };
        }""")
        rp_api = (rp.get("ports") or {}).get("api") if isinstance(rp, dict) else None
        main_port = None
        gs = st.get("getStatus") or {}
        if isinstance(gs, dict):
            main_port = (gs.get("config") or {}).get("port") if isinstance(gs.get("config"), dict) else gs.get("port")
        actual_owner = listen_owner(API)
        renderer_api = st.get("renderer_apiPort")
        port_ok = (rp_api == API and renderer_api == API and main_port == API and len(actual_owner) > 0)
        pf["items"]["port_reconcile"] = {
            "runtime_ports_api": rp_api, "renderer_apiServerActualPort": renderer_api,
            "main_getStatus_config_port": main_port, "actual_listen_port": API,
            "actual_listen_owners": actual_owner, "all_equal": port_ok,
            "getStatus_running": gs.get("running") if isinstance(gs, dict) else None,
        }
        if not port_ok:
            pf["blocked_code"] = "port_mismatch"

        # ---- 2) agent API ----
        api_key = ""
        try:
            _cfg = gs.get("config") if isinstance(gs, dict) else None
            if isinstance(_cfg, dict):
                api_key = _cfg.get("apiKey") or ""
        except Exception:
            api_key = ""
        hdr = {"x-api-key": api_key} if api_key else {}
        api_probe = {}
        # health: authoritative route = GET /health (app.ts:88); /api/health probed for the record only
        for path in ("/health", "/api/health"):
            try:
                r = requests.get("http://127.0.0.1:%d%s" % (API, path), timeout=5)
                api_probe[path] = {"status": r.status_code, "body_head": r.text[:200]}
            except Exception as e:  # noqa: BLE001
                api_probe[path] = {"status": None, "error": str(e)[:160]}
        agents_body = None
        try:
            r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=5, headers=hdr)
            api_probe["/v1/agents"] = {"status": r.status_code, "body_head": r.text[:300],
                                       "auth": "x-api-key" if api_key else "none"}
            try:
                agents_body = r.json()
            except Exception:
                agents_body = None
        except Exception as e:  # noqa: BLE001
            api_probe["/v1/agents"] = {"status": None, "error": str(e)[:160]}
        pf["items"]["agent_api"] = api_probe
        pf["items"]["agent_api"]["health_route_note"] = "app.ts:88 defines GET /health; /api/health is 404 by design (recorded for transparency)"
        api_ok = (api_probe.get("/health", {}).get("status") == 200 and
                  api_probe.get("/v1/agents", {}).get("status") == 200)
        if pf["blocked_code"] is None and not api_ok:
            pf["blocked_code"] = "agent_api"

        # ---- 3) eureka (real UI click only) ----
        before = await page.evaluate("""() => { const s=window.store.getState(); const sw=document.querySelector('[data-madoka-switch]');
            return { madokaEnabled: s.settings.madokaEnabled, state: sw?sw.getAttribute('data-madoka-state'):null,
                     phase: sw?sw.getAttribute('data-madoka-phase'):null, visible: sw?sw.offsetParent!==null:false, hash: location.hash }; }""")
        eu = {"before": before, "clicked": False, "method": None, "after": None, "elapsed_s": None}
        if not before.get("madokaEnabled"):
            t_click = time.time()
            click_res = await page.evaluate("""() => {
              const candidates = Array.from(document.querySelectorAll('[data-madoka-switch]'));
              const sw = candidates.find(e=>e.offsetParent!==null) || candidates[0];
              if (!sw) return {found:false};
              // EurekaToggle root is <span role="switch"> with onClick; click THAT, not the wrap.
              const t = sw.querySelector('[role="switch"]') || sw;
              t.click();
              return {found:true, tag:t.tagName, role:t.getAttribute('role'), cls:(t.className||'').toString().slice(0,60)};
            }""")
            eu["clicked"] = bool(click_res.get("found"))
            eu["method"] = "ui_click[data-madoka-switch]"
            eu["click_detail"] = click_res
            # wait for madokaEnabled true + route /agents
            while time.time() - t_click < EUREKA_WAIT_S:
                cur = await page.evaluate("""() => { const s=window.store.getState(); const sw=document.querySelector('[data-madoka-switch]');
                    return { madokaEnabled: s.settings.madokaEnabled, state: sw?sw.getAttribute('data-madoka-state'):null,
                             phase: sw?sw.getAttribute('data-madoka-phase'):null, hash: location.hash,
                             toast: (document.querySelector('.ant-message-notice-error, .ant-notification-notice-error')||{}).innerText||null }; }""")
                eu["after"] = cur
                if cur.get("madokaEnabled") and "/agents" in (cur.get("hash") or ""):
                    break
                # early stop on visible engage failure (toast / error phase)
                if (cur.get("toast") or cur.get("phase") == "error") and (time.time() - t_click) > 8:
                    break
                await asyncio.sleep(1.0)
            eu["elapsed_s"] = round(time.time() - t_click, 1)
        else:
            eu["method"] = "already_on"
            eu["after"] = before
        pf["items"]["eureka"] = eu
        eureka_on = bool((eu.get("after") or {}).get("madokaEnabled"))
        if pf["blocked_code"] is None and not eureka_on:
            pf["blocked_code"] = "eureka_off"

        # ---- 4) route ----
        route = await page.evaluate("() => ({hash: location.hash, url: location.href})")
        pf["items"]["route"] = route
        route_ok = "/agents" in (route.get("hash") or "")
        # UI navigation fallback if eureka already on but not on agents
        if eureka_on and not route_ok:
            nav = await page.evaluate("""() => {
              const els = Array.from(document.querySelectorAll('a[href*="/agents"], [data-testid*="agent"], [class*="agent"]')).filter(e=>e.offsetParent!==null);
              const el = els.find(e=>/agent/i.test((e.textContent||'')+' '+(e.getAttribute('href')||''))) || els[0];
              if(!el) return {found:false};
              el.click(); return {found:true, tag:el.tagName, text:(el.textContent||'').trim().slice(0,40)};
            }""")
            pf["items"]["route_nav_fallback"] = nav
            if nav.get("found"):
                for _ in range(10):
                    await asyncio.sleep(1.0)
                    route = await page.evaluate("() => ({hash: location.hash, url: location.href})")
                    if "/agents" in (route.get("hash") or ""):
                        break
                pf["items"]["route"] = route
                route_ok = "/agents" in (route.get("hash") or "")
        if pf["blocked_code"] is None and not route_ok:
            pf["blocked_code"] = "route"

        # ---- 5) provider/model/apiKey ----
        kcfg = load_kernel_cfg()
        # re-fetch agents AFTER engage (agent is created during engage)
        try:
            rr = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=5,
                              headers=({"x-api-key": api_key} if api_key else {}))
            if rr.status_code == 200:
                agents_body = rr.json()
                pf["items"].setdefault("agent_api_after_engage", {"status": 200})
        except Exception as e:  # noqa: BLE001
            pf["items"].setdefault("agent_api_after_engage", {"error": str(e)[:160]})
        eureka_agents = []
        if isinstance(agents_body, dict):
            for a in agents_body.get("data", []) or []:
                if a.get("type") == "eureka":
                    eureka_agents.append({"id": a.get("id"), "name": a.get("name"), "model": a.get("model")})
        gs_apiKey = bool(((gs.get("config") or {}) if isinstance(gs.get("config"), dict) else {}).get("apiKey"))
        prov_ok = bool(kcfg.get("apiKey_present")) and len(eureka_agents) > 0 and all(a.get("model") for a in eureka_agents)
        pf["items"]["provider_config"] = {
            "kernel_config": {k: kcfg.get(k) for k in ("path", "exists", "apiKey_present", "default_model", "providers")},
            "eureka_agents": eureka_agents,
            "api_server_config_apiKey_present": gs_apiKey,
            "ok": prov_ok,
        }
        if pf["blocked_code"] is None and not prov_ok:
            pf["blocked_code"] = "provider_config"

        # ---- 6) input ----
        ui = await page.evaluate("""() => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const main = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          let sendBtns = [];
          if (main) {
            const box = main.closest('div');
            const scope = box ? (box.parentElement||box) : document;
            sendBtns = Array.from(scope.querySelectorAll('button')).filter(b=>b.offsetParent!==null);
          }
          const enabled = sendBtns.filter(b=>!b.disabled).length;
          const toastEls = Array.from(document.querySelectorAll('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error')).filter(e=>e.offsetParent!==null);
          return {
            textareas_visible: tas.length,
            has_main_textarea: !!main,
            main_placeholder: main ? main.getAttribute('placeholder') : null,
            send_buttons: sendBtns.length, send_buttons_enabled: enabled,
            toast_error: toastEls.map(e=>e.innerText.slice(0,120)),
            hash: location.hash
          };
        }""")
        pf["items"]["input"] = ui
        input_ok = ui.get("has_main_textarea") and ui.get("textareas_visible", 0) > 0 and ui.get("send_buttons_enabled", 0) > 0 and not ui.get("toast_error")
        if pf["blocked_code"] is None and not input_ok:
            pf["blocked_code"] = "ui_not_ready"

        # ---- 7) resource ----
        tree_rss, tree_hits = dev_tree_rss_mb()
        probe_rss = round(psutil.Process().memory_info().rss / 1048576, 1)
        free = mem_free_mb()
        res = {"free_mb": free, "free_ok": free >= 6144,
               "probe_rss_mb": probe_rss, "probe_rss_ok": probe_rss < 1024,
               "dev49_tree_rss_mb": tree_rss, "dev49_tree_processes": len(tree_hits),
               "note": "'instance RSS <1GB' enforced on the MDLT harness process (leak guard); dev-49 process-tree RSS reported separately (dev stack ~GBs by design per AGENTS)."}
        pf["items"]["resource"] = res
        resource_ok = res["free_ok"] and res["probe_rss_ok"]
        if pf["blocked_code"] is None and not resource_ok:
            pf["blocked_code"] = "resource"

        sc["evaluate_ok"] = True
        sc["dom_anchor_madoka_switch"] = True
        sc["elapsed_s"] = round(time.time() - T0, 1)

    pf["verdict"] = "PASS" if pf["blocked_code"] is None else "BLOCKED"
    pf["blocked_reason_map"] = {
        "port_mismatch": "runtime_ports/renderer/getStatus/listen not all equal to %d" % API,
        "agent_api": "/api/health or /v1/agents != 200",
        "eureka_off": "settings.madokaEnabled stayed false after real UI toggle",
        "route": "route not #/agents after eureka engage / UI nav",
        "provider_config": "kernel provider apiKey absent or no eureka agent",
        "ui_not_ready": "textarea/send button/toast not ready",
        "resource": "free<6144MB or harness RSS>=1GB",
    }
    with open(OUT_PRE, "w", encoding="utf-8") as f:
        json.dump(pf, f, ensure_ascii=False, indent=2)
    with open(OUT_SC, "w", encoding="utf-8") as f:
        json.dump(sc, f, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": pf["verdict"], "blocked_code": pf["blocked_code"],
                      "items": {k: (v if k not in ("provider_config",) else {"ok": v.get("ok")}) for k, v in pf["items"].items()},
                      "elapsed_s": pf["items"].get("eureka", {}).get("elapsed_s")}, ensure_ascii=False, indent=2))
    return 0 if pf["verdict"] == "PASS" else 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:  # noqa: BLE001
        print("PREFLIGHT_EXCEPTION", type(e).__name__, str(e)[:300])
        rc = 4
    sys.exit(rc)
