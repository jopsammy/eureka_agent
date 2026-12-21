# -*- coding: utf-8 -*-
"""F19 Task6 补跑批（e6b）· 环境核验——端口谱扫描 + 端口 owner 双栈去重 + 桥 healthz 直验。

按 AGENTS.md §4.13 器械自检（进程类 = 端口 owner 双栈全 owner 去重，禁 Select -First 1）
+ 前批事故教训（桥翻腾寻址：sidecar 指向 ≠ 健康口，healthz 直验交叉）。
零进程操作、零重启——纯观测。
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))

SPECTRUM = [5173, 9333, 4096, 8770, 8771, 8772] + list(range(23330, 23340))


def tcp_probe(port, host="127.0.0.1", timeout=1.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def port_owners(port):
    """端口 owner 双栈去重（Get-NetTCPConnection 全部 OwningProcess，禁 First 1）。"""
    cmd = ["powershell", "-NoProfile", "-Command",
           f"(Get-NetTCPConnection -State Listen -LocalPort {port} -ErrorAction SilentlyContinue "
           f"| Select-Object -ExpandProperty OwningProcess -Unique) -join ','"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        s = (r.stdout or "").strip()
        return s if s else None
    except Exception as e:  # noqa: BLE001
        return f"err:{e}"


def http_json(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read()
            try:
                return {"status": r.status, "json": json.loads(body)}
            except Exception:  # noqa: BLE001
                return {"status": r.status, "text": body[:200].decode("utf-8", "replace")}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200]}


def main():
    doc = {"case": "e6b_env_check", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    listen = {}
    for p in SPECTRUM:
        listen[str(p)] = tcp_probe(p)
    doc["tcp_listen"] = listen

    owners = {}
    for p in [5173, 9333, 4096, 8770]:
        if listen.get(str(p)):
            owners[str(p)] = port_owners(p)
    doc["port_owners_dualstack_dedup"] = owners

    # 桥 healthz 直验（非 sidecar 指向）
    doc["bridge_healthz"] = http_json("http://127.0.0.1:8770/healthz", timeout=5)
    # 核健康
    kern = http_json("http://127.0.0.1:4096/api/health", timeout=5)
    if "error" in kern:
        kern = http_json("http://127.0.0.1:4096/session", timeout=5)
        if isinstance(kern.get("json"), list):
            kern = {"status": kern.get("status"), "sessions": len(kern["json"])}
    doc["kernel"] = kern
    # CDP 页清单
    cdp = http_json("http://127.0.0.1:9333/json", timeout=5)
    pages = cdp.get("json") if isinstance(cdp.get("json"), list) else None
    doc["cdp"] = {"status": cdp.get("status"),
                  "pages": [{"url": (p.get("url") or "")[:60], "type": p.get("type")}
                            for p in (pages or [])][:8] if pages else cdp}
    # API Server 谱（任务口径 = 实际 23335，勿硬编码——以谱扫描为准）
    api_hits = [p for p in range(23330, 23340) if listen.get(str(p))]
    doc["api_spectrum_hits"] = api_hits
    out = os.path.join(HERE, "e6b_env_check.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(json.dumps(doc, ensure_ascii=False, indent=1)[:2400])


if __name__ == "__main__":
    main()
