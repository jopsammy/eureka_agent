# -*- coding: utf-8 -*-
"""f36 W4-P3｜共享面快照与前后比对（只读）。

相位：
  --phase baseline  -> 记录窗口起始共享面事实面（4096/4097/4098/8770/23333 + lease + guard + kernel parent）
  --phase final --baseline <baseline.json> -> 窗口收尾后重采，断言 4096/8770/23333 owner 与基线逐字一致，
                                               且本实例三口 5218/9378/23378 已释放。

约束：只读；不启停/不杀共享核·桥·guard；不写产品/契约/锚点。
器械自检：owners(4096) 命中数 > 0（观测动作确实发生）。
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
LEASE = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
GUARD = os.path.join(ROOT, "test_reports", "kernel_standalone_guard.json")
INST_PORTS = (5218, 9378, 23378)
SHARED_KEYS = (4096, 8770, 23333)


def progress(msg: str) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps({"t": round(time.time(), 3), "msg": msg}, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def netstat_owners() -> dict:
    out: dict = {}
    try:
        raw = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout
    except Exception:  # noqa: BLE001
        return out
    for line in raw.splitlines():
        p = line.split()
        if len(p) >= 5 and p[0] == "TCP" and p[3] == "LISTENING":
            try:
                lp = int(p[1].rsplit(":", 1)[1])
            except Exception:  # noqa: BLE001
                continue
            out.setdefault(lp, set()).add(int(p[4]))
    return {k: sorted(v) for k, v in out.items()}


def mem_avail_mb():
    class MEM(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MEM()
    m.dwLength = ctypes.sizeof(MEM)
    try:
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys // (1024 * 1024)
    except Exception:  # noqa: BLE001
        return None


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def proc_identity(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        return {"pid": int(pid), "ppid": p.ppid(), "name": p.name(), "exe": p.exe()}
    except Exception as exc:  # noqa: BLE001
        return {"pid": int(pid) if pid else None, "error": str(exc)[:160]}


def snapshot() -> dict:
    owners = netstat_owners()
    lease = read_json(LEASE) or {}
    guard = read_json(GUARD) or {}
    kpid = lease.get("pid")
    kernel = proc_identity(kpid) if kpid else {"pid": None, "error": "no lease.pid"}
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "avail_mb": mem_avail_mb(),
        "owners": {str(k): owners.get(k, []) for k in (4096, 4097, 4098, 8770, 23333) + INST_PORTS},
        "lease": {k: lease.get(k) for k in ("kind", "state", "actualPort", "canonicalPort",
                                            "pid", "guardPid", "generation", "adopted",
                                            "fallback", "leaseId", "asOf")},
        "guard": {k: guard.get(k) for k in ("pid", "state", "asOf", "heartbeatAtMs",
                                            "pollIntervalMs", "quiesced", "leaseId")},
        "kernel": kernel,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["baseline", "final"], required=True)
    ap.add_argument("--baseline", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    progress("start %s" % args.phase)
    snap = snapshot()
    inst_clear = all(not snap["owners"][str(p)] for p in INST_PORTS)

    if args.phase == "baseline":
        selfcheck = {"owners_4096_hit": len(snap["owners"]["4096"]) > 0,
                     "owners_8770_hit": len(snap["owners"]["8770"]) > 0,
                     "instance_ports_clear": inst_clear}
        ok = selfcheck["owners_4096_hit"] and selfcheck["owners_8770_hit"] and inst_clear
        res = {"phase": "baseline", "selfcheck": selfcheck, "snapshot": snap,
               "value": "PASS" if ok else "UNDECIDABLE"}
    else:
        base = read_json(args.baseline) if args.baseline else None
        if not base:
            res = {"phase": "final", "value": "UNDECIDABLE", "reason": "baseline_unavailable",
                   "snapshot": snap}
        else:
            bo = base.get("snapshot", {}).get("owners", {})
            checks = {}
            detail = {}
            for k in SHARED_KEYS:
                b = bo.get(str(k))
                a = snap["owners"][str(k)]
                checks["owner_%d_unchanged" % k] = (b == a)
                detail["owner_%d" % k] = {"before": b, "after": a}
            checks["instance_ports_clear"] = inst_clear
            checks["lease_actualPort_4096"] = snap["lease"].get("actualPort") == 4096
            checks["lease_state_ready"] = snap["lease"].get("state") == "ready"
            detail["leaseId"] = {"before": base.get("snapshot", {}).get("lease", {}).get("leaseId"),
                                 "after": snap["lease"].get("leaseId")}
            # 器械自检
            selfcheck = {"owners_4096_hit": len(snap["owners"]["4096"]) > 0,
                         "owners_8770_hit": len(snap["owners"]["8770"]) > 0}
            ok = all(checks.values()) and all(selfcheck.values())
            res = {"phase": "final", "checks": checks, "detail": detail,
                   "selfcheck": selfcheck, "snapshot": snap,
                   "value": "PASS" if ok else "FAIL"}

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"phase": args.phase, "value": res.get("value"),
                      "checks": res.get("checks") or res.get("selfcheck"), "out": args.out},
                     ensure_ascii=False))
    progress("done %s value=%s" % (args.phase, res.get("value")))
    return 0 if res.get("value") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
