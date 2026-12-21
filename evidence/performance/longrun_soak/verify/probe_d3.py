# -*- coding: utf-8 -*-
"""Independent verifier probe for D3 (router readmodel ledger-signature gating).

Independence: we copy the input ledger (s100000, ~99k events), construct a real
RouterService against it (no shards), and:
  - warm once (cold catch_up),
  - wrap the projector.catch_up counter,
  - call list_sessions(limit=1) 40x with an UNCHANGED ledger -> catch_up must be
    skipped (0 calls) and record warm p50/p95 latency,
  - append ONE new event -> next list must trigger catch_up (>=1 applied),
  - subsequent calls must skip again.

Isolation: env EUREKA_READMODEL_DB points at the workspace copy; CATCHUP_MS=0
disables the throttle so only the signature gate is under test. No shared stack.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import statistics
import sys
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MOD = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
for p in (os.path.join(MOD, "session"), os.path.join(MOD, "aep"), MOD, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

SRC = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P", "db", "s100000", "truth.db")
WORK = os.path.join(HERE, "tmp_d3")
DB = os.path.join(WORK, "truth99k.db")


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


class _Pool:
    def alive_shards(self):
        return []

    def shard_port(self, sid):
        return 0

    def bind_session(self, *a, **k):
        return None

    def shutdown(self):
        return None


class _Port:
    def counters(self):
        return {}

    def close(self):
        return None


def pct(vals, q):
    if not vals:
        return None
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return round(s[idx], 3)


def main() -> int:
    events = prepare()
    os.environ["EUREKA_READMODEL_DB"] = DB
    os.environ["EUREKA_ROUTER_READMODEL"] = "1"
    os.environ["EUREKA_ROUTER_READMODEL_CATCHUP_MS"] = "0"
    os.environ["EUREKA_SESSION_LIST_SOURCE"] = "readmodel"

    from router import RouterService  # noqa: E402

    cfg = SimpleNamespace(instance_id="verify-d3", instance_offset=0, port=0)
    router = RouterService(pool=_Pool(), port=_Port(), config=cfg, controller=None)
    out = {"source_events": events}
    try:
        # warm: first call creates readmodel + cold catch_up
        t0 = time.perf_counter()
        warm_view = router.list_sessions(None, 1, None)
        out["warm_cold_ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
        out["warm_rows"] = len(warm_view.get("sessions") or [])

        rm = router._readmodel
        assert rm is not None, "readmodel did not initialize"
        projector = rm[0]
        calls = {"n": 0, "applied": 0}
        orig = projector.catch_up

        def wrap():
            calls["n"] += 1
            res = orig()
            calls["applied"] += int(res.get("applied", 0))
            return res

        projector.catch_up = wrap  # type: ignore[assignment]

        lat = []
        for _ in range(40):
            t0 = time.perf_counter()
            view = router.list_sessions(None, 1, None)
            lat.append((time.perf_counter() - t0) * 1000.0)
            assert len(view.get("sessions") or []) == 1
        out["warm_unchanged"] = {
            "iters": 40,
            "catch_up_calls": calls["n"],
            "p50_ms": pct(lat, 0.50),
            "p95_ms": pct(lat, 0.95),
            "max_ms": round(max(lat), 3),
        }

        # ledger advances by one -> catch_up must run again
        calls["n"] = 0
        calls["applied"] = 0
        conn = sqlite3.connect(DB)
        try:
            conn.execute(
                "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                ("evt_verify_d3_new", "ses_verify_d3_new", 0, "session.created",
                 json.dumps({"created_at_ms": 1_800_000_000_000, "agent": "eureka"}),
                 1, None, None, 1, 1, 1_800_000_000_000),
            )
            conn.commit()
        finally:
            conn.close()
        router.list_sessions(None, 1, None)
        out["ledger_advanced"] = {"catch_up_calls": calls["n"], "applied": calls["applied"]}

        # subsequent calls skip again
        calls["n"] = 0
        for _ in range(5):
            router.list_sessions(None, 1, None)
        out["after_advance_unchanged"] = {"catch_up_calls": calls["n"]}

        # HTTP layer: expose the exact handler body over a real socket and measure
        # GET /session?limit=1 warm p95 (transport + handler, unchanged ledger).
        import threading
        import urllib.request
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        calls["n"] = 0

        class _H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                limit = 1
                if self.path.startswith("/session"):
                    try:
                        from urllib.parse import urlparse, parse_qs
                        q = parse_qs(urlparse(self.path).query)
                        limit = int((q.get("limit") or ["1"])[0])
                    except Exception:
                        limit = 1
                    body = router.list_sessions(None, max(1, min(200, limit)), None)
                    data = json.dumps(body).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                else:
                    self.send_response(404)
                    self.end_headers()

        srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
        th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        th.start()
        port = int(srv.server_address[1])
        hlat = []
        try:
            for _ in range(40):
                t0 = time.perf_counter()
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/session?limit=1", timeout=8.0) as resp:
                    assert resp.status == 200
                    json.loads(resp.read().decode("utf-8"))
                hlat.append((time.perf_counter() - t0) * 1000.0)
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=5)
        out["http_warm"] = {
            "iters": 40,
            "catch_up_calls": calls["n"],
            "p50_ms": pct(hlat, 0.50),
            "p95_ms": pct(hlat, 0.95),
            "max_ms": round(max(hlat), 3),
        }

        stats = router.readmodel_stats()
        out["readmodel_stats"] = stats
        out["PASS"] = bool(
            out["warm_unchanged"]["catch_up_calls"] == 0
            and out["warm_unchanged"]["p95_ms"] is not None
            and out["warm_unchanged"]["p95_ms"] < 100.0
            and out["ledger_advanced"]["catch_up_calls"] >= 1
            and out["ledger_advanced"]["applied"] >= 1
            and out["after_advance_unchanged"]["catch_up_calls"] == 0
            and out["http_warm"]["catch_up_calls"] == 0
            and out["http_warm"]["p95_ms"] < 100.0
        )
    finally:
        try:
            router.shutdown()
        except Exception:
            pass

    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "bench_d3.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0 if out.get("PASS") else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
