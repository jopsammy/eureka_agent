"""G2=B · router `/healthz` 聚合 shard 租约只读计数（additive）。

覆盖：
1. RED/GREEN：旧实现无 ``lease`` 块 → 断言失败；新实现两 shard 计数求和正确。
2. 失败语义：全部 shard 不可达 → ``unavailable`` 且求和为 ``null``（不得假 0）。
3. 部分失败：单 shard 不可达 → ``partial``，``shards.ok < total``，明细显式标注。
4. 慢 shard：单 shard 超时不得阻塞 ``/healthz`` 请求路径（缓存只读）。
5. 真实栈：2 个真进程 shard 的聚合值与各 shard 自身 ``/healthz.counters`` 一致；
   kill 1 shard 后降级 ``partial``。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from router import RouterService  # noqa: E402

LEASE_KEYS = (
    "renew_failures_total",
    "heartbeat_lock_timeouts_total",
    "lease_lost_total",
)
SHARD_KEYS = (
    "lease_renew_failures_total",
    "lease_heartbeat_lock_timeouts_total",
    "lease_lost_total",
)


# ---------------------------------------------------------------------------
# 可控 shard / 假 pool
# ---------------------------------------------------------------------------


class _ShardHandler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - http.server 约定
        counters = self.server.counters  # type: ignore[attr-defined]
        delay = self.server.delay  # type: ignore[attr-defined]
        if delay:
            time.sleep(delay)
        body = json.dumps({"ok": True, "ready": True, "counters": dict(counters)}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # noqa: D401 - 静音
        return


class _ShardServer:
    def __init__(self, shard_counters: dict, delay: float = 0.0) -> None:
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), _ShardHandler)
        self._httpd.daemon_threads = True
        self._httpd.counters = dict(shard_counters)  # type: ignore[attr-defined]
        self._httpd.delay = float(delay)  # type: ignore[attr-defined]
        self.port = int(self._httpd.server_address[1])
        self._thread = threading.Thread(target=self._httpd.serve_forever,
                                        kwargs={"poll_interval": 0.02}, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        try:
            self._httpd.shutdown()
            self._httpd.server_close()
        finally:
            self._thread.join(timeout=2)


class _FakeHandle:
    def __init__(self, shard_id: str, port: int, dead: bool = False) -> None:
        self.shard_id = shard_id
        self.port = int(port)
        self.pid = os.getpid()
        self.dead = bool(dead)
        self.draining = False
        self.sessions = {}
        self.started_at_ms = 0


class _FakePool:
    def __init__(self, handles: list[_FakeHandle]) -> None:
        self._handles = list(handles)
        self.migrations_total = 0
        self.scale_events_total = 0

    @property
    def shards(self) -> list[_FakeHandle]:
        return list(self._handles)

    def snapshot(self) -> dict:
        return {
            "mode": "fixed",
            "n_current": len([h for h in self._handles if not h.dead]),
            "n_target": len(self._handles),
            "shards": [
                {"shard_id": h.shard_id, "pid": h.pid, "port": h.port,
                 "sessions_active": 0, "sessions_total": 0, "rss_bytes": 0,
                 "draining": False, "dead": h.dead, "started_at_ms": 0}
                for h in self._handles
            ],
        }

    def alive_shards(self) -> list[str]:
        return [h.shard_id for h in self._handles if not h.dead]

    def shard_port(self, shard_id: str) -> int:
        for handle in self._handles:
            if handle.shard_id == shard_id:
                return int(handle.port)
        return 0

    def mark_dead(self, shard_id: str) -> None:  # pragma: no cover - 只读聚合禁止调用
        raise AssertionError(f"read-only lease aggregator must not mark_dead({shard_id})")

    def shutdown(self) -> None:
        return


class _FakePort:
    def counters(self) -> dict:
        return {}

    def close(self) -> None:
        return


def _make_router(handles: list[_FakeHandle]) -> RouterService:
    config = SimpleNamespace(instance_id="test-router", instance_offset=0, port=0)
    return RouterService(pool=_FakePool(handles), port=_FakePort(), config=config,
                         controller=None)


def _wait_lease(router: RouterService, predicate, timeout: float = 5.0):
    deadline = time.monotonic() + timeout
    block = None
    while time.monotonic() < deadline:
        block = router.healthz().get("lease")
        if block and predicate(block):
            return block
        time.sleep(0.03)
    return router.healthz().get("lease")


def _dead_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
    finally:
        sock.close()


def _counters(renew: int, lock_to: int, lost: int) -> dict:
    return {
        "lease_renew_failures_total": renew,
        "lease_heartbeat_lock_timeouts_total": lock_to,
        "lease_lost_total": lost,
    }


# ---------------------------------------------------------------------------
# 1) GREEN：多 shard 求和
# ---------------------------------------------------------------------------


def test_lease_aggregate_sums_multiple_shards(monkeypatch):
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TTL_MS", "100")
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TIMEOUT_MS", "500")
    s1 = _ShardServer(_counters(2, 1, 0))
    s2 = _ShardServer(_counters(3, 4, 1))
    router = _make_router([_FakeHandle("shard-1", s1.port),
                           _FakeHandle("shard-2", s2.port)])
    try:
        block = _wait_lease(router, lambda b: b.get("status") == "ok")
        assert block is not None, "healthz 缺 lease 聚合块（RED：旧实现无聚合）"
        assert block["aggregated"] is True
        assert block["status"] == "ok"
        assert block["renew_failures_total"] == 5
        assert block["heartbeat_lock_timeouts_total"] == 5
        assert block["lease_lost_total"] == 1
        assert block["shards"] == {"ok": 2, "total": 2, "truncated": False}
        assert block["stale"] is False
        assert isinstance(block["updated_at_ms"], int)
        assert len(block["per_shard"]) == 2
        by_id = {row["shard_id"]: row for row in block["per_shard"]}
        assert by_id["shard-1"]["renew_failures_total"] == 2
        assert by_id["shard-2"]["renew_failures_total"] == 3
    finally:
        router.shutdown()
        s1.stop()
        s2.stop()


# ---------------------------------------------------------------------------
# 2) 全部不可达 → unavailable，求和 null（不得假 0）
# ---------------------------------------------------------------------------


def test_lease_aggregate_all_unreachable_is_null_not_zero(monkeypatch):
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TTL_MS", "50")
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TIMEOUT_MS", "100")
    router = _make_router([_FakeHandle("shard-1", _dead_port()),
                           _FakeHandle("shard-2", _dead_port())])
    try:
        block = _wait_lease(router, lambda b: b.get("status") == "unavailable")
        assert block is not None
        assert block["status"] == "unavailable"
        assert block["aggregated"] is False
        assert block["shards"]["ok"] == 0 and block["shards"]["total"] == 2
        for key in LEASE_KEYS:
            assert block[key] is None, f"{key} 不得假 0（实得 {block[key]!r}）"
        assert block["per_shard"], "失败时仍应有逐 shard 明细"
        assert all(row["status"] != "ok" for row in block["per_shard"])
    finally:
        router.shutdown()


# ---------------------------------------------------------------------------
# 3) 部分不可达 → partial，sum 只覆盖可达 shard 且显式标注
# ---------------------------------------------------------------------------


def test_lease_aggregate_partial_when_one_shard_down(monkeypatch):
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TTL_MS", "50")
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TIMEOUT_MS", "300")
    good = _ShardServer(_counters(7, 8, 9))
    router = _make_router([_FakeHandle("shard-1", good.port),
                           _FakeHandle("shard-2", _dead_port())])
    try:
        block = _wait_lease(router, lambda b: b.get("status") == "partial")
        assert block is not None
        assert block["status"] == "partial"
        assert block["shards"] == {"ok": 1, "total": 2, "truncated": False}
        assert block["renew_failures_total"] == 7
        assert block["heartbeat_lock_timeouts_total"] == 8
        assert block["lease_lost_total"] == 9
        by_id = {row["shard_id"]: row for row in block["per_shard"]}
        assert by_id["shard-1"]["status"] == "ok"
        assert by_id["shard-2"]["status"] != "ok"
        assert by_id["shard-2"]["error"] is not None
    finally:
        router.shutdown()
        good.stop()


# ---------------------------------------------------------------------------
# 4) 慢 shard 不得阻塞 /healthz 请求路径
# ---------------------------------------------------------------------------


def test_slow_shard_does_not_block_healthz_request(monkeypatch):
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TTL_MS", "100")
    monkeypatch.setenv("EUREKA_ROUTER_LEASE_HEALTH_TIMEOUT_MS", "200")
    fast = _ShardServer(_counters(1, 2, 3))
    slow = _ShardServer(_counters(100, 100, 100), delay=1.0)
    router = _make_router([_FakeHandle("shard-1", fast.port),
                           _FakeHandle("shard-2", slow.port)])
    try:
        block = _wait_lease(router, lambda b: b.get("status") == "partial", timeout=6.0)
        assert block is not None and block["status"] == "partial"
        by_id = {row["shard_id"]: row for row in block["per_shard"]}
        assert by_id["shard-2"]["status"] != "ok"
        assert block["renew_failures_total"] == 1, "只应求和可达 shard"

        walls = []
        for _ in range(20):
            start = time.perf_counter()
            body = router.healthz()
            walls.append(time.perf_counter() - start)
            assert "lease" in body
        assert max(walls) < 0.2, f"/healthz 请求被慢 shard 阻塞: max={max(walls):.3f}s"
    finally:
        router.shutdown()
        fast.stop()
        slow.stop()


# ---------------------------------------------------------------------------
# 5) 真实栈：聚合值 == 各 shard 自身 counts；kill 1 shard → partial
# ---------------------------------------------------------------------------


@pytest.fixture
def real_stack(tmp_path):
    from e2e_harness import start_exec, start_gateway, stop_exec, temp_db

    db_path = temp_db("g2_lease_healthz")
    gateway, token = start_gateway(db_path)
    stack = start_exec(gateway_url=gateway.write_url, token=token, shards=2)
    try:
        yield stack
    finally:
        stop_exec(stack)
        try:
            gateway.stop()
        except Exception:  # noqa: BLE001
            pass
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass


def _http_get(host: str, port: int, path: str, timeout: float = 5.0) -> dict:
    from e2e_harness import http

    status, body = http(host, port, "GET", path, timeout=timeout)
    assert status == 200, body
    return body


def test_real_shards_aggregate_matches_each_shard_and_degrades_on_kill(real_stack):
    stack = real_stack
    stack["router"].healthz()  # 触发惰性聚合线程

    deadline = time.monotonic() + 6.0
    block = None
    while time.monotonic() < deadline:
        block = _http_get(stack["host"], stack["http_port"], "/healthz").get("lease")
        if block and block.get("status") == "ok":
            break
        time.sleep(0.05)
    assert block is not None and block["status"] == "ok", block
    assert block["shards"]["total"] == 2

    handles = [h for h in stack["pool"].shards if not h.dead]
    assert len(handles) == 2
    expected = {key: 0 for key in LEASE_KEYS}
    for handle in handles:
        shard_body = _http_get("127.0.0.1", int(handle.port), "/healthz")
        for key in LEASE_KEYS:
            expected[key] += int(shard_body["counters"][SHARD_KEYS[LEASE_KEYS.index(key)]])
    for key in LEASE_KEYS:
        assert block[key] == expected[key], (key, block[key], expected[key])

    # 故障注入：kill 本实例隔离 shard-1（非共享核/桥）
    victim = handles[0]
    victim.proc.kill()
    try:
        victim.proc.wait(timeout=5)
    except Exception:  # noqa: BLE001
        pass

    deadline = time.monotonic() + 6.0
    partial = None
    while time.monotonic() < deadline:
        partial = _http_get(stack["host"], stack["http_port"], "/healthz").get("lease")
        if partial and partial.get("status") == "partial":
            break
        time.sleep(0.05)
    assert partial is not None and partial["status"] == "partial", partial
    assert partial["shards"]["ok"] == 1
    assert partial["shards"]["total"] == 2
    for key in LEASE_KEYS:
        assert partial[key] is not None  # 至少一个可达 shard，求和为数值
    assert sum(1 for row in partial["per_shard"] if row["status"] != "ok") == 1

    start = time.perf_counter()
    _http_get(stack["host"], stack["http_port"], "/healthz")
    assert time.perf_counter() - start < 1.0, "/healthz 在 shard down 时阻塞"
