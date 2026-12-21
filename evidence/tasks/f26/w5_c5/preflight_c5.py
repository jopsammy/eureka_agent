# -*- coding: utf-8 -*-
"""W5-C5 preflight (MDLT v2) for dev-45 + eureka-state baseline snapshots.

No prompt injection. Eureka enabled via real UI toggle only.
Checks: instance/offset, port tri-source, agent API, eureka on, route, kernel+renderer
provider, input ready, resource. Captures baseline: kernel config summary (eureka /
three families / prompts / permission deny), kernel cwd, bridge health/counters,
agents list, eureka sessions, DOM inventory in eureka state, topicPosition.

Writes preflight.json / selfcheck.json / baseline.json.
Exit 0 = PASS, 3 = BLOCKED, 4 = exception/UNDECIDABLE.
"""
import asyncio
import json
import os
import sys
import time

import psutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c5lib as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PRE = os.path.join(HERE, "preflight.json")
OUT_SC = os.path.join(HERE, "selfcheck.json")
OUT_BASE = os.path.join(HERE, "baseline.json")
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-45.json"
EUREKA_WAIT_S = 70
T0 = time.time()


def ts():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def mem_free_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def dev_tree_rss_mb():
    total, hits = 0, []
    for p in psutil.process_iter(["pid", "name", "cmdline", "memory_info"]):
        try:
            cl = " ".join(p.info.get("cmdline") or [])
            if ("out-offset-45" in cl) or (L.TAG in cl):
                rss = p.info["memory_info"].rss if p.info.get("memory_info") else 0
                total += rss
                hits.append({"pid": p.info["pid"], "name": p.info.get("name"), "rss_mb": round(rss / 1048576, 1)})
        except Exception:
            pass
    return round(total / 1048576, 1), hits


