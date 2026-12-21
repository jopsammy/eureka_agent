# -*- coding: utf-8 -*-
"""W16-B2 P0 preflight evidence -> evidence/preflight.json."""
from __future__ import annotations
import ctypes, json, os, socket, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import w16_snapshot  # noqa: E402


def _read_json(p):
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def avail_mb():
    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    s = M(); s.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return round(s.ullAvailPhys / (1 << 20), 1)


def main():
    rd = os.path.abspath(sys.argv[1]); kp = int(sys.argv[2]); bp = int(sys.argv[3])
    krep = _read_json(os.path.join(rd, "logs", "w9c_kernel_report.json"))
    brep = _read_json(os.path.join(rd, "logs", "bridge_launch_report_main.json"))
    sens = w16_snapshot.capture_sentinels()
    out = os.path.join(rd, "snapshots", "pre_injection_sentinels.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(sens, fh, ensure_ascii=False, indent=2)
    avail = avail_mb()
    checks = {"kernel_port_non_reserved": kp not in (23333, 4096, 8770),
              "bridge_port_non_reserved": bp not in (23333, 4096, 8770),
              "kernel_healthy": krep.get("status") == "PASS",
              "bridge_healthy": brep.get("status") == "PASS",
              "avail_ge_6144mb": avail >= 6144,
              "provider_deepseek_flash": krep.get("provider_model_actual") == "deepseek-flash",
              "shared_cherry_sentinels": "cherry_23333_owner_pids" in sens}
    pf = {"schema_version": "w16b2-preflight-1.0.0", "ports": {"kernel": kp, "bridge": bp},
          "kernel_pid": krep.get("pid"), "bridge_guard_pid": brep.get("guard_pid"),
          "bridge_child_pid": brep.get("bridge_child_pid"),
          "provider_model_actual": krep.get("provider_model_actual"), "avail_mb": avail,
          "checks": checks, "status": "PASS" if all(checks.values()) else "BLOCKED",
          "pre_sentinels": sens}
    ev = os.path.join(rd, "evidence", "preflight.json"); os.makedirs(os.path.dirname(ev), exist_ok=True)
    with open(ev, "w", encoding="utf-8") as fh:
        json.dump(pf, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"status": pf["status"], "checks": checks, "avail_mb": avail}))
    return 0 if pf["status"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
