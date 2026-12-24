# -*- coding: utf-8 -*-
"""F21 R10 W10-5 桥 listen backlog 硬化套件（通道 A；红先证两跑制；资源护栏内建）。

变更档：.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md
依据：F20 b6_3c 三源互证归因（worker 信号量阻塞 accept 时连接堆积内核 backlog，
旧缺省 5 在点击风暴下瞬时饱和 → 部分连接「连接级即拒」）；W10-1 预算口径。

钉住的判据（对应变更档 §2①/②）：
- C1（红主断言·改前红）：backlog 缺省 128（单点定义 + 实例级 request_queue_size
  生效 + _metrics 证据锚）；改前 socketserver 缺省 5。
- C2（红主断言·改前红 + 兼容钉）：env 矩阵——缺省 128；EUREKA_BRIDGE_LISTEN_BACKLOG=5
  为**回退口**（逐字节旧行为，新旧同绿）；=64 生效；非法值回退 128。
- C3（红主断言·改前红 + 向后兼容钉）：/healthz 增补 bridgeCounters（accepted/
  rejected/queueDepth/queueDepthMax/workerBusy/workerCapacity/listenBacklog）；
  既有 7 字段不动；请求间 accepted 严格递增（计数器真实工作）。
- C4（红绿双态区分力）：饱和压测——worker 槽=1 占满后并发 40 连接：
  小 backlog(5) ⇒ 连接级失败 ≥1（RED 侧复现）；backlog=128 ⇒ 零连接级失败、
  40/40 排队后全部 200（GREEN 侧）；服务端 rejected == 0（内核拒连不可见——
  诚实观测边界钉）；queueDepthMax ≥ 1（观测动作确实发生的器械自检）。
  确定性标定（2026-10-08 三跑）：连接超时 1.5s < 占槽 4s ⇒ 溢出连接在窗口内
  必败（RST 或 SYN 丢弃超时），不会因队列排空后 SYN 重试"偷渡"成 ok
  （标定探针 scripts/probe_client_diff.py 3×3 稳定：5→6 ok/34 fail；128→40 ok）。
- C5（回归钉·新旧同绿）：worker 槽满 = 排队不拒绝（W10-2 C5 语义不回归）。
- I7 器械自检：子进程实导入路径核验；饱和窗口 holder 进入 handler 事件；
  客户端分型计数总和 = 尝试数；服务端计数快照实测。
- 资源护栏（2026-10-08 整机重启后新增）：并发上限 40（≤256）；连接全超时必关；
  每步记录本进程 RSS 与系统 avail（psutil），>1GB 或 avail<6GB 立即断言停手。

运行：python -m pytest modules/模块0_核适配层/test_u0_bridge_backlog.py -v
"""

import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_capacity_params as capacity  # noqa: E402

try:
    import psutil
except ImportError:  # pragma: no cover —— 环境无 psutil 时护栏降级为不记录
    psutil = None

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # 硬约束：subprocess 必带 CREATE_NO_WINDOW
_N_CLIENTS = 40                # 资源护栏：饱和并发 ≤ 256
_HOLD_S = 4.0                  # holder 占槽窗口（> 客户端连接超时；防 SYN 重试窗口内偷渡）
_CONNECT_TIMEOUT_S = 1.5       # 连接超时（窗口 < hold：溢出连接在窗口内必败——RST 或 SYN 丢弃超时）


def _resource_guard(tag: str) -> None:
    """资源护栏（整机重启事故后硬约束）：记录并强制 RSS / 系统 avail 上下限。"""
    if psutil is None:
        return
    rss = psutil.Process(os.getpid()).memory_info().rss
    avail = psutil.virtual_memory().available
    print("[I7-res] %s rssMB=%.1f sysAvailGB=%.2f" % (tag, rss / 1e6, avail / 1e9))
    assert rss < 1e9, "资源护栏：本进程 RSS %.0fMB 超 1GB，停手上报" % (rss / 1e6)
    assert avail > 6e9, "资源护栏：系统 avail %.2fGB < 6GB，停手上报" % (avail / 1e9)


class _SlowHandler(BaseHTTPRequestHandler):
    """占槽用慢 handler（真实 HTTP 应答，供排队语义验证）。"""
    protocol_version = "HTTP/1.1"
    entered = threading.Event()
    release = threading.Event()

    def do_GET(self):  # noqa: N802
        type(self).entered.set()
        type(self).release.wait(20)
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # 静默
        pass


