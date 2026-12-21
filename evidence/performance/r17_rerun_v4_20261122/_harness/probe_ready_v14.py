# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FRESH-RUN (B, correction): read-only ready/binding re-probe.

Why this file exists: the first boot probe (boot_observe_v14.py) queried
`/v1/agents` on the KERNEL port (23342) -> HTTP 404, and read `/json/list`
before the SPA had routed to `#/agents` (fresh userData opens at `/`). Both are
probe-placement mistakes, not product facts. This probe corrects them READ-ONLY:

  * agent API lives on the eureka API server (api port 23403), auth header
    `x-api-key` from `<userData>/api-server-config-cache.json` (never printed).
  * route: `ensure_agents` semantics = `location.hash='#/agents'` (the same step
    every stop_pilot case performs), then read `/json/list` + in-page href.

Writes: runs/_BOOT_V14/{ready_probes_v14.json,model_binding_v14.json}
"""
import asyncio
import json
import os
import sys
import urllib.request

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
R17_HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for p in (R17_HARNESS, os.path.join(V4, "_harness")):
    if p not in sys.path:
        sys.path.insert(0, p)

OUT = os.path.join(V4, "runs", "_BOOT_V14")
os.makedirs(OUT, exist_ok=True)
UD = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "userData-70")
API_CFG = os.path.join(UD, "api-server-config-cache.json")


def _write(name, obj):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    return p


def agent_binding():
    out = {"url": "http://127.0.0.1:23403/v1/agents", "key_source": API_CFG,
           "auth_header_sent": False, "status": None, "agent_models": [],
           "agent_model_bound": False, "l2_source": "/v1/agents", "model_id": None}
    try:
        cfg = json.load(open(API_CFG, encoding="utf-8"))
        key = (cfg.get("apiKey") or "").strip()
        hdrs = {"x-api-key": key} if key else {}
        out["auth_header_sent"] = bool(key)
        req = urllib.request.Request(out["url"], headers=hdrs)
        with urllib.request.urlopen(req, timeout=8) as r:
            obj = json.loads(r.read().decode("utf-8", "replace"))
            out["status"] = int(r.status)
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:200])
        return out
    data = obj.get("data") if isinstance(obj, dict) else []
    models = [a.get("model") or "" for a in (data or [])
              if isinstance(a, dict) and a.get("type") == "eureka"]
    out["agents"] = [{"name": a.get("name"), "type": a.get("type"),
                      "model": a.get("model")} for a in (data or []) if isinstance(a, dict)]
    out["agent_models"] = models
    out["agent_model_bound"] = bool(models) and all(bool(m) for m in models)
    out["model_id"] = next((m for m in models if m), None)
    return out


def json_list():
    try:
        with urllib.request.urlopen("http://127.0.0.1:9403/json/list", timeout=6) as r:
            arr = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    pages = [{"id": t.get("id"), "type": t.get("type"), "url": t.get("url"),
              "title": t.get("title")} for t in arr if t.get("type") == "page"]
    n_agents = len([p for p in pages if "#/agents" in str(p.get("url") or "")])
    return {"ok": True, "pages": pages, "agents_tabs": n_agents,
            "has_agents": n_agents >= 1}


async def main():
    import rp_v3 as rp
    import f02deep_common_r17 as L
    rec = {"ts": None, "before": None, "after": None, "json_list": None,
           "ensure_agents": None}
    import time
    rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    async with rp.open_cdp() as cdp:
        rec["before"] = await cdp.eval(
            "({href: location.href, hash: location.hash, ready: document.readyState})")
        rec["ensure_agents"] = await L.ensure_agents(cdp, 20.0)
        rec["after"] = await cdp.eval(
            "({href: location.href, hash: location.hash, textareas: document.querySelectorAll('textarea').length})")
    rec["json_list"] = json_list()
    rec["route_agents"] = bool(str((rec.get("after") or {}).get("hash") or "")
                               .endswith("#/agents"))
    _write("route_probe_v14.json", rec)

    binding = agent_binding()
    _write("model_binding_v14.json", binding)
    probes = {"cdp_version_2_of_2": True, "route_agents": rec["route_agents"],
              "json_list_has_agents": bool((rec.get("json_list") or {}).get("has_agents")),
              "agent_model_bound": binding.get("agent_model_bound"),
              "agent_models": binding.get("agent_models"),
              "model_id": binding.get("model_id"),
              "note": "read-only re-probe; /v1/agents on api:23403 with x-api-key; "
                      "route via ensure_agents (hash navigation, no pointer click)"}
    _write("ready_probes_v14.json", probes)
    print(json.dumps({"route_agents": rec["route_agents"],
                      "before_hash": (rec.get("before") or {}).get("hash"),
                      "after_hash": (rec.get("after") or {}).get("hash"),
                      "json_list_has_agents": probes["json_list_has_agents"],
                      "agent_model_bound": binding.get("agent_model_bound"),
                      "agent_models": binding.get("agent_models"),
                      "out": OUT}, ensure_ascii=False, indent=1))
    ok = bool(rec["route_agents"] and probes["json_list_has_agents"]
              and binding.get("agent_model_bound"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
