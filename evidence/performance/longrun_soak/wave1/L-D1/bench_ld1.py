# -*- coding: utf-8 -*-
"""L-D1 benchmark: incremental projection AFTER-fix on a 100k isolated copy.

Offline-first: copies L-P 100k truth.db into the L-D1 workspace, DROPs rm_* to
force a truly cold projection, then measures (per phase):
  - cold catch_up: applied / duration / process peak RSS delta
  - same-projector no-op catch_up (O(1) short-circuit)
  - fresh-projector already-projected catch_up (SQL returns 0 rows)
  - append 1000 events -> incremental catch_up: applied == 1000 / duration
  - MAX(rowid) O(1) signal cost

Does NOT touch shared kernel/bridge/HSG/Cherry/external dev stack. Only the
workspace copy + temp DB are used.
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
sys.path.insert(0, REPO)

import psutil  # noqa: E402

from modules.模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ReadModelProjector,
)

SRC = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P", "db", "s100000", "truth.db")
WORK = os.path.join(HERE, "bench100k")
DB = os.path.join(WORK, "truth.db")

proc = psutil.Process(os.getpid())


class RssSampler(threading.Thread):
    def __init__(self, interval=0.02):
        super().__init__(daemon=True)
        self.interval = interval
        self._stop = threading.Event()
        self.baseline = proc.memory_info().rss
        self.peak = self.baseline

    def run(self):
        while not self._stop.wait(self.interval):
            rss = proc.memory_info().rss
            if rss > self.peak:
                self.peak = rss

    def stop(self):
        self._stop.set()
        self.join(timeout=2.0)

    @property
    def peak_delta_mb(self):
        return round((self.peak - self.baseline) / 1024 / 1024, 2)


def prepare_cold() -> None:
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
    print(f"[prepare] events={n} aggregates={n_agg}")


def timed(fn):
    t0 = time.perf_counter()
    val = fn()
    return round((time.perf_counter() - t0) * 1000, 3), val


def main() -> int:
    prepare_cold()
    out = {"db": DB, "source": SRC}
    rss = RssSampler()
    rss.start()
    try:
        # --- cold ---
        p = ReadModelProjector(DB, rebuild_log_path=os.path.join(WORK, "rebuild.jsonl"))
        try:
            cold_ms, cold_res = timed(p.catch_up)
            out["cold"] = {"ms": cold_ms, "applied": cold_res["applied"],
                           "skipped": cold_res["skipped_out_of_order"],
                           "peak_rss_delta_mb": rss.peak_delta_mb,
                           "process_rss_mb": round(proc.memory_info().rss / 1024 / 1024, 1)}

            # --- same-projector no-op ---
            noop_ms, noop_res = timed(p.catch_up)
            out["noop_same_projector"] = {"ms": noop_ms, **noop_res}

            # --- MAX(rowid) signal cost ---
            sig_ms, sig = timed(lambda: p._source.max_rowid())
            out["max_rowid"] = {"ms": sig_ms, "value": sig}

            # --- idempotent double ---
            idem_ms, idem_res = timed(p.catch_up)
            out["idempotent_2nd"] = {"ms": idem_ms, **idem_res}
        finally:
            p.close()
    finally:
        rss.stop()

    # --- fresh projector, already projected ---
    rss2 = RssSampler()
    rss2.start()
    try:
        p2 = ReadModelProjector(DB, rebuild_log_path=os.path.join(WORK, "rebuild.jsonl"))
        try:
            fresh_ms, fresh_res = timed(p2.catch_up)
            out["noop_fresh_projector"] = {"ms": fresh_ms, **fresh_res,
                                           "peak_rss_delta_mb": rss2.peak_delta_mb}
        finally:
            p2.close()
    finally:
        rss2.stop()

    # --- append 1000 + incremental ---
    conn = sqlite3.connect(DB)
    try:
        agg_ids = [r[0] for r in conn.execute(
            "SELECT DISTINCT aggregate_id FROM event ORDER BY aggregate_id LIMIT 50")]
        maxseq = {a: conn.execute("SELECT MAX(seq) FROM event WHERE aggregate_id=?",
                                  (a,)).fetchone()[0] for a in agg_ids}
        for i in range(1000):
            a = agg_ids[i % len(agg_ids)]
            maxseq[a] += 1
            conn.execute(
                "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (f"evt_ld1_new_{i}", a, int(maxseq[a]), "tool.requested", "{}", 1,
                 None, None, 1, 1, 1800000000000 + i))
        conn.commit()
    finally:
        conn.close()

    rss3 = RssSampler()
    rss3.start()
    try:
        p3 = ReadModelProjector(DB, rebuild_log_path=os.path.join(WORK, "rebuild.jsonl"))
        try:
            inc_ms, inc_res = timed(p3.catch_up)
            out["incremental_1k"] = {"ms": inc_ms, **inc_res,
                                     "peak_rss_delta_mb": rss3.peak_delta_mb}
            noop2_ms, noop2_res = timed(p3.catch_up)
            out["noop_after_incremental"] = {"ms": noop2_ms, **noop2_res}
        finally:
            p3.close()
    finally:
        rss3.stop()

    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "bench_after.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
