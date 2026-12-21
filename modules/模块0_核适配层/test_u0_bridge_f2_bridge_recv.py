# -*- coding: utf-8 -*-
"""F702 面-E F2：桥侧 `bridge-recv` 逐跳打点补测（BRG-134）。

语义：`POST /api/session/:sid/interrupt` 的 `_handle_interrupt_session` 在转发核前后
记录 `[eureka-timing] hop=bridge-recv sid=... recv_epoch_ms=... fwd_epoch_ms=...
own_ms=... total_ms=...` 一行日志；纯观测，不改返回体与控制流。

红先证：先用 `logger.disabled=True` 消融打点 -> 断言日志缺席（旧判据红）；复原 -> 断言到场（绿）。
"""

from __future__ import annotations

import logging
from unittest import mock

from 模块0_核适配层 import u0_http_bridge as bridge


def test_bridge_recv_emits_timing_and_forwards_result(monkeypatch, caplog) -> None:
    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {}
    forwarded: dict = {}
    handler._send_success.side_effect = lambda result: forwarded.update(result=result)

    def _fake_run_async(coro):
        coro.close()  # 只测打点，不真正打到核
        return {"session_id": "ses_f2", "noop": True}

    monkeypatch.setattr(bridge, "_run_async", _fake_run_async)

    with caplog.at_level(logging.INFO, logger="u0.bridge"):
        # ---- RED 臂：关闭打点 -> 关键行不得出现（证明断言非恒真） ----
        old_disabled = bridge.logger.disabled
        bridge.logger.disabled = True
        try:
            bridge._BridgeHandler._handle_interrupt_session(handler, {"sid": "ses_f2"})
        finally:
            bridge.logger.disabled = old_disabled
        assert "hop=bridge-recv" not in caplog.text

        # ---- GREEN 臂：打点启用 -> 行到场且字段齐全 ----
        caplog.clear()
        bridge._BridgeHandler._handle_interrupt_session(handler, {"sid": "ses_f2"})

    text = caplog.text
    assert "hop=bridge-recv" in text
    assert "sid=ses_f2" in text
    assert "recv_epoch_ms=" in text
    assert "fwd_epoch_ms=" in text
    assert "own_ms=" in text
    assert "total_ms=" in text
    # 纯观测：返回体原样透传（控制流不变）
    assert forwarded["result"] == {"session_id": "ses_f2", "noop": True}


def test_bridge_recv_does_not_mask_result_when_logging_fails(monkeypatch) -> None:
    """打点异常不得影响响应（观测面 fail-open）。"""
    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {}
    forwarded: dict = {}
    handler._send_success.side_effect = lambda result: forwarded.update(result=result)

    def _fake_run_async(coro):
        coro.close()
        return {"ok": True}

    monkeypatch.setattr(bridge, "_run_async", _fake_run_async)

    real_info = bridge.logger.info

    def _boom(*args, **kwargs):
        raise RuntimeError("logging backend down")

    bridge.logger.info = _boom
    try:
        bridge._BridgeHandler._handle_interrupt_session(handler, {"sid": "ses_x"})
    finally:
        bridge.logger.info = real_info

    assert forwarded["result"] == {"ok": True}
