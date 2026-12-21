# -*- coding: utf-8 -*-
"""GATE-PROBE2 readiness check for the self-started dev-70 stack (P0 precondition).

Read-only. Checks: CDP /json/version twice, #/agents page present, kernel GET /session 200,
kernel /healthz instance.offset == 70, bridge healthz + kernel channel, own port owners,
avail>=6144MB, and (record only) the human Cherry 23333 owner. Writes one JSON.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs",
                   "_PROBE10B_PRE", "readiness.json")
PORTS = {"vite": 5243, "cdp": 9403, "api": 23403, "bridge": 8781, "kernel": 23342}
CHERRY = 23333


def _http(url, timeout=6.0):
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read()
            return {"ok": True, "status": r.status, "ms": round((time.monotonic() - t0) * 1000, 1),
                    "body": body[:4000].decode("utf-8", "replace")}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": None, "ms": round((time.monotonic() - t0) * 1000, 1),
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def _json(url, timeout=6.0):
    r = _http(url, timeout)
    if r.get("ok"):
        try:
            r["json"] = json.loads(r.get("body") or "null")
        except ValueError:
            r["json"] = None
    return r


def _owner(port):
    try:
        import subprocess
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-NetTCPConnection -State Listen -LocalPort %d -ErrorAction SilentlyContinue)"
                              ".OwningProcess | Sort-Object -Unique" % port],
                             capture_output=True, text=True, timeout=20,
                             creationflags=0x08000000)
        return [int(x) for x in (out.stdout or "").split() if x.strip().isdigit()]
    except Exception:  # noqa: BLE001
        return []


def _alive(pid):
    try:
        import subprocess
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-Process -Id %d -ErrorAction SilentlyContinue).Id" % pid],
                             capture_output=True, text=True, timeout=20,
                             creationflags=0x08000000)
        return str(pid) in (out.stdout or "")
    except Exception:  # noqa: BLE001
        return None


def _avail_mb():
    try:
        import ctypes

        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = _MS()
        m.dwLength = ctypes.sizeof(_MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.ullAvailPhys / (1024 * 1024), 1)
    except Exception:  # noqa: BLE001
        return None


def main() -> int:
    rt_path = os.path.join(ROOT, "test_reports", "runtime_ports_dev-70.json")
    try:
        rt = json.load(open(rt_path, "r", encoding="utf-8-sig"))
    except (OSError, ValueError):
        rt = {}
    cdp1 = _json("http://127.0.0.1:%d/json/version" % PORTS["cdp"])
    time.sleep(1.0)
    cdp2 = _json("http://127.0.0.1:%d/json/version" % PORTS["cdp"])
    pages = _json("http://127.0.0.1:%d/json/list" % PORTS["cdp"])
    page_urls = [p.get("url") for p in ((pages.get("json") or []) if pages.get("ok") else [])]
    sess = _json("http://127.0.0.1:%d/session?directory=%s" % (
        PORTS["kernel"], urllib.request.quote(ROOT)))
    healthz = _json("http://127.0.0.1:%d/healthz" % PORTS["kernel"])
    bridge = _json("http://127.0.0.1:%d/healthz" % PORTS["bridge"])
    bd = (bridge.get("json") or {}) if bridge.get("ok") else {}
    if isinstance(bd.get("data"), dict):
        bd = bd["data"]
    inst = ((healthz.get("json") or {}).get("instance") or {}) if healthz.get("ok") else {}
    owners = {str(p): _owner(p) for p in PORTS.values()}
    cherry = _owner(CHERRY)
    checks = {
        "runtime_ports_exists": bool(rt),
        "runtime_ports_offset_70": int(rt.get("spectrumOffset") or -1) == 70,
        "runtime_ports_ports_match": all(int((rt.get("ports") or {}).get(k) or -1) == v
                                         for k, v in PORTS.items()),
        "cdp_version_2of2": bool(cdp1.get("ok") and cdp2.get("ok")),
        "cdp_agents_page": any(str(u or "").endswith("#/agents") for u in page_urls),
        "kernel_session_200": int(sess.get("status") or 0) == 200,
        "kernel_healthz_200": int(healthz.get("status") or 0) == 200,
        "kernel_offset_70": int(inst.get("offset") or -1) == 70,
        "bridge_200": int(bridge.get("status") or 0) == 200,
        "bridge_kernel_channel_up": bd.get("kernelChannel") == "up",
        "bridge_points_to_23342": str(bd.get("kernelBaseUrl") or "").rstrip("/")
                                  == "http://127.0.0.1:23342",
        "avail_ge_6144": (_avail_mb() or 0) >= 6144,
        "own_ports_owned": all(bool(owners.get(str(p))) for p in
                               (PORTS["vite"], PORTS["cdp"], PORTS["api"],
                                PORTS["bridge"], PORTS["kernel"])),
        "cherry_23333_human_alive": bool(cherry) and _alive(cherry[0]) is not False,
    }
    out = {"schema": "r17rerunv4.probe10b.readiness.v1",
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "root": ROOT,
           "ports": PORTS, "checks": checks, "ok": all(checks.values()),
           "failed": [k for k, v in checks.items() if not v],
           "evidence": {"runtime_ports": rt, "cdp_version_1": cdp1, "cdp_version_2": cdp2,
                        "cdp_pages": pages, "kernel_session": {
                            "ok": sess.get("ok"), "status": sess.get("status"),
                            "ms": sess.get("ms"), "error": sess.get("error")},
                        "kernel_healthz": healthz, "bridge_healthz": {
                            "ok": bridge.get("ok"), "status": bridge.get("status"),
                            "kernelChannel": bd.get("kernelChannel"),
                            "kernelBaseUrl": bd.get("kernelBaseUrl"),
                            "pid": bd.get("pid")},
                        "owners": owners, "cherry_owners": cherry,
                        "avail_mb": _avail_mb()}}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": out["ok"], "failed": out["failed"],
                      "avail_mb": out["evidence"]["avail_mb"],
                      "kernel_offset": inst.get("offset"), "out": OUT}, ensure_ascii=True))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
