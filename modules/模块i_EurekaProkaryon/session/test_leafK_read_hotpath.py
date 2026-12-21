"""Leaf K · 读面热路径 RED→GREEN 判据（2026-12-15 事故修复）。

判据：
1. 非核 id（cherry 行 id `session_...`）`/state` / `/message` miss 快速 404，
   不触发 discover_shard_sessions / readmodel_state / catch_up；
2. 不存在的 `ses_` id 不触发 catch_up（先经只读存在性探针快速 404）；
3. `active_session_ids` 的 busy 扫描显式带 `reclaim=0`；
4. `GET /session?...&reclaim=0` 走 `list_sessions_no_reclaim` 专用路径；
   `ExecutionService.list_sessions_no_reclaim` 不触发 reclaim_expired_leases；
5. 200k 合成事件库上 `/session/status`（status_snapshot）与 `/state` 的
   streaming 追加路径不再全扫（sqlite set_progress_handler VM 步数阈值）。
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import time
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR, _MODULES_DIR, _REPO_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event.store import EventStore  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from readmodel.projector import ReadModelProjector  # noqa: E402
from readmodel.query import ReadModelQuery  # noqa: E402
from router import RouterService  # noqa: E402

BASE_MS = 1_700_000_000_000
BIG_TOTAL = 200_000
AGG_BIG = "ses_" + "e" * 20


def _cfg():
    return SimpleNamespace(instance_id="leafk-hotpath", instance_offset=0, port=0)


class _PortStub:
    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path

    def counters(self):
        return {}

    def close(self):
        return None


# ---------------------------------------------------------------------------
# 1) 非核 id 快速 404：不触达 discover / readmodel_state / catch_up
# ---------------------------------------------------------------------------


def test_non_kernel_id_state_fast_404_without_discover_or_catch_up():
    port = FakeEventPort()
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    calls = {"discover": 0, "readmodel_state": 0, "catch_up": 0}

    def discover(*args, **kwargs):
        calls["discover"] += 1
        return 0

    def readmodel_state(session_id):
        calls["readmodel_state"] += 1
        return {}

    def catch_up():
        calls["catch_up"] += 1
        return None

    router.discover_shard_sessions = discover  # type: ignore[assignment]
    router.readmodel_state = readmodel_state  # type: ignore[assignment]
    router._readmodel_catch_up = catch_up  # type: ignore[assignment]
    try:
        with pytest.raises(ExecutionError) as ei:
            router.state("session_1797314445500_27et1bgx0")
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
        assert ei.value.status == 404, ei.value.status
        assert calls == {"discover": 0, "readmodel_state": 0, "catch_up": 0}, calls
    finally:
        router.shutdown()
        port.close()


def test_non_kernel_id_messages_fast_404_without_discover_or_catch_up():
    port = FakeEventPort()
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    calls = {"discover": 0, "readmodel_state": 0, "catch_up": 0}

    def discover(*args, **kwargs):
        calls["discover"] += 1
        return 0

    def readmodel_state(session_id):
        calls["readmodel_state"] += 1
        return {}

    def catch_up():
        calls["catch_up"] += 1
        return None

    router.discover_shard_sessions = discover  # type: ignore[assignment]
    router.readmodel_state = readmodel_state  # type: ignore[assignment]
    router._readmodel_catch_up = catch_up  # type: ignore[assignment]
    try:
        with pytest.raises(ExecutionError) as ei:
            router.messages("session_1797314445500_27et1bgx0", -1, 50)
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
        assert calls["catch_up"] == 0, calls
        assert calls["readmodel_state"] == 0, calls
    finally:
        router.shutdown()
        port.close()


# ---------------------------------------------------------------------------
# 2) 未知 ses_ id 不触发 catch_up
# ---------------------------------------------------------------------------


def test_unknown_ses_id_fast_404_without_catch_up(tmp_path):
    db_path = str(tmp_path / "truth.db")
    store = EventStore(db_path)
    store.close()
    projector = ReadModelProjector(
        db_path, rebuild_log_path=str(tmp_path / "rebuild.jsonl")
    )
    query = ReadModelQuery(db_path)
    port = FakeEventPort()
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel = (projector, query)
    router._readmodel_enabled = True
    calls = {"catch_up": 0}

    def catch_up():
        calls["catch_up"] += 1
        return None

    router._readmodel_catch_up = catch_up  # type: ignore[assignment]
    try:
        with pytest.raises(ExecutionError) as ei:
            router.state("ses_" + "0" * 20)
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
        assert calls["catch_up"] == 0, f"未知 ses_ id 触发 catch_up: {calls}"
    finally:
        router.shutdown()
        query.close()
        projector.close()
        port.close()


# ---------------------------------------------------------------------------
# 3) active_session_ids：busy 扫描显式 reclaim=0
# ---------------------------------------------------------------------------


class _PollPool:
    def __init__(self, shards):
        self._shards = list(shards)

    def alive_shards(self):
        return list(self._shards)

    def shard_port(self, shard_id):
        return 1

    def shutdown(self):
        return None


def test_active_session_ids_sets_reclaim_zero_on_busy_scan():
    router = RouterService(
        pool=_PollPool(["shard-a"]), port=_PortStub(), config=_cfg(), controller=None
    )
    paths: list[str] = []

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        paths.append(path)
        return 200, {"sessions": [{"session_id": "ses_live", "state": "busy"}],
                     "next_cursor": None}

    try:
        router._http = fake_http  # type: ignore[assignment]
        busy, complete = router.active_session_ids(deadline_s=2.0)
        assert complete is True
        assert "ses_live" in busy
        assert paths and all("reclaim=0" in p for p in paths), paths
    finally:
        router.shutdown()


# ---------------------------------------------------------------------------
# 4) HTTP /session?reclaim=0 专用路径 + ExecutionService 不触发 reclaim
# ---------------------------------------------------------------------------


class _NoReclaimCfg:
    instance_id = "leafk-http"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


class _ReclaimService:
    def __init__(self):
        self.default_calls = 0
        self.no_reclaim_calls = 0

    def list_sessions(self, cursor, limit, state_filter):
        self.default_calls += 1
        return {"sessions": [], "next_cursor": None}

    def list_sessions_no_reclaim(self, cursor, limit, state_filter):
        self.no_reclaim_calls += 1
        return {"sessions": [{"session_id": "ses_busy", "state": "busy"}],
                "next_cursor": None}

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def test_http_session_list_reclaim_zero_uses_dedicated_lister():
    svc = _ReclaimService()
    app = ExecutionApp(service=svc, config=_NoReclaimCfg())
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
    )
    thread.start()
    host, port = "127.0.0.1", int(server.server_address[1])
    try:
        with urllib.request.urlopen(
            f"http://{host}:{port}/session?state=busy&reclaim=0", timeout=5.0
        ) as resp:
            status = int(resp.status)
            body = json.loads(resp.read().decode("utf-8"))
        assert status == 200, body
        assert body["sessions"][0]["session_id"] == "ses_busy", body
        assert svc.no_reclaim_calls == 1, svc.no_reclaim_calls
        assert svc.default_calls == 0, svc.default_calls
        # 默认无参数路径行为不变：仍走 list_sessions（reclaim 由分片执行面负责）。
        with urllib.request.urlopen(
            f"http://{host}:{port}/session?state=busy", timeout=5.0
        ) as resp2:
            assert int(resp2.status) == 200
        assert svc.default_calls == 1, svc.default_calls
    finally:
        try:
            app.stop()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


def test_execution_list_sessions_no_reclaim_skips_reclaim_sweep():
    svc = object.__new__(ExecutionService)
    svc._lock = threading.Lock()
    svc._sessions = {}
    calls: list[dict] = []
    svc.reclaim_expired_leases = (  # type: ignore[method-assign]
        lambda **kwargs: calls.append(kwargs) or {"reclaimed": 0}
    )
    svc._reclaim_on_read = False  # K2：默认读只观察、不触发 reclaim 扫描
    svc.list_sessions_no_reclaim(None, 50, None)
    assert calls == [], f"专用只读路径不得触发 reclaim: {calls}"
    svc.list_sessions(None, 50, None)
    assert calls == [], "默认 list_sessions（只观察）不得触发 reclaim 扫描"
    svc._reclaim_on_read = True  # 显式 EUREKA_RECLAIM_ON_READ 回退开关才触发
    svc.list_sessions(None, 50, None)
    assert len(calls) == 1, "显式开关开启后首屏才会触发 reclaim 扫描"


# ---------------------------------------------------------------------------
# 5) 200k 合成事件库：/session/status 与 /state streaming 路径不全扫
# ---------------------------------------------------------------------------


def _seed_big(path: str, total: int = BIG_TOTAL, agg: str = AGG_BIG) -> None:
    store = EventStore(path)
    store.close()
    conn = sqlite3.connect(path)
    try:
        rows = [(f"evt_{agg}_0", agg, 0, "session.created",
                 json.dumps({"session_id": agg, "agent": "eureka",
                             "created_at_ms": BASE_MS}),
                 1, None, None, 1, 1, BASE_MS)]
        rows.extend(
            (f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + seq)
            for seq in range(1, total)
        )
        conn.executemany(
            "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
            " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def _append_unknown(path: str, agg: str, seq: int) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
            " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (f"evt_{agg}_{seq}", agg, seq, "tool.requested", "{}", 1,
             None, None, 1, 1, BASE_MS + seq),
        )
        conn.commit()
    finally:
        conn.close()


def _vm_counter(conn: sqlite3.Connection, every: int = 100):
    state = {"calls": 0}

    def _handler():
        state["calls"] += 1
        return 0

    conn.set_progress_handler(_handler, every)
    return state


def test_200k_status_snapshot_and_state_streaming_do_not_full_scan(monkeypatch, tmp_path):
    db_path = str(tmp_path / "truth.db")
    _seed_big(db_path)
    monkeypatch.setenv("EUREKA_READMODEL_DB", db_path)
    monkeypatch.setenv("EUREKA_TRUTH_DB", db_path)
    projector = ReadModelProjector(
        db_path, rebuild_log_path=str(tmp_path / "rebuild.jsonl")
    )
    query = ReadModelQuery(db_path)
    port = _PortStub(db_path)
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel = (projector, query)
    router._readmodel_enabled = True
    router._readmodel_min_interval_s = 0.0  # 隔离 50ms 节流，测 catch_up 增量成本
    try:
        # 预热：首次 catch_up 允许全量补齐（一次性迁移成本）。
        rows = router.status_snapshot()
        assert any(row.get("session_id") == AGG_BIG for row in rows), rows[:3]
        applied_base = router._readmodel_applied_total
        conn = projector.source._conn  # noqa: SLF001 - 只读源连接，仅取证
        threshold = 4000

        # /session/status 路径：追加 1 条事件后只应增量扫 1 行。
        _append_unknown(db_path, AGG_BIG, BIG_TOTAL)
        counter = _vm_counter(conn)
        t0 = time.perf_counter()
        router.status_snapshot()
        elapsed_status_ms = (time.perf_counter() - t0) * 1000.0
        conn.set_progress_handler(None, 0)
        assert router._readmodel_applied_total == applied_base + 1, (
            router._readmodel_applied_total, applied_base)
        assert counter["calls"] < threshold, (
            f"status_snapshot 追加 1 条仍全扫: calls={counter['calls']}, "
            f"elapsed={elapsed_status_ms:.1f}ms"
        )
        assert elapsed_status_ms < 300.0, elapsed_status_ms

        # /state 路径：再追加 1 条，durable 读路径同样只应增量扫 1 行。
        _append_unknown(db_path, AGG_BIG, BIG_TOTAL + 1)
        counter2 = _vm_counter(conn)
        t1 = time.perf_counter()
        frame = router.state(AGG_BIG)
        elapsed_state_ms = (time.perf_counter() - t1) * 1000.0
        conn.set_progress_handler(None, 0)
        assert frame["session_id"] == AGG_BIG
        assert router._readmodel_applied_total == applied_base + 2, (
            router._readmodel_applied_total, applied_base)
        assert counter2["calls"] < threshold, (
            f"state 追加 1 条仍全扫: calls={counter2['calls']}, "
            f"elapsed={elapsed_state_ms:.1f}ms"
        )
        assert elapsed_state_ms < 300.0, elapsed_state_ms
    finally:
        router.shutdown()
        query.close()
        projector.close()
        port.close()
