# -*- coding: utf-8 -*-
"""P1 投影鲁棒性地基：稳定 id/seq 暴露 + 桥历史顶层 projectionSeq（先红后绿）。

判据（对应用户需求 3）：
- [红/绿] 桥无参历史信封结构为 seq=[5,3,7] → 顶层 `projectionSeq == 7`；
  改前旧码信封无该字段（RED）。
- [绿] 每条 message 的 `seq` 逐字透传（不因兼容归一丢失）。
- [绿] 适配器 `_normalize_prokaryon_message` → `_project_message` 透传 `seq`。
- [绿] 原生分页端点顶层同样携带 `projectionSeq`（严格升序 seq 下 max）。
- [不变量] 空历史 / 无合法 seq → `projectionSeq == 0`；`data`/`messages` 语义不变。

变更档：.trae/documents/20261210_模块0_P1稳定id与seq地基审计.md
写面：仅本测试文件；不写产品 / public；不 spawn dev / 不碰端口 / 不碰共享核桥。
时间墙：模块级 watchdog 110s（§4.16 代码级）。
"""
from __future__ import annotations

import asyncio
import os
import sys
import threading
import time
from typing import Optional

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

WALL_S = 110.0
_STARTED = time.monotonic()
_WATCHDOG: Optional[threading.Timer] = None


def setup_module() -> None:
    global _WATCHDOG
    _WATCHDOG = threading.Timer(WALL_S, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def teardown_module() -> None:
    global _WATCHDOG
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
        _WATCHDOG = None


def _run(coro):
    return asyncio.run(coro)


class _CapturingHandler:
    """最小 self 替身：仅提供 `_send_json` / `_send_success` 捕获响应。"""

    def __init__(self) -> None:
        self.code: Optional[int] = None
        self.body = None

    def _send_json(self, code: int, body, **_kwargs) -> None:
        self.code = code
        self.body = body

    def _send_success(self, result) -> None:
        self.code = 200
        self.body = {"data": result}


# ---- ① 红先证（反事实）：旧信封无 projectionSeq ------------------------------------

def test_red_old_envelope_missing_projection_seq() -> None:
    """RED：改前信封仅 {data:[...]}，无 `projectionSeq`——同一判据必须失败。"""
    old_envelope = {"data": [{"id": "m1", "seq": 5}, {"id": "m2", "seq": 3}, {"id": "m3", "seq": 7}]}
    with pytest.raises(AssertionError):
        assert "projectionSeq" in old_envelope and old_envelope["projectionSeq"] == 7


# ---- ② 适配器 seq 透传（生产函数）---------------------------------------------------

def test_adapter_projects_seq_verbatim() -> None:
    """GREEN：核消息 seq → normalize.info.seq → project.seq 逐字透传。"""
    normalized = kernel._normalize_prokaryon_message({
        "message_id": "m_seq", "role": "assistant", "seq": 7,
        "created_at_ms": 1000, "parts": [],
    })
    proj = kernel._project_message(normalized)
    assert proj.get("seq") == 7, "适配器投影必须透传核 seq（不因归一丢失）"


def test_adapter_no_seq_not_fabricated() -> None:
    """不变量：核来源无 seq → 投影不含 seq（不伪造）。"""
    proj = kernel._project_message(
        kernel._normalize_prokaryon_message({"message_id": "m0", "role": "user", "parts": []})
    )
    assert "seq" not in proj


# ---- ③ 桥 helper：max(seq)，空/无 seq → 0 -----------------------------------------

def test_projection_seq_is_max_of_messages() -> None:
    """GREEN：seq=[5,3,7] → 7。"""
    messages = [{"id": "m1", "seq": 5}, {"id": "m2", "seq": 3}, {"id": "m3", "seq": 7}]
    assert bridge._projection_seq_from_messages(messages) == 7


def test_projection_seq_empty_or_missing_is_zero() -> None:
    """不变量：空 / 无合法 seq / 非 list → 0。"""
    assert bridge._projection_seq_from_messages([]) == 0
    assert bridge._projection_seq_from_messages([{"id": "m1"}, {"id": "m2", "seq": True}]) == 0
    assert bridge._projection_seq_from_messages(None) == 0


# ---- ④ 无参历史 handler 端到端：顶层 projectionSeq + 逐条 seq 透传 -----------------

def test_fetch_handler_envelope_has_projection_seq(monkeypatch) -> None:
    """GREEN（改前 RED：无该键）：no-param 历史信封顶层 projectionSeq=7，data seq 原样。"""
    messages = [
        {"id": "m1", "type": "user", "seq": 5},
        {"id": "m2", "type": "assistant", "seq": 3},
        {"id": "m3", "type": "assistant", "seq": 7},
    ]

    async def _fake_compat(_sid):
        return list(messages)

    monkeypatch.setattr(bridge, "_bp2_compat_messages_with_seq", _fake_compat)
    monkeypatch.setattr(bridge, "_bp8_message_cache_get", lambda _sid: None)
    monkeypatch.setattr(bridge, "_bp8_message_cache_put", lambda _sid, _data: 1)

    handler = _CapturingHandler()
    bridge._BridgeHandler._handle_fetch_session_messages(
        handler, {"sid": "ses_x", "_query": {}}
    )

    assert handler.code == 200
    assert handler.body.get("projectionSeq") == 7, "顶层 projectionSeq = max(message.seq)"
    assert [m["seq"] for m in handler.body["data"]] == [5, 3, 7], "逐条 seq 逐字透传"


def test_fetch_handler_empty_projection_seq_zero(monkeypatch) -> None:
    """不变量：确证空历史 → 顶层 projectionSeq=0（保守，不误清）。"""
    async def _fake_compat(_sid):
        return []

    async def _fake_verify(_sid):
        return None

    monkeypatch.setattr(bridge, "_bp2_compat_messages_with_seq", _fake_compat)
    monkeypatch.setattr(bridge, "_bp8_message_cache_get", lambda _sid: None)
    monkeypatch.setattr(bridge, "_verify_history_confirmed_empty", _fake_verify)

    handler = _CapturingHandler()
    bridge._BridgeHandler._handle_fetch_session_messages(
        handler, {"sid": "ses_x", "_query": {}}
    )
    assert handler.code == 200
    assert handler.body["data"] == []
    assert handler.body.get("projectionSeq") == 0


# ---- ⑤ 原生分页 handler：顶层 projectionSeq（升序 seq） ---------------------------

def test_native_handler_envelope_has_projection_seq(monkeypatch) -> None:
    """GREEN：?after_seq&limit 原生对象顶层 projectionSeq = max(seq)。"""
    raw = [
        {"message_id": "m1", "role": "user", "seq": 3},
        {"message_id": "m2", "role": "assistant", "seq": 5},
        {"message_id": "m3", "role": "assistant", "seq": 7},
    ]

    async def _fake_request_json(_method, _path, _json=None, *, params=None, **_kw):
        assert params["after_seq"] == -1
        return {"session_id": "ses_x", "messages": raw, "next_cursor": None}

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)

    handler = _CapturingHandler()
    bridge._BridgeHandler._handle_native_session_messages(
        handler, {"sid": "ses_x", "_query": {}}
    )
    assert handler.code == 200
    # 原生端点既有信封把整个载荷包在 `data` 下（{data:{session_id,messages,...}}），
    # projectionSeq 随之位于 payload 顶层（body["data"]["projectionSeq"]）。
    payload = handler.body["data"]
    assert payload.get("projectionSeq") == 7
    assert [m["seq"] for m in payload["messages"]] == [3, 5, 7]


