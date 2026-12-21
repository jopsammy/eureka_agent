"""F701-P1 容量 / 槽位 / 启动就绪回归（进程内多分片，不依赖外部 dev 实例）。

覆盖：
- fixed 分片数由声明 N 派生（ceil(N / 每片上限)），并保持定值；
- N=50 / N=100 闭环（假会话 + 短 turn）→ **0 次 409 / 503**；
- terminal 后槽位归还（连续 3 轮 N=20 → active 归零）；
- wait-ready 阻塞到分片真正可服务，超时抛 EUREKA_POOL_NOT_READY；
- place 无空闲槽时有界等待，释放后成功、超时才 409。

时间墙：conftest.py 已 arm（单案 30s / 整轮 120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import http.client
import json
import os
import secrets
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION_DIR = os.path.join(os.path.dirname(_HERE), "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from http_keepalive import HttpKeepAlivePool  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService  # noqa: E402

_SHARD_CAP = 16


# --------------------------------------------------------------------- helpers
class _Stack:
    """一个进程内的 router + 多 shard（真实 HTTP 服务器 + FakeEventPort）。"""

    def __init__(self, declared_n: int, *, rounds: int = 2) -> None:
        self.rounds = int(rounds)
        self.port = FakeEventPort()
        self.pool = Pool(
            PoolConfig(mode="fixed", declared_n=int(declared_n),
                       target_sessions_per_shard=_SHARD_CAP),
            manage_processes=False,
        )
        self.controller = AepController(self.port, executor_id="exec", pool=self.pool,
                                        lease_ttl_ms=30000)
        self.config = ExecConfig.from_env(env={
            "EUREKA_TURN_STEPS": "1",
            "EUREKA_TURN_STEP_MS": "1",
            "EUREKA_AEP_CONTROL": "1",
            "EUREKA_SSE_HEARTBEAT_MS": "200",
        })
        self.config.port = 0
        self._servers: list[tuple[ThreadingHTTPServer, threading.Thread]] = []
        for handle in list(self.pool.shards):
            local_pool = Pool(
                PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False, shard_ids=[handle.shard_id],
            )
            service = ExecutionService(port=self.port, pool=local_pool,
                                       controller=self.controller, config=self.config)
            shard_app = ExecutionApp(service=service, controller=self.controller,
                                     pool=local_pool, config=self.config, role="shard")
            shard_server = make_server(shard_app, "127.0.0.1", 0)
            self.pool.set_local_port(handle.shard_id, int(shard_server.server_address[1]))
            thread = threading.Thread(target=shard_server.serve_forever,
                                      kwargs={"poll_interval": 0.01}, daemon=True)
            thread.start()
            self._servers.append((shard_server, thread))

        self.router = RouterService(pool=self.pool, port=self.port, config=self.config,
                                    controller=self.controller)
        router_app = ExecutionApp(service=self.router, controller=self.controller,
                                  pool=self.pool, config=self.config)
        self.server = make_server(router_app, "127.0.0.1", 0)
        self.config.port = int(self.server.server_address[1])
        self._router_thread = threading.Thread(target=self.server.serve_forever,
                                               kwargs={"poll_interval": 0.01}, daemon=True)
        self._router_thread.start()
        self.http = HttpKeepAlivePool(timeout=5.0)
        self.pool.wait_ready(3000)

    @property
    def base(self) -> tuple[str, int]:
        return ("127.0.0.1", int(self.config.port))

    def request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        status, raw = self.http.request(*self.base, method, path, body=data, timeout=5.0)
        try:
            parsed = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            parsed = {}
        return int(status), parsed if isinstance(parsed, dict) else {}

    def close(self) -> None:
        try:
            self.http.close()
        except Exception:  # noqa: BLE001
            pass
        for server in [getattr(self, "server", None)] + [s for s, _ in self._servers]:
            if server is None:
                continue
            try:
                server.shutdown()
                server.server_close()
            except Exception:  # noqa: BLE001
                pass
        try:
            self.pool.shutdown()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.port.close()
        except Exception:  # noqa: BLE001
            pass


def _closed_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
    finally:
        sock.close()


def _run_worker(stack: _Stack, worker: int, errors: list[str], lock: threading.Lock) -> None:
    for _round in range(stack.rounds):
        sid = "ses_" + secrets.token_hex(12)
        status, body = stack.request("POST", "/session", {
            "session_id": sid,
            "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
        })
        if status not in (200, 201):
            with lock:
                errors.append(f"create:{worker}:status={status}:code={body.get('code')}")
            return
        status, body = stack.request("POST", f"/session/{sid}/prompt", {
            "message_id": "msg_" + secrets.token_hex(12),
            "text": "Reply with exactly: OK",
            "delivery": "steer",
        })
        if status not in (200, 202):
            with lock:
                errors.append(f"prompt:{worker}:status={status}:code={body.get('code')}")
            return
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            status, body = stack.request("GET", f"/session/{sid}/state")
            if status != 200:
                with lock:
                    errors.append(f"state:{worker}:status={status}:code={body.get('code')}")
                return
            if body.get("state") == "terminal":
                break
            time.sleep(0.002)
        else:
            with lock:
                errors.append(f"state:{worker}:terminal_timeout")
            return


def _run_closed_loop(declared_n: int, *, rounds: int = 2) -> tuple[_Stack, list[str], int]:
    stack = _Stack(declared_n, rounds=rounds)
    errors: list[str] = []
    lock = threading.Lock()
    threads = [threading.Thread(target=_run_worker, args=(stack, i, errors, lock), daemon=True)
               for i in range(declared_n)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=25.0)
    return stack, errors, declared_n * rounds


# ------------------------------------------------------------ fixed N 派生
def test_fixed_capacity_derived_from_declared_n():
    c50 = PoolConfig(mode="fixed", declared_n=50,
                     target_sessions_per_shard=_SHARD_CAP).normalize()
    c100 = PoolConfig(mode="fixed", declared_n=100,
                      target_sessions_per_shard=_SHARD_CAP).normalize()
    assert (c50.min_shards, c50.max_shards, c50.target_shards) == (5, 5, 5), \
        "N=50: ceil(50/16)+1 headroom = 5 (在途会话槽释放滞后)"
    assert (c100.min_shards, c100.max_shards, c100.target_shards) == (8, 8, 8), \
        "N=100: ceil(100/16)+1 headroom = 8"
    assert c50.derived_from_n and c100.derived_from_n

    explicit = PoolConfig(mode="fixed", min_shards=1, max_shards=8, target_shards=2,
                          declared_n=50).normalize()
    assert explicit.target_shards == 2 and explicit.derived_from_n is False, \
        "显式 target 优先，不因 N 改变既有语义"

    from_env = PoolConfig.from_env(env={
        "AEP_MODE": "fixed", "EUREKA_N": "50", "EUREKA_PLACE_WAIT_MS": "123",
        "EUREKA_POOL_READY_TIMEOUT_MS": "456",
    })
    assert from_env.initial_n() == 5 and from_env.derived_from_n
    assert from_env.place_wait_ms == 123 and from_env.ready_timeout_ms == 456

    pool = Pool(c50, manage_processes=False)
    snapshot = pool.snapshot()
    assert snapshot["declared_n"] == 50 and snapshot["derived_from_n"] is True
    assert snapshot["capacity"] == 5 * _SHARD_CAP and snapshot["mode"] == "fixed"


# ---------------------------------------------------- N=50 / N=100 闭环
def test_fixed_n50_closed_loop_zero_409_503():
    stack, errors, expected_turns = _run_closed_loop(50, rounds=2)
    try:
        status, health = stack.request("GET", "/healthz")
        assert status == 200, health
        assert health["pool"]["derived_from_n"] is True
        assert health["pool"]["declared_n"] == 50
        assert errors == [], errors[:10]
        assert expected_turns == 100
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            if stack.pool.total_active_sessions() == 0:
                break
            time.sleep(0.01)
        assert stack.pool.total_active_sessions() == 0, "terminal 后槽位未归还"
    finally:
        stack.close()


def test_fixed_n100_closed_loop_zero_409_503():
    stack, errors, expected_turns = _run_closed_loop(100, rounds=1)
    try:
        assert errors == [], errors[:10]
        assert expected_turns == 100
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            if stack.pool.total_active_sessions() == 0:
                break
            time.sleep(0.01)
        assert stack.pool.total_active_sessions() == 0, "terminal 后槽位未归还"
    finally:
        stack.close()


# --------------------------------------------------------- 槽位不泄漏
def test_slots_release_each_round_n20():
    pool = Pool(PoolConfig(mode="fixed", declared_n=20,
                           target_sessions_per_shard=_SHARD_CAP).normalize(),
                manage_processes=False)
    for round_index in range(3):
        session_ids = [f"ses_round{round_index}_{i:04d}" for i in range(20)]
        for sid in session_ids:
            shard_id = pool.place(sid, wait_ms=0)
            pool.bind_session(sid, shard_id, "busy")
        assert pool.total_active_sessions() == 20
        for sid in session_ids:
            pool.mark_state(sid, "terminal")
        assert pool.total_active_sessions() == 0, f"round {round_index} 槽泄漏"


def test_terminal_event_path_releases_slot_without_state_poll():
    stack = _Stack(1)
    try:
        sid = "ses_" + secrets.token_hex(12)
        status, body = stack.request("POST", "/session", {
            "session_id": sid, "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
        })
        assert status in (200, 201), body
        status, body = stack.request("POST", f"/session/{sid}/prompt", {
            "message_id": "msg_" + secrets.token_hex(12),
            "text": "Reply with exactly: OK",
            "delivery": "steer",
        })
        assert status in (200, 202), body
        deadline = time.monotonic() + 10.0
        seen_terminal = False
        while time.monotonic() < deadline:
            rows = stack.router.fetch_events(session_id=sid, after_seq=-1, limit=200)
            if any(row.get("type") == "session.terminal" for row in rows):
                seen_terminal = True
                break
            time.sleep(0.01)
        assert seen_terminal, "未观测到 session.terminal"
        assert stack.pool.session_state(sid) == "terminal"
        assert stack.pool.total_active_sessions() == 0
    finally:
        stack.close()


# --------------------------------------------------------- place 有界等待
def test_place_waits_for_free_slot_then_409_on_timeout():
    cfg = PoolConfig(mode="fixed", min_shards=1, max_shards=1,
                     target_sessions_per_shard=2, place_wait_ms=150).normalize()
    pool = Pool(cfg, manage_processes=False)
    first = pool.place("ses_a", wait_ms=0)
    pool.bind_session("ses_a", first, "busy")
    pool.bind_session("ses_b", first, "busy")

    started = time.monotonic()
    with pytest.raises(ExecutionError) as excinfo:
        pool.place("ses_c", wait_ms=150)
    elapsed = time.monotonic() - started
    assert excinfo.value.code == "EUREKA_SHARD_DOWN"
    assert 0.1 <= elapsed < 2.0, f"place 应在有界等待后失败，实际 {elapsed:.3f}s"

    def _free_slot() -> None:
        time.sleep(0.05)
        pool.mark_state("ses_a", "terminal")

    threading.Thread(target=_free_slot, daemon=True).start()
    started = time.monotonic()
    shard_id = pool.place("ses_d", wait_ms=1000)
    assert shard_id == first
    assert time.monotonic() - started >= 0.03, "place 必须等待释放而非立即成功"


# --------------------------------------------------------- wait-ready
class _HealthHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: D401,ANN001
        return

    def do_GET(self):  # noqa: N802
        raw = b'{"ok":true,"ready":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def test_wait_ready_blocks_until_serviceable():
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False, shard_ids=["shard-1"])
    server = ThreadingHTTPServer(("127.0.0.1", 0), _HealthHandler)
    server.daemon_threads = True
    pool.set_local_port("shard-1", int(server.server_address[1]))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01},
                              daemon=True)
    started = time.monotonic()
    threading.Timer(0.35, thread.start).start()
    try:
        pool.wait_ready(3000)
        elapsed = time.monotonic() - started
        assert elapsed >= 0.3, f"wait_ready 提前返回（{elapsed:.3f}s）"
    finally:
        server.shutdown()
        server.server_close()


def test_wait_ready_times_out_with_explicit_error():
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False, shard_ids=["shard-1"])
    pool.set_local_port("shard-1", _closed_port())
    started = time.monotonic()
    with pytest.raises(ExecutionError) as excinfo:
        pool.wait_ready(300)
    elapsed = time.monotonic() - started
    assert excinfo.value.code == "EUREKA_POOL_NOT_READY"
    assert elapsed < 2.0, f"超时未按预算收敛：{elapsed:.3f}s"
