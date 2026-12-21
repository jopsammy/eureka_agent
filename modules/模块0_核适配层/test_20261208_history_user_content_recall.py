# -*- coding: utf-8 -*-
"""历史消息用户内容召回修复（F1 content 回退 / F2 分页）——红先证测试。

缺陷（2026-12-08）：重启后历史会话召回，user 消息只有 `rm_message.content`、
`rm_part` 为空（A1 事件模型），U0 `_normalize_prokaryon_message` 只从 parts 构造
→ 投影无 content → Cherry 历史用户消息零块。另 `fetch_session_messages` strict
分支无分页，内核默认 limit=50 → 长会话截断最近轮次。

工艺：红先证（两跑制）。本文件先于实现写就并跑 RED；实现后跑 GREEN。
- RED 主判据：user/assistant content 回退、桥级 content、分页参数/合并。
- 不变量（改前后都应绿）：已有 text part 不重复、空/纯空白不伪造、
  strict 异常上抛、legacy 路径逐字不变。

运行：
    python -m pytest modules/模块0_核适配层/test_20261208_history_user_content_recall.py -q
"""

import asyncio
import os
import sys

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


def _run(coro):
    return asyncio.run(coro)


# ---- F1：normalize content 回退合成 text part -------------------------------------


def test_user_content_fallback_to_text_part():
    """RED：user parts 为空 + content 非空 → 投影必须含该 text。"""
    normalized = kernel._normalize_prokaryon_message({
        "message_id": "m_user",
        "role": "user",
        "content": "历史用户消息",
        "parts": [],
    })
    proj = kernel._project_message(normalized)
    texts = [c for c in proj.get("content", []) if c.get("type") == "text"]
    assert [t.get("text") for t in texts] == ["历史用户消息"]


def test_assistant_content_fallback_appended():
    """RED：assistant 无 text part + content → 追加到末尾，保留原 parts 顺序。"""
    normalized = kernel._normalize_prokaryon_message({
        "message_id": "m_asst",
        "role": "assistant",
        "content": "助手历史回复",
        "parts": [
            {"part_id": "p1", "type": "step-finish", "seq": 0, "data": {"reason": "stop"}},
        ],
    })
    proj = kernel._project_message(normalized)
    types = [c.get("type") for c in proj["content"]]
    assert types[0] == "step-finish"
    assert types[-1] == "text"
    assert proj["content"][-1]["text"] == "助手历史回复"


def test_existing_text_part_not_duplicated():
    """不变量：已有 text part → 不重复合成 content。"""
    normalized = kernel._normalize_prokaryon_message({
        "message_id": "m2",
        "role": "user",
        "content": "消息级内容",
        "parts": [
            {"part_id": "p1", "type": "text", "seq": 0, "data": {"text": "已有正文"}},
        ],
    })
    proj = kernel._project_message(normalized)
    texts = [c.get("text") for c in proj["content"] if c.get("type") == "text"]
    assert texts == ["已有正文"]


def test_blank_content_not_fabricated():
    """不变量：content 纯空白 / 缺失 → 不伪造 content（不写空块）。"""
    for item in (
        {"message_id": "m_blank", "role": "user", "content": "   ", "parts": []},
        {"message_id": "m_missing", "role": "user", "parts": []},
    ):
        proj = kernel._project_message(kernel._normalize_prokaryon_message(item))
        assert "content" not in proj or not [
            c for c in proj.get("content", []) if c.get("type") == "text"
        ]


# ---- F1：桥级 compat 投影 -----------------------------------------------------------


def test_bridge_compat_user_content(monkeypatch):
    """RED：桥级 _bp2_compat_messages_with_seq 必须召回 user content。"""
    async def _fake_request_json(method, path, json_payload=None, *, params=None, **kwargs):
        return {
            "session_id": "ses_x",
            "next_cursor": None,
            "messages": [
                {
                    "message_id": "m_user",
                    "role": "user",
                    "seq": 0,
                    "created_at_ms": 1000,
                    "content": "历史用户消息",
                    "parts": [],
                },
            ],
        }

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    result = _run(bridge._bp2_compat_messages_with_seq("ses_x"))
    assert result and result[0]["content"][0]["text"] == "历史用户消息"


