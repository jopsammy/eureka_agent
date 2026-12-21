# -*- coding: utf-8 -*-
"""Leaf K · bridge compat 历史顺序等毫秒 tie（RED -> GREEN）。

2026-12-18 TUI 渲染错位与历史顺序修复（K2 内核侧，桥顺序区段）。

缺陷（RED）：
``u0_http_bridge._bp2_compat_messages_with_seq`` 仅按 ``created_at_ms`` 降序排序
（``projected.sort(key=_message_created_ms, reverse=True)``）。当两条消息
``created_at_ms`` 相等时，Python 稳定排序保留输入顺序（读面为 seq 升序 = 旧→新），
于是「最新在前」列表中等毫秒 tie 段实际变成旧→新，顺序与整体语义反转；
``_rewind_fetch_last_user_message_id`` 依赖「首个 user = 最后一条 user」，
会取到较旧的 user 消息 id（错误回滚边界）。

修复（GREEN）：排序 key 追加 ``seq`` 降序 tie-break（缺失 seq 视为 -1），
等毫秒时仍严格「新→旧」。

运行：
    python -m pytest modules/模块0_核适配层/test_20261218_compat_order_tiebreak.py -q
"""

from __future__ import annotations

import asyncio
import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


def _run(coro):
    return asyncio.run(coro)


def _tie_page() -> dict:
    same_ms = 1_700_000_000_000
    return {
        "session_id": "ses_tie",
        "next_cursor": None,
        "messages": [
            {"message_id": "m_old", "role": "user", "seq": 1,
             "created_at_ms": same_ms, "content": "old", "parts": []},
            {"message_id": "m_new", "role": "user", "seq": 2,
             "created_at_ms": same_ms, "content": "new", "parts": []},
        ],
    }


def test_compat_messages_equal_created_ms_orders_seq_desc(monkeypatch):
    """等毫秒 tie 仍须最新在前（seq 降序），不得保留输入 seq 升序。"""
    async def _fake_request_json(_method, _path, _json=None, *, params=None, **_kw):
        return _tie_page()

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    result = _run(bridge._bp2_compat_messages_with_seq("ses_tie"))
    assert result is not None
    assert [m["id"] for m in result] == ["m_new", "m_old"], (
        "等毫秒 tie 段必须按 seq 降序（新→旧），否则 newest-first 契约反转"
    )
    assert [m["seq"] for m in result] == [2, 1]


def test_rewind_last_user_message_equal_created_ms_picks_newest(monkeypatch):
    """功能性后果：等毫秒时 rewind 取最后一条 user 不得取到旧消息。"""
    async def _fake_request_json(_method, _path, _json=None, *, params=None, **_kw):
        return _tie_page()

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    mid = _run(bridge._rewind_fetch_last_user_message_id("ses_tie"))
    assert mid == "m_new", "rewind 边界必须指向最后一条 user（等毫秒 tie 取 seq 大者）"
