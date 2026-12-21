"""L-FixP · D2 RED/GREEN —— `/healthz` 计数缓存（消除每探针全表 COUNT）。

缺陷（L-P 定位）：`gateway.counters()` 每次健康探针都做 `SELECT COUNT(*) FROM event`
（events_appended_total / terminal_total 各一次）。

判据（两跑）：
- RED（修复前）：连调 10 次 `counters()` → `count_events` spy 被调 20 次（2 项/次）；
- GREEN（修复后）：spy 被调 0 次，且缓存值与真实 COUNT 一致，append 后继续准确递增。

代码级时间墙：本文件自带（单用例 ≤30s，触发 os._exit(97)）。
"""

from __future__ import annotations

import os
import sqlite3
import sys
import threading

import pytest

_MODULES_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.event.gateway import WriteGateway  # noqa: E402
from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    TERMINAL_TYPE,
    EventStore,
    new_event_id,
)


@pytest.fixture(autouse=True)
def _code_wall():
    timer = threading.Timer(30.0, lambda: os._exit(97))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


def _insert_raw(db_path: str, rows: list[tuple[str, str]]) -> None:
    conn = sqlite3.connect(db_path)
    try:
        seq_by_agg: dict[str, int] = {}
        for idx, (agg, etype) in enumerate(rows):
            seq = seq_by_agg.get(agg, -1) + 1
            seq_by_agg[agg] = seq
            conn.execute(
                "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
                " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (new_event_id(), agg, seq, etype, "{}", 1, None, None, 1, 1,
                 1700000000000 + idx),
            )
        conn.commit()
    finally:
        conn.close()


def _envelope(agg: str, token: int) -> dict:
    return {
        "event_id": new_event_id(),
        "aggregate_id": agg,
        "seq": None,
        "type": "message.user",
        "data": {},
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": None,
    }


def test_healthz_counters_use_cache_not_full_scan(tmp_path, monkeypatch):
    db_path = str(tmp_path / "truth.db")
    seed = EventStore(db_path)
    seed.close()
    # 4 条普通事件 + 2 条 terminal → 期望 total=6 / terminal=2
    # （直接 INSERT 不经 envelope 校验：仅为构造初始行数）
    _insert_raw(db_path, [
        ("agg_a", "message.user"), ("agg_a", "part.text"),
        ("agg_b", "message.user"), ("agg_b", "part.text"),
        ("agg_c", TERMINAL_TYPE), ("agg_d", TERMINAL_TYPE),
    ])

    store = EventStore(db_path)
    gateway = WriteGateway(store=store, token="lfixp-d2-token")
    real_count = store.count_events
    calls = {"n": 0}

    def _spy(*args, **kwargs):
        calls["n"] += 1
        return real_count(*args, **kwargs)

    monkeypatch.setattr(store, "count_events", _spy)
    try:
        last = None
        for _ in range(10):
            last = gateway.counters()
        assert calls["n"] == 0, (
            "healthz 仍触发全表 COUNT %d 次（期望 0）" % calls["n"])
        assert last["events_appended_total"] == 6, last
        assert last["terminal_total"] == 2, last

        # 写入后缓存继续准确（append + terminal 各 +1）
        new_agg = "ses_0123456789abcdef0123"
        lease = gateway.leases.acquire(new_agg, "lfixp-exec", "shard-1")
        token = int(lease["fencing_token"])
        store.append(_envelope(new_agg, token))
        after_append = gateway.counters()
        assert after_append["events_appended_total"] == 7, after_append

        store.terminal(new_agg, reason="completed", fencing_token=token)
        after_terminal = gateway.counters()
        assert after_terminal["events_appended_total"] == 8, after_terminal
        assert after_terminal["terminal_total"] == 3, after_terminal

        # 缓存 == 真实 COUNT（权威口径）
        assert after_terminal["events_appended_total"] == real_count()
        assert after_terminal["terminal_total"] == real_count(type=TERMINAL_TYPE)
        assert calls["n"] == 0, "统计过程中不得回退到全表 COUNT：%d" % calls["n"]
    finally:
        store.close()
