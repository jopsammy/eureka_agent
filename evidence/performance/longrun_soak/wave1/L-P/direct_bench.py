# -*- coding: utf-8 -*-
"""L-P 波形：直接对 ReadModelProjector 测 catch_up 成本（隔离进程 + RSS 看门狗）。

对每个规模档：
  1) 冷投影（真实 apply 全部事件）：time + peak RSS delta
  2) 空转复扫（no-op catch_up，全部 event 已投影）：time + peak RSS —— 暴露
     ``_apply_batch`` 仍 materialize 全部事件（O(N) 内存/时间）
  3) 账本信号（MAX(rowid)）成本 —— status 读面门控用的廉价信号

真实 schema / 真实 projector；不写源库，只写本档隔离库的 rm_*（派生面）。

RSS 看门狗：自进程 working set 超过 LIMIT_MB 即写 partial(status=aborted_rss) 并
os._exit(42)，避免把机器压垮（资源门 §4.16）。上层据 exit code 记 BLOCKED。

用法： python direct_bench.py <scale> [limit_mb]
产物： <L-P>/direct_<scale>.json ; <L-P>/logs/direct_<scale>.log
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
import traceback
from ctypes import wintypes

REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

BASE = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P")
SCALE = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
LIMIT_MB = float(sys.argv[2]) if len(sys.argv) > 2 else 950.0
DB = os.path.join(BASE, "db", "s%d" % SCALE, "truth.db")
OUT = os.path.join(BASE, "direct_%d.json" % SCALE)
LOGDIR = os.path.join(BASE, "logs")
os.makedirs(LOGDIR, exist_ok=True)
LOG = os.path.join(LOGDIR, "direct_%d.log" % SCALE)

_t0 = time.monotonic()
_peak = [0]
_stop = threading.Event()
_aborted = [False]


def log(msg):
    line = "[%7.2fs] %s" % (time.monotonic() - _t0, msg)
    try:
        print(line, flush=True)
    except Exception:
        pass


def working_set_bytes(pid):
    class PMC(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
        ]
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    h = k32.OpenProcess(0x1000, False, int(pid))
    if not h:
        return None
    try:
        c = PMC(); c.cb = ctypes.sizeof(c)
        if psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
            return int(c.WorkingSetSize)
        return None
    finally:
        k32.CloseHandle(h)


def rss_mb():
    ws = working_set_bytes(os.getpid())
    return None if ws is None else round(ws / 1048576.0, 1)


def monitor():
    while not _stop.is_set():
        v = working_set_bytes(os.getpid())
        if v is not None:
            _peak[0] = max(_peak[0], v)
            if v / 1048576.0 > LIMIT_MB:
                _aborted[0] = True
                _write_partial("aborted_rss")
                os._exit(42)
        _stop.wait(0.05)


RESULT = {}


def _write_partial(reason):
    RESULT["status"] = reason
    RESULT["scale"] = SCALE
    RESULT["limit_mb"] = LIMIT_MB
    RESULT["peak_rss_mb"] = round(_peak[0] / 1048576.0, 1)
    RESULT["phase"] = RESULT.get("phase")
    RESULT["elapsed_s"] = round(time.monotonic() - _t0, 2)
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


def db_sizes():
    d = {}
    for name, p in (("db", DB), ("wal", DB + "-wal"), ("shm", DB + "-shm")):
        d[name + "_bytes"] = os.path.getsize(p) if os.path.exists(p) else 0
    return d


def rm_counts(conn):
    out = {}
    for t in ("rm_session", "rm_message", "rm_part", "rm_terminal", "rm_watermark"):
        try:
            out[t] = conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        except Exception:
            out[t] = None
    return out


def main():
    if not os.path.exists(DB):
        raise SystemExit("missing DB %s (run gen_db.py %d)" % (DB, SCALE))
    mon = threading.Thread(target=monitor, name="rss-mon", daemon=True)
    mon.start()

    from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector
    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery

    RESULT.update({"scale": SCALE, "limit_mb": LIMIT_MB, "db_path": DB,
                   "start_rss_mb": rss_mb(), "sizes_before": db_sizes()})
    log("open projector on %s start_rss=%s" % (DB, RESULT["start_rss_mb"]))
    proj = ReadModelProjector(DB)
    q = ReadModelQuery(DB)
    RESULT["rm_before"] = rm_counts(proj.connection)
    RESULT["event_count"] = proj.connection.execute("SELECT COUNT(*) FROM event").fetchone()[0]
    log("events=%d rm_before=%s" % (RESULT["event_count"], RESULT["rm_before"]))

    # phase 1: cold catch_up
    RESULT["phase"] = "cold_catch_up"
    p0 = _peak[0]
    t = time.monotonic()
    r1 = proj.catch_up()
    cm = (time.monotonic() - t) * 1000.0
    RESULT["cold_catch_up"] = {"ms": round(cm, 1), "result": r1,
                               "peak_rss_mb": round(_peak[0] / 1048576.0, 1),
                               "rss_delta_mb": round((_peak[0] - p0) / 1048576.0, 1)}
    RESULT["rm_after_cold"] = rm_counts(proj.connection)
    RESULT["sizes_after_cold"] = db_sizes()
    log("cold catch_up %.1fms %s peak_rss=%.1fMB delta=%.1fMB" % (
        cm, r1, RESULT["cold_catch_up"]["peak_rss_mb"], RESULT["cold_catch_up"]["rss_delta_mb"]))

    # phase 2: no-op rescan (all projected)
    RESULT["phase"] = "noop_catch_up"
    p0 = _peak[0]
    t = time.monotonic()
    r2 = proj.catch_up()
    nm = (time.monotonic() - t) * 1000.0
    RESULT["noop_catch_up"] = {"ms": round(nm, 1), "result": r2,
                               "peak_rss_mb": round(_peak[0] / 1048576.0, 1),
                               "rss_delta_mb": round((_peak[0] - p0) / 1048576.0, 1)}
    log("no-op catch_up %.1fms %s peak_rss=%.1fMB delta=%.1fMB" % (
        nm, r2, RESULT["noop_catch_up"]["peak_rss_mb"], RESULT["noop_catch_up"]["rss_delta_mb"]))

    # phase 3: ledger signature cost (MAX rowid)
    RESULT["phase"] = "ledger_signature"
    t = time.monotonic()
    sig = proj.connection.execute("SELECT COALESCE(MAX(rowid),0) FROM event").fetchone()[0]
    sg = (time.monotonic() - t) * 1000.0
    RESULT["ledger_signature"] = {"ms": round(sg, 3), "value": int(sig)}
    log("ledger MAX(rowid)=%s in %.3fms" % (sig, sg))

    # phase 4: single-session status-ish query cost (rm_session scan for one row)
    RESULT["phase"] = "probe_queries"
    sample_sid = proj.connection.execute(
        "SELECT session_id FROM rm_session LIMIT 1").fetchone()[0]
    t = time.monotonic()
    for _ in range(100):
        q.get_state(sample_sid)
    per = (time.monotonic() - t) * 1000.0 / 100.0
    RESULT["get_state_per_call_ms"] = round(per, 4)
    log("get_state per-call %.4fms" % per)

    RESULT["sizes_after"] = db_sizes()
    RESULT["rm_final"] = rm_counts(proj.connection)
    RESULT["peak_rss_mb"] = round(_peak[0] / 1048576.0, 1)
    RESULT["end_rss_mb"] = rss_mb()
    q.close()
    proj.close()

    # WAL checkpoint after closing all readonly/write conns (H36)
    RESULT["phase"] = "checkpoint"
    import sqlite3
    c = sqlite3.connect(DB)
    try:
        cp = c.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        RESULT["wal_checkpoint_truncate"] = {"busy": int(cp[0]),
                                             "log_pages": int(cp[1]),
                                             "checkpointed": int(cp[2])}
    finally:
        c.close()
    RESULT["sizes_after_checkpoint"] = db_sizes()

    RESULT["status"] = "ok"
    RESULT["elapsed_s"] = round(time.monotonic() - _t0, 2)
    _stop.set()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(RESULT, fh, ensure_ascii=False, indent=2)
    log("DONE peak_rss=%.1fMB elapsed=%.1fs" % (RESULT["peak_rss_mb"], RESULT["elapsed_s"]))
    return RESULT


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        RESULT["status"] = "exception"
        RESULT["fatal"] = repr(exc)
        RESULT["traceback"] = traceback.format_exc()
        RESULT["peak_rss_mb"] = round(_peak[0] / 1048576.0, 1)
        _write_partial("exception")
        log("FATAL %r" % (exc,))
        log(traceback.format_exc())
        raise SystemExit(3)
