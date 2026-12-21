# -*- coding: utf-8 -*-
"""f28 压缩 in-flight 409 语义修复单测（先红后绿，Popper coding 域）。

缺陷（2026-12-10）：核返回 **409 ``compaction_inflight``**（另一客户端/重复请求正在压缩）
时，桥 ``_forward_capability`` 把 409 经 ``error_status`` 统一映射成 **502**，
renderer 据此弹「操作失败」；但压缩实际已成功（DB 有 ``session.compaction``）。

修复目标：``capability=="compact"`` 且 409 原因为 ``compaction_inflight`` → 返回
**202** ``{"ok": true, "inflight": true, ...}``（非失败，表示"已在进行中"）；
``reason=busy`` 等其他 409 仍保持错误语义（502），不得一并吞。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_compaction_inflight_ack.py -q
红先证（旧实现）：上述 202 断言在修复前得 502 → 红。
"""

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


_COMPACT_REQUEST = {
    "capability": "compact",
    "method": "POST",
    "path": "/session/ses_x/summarize",
    "idempotency_key": "cap.compact:ses_x:h1",
    "body": {"model": "deepseek-flash"},
}


def _capture_handler(forward_error):
    """最小 fake handler：仅提供 ``_send_json`` 与 ``_forward_kernel``。"""
    handler = object.__new__(bridge._BridgeHandler)
    captured = []
    handler._send_json = lambda status, payload, *a, **k: captured.append(
        (status, payload)
    )

    def _forward_kernel(*a, **k):
        raise forward_error

    handler._forward_kernel = _forward_kernel
    return handler, captured


def _kernel_409(reason: str) -> "bridge.KernelConnectionError":
    exc = bridge.KernelConnectionError(
        f"核拒绝请求 HTTP 409: details.reason={reason} source=kernel-capability"
    )
    exc.http_status = 409
    return exc


def _run_forward(capability: str, forward_error):
    handler, captured = _capture_handler(forward_error)
    body = {"model": "deepseek-flash"} if capability == "compact" else None
    with mock.patch.object(
        bridge._madoka_gate, "is_madoka_enabled", return_value=True
    ), mock.patch.object(
        bridge, "_build_capability_request", return_value=dict(_COMPACT_REQUEST)
    ):
        handler._forward_capability(capability, "ses_x", body=body)
    return captured


def test_compact_409_compaction_inflight_returns_202_not_502():
    """核心红→绿断言：compact + 409 compaction_inflight → 202 非失败。"""
    captured = _run_forward("compact", _kernel_409("compaction_inflight"))
    assert len(captured) == 1, captured
    status, payload = captured[0]
    assert status == 202, f"期望 202（in-flight 非失败），实际 {status}: {payload}"
    assert payload == {
        "ok": True,
        "inflight": True,
        "capability": "compact",
        "session_id": "ses_x",
    }


def test_busy_409_stays_error_502():
    """对照：busy 409 是真实失败，不得被一并吞成 202。"""
    captured = _run_forward("compact", _kernel_409("busy"))
    assert len(captured) == 1, captured
    status, payload = captured[0]
    assert status == 502, f"busy 409 应保持 502 错误语义，实际 {status}: {payload}"


def test_non_compact_capability_409_inflight_not_swallowed():
    """对照：仅 compact 特判；其他能力即使读取到 compaction_inflight 也不得改语义。"""
    captured = _run_forward("fork", _kernel_409("compaction_inflight"))
    assert len(captured) == 1, captured
    status, _payload = captured[0]
    assert status == 502, f"非 compact 能力应保持 502，实际 {status}"


def test_helper_detects_only_inflight_409():
    """helper 判据：409 + compaction_inflight 为真；busy / 非 409 / 已修复文本为假。"""
    assert bridge._is_compaction_inflight_error(_kernel_409("compaction_inflight"))

    busy = _kernel_409("busy")
    assert not bridge._is_compaction_inflight_error(busy)

    no_status = bridge.KernelConnectionError(
        "请求包含 compaction_inflight 但无 HTTP 码"
    )
    assert not bridge._is_compaction_inflight_error(no_status)