def _client_exchange(port: int, connect_timeout: float = _CONNECT_TIMEOUT_S,
                     read_timeout: float = 30.0) -> str:
    """单客户端完整交换（ok = 收到 HTTP 200；其余 = fail:<分型>）。

    标定（W10-5 §C4，2026-10-08 三跑标定）：连接超时 1.5s < 占槽窗口 4s，
    溢出连接在窗口内必败（Windows 表现为 SYN 丢弃 → 连接超时，或 RST → refused）；
    连接必带超时；成功/失败路径都关闭套接字（资源护栏）。
    """
    sock = None
    try:
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=connect_timeout)
        except socket.timeout:
            return "fail:conn-timeout"
        except (ConnectionRefusedError, ConnectionResetError, ConnectionAbortedError):
            return "fail:conn-refused"
        except OSError as exc:
            win = getattr(exc, "winerror", None)
            if win in (10061, 10054, 10053):  # WSAECONNREFUSED / RESET / ABORTED
                return "fail:conn-refused"
            return "fail:conn-other:%s" % (win or exc.errno,)
        try:
            sock.settimeout(read_timeout)
            sock.sendall(b"GET / HTTP/1.0\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                data += chunk
            if data.startswith(b"HTTP/1.0 200") or data.startswith(b"HTTP/1.1 200"):
                return "ok"
            return "fail:badresp"
        except socket.timeout:
            return "fail:read-timeout"
        except OSError:
            return "fail:break"
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


def _saturation_case(backlog: int, n_clients: int = _N_CLIENTS, hold_s: float = _HOLD_S) -> dict:
    """饱和压测一态：worker 槽=1 占满 → N 并发完整交换 → 分型 + 服务端快照。

    确定性口径（标定依据见套件头）：连接超时 1.5s < 占槽窗口 4s ⇒
    溢出连接在窗口内必败（不会因队列排空后 SYN 重试而"偷渡"成功）。
    """
    _SlowHandler.entered.clear()
    _SlowHandler.release.clear()
    old_workers = bridge.BRIDGE_MAX_WORKERS
    old_backlog = getattr(bridge, "BRIDGE_LISTEN_BACKLOG", None)
    bridge.BRIDGE_MAX_WORKERS = 1
    bridge.BRIDGE_LISTEN_BACKLOG = backlog
    server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), _SlowHandler)
    port = server.server_address[1]
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    outcome_counts: dict = {}
    metrics_snapshot = None
    try:
        holder = threading.Thread(
            target=_client_exchange, args=(port, 10.0), daemon=True)
        holder.start()
        # I7 器械自检：holder 确实进入唯一 handler（槽位确被占用 = 观测动作发生）
        if not _SlowHandler.entered.wait(6.0):
            raise AssertionError("I7：holder 未进入 handler——饱和观测动作未发生")
        time.sleep(0.15)  # 让 accept 循环进入阻塞取槽窗口
        results = []
        lock = threading.Lock()

        def _worker():
            r = _client_exchange(port)
            with lock:
                results.append(r)

        threads = [threading.Thread(target=_worker, daemon=True) for _ in range(n_clients)]
        for th in threads:
            th.start()
        # 保持槽位占满覆盖连接尝试期（连接超时 1.5s < hold 4s：溢出连接必败于窗口内）
        time.sleep(hold_s)
        _SlowHandler.release.set()
        holder.join(30)
        for th in threads:
            th.join(45)
        for r in results:
            outcome_counts[r] = outcome_counts.get(r, 0) + 1
        # 快照在全部客户端结束后取（读侧一致快照；queue 应已排空）
        for _ in range(50):
            metrics_snapshot = getattr(server, "_metrics", None)
            if metrics_snapshot is not None:
                metrics_snapshot = metrics_snapshot.snapshot()
                if metrics_snapshot.get("queueDepth") == 0:
                    break
            time.sleep(0.1)
        failed = sum(count for outcome, count in outcome_counts.items()
                     if outcome != "ok")
        print("[I7-c4] backlog=%d outcomes=%s failed=%d"
              % (backlog, outcome_counts, failed))
        return {"backlog": backlog, "port": port, "outcomes": outcome_counts,
                "metrics": metrics_snapshot, "attempted": n_clients,
                "failed": failed, "alive_clients": sum(outcome_counts.values())}
    finally:
        _SlowHandler.release.set()
        server.shutdown()
        server.server_close()
        bridge.BRIDGE_MAX_WORKERS = old_workers
        if old_backlog is not None:
            bridge.BRIDGE_LISTEN_BACKLOG = old_backlog


