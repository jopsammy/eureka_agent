# -*- coding: utf-8 -*-
"""B1：桥接 worker 饥饿修复套件（Eureka 会话假死事故，2026-12-04）。

变更档：.trae/documents/20261204_模块0_Eureka会话假死桥接线程饥饿修复.md。
事故：核 /session/status 变慢时，status/active 经只读合流（1 leader + N follower）
各占 1 个 worker 槽、旧等待上限 300s ⇒ 24 worker 被成片占满 ⇒ 桥整体不可达
（含纯进程内、无核依赖的 /healthz）。

钉住的判据（fake slow kernel，无需真实核）：
- S1：慢核（60s 挂起）+ 50 并发 /api/session/status → status 有界失败
  （503 过载 / 504 超时），耗时 ≈ 上限而非 300s；
- S2：同一慢核风暴下 /healthz 仍 <1s（worker 饥饿免疫）；
- S3：慢核风暴期 workerBusy 被 status 专用并发上限界住（远小于全部 worker）；
- S4：风暴后 workerBusy 归零（无泄漏）；核恢复后 status 正常 200；
- S5：/healthz 在 worker 槽全被占时仍可服务（per-request 模式槽豁免）；
- S6：b7 `status_stale` warning 去重（同 reason+pid ~1s 至多一条）；降级语义不变。

隔离：随机端口（0，绝不绑 8770）；stub 掉与 worker 饥饿正交的核后端健康探测块
（其自身有 5s 探测超时，会污染 healthz 延迟归因）；纯进程内，无子进程、无窗。
运行：python -m pytest modules/模块0_核适配层/test_u0_bridge_status_starvation.py -v
"""

import asyncio
import http.client
import json
import os
import sys
import threading
import time
import unittest
from typing import Any

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel_adapter  # noqa: E402


class _Missing:
    pass


def _wait_until(predicate, timeout_s: float, step_s: float = 0.02) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step_s)
    return predicate()


def _snapshot(server: Any) -> dict:
    metrics = getattr(server, "_metrics", None)
    return metrics.snapshot() if metrics is not None else {}


class _FakeSlowKernel:
    """fake `fetch_busy_session_ids`：挂起 `hang_s`（被 asyncio.wait_for 取消）。"""

    def __init__(self, hang_s: float = 60.0, result: Any = None) -> None:
        self.hang_s = hang_s
        self.result = result if result is not None else []
        self.calls = 0
        self._lock = threading.Lock()

    async def __call__(self) -> Any:
        with self._lock:
            self.calls += 1
        await asyncio.sleep(self.hang_s)
        return self.result


class _FakeFastKernel:
    """fake `fetch_busy_session_ids`：立即返回（恢复验证用）。"""

    def __init__(self, result: Any) -> None:
        self.result = result
        self.calls = 0
        self._lock = threading.Lock()

    async def __call__(self) -> Any:
        with self._lock:
            self.calls += 1
        return self.result


class _BridgeCase(unittest.TestCase):
    """起桥（随机端口）+ 用例级 patch + 收尾还原。"""

    def setUp(self) -> None:
        self._saved: dict = {}
        self._servers: list = []
        # 核后端健康探测块有自身 5s 探测超时（与 worker 饥饿正交）——stub 保证 healthz
        # 延迟归因只指向 worker 饥饿，不掺入核探测冷启动。
        old_kbh = getattr(bridge, "kernel_backend_healthz_block", _Missing)
        self._saved["__kernel_backend_healthz_block__"] = old_kbh
        bridge.kernel_backend_healthz_block = lambda: {
            "backend": "prokaryon", "base_url": "", "source": "explicit",
            "health": True, "strict": True, "state": "up",
        }

    def tearDown(self) -> None:
        for server in self._servers:
            try:
                server.shutdown()
            finally:
                server.server_close()
        self._servers = []
        for key, old in self._saved.items():
            if key == "__kernel_backend_healthz_block__":
                if old is _Missing:
                    delattr(bridge, "kernel_backend_healthz_block")
                else:
                    bridge.kernel_backend_healthz_block = old
                continue
            if old is _Missing:
                if hasattr(bridge, key):
                    delattr(bridge, key)
            else:
                setattr(bridge, key, old)

    def _set(self, key: str, value: Any) -> None:
        if key not in self._saved:
            self._saved[key] = getattr(bridge, key, _Missing)
        setattr(bridge, key, value)

    def _mount_kernel(self, fake: Any) -> None:
        # 只保存一次原值（恢复验证会二次 mount；重复覆盖会把 fake 当成原值回填，
        # 污染后续测试的全局 fetch_busy_session_ids）。
        if "fetch_busy_session_ids" not in self._saved:
            self._saved["fetch_busy_session_ids"] = getattr(
                bridge, "fetch_busy_session_ids", _Missing)
        bridge.fetch_busy_session_ids = fake

    def _start(self, **extra: Any) -> tuple:
        for key, value in extra.items():
            self._set(key, value)
        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), bridge._BridgeHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self._servers.append(server)
        return server, server.server_address[1]

    def _get(self, port: int, path: str, timeout: float = 30.0) -> tuple:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        try:
            conn.request("GET", path)
            resp = conn.getresponse()
            return resp.status, resp.read(), dict(resp.getheaders())
        finally:
            conn.close()


