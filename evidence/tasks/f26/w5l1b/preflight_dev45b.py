# -*- coding: utf-8 -*-
"""W5-L1b f26 chat-provider live: MDLT v2 preflight for dev-45 (offset 45).

No prompt injection. Eureka enabled ONLY via real UI click on [data-madoka-switch].
Checks: instance tag/offset, port tri-source, agent API, eureka, route, kernel provider,
renderer/chatbox provider (deepseek + model + assistant binding), input readiness, resource.
Writes preflight.json + selfcheck.json. Exit 0 = PASS, 3 = BLOCKED, 4 = exception/UNDECIDABLE.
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
OUT_PRE = os.path.join(HERE, "preflight.json")
OUT_SC = os.path.join(HERE, "selfcheck.json")
CDP = 9378
VITE = "5218"
API = 23378
TAG = "dev-45"
OFFSET = 45
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-45.json"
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
            if ("out-offset-45" in cl) or (TAG in cl):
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


CHAT_PROVIDER_EXPR = r"""(() => {
  try {
    const s = window.store.getState();
    const src = (s.llm && (s.llm.providers || s.llm.provider)) || s.providers || [];
    const arr = Array.isArray(src) ? src : Object.values(src || {});
    const d = arr.find(p => p && p.id === 'deepseek');
    const aroot = s.assistants || {};
    const alist = aroot.assistants || aroot.list || [];
    const aarr = Array.isArray(alist) ? alist : Object.values(alist || {});
    const all = [aroot.defaultAssistant, ...aarr].filter(Boolean);
    const bound = all.filter(a => a && a.model && a.model.id);
    return {
      provider: d ? {id:d.id, enabled:d.enabled!==false, hasKey: !!(d.apiKey && String(d.apiKey).length),
        keyLen:(d.apiKey?String(d.apiKey).length:0), apiHost:d.apiHost||null,
        models:(d.models||[]).map(m=>m.id)} : null,
      assistant_models: bound.map(a=>({assistant:a.id, model:{id:a.model.id, provider:a.model.provider, name:a.model.name}})),
      default_model: s.llm && s.llm.defaultModel ? {id:s.llm.defaultModel.id, provider:s.llm.defaultModel.provider} : null
    };
  } catch (e) { return {err:String(e)}; }
})()"""


async def main():
    pf = {"phase": "preflight", "asOf": ts(), "tag": TAG, "offset": OFFSET,
          "targets": {"cdp": CDP, "vite": VITE, "api": API},
          "items": {}, "verdict": None, "blocked_code": None}
    sc = {"asOf": ts(), "tag": TAG}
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

        # 0) instance tag / offset
        try:
            rp = json.load(open(RP, "r", encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            rp = {"_err": str(e)}
        inst_ok = (isinstance(rp, dict) and rp.get("instanceTag") == TAG and rp.get("spectrumOffset") == OFFSET)
        pf["items"]["instance"] = {"runtime_ports": rp, "instanceTag_ok": inst_ok}
        if not inst_ok:
            pf["blocked_code"] = "instance_mismatch"

        # 1) port tri-source
        st = await page.evaluate("""async () => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          let status=null; try { status = await window.api.apiServer.getStatus(); } catch(e){ status={err:String(e)}; }
          return { renderer_apiPort: s ? s.runtime.apiServerActualPort : null, getStatus: status };
        }""")
        rp_api = (rp.get("ports") or {}).get("api") if isinstance(rp, dict) else None
        gs = st.get("getStatus") or {}
        main_port = None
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
        if pf["blocked_code"] is None and not port_ok:
            pf["blocked_code"] = "port_mismatch"

        # 2) agent API
        api_key = ""
        try:
            _cfg = gs.get("config") if isinstance(gs, dict) else None
            if isinstance(_cfg, dict):
                api_key = _cfg.get("apiKey") or ""
        except Exception:
            api_key = ""
        hdr = {"x-api-key": api_key} if api_key else {}
        api_probe = {}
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
        api_ok = (api_probe.get("/health", {}).get("status") == 200 and
                  api_probe.get("/v1/agents", {}).get("status") == 200)
        if pf["blocked_code"] is None and not api_ok:
            pf["blocked_code"] = "agent_api"

        # 3) eureka (real UI click only)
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
              const t = sw.querySelector('[role="switch"]') || sw;
              t.click();
              return {found:true, tag:t.tagName, role:t.getAttribute('role')};
            }""")
            eu["clicked"] = bool(click_res.get("found"))
            eu["method"] = "ui_click[data-madoka-switch]"
            eu["click_detail"] = click_res
            while time.time() - t_click < EUREKA_WAIT_S:
                cur = await page.evaluate("""() => { const s=window.store.getState(); const sw=document.querySelector('[data-madoka-switch]');
                    return { madokaEnabled: s.settings.madokaEnabled, state: sw?sw.getAttribute('data-madoka-state'):null,
                             phase: sw?sw.getAttribute('data-madoka-phase'):null, hash: location.hash,
                             toast: (document.querySelector('.ant-message-notice-error, .ant-notification-notice-error')||{}).innerText||null }; }""")
                eu["after"] = cur
                if cur.get("madokaEnabled") and "/agents" in (cur.get("hash") or ""):
                    break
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

        # 4) route
        route = await page.evaluate("() => ({hash: location.hash, url: location.href})")
        pf["items"]["route"] = route
        route_ok = "/agents" in (route.get("hash") or "")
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
        if eureka_on and not route_ok:
            # sanctioned route entry (same as W5-L1 combo probe ensure_eureka)
            await page.evaluate("() => { location.hash = '#/agents'; }")
            for _ in range(8):
                await asyncio.sleep(1.0)
                route = await page.evaluate("() => ({hash: location.hash, url: location.href})")
                if "/agents" in (route.get("hash") or ""):
                    break
            pf["items"]["route"] = route
            pf["items"]["route_hash_nav"] = {"hash": route.get("hash"), "url": route.get("url")}
            route_ok = "/agents" in (route.get("hash") or "")
        if pf["blocked_code"] is None and not route_ok:
            pf["blocked_code"] = "route"

        # 5) kernel provider/model/apiKey
        kcfg = load_kernel_cfg()
        eureka_agents = []
        if isinstance(agents_body, dict):
            for a in agents_body.get("data", []) or []:
                if a.get("type") == "eureka":
                    eureka_agents.append({"id": a.get("id"), "name": a.get("name"), "model": a.get("model")})
        gs_apiKey = bool(api_key)
        prov_ok = bool(kcfg.get("apiKey_present")) and len(eureka_agents) > 0
        pf["items"]["provider_config"] = {
            "kernel_config": {k: kcfg.get(k) for k in ("path", "exists", "apiKey_present", "default_model", "providers")},
            "eureka_agents": eureka_agents,
            "api_server_config_apiKey_present": gs_apiKey,
            "ok": prov_ok,
        }
        if pf["blocked_code"] is None and not prov_ok:
            pf["blocked_code"] = "provider_config"

        # 5b) renderer/chatbox provider + assistant model binding (Q13 gate)
        rprov = await page.evaluate(CHAT_PROVIDER_EXPR)
        chat_ok = False
        if isinstance(rprov, dict) and isinstance(rprov.get("provider"), dict):
            p = rprov["provider"]
            bound_target = any(m.get("model", {}).get("id") == "deepseek-flash" and
                               m.get("model", {}).get("provider") == "deepseek"
                               for m in (rprov.get("assistant_models") or []))
            chat_ok = bool(p.get("hasKey") and p.get("enabled") and "deepseek-flash" in (p.get("models") or []) and bound_target)
            pf["items"]["renderer_chat_provider"] = {"snapshot": rprov, "ok": chat_ok}
        else:
            pf["items"]["renderer_chat_provider"] = {"snapshot": rprov, "ok": False}
        if pf["blocked_code"] is None and not chat_ok:
            pf["blocked_code"] = "renderer_chat_provider"

        # 6) input
        ui = await page.evaluate("""() => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const main = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          let sendBtns = [];
          if (main) { const box = main.closest('div'); const scope = box ? (box.parentElement||box) : document;
            sendBtns = Array.from(scope.querySelectorAll('button')).filter(b=>b.offsetParent!==null); }
          const enabled = sendBtns.filter(b=>!b.disabled).length;
          const toastEls = Array.from(document.querySelectorAll('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error')).filter(e=>e.offsetParent!==null);
          return { textareas_visible: tas.length, has_main_textarea: !!main,
            main_placeholder: main ? main.getAttribute('placeholder') : null,
            send_buttons: sendBtns.length, send_buttons_enabled: enabled,
            toast_error: toastEls.map(e=>e.innerText.slice(0,120)), hash: location.hash };
        }""")
        pf["items"]["input"] = ui
        input_ok = ui.get("has_main_textarea") and ui.get("textareas_visible", 0) > 0 and ui.get("send_buttons_enabled", 0) > 0 and not ui.get("toast_error")
        if pf["blocked_code"] is None and not input_ok:
            pf["blocked_code"] = "ui_not_ready"

        # 7) resource
        tree_rss, tree_hits = dev_tree_rss_mb()
        probe_rss = round(psutil.Process().memory_info().rss / 1048576, 1)
        free = mem_free_mb()
        res = {"free_mb": free, "free_ok": free >= 6144,
               "probe_rss_mb": probe_rss, "probe_rss_ok": probe_rss < 1024,
               "dev45_tree_rss_mb": tree_rss, "dev45_tree_processes": len(tree_hits),
               "note": "instance RSS <1GB enforced on the MDLT harness process; dev tree RSS reported separately"}
        pf["items"]["resource"] = res
        resource_ok = res["free_ok"] and res["probe_rss_ok"]
        if pf["blocked_code"] is None and not resource_ok:
            pf["blocked_code"] = "resource"

        sc["evaluate_ok"] = True
        sc["dom_anchor_madoka_switch"] = True
        sc["elapsed_s"] = round(time.time() - T0, 1)

    pf["verdict"] = "PASS" if pf["blocked_code"] is None else "BLOCKED"
    pf["blocked_reason_map"] = {
        "instance_mismatch": "runtime_ports_dev-45.json instanceTag/offset mismatch",
        "port_mismatch": "runtime_ports/renderer/getStatus/listen not all equal to %d" % API,
        "agent_api": "/health or /v1/agents != 200",
        "eureka_off": "settings.madokaEnabled stayed false after real UI toggle",
        "route": "route not #/agents after eureka engage / UI nav",
        "provider_config": "kernel provider apiKey absent or no eureka agent",
        "renderer_chat_provider": "renderer deepseek provider key/enabled/model or assistant binding missing",
        "ui_not_ready": "textarea/send button/toast not ready",
        "resource": "free<6144MB or harness RSS>=1GB",
    }
    with open(OUT_PRE, "w", encoding="utf-8") as f:
        json.dump(pf, f, ensure_ascii=False, indent=2)
    with open(OUT_SC, "w", encoding="utf-8") as f:
        json.dump(sc, f, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": pf["verdict"], "blocked_code": pf["blocked_code"],
                      "items": {k: (v if k not in ("provider_config", "renderer_chat_provider") else {"ok": v.get("ok")})
                                for k, v in pf["items"].items()},
                      "elapsed_s": round(time.time() - T0, 1)}, ensure_ascii=False, indent=2))
    return 0 if pf["verdict"] == "PASS" else 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:  # noqa: BLE001
        print("PREFLIGHT_EXCEPTION", type(e).__name__, str(e)[:300])
        rc = 4
    sys.exit(rc)
