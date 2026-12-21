# -*- coding: utf-8 -*-
"""F20 活测波次 — W0 环境快检（重启后）。

四项：① 9333 CDP 可达；② 8770 桥健康（checkpoint?ref=health_check）；
③ 核 4096 健康 + 端口 owner PID（IPv4+IPv6 双栈全 owner 去重，禁 Select -First 1）；
④ GET /config 抽验 Homura/Geass prompt 无「不执行 bash/不拉起其他代理/不访问网络」削减条款。

产物：envcheck.json
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = __file__
OUT = "envcheck.json"

# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000

BANNED_FRAGMENTS = ["不执行 bash", "不拉起其他代理", "不访问网络"]
GOVERNANCE_FAMILIES = ("Homura", "Geass", "GN-004")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def http_json(method, url, body=None, timeout=12):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        raw = r.read().decode("utf-8", errors="replace")
        return r.status, (json.loads(raw) if raw.strip() else None)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"_raw": raw[:300]}
    except Exception as e:
        return -1, {"_err": f"{type(e).__name__}: {e}"[:200]}


def port_owners(port):
    out = subprocess.run(
        ["powershell", "-Command",
         f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
         f"ForEach-Object {{ $_.OwningProcess }} | Sort-Object -Unique"],
        capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
    return sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": {}, "ok": None}

    # ① CDP 9333
    code, targets = http_json("GET", "http://127.0.0.1:9333/json", timeout=8)
    cdp_pages = [t.get("url") for t in targets] if isinstance(targets, list) else []
    rec["checks"]["cdp_9333"] = {"http": code, "pages": cdp_pages,
                                 "listen_owners": port_owners(9333)}

    # ② 桥 8770 健康
    code, body = http_json("GET", "http://127.0.0.1:8770/api/governance/checkpoint?ref=health_check", timeout=8)
    rec["checks"]["bridge_8770"] = {"http": code, "body": body, "listen_owners": port_owners(8770)}

    # ③ 核 4096 健康 + pid
    code, body = http_json("GET", "http://127.0.0.1:4096/api/health", timeout=8)
    owners = port_owners(4096)
    pid = None
    if owners:
        out = subprocess.run(
            ["powershell", "-Command",
             f"Get-Process -Id {owners[0]} | Select-Object -ExpandProperty ProcessName"],
            capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW)
        pid = {"pid": owners[0], "name": out.stdout.strip()}
    rec["checks"]["core_4096"] = {"http": code, "body": body,
                                  "listen_owners": owners, "pid_info": pid}
    # renderer 5173 owner 一并记录（进程类自检基面）
    rec["checks"]["renderer_5173_owners"] = port_owners(5173)

    # ④ GET /config 抽验三族 prompt 削减条款
    code, cfg = http_json("GET", "http://127.0.0.1:4096/config", timeout=10)
    audit = {"http": code, "agents_found": [], "violations": [], "per_agent": {}}
    if code == 200 and isinstance(cfg, dict):
        agents = cfg.get("agents") or cfg.get("agent") or {}
        for fam in GOVERNANCE_FAMILIES:
            a = agents.get(fam)
            if not isinstance(a, dict):
                audit["per_agent"][fam] = {"found": False}
                continue
            audit["agents_found"].append(fam)
            prompt = a.get("prompt") or ""
            hits = [f for f in BANNED_FRAGMENTS if f in prompt]
            audit["per_agent"][fam] = {
                "found": True, "prompt_len": len(prompt), "banned_hits": hits,
                "prompt_head": prompt[:120],
                "tools_task": (a.get("tools") or {}).get("task") if isinstance(a.get("tools"), dict) else None,
            }
            if hits:
                audit["violations"].append({"agent": fam, "hits": hits})
        # eureka baseline also logged for context
        eu = agents.get("eureka") or {}
        audit["eureka_prompt_len"] = len(eu.get("prompt") or "")
    rec["checks"]["config_prompt_audit"] = audit

    ok = (rec["checks"]["cdp_9333"]["http"] == 200
          and any("5173" in (u or "") or "index.html" in (u or "") or u == "" for u in cdp_pages)
          and rec["checks"]["bridge_8770"]["http"] == 200
          and rec["checks"]["core_4096"]["http"] == 200
          and not audit["violations"])
    rec["ok"] = bool(ok)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
    log(f"[evidence] {OUT}")
    print(json.dumps(rec["checks"], ensure_ascii=False, indent=1, default=str)[:3000])
    print(f"W0_ENV_OK={rec['ok']}")


if __name__ == "__main__":
    main()