# ---- ⑥ compat 投影保留逐条 seq（生产函数，单页新核） ------------------------------

def test_compat_messages_keep_seq_verbatim(monkeypatch) -> None:
    """GREEN：单页 compat 投影对 seq=[5,3,7] 逐条保留，max=7。"""
    async def _fake_request_json(_method, _path, _json=None, *, params=None, **_kw):
        return {
            "session_id": "ses_x",
            "next_cursor": None,
            "messages": [
                {"message_id": "m1", "role": "user", "seq": 5, "created_at_ms": 1000,
                 "content": "a", "parts": []},
                {"message_id": "m2", "role": "assistant", "seq": 3, "created_at_ms": 2000,
                 "parts": [{"part_id": "p2", "type": "text", "seq": 3,
                            "data": {"text": "b"}}]},
                {"message_id": "m3", "role": "assistant", "seq": 7, "created_at_ms": 3000,
                 "parts": [{"part_id": "p3", "type": "text", "seq": 7,
                            "data": {"text": "c"}}]},
            ],
        }

    monkeypatch.setattr(kernel, "_request_json", _fake_request_json)
    result = _run(bridge._bp2_compat_messages_with_seq("ses_x"))
    assert result is not None
    assert sorted(m["seq"] for m in result if "seq" in m) == [3, 5, 7]
    assert bridge._projection_seq_from_messages(result) == 7
