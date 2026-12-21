# -*- coding: utf-8 -*-
"""T1 桥进程 bridge_to_kernel 真实传输采样红先证测试。

覆盖：
1. 未接线旧形态反事实：comm 非 healthy/normal、无 sample（新验收目标下的红形态）。
2. 真实 bridge HTTP server + 假核端点：接线后 /healthz.comm 为真实 healthy/normal；
   /healthz 读面不触发采样器、不推进 sampled_at。
3. 核不可达/超时：按 comm_health 语义降级，绝不伪造 disconnected_confirmed。
4. 采样线程 daemon 可优雅停止、无泄露；不 spawn 子进程（无窗口）。
5. 真实核请求路径在桥进程内上报 RTT（门控仅桥进程）；业务 4xx/5xx 按传输成功计入，
   不污染成功率/不误判 slow/reconnecting。
6. 单次瞬态超时最多保持上次成功 1 个采样周期；连续失败即真实降级，不吞持续不可达。
7. 瞬态保持不在无先前成功或超过 hold 窗后凭空造 healthy。
8. 交替 ok/timeout 的第二次失败在冷却窗内不被吸收，不永久 healthy。
"""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import socket
import sys
import threading
import time
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.comm_health as comm_health  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _unused_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@contextmanager
def _serve(handler_cls):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.02},
        daemon=True,
        name="test-http-server",
    )
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


@contextmanager
def _bridge_http_server():
    server = bridge.create_bridge_server("127.0.0.1", 0)
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.02},
        daemon=True,
        name="test-bridge-server",
    )
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def _get_json(url: str, timeout: float = 2.0) -> tuple[int, dict]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=timeout) as resp:
        status = int(getattr(resp, "status", 0))
        raw = resp.read().decode("utf-8", "replace")
    body = json.loads(raw) if raw else {}
    return status, body


