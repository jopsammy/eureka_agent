"""R-12（F702 面-B 残差）：`fetch_session_busy` 定向读的形状漂移必须 fail-closed。

契约（与同文件 `fetch_session_state` 的 `TX_UNAVAILABLE` 对齐）：
  * `/session/{id}/state` 形状漂移（非 object、缺 `state`、`state` 类型错 int/list/null、
    条目非 dict）→ `KernelShapeError`（**不得静默 False 当 idle**）；
  * 良性帧（busy/idle/terminal/add-only 额外键）语义不变（busy ⇔ `state=="busy"`）；
  * 旧 status 表兼容（`{session_id: {"type": ...}}`）保留；
  * `EUREKA_BUSY_DIRECTED=0` 全表回退（`GET /session/status`）仍生效。

用 `httpx.MockTransport` 注入 fake kernel，无需真核。
"""
from __future__ import annotations

import asyncio
import os
import re
import sys

import httpx
import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_" + "a" * 24


class _Router:
    def __init__(self, state_body, status_table=None, state_status=200):
        self.state_body = state_body
        self.status_table = status_table if status_table is not None else {}
        self.state_status = state_status
        self.calls: list[str] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        p = request.url.path
        if p == "/api/health":
            return httpx.Response(200, json={"ok": True})
        if p == "/session/status":
            self.calls.append("/session/status")
            return httpx.Response(200, json=self.status_table)
        if re.match(r"^/session/[^/]+/state$", p):
            self.calls.append("/state")
            return httpx.Response(self.state_status, json=self.state_body)
        self.calls.append("other")
        return httpx.Response(404, json={"code": "EUREKA_NOT_FOUND"})


@pytest.fixture()
def directed(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.delenv("EUREKA_BUSY_DIRECTED", raising=False)
    old = kernel.KERNEL_TRANSPORT
    yield
    kernel.KERNEL_TRANSPORT = old


def _with(router, fn):
    old = kernel.KERNEL_TRANSPORT
    kernel.KERNEL_TRANSPORT = httpx.MockTransport(router.handler)
    try:
        return fn()
    finally:
        kernel.KERNEL_TRANSPORT = old


def _busy(router):
    def go():
        try:
            asyncio.run(kernel.fetch_session_busy(SID))  # warmup
        except Exception:  # noqa: BLE001
            pass
        return asyncio.run(kernel.fetch_session_busy(SID))
    return _with(router, go)


DRIFT = {
    "array": [],
    "sid_nondict": {SID: "x"},
    "missing_state": {"session_id": SID, "version": 1, "seq": 2},
    "state_int": {"state": 123},
    "state_list": {"state": ["busy"]},
    "state_null": {"state": None},
}


@pytest.mark.parametrize("name", list(DRIFT))
def test_directed_shape_drift_fail_closed(directed, name):
    with pytest.raises(kernel.KernelShapeError):
        _busy(_Router(DRIFT[name]))


@pytest.mark.parametrize("body,expect_busy", [
    ({"state": "busy", "session_id": SID, "version": 1}, True),
    ({"state": "idle"}, False),
    ({"state": "terminal"}, False),
    ({"state": "busy", "unk": 1, "extra": {"a": 2}}, True),
    ({SID: {"type": "busy"}}, True),   # 旧 status 表兼容
    ({SID: {"type": "idle"}}, False),
])
def test_directed_benign_and_legacy_table(directed, body, expect_busy):
    r = _Router(body)
    assert _busy(r) is expect_busy
    assert "/state" in r.calls and "/session/status" not in r.calls


def test_directed_zero_falls_back_to_full_table(directed, monkeypatch):
    monkeypatch.setenv("EUREKA_BUSY_DIRECTED", "0")
    r = _Router({"state": "busy"}, status_table={SID: {"type": "busy"}, "ses_other": {"type": "idle"}})
    assert _busy(r) is True
    assert "/session/status" in r.calls and "/state" not in r.calls


@pytest.mark.parametrize("name", list(DRIFT))
def test_canonical_state_drift_is_tx_unavailable(directed, name):
    r = _Router(DRIFT[name])
    with pytest.raises(kernel.TerminationError) as ei:
        _with(r, lambda: asyncio.run(kernel.fetch_session_state(SID)))
    assert ei.value.code == "TX_UNAVAILABLE"
