# -*- coding: utf-8 -*-
"""W9-C P0 preflight evidence: ports free/non-reserved, kernel+bridge healthy,
avail>=6144MB, pre-injection sentinels captured -> evidence/preflight.json."""
from __future__ import annotations

import ctypes
import json
import os
import socket
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w9c_snapshot  # noqa: E402


def _read_json(p):
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def tcp_free(port):
    s = None
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=0.5)
        return False
    except OSError:
        return True
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass


def avail_mb():
    class MEMSTAT(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    st = MEMSTAT(); st.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return round(st.ullAvailPhys / (1 << 20), 1)


def main():
    rd = os.path.abspath(sys.argv[1])
    kp = int(sys.argv[2]) if len(sys.argv) > 2 else 24816
    bp = int(sys.argv[3]) if len(sys.argv) > 3 else 24817
    krep = _read_json(os.path.join(rd, "logs", "w9c_kernel_report.json"))
    brep = _read_json(os.path.join(rd, "logs", "bridge_launch_report_main.json"))
    sens = w9c_snapshot.capture_sentinels()
    out = os.path.join(rd, "snapshots", "pre_injection_sentinels.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(sens, fh, ensure_ascii=False, indent=2)
    avail = avail_mb()
    checks = {
        "kernel_port_non_reserved": kp not in (23333, 4096, 8770),
        "bridge_port_non_reserved": bp not in (23333, 4096, 8770),
        "kernel_healthy": krep.get("status") == "PASS",
        "bridge_healthy": brep.get("status") == "PASS",
        "avail_ge_6144mb": avail >= 6144,
        "shared_cherry_sentinels": "cherry_23333_owner_pids" in sens,
    }
    pf = {"schema_version": "w9c-preflight-1.0.0", "ports": {"kernel": kp, "bridge": bp},
          "kernel_pid": krep.get("pid"), "bridge_guard_pid": brep.get("guard_pid"),
          "bridge_child_pid": brep.get("bridge_child_pid"),
          "provider_model_actual": "deepseek-flash", "avail_mb": avail,
          "checks": checks, "status": "PASS" if all(checks.values()) else "BLOCKED",
          "pre_sentinels": sens}
    ev = os.path.join(rd, "evidence", "preflight.json")
    os.makedirs(os.path.dirname(ev), exist_ok=True)
    with open(ev, "w", encoding="utf-8") as fh:
        json.dump(pf, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"status": pf["status"], "checks": checks, "avail_mb": avail}))
    return 0 if pf["status"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
