# -*- coding: utf-8 -*-
"""R6 激活 / 版本握手（核侧）红先证两跑制。

判据：
- C1 `compute_build`：loaded/current 相同 ⇒ `stale=False`；current 更新 ⇒ `stale=True`
  （判据非恒真——纯函数可注入两向快照）。
- C2 端点 add-only：`/healthz` 与 `/api/health` 均暴露 `contract_version` / `contracts` / `build`，
  且既有字段（`ok`/`role`/`ready`/`pid`…）不变。
- 红先证：改动前端点缺 `contract_version`（KeyError）→ 改动后通过。

运行：python -m pytest modules/模块i_EurekaProkaryon/session/test_activation_handshake.py -q
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import activation  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402


class _FakeService:
    def __init__(self) -> None:
        self.shutdown_called = 0

    def healthz(self) -> dict:
        return {"ok": True, "role": "executor", "instance_id": "activation-fake",
                "pid": os.getpid(), "uptime_ms": 1, "ready": True,
                "now_ms": int(time.time() * 1000), "pool": {}, "counters": {},
                "instance": {"offset": 0, "http_port": 0, "pid": os.getpid()}}

    def note_sse_drop(self) -> None:
        return None

    def shutdown(self) -> None:
        self.shutdown_called += 1


class _Cfg:
    instance_id = "activation-test"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


def _start(app) -> dict:
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return {"app": app, "server": server, "thread": thread,
            "host": "127.0.0.1", "port": int(server.server_address[1])}


def _stop(stack) -> None:
    try:
        stack["app"].stop()
    finally:
        stack["server"].shutdown()
        stack["server"].server_close()
        stack["thread"].join(timeout=5)


@pytest.fixture
def stack():
    service = _FakeService()
    app = ExecutionApp(service=service, config=_Cfg())
    started = _start(app)
    started["service"] = service
    try:
        yield started
    finally:
        _stop(started)


def _request(stack, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://{stack['host']}:{stack['port']}{path}",
        data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            return int(response.status), (json.loads(raw.decode("utf-8") or "{}") if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), (json.loads(raw.decode("utf-8") or "{}") if raw else None)


# ---------------------------------------------------------------------------
# C1 纯函数：stale 能真/能假
# ---------------------------------------------------------------------------


def test_compute_build_stale_is_discriminating():
    loaded = [{"path": "a.py", "mtime_ms": 100, "size": 1},
              {"path": "b.py", "mtime_ms": 150, "size": 2}]
    current_same = [{"path": "a.py", "mtime_ms": 100, "size": 1},
                    {"path": "b.py", "mtime_ms": 150, "size": 2}]
    same = activation.compute_build(loaded, current_same, 42)
    assert same["stale"] is False
    assert same["loaded_mtime_max_ms"] == 150
    assert same["current_mtime_max_ms"] == 150
    assert same["contract_version"] == activation.KERNEL_CONTRACT_VERSION

    current_newer = [{"path": "a.py", "mtime_ms": 100, "size": 1},
                     {"path": "b.py", "mtime_ms": 999, "size": 2}]
    newer = activation.compute_build(loaded, current_newer, 42)
    assert newer["stale"] is True
    assert newer["loaded_mtime_max_ms"] == 150
    assert newer["current_mtime_max_ms"] == 999


def test_augment_healthz_is_add_only():
    original = {"ok": True, "ready": True, "contract_version": "custom@9.9.9"}
    out = activation.augment_healthz(original)
    # 既有同名字段不被覆盖（add-only）。
    assert out["contract_version"] == "custom@9.9.9"
    assert out["ok"] is True and out["ready"] is True
    assert "build" in out and "contracts" in out
    # 非 dict 原样返回。
    assert activation.augment_healthz(None) is None


# ---------------------------------------------------------------------------
# C2 端点：/healthz 与 /api/health 暴露握手字段
# ---------------------------------------------------------------------------


def test_healthz_exposes_activation(stack):
    status, body = _request(stack, "GET", "/healthz")
    assert status == 200, body
    # 既有字段不变。
    assert body.get("ok") is True and body.get("ready") is True
    assert body.get("role") == "executor"
    # 新增字段。
    assert body["contract_version"] == "terminal_event@1.1.0"
    assert body["contracts"]["terminal_event"] == "1.1.0"
    assert body["contracts"]["session_state_view"] == "1.4.0"
    build = body["build"]
    for key in ("started_at_ms", "loaded_mtime_max_ms", "current_mtime_max_ms",
                "stale", "loaded_fingerprint"):
        assert key in build, key
    assert isinstance(build["stale"], bool)
    assert build["loaded_fingerprint"]


def test_api_health_exposes_activation(stack):
    status, body = _request(stack, "GET", "/api/health")
    assert status == 200, body
    assert body.get("healthy") is True
    assert body["contract_version"] == "terminal_event@1.1.0"
    assert "build" in body
