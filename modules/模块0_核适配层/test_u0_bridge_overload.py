# -*- coding: utf-8 -*-
"""F21 R9-2β 通道 A 测试：桥过载修复（红先证两跑制的 GREEN 侧断言集）。

对应变更档：20261007_模块0_桥过载与实例可用性修复.md（F1~F5）。
红先证（两跑制）：本文件断言 = 修复后期望；对 presnap（改前快照）代码运行同一
断言集须 FAIL（RED 输出存 test_reports/f21/r9/fix/red_*.txt），对修复后代码 PASS。

覆盖（逐项对应修复）：
- F1  touch 自激洪水：双模块实例守卫（env owner pid）+ builtins hook 直投注册表
      + 单 worker 合并（不再每调用一线程）
- F2  touch 端点节流：每 unitId 1s 滑窗超限 → 202 + throttled 计数
- F3  请求日志分级：/healthz 与 /api/blackbox/* 请求行 DEBUG（不落 INFO）
- F4  治理消费出 SSE 读循环：源级断言 + 队列溢出丢弃计数 + FIFO 顺序
- F5  调试插桩摘除：u0_governance_consumer / u0_kernel_adapter 源级断言
- F3b 异步日志 writer：emit 不阻塞、最终落盘
"""

import inspect
import json
import logging
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

# 以包方式导入（保证 u0 包内相对导入正常）：注入 modules/ 到 sys.path（同 test_u0_blackbox 约定）
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_DIR)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from 模块0_核适配层 import u0_http_bridge as bridge  # noqa: E402

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))


def _post_json(url: str, payload: dict, timeout_s: float = 5.0):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:  # pragma: no cover - 4xx/5xx 形态登记
        return exc.code, {}


def _get_json(url: str, timeout_s: float = 5.0):
    with urllib.request.urlopen(url, timeout=timeout_s) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8") or "{}")


