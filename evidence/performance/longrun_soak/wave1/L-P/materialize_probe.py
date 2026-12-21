# -*- coding: utf-8 -*-
"""L-P 反事实隔离：只做 iter_events + _validate_event 物化（不 apply），
证明 ``_apply_batch`` 的 ``validated = [...]`` 全量物化是 1M 档 RSS 主因。

看门狗 >LIMIT_MB 即 os._exit(42)。用法: python materialize_probe.py <scale> [limit_mb]
产物: <L-P>/materialize_<scale>.json
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
from ctypes import wintypes

REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)
BASE = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P")
SCALE = int(sys.argv[1]) if len(sys.argv) > 1 else 1000000
LIMIT_MB = float(sys.argv[2]) if len(sys.argv) > 2 else 950.0
DB = os.path.join(BASE, "db", "s%d" % SCALE, "truth.db")
OUT = os.path.join(BASE, "materialize_%d.json" % SCALE)

_peak = [0.0]
_stop = threading.Event()


def ws(pid):
    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    p = ctypes.WinDLL("psapi", use_last_error=True)
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return None
    try:
        c = PMC(); c.cb = ctypes.sizeof(c)
        return int(c.WorkingSetSize) if p.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb) else None
    finally:
        k.CloseHandle(h)


def mon():
    while not _stop.is_set():
        v = ws(os.getpid())
        if v is not None:
            _peak[0] = max(_peak[0], v / 1048576.0)
            if v / 1048576.0 > LIMIT_MB:
                with open(OUT, "w", encoding="utf-8") as fh:
                    json.dump({"scale": SCALE, "status": "aborted_rss", "phase": "materialize",
                               "peak_rss_mb": round(_peak[0], 1), "limit_mb": LIMIT_MB}, fh)
                os._exit(42)
        _stop.wait(0.05)


def main():
    t0 = time.monotonic()
    threading.Thread(target=mon, daemon=True).start()
    from modules.模块i_EurekaProkaryon.readmodel.projector import (
        LedgerReadConnection, _validate_event)
    src = LedgerReadConnection(DB)
    t = time.monotonic()
    validated = [_validate_event(e) for e in src.iter_events()]
    mat_ms = (time.monotonic() - t) * 1000.0
    n = len(validated)
    peak = round(_peak[0], 1)
    _stop.set()
    # 主动销毁以验证可回收
    del validated
    res = {"scale": SCALE, "status": "ok", "count": n,
           "materialize_ms": round(mat_ms, 1), "peak_rss_mb": peak,
           "limit_mb": LIMIT_MB, "elapsed_s": round(time.monotonic() - t0, 2)}
    src.close()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