class TestStatusStarvation(_BridgeCase):
    def test_slow_kernel_bounded_status_and_fast_healthz(self) -> None:
        """S1–S4：慢核 + 50 并发 status → status 有界失败、healthz <1s、worker 不泄漏、恢复。"""
        fake = _FakeSlowKernel(hang_s=60.0)
        self._mount_kernel(fake)
        status_cap = 4
        status_timeout = 4.0
        server, port = self._start(
            BRIDGE_MAX_WORKERS=24,
            BRIDGE_SESSION_STATUS_MAX_CONCURRENCY=status_cap,
            BRIDGE_SESSION_STATUS_TIMEOUT_S=status_timeout,
            BRIDGE_READ_COALESCE_TTL_MS=500,
            BRIDGE_HTTP_KEEPALIVE=True,
            BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S=30.0,
        )
        self.assertIsNotNone(getattr(server, "_status_slot", None),
                             "S3 红断言：应有 status/active 专用并发上限槽")

        n = 50
        results: list = [None] * n
        barrier = threading.Barrier(n)

        def _worker(idx: int) -> None:
            try:
                barrier.wait(timeout=10)
                t0 = time.monotonic()
                status, body, _ = self._get(port, "/api/session/status", timeout=30.0)
                results[idx] = (status, time.monotonic() - t0, body)
            except Exception as exc:  # noqa: BLE001
                results[idx] = ("EXC", exc, b"")

        threads = [threading.Thread(target=_worker, args=(i,), daemon=True) for i in range(n)]
        for t in threads:
            t.start()
        # 风暴中场：issue healthz 并采样 workerBusy（此时 4 个 worker 应被 status 占住）
        time.sleep(0.5)
        hz_t0 = time.monotonic()
        hz_status, hz_body, _ = self._get(port, "/healthz", timeout=10.0)
        hz_elapsed = time.monotonic() - hz_t0
        busy_sample = _snapshot(server).get("workerBusy", -1)

        for t in threads:
            t.join(timeout=status_timeout + 20)
        self.assertTrue(all(r is not None for r in results), "S1：全部 status 请求应有结果")

        # S2：healthz 在慢核风暴下 <1s
        self.assertEqual(hz_status, 200, "S2：healthz 应 200")
        self.assertLess(hz_elapsed, 1.0,
                        "S2：慢核 + 50 并发 status 下 healthz 必须 <1s；实得 %.3fs" % hz_elapsed)
        self.assertTrue(json.loads(hz_body).get("data", {}).get("pid"),
                        "S2：healthz 响应应含 pid（观测动作确实发生）")

        # S3：workerBusy 被专用上限界住（远小于全部 24 worker）
        self.assertGreaterEqual(busy_sample, 1, "S3 I7：应观测到 worker 被 status 占用（busy>0）")
        self.assertLessEqual(busy_sample, status_cap + 3,
                             "S3：status 占用 worker 应被专用上限界住；实得 %s（worker 数=24）"
                             % busy_sample)

        # S1：status 全部有界失败（503 过载 / 504 超时），且没有 300s 级悬挂
        codes = []
        long_hangs = []
        for status, elapsed, _body in results:
            if status == "EXC":
                self.fail("S1：status 请求不应异常退出：%r" % (elapsed,))
            codes.append(status)
            self.assertIn(status, (503, 504),
                          "S1：慢核下 status 必须 503/504 有界失败；实得 %s" % status)
            if status == 504:
                self.assertLessEqual(elapsed, status_timeout + 2.0,
                                     "S1：504 应为有界超时（≈%.1fs），实得 %.2fs"
                                     % (status_timeout, elapsed))
            if elapsed > status_timeout + 5.0:
                long_hangs.append(elapsed)
        self.assertFalse(long_hangs, "S1：不得出现 300s 级悬挂；%r" % long_hangs)
        self.assertIn(503, codes, "S1：50 并发超上限应至少有一个 503 过载快速失败")
        self.assertIn(504, codes, "S1：进入合流的领导者/跟随者应有界 504 超时")

        # S4：workerBusy 归零（无槽泄漏）
        self.assertTrue(
            _wait_until(lambda: _snapshot(server).get("workerBusy", -1) == 0, 5.0),
            "S4：风暴后 workerBusy 应归零（无泄漏）；实得 %s"
            % _snapshot(server).get("workerBusy"),
        )

        # S4：核恢复后 status 正常 200
        self._mount_kernel(_FakeFastKernel(["ses_recovered"]))
        rec_status, rec_body, _ = self._get(port, "/api/session/status", timeout=10.0)
        self.assertEqual(rec_status, 200, "S4：核恢复后 status 应 200")
        self.assertEqual(json.loads(rec_body)["data"], ["ses_recovered"],
                         "S4：恢复后应返回真实 busy 集合")

        # 计数旁证（add-only）
        counters = _snapshot(server)
        self.assertGreaterEqual(counters.get("sessionStatusRejected", 0), 1,
                                "S1：应记录 sessionStatusRejected（过载快速失败）")
        self.assertGreaterEqual(counters.get("sessionStatusTimeouts", 0), 1,
                                "S1：应记录 sessionStatusTimeouts（有界超时）")
        self.assertEqual(counters.get("sessionStatusBusy", 0), 0,
                         "S4：sessionStatusBusy 归零")