# ---- C1：缺省与实例级生效（红主断言） ----------------------------------------------


class TestC1Defaults(unittest.TestCase):
    """C1：backlog 缺省 128（单点定义）、实例级 request_queue_size 生效、metrics 证据锚。"""

    def test_c1_single_point_default_is_128(self) -> None:
        _resource_guard("C1")
        self.assertIsInstance(capacity.BRIDGE_LISTEN_BACKLOG, int, "I7：单点定义应可观测")
        self.assertEqual(capacity.BRIDGE_LISTEN_BACKLOG, 128,
                         "C1 红断言：单点定义缺省应为 128（改前无此参数）")
        self.assertEqual(bridge.BRIDGE_LISTEN_BACKLOG, 128,
                         "C1 红断言：桥模块接入值应为 128（改前无此常量）")

    def test_c1_instance_level_effective(self) -> None:
        old_backlog = getattr(bridge, "BRIDGE_LISTEN_BACKLOG", None)
        bridge.BRIDGE_LISTEN_BACKLOG = 64
        try:
            server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), _SlowHandler)
            try:
                # I7 器械自检：真实 socket 已 listen（server_address 可观测）＋实例属性生效
                self.assertEqual(server.request_queue_size, 64,
                                 "C1：实例级 request_queue_size 应取单点定义值（先于 listen 生效）")
                metrics = getattr(server, "_metrics", None)
                self.assertIsNotNone(metrics, "C1 红断言：改前无 _BridgeServerMetrics 证据锚")
                self.assertEqual(metrics.snapshot()["listenBacklog"], 64,
                                 "C1：metrics.listenBacklog 应与实例生效值同源")
            finally:
                server.server_close()
        finally:
            if old_backlog is not None:
                bridge.BRIDGE_LISTEN_BACKLOG = old_backlog


# ---- C2：env 矩阵（子进程独立导入——env 于导入期解析） ------------------------------


