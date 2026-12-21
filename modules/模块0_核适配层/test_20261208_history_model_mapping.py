# -*- coding: utf-8 -*-
"""历史消息 native `data.model` 映射补源（A1 项）——红先证测试。

缺陷（2026-12-08）：桥「单页 compat」在 `u0_http_bridge.py:5051-5062` 把原生
`data.model` 补进 `item["model"]`（str→`{"id":...}` / dict→原样），但适配器
`_normalize_prokaryon_message` 从不把 native `data.model` 映射进 `info.model`，
`_project_message`（:2080-2082）因此不产出 `proj["model"]` → 分页/快照/子会话
路径丢 modelId → 渲染层头像灰。

工艺：红先证（两跑制）。本文件先于实现写就并跑 RED；实现后跑 GREEN。
- RED 主判据：str / dict 形态 native `data.model` → 投影含 `model`。
- 不变量（改前后都应绿）：缺失不伪造、已有 text part 不重复、空/纯空白不伪造。

运行：
    python -m pytest modules/模块0_核适配层/test_20261208_history_model_mapping.py -q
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


def _run(coro):
    return asyncio.run(coro)


def _project_single(item):
    """经 `_project_prokaryon_messages` 走完整 normalize→project 链路，取单条记录。"""
    records = kernel._project_prokaryon_messages({"messages": [item]})
    assert len(records) == 1
    return records[0]


# ---- ① str 形态：data.model = "deepseek-flash" → model.id ---------------------------


def test_native_model_str_mapped_to_model_id():
    """RED：native `data.model` 为 str → 投影 `record["model"]["id"]` 还原。"""
    record = _project_single({
        "message_id": "m1",
        "role": "assistant",
        "data": {"model": "deepseek-flash"},
        "parts": [{"part_id": "p1", "type": "text", "seq": 0,
                   "data": {"text": "hi"}}],
    })
    assert record["model"] == {"id": "deepseek-flash"}


# ---- ② dict 形态：data.model = {"id":"x","name":"y"} → 原样 --------------------------


def test_native_model_dict_mapped_verbatim():
    """RED：native `data.model` 为 dict → 投影原样搬运。"""
    record = _project_single({
        "message_id": "m2",
        "role": "assistant",
        "data": {"model": {"id": "x", "name": "y"}},
        "parts": [{"part_id": "p1", "type": "text", "seq": 0,
                   "data": {"text": "hi"}}],
    })
    assert record["model"] == {"id": "x", "name": "y"}


# ---- ③ 缺失 / 空串 / 其它类型：不伪造 ----------------------------------------------


def test_native_model_absent_not_fabricated():
    """不变量：无 `data.model` → 记录不含 `model`（不伪造）。"""
    record = _project_single({
        "message_id": "m3",
        "role": "assistant",
        "data": {"usage": {"prompt_tokens": 1, "completion_tokens": 2}},
        "parts": [{"part_id": "p1", "type": "text", "seq": 0,
                   "data": {"text": "hi"}}],
    })
    assert "model" not in record


def test_native_model_empty_or_other_type_not_fabricated():
    """不变量：空串 / 非 str|dict → 不写 model（不伪造）。"""
    for model_value in ("", 123, ["x"], None):
        record = _project_single({
            "message_id": "m4",
            "role": "assistant",
            "data": {"model": model_value},
            "parts": [{"part_id": "p1", "type": "text", "seq": 0,
                       "data": {"text": "hi"}}],
        })
        assert "model" not in record, f"model={model_value!r} 不应伪造"


# ---- ④ 端到端：分页 fetch_session_messages 带 data.model ----------------------------


def test_fetch_messages_paginated_carries_model(monkeypatch):
    """RED：strict 分页路径召回的历史 assistant 消息投影含 model.id。"""
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    pages = {
        -1: {
            "session_id": "ses_m",
            "next_cursor": 1,
            "messages": [
                {"message_id": "m1", "role": "assistant", "seq": 0,
                 "created_at_ms": 1000, "data": {"model": "deepseek-flash"},
                 "parts": [{"part_id": "p1", "type": "text", "seq": 0,
                            "data": {"text": "第一页"}}]},
            ],
        },
        1: {
            "session_id": "ses_m",
            "next_cursor": None,
            "messages": [
                {"message_id": "m2", "role": "assistant", "seq": 1,
                 "created_at_ms": 2000, "data": {"model": "deepseek-flash"},
                 "parts": [{"part_id": "p2", "type": "text", "seq": 1,
                            "data": {"text": "第二页"}}]},
            ],
        },
    }

    async def _fake_request_json(method, path, json_payload=None, *, params=None, **kwargs):
        return pages[params["after_seq"]]

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    messages = _run(kernel.fetch_session_messages("ses_m"))

    assert {m["id"] for m in messages} == {"m1", "m2"}
    for m in messages:
        assert m.get("model", {}).get("id") == "deepseek-flash", m["id"]


# ---- 不变量：已有 text part 不重复、空 content 不伪造 --------------------------------


def test_existing_text_part_not_duplicated_with_model():
    """不变量：带 data.model 且已有 text part → 不重复合成 content。"""
    record = _project_single({
        "message_id": "m5",
        "role": "assistant",
        "content": "消息级内容",
        "data": {"model": "deepseek-flash"},
        "parts": [{"part_id": "p1", "type": "text", "seq": 0,
                   "data": {"text": "已有正文"}}],
    })
    texts = [c.get("text") for c in record["content"] if c.get("type") == "text"]
    assert texts == ["已有正文"]
    assert record["model"] == {"id": "deepseek-flash"}


def test_blank_content_not_fabricated_with_model():
    """不变量：带 data.model 但 content 纯空白/缺失 → 不伪造 content，model 仍搬运。"""
    for item in (
        {"message_id": "m6", "role": "assistant", "content": "   ",
         "data": {"model": "deepseek-flash"}, "parts": []},
        {"message_id": "m7", "role": "assistant",
         "data": {"model": "deepseek-flash"}, "parts": []},
    ):
        record = _project_single(item)
        assert "content" not in record or not [
            c for c in record.get("content", []) if c.get("type") == "text"
        ]
        assert record["model"] == {"id": "deepseek-flash"}
