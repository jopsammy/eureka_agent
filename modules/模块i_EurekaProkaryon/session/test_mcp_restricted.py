"""受限工具 agent 的 MCP spec 保留测试（K 收口）。

背景：``_run_turn_model_inner`` 对 ``allowed != 全量`` 的会话按 allowed 重建工具面，
曾丢弃 ``_turn_system_and_tools`` 已追加的 MCP spec，造成「可调用但不可见」不一致。
本测试直接驱动该受限重建分支（``_model_chat`` 注入哨兵以截获 tools），断言：

- 受限 agent（allowed 只含 read）仍保留 MCP spec（hub 可用/模拟 spec）；
- 无 MCP 时工具面与旧行为逐字一致（仅 allowed 内置工具）；
- allowed 过滤后为空且无 MCP → None（既有语义）。
"""

from __future__ import annotations

import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import execution  # noqa: E402


class _Captured(Exception):
    """哨兵：在首次 _model_chat 前截获 tools 并中止 turn。"""


def _mcp_spec() -> dict:
    return {
        "type": "function",
        "function": {
            "name": "mcp__srv__t",
            "description": "[MCP:srv] t",
            "parameters": {"type": "object", "properties": {}},
        },
    }


def _capture_tools(monkeypatch, *, mcp_specs, allowed):
    simulated = list(execution.TOOL_SPECS) + list(mcp_specs)
    monkeypatch.setattr(
        execution, "_turn_system_and_tools",
        lambda sess, config, user_text, system_builder=None: ("sys", simulated))
    monkeypatch.setattr(
        execution, "_mcp_tool_specs_for_turn", lambda agent=None: list(mcp_specs))

    service = execution.ExecutionService.__new__(execution.ExecutionService)
    service.config = object()
    service._runner_pool = lambda: object()
    service._model_messages = lambda sess: []
    service._turn_user_text = lambda sess, message_id: "please use tools"
    service._turn_cancelled = lambda sess, message_id: False
    service._merge_pending_attachments = lambda sess, messages: None
    service._maybe_renew_locked = lambda sess: None
    service.effective_tool_names = lambda sess: set(allowed)

    captured: dict = {}

    def _chat(sess, message_id, messages, tools):
        captured["tools"] = tools
        raise _Captured()

    service._model_chat = _chat
    sess = SimpleNamespace(lock=threading.Lock(), agent="custom-agent",
                           parent_id="", metadata={})
    with pytest.raises(_Captured):
        service._run_turn_model_inner(sess, "msg-1")
    return captured["tools"]


def _names(tools):
    return None if tools is None else {
        (spec.get("function") or {}).get("name") for spec in tools}


def test_restricted_agent_keeps_mcp_spec(monkeypatch):
    tools = _capture_tools(monkeypatch, mcp_specs=[_mcp_spec()], allowed={"read"})
    names = _names(tools)
    assert "read" in names and "mcp__srv__t" in names
    assert "write" not in names, "受限 allowed 过滤必须保留（不得放回未允许内置工具）"


def test_restricted_agent_without_mcp_matches_old_behavior(monkeypatch):
    tools = _capture_tools(monkeypatch, mcp_specs=[], allowed={"read"})
    expected = [spec for spec in execution.TOOL_SPECS
                if (spec.get("function") or {}).get("name") == "read"]
    assert tools == expected


def test_restricted_empty_allowed_without_mcp_is_none(monkeypatch):
    tools = _capture_tools(monkeypatch, mcp_specs=[], allowed=set())
    assert tools is None, "过滤后为空且无 MCP 时沿用既有 None 语义"
