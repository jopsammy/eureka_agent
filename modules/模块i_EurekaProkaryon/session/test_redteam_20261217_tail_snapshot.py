# -*- coding: utf-8 -*-
"""红先证（2026-12-17）：tail=1 冷启动快照必须覆盖 durable readmodel 会话；无法判定时 fail-closed。

事故：2026-12-17 重启后 shard 内存为空，RouterService.event_tail_cursors_snapshot 返回 {}
→ /api/event?tail=1 default_after=-1 → 20 个历史会话从 seq 0 全量回放（ring 59682 帧）。
"""
from __future__ import annotations

import os
import sqlite3
import sys
from types import SimpleNamespace

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_REPO_ROOT = os.path.dirname(_PACKAGE_ROOT)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)
sys.path.insert(0, _MODULE_ROOT)

from session.router import ExecutionError, RouterService  # noqa: E402


class _HeadPort:
    """只提供 latest_event 的最小 EventPort 替身。"""

    def __init__(self, heads: dict[str, int], db_path: str | None = None):
        self._heads = dict(heads)
        if db_path is not None:
            self.db_path = db_path

    def latest_event(self, *, session_id: str):
        seq = self._heads.get(session_id)
        if seq is None:
            return None
        return {"aggregate_id": session_id, "seq": seq, "type": "session.created", "data": {}}

    def fetch_events(self, *, session_id=None, after_seq=-1, limit=200):
        seq = self._heads.get(str(session_id), -1)
        if seq <= after_seq:
            return []
        return [{"aggregate_id": str(session_id), "seq": seq, "type": "session.created",
                 "data": {}, "appended_at_ms": 1}]


def _new_router(port: _HeadPort) -> RouterService:
    return RouterService(pool=None, port=port, config=SimpleNamespace(lease_ttl_ms=5000))


def test_tail_snapshot_unions_durable_readmodel_sessions():
    """冷启动 _meta 为空 + readmodel 有历史会话 → 快照必须含 head（不得返回 {}）。"""
    port = _HeadPort({"ses_old_a": 261, "ses_old_b": 317})
    router = _new_router(port)
    router.discover_shard_sessions = lambda **kwargs: 0  # type: ignore[method-assign]
    router._readmodel_enumerate_all_sessions = lambda: [  # type: ignore[method-assign]
        {"session_id": "ses_old_a"},
        {"session_id": "ses_old_b"},
    ]
    snapshot = router.event_tail_cursors_snapshot()
    assert snapshot == {"ses_old_a": 261, "ses_old_b": 317}, snapshot


def test_tail_snapshot_fail_closed_when_cannot_enumerate_durable():
    """readmodel 不可用且内存 _meta 为空 → fail-closed（EUREKA_NOT_READY），不得静默全量回放。"""
    port = _HeadPort({"ses_old_a": 261})
    router = _new_router(port)
    router.discover_shard_sessions = lambda **kwargs: 0  # type: ignore[method-assign]
    router._readmodel_enumerate_all_sessions = lambda: None  # type: ignore[method-assign]
    with pytest.raises(ExecutionError) as excinfo:
        router.event_tail_cursors_snapshot()
    assert getattr(excinfo.value, "code", None) == "EUREKA_NOT_READY", excinfo.value


def _make_ledger_db(tmp_path, sessions=()) -> str:
    db = tmp_path / "truth.db"
    conn = sqlite3.connect(str(db))
    conn.execute(
        "CREATE TABLE event (event_id TEXT PRIMARY KEY, aggregate_id TEXT, "
        "seq INTEGER, type TEXT, data TEXT)")
    for sid in sessions:
        conn.execute(
            "INSERT INTO event (event_id, aggregate_id, seq, type, data) "
            "VALUES (?,?,?,?,?)",
            (f"evt_{sid}_0", sid, 0, "session.created", "{}"))
    conn.commit()
    conn.close()
    return str(db)


class _EmptyQuery:
    def list_sessions(self, **kwargs):
        return {"sessions": [], "next_cursor": None}


class _OkProjector:
    def catch_up(self):
        return {"applied": 0, "skipped_out_of_order": 0}


class _BoomProjector:
    def catch_up(self):
        raise RuntimeError("catch_up boom")


def _wire_fake_readmodel(router: RouterService, projector, query) -> None:
    router._ensure_readmodel = lambda: (projector, query)  # type: ignore[method-assign]


def test_tail_snapshot_fail_closed_when_readmodel_empty_but_durable_has_sessions(tmp_path):
    """readmodel catch_up 成功但投影为空、durable 账本有会话 → fail-closed（不得返回 {}）。"""
    db = _make_ledger_db(tmp_path, sessions=["ses_old_a"])
    port = _HeadPort({"ses_old_a": 261}, db_path=db)
    router = _new_router(port)
    router.discover_shard_sessions = lambda **kwargs: 0  # type: ignore[method-assign]
    _wire_fake_readmodel(router, _OkProjector(), _EmptyQuery())
    with pytest.raises(ExecutionError) as excinfo:
        router.event_tail_cursors_snapshot()
    assert getattr(excinfo.value, "code", None) == "EUREKA_NOT_READY", excinfo.value


def test_tail_snapshot_fail_closed_when_catch_up_fails(tmp_path):
    """readmodel 可用但 catch_up 抛错（即使此前 rounds>0）→ fail-closed。"""
    db = _make_ledger_db(tmp_path, sessions=[])
    port = _HeadPort({}, db_path=db)
    router = _new_router(port)
    router.discover_shard_sessions = lambda **kwargs: 0  # type: ignore[method-assign]
    router._readmodel_catchup_rounds = 1
    _wire_fake_readmodel(router, _BoomProjector(), _EmptyQuery())
    with pytest.raises(ExecutionError) as excinfo:
        router.event_tail_cursors_snapshot()
    assert getattr(excinfo.value, "code", None) == "EUREKA_NOT_READY", excinfo.value
    assert router._readmodel_catchup_failed is True


def test_tail_snapshot_allows_true_zero_sessions(tmp_path):
    """durable 账本确为 0 会话（空投影 + 无 meta）→ 允许返回 {}，不误伤合法零会话。"""
    db = _make_ledger_db(tmp_path, sessions=[])
    port = _HeadPort({}, db_path=db)
    router = _new_router(port)
    router.discover_shard_sessions = lambda **kwargs: 0  # type: ignore[method-assign]
    _wire_fake_readmodel(router, _OkProjector(), _EmptyQuery())
    assert router.event_tail_cursors_snapshot() == {}


def test_tail_snapshot_keeps_meta_when_readmodel_unavailable():
    """内存 _meta 有会话时 readmodel 不可用仍可用（既有测试路径零回归）。"""
    from session.router import SessionMeta

    port = _HeadPort({"ses_mem": 7})
    router = _new_router(port)
    router.discover_shard_sessions = lambda **kwargs: 0  # type: ignore[method-assign]
    router._meta["ses_mem"] = SessionMeta(
        session_id="ses_mem", agent="eureka", model={}, created_at_ms=0,
        shard_id="shard-1", seq=-1,
    )
    router._readmodel_enumerate_all_sessions = lambda: None  # type: ignore[method-assign]
    assert router.event_tail_cursors_snapshot() == {"ses_mem": 7}