def _wait_until(predicate, timeout_s: float = 2.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    assert predicate(), "condition not reached within %.2fs" % timeout_s


class _FakeKernelHandler(BaseHTTPRequestHandler):
    hits = 0
    paths: list[str] = []
    delay_s = 0.0

    def log_message(self, *_args) -> None:  # noqa: D401 - 静默测试日志
        return None

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler 约定
        type(self).hits += 1
        type(self).paths.append(self.path)
        if type(self).delay_s > 0:
            time.sleep(type(self).delay_s)
        path = self.path.split("?", 1)[0]
        if path in ("/healthz", "/api/health"):
            payload = {"ok": True, "ready": True, "role": "executor"}
        elif path == "/session/status":
            payload = {}
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            return


def test_unwired_old_shape_is_not_healthy_or_normal_red_counterfactual() -> None:
    comm_health.reset()
    try:
        block = bridge.comm_healthz_block({"status": "up"})
    finally:
        comm_health.reset()
    chan = block["channels"]["bridge_to_kernel"]
    assert chan["state"] != "healthy"
    assert chan["sampled_at_ms"] is None
    assert "unwired" in str(chan.get("reason") or "")
    assert block["transport_health"]["state"] != "normal"
    assert block["transport_health"]["channels"]["bridge_to_kernel"] == "abnormal"


def test_real_bridge_wired_sampler_is_healthy_normal_and_healthz_read_is_cache_only() -> None:
    _FakeKernelHandler.hits = 0
    _FakeKernelHandler.paths = []
    _FakeKernelHandler.delay_s = 0.0
    saved_base = kernel.KERNEL_BASE_URL
    saved_channel = dict(kernel.KERNEL_CHANNEL_STATE)
    comm_health.reset()
    thread = None
    try:
        with _serve(_FakeKernelHandler) as fake_kernel:
            kernel_base = "http://127.0.0.1:%d" % fake_kernel.server_address[1]
            kernel.KERNEL_BASE_URL = kernel_base
            kernel.KERNEL_CHANNEL_STATE = {
                "status": "up",
                "baseUrl": kernel_base,
                "checkedAtMs": int(time.time() * 1000),
                "reanchorCount": 0,
            }
            with _bridge_http_server() as bridge_server:
                bridge_base = "http://127.0.0.1:%d" % bridge_server.server_address[1]
                thread = bridge.start_bridge_transport_sampler(interval_ms=60_000)
                _wait_until(
                    lambda: comm_health.snapshot().get("bridge_to_kernel", {}).get("state")
                    == "healthy",
                    timeout_s=2.0,
                )
                status, body = _get_json(bridge_base + "/healthz")
                assert status == 200
                data = body.get("data", body)
                comm = data["comm"]
                chan = comm["channels"]["bridge_to_kernel"]
                assert chan["state"] == "healthy"
                assert "unwired" not in str(chan.get("reason") or "")
                assert chan["rtt_ms"] is not None and chan["rtt_ms"] >= 0
                assert isinstance(chan.get("sampled_at_ms"), int)
                assert comm["transport_health"]["state"] == "normal"
                assert comm["transport_health"]["channels"]["bridge_to_kernel"] == "normal"

                # A2：采样器线程在长间隔等待中；healthz 读不触发采样器、不推进 sampled_at。
                invocations_before = comm_health.get_registry().sampler_invocations()
                hits_before = _FakeKernelHandler.hits
                sampled_before = chan["sampled_at_ms"]
                for _ in range(3):
                    st2, body2 = _get_json(bridge_base + "/healthz")
                    assert st2 == 200
                    d2 = body2.get("data", body2)
                    ch2 = d2["comm"]["channels"]["bridge_to_kernel"]
                    assert ch2["sampled_at_ms"] == sampled_before
                assert comm_health.get_registry().sampler_invocations() == invocations_before
                assert _FakeKernelHandler.hits == hits_before
                _wait_until(lambda: bool(_FakeKernelHandler.paths), timeout_s=0.5)
                assert any(p.split("?", 1)[0] == "/healthz" for p in _FakeKernelHandler.paths)
    finally:
        if thread is not None:
            stopped = bridge.stop_bridge_transport_sampler(timeout_s=2.0)
            assert stopped is True
            assert not thread.is_alive()
        kernel.KERNEL_BASE_URL = saved_base
        kernel.KERNEL_CHANNEL_STATE = saved_channel
        comm_health.reset()


def test_kernel_unreachable_and_timeout_degrade_without_disconnected_confirmed() -> None:
    saved_base = kernel.KERNEL_BASE_URL
    comm_health.reset()
    try:
        # 1) 明确拒绝（closed port）：连续多次也不得因拒绝判死（peer_alive 未知）。
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:%d" % _unused_port()
        sampler = bridge.make_bridge_kernel_transport_sampler(timeout_s=0.2)
        comm_health.wire_samplers({"bridge_to_kernel": sampler})
        for _ in range(4):
            comm_health.collect_once()
        block = bridge.comm_healthz_block({"status": "up"})
        chan = block["channels"]["bridge_to_kernel"]
        assert chan["state"] in {"unknown", "slow"}
        assert chan["state"] != "dead"
        assert block["transport_health"]["state"] != "disconnected_confirmed"
        assert block["transport_health"]["channels"]["bridge_to_kernel"] != (
            "disconnected_confirmed"
        )

        # 2) 超时：短超时命中慢端点，不可观测（unknown），不判死。
        comm_health.reset()
        _FakeKernelHandler.hits = 0
        _FakeKernelHandler.paths = []
        _FakeKernelHandler.delay_s = 0.3
        with _serve(_FakeKernelHandler) as slow_kernel:
            kernel.KERNEL_BASE_URL = "http://127.0.0.1:%d" % slow_kernel.server_address[1]
            slow_sampler = bridge.make_bridge_kernel_transport_sampler(timeout_s=0.1)
            comm_health.wire_samplers({"bridge_to_kernel": slow_sampler})
            comm_health.collect_once()
            timeout_block = bridge.comm_healthz_block({"status": "up"})
        _FakeKernelHandler.delay_s = 0.0
        timeout_chan = timeout_block["channels"]["bridge_to_kernel"]
        assert timeout_chan["state"] == "unknown"
        assert timeout_chan["state"] != "dead"
        assert timeout_block["transport_health"]["state"] != "disconnected_confirmed"
        assert timeout_block["transport_health"]["channels"]["bridge_to_kernel"] != (
            "disconnected_confirmed"
        )
    finally:
        kernel.KERNEL_BASE_URL = saved_base
        comm_health.reset()


def test_sampler_thread_is_daemon_stops_cleanly_and_spawns_no_subprocess() -> None:
    calls: list[int] = []

    def _sampler():
        calls.append(1)
        return comm_health.SampleResult(ok=True, rtt_ms=1.0)

    comm_health.reset()
    try:
        with mock.patch.object(
            bridge.subprocess, "Popen", side_effect=AssertionError("subprocess not allowed")
        ), mock.patch.object(
            bridge.subprocess,
            "run",
            side_effect=AssertionError("subprocess not allowed"),
        ):
            thread = bridge.start_bridge_transport_sampler(
                sampler=_sampler, interval_ms=60_000
            )
            assert thread is not None
            assert thread.daemon is True
            assert thread.is_alive()
            _wait_until(lambda: bool(calls), timeout_s=1.0)
            assert bridge.stop_bridge_transport_sampler(timeout_s=2.0) is True
            assert not thread.is_alive()
            count = len(calls)
            time.sleep(0.05)
            assert len(calls) == count
        assert bridge._BRIDGE_TRANSPORT_SAMPLER_THREAD is None
    finally:
        bridge.stop_bridge_transport_sampler(timeout_s=2.0)
        comm_health.reset()


def test_run_bridge_wires_and_stops_transport_sampler_lifecycle() -> None:
    src = inspect.getsource(bridge.run_bridge)
    assert "start_bridge_transport_sampler()" in src
    assert "stop_bridge_transport_sampler()" in src
    assert "start_bridge_transport_sampler()" in src.split("server.serve_forever()")[0]


def test_bridge_healthz_stays_200_when_transport_probe_is_unreachable() -> None:
    saved_base = kernel.KERNEL_BASE_URL
    comm_health.reset()
    thread = None
    try:
        kernel.KERNEL_BASE_URL = "http://127.0.0.1:%d" % _unused_port()
        with _bridge_http_server() as bridge_server:
            bridge_base = "http://127.0.0.1:%d" % bridge_server.server_address[1]
            thread = bridge.start_bridge_transport_sampler(
                sampler=bridge.make_bridge_kernel_transport_sampler(timeout_s=0.2),
                interval_ms=60_000,
            )
            _wait_until(
                lambda: comm_health.snapshot().get("bridge_to_kernel", {}).get(
                    "sampled_at_ms"
                )
                is not None,
                timeout_s=2.0,
            )
            status, body = _get_json(bridge_base + "/healthz")
            assert status == 200
            comm = body.get("data", body)["comm"]
            chan = comm["channels"]["bridge_to_kernel"]
            assert chan["state"] in {"unknown", "slow"}
            assert chan["state"] != "dead"
            assert comm["transport_health"]["state"] != "disconnected_confirmed"
            assert comm["transport_health"]["channels"]["bridge_to_kernel"] != (
                "disconnected_confirmed"
            )
    finally:
        if thread is not None:
            assert bridge.stop_bridge_transport_sampler(timeout_s=2.0) is True
        kernel.KERNEL_BASE_URL = saved_base
        comm_health.reset()


def test_real_kernel_request_path_reports_bridge_rtt_only_in_bridge_process(monkeypatch) -> None:
    class _FakeResponse:
        status_code = 200
        content = b'{"ok": true}'
        text = '{"ok": true}'

        def json(self):
            return {"ok": True}

    class _FakeClient:
        async def request(self, *_args, **_kwargs):
            return _FakeResponse()

    async def _run():
        return await kernel._request_json("GET", "/session/status")

    comm_health.reset()
    try:
        monkeypatch.setenv("EUREKA_BRIDGE_OWNER_PID", str(os.getpid()))
        with mock.patch.object(kernel, "_is_strict_backend", lambda: False), mock.patch.object(
            kernel, "_get_shared_client", lambda *_a, **_k: _FakeClient()
        ), mock.patch.object(kernel, "mark_kernel_channel_up", lambda: None):
            assert asyncio.run(_run()) == {"ok": True}
        snap = comm_health.snapshot()
        assert "bridge_to_kernel" in snap
        assert snap["bridge_to_kernel"]["state"] == "healthy"
        assert snap["bridge_to_kernel"]["sampled_at_ms"] is not None
    finally:
        comm_health.reset()


def test_business_http_4xx_5xx_do_not_pollute_transport_success_rate(monkeypatch) -> None:
    statuses = iter([200] * 7 + [404, 409, 500])

    class _Resp:
        def __init__(self, status: int) -> None:
            self.status_code = status
            self.content = b'{"ok": false}'
            self.text = '{"ok": false}'

        def json(self):
            return {"ok": False}

    class _Client:
        async def request(self, *_args, **_kwargs):
            return _Resp(next(statuses))

    async def _run_all():
        for _ in range(10):
            try:
                await kernel._request_json("GET", "/session/status")
            except kernel.KernelConnectionError:
                pass

    comm_health.reset()
    try:
        monkeypatch.setenv("EUREKA_BRIDGE_OWNER_PID", str(os.getpid()))
        with mock.patch.object(kernel, "_is_strict_backend", lambda: False), mock.patch.object(
            kernel, "_get_shared_client", lambda *_a, **_k: _Client()
        ), mock.patch.object(kernel, "mark_kernel_channel_up", lambda: None):
            asyncio.run(_run_all())
        snap = comm_health.snapshot()["bridge_to_kernel"]
        assert snap["sample_count"] == 10
        assert snap["success_rate"] == 1.0
        assert snap["state"] == "healthy"
        assert snap["state"] != "slow"
        block = bridge.comm_healthz_block({"status": "up"})
        assert block["channels"]["bridge_to_kernel"]["state"] == "healthy"
        assert block["transport_health"]["state"] == "normal"
        assert block["transport_health"]["channels"]["bridge_to_kernel"] == "normal"
    finally:
        comm_health.reset()


def test_single_transient_timeout_is_held_one_interval_but_sustained_failure_is_not() -> None:
    results = iter([
        comm_health.SampleResult(ok=True, rtt_ms=12.5),
        comm_health.SampleResult(ok=False, rtt_ms=None, error="timeout:TimeoutError"),
        comm_health.SampleResult(ok=False, rtt_ms=None, error="timeout:TimeoutError"),
    ])
    calls: list[int] = []

    def _sampler():
        calls.append(1)
        return next(results)

    wrapped = bridge._wrap_bridge_transport_transient_hold(_sampler, hold_s=60.0)
    comm_health.reset()
    try:
        comm_health.wire_samplers({"bridge_to_kernel": wrapped})
        comm_health.collect_once()
        first = comm_health.snapshot()["bridge_to_kernel"]
        assert first["state"] == "healthy"
        assert first["rtt_ms"] == 12.5

        # 首次瞬态超时：保持上次成功样本 1 次（不出现 1 间隔 abnormal 脉冲）。
        comm_health.collect_once()
        held = comm_health.snapshot()["bridge_to_kernel"]
        assert held["state"] == "healthy"
        assert held["rtt_ms"] == 12.5
        assert bridge.comm_healthz_block({"status": "up"})["transport_health"]["state"] == "normal"

        # 连续第二次超时：按真实 timeout 上报不可观测；持续不可达不被吞，且不判死。
        comm_health.collect_once()
        degraded = comm_health.snapshot()["bridge_to_kernel"]
        assert degraded["state"] == "unknown"
        assert degraded["state"] != "dead"
        block = bridge.comm_healthz_block({"status": "up"})
        assert block["transport_health"]["state"] != "disconnected_confirmed"
        assert block["transport_health"]["channels"]["bridge_to_kernel"] != (
            "disconnected_confirmed"
        )
        assert len(calls) == 3
    finally:
        comm_health.reset()


def test_alternating_ok_failure_is_not_permanently_absorbed() -> None:
    now = [0.0]
    results = iter([
        comm_health.SampleResult(ok=True, rtt_ms=12.0),
        comm_health.SampleResult(ok=False, rtt_ms=None, error="timeout:TimeoutError"),
        comm_health.SampleResult(ok=True, rtt_ms=13.0),
        comm_health.SampleResult(ok=False, rtt_ms=None, error="timeout:TimeoutError"),
    ])

    def _sampler():
        return next(results)

    wrapped = bridge._wrap_bridge_transport_transient_hold(
        _sampler, hold_s=2.5, clock=lambda: now[0]
    )
    comm_health.reset()
    try:
        comm_health.wire_samplers({"bridge_to_kernel": wrapped})

        comm_health.collect_once()  # t=0 ok
        assert comm_health.snapshot()["bridge_to_kernel"]["state"] == "healthy"

        now[0] = 1.0
        comm_health.collect_once()  # t=1 首次失败：孤立 hold 吸收
        held = comm_health.snapshot()["bridge_to_kernel"]
        assert held["state"] == "healthy"
        assert held["rtt_ms"] == 12.0

        now[0] = 2.0
        comm_health.collect_once()  # t=2 ok：不得重置冷却窗
        assert comm_health.snapshot()["bridge_to_kernel"]["state"] == "healthy"

        now[0] = 3.0
        comm_health.collect_once()  # t=3 交替第二次失败：冷却窗内不再吸收
        degraded = comm_health.snapshot()["bridge_to_kernel"]
        assert degraded["state"] == "unknown"
        assert degraded["state"] != "healthy"
        assert degraded["state"] != "dead"
        block = bridge.comm_healthz_block({"status": "up"})
        assert block["transport_health"]["state"] != "normal"
        assert block["transport_health"]["state"] != "disconnected_confirmed"
        assert block["transport_health"]["channels"]["bridge_to_kernel"] != (
            "disconnected_confirmed"
        )
    finally:
        comm_health.reset()


def test_transient_hold_never_invents_health_without_prior_success_or_after_expiry() -> None:
    now = [0.0]

    def _clock():
        return now[0]

    failure = comm_health.SampleResult(ok=False, rtt_ms=None, error="timeout:TimeoutError")
    wrapped = bridge._wrap_bridge_transport_transient_hold(
        lambda: failure, hold_s=1.0, clock=_clock
    )
    comm_health.reset()
    try:
        comm_health.wire_samplers({"bridge_to_kernel": wrapped})
        comm_health.collect_once()
        assert comm_health.snapshot()["bridge_to_kernel"]["state"] == "unknown"

        comm_health.reset()
        seq = iter([
            comm_health.SampleResult(ok=True, rtt_ms=9.0),
            comm_health.SampleResult(ok=False, rtt_ms=None, error="timeout:TimeoutError"),
        ])
        wrapped2 = bridge._wrap_bridge_transport_transient_hold(
            lambda: next(seq), hold_s=1.0, clock=_clock
        )
        comm_health.wire_samplers({"bridge_to_kernel": wrapped2})
        comm_health.collect_once()
        assert comm_health.snapshot()["bridge_to_kernel"]["state"] == "healthy"
        now[0] = 2.0
        comm_health.collect_once()
        assert comm_health.snapshot()["bridge_to_kernel"]["state"] == "unknown"
    finally:
        comm_health.reset()
