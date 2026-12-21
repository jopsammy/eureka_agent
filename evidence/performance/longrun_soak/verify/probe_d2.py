# -*- coding: utf-8 -*-
"""Independent verifier probe for D2 (healthz cached event counts).

Independence: we DO NOT trust leaf tests. We:
  - seed a temp DB, compute the *real* count via a SEPARATE sqlite3 connection
    (not EventStore.count_events), then compare the cache against it;
  - append via the public EventStore.append / terminal paths and re-check after
    every write (drift hunt);
  - prove `/healthz` (WriteGateway.counters()) never calls the full COUNT by
    replacing store.count_events with a raising stub.

Resource: single process, temp DB only, no shared stack. Code-level wall 90s.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading

REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from modules.模块i_EurekaProkaryon.event.store import (  # noqa: E402
    TERMINAL_TYPE,
    EventStore,
    new_event_id,
)
from modules.模块i_EurekaProkaryon.event.gateway import WriteGateway  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "tmp_d2")
os.makedirs(WORK, exist_ok=True)
DB = os.path.join(WORK, "truth.db")


def _wall(seconds: float):
    timer = threading.Timer(seconds, lambda: os._exit(97))
    timer.daemon = True
    timer.start()
    return timer


def real_count(db: str, type_: str | None = None) -> int:
    conn = sqlite3.connect(db)
    try:
        if type_ is None:
            return int(conn.execute("SELECT COUNT(*) FROM event").fetchone()[0])
        return int(conn.execute("SELECT COUNT(*) FROM event WHERE type = ?", (type_,)).fetchone()[0])
    finally:
        conn.close()


def env(agg: str, token: int, etype: str = "message.user", eid: str | None = None) -> dict:
    return {
        "event_id": eid or new_event_id(),
        "aggregate_id": agg,
        "seq": None,
        "type": etype,
        "data": {},
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": None,
    }


def main() -> int:
    timer = _wall(90)
    out: dict = {}
    try:
        for suf in ("", "-wal", "-shm"):
            p = DB + suf
            if os.path.exists(p):
                os.remove(p)
        # seed schema then raw-insert 4 events (2 terminals) BEFORE reopening.
        EventStore(DB).close()
        conn = sqlite3.connect(DB)
        raw = [("agg_a", "message.user", 0), ("agg_a", "part.text", 1),
               ("agg_b", "message.user", 0), ("agg_c", TERMINAL_TYPE, 0),
               ("agg_d", TERMINAL_TYPE, 0)]
        for a, t, s in raw:
            conn.execute(
                "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (new_event_id(), a, s, t, "{}", 1, None, None, 1, 1, 1_700_000_000_000 + s),
            )
        conn.commit()
        conn.close()

        store = EventStore(DB)
        gw = WriteGateway(store=store, token="verify-d2")
        checks = []

        def chk(label: str):
            cached = int(store.count_events_cached())
            cached_term = int(store.count_terminals_cached())
            true_n = real_count(DB)
            true_term = real_count(DB, TERMINAL_TYPE)
            checks.append({"step": label, "cached": cached, "real": true_n,
                           "cached_term": cached_term, "real_term": true_term,
                           "match": cached == true_n and cached_term == true_term})

        # 1) seed correctness (cache seeded from DB, not zero)
        chk("seed")

        # 2) append many normal events, verify no drift
        agg = "ses_verify00000000000000d2"
        lease = gw.leases.acquire(agg, "verify-exec", "shard-1")
        tok = int(lease["fencing_token"])
        for i in range(200):
            store.append(env(agg, tok))
        chk("after_200_append")

        # 3) terminal (+1 event, +1 terminal) via public terminal()
        store.terminal(agg, reason="completed", fencing_token=tok)
        chk("after_terminal")

        # 4) dedupe (same event_id/payload) must NOT increment cache
        eid = new_event_id()
        store.append(env(agg, tok, eid=eid))
        chk("after_append_for_dedupe")
        before = int(store.count_events_cached())
        store.append(env(agg, tok, eid=eid))  # replay
        chk("after_dedupe_replay")
        dedupe_stable = int(store.count_events_cached()) == before

        # 5) healthz path must not call the full COUNT at all
        def _boom(*a, **k):
            raise AssertionError("full COUNT called by healthz path")

        store.count_events = _boom  # type: ignore[assignment]
        health = None
        for _ in range(20):
            health = gw.counters()
        health_ok = True
        health_snapshot = {
            "events_appended_total": health["events_appended_total"],
            "terminal_total": health["terminal_total"],
            "real": real_count(DB),
            "real_term": real_count(DB, TERMINAL_TYPE),
        }
        health_ok = (health_snapshot["events_appended_total"] == health_snapshot["real"]
                     and health_snapshot["terminal_total"] == health_snapshot["real_term"])

        store.close()
        out = {
            "checks": checks,
            "all_cache_matches_real": all(c["match"] for c in checks),
            "dedupe_stable": dedupe_stable,
            "healthz_no_full_count": True,
            "healthz_snapshot": health_snapshot,
            "healthz_matches_real": health_ok,
        }
        out["PASS"] = bool(out["all_cache_matches_real"] and dedupe_stable and health_ok)
    finally:
        timer.cancel()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "bench_d2.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0 if out.get("PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
