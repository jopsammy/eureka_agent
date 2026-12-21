# -*- coding: utf-8 -*-
"""W 叶 W1：桥 kernel-first 会话删除语义单测（先红后绿）。

判据：
1. 核 409（busy/子会话/terminal_txn in-flight）→ 桥原样透传 409（阻断，不塌成 502）。
2. 核 503（能力不可用）→ 桥原样透传 503。
3. ``_handle_session_delete`` 以 ``not_found_ok=True`` 调能力转发（核 404 = 终态幂等成功）。
4. ND1：核 409/503 拒绝体的 partial/purged/failed_session_id/removed_events 透传到
   ``error.details``（并顶层 ``partial``），状态码不塌。
5. ND5：``_forward_kernel`` 在 ``not_found_ok`` 命中 404（结果为 None）时归一为
   显式 200 ``{"already_absent": true, "attachments": [], "purged": []}``。

红先证（修复前）：409/503 经 ``error_status`` 统一映射为 502 且丢弃 partial；
``_handle_session_delete`` 不传 ``not_found_ok``；404 归一为空 200 —— 下方断言在修复前均失败。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_session_delete_bridge_w1.py -q
"""

import asyncio
import os
import sys
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULES_ROOT = os.path.dirname(_HERE)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
if _MODULES_ROOT not in sys.path:
    sys.path.insert(0, _MODULES_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


def _kernel_error(status: int, response_json=None):
    exc = bridge.KernelConnectionError(f"核拒绝请求 HTTP {status}")
    exc.http_status = status
    if response_json is not None:
        exc.response_json = response_json
    return exc


def _capture_handler(forward_error):
    handler = object.__new__(bridge._BridgeHandler)
    captured = []
    handler._send_json = lambda status, payload, *a, **k: captured.append((status, payload))

    def _forward_kernel(*a, **k):
        raise forward_error

    handler._forward_kernel = _forward_kernel
    return handler, captured


def _run_forward(capability: str, forward_error):
    handler, captured = _capture_handler(forward_error)
    request = {
        "capability": capability,
        "method": "DELETE",
        "path": "/session/ses_x",
        "idempotency_key": f"cap.{capability}:ses_x",
        "body": None,
    }
    with mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=True), mock.patch.object(
        bridge, "_build_capability_request", return_value=dict(request)
    ):
        handler._forward_capability(capability, "ses_x", not_found_ok=True)
    return captured


def test_session_delete_409_passthrough_not_502():
    captured = _run_forward("session.delete", _kernel_error(409))
    assert len(captured) == 1, captured
    status, _payload = captured[0]
    assert status == 409, f"核 409 应原样透传（阻断），实际 {status}"


def test_session_delete_503_passthrough_not_502():
    captured = _run_forward("session.delete", _kernel_error(503))
    assert len(captured) == 1, captured
    status, _payload = captured[0]
    assert status == 503, f"核 503 应原样透传，实际 {status}"


def test_non_session_delete_409_stays_502():
    captured = _run_forward("fork", _kernel_error(409))
    assert len(captured) == 1, captured
    status, _payload = captured[0]
    assert status == 502, f"非 session.delete 能力 409 保持 502，实际 {status}"


def test_handle_session_delete_requests_not_found_ok():
    handler = object.__new__(bridge._BridgeHandler)
    seen = {}

    def _fake_forward(capability, sid, **kwargs):
        seen["capability"] = capability
        seen["sid"] = sid
        seen.update(kwargs)

    handler._forward_capability = _fake_forward
    handler._handle_session_delete({"sid": "ses_x"})

    assert seen["capability"] == "session.delete"
    assert seen["sid"] == "ses_x"
    assert seen.get("not_found_ok") is True


# ---------------- ND1：partial 透传 ----------------

_PARTIAL_BODY = {
    "ok": False,
    "partial": True,
    "session_id": "ses_x",
    "purged": ["ses_child"],
    "failed_session_id": "ses_child",
    "removed_events": 7,
    "error": {"code": "EUREKA_PURGE_PARTIAL", "message": "partial purge", "session_id": "ses_child"},
}


def test_session_delete_409_passes_partial_details():
    captured = _run_forward("session.delete", _kernel_error(409, _PARTIAL_BODY))
    assert len(captured) == 1, captured
    status, payload = captured[0]
    assert status == 409, f"核 409 应原样透传，实际 {status}"
    details = payload.get("error", {}).get("details")
    assert isinstance(details, dict), payload
    assert details.get("partial") is True
    assert details.get("purged") == ["ses_child"]
    assert details.get("failed_session_id") == "ses_child"
    assert details.get("removed_events") == 7
    assert payload.get("partial") is True, "顶层 partial 不得丢弃"
    # 既有 code/category/retryable 保持
    assert payload["error"]["code"] == payload["error"]["category"]


def test_session_delete_503_passes_partial_details():
    captured = _run_forward("session.delete", _kernel_error(503, _PARTIAL_BODY))
    assert len(captured) == 1, captured
    status, payload = captured[0]
    assert status == 503, f"核 503 应原样透传，实际 {status}"
    assert payload["error"]["details"]["purged"] == ["ses_child"]


# ---------------- ND5：404 归一 200 already_absent ----------------


def test_forward_kernel_not_found_normalized_to_already_absent():
    handler = object.__new__(bridge._BridgeHandler)
    captured = []
    handler._send_json = lambda status, payload, *a, **k: captured.append((status, payload))
    handler._send_success = lambda result: captured.append((200, {"data": result}))

    async def _fake_request_json(method, path, body=None, **kwargs):
        assert kwargs.get("not_found_ok") is True
        return None

    expected = {"already_absent": True, "attachments": [], "purged": []}
    with mock.patch.object(bridge._kernel_cfg, "_request_json", _fake_request_json), mock.patch.object(
        bridge._cap_ledger, "record", lambda *a, **k: None
    ), mock.patch.object(bridge, "_run_async", lambda coro: asyncio.run(coro)):
        handler._forward_kernel(
            "DELETE",
            "/session/ses_x",
            None,
            capability="session.delete",
            canonical_key="cap.session.delete:ses_x",
            session_id="ses_x",
            not_found_ok=True,
            empty_success_payload=expected,
        )

    assert captured == [(200, expected)], captured

