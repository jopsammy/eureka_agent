# -*- coding: utf-8 -*-
"""fork 会话模型投影修复（2026-12-10，模块 i 修复叶；先红后绿）。

根因：``router._durable_state_frame`` 仅从 ``session.model.selected`` 绑定投影取模型；
fork 会话**无绑定事件**，读面 ``model`` 丢为 null → 桥 ``resolve_summarize_model`` 读
``/session`` 得 null → 压缩 400 ``compact 缺少 providerID/modelID``。而 ``session.created``
出生事实（``data.info.model`` / ``data.model_provider`` / ``data.model_id``）含模型。
``discover_shard_sessions`` 亦把 ``model={}`` 写死，使 child/fork 被发现纳入时读面丢模型。

红先证：修复前 ``_durable_state_frame`` 返回 ``model=None`` / discovery ``meta.model=={}``；
修复后返回真实模型。运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_fork_model_projection.py -q
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import router as R  # noqa: E402

SID = "ses_a3sphihf6qdhtjeysn2xg4r3"
BASE_MS = 1_700_000_000_000


class _FakePort:
    """账本只读端口替身（仅 ``fetch_events``）。"""

    db_path = None

    def __init__(self, events):
        self._events = list(events)

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        rows = sorted(self._events, key=lambda r: int(r["seq"]))
        if session_id is not None:
            rows = [r for r in rows if r["aggregate_id"] == session_id]
        if after_seq is not None and int(after_seq) >= 0:
            rows = [r for r in rows if int(r["seq"]) > int(after_seq)]
        return rows[: int(limit)]


def _created_event(sid, *, info_model=None, model_provider=None, model_id=None):
    data = {"session_id": sid, "agent": "eureka", "created_at_ms": BASE_MS, "title": "fork"}
    if info_model is not None:
        data["info"] = {"model": info_model}
    if model_provider is not None:
        data["model_provider"] = model_provider
    if model_id is not None:
        data["model_id"] = model_id
    return {"event_id": "e0", "aggregate_id": sid, "seq": 0, "type": "session.created",
            "data": data, "appended_at_ms": BASE_MS}


def _make(events, view):
    svc = R.RouterService(
        pool=None, port=_FakePort(events),
        config=SimpleNamespace(instance_id="t", instance_offset=0, port=0), controller=None)
    # 隔离 readmodel（只测 durable frame 的 model 投影逻辑）。
    svc.readmodel_state = lambda sid: view
    return svc


# ---------------------------------------------------------------------------
# 1) view 存在（rm_* 视图在）但无 session.model.selected → 从 session.created 出生事实取模型
# ---------------------------------------------------------------------------


def test_durable_state_frame_view_present_uses_created_model():
    events = [_created_event(SID, info_model={"id": "deepseek-flash", "providerID": "deepseek"})]
    view = {"state": "idle", "version": 2, "seq": 88, "updated_at_ms": BASE_MS + 1}
    svc = _make(events, view)
    frame = svc._durable_state_frame(SID)
    assert frame["model"] == {"provider": "deepseek", "model_id": "deepseek-flash"}, frame["model"]


def test_durable_state_frame_view_present_uses_model_provider_fields():
    # 形状二：data.model_provider / data.model_id（无 info.model）。
    events = [_created_event(SID, model_provider="deepseek", model_id="deepseek-flash")]
    view = {"state": "idle", "version": 2, "seq": 88, "updated_at_ms": BASE_MS + 1}
    svc = _make(events, view)
    frame = svc._durable_state_frame(SID)
    assert frame["model"] == {"provider": "deepseek", "model_id": "deepseek-flash"}, frame["model"]


# ---------------------------------------------------------------------------
# 2) view 缺失（readmodel 不可用）路径同样应用 fallback
# ---------------------------------------------------------------------------


def test_durable_state_frame_view_none_uses_created_model():
    events = [_created_event(SID, info_model={"id": "deepseek-flash", "providerID": "deepseek"})]
    svc = _make(events, None)
    frame = svc._durable_state_frame(SID)
    assert frame["model"] == {"provider": "deepseek", "model_id": "deepseek-flash"}, frame["model"]


# ---------------------------------------------------------------------------
# 3) 不伪造：无绑定且出生事实无模型 → 读面保持 null
# ---------------------------------------------------------------------------


def test_durable_state_frame_no_model_stays_null():
    events = [_created_event(SID)]
    view = {"state": "idle", "version": 0, "seq": 0, "updated_at_ms": BASE_MS}
    svc = _make(events, view)
    assert svc._durable_state_frame(SID)["model"] is None


# ---------------------------------------------------------------------------
# 4) 绑定优先：存在 session.model.selected 时以绑定覆盖出生事实
# ---------------------------------------------------------------------------


def test_durable_state_frame_binding_overrides_created():
    events = [
        _created_event(SID, info_model={"id": "deepseek-flash", "providerID": "deepseek"}),
        {"event_id": "e1", "aggregate_id": SID, "seq": 1, "type": "session.model.selected",
         "data": {"provider": "minimax", "model_id": "MiniMax-M4"}, "appended_at_ms": BASE_MS + 2},
    ]
    view = {"state": "idle", "version": 3, "seq": 90, "updated_at_ms": BASE_MS + 2}
    svc = _make(events, view)
    frame = svc._durable_state_frame(SID)
    assert frame["model"] == {"provider": "minimax", "model_id": "MiniMax-M4"}, frame["model"]


# ---------------------------------------------------------------------------
# 5) discovery 保留 shard 行的 model / variant
# ---------------------------------------------------------------------------


class _DiscPool:
    def __init__(self):
        self.bound: list[tuple] = []

    def alive_shards(self):
        return ["shard-1"]

    def shard_port(self, _shard_id):
        return 1234

    def bind_session(self, session_id, shard_id, state="idle"):
        self.bound.append((session_id, shard_id, state))

    def mark_dead(self, _shard_id):
        pass


def test_discover_shard_sessions_preserves_model_and_variant():
    pool = _DiscPool()
    svc = R.RouterService(
        pool=pool, port=_FakePort([]),
        config=SimpleNamespace(instance_id="t", instance_offset=0, port=0), controller=None)
    payload = {"sessions": [{
        "session_id": "ses_disc", "agent": "eureka", "state": "idle",
        "version": 2, "seq": 88, "created_at_ms": 1, "updated_at_ms": 1,
        "model": {"provider": "deepseek", "model_id": "deepseek-flash"},
        "variant": "v2",
    }], "next_cursor": None}
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(svc, "_http", lambda *a, **k: (200, payload))
        n = svc.discover_shard_sessions(force=True)
    assert n == 1 and "ses_disc" in svc._meta
    meta = svc._meta["ses_disc"]
    assert meta.model == {"provider": "deepseek", "model_id": "deepseek-flash"}, meta.model
    assert meta.variant == "v2", meta.variant


def test_discover_shard_sessions_illegal_model_falls_back_empty():
    pool = _DiscPool()
    svc = R.RouterService(
        pool=pool, port=_FakePort([]),
        config=SimpleNamespace(instance_id="t", instance_offset=0, port=0), controller=None)
    payload = {"sessions": [{
        "session_id": "ses_disc2", "agent": "eureka", "state": "idle",
        "version": 1, "seq": 0, "created_at_ms": 1, "updated_at_ms": 1,
        "model": "not-a-dict",
    }], "next_cursor": None}
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(svc, "_http", lambda *a, **k: (200, payload))
        assert svc.discover_shard_sessions(force=True) == 1
    assert svc._meta["ses_disc2"].model == {}


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
