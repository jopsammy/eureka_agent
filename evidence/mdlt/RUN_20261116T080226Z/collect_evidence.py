# -*- coding: utf-8 -*-
"""Collect read-only preflight facts for MDLT RUN (no state change).

Writes evidence/preflight_facts.json next to this script. Never prints secrets.
"""
import json
import os
import subprocess
import sys
import time

import psutil
import requests

RUN = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(RUN, "evidence")
os.makedirs(EVID, exist_ok=True)
PORTS = [5231, 9391, 23391, 4096, 8770]


def owners(port):
    out = []
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                try:
                    p = psutil.Process(c.pid)
                    out.append({"pid": c.pid, "name": p.name(),
                                "cmd": (p.cmdline() or [""])[0][:160],
                                "create_time": p.create_time(),
                                "rss_mb": round(p.memory_info().rss / 1048576, 1)})
                except Exception as e:
                    out.append({"pid": c.pid, "err": str(e)[:80]})
    except Exception as e:
        out.append({"err": str(e)[:120]})
    return out


def proc_detail(pid):
    try:
        p = psutil.Process(pid)
        return {"pid": pid, "name": p.name(), "ppid": p.ppid(),
                "cmd": " ".join(p.cmdline())[:300],
                "create_time": p.create_time(),
                "rss_mb": round(p.memory_info().rss / 1048576, 1)}
    except Exception as e:
        return {"pid": pid, "err": str(e)[:120]}


def main():
    facts = {"ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "ts_local": time.strftime("%Y-%m-%d %H:%M:%S")}
    facts["resource"] = {"avail_mb": round(psutil.virtual_memory().available / 1048576, 1),
                         "harness_rss_mb": round(psutil.Process().memory_info().rss / 1048576, 1)}
    facts["listeners"] = {str(p): owners(p) for p in PORTS}
    facts["vite_pid_detail"] = {str(x["pid"]): proc_detail(x["pid"])
                                for p in (5231,) for x in owners(p) if x.get("pid")}
    rp_path = r"D:\eureka_agent\test_reports\runtime_ports_dev-58.json"
    try:
        facts["runtime_ports_dev58"] = json.load(open(rp_path, encoding="utf-8"))
    except Exception as e:
        facts["runtime_ports_dev58"] = {"err": str(e)[:120]}
    try:
        facts["kernel_health"] = requests.get("http://127.0.0.1:4096/api/health", timeout=5).json()
    except Exception as e:
        facts["kernel_health"] = {"err": str(e)[:120]}
    try:
        prov = requests.get("http://127.0.0.1:4096/provider", timeout=30).json()
        sel = {}
        for p in prov.get("all") or []:
            if str(p.get("id")) in ("deepseek", "Cherry-deepseek"):
                sel[p["id"]] = {"source": p.get("source"), "hasKey": bool(p.get("key") or (p.get("options") or {}).get("apiKey")),
                                "models": list((p.get("models") or {}).keys())}
        facts["kernel_provider_subset"] = sel
    except Exception as e:
        facts["kernel_provider_subset"] = {"err": str(e)[:120]}
    try:
        cfg = requests.get("http://127.0.0.1:4096/config", timeout=20).json()
        facts["kernel_config"] = {"model": cfg.get("model"),
                                  "providers": {k: {"npm": v.get("npm"),
                                                    "baseURL": (v.get("options") or {}).get("baseURL"),
                                                    "hasApiKey": bool((v.get("options") or {}).get("apiKey")),
                                                    "models": list((v.get("models") or {}).keys())}
                                                for k, v in (cfg.get("provider") or {}).items()}}
    except Exception as e:
        facts["kernel_config"] = {"err": str(e)[:120]}
    try:
        hz = requests.get("http://127.0.0.1:8770/healthz", timeout=5).json()
        d = hz.get("data") or {}
        facts["bridge"] = {"pid": d.get("pid"), "version": d.get("version"),
                           "kernelChannel": d.get("kernelChannel"),
                           "kernelBaseUrl": d.get("kernelBaseUrl"),
                           "counters": {k: (d.get("bridgeCounters") or {}).get(k) for k in
                                        ("accepted", "rejected", "sseWriteFrames", "sseWriteFailures")}}
    except Exception as e:
        facts["bridge"] = {"err": str(e)[:120]}
    try:
        reg = open(r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md", encoding="utf-8").read().splitlines()
        facts["registry_tail"] = reg[-3:]
    except Exception as e:
        facts["registry_tail"] = [str(e)[:120]]
    try:
        facts["cotenant_recent_runs"] = sorted(
            os.path.basename(x) for x in
            os.listdir(r"D:\eureka_agent\test_reports\f40_test_adapter\runs")
            if "dev58" in x
        )[-8:]
    except Exception as e:
        facts["cotenant_recent_runs"] = [str(e)[:120]]
    # dev-58 session-store error observed in renderer (string only)
    facts["renderer_error_banner_observed"] = "获取会话失败 / 错误: session_list_failed Failed to list sessions (AgentPage)"
    out = os.path.join(EVID, "preflight_facts.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=2)
    print(json.dumps(facts, ensure_ascii=False, indent=2)[:8000])
    print("WROTE", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
