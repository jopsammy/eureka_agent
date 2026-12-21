# -*- coding: utf-8 -*-
"""叶 T · MDLT 通道 B P0 preflight for ui_stop_idempotent_double / ui_stop_button_toggle.

只读前置门：实例归属 / 端口三源对账 / agent API / route+agents+madoka / provider(model=deepseek-flash) / 输入口 / 资源。
不注入、不点按、不重启、不清场。输出 preflight.json（argv[1] 绝对路径）。
退出码：0=P0 通过（可进 P1）；2=BLOCKED；3=器械/UNDECIDABLE。
"""
from __future__ import annotations
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

API = "http://127.0.0.1:23334"
KERNEL = "http://127.0.0.1:23336"
BRIDGE = "http://127.0.0.1:8770"
CDP = "http://127.0.0.1:9333"
RUNTIME_PORTS = r"D:\eureka_agent\test_reports\runtime_ports.json"


def http_json(url, headers=None, timeout=6):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode("utf-8", "replace"))


def http_status(url, headers=None, timeout=6):
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # noqa
        return f"ERR:{type(e).__name__}"


def tcp_open(port, host="127.0.0.1", timeout=1.5):
    import socket
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def read_api_key():
    for d in (r"C:\Users\jopsa\AppData\Roaming\EurekaAgentDev",
              r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev",
              r"C:\Users\jopsa\AppData\Roaming\EurekaAgent"):
        f = os.path.join(d, "api-server-config-cache.json")
        if os.path.isfile(f):
            try:
                j = json.load(open(f, encoding="utf-8"))
                if isinstance(j.get("apiKey"), str) and j["apiKey"].strip():
                    return j["apiKey"].strip(), f
            except Exception:
                pass
    return None, None


