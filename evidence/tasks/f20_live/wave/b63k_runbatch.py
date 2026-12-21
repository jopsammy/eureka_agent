# -*- coding: utf-8 -*-
"""b63k 批量跑手（器械层包装，不改探针）：逐轮单次调用（每调用 ≤5min），
每轮前后记录系统资源（avail MB / CPU% / 桥 bridgeCounters）→ b63k_reslog.jsonl。
用法：python -X utf8 b63k_runbatch.py 2 3 1 2 3   （依次跑这些 round，各 1 轮）"""
import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "w6_p1p2_b63k.py")
LOG = os.path.join(HERE, "b63k_reslog.jsonl")


class MEMSTATUS(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime", ctypes.c_ulong)]


def _ft(ft):
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def cpu_pct(prev=None):
    idle, kern, user = FILETIME(), FILETIME(), FILETIME()
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
    cur = {"idle": _ft(idle), "kern": _ft(kern), "user": _ft(user)}
    if prev is None:
        return cur, None
    di = cur["idle"] - prev["idle"]
    dt = (cur["kern"] - prev["kern"]) + (cur["user"] - prev["user"])
    pct = None if dt <= 0 else round(100.0 * (dt - di) / dt, 1)
    return cur, pct


def snap(cpu_prev=None):
    ms = MEMSTATUS()
    ms.dwLength = ctypes.sizeof(ms)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
    bc = None
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=5) as r:
            bc = json.loads(r.read().decode())["data"].get("bridgeCounters")
    except Exception as e:  # noqa: BLE001
        bc = {"err": str(e)[:80]}
    cur, pct = cpu_pct(cpu_prev)
    return cur, {"avail_mb": round(ms.ullAvailPhys / 1024 / 1024), "cpu_pct": pct, "bridge": bc}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    probe = PROBE
    if args and args[0] == "--probe":
        probe = os.path.join(HERE, args[1])
        args = args[2:]
    rounds = [int(x) for x in args] or [2, 3, 1, 2, 3]
    cpu_prev = None
    _, base = snap(None)
    cpu_prev, _ = cpu_pct(None)
    for n, rnd in enumerate(rounds, 1):
        _, pre = snap(cpu_prev)
        cpu_prev, _ = cpu_pct(None)
        t0 = time.time()
        tag = os.path.basename(probe).replace("w6_p1p2_", "").replace(".py", "")
        logf = os.path.join(HERE, f"{tag}_batch_n{n}_r{rnd}.log")
        with open(logf, "w", encoding="utf-8") as lf:
            p = subprocess.run([sys.executable, "-X", "utf8", probe, "--rounds", str(rnd)],
                               cwd=HERE, stdout=lf, stderr=subprocess.STDOUT)
        el = round(time.time() - t0, 1)
        _, post = snap(cpu_prev)
        cpu_prev, _ = cpu_pct(None)
        rec = {"n": n, "round": rnd, "rc": p.returncode, "elapsed_s": el,
               "pre": pre, "post": post, "log": os.path.basename(logf),
               "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps(rec, ensure_ascii=False))
        sys.stdout.flush()
    print("BATCH DONE", len(rounds), "rounds")


if __name__ == "__main__":
    main()
