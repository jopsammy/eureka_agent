# -*- coding: utf-8 -*-
"""W6-A 支线B：U0 桥 `location` 透传补测（add-only）。

判据：
- adapter：`create_session(..., location={...})` 时 POST /session 的 payload 含 `location`；
  不传 location 时 payload 不含 `location`（逐字旧行为）；`location.directory` 非非空 str 时不注入。
- bridge：`POST /api/session` 读取 body 的 `location` 并透传给 `create_session`。

红先证：实现前跑本文件，含 location 的用例应失败（RED）；实现后全绿（GREEN）。

跑法（仓库根）：
    python -m pytest "modules/模块0_核适配层/test_w6a_location_passthrough.py" -q
"""

from __future__ import annotations

import asyncio
import os
import sys
from unittest import mock

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _run(coro):
    return asyncio.run(coro)


def _patch_request_json(monkeypatch, captured: dict, response: dict) -> None:
    """替换 adapter 的 `_request_json`，捕获 json_payload，避免真实 HTTP。"""

    async def _fake(method, path, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["payload"] = kwargs.get("json_payload")
        return response

    monkeypatch.setattr(kernel, "_request_json", _fake)


# ---------------------------------------------------------------- adapter 组


def test_adapter_create_session_injects_location(monkeypatch) -> None:
    captured: dict = {}
    _patch_request_json(monkeypatch, captured, {"id": "ses_loc"})

    location = {"directory": "d:/proj/one"}
    result = _run(kernel.create_session(agent="eureka", location=location))

    assert result["id"] == "ses_loc"
    assert captured["method"] == "POST"
    assert captured["payload"]["agent"] == "eureka"
    assert captured["payload"]["location"] == location


def test_adapter_create_session_omits_location_when_absent(monkeypatch) -> None:
    captured: dict = {}
    _patch_request_json(monkeypatch, captured, {"id": "ses_plain"})

    result = _run(kernel.create_session(agent="eureka"))

    assert result["id"] == "ses_plain"
    assert "location" not in captured["payload"], "不传 location 时不得新增字段（旧行为）"


def test_adapter_create_session_skips_location_without_directory(monkeypatch) -> None:
    captured: dict = {}
    _patch_request_json(monkeypatch, captured, {"id": "ses_guard"})

    _run(kernel.create_session(agent="eureka", location={"directory": ""}))

    assert "location" not in captured["payload"], "directory 非非空 str 时不得注入"


def test_adapter_create_session_reuse_path_unchanged(monkeypatch) -> None:
    """复用（session_id GET 探测）路径不因 location 改变：GET 命中即直接复用，不 POST。"""
    calls: list = []

    async def _fake(method, path, **kwargs):
        calls.append((method, path, kwargs.get("json_payload")))
        if method == "GET":
            return {"id": "ses_existing"}
        return {"id": "ses_new"}

    monkeypatch.setattr(kernel, "_request_json", _fake)

    result = _run(kernel.create_session(session_id="ses_existing", agent="eureka",
                                        location={"directory": "d:/proj/one"}))

    assert result["id"] == "ses_existing"
    assert [c[0] for c in calls] == ["GET"], "复用路径只应 GET 探测，不重新 POST"


# ---------------------------------------------------------------- bridge 组


def test_bridge_create_session_forwards_location(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_create_session(**kwargs):
        captured.update(kwargs)
        return {"id": "ses_bridge", "agent": kwargs.get("agent")}

    monkeypatch.setattr(bridge, "create_session", _fake_create_session)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))
    monkeypatch.setattr(bridge._hsg_signal, "note_session_created", lambda *a, **k: None)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    body = {"agent": "eureka", "location": {"directory": "d:/proj/two"}}
    handler._read_json_body.return_value = body
    sent: dict = {}
    handler._send_success.side_effect = lambda result: sent.update(result=result)

    bridge._BridgeHandler._handle_create_session(handler, {})

    assert captured["agent"] == "eureka"
    assert captured["location"] == {"directory": "d:/proj/two"}, "location 必须透传到 create_session"
    assert sent["result"]["id"] == "ses_bridge"


def test_bridge_create_session_forwards_none_when_absent(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_create_session(**kwargs):
        captured.update(kwargs)
        return {"id": "ses_bridge"}

    monkeypatch.setattr(bridge, "create_session", _fake_create_session)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))
    monkeypatch.setattr(bridge._hsg_signal, "note_session_created", lambda *a, **k: None)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {"agent": "eureka"}
    handler._send_success.side_effect = lambda result: None

    bridge._BridgeHandler._handle_create_session(handler, {})

    assert captured.get("location", "<missing>") is None, "无 location 时应显式传 None（adapter 侧 no-op）"