class TestHealthzWorkerExemption(_BridgeCase):
    def test_healthz_served_when_all_workers_busy(self) -> None:
        """S5：worker 槽全被占（worker=1 手工占满）时 /healthz 仍可 <1s 服务。"""
        server, port = self._start(
            BRIDGE_MAX_WORKERS=1,
            BRIDGE_HTTP_KEEPALIVE=True,
        )
        slot = server._slot
        self.assertTrue(slot.acquire(blocking=False), "I7：应能占满唯一 worker 槽")
        try:
            t0 = time.monotonic()
            status, _body, _ = self._get(port, "/healthz", timeout=5.0)
            elapsed = time.monotonic() - t0
            self.assertEqual(status, 200,
                             "S5 红断言：worker 槽耗尽时 healthz 仍应可服务（槽豁免）")
            self.assertLess(elapsed, 1.0, "S5：healthz 应 <1s；实得 %.3fs" % elapsed)
        finally:
            slot.release()


class TestStatusCapDisabled(_BridgeCase):
    def test_cap_zero_disables_dedicated_slot(self) -> None:
        """回退口：MAX_CONCURRENCY=0 → 无专用槽（旧无界并发，逐字节回退）。"""
        server, _port = self._start(
            BRIDGE_SESSION_STATUS_MAX_CONCURRENCY=0,
            BRIDGE_MAX_WORKERS=24,
        )
        self.assertIsNone(getattr(server, "_status_slot", None),
                          "回退口：MAX_CONCURRENCY=0 应不建专用槽")


