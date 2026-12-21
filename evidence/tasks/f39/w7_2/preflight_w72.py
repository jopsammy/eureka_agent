# -*- coding: utf-8 -*-
"""W7-2 f39 W1 residual: MDLT v2 preflight for dev-45 (offset 45).

No prompt injection. Eureka enabled ONLY via real UI click on [data-madoka-switch].
Checks: instance tag/offset, port tri-source, agent API, eureka, route, kernel health,
renderer provider (deepseek + key + model), input readiness, resource, zero renderer crash.
Writes preflight.json. Exit 0 = PASS, 3 = BLOCKED, 4 = exception/UNDECIDABLE.
"""
import asyncio
import json
import os
import sys
import time

import psutil

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = r"D:\eureka_agent\test_reports\f39\w7\live_20261105"
sys.path.insert(0, LIVE)
import live_common as L  # noqa: E402

OUT = os.path.join(HERE, "preflight.json")
TAG = "dev-45"
OFFSET = 45
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-45.json"
KCFG = os.path.expanduser(r"~\.config\opencode\opencode.json")
LOGF = os.path.join(HERE, "dev45_launcher_stdout.log")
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

CRASH_PAT = ("Renderer process crashed", "Redux store to be ready")


def scan_crash():
    hits = []
    if os.path.isfile(LOGF):
        try:
            with open(LOGF, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if any(p in line for p in CRASH_PAT):
                        hits.append(line.strip()[-260:])
        except Exception:
            pass
    return hits


async def main():
    pf = {"phase": "preflight", "asOf": ts(), "tag": TAG, "offset": OFFSET,
          "items": {}, "verdict": None, "blocked_code": None,
          "elapsed_s": None}
    try:
        # runtime ports projection
        rp = {}
        try:
            rp = json.load(open(RP, "r", encoding="utf-8"))
        except Exception:
            rp = {}
        pf["runtime_ports"] = rp
        ports = rp.get("ports") or {}
        pf["items"]["instance_tag"] = {"ok": rp.get("instanceTag") == TAG and rp.get("spectrumOffset") == OFFSET,
                                       "value": {"tag": rp.get("instanceTag"), "offset": rp.get("spectrumOffset")}}
        pf["items"]["port_trisource"] = {"ok": ports.get("vite") == 5218 and ports.get("cdp") == 9378
                                         and ports.get("api") == 23378, "value": ports}
        pf["items"]["port_owners"] = {"ok": bool(listen_owner(5218)) and bool(listen_owner(9378)) and bool(listen_owner(23378)),
                                      "value": {str(p): listen_owner(p) for p in (5218, 9378, 23378)}}
        pf["items"]["shared_owners_pre"] = {str(p): listen_owner(p) for p in (4096, 8770, 23333)}

        # agent API (/health || /api/health || /v1/agents must be 200)
        api_try = []
        api_ok = False
        for path in ("/health", "/api/health", "/v1/agents"):
            rr = L.http_json("GET", "http://127.0.0.1:23378%s" % path, timeout=8)
            api_try.append({"path": path, "code": rr.get("code")})
            if rr.get("code") == 200:
                api_ok = True
                break
        pf["items"]["agent_api"] = {"ok": api_ok, "tried": api_try}

        # kernel health + status
        khealth = L.http_json("GET", L.KERNEL + "/api/health", timeout=8)
        pf["items"]["kernel_health"] = {"ok": khealth.get("code") == 200, "code": khealth.get("code")}
        pf["kernel_cfg"] = load_kernel_cfg()

        # resource
        free = mem_free_mb()
        rss, tree = dev_tree_rss_mb()
        pf["items"]["resource"] = {"ok": free >= 6144, "avail_mb": free, "dev_tree_rss_mb": rss,
                                   "dev_tree_sample": tree[:6]}

        # CDP: eureka + route + provider + input
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            pf["items"]["route_agents"] = {"ok": bool(agents.get("ok")), "value": agents}
            eu = await L.ensure_madoka_eureka(cdp, 120)
            pf["items"]["eureka"] = {"ok": bool(eu.get("ok")), "clicked": eu.get("clicked"),
                                     "state": (eu.get("after") or {}).get("state"),
                                     "phase": (eu.get("after") or {}).get("phase")}
            prov = await cdp.eval(CHAT_PROVIDER_EXPR) or {}
            pf["renderer_provider"] = prov
            p = prov.get("provider") or {}
            pf["items"]["provider"] = {"ok": bool(p.get("hasKey")) and p.get("enabled") is not False and bool(p.get("models")),
                                       "value": {"id": p.get("id"), "hasKey": p.get("hasKey"), "enabled": p.get("enabled"),
                                                 "apiHost": p.get("apiHost"), "models": p.get("models")}}
            dom = await L.snap(cdp)
            pf["items"]["input"] = {"ok": bool(dom.get("textareaPresent")) and not dom.get("textareaDisabled"),
                                    "textareas": dom.get("textareas"), "disabled": dom.get("textareaDisabled"),
                                    "href": dom.get("href")}
            pf["dom_snapshot"] = {"href": dom.get("href"), "timeOrigin": dom.get("timeOrigin"),
                                  "panelOpen": dom.get("panelOpen"), "nodeCount": dom.get("nodeCount")}

        # crash scan
        crash = scan_crash()
        pf["items"]["renderer_crash"] = {"ok": len(crash) == 0, "hits": crash[-3:]}
        pf["items"]["log_age_s"] = round(time.time() - os.path.getmtime(LOGF), 1) if os.path.isfile(LOGF) else None

        ok = all(bool(v.get("ok")) for k, v in pf["items"].items() if isinstance(v, dict) and "ok" in v)
        pf["verdict"] = "PASS" if ok else "BLOCKED"
        if not ok:
            pf["blocked_code"] = ",".join([k for k, v in pf["items"].items()
                                           if isinstance(v, dict) and "ok" in v and not v.get("ok")])
        pf["elapsed_s"] = round(time.time() - T0, 2)
        return 0 if ok else 3
    except Exception as exc:  # noqa: BLE001
        pf["verdict"] = "UNDECIDABLE"
        pf["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        pf["elapsed_s"] = round(time.time() - T0, 2)
        return 4
    finally:
        try:
            with open(OUT, "w", encoding="utf-8") as fh:
                json.dump(pf, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass
        print(json.dumps({"verdict": pf.get("verdict"), "blocked_code": pf.get("blocked_code"),
                          "elapsed_s": pf.get("elapsed_s")}, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
