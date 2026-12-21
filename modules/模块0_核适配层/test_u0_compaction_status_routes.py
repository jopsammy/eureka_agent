# -*- coding: utf-8 -*-
"""U0 桥 · 压缩生命周期（GET 状态 / cancel / summarize 202）对接单测。

冻结契约（内核已实现，桥必须原样透传）：
- POST /api/session/:sid/summarize       -> 核 202 {ok,inflight,operation} / 200 noop / 409 busy
- GET  /api/session/:sid/compaction      -> 核 200 {ok,operation,can_compact,...}
- POST /api/session/:sid/compaction/cancel -> 核 202 {ok,state:"cancelling",operation} / 409

先红后绿（popper-sword coding 域）：
- 旧桥没有 GET /compaction 与 POST /compaction/cancel 路由 → _dispatch 落 404 = 红；
- 旧 summarize 经 `_send_success` 恒发 200 `{"data":...}`，丢掉内核 202 = 红；
- 修复后：新增两条路由、summarize 走状态保真转发 → 逐条转绿。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_compaction_status_routes.py -q
"""

import os
import sys
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULES_ROOT = os.path.dirname(_HERE)
for _p in (_HERE, _MODULES_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


_GET_BODY = {
    "ok": True,
    "operation": {"operation_id": "cmp_1", "state": "compacting", "can_cancel": True},
    "can_compact": False,
    "block_reason": "only_summary",
    "has_applied_compaction": True,
    "has_new_content": False,
}

_CANCEL_BODY = {
    "ok": True,
    "state": "cancelling",
    "operation": {"operation_id": "cmp_1", "state": "cancelling"},
}

_SUMMARIZE_202_BODY = {
    "ok": True,
    "inflight": True,
    "operation": {"operation_id": "cmp_1", "state": "compacting"},
}

_BUSY_409_BODY = {
    "code": "EUREKA_SESSION_CONFLICT",
    "message": "回合进行中禁止压缩（busy）",
    "details": {"reason": "busy"},
}


def _make_handler(path: str):
    """最小 fake handler：只有 path/headers 与可捕获的 _send_json。"""
    handler = object.__new__(bridge._BridgeHandler)
    handler.path = path
    handler.headers = {}
    captured = []

    def _send_json(status, payload, *a, **k):
        captured.append((status, payload))

    handler._send_json = _send_json
    return handler, captured


def _fake_tx(status, payload):
    """伪造 `_tx_http_json`：返回 (status, payload)，记录调用。"""
    calls = []

    async def _call(method, path, **kwargs):
        calls.append((method, path, kwargs))
        return status, payload

    _call.calls = calls
    return _call


def _fake_body(payload):
    """伪造 `_request_json`（旧路径）：仅返回 body，不带 status。"""
    async def _call(method, path, json_payload=None, **kwargs):
        return dict(payload)

    return _call


async def _fake_resolve(_sid, **_kwargs):
    return {"providerID": "deepseek", "modelID": "deepseek-flash"}


async def _fake_targets(_sid, **_kwargs):
    return []


def _compact_request(body):
    return {
        "capability": "compact",
        "method": "POST",
        "path": "/session/ses_x/summarize",
        "idempotency_key": "cap.compact:ses_x:h1",
        "body": body,
    }


def _patches_summarize(tx, body):
    return [
        mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=True),
        mock.patch.object(bridge, "resolve_summarize_model", new=_fake_resolve),
        mock.patch.object(bridge, "_fetch_compact_boundary_targets", new=_fake_targets),
        mock.patch.object(bridge, "_build_capability_request",
                          side_effect=lambda *a, **k: _compact_request(body)),
        mock.patch.object(bridge._kernel_cfg, "_tx_http_json", new=tx),
        mock.patch.object(bridge._kernel_cfg, "_request_json", new=_fake_body(body)),
        mock.patch.object(bridge._cap_ledger, "record", new=lambda *a, **k: None),
        mock.patch.object(bridge._cap_ledger, "is_replayable", return_value=False),
    ]


def test_get_compaction_route_passthrough_and_registered():
    """GET /api/session/:sid/compaction 已注册且原样透传 operation/can_compact。"""
    tx = _fake_tx(200, _GET_BODY)
    handler, captured = _make_handler("/api/session/ses_x/compaction")
    with mock.patch.object(bridge._kernel_cfg, "_tx_http_json", new=tx):
        handler.do_GET()

    assert captured, "GET /compaction 无响应（旧桥：404）"
    status, payload = captured[0]
    assert status == 200, f"期望 200，实际 {status}: {payload}"
    assert payload == _GET_BODY, f"应原样透传内核 body，实际 {payload}"
    assert tx.calls and tx.calls[0][0] == "GET", tx.calls
    assert tx.calls[0][1] == "/session/ses_x/compaction", tx.calls