class TestB7StaleWarnDedup(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_state = dict(bridge._B7_STALE_WARN_STATE)

    def tearDown(self) -> None:
        bridge._B7_STALE_WARN_STATE.update(self._saved_state)

    def test_same_state_deduped_and_change_emits(self) -> None:
        st = bridge._B7_STALE_WARN_STATE
        st.update(reason=None, pid=None, ts=0.0)
        self.assertTrue(bridge._b7_should_warn_stale("status_stale", 111),
                        "S6：首次陈旧应打印")
        self.assertFalse(bridge._b7_should_warn_stale("status_stale", 111),
                         "S6：同 reason+pid 立即重复应被去重")
        self.assertTrue(bridge._b7_should_warn_stale("pid_dead", 111),
                        "S6：reason 变化应立即打印")
        self.assertTrue(bridge._b7_should_warn_stale("pid_dead", 222),
                        "S6：pid 变化应立即打印")
        # 间隔到期后同一状态应再次打印
        st["ts"] = 0.0
        self.assertTrue(bridge._b7_should_warn_stale("pid_dead", 222),
                        "S6：超过去重间隔应再次打印")

    def test_downgrade_semantics_preserved(self) -> None:
        """S6：去重不改降级语义（仍 state=failed，其余字段保留）。"""
        block = {"state": "running", "pid": 999999999, "lagMs": 12}
        out = bridge._b7_downgrade_if_stale(block)
        self.assertEqual(out["state"], "failed", "S6：陈旧仍降级 state=failed")
        self.assertEqual(out["pid"], 999999999, "S6：实际字段保留（pid 原样）")
        self.assertEqual(out["lagMs"], 12, "S6：实际字段保留（lagMs 原样）")


class TestHealthzNoKernelProbeR2(unittest.TestCase):
    """R-2（独立复核回炉）：`/healthz` 绝不因核后端探测而阻塞。

    手法：把 `_probe_backend_identity` / `_sync_health_ok` / `_sync_base_health_ok`
    换成 sleep 5s 的探针（并计数）；`EUREKA_KERNEL_BACKEND` 删除；清空身份/健康缓存。
    - GREEN（cached_only=True）：零探针调用、<1s、`state="unknown"`；
    - RED（缺省路径）：确会调用身份探测（≥5s）——证明原风险点；
    - 端到端：真实 HTTP `/healthz` 在 5s 探针就位时仍 <1s 且 `kernel_backend.state=="unknown"`。
    """

    def setUp(self) -> None:
        k = kernel_adapter
        self._k = k
        self._saved_env = os.environ.pop("EUREKA_KERNEL_BACKEND", None)
        self._saved_identity = dict(k._BACKEND_IDENTITY)
        self._saved_health = dict(k._BACKEND_HEALTH)
        k._BACKEND_IDENTITY.clear()
        k._BACKEND_HEALTH.clear()
        self._orig = {
            "_probe_backend_identity": k._probe_backend_identity,
            "_sync_health_ok": k._sync_health_ok,
            "_sync_base_health_ok": k._sync_base_health_ok,
        }
        self.calls = {"probe": 0, "sync": 0, "sync_base": 0}

        def _slow_probe(base, *, refresh=False):
            self.calls["probe"] += 1
            time.sleep(5.0)
            return {"identified": False, "endpoint": None, "probe_error": "slow_probe"}

        def _slow_sync(port, timeout_s=None):
            self.calls["sync"] += 1
            time.sleep(5.0)
            return False

        def _slow_sync_base(base, timeout_s=None):
            self.calls["sync_base"] += 1
            time.sleep(5.0)
            return False

        k._probe_backend_identity = _slow_probe
        k._sync_health_ok = _slow_sync
        k._sync_base_health_ok = _slow_sync_base

    def tearDown(self) -> None:
        for name, fn in self._orig.items():
            setattr(self._k, name, fn)
        self._k._BACKEND_IDENTITY.clear()
        self._k._BACKEND_IDENTITY.update(self._saved_identity)
        self._k._BACKEND_HEALTH.clear()
        self._k._BACKEND_HEALTH.update(self._saved_health)
        if self._saved_env is not None:
            os.environ["EUREKA_KERNEL_BACKEND"] = self._saved_env

    def test_cached_only_no_network_green(self) -> None:
        """GREEN：cached_only=True 零探针、<1s、state=unknown/health=None。"""
        # 身份缓存清空 ⇒ 缺省路径会联网；cached_only 必须不联网。
        self.assertTrue(self._k.KERNEL_BASE_URL, "I7：需非空 base 才有探测分支")
        t0 = time.monotonic()
        info = self._k.kernel_backend_info(cached_only=True)
        elapsed = time.monotonic() - t0
        self.assertLess(elapsed, 1.0, "R-2：cached_only 必须 <1s；实得 %.3fs" % elapsed)
        self.assertEqual(self.calls, {"probe": 0, "sync": 0, "sync_base": 0},
                         "R-2：cached_only 不得发起任何网络探测；实得 %r" % (self.calls,))
        self.assertEqual(info["state"], "unknown", "R-2：缓存缺失 → state=unknown")
        self.assertIsNone(info["health"], "R-2：缓存缺失 → health=None")

    def test_default_path_would_probe_red(self) -> None:
        """RED（证明原风险）：缺省 `kernel_backend_info()` 在缓存清空时会调身份探测（5s）。"""
        t0 = time.monotonic()
        self._k.kernel_backend_info()
        elapsed = time.monotonic() - t0
        self.assertGreaterEqual(elapsed, 4.5,
                                "RED：缺省路径应触发 5s 身份探测（证明被拦截点真实存在）")
        self.assertEqual(self.calls["probe"], 1, "RED：缺省路径应调用一次身份探测")

    def test_healthz_http_fast_and_unknown(self) -> None:
        """端到端：真实 HTTP `/healthz` 在 5s 探针就位时仍 <1s 且 state=unknown。"""
        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), bridge._BridgeHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            port = server.server_address[1]
            t0 = time.monotonic()
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10.0)
            try:
                conn.request("GET", "/healthz")
                resp = conn.getresponse()
                body = resp.read()
            finally:
                conn.close()
            elapsed = time.monotonic() - t0
            self.assertEqual(resp.status, 200, "R-2：healthz 应 200（不 5xx）")
            self.assertLess(elapsed, 1.0,
                            "R-2：核后端探测缓存过期时 /healthz 仍须 <1s；实得 %.3fs" % elapsed)
            data = json.loads(body)["data"]
            self.assertEqual(data["kernel_backend"]["state"], "unknown",
                             "R-2：/healthz.kernel_backend.state 应为 unknown")
            self.assertEqual(self.calls["probe"], 0,
                             "R-2：/healthz 不得触发身份探测")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
