"""压缩 operation 的 HTTP / 路由接线测试（异步 202 / GET 状态 / cancel）。

- 分片（ExecutionService + ``make_server``）：POST summarize 立即 202，GET compaction 可观测，
  完成后 GET succeeded，同边界再压 200 noop；cancel mid-model → cancelled。
- 路由（RouterService）：start_compaction / compaction_state / cancel_compaction 转发到属主
  shard 的三个端点（含 GET 读 shard 状态）。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_compaction_http.py -q
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, _MODULE_DIR, os.path.join(_MODULE_DIR, "aep"),
              os.path.join(_MODULE_DIR, "arms")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from model_runner import ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


class _GatedRunner:
    """第 2 次及以后（压缩）阻塞在 gate；cancel 置位则抛 ModelCancelled。"""

    def __init__(self):
        self.calls = 0
        self.gate_started = threading.Event()
        self.gate_release = threading.Event()

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls += 1
        if self.calls >= 2:
            self.gate_started.set()
            while not self.gate_release.wait(0.02):
                if cancel is not None and cancel.is_set():
                    raise ModelCancelled(0, None)
            return ModelResponse(text="HTTP-SUM")
        return ModelResponse(text="assistant-answer")


def _make_service(monkeypatch, runner) -> tuple[ExecutionService, FakeEventPort]:
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-compaction-http", "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner)
    return service, event_port


def _start_server(service):
    app = ExecutionApp(service=service, config=service.config)
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return server, thread


def _req(port: int, method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8") or "null"
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8") or "null"
        return exc.code, json.loads(raw)


def _wait_terminal(service, sid, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if service.state(sid).get("state") == "terminal":
            return True
        time.sleep(0.01)
    return service.state(sid).get("state") == "terminal"


def _make_with_history(service, sid):
    service.create_session({"agent": "eureka", "model": dict(_MODEL), "session_id": sid})
    service.prompt(sid, {"text": "hello-http"})
    assert _wait_terminal(service, sid)


def _poll_op(port, sid, states, timeout: float = 10.0):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        status, last = _req(port, "GET", f"/session/{sid}/compaction")
        op = (last or {}).get("operation")
        if op is not None and op.get("state") in states:
            return last
        time.sleep(0.02)
    return last


def test_http_summarize_202_get_then_noop(monkeypatch):
    runner = _GatedRunner()
    service, _port = _make_service(monkeypatch, runner)
    sid = "ses_" + "h" * 20
    _make_with_history(service, sid)
    server, _thread = _start_server(service)
    port = server.server_address[1]
    try:
        status, body = _req(port, "POST", f"/session/{sid}/summarize", {"initiator": "human"})
        assert status == 202, body
        assert body["inflight"] is True
        op = body["operation"]
        assert op["state"] == "compacting" and op["initiator"] == "human"
        assert runner.gate_started.wait(timeout=10.0)

        gstatus, gbody = _req(port, "GET", f"/session/{sid}/compaction")
        assert gstatus == 200
        assert gbody["operation"]["state"] == "compacting"
        assert gbody["has_applied_compaction"] is False

        runner.gate_release.set()
        done = _poll_op(port, sid, {"succeeded"})
        assert done["operation"]["state"] == "succeeded", done
        assert done["has_applied_compaction"] is True
        assert done["can_compact"] is False
        assert done["block_reason"] == "only_summary"

        nstatus, nbody = _req(port, "POST", f"/session/{sid}/summarize", {})
        assert nstatus == 200 and nbody["noop"] is True
        assert nbody["reason"] == "only_summary"
    finally:
        server.shutdown()
        server.server_close()


def test_http_cancel_mid_model(monkeypatch):
    runner = _GatedRunner()
    service, _port = _make_service(monkeypatch, runner)
    sid = "ses_" + "i" * 20
    _make_with_history(service, sid)
    server, _thread = _start_server(service)
    port = server.server_address[1]
    try:
        status, body = _req(port, "POST", f"/session/{sid}/summarize", {})
        assert status == 202
        op_id = body["operation"]["operation_id"]
        assert runner.gate_started.wait(timeout=10.0)

        cstatus, cbody = _req(port, "POST", f"/session/{sid}/compaction/cancel",
                              {"operation_id": op_id})
        assert cstatus == 202 and cbody["state"] == "cancelling"

        done = _poll_op(port, sid, {"cancelled", "failed"})
        assert done["operation"]["state"] == "cancelled", done
        assert done["has_applied_compaction"] is False

        # 非 active / op 不匹配 → 409 compaction_not_active。
        bad_status, bad = _req(port, "POST", f"/session/{sid}/compaction/cancel",
                               {"operation_id": "cmp_deadbeef"})
        assert bad_status == 409
        assert (bad.get("details") or {}).get("reason") == "compaction_not_active"
    finally:
        runner.gate_release.set()
        server.shutdown()
        server.server_close()


class _FakePool:
    def __init__(self) -> None:
        self._dead: set[str] = set()

    def refresh(self) -> None:
        return None

    def dead_shards(self) -> set[str]:
        return set(self._dead)

    def place(self, session_id: str) -> str:
        return "shard-1"

    def bind_session(self, *a, **k) -> None:
        return None

    def mark_state(self, *a, **k) -> None:
        return None

    def migrate_session(self, *a, **k) -> None:
        return None

    def shard_port(self, shard_id: str) -> int:
        return 12345

    def shard_serviceable(self, *a, **k) -> bool:
        return True

    def mark_dead(self, shard_id: str) -> None:
        self._dead.add(shard_id)


def test_router_forwards_compaction_endpoints(monkeypatch):
    pool = _FakePool()
    router = RouterService(pool=pool, port=SimpleNamespace(), config=SimpleNamespace())
    sid = "ses_" + "r" * 20
    with router._lock:
        router._meta[sid] = SessionMeta(
            session_id=sid, agent="eureka",
            model={"provider": "p", "model_id": "m"},
            created_at_ms=0, shard_id="shard-1")
    calls: list[tuple[str, str]] = []

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        calls.append((method, path))
        if path.endswith("/summarize"):
            return 202, {"ok": True, "inflight": True,
                         "operation": {"operation_id": "cmp_x", "state": "compacting"}}
        if path.endswith("/compaction/cancel"):
            return 202, {"ok": True, "state": "cancelling",
                         "operation": {"operation_id": "cmp_x", "state": "compacting"}}
        if path.endswith("/compaction"):
            return 200, {"ok": True, "operation": None, "can_compact": True,
                         "block_reason": None, "has_applied_compaction": False,
                         "has_new_content": True}
        return 404, {}

    monkeypatch.setattr(router, "_http", fake_http)
    status, payload = router.start_compaction(sid, {})
    assert status == 202 and payload["operation"]["operation_id"] == "cmp_x"
    assert router.compaction_state(sid)["can_compact"] is True
    cstatus, cpayload = router.cancel_compaction(sid, {"operation_id": "cmp_x"})
    assert cstatus == 202 and cpayload["state"] == "cancelling"
    assert ("POST", f"/session/{sid}/summarize") in calls
    assert ("GET", f"/session/{sid}/compaction") in calls
    assert ("POST", f"/session/{sid}/compaction/cancel") in calls
