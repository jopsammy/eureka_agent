# -*- coding: utf-8 -*-
"""L-D1 probe: validate incremental SQL plan + no-op cost on 100k copy.

Does NOT touch the shared stack or the L-P source DB. Copies 100k truth.db into
the L-D1 workspace, creates rm_* schema, simulates "all projected" (rm_watermark
= max seq per aggregate) and measures:
  - EXPLAIN QUERY PLAN of the LEFT JOIN incremental query
  - time to fetch 0 rows (steady state) and to fetch first page (cold)
  - O(1) MAX(rowid) cost
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
sys.path.insert(0, REPO)

from modules.模块i_EurekaProkaryon.readmodel.projector import RM_DDL  # noqa: E402

SRC = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P", "db", "s100000", "truth.db")
DB = os.path.join(HERE, "db100k", "truth.db")


def fresh_copy() -> str:
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    for suf in ("", "-wal", "-shm"):
        p = DB + suf
        if os.path.exists(p):
            os.remove(p)
    shutil.copyfile(SRC, DB)
    conn = sqlite3.connect(DB)
    try:
        conn.executescript(RM_DDL)
        conn.commit()
    finally:
        conn.close()
    return DB


Q = (
    "SELECT e.* FROM event e LEFT JOIN rm_watermark w ON e.aggregate_id = w.aggregate_id "
    "WHERE e.seq > COALESCE(w.projected_seq, -1) "
    "ORDER BY e.aggregate_id ASC, e.seq ASC LIMIT ?"
)


def main() -> int:
    fresh_copy()
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    out = {}
    try:
        n_events = conn.execute("SELECT COUNT(*) FROM event").fetchone()[0]
        n_agg = conn.execute("SELECT COUNT(DISTINCT aggregate_id) FROM event").fetchone()[0]
        out["n_events"] = int(n_events)
        out["n_aggregates"] = int(n_agg)

        plan = [dict(r) for r in conn.execute("EXPLAIN QUERY PLAN " + Q, (2000,))]
        out["query_plan"] = plan

        # COLD: rm_watermark empty -> all unprojected; first page only (no full scan of results)
        t0 = time.perf_counter()
        rows = conn.execute(Q, (2000,)).fetchall()
        out["cold_first_page_rows"] = len(rows)
        out["cold_first_page_ms"] = round((time.perf_counter() - t0) * 1000, 3)

        # Simulate fully projected: watermark = max seq per aggregate
        conn.execute(
            "INSERT INTO rm_watermark (aggregate_id, projected_seq) "
            "SELECT aggregate_id, MAX(seq) FROM event GROUP BY aggregate_id "
            "ON CONFLICT(aggregate_id) DO UPDATE SET projected_seq = excluded.projected_seq"
        )
        conn.commit()

        # STEADY no-op: expect 0 rows; measure
        for _ in range(3):
            t0 = time.perf_counter()
            rows = conn.execute(Q, (2000,)).fetchall()
            ms = round((time.perf_counter() - t0) * 1000, 3)
        out["noop_rows"] = len(rows)
        out["noop_ms"] = ms

        # MAX(rowid) O(1) signal
        t0 = time.perf_counter()
        mx = conn.execute("SELECT MAX(rowid) FROM event").fetchone()[0]
        out["max_rowid"] = int(mx)
        out["max_rowid_ms"] = round((time.perf_counter() - t0) * 1000, 3)

        # Incremental: append 1000 new events to one agg, then query should return exactly 1000
        agg = conn.execute("SELECT aggregate_id FROM event ORDER BY aggregate_id LIMIT 1").fetchone()[0]
        base = conn.execute("SELECT MAX(seq) FROM event WHERE aggregate_id=?", (agg,)).fetchone()[0]
        wm = conn.execute("SELECT projected_seq FROM rm_watermark WHERE aggregate_id=?", (agg,)).fetchone()[0]
        conn.execute("INSERT INTO rm_watermark(aggregate_id, projected_seq) VALUES(?,?) "
                     "ON CONFLICT(aggregate_id) DO UPDATE SET projected_seq=excluded.projected_seq",
                     (agg, int(base)))
        conn.commit()
        rows = conn.execute(Q + "", (2000,)).fetchall()
        # this returns rows from *other* aggregates not fully projected? (all projected) -> should be 0
        out["after_sim_projected_rows"] = len(rows)

        print(json.dumps(out, ensure_ascii=False, indent=2))
        with open(os.path.join(HERE, "probe_query_plan.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