async def cdp_read():
    from pw_lib import pw_connect, ev
    res = {}
    async with pw_connect(do_prewarm=True) as w:
        page = w.page
        res["page_url"] = page.url
        js = r"""(() => {
          const qa=(s)=>Array.from(document.querySelectorAll(s));
          let madoka=null, src=null;
          try { const st = window.store && window.store.getState ? window.store.getState() : null;
                if (st && st.settings) { madoka = st.settings.madokaEnabled; src='window.store'; } } catch(e){}
          if (madoka===null) { try { const r = window.__reduxStore && window.__reduxStore.getState ? window.__reduxStore.getState() : null;
                if (r && r.settings) { madoka=r.settings.madokaEnabled; src='__reduxStore'; } } catch(e){} }
          return {
            hash: location.hash, href: location.href,
            textarea: qa('textarea').length,
            madokaEnabled: madoka, madoka_src: src,
            pause_icon: qa('svg.lucide-circle-pause').length,
            send_icon: qa('svg.lucide-send').length,
            body_head: (document.body?.innerText || '').slice(0,120),
          };
        })()"""
        try:
            res.update(await ev(page, js, timeout_ms=8000))
        except Exception as e:  # noqa
            res["eval_err"] = f"{type(e).__name__}: {e}"
    return res


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else None
    t0 = time.monotonic()
    pf = {"recipe_ids": ["ui_stop_idempotent_double", "ui_stop_button_toggle"], "phase": "P0",
          "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": {}}

    # target_identity / port_reconcile
    rp = {}
    try:
        rp = json.load(open(RUNTIME_PORTS, encoding="utf-8"))
    except Exception as e:  # noqa
        rp = {"__err__": str(e)}
    ports = rp.get("ports", {})
    listen = {p: tcp_open(p) for p in (5173, 9333, 23334, 23336, 8770)}
    kernel_health = http_status(KERNEL + "/healthz")
    try:
        _, bridge = http_json(BRIDGE + "/healthz")
        bridge_data = bridge.get("data", bridge)
    except Exception as e:  # noqa
        bridge_data = {"__err__": str(e)}
    bridge_kernel_url = bridge_data.get("kernelBaseUrl")
    pf["checks"]["target_identity"] = {
        "runtime_ports": rp,
        "listeners": listen,
        "kernel_healthz": kernel_health,
        "bridge_kernelBaseUrl": bridge_kernel_url,
        "bridge_kernelChannel": bridge_data.get("kernelChannel"),
        "ok": kernel_health == 200 and str(bridge_kernel_url or "").endswith(":23336") and listen[23336],
    }
    port_match = all(ports.get(k) == v for k, v in {"vite": 5173, "cdp": 9333, "api": 23334, "kernel": 23336, "bridge": 8770}.items())
    pf["checks"]["port_reconcile"] = {"runtime_ports_ports": ports, "listeners": listen,
                                      "ports_equal_actual": port_match, "ok": port_match}

    # agent_api + provider
    key, key_src = read_api_key()
    pf["checks"]["agent_api"] = {"health": http_status(API + "/health"), "key_source": key_src}
    if not key:
        pf["checks"]["agent_api"]["ok"] = False
        pf["checks"]["agent_api"]["blocked"] = "agent_api_key_missing"
        pf["checks"]["provider_model_input"] = {"ok": False, "blocked": "agent_api_key_missing"}
    else:
        agents_code = http_status(API + "/v1/agents", headers={"x-api-key": key})
        pf["checks"]["agent_api"]["v1_agents"] = agents_code
        pf["checks"]["agent_api"]["ok"] = agents_code == 200
        if agents_code == 200:
            try:
                _, body = http_json(API + "/v1/agents", headers={"x-api-key": key})
                alist = body.get("data", body) if isinstance(body, dict) else body
                eureka = None
                if isinstance(alist, list):
                    for a in alist:
                        if isinstance(a, dict) and (a.get("type") == "eureka" or a.get("name") == "eureka"):
                            eureka = a
                model = None
                if eureka:
                    model = eureka.get("model") or (eureka.get("config") or {}).get("model")
                pf["checks"]["provider_model_input"] = {"ok": bool(model) and "deepseek-flash" in str(model),
                                                        "model_id": model, "agent_model_bound": bool(model)}
            except Exception as e:  # noqa
                pf["checks"]["provider_model_input"] = {"ok": False, "err": str(e)}

    # resource
    try:
        import psutil
        vm = psutil.virtual_memory()
        avail_mb = round(vm.available / (1024 * 1024), 1)
        self_rss = round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        avail_mb, self_rss = None, None
    pf["checks"]["resource"] = {"avail_mb": avail_mb, "probe_rss_mb": self_rss,
                                "ok": (avail_mb is not None and avail_mb >= 6144 and (self_rss or 0) < 1024)}

    # route + input (CDP)
    try:
        import asyncio
        cdp = asyncio.run(cdp_read())
    except Exception as e:  # noqa
        cdp = {"__err__": f"{type(e).__name__}: {e}"}
    pf["checks"]["route_agents"] = {"cdp": cdp, "ok": isinstance(cdp, dict) and ("/agents" in str(cdp.get("href") or cdp.get("hash")))}
    pf["checks"]["provider_model_input"] = pf["checks"].get("provider_model_input", {})
    pf["checks"]["input_face"] = {"textarea": cdp.get("textarea") if isinstance(cdp, dict) else None,
                                  "ok": isinstance(cdp, dict) and (cdp.get("textarea") or 0) > 0}

    ok_all = all(v.get("ok") for v in pf["checks"].values())
    pf["ok"] = ok_all
    pf["verdict"] = "PASS" if ok_all else "BLOCKED"
    pf["elapsed_s"] = round(time.monotonic() - t0, 1)
    txt = json.dumps(pf, ensure_ascii=False, indent=2)
    print(txt)
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        open(out_path, "w", encoding="utf-8").write(txt)
    return 0 if ok_all else 2


if __name__ == "__main__":
    sys.exit(main())
