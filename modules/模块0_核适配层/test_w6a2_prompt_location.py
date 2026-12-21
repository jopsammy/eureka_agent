# -*- coding: utf-8 -*-
"""W6-A2 支线U：U0 prompt `location` 透传（add-only）。

判据：
- adapter：`send_prompt(..., location={...})` 且 directory 为非空 str 时，
  prompt_async 的 payload 含 `location`；不传 location 时 payload 不含
  `location`（逐字旧行为）；directory 非非空 str 时不注入。
- bridge：`_handle_send_prompt` 读取 body 的 `location`，透传给 `send_prompt`
  与（attachments 分支的）`_send_prompt_with_attachments`。
- `_send_prompt_with_attachments`：带 location 时 prompt_async payload 含
  `location`；不带时不含（旧行为）。

红先证：实现前跑本文件，新判据用例应失败（RED）；实现后全绿（GREEN）。

跑法（仓库根）：
    python -m pytest "modules/模块0_核适配层/test_w6a2_prompt_location.py" -q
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


def _patch_request_json(monkeypatch, captured: dict, response=None) -> None:
    """替换 adapter 的 `_request_json`，捕获 json_payload，避免真实 HTTP。"""

    async def _fake(method, path, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["payload"] = kwargs.get("json_payload")
        return response

    monkeypatch.setattr(kernel, "_request_json", _fake)


# ---------------------------------------------------------------- adapter 组


def test_adapter_send_prompt_injects_location(monkeypatch) -> None:
    captured: dict = {}
    _patch_request_json(monkeypatch, captured)

    location = {"directory": "d:/proj/one"}
    result = _run(kernel.send_prompt("ses_loc", "hi", agent="eureka", location=location))

    assert result == {"id": "ses_loc"}
    assert captured["path"] == "/session/ses_loc/prompt_async"
    assert captured["payload"]["parts"] == [{"type": "text", "text": "hi"}]
    assert captured["payload"]["agent"] == "eureka"
    assert captured["payload"]["location"] == location


def test_adapter_send_prompt_omits_location_when_absent(monkeypatch) -> None:
    captured: dict = {}
    _patch_request_json(monkeypatch, captured)

    _run(kernel.send_prompt("ses_plain", "hi"))

    assert "location" not in captured["payload"], "不传 location 时不得新增字段（旧行为）"


def test_adapter_send_prompt_skips_location_without_directory(monkeypatch) -> None:
    captured: dict = {}
    _patch_request_json(monkeypatch, captured)

    _run(kernel.send_prompt("ses_guard", "hi", location={"directory": ""}))

    assert "location" not in captured["payload"], "directory 非非空 str 时不得注入"


# ---------------------------------------------------------------- bridge 组


def _patch_bridge_send_deps(monkeypatch) -> None:
    """把 `_run` 内的核访问/兜底面故障点替换为安全桩。"""

    async def _fake_fetch_state(_sid):
        return {}

    monkeypatch.setattr(bridge._kernel_cfg, "fetch_session_state", _fake_fetch_state)
    monkeypatch.setattr(bridge._hsg_signal, "prepare_prompt", lambda sid, txt: (txt, []))
    monkeypatch.setattr(bridge, "_b7_register_prompt_turn", lambda _sid: 0)
    monkeypatch.setattr(bridge, "_b7_start_prompt_poll", lambda *a, **k: None)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))


def test_bridge_send_prompt_forwards_location(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_send_prompt(session_id, prompt_text, agent=None, location=None):
        captured.update(session_id=session_id, prompt=prompt_text,
                        agent=agent, location=location)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    body = {
        "prompt": {"text": "hello"},
        "agent": "eureka",
        "location": {"directory": "d:/proj/two"},
    }
    handler._read_json_body.return_value = body
    sent: dict = {}
    handler._send_success.side_effect = lambda result: sent.update(result=result)

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_bridge"})

    assert captured["session_id"] == "ses_bridge"
    assert captured["agent"] == "eureka"
    assert captured["location"] == {"directory": "d:/proj/two"}, "location 必须透传给 send_prompt"
    assert sent["result"]["id"] == "ses_bridge"


def test_bridge_send_prompt_forwards_none_when_absent(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_send_prompt(session_id, prompt_text, agent=None, location=None):
        captured.update(location=location)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {"prompt": {"text": "hello"}}
    handler._send_success.side_effect = lambda result: None

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_bridge"})

    assert captured.get("location", "<missing>") is None, "无 location 时应显式传 None（adapter 侧 no-op）"


def test_bridge_send_prompt_forwards_location_to_attachments(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_with_attachments(session_id, text, agent, attachments, location=None):
        captured.update(session_id=session_id, text=text, agent=agent,
                        attachments=attachments, location=location)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "_send_prompt_with_attachments", _fake_with_attachments)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    attachments = [{"type": "file", "file_id": "file-api-1"}]
    body = {
        "prompt": {"text": "hello"},
        "attachments": attachments,
        "location": {"directory": "d:/proj/attach"},
    }
    handler._read_json_body.return_value = body
    handler._send_success.side_effect = lambda result: None

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_att"})

    assert captured["attachments"] == attachments
    assert captured["location"] == {"directory": "d:/proj/attach"}, "attachments 分支也必须透传 location"


# ------------------------------------------------ _send_prompt_with_attachments 组


def test_send_prompt_with_attachments_injects_location(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_request_json(method, path, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["payload"] = kwargs.get("json_payload")
        return None

    monkeypatch.setattr(bridge._kernel_cfg, "_request_json", _fake_request_json)

    attachments = [{"type": "file", "file_id": "f1"}]
    location = {"directory": "d:/proj/three"}
    result = _run(bridge._send_prompt_with_attachments(
        "ses_att", "hi", "eureka", attachments, location=location))

    assert result == {"id": "ses_att"}
    assert captured["path"] == "/session/ses_att/prompt_async"
    assert captured["payload"]["attachments"] == attachments
    assert captured["payload"]["location"] == location


def test_send_prompt_with_attachments_omits_location_when_absent(monkeypatch) -> None:
    captured: dict = {}

    async def _fake_request_json(method, path, **kwargs):
        captured["payload"] = kwargs.get("json_payload")
        return None

    monkeypatch.setattr(bridge._kernel_cfg, "_request_json", _fake_request_json)

    attachments = [{"type": "file", "file_id": "f1"}]
    _run(bridge._send_prompt_with_attachments("ses_att", "hi", None, attachments))

    assert "location" not in captured["payload"], "不带 location 时不得新增字段（旧行为）"
