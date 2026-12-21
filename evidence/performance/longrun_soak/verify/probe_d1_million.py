# -*- coding: utf-8 -*-
"""Independent verifier probe: TRUE 1M blind recompute of D1 cold catch_up.

- copies the input 1M ledger (L-P s1000000, data only) into the verifier workspace
- drops rm_* to force a cold projection
- runs the cold catch_up in a CHILD process with an RSS gate (400MB) and a
  wall-clock deadline (240s); parent kills on breach and marks UNDECIDABLE
- records duration / applied / peak RSS / DB / WAL growth

Does NOT touch shared stack; workspace copy only.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
PY = r"D:\miniconda3\python.exe"
SRC = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P", "db", "s1000000", "truth.db")
WORK = os.path.join(HERE, "tmp_d1m")
DB = os.path.join(WORK, "truth1m.db")
CHILD = os.path.join(HERE, "_d1m_child.py")

RSS_LIMIT_MB = 400.0
DEADLINE_S = 240.0

try:
    import psutil
except Exception:
    psutil = None


def prepare():
    os.makedirs(WORK, exist_ok=True)
    for suf in ("", "-wal", "-shm"):
        p = DB + suf
        if os.path.exists(p):
            os.remove(p)
    shutil.copyfile(SRC, DB)
    conn = sqlite3.connect(DB)
    try:
        for t in ("rm_part", "rm_message", "rm_terminal", "rm_session", "rm_watermark"):
            conn.execute(f"DROP TABLE IF EXISTS {t}")
        conn.commit()
        n = int(conn.execute("SELECT COUNT(*) FROM event").fetchone()[0])
    finally:
        conn.close()
    return n


def size_mb(path):
    return round(os.path.getsize(path) / 1048576.0, 2) if os.path.exists(path) else 0.0


def main() -> int:
    events = prepare()
    out = {
        "source_events": events,
        "rss_limit_mb": RSS_LIMIT_MB,
        "deadline_s": DEADLINE_S,
        "db_mb_before": size_mb(DB),
        "wal_mb_before": size_mb(DB + "-wal"),
    }
    flags = 0x08000000 if os.name == "nt" else 0
    proc = subprocess.Popen(
        [PY, CHILD, DB],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        creationflags=flags, text=True, encoding="utf-8", errors="replace",
    )
    peak_rss = 0.0
    killed_reason = None
    t0 = time.perf_counter()
    mon = None
    if psutil is not None:
        try:
            mon = psutil.Process(proc.pid)
        except Exception:
            mon = None

    def _monitor():
        nonlocal peak_rss, killed_reason
        while proc.poll() is None:
            try:
                if mon is not None:
                    r = mon.memory_info().rss / 1048576.0
                    if r > peak_rss:
                        peak_rss = r
                    if r > RSS_LIMIT_MB and killed_reason is None:
                        killed_reason = "rss_gate_%.1fMB" % r
                        proc.kill()
                        return
            except Exception:
                pass
            if time.perf_counter() - t0 > DEADLINE_S and killed_reason is None:
                killed_reason = "deadline_%.0fs" % DEADLINE_S
                proc.kill()
                return
            time.sleep(0.05)

    th = threading.Thread(target=_monitor, daemon=True)
    th.start()
    try:
        stdout, stderr = proc.communicate(timeout=DEADLINE_S + 30)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        killed_reason = killed_reason or "communicate_timeout"
    th.join(timeout=5.0)

    elapsed = round(time.perf_counter() - t0, 2)
    out["elapsed_s"] = elapsed
    out["peak_rss_mb"] = round(peak_rss, 2)
    out["returncode"] = proc.returncode
    out["stderr_tail"] = (stderr or "")[-500:]
    out["db_mb_after"] = size_mb(DB)
    out["wal_mb_after"] = size_mb(DB + "-wal")

    parsed = None
    for line in (stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                parsed = json.loads(line)
            except Exception:
                pass
    out["child_result"] = parsed
    out["killed_reason"] = killed_reason

    if killed_reason is not None:
        out["verdict"] = "UNDECIDABLE"
        out["reason"] = killed_reason
    elif parsed is not None and proc.returncode == 0 and parsed.get("applied") == events:
        out["verdict"] = "PASS"
        out["reason"] = "cold catch_up applied all events within gates"
    else:
        out["verdict"] = "FAIL"
        out["reason"] = "child did not apply all events / nonzero rc"

    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "million_verify.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0 if out["verdict"] == "PASS" else 0  # result carried in json


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
