"""K1 · `/session/status` 全量 `state()` 扇出修复的规模测试（1101 会话假死）。

已证缺陷：`_opencode_session_status` 对**每一个**会话调 `service.state(sid)`，核重启后
1101 会话全部命中 durable 分支（`fetch_events(limit=5000)`）→ `GET /session/status` 整体超时。

修复语义（本次断言）：
1. 快速路径 `state()` 调用次数 **= 候选 busy 数**，与**总会话数无关**（不随 N 线性增长）；
2. 列表行 `state` 滞后（idle）但执行态 busy → 仍判 busy（经 `active_session_ids`）；
3. 列表行 `state=="busy"` 但权威执行态 idle → 判 idle（候选经 `state()` 权威确认）；
4. busy 但不在列表页内 → 仍上报 busy（不漏报）；
5. `EUREKA_SESSION_STATUS_FAST=0` → 回退旧逐行实现（每会话一次 `state()`）；
6. service **无** `active_session_ids` callable → 回退旧实现（旧 fake / 无能力源）；
7. service 有 callable 但**抛错 / 分片扫描不完整** → **fail-closed 5xx**
   （`ExecutionError(EUREKA_NOT_READY, 503)`），**不**回退 legacy（避免重新引入 O(N) 假死）。
8. 响应形状 `{sid: {"type": "busy"|"idle"}}` 与 U0 busy 谓词不变。

时间墙：`session/conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from http_api import (  # noqa: E402
    ExecutionApp,
    _opencode_session_status,
    make_server,
)
from errors import ExecutionError  # noqa: E402
from router import RouterService  # noqa: E402


def _row(session_id: str, state: str = "idle", **extra) -> dict:
    row = {"session_id": session_id, "state": state}
    row.update(extra)
    return row


class _ScaleService:
    """最小 service 面：`active_session_ids` 给权威 busy；`state()` 逐次计数。"""

    def __init__(self, rows, authoritative=None, error_ids=(), scan_error=False,
                 scan_incomplete=False, has_scan=True):
        self._rows = [dict(r) for r in rows]
        self._authoritative = dict(authoritative or {})
        self._error_ids = set(error_ids or ())
        self._scan_error = scan_error
        self._scan_incomplete = scan_incomplete
        self._has_scan = has_scan
        self.state_calls: list[str] = []

    def list_sessions(self, cursor=None, limit=50, state_filter=None):
        return {"sessions": [dict(r) for r in self._rows], "next_cursor": None}

    def active_session_ids(self):
        # 统一契约：返回 (busy_set, complete: bool)。
        if self._scan_error:
            raise RuntimeError("scan boom")
        busy = {sid for sid, st in self._authoritative.items() if st == "busy"}
        return busy, (not self._scan_incomplete)

    def state(self, session_id):
        self.state_calls.append(session_id)
        if session_id in self._error_ids:
            raise RuntimeError("boom")
        return {"session_id": session_id,
                "state": self._authoritative.get(session_id, "idle")}

    # ExecutionApp 构造期需要的可选面
    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def _install_scan(monkeypatch, svc):
    """按 svc 是否具备 scan 决定代理：无快速源时隐藏 `active_session_ids`（模拟旧 fake）。"""
    if svc._has_scan:
        return svc

    class _NoScanProxy:
        def __getattr__(self, name):
            if name == "active_session_ids":
                raise AttributeError(name)  # 让 getattr(..., None) 取到 None
            return getattr(svc, name)

    return _NoScanProxy()


# ---------------------------------------------------------------------------
# 1) 规模：state() 调用次数 == busy 数，不随总会话数线性增长
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("total", [50, 500, 2000])
def test_state_calls_scale_with_busy_not_total(total):
    busy = {"ses_b0", "ses_b1", "ses_b2"}
    rows = [_row(f"ses_{i}", "idle") for i in range(total)]
    for sid in busy:
        rows.append(_row(sid, "idle"))  # 列表行滞后为 idle
    svc = _ScaleService(rows=rows, authoritative={sid: "busy" for sid in busy})

    result = _opencode_session_status(svc)

    busy_out = {sid for sid, info in result.items() if info["type"] == "busy"}
    assert busy_out == busy, (total, busy_out)
    assert len(result) == len(rows)
    assert len(svc.state_calls) == len(busy), (
        "state() 必须只对候选 busy 调用，实际=%d（total=%d）" %
        (len(svc.state_calls), total))
    assert set(svc.state_calls) == busy


def test_state_calls_zero_when_no_busy():
    rows = [_row(f"ses_{i}", "idle") for i in range(300)]
    svc = _ScaleService(rows=rows, authoritative={})
    result = _opencode_session_status(svc)
    assert all(info["type"] == "idle" for info in result.values())
    assert svc.state_calls == []


# ---------------------------------------------------------------------------
# 2/3/4) busy 判定来源与边界
# ---------------------------------------------------------------------------


def test_busy_detected_when_row_state_stale_idle():
    svc = _ScaleService(rows=[_row("ses_child", "idle")],
                        authoritative={"ses_child": "busy"})
    assert _opencode_session_status(svc) == {"ses_child": {"type": "busy"}}


def test_stale_row_busy_resolved_to_idle_by_authoritative_state():
    # W1（2026-12-15）：候选只认活口径（active_session_ids）；列表行 busy（读模型滞后）
    # 不再进候选/不再调 state()（陈旧 busy 由 router 周期自愈收口），输出 idle。
    svc = _ScaleService(rows=[_row("ses_x", "busy")], authoritative={"ses_x": "idle"})
    assert _opencode_session_status(svc) == {"ses_x": {"type": "idle"}}
    assert svc.state_calls == []


def test_busy_not_in_list_page_still_reported():
    # 读模型滞后 / 分页边界：busy 会话不在列表页内仍须上报 busy（不漏报）。
    svc = _ScaleService(rows=[_row("ses_a", "idle")],
                        authoritative={"ses_ghost": "busy"})
    result = _opencode_session_status(svc)
    assert result.get("ses_a") == {"type": "idle"}
    assert result.get("ses_ghost") == {"type": "busy"}


def test_state_exception_keeps_candidate_busy_without_crashing():
    svc = _ScaleService(rows=[_row("ses_bad", "idle"), _row("ses_ok", "idle")],
                        authoritative={"ses_bad": "busy", "ses_ok": "busy"},
                        error_ids={"ses_bad"})
    result = _opencode_session_status(svc)
    # 无法判定 → 按候选 busy（不静默漏报）；正常 busy 保持 busy。
    assert result == {"ses_bad": {"type": "busy"}, "ses_ok": {"type": "busy"}}


# ---------------------------------------------------------------------------
# 5/6) 回退旧实现
# ---------------------------------------------------------------------------


def test_fast_disabled_falls_back_to_legacy_per_row(monkeypatch):
    monkeypatch.setenv("EUREKA_SESSION_STATUS_FAST", "0")
    rows = [_row(f"ses_{i}", "idle") for i in range(5)]
    rows.append(_row("ses_busy", "idle"))
    svc = _ScaleService(rows=rows, authoritative={"ses_busy": "busy"})
    result = _opencode_session_status(svc)
    assert result.get("ses_busy") == {"type": "busy"}
    # 旧实现：每会话一次 state()（逐字保留的回退语义）。
    assert len(svc.state_calls) == len(rows)


def test_no_active_scan_falls_back_to_legacy(monkeypatch):
    monkeypatch.delenv("EUREKA_SESSION_STATUS_FAST", raising=False)
    svc = _ScaleService(rows=[_row("ses_child", "idle")],
                        authoritative={"ses_child": "busy"}, has_scan=False)
    svc = _install_scan(monkeypatch, svc)
    assert _opencode_session_status(svc) == {"ses_child": {"type": "busy"}}
    assert svc.state_calls == ["ses_child"]


def _forbid_legacy(monkeypatch):
    """monkeypatch legacy 为「若被调用即失败」，证明 fail-closed 没有偷偷走旧 O(N) 路径。"""
    calls = {"legacy": 0}

    def _boom(_service):
        calls["legacy"] += 1
        raise AssertionError("incomplete scan must NOT fall back to legacy")

    monkeypatch.setattr(http_api, "_opencode_session_status_legacy", _boom)
    return calls


def test_scan_error_fails_closed_5xx_not_legacy(monkeypatch):
    """R-1：active_session_ids 抛错 → 5xx（EUREKA_NOT_READY），不 legacy。"""
    monkeypatch.delenv("EUREKA_SESSION_STATUS_FAST", raising=False)
    calls = _forbid_legacy(monkeypatch)
    svc = _ScaleService(rows=[_row("ses_child", "idle")],
                        authoritative={"ses_child": "busy"}, scan_error=True)
    with pytest.raises(ExecutionError) as ei:
        _opencode_session_status(svc)
    assert ei.value.status == 503, ei.value
    assert ei.value.code == "EUREKA_NOT_READY", ei.value
    assert calls["legacy"] == 0


def test_scan_incomplete_fails_closed_5xx_not_legacy(monkeypatch):
    """R-1：分片扫描不完整（partial busy 集合）→ 5xx，不得把缺失 busy 报 idle。"""
    monkeypatch.delenv("EUREKA_SESSION_STATUS_FAST", raising=False)
    calls = _forbid_legacy(monkeypatch)
    # 列表行含一个本应 busy 的会话，但扫描整体不完整 → 绝不能返回 200 + idle 映射。
    svc = _ScaleService(rows=[_row("ses_on_failed_shard", "idle"), _row("ses_x", "idle")],
                        authoritative={"ses_on_failed_shard": "busy"}, scan_incomplete=True)
    with pytest.raises(ExecutionError) as ei:
        _opencode_session_status(svc)
    assert ei.value.status == 503, ei.value
    assert ei.value.code == "EUREKA_NOT_READY", ei.value
    assert calls["legacy"] == 0


# --- router.active_session_ids：真实方法，单分片失败 → complete=False ---


class _RHandle:
    def __init__(self, shard_id: str, port: int, dead: bool = False) -> None:
        self.shard_id = shard_id
        self.port = int(port)
        self.dead = bool(dead)


class _RPool:
    def __init__(self, handles):
        self._handles = list(handles)

    def alive_shards(self):
        return [h.shard_id for h in self._handles if not h.dead]

    def shard_port(self, shard_id):
        for h in self._handles:
            if h.shard_id == shard_id:
                return int(h.port)
        return 0

    def shutdown(self):
        return None


class _RPort:
    def counters(self):
        return {}

    def close(self):
        return None


def test_router_scan_partial_shard_failure_is_incomplete():
    """R-1（b）：一个分片超时、一个分片正常且带 busy → busy 不丢，但 complete=False。"""
    config = SimpleNamespace(instance_id="k1-router-scan", instance_offset=0, port=0)
    handles = [_RHandle("shard-ok", 1, False), _RHandle("shard-timeout", 2, False)]
    router = RouterService(pool=_RPool(handles), port=_RPort(), config=config,
                           controller=None)

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        if shard_id == "shard-timeout":
            raise RuntimeError("shard read timeout")
        return 200, {"sessions": [{"session_id": "ses_ok_busy", "state": "busy"}],
                     "next_cursor": None}

    try:
        router._http = fake_http  # type: ignore[assignment]
        busy, complete = router.active_session_ids(deadline_s=2.0)
    finally:
        router.shutdown()
    assert "ses_ok_busy" in busy, busy
    assert complete is False, "one shard failing must mark the scan incomplete"


def test_router_scan_all_shards_ok_is_complete():
    config = SimpleNamespace(instance_id="k1-router-scan2", instance_offset=0, port=0)
    handles = [_RHandle("shard-a", 1, False), _RHandle("shard-b", 2, False)]
    router = RouterService(pool=_RPool(handles), port=_RPort(), config=config,
                           controller=None)

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        return 200, {"sessions": [{"session_id": f"ses_{shard_id}", "state": "busy"}],
                     "next_cursor": None}

    try:
        router._http = fake_http  # type: ignore[assignment]
        busy, complete = router.active_session_ids(deadline_s=2.0)
    finally:
        router.shutdown()
    assert busy == {"ses_shard-a", "ses_shard-b"}, busy
    assert complete is True



# ---------------------------------------------------------------------------
# 7) HTTP 级：形状与 U0 busy 谓词不变（快速路径）
# ---------------------------------------------------------------------------


class _Cfg:
    instance_id = "k1-status-scale-test"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


class _HttpService(_ScaleService):
    def healthz(self):
        return {"ok": True, "ready": True, "role": "executor"}


@pytest.fixture
def http_stack():
    rows = [_row("ses_child", "idle"), _row("ses_other", "idle")]
    svc = _HttpService(rows=rows,
                       authoritative={"ses_child": "busy", "ses_other": "idle"})
    app = ExecutionApp(service=svc, config=_Cfg())
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    stack = {"app": app, "server": server, "thread": thread, "svc": svc,
             "host": "127.0.0.1", "port": int(server.server_address[1])}
    try:
        yield stack
    finally:
        try:
            app.stop()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


def _get(stack, path):
    req = urllib.request.Request(f"http://{stack['host']}:{stack['port']}{path}",
                                 method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8"))


def test_http_status_shape_and_busy_predicate(http_stack):
    status, body = _get(http_stack, "/session/status")
    assert status == 200, body
    assert body.get("ses_child") == {"type": "busy"}, body
    assert body.get("ses_other") == {"type": "idle"}, body
    # U0 判读谓词：type != "idle" 即 busy。
    busy_ids = [sid for sid, info in body.items() if info.get("type") != "idle"]
    assert busy_ids == ["ses_child"], busy_ids
    # 快速路径：只对候选 busy 调 state()。
    assert http_stack["svc"].state_calls == ["ses_child"]


# ---------------------------------------------------------------------------
# 8) HTTP 级 fail-closed：扫描抛错 / 不完整 → 503，不得 false idle，不得 legacy
# ---------------------------------------------------------------------------


def test_http_scan_error_returns_503_not_false_idle(http_stack, monkeypatch):
    calls = _forbid_legacy(monkeypatch)
    http_stack["svc"]._scan_error = True
    status, body = _get(http_stack, "/session/status")
    assert status == 503, (status, body)
    assert body.get("code") == "EUREKA_NOT_READY", body
    assert "ses_child" not in body  # 不是 {sid: {...}} 映射
    assert calls["legacy"] == 0


def test_http_incomplete_scan_returns_503_not_false_idle(http_stack, monkeypatch):
    calls = _forbid_legacy(monkeypatch)
    svc = http_stack["svc"]
    # 列表行含一个位于「超时分片」的 busy 会话；扫描不完整 → 503，绝不 200+idle。
    svc._rows = [_row("ses_on_failed_shard", "idle"), _row("ses_other", "idle")]
    svc._authoritative = {"ses_on_failed_shard": "busy"}
    svc._scan_incomplete = True
    status, body = _get(http_stack, "/session/status")
    assert status == 503, (status, body)
    assert body.get("code") == "EUREKA_NOT_READY", body
    assert "ses_on_failed_shard" not in body
    assert calls["legacy"] == 0