def test_cancel_route_passthrough_202_and_registered():
    """POST /compaction/cancel 已注册且原样透传 202 与 body。"""
    tx = _fake_tx(202, _CANCEL_BODY)
    handler, captured = _make_handler("/api/session/ses_x/compaction/cancel")
    handler._read_json_body = lambda: {"operation_id": "cmp_1"}
    with mock.patch.object(bridge._kernel_cfg, "_tx_http_json", new=tx):
        handler.do_POST()

    assert captured, "POST /compaction/cancel 无响应（旧桥：404）"
    status, payload = captured[0]
    assert status == 202, f"期望 202，实际 {status}: {payload}"
    assert payload == _CANCEL_BODY, payload
    method, path, kwargs = tx.calls[0]
    assert (method, path) == ("POST", "/session/ses_x/compaction/cancel")
    assert kwargs.get("json_payload") == {"operation_id": "cmp_1"}


def test_summarize_202_operation_passthrough_not_502():
    """POST /summarize 内核 202 + operation 原样透传（不塌成 200 data / 502）。"""
    body = {"initiator": "human"}
    tx = _fake_tx(202, _SUMMARIZE_202_BODY)
    handler, captured = _make_handler("/api/session/ses_x/summarize")
    handler._read_json_body = lambda: dict(body)
    patches = _patches_summarize(tx, body)
    for p in patches:
        p.start()
    try:
        handler.do_POST()
    finally:
        for p in reversed(patches):
            p.stop()

    assert captured, "POST /summarize 无响应"
    status, payload = captured[0]
    assert status == 202, f"期望 202（异步 op），实际 {status}: {payload}"
    assert payload == _SUMMARIZE_202_BODY, f"应原样透传 operation body，实际 {payload}"
    assert "data" not in payload, "不得再套 {data} 包裹而改变形状"


def test_summarize_busy_409_stays_error():
    """busy 409 必须保持 409 错误（不得吞成 202/200/502）。"""
    body = {"initiator": "human"}
    tx = _fake_tx(409, _BUSY_409_BODY)
    handler, captured = _make_handler("/api/session/ses_x/summarize")
    handler._read_json_body = lambda: dict(body)
    patches = _patches_summarize(tx, body)
    for p in patches:
        p.start()
    try:
        handler.do_POST()
    finally:
        for p in reversed(patches):
            p.stop()

    assert captured, "POST /summarize 无响应"
    status, payload = captured[0]
    assert status == 409, f"busy 409 应保持 409，实际 {status}: {payload}"
    assert payload == _BUSY_409_BODY, payload


def test_summarize_202_not_blocked_by_compat_resolution_failure():
    """兼容模型/边界解析失败不得阻塞内核 202（旧实现会 400/500）。"""
    async def _raise_resolve(_sid, **_kwargs):
        raise RuntimeError("resolve boom")

    async def _raise_targets(_sid, **_kwargs):
        raise RuntimeError("targets boom")

    body = {"initiator": "human"}
    tx = _fake_tx(202, _SUMMARIZE_202_BODY)
    handler, captured = _make_handler("/api/session/ses_x/summarize")
    handler._read_json_body = lambda: dict(body)
    patches = [
        mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=True),
        mock.patch.object(bridge, "resolve_summarize_model", new=_raise_resolve),
        mock.patch.object(bridge, "_fetch_compact_boundary_targets", new=_raise_targets),
        mock.patch.object(bridge, "_build_capability_request",
                          side_effect=lambda *a, **k: _compact_request(body)),
        mock.patch.object(bridge._kernel_cfg, "_tx_http_json", new=tx),
        mock.patch.object(bridge._kernel_cfg, "_request_json", new=_fake_body(body)),
        mock.patch.object(bridge._cap_ledger, "record", new=lambda *a, **k: None),
        mock.patch.object(bridge._cap_ledger, "is_replayable", return_value=False),
    ]
    for p in patches:
        p.start()
    try:
        handler.do_POST()
    finally:
        for p in reversed(patches):
            p.stop()

    assert captured, "POST /summarize 无响应"
    status, payload = captured[0]
    assert status == 202, f"兼容解析失败仍应透传 202，实际 {status}: {payload}"
    assert payload == _SUMMARIZE_202_BODY, payload


def test_get_compaction_kernel_unreachable_is_503_not_fake_idle():
    """核不可达 → 503（不伪造 idle / 空 operation）。"""
    async def _boom(method, path, **kwargs):
        raise bridge.KernelConnectionError("核不可达 GET /compaction")

    handler, captured = _make_handler("/api/session/ses_x/compaction")
    with mock.patch.object(bridge._kernel_cfg, "_tx_http_json", new=_boom):
        handler.do_GET()

    assert captured, "GET /compaction 无响应"
    status, _payload = captured[0]
    assert status == 503, f"核不可达应 503，实际 {status}"
