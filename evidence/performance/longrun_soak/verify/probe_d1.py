# -*- coding: utf-8 -*-
"""Independent verifier probe for D1 (incremental projection) on a 100k copy.

Independence: we copy the *input ledger dataset* (L-P s100000 truth.db, data only)
into the verifier workspace, DROP rm_* to force a truly cold projection, then
measure with our own RSS sampler and our own assertions:
  - cold catch_up: applied == event_count, duration, peak RSS delta
  - same-projector no-op: O(1) short-circuit (applied 0, tiny ms)
  - fresh-projector already-projected: SQL returns 0 rows (applied 0)
  - append 1000 raw events -> incremental catch_up applies EXACTLY 1000
  - MAX(rowid) O(1) signal cost
No shared stack touched; only workspace copy.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

import psutil  # noqa: E402

from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402

SRC = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P", "db", "s100000", "truth.db")
WORK = os.path.join(HERE, "tmp_d1")
DB = os.path.join(WORK, "truth100k.db")
proc = psutil.Process(os.getpid())


class Rss(threading.Thread):
    def __init__(self, interval=0.01):
        super().__init__(daemon=True)
        self.interval = interval
        self._stop = threading.Event()
        self.base = proc.memory_info().rss
        self.peak = self.base

    def run(self):
        while not self._stop.wait(self.interval):
            r = proc.memory_info().rss
            if r > self.peak:
                self.peak = r

    def stop(self):
        self._stop.set()
        self.join(timeout=2.0)

    @property
    def delta_mb(self):
        return round((self.peak - self.base) / 1048576.0, 2)


def timed(fn):
    t0 = time.perf_counter()
    v = fn()
    return round((time.perf_counter() - t0) * 1000.0, 3), v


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
        n = conn.execute("SELECT COUNT(*) FROM event").fetchone()[0]
        n_agg = conn.execute("SELECT COUNT(DISTINCT aggregate_id) FROM event").fetchone()[0]
    finally:
        conn.close()
    return int(n), int(n_agg)


def main() -> int:
    events, agg = prepare()
    out = {"source_events": events, "aggregates": agg}
    r = Rss(); r.start()
    try:
        p = ReadModelProjector(DB, rebuild_log_path=os.path.join(WORK, "rebuild.jsonl"))
        try:
            cold_ms, cold = timed(p.catch_up)
            out["cold"] = {"ms": cold_ms, "applied": cold["applied"],
                           "skipped": cold["skipped_out_of_order"],
                           "peak_rss_delta_mb": r.delta_mb,
                           "rss_mb": round(proc.memory_info().rss / 1048576.0, 1)}
            noop_ms, noop = timed(p.catch_up)
            out["noop_same_projector"] = {"ms": noop_ms, **noop}
            sig_ms, sig = timed(lambda: p._source.max_rowid())
            out["max_rowid"] = {"ms": sig_ms, "value": sig}
        finally:
            p.close()
    finally:
        r.stop()

    # fresh projector, already projected -> SQL 0 rows
    r2 = Rss(); r2.start()
    try:
        p2 = ReadModelProjector(DB, rebuild_log_path=os.path.join(WORK, "rebuild.jsonl"))
        try:
            fresh_ms, fresh = timed(p2.catch_up)
            out["noop_fresh_projector"] = {"ms": fresh_ms, **fresh, "peak_rss_delta_mb": r2.delta_mb}
        finally:
            p2.close()
    finally:
        r2.stop()

    # append exactly 1000 NEW events, then incremental catch_up must apply 1000
    conn = sqlite3.connect(DB)
    try:
        aggs = [x[0] for x in conn.execute(
            "SELECT DISTINCT aggregate_id FROM event ORDER BY aggregate_id LIMIT 50")]
        maxseq = {a: conn.execute("SELECT MAX(seq) FROM event WHERE aggregate_id=?", (a,)).fetchone()[0]
                  for a in aggs}
        for i in range(1000):
            a = aggs[i % len(aggs)]
            maxseq[a] += 1
            conn.execute(
                "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (f"evt_verify_d1_{i}", a, int(maxseq[a]), "tool.requested", "{}", 1,
                 None, None, 1, 1, 1_800_000_000_000 + i),
            )
        conn.commit()
    finally:
        conn.close()

    r3 = Rss(); r3.start()
    try:
        p3 = ReadModelProjector(DB, rebuild_log_path=os.path.join(WORK, "rebuild.jsonl"))
        try:
            inc_ms, inc = timed(p3.catch_up)
            out["incremental_1k"] = {"ms": inc_ms, **inc, "peak_rss_delta_mb": r3.delta_mb}
            noop2_ms, noop2 = timed(p3.catch_up)
            out["noop_after_incremental"] = {"ms": noop2_ms, **noop2}
        finally:
            p3.close()
    finally:
        r3.stop()

    out["PASS"] = bool(
        out["cold"]["applied"] == events
        and out["noop_same_projector"]["applied"] == 0
        and out["noop_same_projector"]["ms"] < 5.0
        and out["noop_fresh_projector"]["applied"] == 0
        and out["incremental_1k"]["applied"] == 1000
        and out["cold"]["peak_rss_delta_mb"] < 400.0
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "bench_d1_100k.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0 if out["PASS"] else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