async def main():
    pf = {"phase": "preflight", "asOf": ts(), "tag": L.TAG, "offset": L.OFFSET,
          "items": {}, "verdict": None, "blocked_code": None}
    sc = {"asOf": ts(), "tag": L.TAG}
    base = {"asOf": ts()}
    c = None
    ws = None
    try:
        L.progress("connect")
        c, ws = await asyncio.wait_for(L.connect(), timeout=20)
        sc["connect"] = "ok"
        L.progress("connected")
        page_state = await c.js(L.STATE_EXPR)
        sc["page"] = {"hash": page_state.get("hash"), "madoka": page_state.get("madoka"),
                      "madokaAnchorCount": page_state.get("madokaAnchorCount")}

        # 0) instance tag / offset
        try:
            rp = json.load(open(RP, "r", encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            rp = {"_err": str(e)}
        inst_ok = (isinstance(rp, dict) and rp.get("instanceTag") == L.TAG and rp.get("spectrumOffset") == L.OFFSET)
        pf["items"]["instance"] = {"runtime_ports": rp, "instanceTag_ok": inst_ok}
        if not inst_ok:
            pf["blocked_code"] = "instance_mismatch"

        # 1) port tri-source
        st = await c.js("""(async () => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          let status=null; try { status = await window.api.apiServer.getStatus(); } catch(e){ status={err:String(e)}; }
          return { renderer_apiPort: s ? s.runtime.apiServerActualPort : null, getStatus: status };
        })()""")
        rp_api = (rp.get("ports") or {}).get("api") if isinstance(rp, dict) else None
        gs = st.get("getStatus") or {}
        main_port = (gs.get("config") or {}).get("port") if isinstance(gs.get("config"), dict) else gs.get("port")
        actual_owner = L.listen_owner(L.API)
        port_ok = (rp_api == L.API and st.get("renderer_apiPort") == L.API and main_port == L.API and len(actual_owner) > 0)
        pf["items"]["port_reconcile"] = {
            "runtime_ports_api": rp_api, "renderer_apiServerActualPort": st.get("renderer_apiPort"),
            "main_getStatus_config_port": main_port, "actual_listen_owners": actual_owner,
            "all_equal": port_ok, "getStatus_running": gs.get("running") if isinstance(gs, dict) else None}
        if pf["blocked_code"] is None and not port_ok:
            pf["blocked_code"] = "port_mismatch"

        # 2) agent API
        api_key = (gs.get("config") or {}).get("apiKey") if isinstance(gs.get("config"), dict) else ""
        api_probe = {}
        for path in ("/health", "/api/health"):
            try:
                import urllib.request
                r = urllib.request.urlopen("http://127.0.0.1:%d%s" % (L.API, path), timeout=5)
                api_probe[path] = {"status": r.status, "body_head": r.read(200).decode("utf-8", "replace")}
            except Exception as e:  # noqa: BLE001
                api_probe[path] = {"status": None, "error": str(e)[:160]}
        try:
            agents_body = L.api_json("/v1/agents")
            api_probe["/v1/agents"] = {"status": 200, "count": len(agents_body.get("data") or [])}
        except Exception as e:  # noqa: BLE001
            agents_body = None
            api_probe["/v1/agents"] = {"status": None, "error": str(e)[:160]}
        pf["items"]["agent_api"] = api_probe
        api_ok = (api_probe.get("/health", {}).get("status") == 200 and
                  api_probe.get("/v1/agents", {}).get("status") == 200)
        if pf["blocked_code"] is None and not api_ok:
            pf["blocked_code"] = "agent_api"

        # 3) eureka via real UI
        before = await c.js(L.STATE_EXPR)
        L.progress("eureka_toggle_start", madoka=before.get("madoka"))
        eu = {"before": {k: before.get(k) for k in ("madoka", "phase", "tier", "hash", "madokaEnabled")},
              "clicked": False, "method": None, "after": None, "elapsed_s": None}
        if not before.get("madokaEnabled"):
            t_click = time.time()
            click_res = await c.js("""() => {
              const candidates = Array.from(document.querySelectorAll('[data-madoka-switch]'));
              const sw = candidates.find(e=>e.offsetParent!==null) || candidates[0];
              if (!sw) return {found:false};
              const t = sw.querySelector('[role="switch"]') || sw;
              t.click();
              return {found:true, tag:t.tagName, role:t.getAttribute('role')};
            }""")
            eu["clicked"] = bool(click_res.get("found"))
            eu["method"] = "ui_click[data-madoka-switch]"
            while time.time() - t_click < EUREKA_WAIT_S:
                cur = await c.js(L.STATE_EXPR)
                eu["after"] = {k: cur.get(k) for k in ("madoka", "phase", "tier", "hash", "madokaEnabled", "toast")}
                if cur.get("madokaEnabled") and "/agents" in (cur.get("hash") or ""):
                    break
                if (cur.get("toast") or cur.get("phase") == "error") and (time.time() - t_click) > 8:
                    break
                await asyncio.sleep(1.0)
            eu["elapsed_s"] = round(time.time() - t_click, 1)
        else:
            eu["method"] = "already_on"
            eu["after"] = {k: before.get(k) for k in ("madoka", "phase", "tier", "hash", "madokaEnabled")}
        pf["items"]["eureka"] = eu
        eureka_on = bool((eu.get("after") or {}).get("madokaEnabled"))
        if pf["blocked_code"] is None and not eureka_on:
            pf["blocked_code"] = "eureka_off"

        # 4) route
        route = await c.js("(() => ({hash: location.hash, url: location.href}))()")
        L.progress("eureka_done", madoka=(eu.get("after") or {}).get("madoka"), hash=(eu.get("after") or {}).get("hash"))
        if eureka_on and "/agents" not in (route.get("hash") or ""):
            await c.js("(() => { if(location.hash!=='#/agents') location.hash='#/agents'; return location.hash; })()")
            for _ in range(10):
                await asyncio.sleep(1.0)
                route = await c.js("(() => ({hash: location.hash, url: location.href}))()")
                if "/agents" in (route.get("hash") or ""):
                    break
        pf["items"]["route"] = route
        route_ok = "/agents" in (route.get("hash") or "")
        if pf["blocked_code"] is None and not route_ok:
            pf["blocked_code"] = "route"

        # 5) kernel config / provider / three families
        L.progress("route", hash=route.get("hash"))
        kcfg = L.kernel_cfg()
        ksum = L.kernel_cfg_summary(kcfg)
        eureka_agents = [a for a in (L.agents_list() or []) if isinstance(a, dict) and a.get("type") == "eureka"]
        prov_ok = bool(ksum["eureka"]["present"] and ksum["eureka"]["prompt_len"] > 0 and eureka_agents)
        pf["items"]["provider_config"] = {"kernel_summary": ksum, "eureka_agents": eureka_agents, "ok": prov_ok}
        if pf["blocked_code"] is None and not prov_ok:
            pf["blocked_code"] = "provider_config"

        # 5b) renderer/chatbox provider (deepseek key + model)
        L.progress("kernel_cfg", eureka_prompt_len=ksum["eureka"]["prompt_len"])
        rprov = await c.js(r"""(() => {
          try {
            const s = window.store.getState();
            const src = (s.llm && (s.llm.providers || s.llm.provider)) || s.providers || [];
            const arr = Array.isArray(src) ? src : Object.values(src || {});
            const d = arr.find(p => p && p.id === 'deepseek');
            return d ? {id:d.id, enabled:d.enabled!==false, hasKey: !!(d.apiKey && String(d.apiKey).length),
              models:(d.models||[]).map(m=>m.id)} : null;
          } catch (e) { return {err:String(e)}; }
        })()""")
        chat_ok = bool(isinstance(rprov, dict) and rprov.get("hasKey") and rprov.get("enabled") and
                       ("deepseek-flash" in (rprov.get("models") or []) or (rprov.get("models") or [])))
        pf["items"]["renderer_chat_provider"] = {"snapshot": rprov, "ok": chat_ok}
        if pf["blocked_code"] is None and not chat_ok:
            pf["blocked_code"] = "renderer_chat_provider"

        # 6) input (home or agents textarea)
        ui = await c.js("""(() => {
          const tas = [...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null);
          const main = tas.find(t=>/输入消息|Enter|message|Send|发送/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          return { textareas_visible: tas.length, has_main_textarea: !!main,
            main_placeholder: main ? main.getAttribute('placeholder') : null,
            toast_error: [...document.querySelectorAll('.ant-message-notice-error, .ant-notification-notice-error')].filter(e=>e.offsetParent!==null).map(e=>e.innerText.slice(0,120)),
            hash: location.hash };
        })()""")
        pf["items"]["input"] = ui
        input_ok = bool(ui.get("has_main_textarea") and ui.get("textareas_visible", 0) > 0 and not ui.get("toast_error"))
        if pf["blocked_code"] is None and not input_ok:
            pf["blocked_code"] = "ui_not_ready"

        # 7) resource
        L.progress("input", ok=input_ok)
        tree_rss, tree_hits = dev_tree_rss_mb()
        probe_rss = round(psutil.Process().memory_info().rss / 1048576, 1)
        free = mem_free_mb()
        res = {"free_mb": free, "free_ok": free >= 6144, "probe_rss_mb": probe_rss,
               "probe_rss_ok": probe_rss < 1024, "dev45_tree_rss_mb": tree_rss,
               "dev45_tree_processes": len(tree_hits)}
        pf["items"]["resource"] = res
        if pf["blocked_code"] is None and not (res["free_ok"] and res["probe_rss_ok"]):
            pf["blocked_code"] = "resource"

        # ---- baseline snapshots (eureka state) ----
        L.progress("resource", free_mb=free, probe_rss_mb=probe_rss)
        inv = await c.js(L.INVENTORY_EXPR)
        base["kernel_config_summary"] = ksum
        base["kernel_cwd"] = L.kernel_cwd()
        base["bridge_healthz"] = L.bridge_json("/healthz")
        base["agents"] = L.agents_list()
        eureka_agent_id = eureka_agents[0]["id"] if eureka_agents else "agent_1793974932418_72luwl29r"
        base["eureka_agent_id"] = eureka_agent_id
        base["eureka_sessions"] = L.list_sessions(eureka_agent_id)
        base["agents_db"] = L.agents_db_counts()
        base["owners"] = L.owners()
        base["inventory_eureka"] = inv
        base["state_eureka"] = await c.js(L.STATE_EXPR)

        sc["evaluate_ok"] = True
        sc["elapsed_s"] = round(time.time() - T0, 1)
        sc["inventory_count_keys"] = inv.get("counts") if isinstance(inv, dict) else None
    finally:
        if c:
            try:
                await c.shot(L.OUTROOT / "preflight_eureka.png")
            except Exception:
                pass
            await c.close()
        if ws:
            try:
                await ws.close()
            except Exception:
                pass
        sc["wall_s"] = round(time.time() - T0, 1)

    pf["verdict"] = "PASS" if pf["blocked_code"] is None else "BLOCKED"
    pf["blocked_reason_map"] = {
        "instance_mismatch": "runtime_ports_dev-45.json instanceTag/offset mismatch",
        "port_mismatch": "port tri-source not all equal",
        "agent_api": "/health or /v1/agents != 200",
        "eureka_off": "settings.madokaEnabled stayed false after real UI toggle",
        "route": "route not #/agents",
        "provider_config": "kernel config missing agent.eureka/prompt or no eureka agent",
        "renderer_chat_provider": "renderer deepseek provider key/enabled/models missing",
        "ui_not_ready": "textarea not ready or error toast",
        "resource": "free<6144MB or harness RSS>=1GB"}
    with open(OUT_PRE, "w", encoding="utf-8") as f:
        json.dump(pf, f, ensure_ascii=False, indent=2)
    with open(OUT_SC, "w", encoding="utf-8") as f:
        json.dump(sc, f, ensure_ascii=False, indent=2)
    with open(OUT_BASE, "w", encoding="utf-8") as f:
        json.dump(base, f, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": pf["verdict"], "blocked_code": pf["blocked_code"],
                      "inventory": (base.get("inventory_eureka") or {}).get("counts"),
                      "elapsed_s": round(time.time() - T0, 1)}, ensure_ascii=False, indent=2))
    return 0 if pf["verdict"] == "PASS" else 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:  # noqa: BLE001
        print("PREFLIGHT_EXCEPTION", type(e).__name__, str(e)[:300])
        rc = 4
    sys.exit(rc)