class _CaptureHandler(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []
        self._lock_external = threading.Lock()

    def emit(self, record):
        with self._lock_external:
            self.records.append(record)


class DualInstanceGuardTests(unittest.TestCase):
    """F1：`python -m` 双模块实例守卫——BRG 进程内 touch 不再自发 HTTP（自激洪水根因）。"""

    def setUp(self):
        self._prev_pid = bridge._BRIDGE_PID
        self._server = bridge.create_bridge_server(port=0)
        self._posts = []
        bridge._touch_unit_post_http = self._posts.append

    def tearDown(self):
        bridge._BRIDGE_PID = self._prev_pid
        self._server.server_close()

    def test_dual_instance_touch_no_http_but_registry_visible(self):
        # 模拟第二模块实例：模块级 _BRIDGE_PID 不可见（None），env owner pid 仍在。
        bridge._BRIDGE_PID = None
        bridge.touch_unit("U2")
        time.sleep(0.3)  # 留守卫误放行时子线程发作的窗口（RED 侧在此捕获）
        self.assertEqual(self._posts, [], "BRG 进程内双实例 touch 不得发 HTTP（自激洪水）")
        # 观测面不丢失：服务实例注册表收到直投写。
        with bridge._unit_last_seen_lock:
            self.assertIn("U2", bridge._unit_last_seen, "builtins hook 须直投服务实例注册表")

    def test_cross_process_merge_coalesces_burst(self):
        # 守卫放行形态（外部进程语义）：突发 20 次 → 合并窗内至多 1 次 POST。
        bridge._BRIDGE_PID = None
        os.environ.pop("EUREKA_BRIDGE_OWNER_PID", None)
        try:
            bridge._touch_post_last.clear()
            bridge.TOUCH_MERGE_INTERVAL_S = 5.0  # 长合并窗：20 次必须折叠为 1 次
            for _ in range(20):
                bridge.touch_unit("U3")
            time.sleep(1.0)
            self.assertLessEqual(len(self._posts), 1,
                                 "单 worker 合并：5s 窗内 20 次 touch 至多 1 次 POST")
        finally:
            bridge.TOUCH_MERGE_INTERVAL_S = 1.0
            os.environ["EUREKA_BRIDGE_OWNER_PID"] = str(os.getpid())


class TouchEndpointThrottleTests(unittest.TestCase):
    """F2：touch 端点节流——每 unitId 1s 滑窗超限 202 + 计数（洪水源服务端截断）。"""

    @classmethod
    def setUpClass(cls):
        cls.server = bridge.create_bridge_server(port=0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_touch_endpoint_throttles_excess(self):
        statuses = []
        for _ in range(12):  # 缺省 5/s：12 连发必有超限
            status, body = _post_json(f"http://127.0.0.1:{self.port}/api/blackbox/units/touch",
                                      {"unitId": "U1"})
            statuses.append((status, body.get("throttled")))
        throttled = [s for s, t in statuses if s == 202 and t is True]
        self.assertGreaterEqual(len(throttled), 1, "12 连发必有节流 202：got %s" % statuses)
        ok = [s for s, _ in statuses if s == 200]
        self.assertEqual(len(ok), 5, "缺省 5/s：前 5 次 200 放行（实测 %s）" % statuses)
        # 语义保留：units 快照仍含该单元（放行样本已登记）。
        _, snap = _get_json(f"http://127.0.0.1:{self.port}/api/blackbox/units")
        unit_ids = [u.get("unitId") for u in snap.get("data", {}).get("units", [])]
        self.assertIn("U1", unit_ids)


class RequestLogDowngradeTests(unittest.TestCase):
    """F3：观测面端点请求行降 DEBUG（INFO 不再落盘——460MB 日志的行级来源）。"""

    @classmethod
    def setUpClass(cls):
        cls.server = bridge.create_bridge_server(port=0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_healthz_request_line_not_info(self):
        capture = _CaptureHandler()
        lg = logging.getLogger("u0.bridge")
        prev_level = lg.level
        lg.setLevel(logging.DEBUG)  # 根 logger 缺省 WARNING 会先滤掉 DEBUG——测试显式放开
        lg.addHandler(capture)
        try:
            _get_json(f"http://127.0.0.1:{self.port}/healthz")
            time.sleep(0.2)
            info_lines = [r.getMessage() for r in capture.records
                          if r.levelno >= logging.INFO and "GET /healthz" in r.getMessage()]
            self.assertEqual(info_lines, [], "/healthz 请求行不得落 INFO")
            debug_lines = [r.getMessage() for r in capture.records
                           if r.levelno == logging.DEBUG and "GET /healthz" in r.getMessage()]
            self.assertTrue(debug_lines, "降级后应为 DEBUG（排障可开）")
        finally:
            lg.removeHandler(capture)
            lg.setLevel(prev_level)


class GovernanceOffLoopTests(unittest.TestCase):
    """F4：治理消费移出 SSE 读循环（R9-2α inv §H3 定谳的饿死面）。"""

    def test_stream_events_source_no_inline_feed(self):
        src = inspect.getsource(bridge._BridgeHandler._stream_events)
        # 匹配**调用**而非注释/文档提及：以行首缩进直接调用 feed_kernel_event( 即内联。
        import re as _re
        self.assertIsNone(
            _re.search(r"(?m)^\s*feed_kernel_event\(", src),
            "_stream_events 不得内联调用 feed_kernel_event（须 _dispatch_governance_event 投队列）",
        )
        self.assertIn("_dispatch_governance_event", src, "SSE 读循环改投治理队列")

    def test_governance_queue_overflow_drops_and_counts(self):
        processed = []
        released = threading.Event()

        def semi_blocker(event):
            # 首个事件阻塞消费线程（占住消费者 → 队列可填满）；解除后逐条记录。
            if not released.is_set() and event.get("seq") == 0:
                released.wait(timeout=5)
            processed.append(event.get("seq"))

        prev_fn = bridge.feed_kernel_event
        prev_q = bridge._governance_event_queue
        prev_size = bridge.GOVERNANCE_EVENT_QUEUE_SIZE
        bridge.feed_kernel_event = semi_blocker
        bridge._governance_event_queue = None  # 强制下轮重建（用小容量）
        bridge.GOVERNANCE_EVENT_QUEUE_SIZE = 3
        try:
            bridge._dispatch_governance_event({"seq": 0})
            time.sleep(0.3)  # 等消费者取走 seq=0 并在 semi_blocker 内阻塞（消费者被占住）
            for i in (1, 2, 3):  # 填满队列（容量 3）
                bridge._dispatch_governance_event({"seq": i})
            bridge._dispatch_governance_event({"seq": 99})   # Full → 丢
            bridge._dispatch_governance_event({"seq": 100})  # Full → 丢
            self.assertGreaterEqual(bridge._governance_event_dropped, 1, "溢出须丢弃计数")
            self.assertEqual(processed, [], "阻塞期间不得有事件完成处理（seq=0 在 semi_blocker 内在飞）")
            released.set()
            deadline = time.time() + 3
            while time.time() < deadline and len(processed) < 4:
                time.sleep(0.05)
            self.assertEqual(processed, [0, 1, 2, 3], "解除阻塞后残余事件按 FIFO 顺序处理")
        finally:
            bridge.feed_kernel_event = prev_fn
            bridge._governance_event_queue = None
            bridge.GOVERNANCE_EVENT_QUEUE_SIZE = prev_size

    def test_governance_queue_preserves_order(self):
        processed = []
        prev_fn = bridge.feed_kernel_event
        prev_q = bridge._governance_event_queue
        bridge.feed_kernel_event = lambda e: processed.append(e.get("seq"))
        bridge._governance_event_queue = None
        try:
            for i in range(10):
                bridge._dispatch_governance_event({"seq": i})
            time.sleep(0.6)
            self.assertEqual(processed, list(range(10)), "单消费者 FIFO 顺序保持")
        finally:
            bridge.feed_kernel_event = prev_fn
            bridge._governance_event_queue = None


class DebugPointRemovalTests(unittest.TestCase):
    """F5：调试插桩摘除（每事件一线程 POST 7777/7778 的历史遗留）。"""

    def _read(self, name):
        with open(os.path.join(_MODULE_DIR, name), "r", encoding="utf-8") as fh:
            return fh.read()

    def test_no_debug_point_regions(self):
        for name in ("u0_governance_consumer.py", "u0_kernel_adapter.py"):
            src = self._read(name)
            self.assertNotIn("# #region debug-point", src, name + " region 标记须摘除")
            self.assertNotIn('"runId": "pre-fix"', src, name + " 不得残留 pre-fix 插桩载荷")
            # 7777/7778 只允许出现在注释（摘除说明）里——**代码行**零残留。
            for line in src.splitlines():
                if "127.0.0.1:7777" in line or "127.0.0.1:7778" in line:
                    self.assertTrue(
                        line.lstrip().startswith("#"),
                        "%s 存在非注释的插桩地址行: %r" % (name, line.strip()[:80]),
                    )


class AsyncLogWriterTests(unittest.TestCase):
    """F3b：异步日志 writer——emit 入队、后台线程落盘。"""

    def test_writes_eventually_without_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bridge_test.log")
            writer = bridge._AsyncLogWriter(path)
            writer._FLUSH_INTERVAL_S = 0.05
            try:
                for i in range(5):
                    writer.emit(logging.LogRecord("t", logging.INFO, __file__, 1, "line-%d", (), None))
                deadline = time.time() + 3
                lines = []
                while time.time() < deadline:
                    try:
                        with open(path, "r", encoding="utf-8") as fh:
                            lines = [ln for ln in fh.read().splitlines() if "line-" in ln]
                    except OSError:
                        pass
                    if len(lines) >= 5:
                        break
                    time.sleep(0.1)
                self.assertGreaterEqual(len(lines), 5, "5 条 emit 最终须落盘（实测 %d）" % len(lines))
            finally:
                try:
                    writer._fh.close()  # Windows：writer 持句柄，须关闭后 TemporaryDirectory 才能清理
                except OSError:
                    pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
