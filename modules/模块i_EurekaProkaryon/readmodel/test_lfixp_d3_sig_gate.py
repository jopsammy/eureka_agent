"""L-FixP · D3 RED/GREEN —— `_readmodel_catch_up` 账本签名门。

缺陷（L-P 定位）：`RouterService._readmodel_catch_up()` 只有 50ms 时间节流，无「账本
MAX(rowid) 未变则跳过」门控；list/state/message 每次越过节流都全量 `catch_up()`。

判据（两跑）：
- RED（修复前）：账本不变，连续 6 次调用 → `catch_up` spy 计数 = 6（每次全扫）；
- GREEN（修复后）：账本不变 → 计数恒为 1；账本前进（新行）/ 峰值行删除 / DB 切换 → 计数 +1。

代码级时间墙：本文件自带（单用例 ≤30s，触发 os._exit(97)）。
"""

from __future__ import annotations

import os
import sqlite3
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "session"),
              os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from router import RouterService  # noqa: E402


@pytest.fixture(autouse=True)
def _code_wall():
    timer = threading.Timer(30.0, lambda: os._exit(97))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


class _SpyProjector:
    def __init__(self) -> None:
        self.calls = 0

    def catch_up(self):
        self.calls += 1
        return {"applied": 0, "skipped_out_of_order": 0}

    def close(self):
        return None


class _QueryStub:
    def close(self):
        return None


class _PoolStub:
    def shutdown(self):
        return None


class _PortStub:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def counters(self):
        return {}

    def close(self):
        return None


def _cfg() -> SimpleNamespace:
    return SimpleNamespace(instance_id="lfixp-d3", instance_offset=0, port=0)


def _seed_event(db_path: str, n: int, tag: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        base = conn.execute("SELECT COALESCE(MAX(seq), -1) FROM event WHERE aggregate_id=?",
                            (tag,)).fetchone()[0]
        for i in range(n):
            seq = int(base) + 1 + i
            conn.execute(
                "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                ("evt_%s_%d" % (tag, seq), tag, seq, "message.user",
                 "{}", 1, None, None, 1, 1, 1700000000000 + seq),
            )
        conn.commit()
    finally:
        conn.close()


def _new_router(db_path: str, monkeypatch) -> tuple[RouterService, _SpyProjector]:
    monkeypatch.setenv("EUREKA_READMODEL_DB", db_path)
    monkeypatch.setenv("EUREKA_TRUTH_DB", db_path)
    monkeypatch.setenv("EUREKA_ROUTER_READMODEL", "1")
    monkeypatch.setenv("EUREKA_ROUTER_READMODEL_CATCHUP_MS", "0")
    router = RouterService(pool=_PoolStub(), port=_PortStub(db_path), config=_cfg(),
                           controller=None)
    spy = _SpyProjector()
    router._readmodel = (spy, _QueryStub())
    return router, spy


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "truth.db")
    store = EventStore(path)
    store.close()
    _seed_event(path, 3, "agg_seed")
    return path


def test_d3_ledger_unchanged_skips_catch_up(db_path, monkeypatch):
    router, spy = _new_router(db_path, monkeypatch)
    try:
        router._readmodel_catch_up()
        assert spy.calls == 1, "首调必须执行一次 catch_up，实际=%d" % spy.calls

        for _ in range(5):
            router._readmodel_catch_up()
        assert spy.calls == 1, (
            "账本未变但 catch_up 被重复全扫：calls=%d（期望 1）" % spy.calls)

        _seed_event(db_path, 1, "agg_seed")
        router._readmodel_catch_up()
        assert spy.calls == 2, "账本新增后必须 catch_up，实际=%d" % spy.calls
    finally:
        router.shutdown()


def test_d3_ledger_truncation_invalidates(db_path, monkeypatch):
    router, spy = _new_router(db_path, monkeypatch)
    try:
        router._readmodel_catch_up()
        assert spy.calls == 1

        # 删除峰值 rowid（模拟截断/回退）：MAX 下降 → 必须失效并 catch_up。
        conn = sqlite3.connect(db_path)
        try:
            max_rowid = conn.execute("SELECT MAX(rowid) FROM event").fetchone()[0]
            conn.execute("DELETE FROM event WHERE rowid = ?", (int(max_rowid),))
            conn.commit()
        finally:
            conn.close()
        router._readmodel_catch_up()
        assert spy.calls == 2, "账本 MAX 下降后必须 catch_up，实际=%d" % spy.calls
    finally:
        router.shutdown()


def test_d3_db_switch_forces_catch_up(db_path, tmp_path, monkeypatch):
    router, spy = _new_router(db_path, monkeypatch)
    other = str(tmp_path / "other.db")
    store = EventStore(other)
    store.close()
    _seed_event(other, 3, "agg_other")  # MAX(rowid) 与首个库可能相同
    try:
        router._readmodel_catch_up()
        assert spy.calls == 1

        # 切换账本路径（轮转/切库）：即使 MAX(rowid) 数值相同也必须失效。
        monkeypatch.setenv("EUREKA_READMODEL_DB", other)
        monkeypatch.setenv("EUREKA_TRUTH_DB", other)
        router._readmodel_catch_up()
        assert spy.calls == 2, "DB 路径变化后必须 catch_up，实际=%d" % spy.calls
    finally:
        router.shutdown()
