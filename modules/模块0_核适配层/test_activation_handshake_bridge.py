# -*- coding: utf-8 -*-
"""R6 激活 / 版本握手（桥侧）红先证两跑制。

判据：
- C1 端点 add-only：`/healthz` 暴露 `contract_version` / `contracts` / `build`，
  且既有字段（`pid` / `startedAt` / `version` / `kernelChannel`…）不变。
- C2 判别力：旧 payload 键集（改动前 7 键）对新判据 `_activation_present` 为 False，
  真实端点 payload 为 True —— 证明判据非恒真。
- C3 build.stale 能真/能假（loaded 快照人为置低 ⇒ stale True；置等于当前 ⇒ False）。

运行：python -m pytest modules/模块0_核适配层/test_activation_handshake_bridge.py -q
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.request

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


def _activation_present(payload: dict) -> bool:
    """R6 端点判据：contract_version + build 同时在场且 build 结构完整。"""
    if not isinstance(payload, dict):
        return False
    if not isinstance(payload.get("contract_version"), str) or not payload["contract_version"]:
        return False
    build = payload.get("build")
    if not isinstance(build, dict):
        return False
    return all(key in build for key in (
        "started_at_ms", "loaded_mtime_max_ms", "current_mtime_max_ms",
        "stale", "loaded_fingerprint"))


@pytest.fixture
def bridge_server():
    server = bridge.create_bridge_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02},
                              daemon=True)
    thread.start()
    host, port = "127.0.0.1", int(server.server_address[1])
    try:
        yield {"host": host, "port": port}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _get(stack: dict, path: str) -> tuple[int, dict]:
    url = f"http://{stack['host']}:{stack['port']}{path}"
    with urllib.request.urlopen(url, timeout=8) as response:
        raw = response.read()
        body = json.loads(raw.decode("utf-8") or "{}") if raw else {}
    # 桥 `_send_success` 以 `{data: {...}}` 包裹；测试消费内层（与真实消费者同口径）。
    if isinstance(body, dict) and isinstance(body.get("data"), dict):
        return int(response.status), body["data"]
    return int(response.status), body


def test_healthz_exposes_activation(bridge_server):
    status, body = _get(bridge_server, "/healthz")
    assert status == 200, body
    # 既有字段不变。
    assert isinstance(body.get("pid"), int)
    assert isinstance(body.get("startedAt"), int)
    assert body.get("version") == bridge.BRIDGE_VERSION
    assert "kernelChannel" in body
    # 新增字段（R6）。
    assert body["contract_version"] == "terminal_event@1.1.0"
    assert body["contracts"]["terminal_event"] == "1.1.0"
    assert body["contracts"]["session_state_view"] == "1.4.0"
    assert _activation_present(body) is True


def test_activation_predicate_is_discriminating():
    old_payload = {
        "pid": 1, "uptimeMs": 1, "version": "EurekaU0Bridge/1.0", "startedAt": 1,
        "kernelChannel": "up", "kernelBaseUrl": "http://x", "kernelCheckedAtMs": 1,
    }
    # 改动前 7 键 payload 不满足新判据（→ 端点测试在改动前会 RED）。
    assert _activation_present(old_payload) is False


def test_bridge_build_stale_discriminating(monkeypatch):
    real = bridge._bridge_module_snapshot()
    assert real, "关键模块快照不得为空（否则判据不成立）"
    current_max = max(int(e["mtime_ms"]) for e in real)

    # loaded 置低 ⇒ 磁盘比加载新 ⇒ stale True。
    monkeypatch.setattr(bridge, "_BRIDGE_LOADED_SNAPSHOT",
                        [{"path": "u0_http_bridge.py", "mtime_ms": current_max - 5000, "size": 1}])
    assert bridge.bridge_build_block()["stale"] is True

    # loaded == current ⇒ stale False（加载面与磁盘一致）。
    monkeypatch.setattr(bridge, "_BRIDGE_LOADED_SNAPSHOT", real)
    now = bridge.bridge_build_block()
    assert now["stale"] is False
    assert now["loaded_mtime_max_ms"] == now["current_mtime_max_ms"]