# ---- F2：strict 分页 ----------------------------------------------------------------


def test_fetch_messages_paginates_strict(monkeypatch):
    """RED：strict 分支按 after_seq/limit=200 翻页并按 next_cursor 合并。"""
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    calls: list = []
    pages = {
        -1: {
            "session_id": "ses_p",
            "next_cursor": 2,
            "messages": [
                {"message_id": "m1", "role": "user", "seq": 0,
                 "created_at_ms": 1000, "content": "第一页", "parts": []},
            ],
        },
        2: {
            "session_id": "ses_p",
            "next_cursor": None,
            "messages": [
                {"message_id": "m2", "role": "assistant", "seq": 2, "created_at_ms": 2000,
                 "parts": [{"part_id": "p1", "type": "text", "seq": 2,
                            "data": {"text": "第二页"}}]},
            ],
        },
    }

    async def _fake_request_json(method, path, json_payload=None, *, params=None, **kwargs):
        calls.append(dict(params or {}))
        return pages[params["after_seq"]]

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    messages = _run(kernel.fetch_session_messages("ses_p"))

    assert {m["id"] for m in messages} == {"m1", "m2"}
    assert messages[0]["id"] == "m2", "最新在前（created desc）"
    assert calls[0]["after_seq"] == -1 and calls[0]["limit"] == 200
    assert calls[1]["after_seq"] == 2 and calls[1]["limit"] == 200


def test_fetch_messages_paginates_str_cursor(monkeypatch):
    """RED：next_cursor 为数字字符串（router shard/raw-replay 返回 str）时仍续页合并。

    核 router shard/raw-replay 路径返回 str（execution.py:4001 / router.py:1855），
    readmodel 返回 int（query.py:242）；HTTP 边界后续统一为 str，适配器须两者兼容。
    """
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    calls: list = []
    pages = {
        -1: {
            "session_id": "ses_ps",
            "next_cursor": "2",
            "messages": [
                {"message_id": "m1", "role": "user", "seq": 0,
                 "created_at_ms": 1000, "content": "第一页", "parts": []},
            ],
        },
        2: {
            "session_id": "ses_ps",
            "next_cursor": None,
            "messages": [
                {"message_id": "m2", "role": "assistant", "seq": 2, "created_at_ms": 2000,
                 "parts": [{"part_id": "p1", "type": "text", "seq": 2,
                            "data": {"text": "第二页"}}]},
            ],
        },
    }

    async def _fake_request_json(method, path, json_payload=None, *, params=None, **kwargs):
        calls.append(dict(params or {}))
        return pages[params["after_seq"]]

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    messages = _run(kernel.fetch_session_messages("ses_ps"))

    assert {m["id"] for m in messages} == {"m1", "m2"}, "str 游标必须续到第 2 页"
    assert calls[1]["after_seq"] == 2 and calls[1]["limit"] == 200


def test_fetch_messages_strict_error_propagates(monkeypatch):
    """不变量：strict 分支异常仍上抛（不吞成空列表）。"""
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")

    async def _boom(*args, **kwargs):
        raise kernel.KernelConnectionError("boom")

    monkeypatch.setattr(kernel, "_request_json", _boom)
    with pytest.raises(kernel.KernelConnectionError):
        _run(kernel.fetch_session_messages("ses_e"))


def test_fetch_messages_legacy_unchanged(monkeypatch):
    """不变量：legacy（非 strict）路径逐字不变——无分页参数，数组直投影。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    seen_params: list = []

    async def _fake_request_json(method, path, json_payload=None, *, params=None, **kwargs):
        seen_params.append(params)
        return [{
            "info": {"id": "m1", "role": "user", "text": "旧消息", "time": {"created": 1}},
            "parts": [],
        }]

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    messages = _run(kernel.fetch_session_messages("ses_l"))

    assert messages[0]["id"] == "m1"
    assert messages[0]["content"] == [{"type": "text", "text": "旧消息"}]
    assert seen_params and seen_params[0] is None, "legacy 路径不得带分页参数"
