# -*- coding: utf-8 -*-
"""红先证（2026-12-17）：桥全局 tail/live 流必须丢弃内核误回放的历史帧（appended_at_ms 远早于建连）。

事故：内核 tail=1 冷启动退化为全量回放，桥把 20 个旧会话历史（含 18 个 session.created /
25 个 message.user）当 live 透传，task 合成器再合成 18 个 subagent-start。
"""
from __future__ import annotations

import asyncio
import os
import sys
import time

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_ROOT))
for _p in (_REPO_ROOT, _MODULE_ROOT, os.path.dirname(_MODULE_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


class _FakeInner:
    def __init__(self, rows):
        self._rows = list(rows)
        self.response = None

    async def aiter_raw(self):
        for row in self._rows:
            yield row

    async def aclose(self):
        return None


def _raw(sid: str, seq: int, etype: str, ms: int):
    return {
        "event_id": f"evt_{sid}_{seq}",
        "aggregate_id": sid,
        "seq": seq,
        "type": etype,
        "data": {"sessionID": sid, "info": {"id": sid}},
        "appended_at_ms": ms,
    }


def _collect(stream) -> list[dict]:
    async def _run():
        out = []
        async for evt in stream.aiter():
            out.append(dict(evt))
        return out

    return asyncio.run(_run())


def test_tail_fresh_stream_drops_old_replayed_history(monkeypatch):
    monkeypatch.setattr(
        bridge._kernel_cfg,
        "map_native_event_row",
        lambda raw, seen: [{"type": raw.get("type"), "data": raw.get("data")}],
    )
    now_ms = int(time.time() * 1000)
    old_ms = now_ms - 3600_000
    rows = [
        _raw("ses_old", 0, "session.created", old_ms),
        _raw("ses_old", 1, "message.user", old_ms + 1),
    ]
    stream = bridge._NativeMappedEventStream(_FakeInner(rows), tail_fresh=True)
    out = _collect(stream)
    assert out == [], f"tail 流不得透传历史回放帧: {out}"


def test_tail_fresh_stream_keeps_live_events(monkeypatch):
    monkeypatch.setattr(
        bridge._kernel_cfg,
        "map_native_event_row",
        lambda raw, seen: [{"type": raw.get("type"), "data": raw.get("data")}],
    )
    now_ms = int(time.time() * 1000)
    rows = [_raw("ses_live", 5, "message.user", now_ms + 5000)]
    stream = bridge._NativeMappedEventStream(_FakeInner(rows), tail_fresh=True)
    out = _collect(stream)
    assert len(out) == 1 and out[0]["type"] == "message.user", out


def test_tail_fresh_stream_drops_over_24h_old_replayed_history(monkeypatch):
    """超过 24h 的旧历史帧同样必须丢弃（不存在 24h 年龄豁免后门）。"""
    monkeypatch.setattr(
        bridge._kernel_cfg,
        "map_native_event_row",
        lambda raw, seen: [{"type": raw.get("type"), "data": raw.get("data")}],
    )
    now_ms = int(time.time() * 1000)
    old_ms = now_ms - 48 * 3600 * 1000
    rows = [_raw("ses_ancient", 0, "session.created", old_ms)]
    stream = bridge._NativeMappedEventStream(_FakeInner(rows), tail_fresh=True)
    out = _collect(stream)
    assert out == [], f"tail 流不得因 >24h 放行历史回放帧: {out}"


def test_tail_fresh_connected_at_ms_injection(monkeypatch):
    """夹具可显式注入建连时钟；生产默认走真实墙钟。"""
    monkeypatch.setattr(
        bridge._kernel_cfg,
        "map_native_event_row",
        lambda raw, seen: [{"type": raw.get("type"), "data": raw.get("data")}],
    )
    connected = 2_000_000_000_000
    rows = [
        _raw("ses_old", 0, "message.user", connected - 6000),
        _raw("ses_live", 1, "message.user", connected - 1000),
    ]
    stream = bridge._NativeMappedEventStream(
        _FakeInner(rows), tail_fresh=True, connected_at_ms=connected)
    out = _collect(stream)
    assert len(out) == 1 and (out[0].get("data") or {}).get("sessionID") == "ses_live", out


def test_tail_fresh_prelude_does_not_inject_history(monkeypatch):
    """tail_fresh 句柄上的 prelude（如 400 回落前快照的 remembered 游标补偿）不得注入历史。"""
    monkeypatch.setattr(
        bridge._kernel_cfg,
        "map_native_event_row",
        lambda raw, seen: [{"type": raw.get("type"), "data": raw.get("data")}],
    )
    old_ms = int(time.time() * 1000) - 600_000
    rows = [_raw("ses_gap", 9, "message.user", old_ms)]
    stream = bridge._NativeMappedEventStream(_FakeInner([]), tail_fresh=True)
    stream.prepend_raw(rows)
    out = _collect(stream)
    assert out == [], f"tail_fresh 句柄不得注入 prelude 历史帧: {out}"


def test_reconnect_prelude_is_not_filtered_as_replay(monkeypatch):
    """Last-Event-ID 续接/prelude 缺口补偿（可能早于建连数分钟）不得被过滤。"""
    monkeypatch.setattr(
        bridge._kernel_cfg,
        "map_native_event_row",
        lambda raw, seen: [{"type": raw.get("type"), "data": raw.get("data")}],
    )
    old_ms = int(time.time() * 1000) - 600_000
    rows = [_raw("ses_gap", 9, "message.user", old_ms)]
    stream = bridge._NativeMappedEventStream(_FakeInner([]), tail_fresh=False)
    stream.prepend_raw(rows)
    out = _collect(stream)
    assert len(out) == 1 and out[0]["type"] == "message.user", out