class TestC2EnvMatrix(unittest.TestCase):
    """C2：缺省 128 / 5 回退口 / 64 生效 / 非法回退——实例级 request_queue_size 观测。"""

    _tmp: str = ""
    _child: str = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.mkdtemp(prefix="w10_5_backlog_")
        cls._child = os.path.join(cls._tmp, "backlog_child.py")
        with open(cls._child, "w", encoding="utf-8") as fh:
            fh.write(
                "import json, os, sys\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import 模块0_核适配层.u0_http_bridge as b\n"
                "srv = b._BoundedThreadingHTTPServer(('127.0.0.1', 0), b._BridgeHandler)\n"
                "print(json.dumps({\n"
                "    'rqs': srv.request_queue_size,\n"
                "    'mod': os.path.dirname(os.path.abspath(b.__file__)),\n"
                "}, ensure_ascii=True))\n"
                "srv.server_close()\n"
            )

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def _run_child(self, extra_env: dict) -> dict:
        env = dict(os.environ)
        for name in (
            "EUREKA_BRIDGE_LISTEN_BACKLOG",
            "EUREKA_BRIDGE_MAX_WORKERS",
            "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS",
            "EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS",
            "U0_SSE_MAX_CONNECTIONS",
            "U0_HTTP_MAX_CONNECTIONS",
        ):
            env.pop(name, None)
        env.update(extra_env)
        proc = subprocess.run(
            [sys.executable, self._child, _PACKAGE_ROOT],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=env, timeout=180, creationflags=_CREATE_NO_WINDOW,
        )
        self.assertEqual(proc.returncode, 0, f"子进程启动失败：{proc.stderr[-800:]}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        # I7 器械自检：子进程实导入路径 = 本测试同源包根（观测动作发生，非伪绿）
        self.assertEqual(
            os.path.normcase(os.path.dirname(payload["mod"])),
            os.path.normcase(_PACKAGE_ROOT),
            f"I7：子进程导入来源应为本测试同源包根；实得 {payload['mod']}",
        )
        return payload

    def test_c2a_default_128(self) -> None:
        out = self._run_child({})
        self.assertEqual(out["rqs"], 128,
                         "C2 红断言：无 env 时实例 backlog 应为 128（改前缺省 5）")

    def test_c2b_fallback_5_is_legacy_behavior(self) -> None:
        out = self._run_child({"EUREKA_BRIDGE_LISTEN_BACKLOG": "5"})
        self.assertEqual(out["rqs"], 5,
                         "C2 回退口钉：置 5 = 逐字节旧行为（新旧同绿）")

    def test_c2c_override_64(self) -> None:
        out = self._run_child({"EUREKA_BRIDGE_LISTEN_BACKLOG": "64"})
        self.assertEqual(out["rqs"], 64,
                         "C2 红断言：env 64 应生效（改前恒 5）")

    def test_c2d_invalid_falls_back_128(self) -> None:
        out = self._run_child({"EUREKA_BRIDGE_LISTEN_BACKLOG": "abc"})
        self.assertEqual(out["rqs"], 128,
                         "C2 红断言：非法值应回退缺省 128（_env_int 语义；改前恒 5）")


# ---- C3：healthz bridgeCounters（红主断言 + 向后兼容钉） ----------------------------


class TestC3HealthzCounters(unittest.TestCase):
    def _get_healthz(self, port: int) -> dict:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            conn.request("GET", "/healthz")
            resp = conn.getresponse()
            self.assertEqual(resp.status, 200, "C3：/healthz 应 200")
            body = json.loads(resp.read().decode("utf-8"))
        finally:
            conn.close()
        self.assertIsInstance(body, dict)
        data = body.get("data")
        self.assertIsInstance(data, dict, "C3：/healthz 应包 {'data': {...}}（响应同构）")
        return data

    def test_c3_counters_present_and_backward_compatible(self) -> None:
        _resource_guard("C3")
        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), bridge._BridgeHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        try:
            first = self._get_healthz(port)
            # 向后兼容钉：既有 7 字段不动（N1 4 字段 + Wave3 核通道 3 字段）
            for key in ("pid", "uptimeMs", "version", "startedAt",
                        "kernelChannel", "kernelBaseUrl", "kernelCheckedAtMs"):
                self.assertIn(key, first, f"C3：既有字段 {key} 不得缺失（add-only）")
            counters = first.get("bridgeCounters")
            self.assertIsInstance(counters, dict,
                                  "C3 红断言：改前 /healthz 无 bridgeCounters 增量对象")
            for key in ("accepted", "rejected", "queueDepth", "queueDepthMax",
                        "workerBusy", "workerCapacity", "listenBacklog"):
                self.assertIn(key, counters, f"C3：bridgeCounters 缺字段 {key}")
            self.assertEqual(counters["listenBacklog"], bridge.BRIDGE_LISTEN_BACKLOG,
                             "C3：listenBacklog 应为生效值（证据锚）")
            self.assertEqual(counters["workerCapacity"], bridge.BRIDGE_MAX_WORKERS,
                             "C3：workerCapacity 应为生效值")
            self.assertEqual(counters["rejected"], 0, "C3：正常请求窗口 rejected 应为 0")
            second = self._get_healthz(port)
            c2 = second["bridgeCounters"]
            # I7：计数器真实工作——两次独立连接之间 accepted 严格递增
            self.assertGreaterEqual(c2["accepted"], counters["accepted"] + 1,
                                    "C3：请求间 accepted 应严格递增（计数器真实工作）")
        finally:
            server.shutdown()
            server.server_close()


# ---- C4：饱和压测（小 backlog 拒连 vs 128 零拒连） ---------------------------------


