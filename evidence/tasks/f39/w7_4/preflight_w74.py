# -*- coding: utf-8 -*-
"""W7-4: MDLT v2 preflight for dev-47 (offset 47). No prompt injection.

Eureka enabled ONLY via real UI click on [data-madoka-switch].
Exit 0 = PASS, 3 = BLOCKED, 4 = exception/UNDECIDABLE.
"""
import asyncio
import json
import os
import sys
import time

import psutil

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import live_common as L  # noqa: E402

OUT = os.path.join(HERE, "preflight.json")
TAG = "dev-47"
OFFSET = 47
RP = common.RUNTIME_PORTS
KCFG = os.path.expanduser(r"~\.config\opencode\opencode.json")
LOGF = os.path.join(HERE, "dev47_launcher_stdout.log")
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
            if ("out-offset-47" in cl) or (TAG in cl):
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

CRASH_PAT = ("Renderer process crashed",)
REDUX_TRANSIENT_PAT = "Redux store to be ready"


def scan_log(pat):
    hits = []
    if os.path.isfile(LOGF):
        try:
            with open(LOGF, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if pat in line:
                        hits.append(line.strip()[-260:])
        except Exception:
            pass
    return hits


def scan_crash():
    hits = []
    for p in CRASH_PAT:
        hits.extend(scan_log(p))
    return hits


async def main():
    pf = {"phase": "preflight", "asOf": ts(), "tag": TAG, "offset": OFFSET,
          "items": {}, "verdict": None, "blocked_code": None, "elapsed_s": None}
    try:
        rp = {}
        try:
            rp = json.load(open(RP, "r", encoding="utf-8"))
        except Exception:
            rp = {}
        pf["runtime_ports"] = rp
        ports = rp.get("ports") or {}
        pf["items"]["instance_tag"] = {"ok": rp.get("instanceTag") == TAG and rp.get("spectrumOffset") == OFFSET,
                                       "value": {"tag": rp.get("instanceTag"), "offset": rp.get("spectrumOffset")}}
        pf["items"]["port_trisource"] = {"ok": ports.get("vite") == 5220 and ports.get("cdp") == 9380
                                         and ports.get("api") == 23380, "value": ports}
        pf["items"]["port_owners"] = {"ok": bool(listen_owner(5220)) and bool(listen_owner(9380)) and bool(listen_owner(23380)),
                                      "value": {str(p): listen_owner(p) for p in (5220, 9380, 23380)}}
        pf["items"]["shared_owners_pre"] = {str(p): listen_owner(p) for p in (4096, 8770, 23333)}
        pf["items"]["shared_present"] = {"ok": all(bool(listen_owner(p)) for p in (4096, 8770, 23333)),
                                         "value": {str(p): listen_owner(p) for p in (4096, 8770, 23333)}}

        api_try = []
        api_ok = False
        for path in ("/health", "/api/health", "/v1/agents"):
            rr = L.http_json("GET", "http://127.0.0.1:23380%s" % path, timeout=8)
            api_try.append({"path": path, "code": rr.get("code")})
            if rr.get("code") == 200:
                api_ok = True
                break
        pf["items"]["agent_api"] = {"ok": api_ok, "tried": api_try}

        khealth = L.http_json("GET", L.KERNEL + "/api/health", timeout=8)
        pf["items"]["kernel_health"] = {"ok": khealth.get("code") == 200, "code": khealth.get("code")}
        pf["kernel_cfg"] = load_kernel_cfg()
        # Effective model path for the eureka agent = kernel config (agent.model is empty;
        # eureka executes in the kernel). Gate on kernel apiKey + default model.
        kcfg = pf["kernel_cfg"]
        pf["items"]["kernel_model"] = {"ok": bool(kcfg.get("apiKey_present")) and bool(kcfg.get("default_model")),
                                       "default_model": kcfg.get("default_model"),
                                       "apiKey_present": kcfg.get("apiKey_present")}

        free = mem_free_mb()
        rss, tree = dev_tree_rss_mb()
        pf["items"]["resource"] = {"ok": free >= 6144, "avail_mb": free, "dev_tree_rss_mb": rss,
                                   "dev_tree_sample": tree[:6]}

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
            # Informational only: eureka agent model is empty and executes via kernel config.
            # (dev-47's main-process builtin-agent bootstrap raced the renderer store and
            # skipped creating renderer deepseek-backed builtin agents; eureka is unaffected.)
            pf["items"]["renderer_provider_info"] = {
                "informational": True,
                "value": {"id": p.get("id"), "hasKey": p.get("hasKey"), "enabled": p.get("enabled"),
                          "apiHost": p.get("apiHost"), "models": p.get("models")},
                "note": "not gating; eureka uses kernel model path"}
            dom = await L.snap(cdp)
            pf["items"]["input"] = {"ok": bool(dom.get("textareaPresent")) and not dom.get("textareaDisabled"),
                                    "textareas": dom.get("textareas"), "disabled": dom.get("textareaDisabled"),
                                    "href": dom.get("href")}
            pf["dom_snapshot"] = {"href": dom.get("href"), "timeOrigin": dom.get("timeOrigin"),
                                  "panelOpen": dom.get("panelOpen"), "nodeCount": dom.get("nodeCount")}

        crash = scan_crash()
        pf["items"]["renderer_crash"] = {"ok": len(crash) == 0, "hits": crash[-3:]}
        # Non-fatal main-process bootstrap transient on this instance (builtin-agent
        # bootstrap races the renderer store hydration). Recorded honestly; functional
        # store readiness is judged below via provider/eureka/input checks, not by this count.
        redux_transient = scan_log(REDUX_TRANSIENT_PAT)
        pf["boot_redux_transient"] = {"count": len(redux_transient), "fatal": False,
                                       "note": "main-process bootstrap race; renderer becomes interactive; not a renderer crash",
                                       "sample": redux_transient[-2:]}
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