class TestC4Saturation(unittest.TestCase):
    """C4：双态区分力——同判据在 backlog=5 下能红（拒连），128 下全绿（零拒连）。"""

    def test_c4a_small_backlog_reproduces_connection_rejects(self) -> None:
        """RED 侧复现：backlog=5 饱和 ⇒ 存在「连接级即拒」（客户端失败分型 ≥1）。"""
        _resource_guard("C4a-before")
        case = _saturation_case(5)
        _resource_guard("C4a-after")
        self.assertEqual(case["alive_clients"], case["attempted"],
                         "I7：分型计数总和应等于尝试数（观测全覆盖）")
        self.assertGreaterEqual(
            case["failed"], 1,
            "C4 红侧：backlog=5 饱和应复现连接级拒连（b6_3c 形态）；实得 %s" % case["outcomes"])
        self.assertLess(
            case["outcomes"].get("ok", 0), case["attempted"],
            "C4 红侧：饱和窗口内不应全部连接成功（同判据双态区分力）")
        metrics = case["metrics"]
        self.assertIsInstance(metrics, dict, "C4：应有服务端计数快照")
        self.assertEqual(metrics["rejected"], 0,
                         "C4 诚实边界钉：内核拒连对服务端不可见（rejected 恒 0 于本形态）")
        self.assertGreaterEqual(metrics["queueDepthMax"], 1,
                                "I7：应用层排队窗口应被观测到（queueDepthMax ≥ 1）")

    def test_c4b_backlog_128_no_rejects_and_all_served(self) -> None:
        """GREEN 侧：backlog=128 饱和 ⇒ 零连接级失败、40/40 排队后全部 200。"""
        _resource_guard("C4b-before")
        case = _saturation_case(128)
        _resource_guard("C4b-after")
        self.assertEqual(case["alive_clients"], case["attempted"],
                         "I7：分型计数总和应等于尝试数")
        self.assertEqual(
            case["failed"], 0,
            "C4 绿侧：backlog=128 不得出现连接级失败；实得 %s" % case["outcomes"])
        self.assertEqual(
            case["outcomes"].get("ok"), case["attempted"],
            "C4 绿侧：全部连接应排队后获服务（不拒绝/不 5xx）；实得 %s" % case["outcomes"])
        metrics = case["metrics"]
        self.assertIsInstance(metrics, dict,
                              "C4 红断言（改前）：无 _BridgeServerMetrics 计数面")
        self.assertEqual(metrics["listenBacklog"], 128, "C4：生效 backlog 应为 128（证据锚）")
        self.assertEqual(metrics["rejected"], 0, "C4：服务端可见拒/失败为 0")
        self.assertGreaterEqual(metrics["accepted"], 2,
                                "C4：holder + 至少 1 条排队连接应被 accept 计数")
        self.assertEqual(metrics["queueDepth"], 0, "C4：压测结束后应用层队列应排空")


# ---- C5：队列语义回归钉（新旧同绿） ------------------------------------------------


class TestC5QueueSemantics(unittest.TestCase):
    def test_c5_worker_slot_exhaustion_queues_not_rejects(self) -> None:
        """C5（W10-2 语义延续）：worker 槽满 = 排队等待，不拒绝、不 5xx。"""
        old_workers = bridge.BRIDGE_MAX_WORKERS
        bridge.BRIDGE_MAX_WORKERS = 1
        _SlowHandler.entered.clear()
        _SlowHandler.release.clear()
        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), _SlowHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        r1: dict = {}
        r2: dict = {}
        try:
            def _req1() -> None:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                conn.request("GET", "/")
                resp = conn.getresponse()
                r1["status"] = resp.status
                resp.read()
                conn.close()

            t1 = threading.Thread(target=_req1, daemon=True)
            t1.start()
            self.assertTrue(_SlowHandler.entered.wait(5.0),
                            "I7：请求 1 未进入 handler——观测动作未发生")
            started2 = time.monotonic()

            def _req2() -> None:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                conn.request("GET", "/")
                resp = conn.getresponse()
                r2["status"] = resp.status
                resp.read()
                conn.close()

            t2 = threading.Thread(target=_req2, daemon=True)
            t2.start()
            time.sleep(0.6)
            self.assertTrue(t2.is_alive(), "C5：worker 槽满时请求 2 应排队等待（非拒绝）")
            self.assertNotIn("status", r2, "C5：排队窗口内不得已返回响应")
            _SlowHandler.release.set()
            t1.join(15)
            t2.join(15)
            self.assertEqual(r1.get("status"), 200, "C5：请求 1 应正常完成")
            self.assertEqual(r2.get("status"), 200, "C5：排队后请求 2 必须被服务（不拒绝/不 5xx）")
            self.assertGreaterEqual(time.monotonic() - started2, 0.6,
                                    "C5：请求 2 完成必须晚于排队窗口（确认其确实经历过等待）")
        finally:
            _SlowHandler.release.set()
            server.shutdown()
            server.server_close()
            bridge.BRIDGE_MAX_WORKERS = old_workers


if __name__ == "__main__":
    unittest.main(verbosity=2)
