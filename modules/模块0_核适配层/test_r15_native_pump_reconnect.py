# -*- coding: utf-8 -*-
"""R15 W1-E10：原生 terminal 泵独立重连 + 持久 cursor（桥侧）。

写面：仅本测试文件 + `test_reports/r15/w1/e10/**`；不写产品/public；不起 dev。
装置：进程内 ephemeral fake 核 + 进程内桥（随机端口）；不绑定 8770/4096/23336，
不重启共享核/桥，不 kill 任何外部进程。

契约（委派 §一/§三）：
  A 独立重连：泵由桥守护循环驱动（不依赖下游客户端）；N 订阅者 → 上游建连不随 N 线性增长。
  B 持久 cursor：重连/断窗补偿使用**核真实支持**的单会话 `?after_seq=<lastSeen>`
    （核全局流无跨聚合游标：`http_api.py:640-656`），不发 `-1` 续读；旧行不进入
    canonicalizer（`terminalCursorSkipped`），`terminalHistoricalSuppressed` 不因重连回放增长。
  C canonical 不变：形状 / runId / exactly-once / legacy edge 与 E6 一致。
  D 断窗补偿：断连期间 terminal 在重连后续读**恰一次**（event_id 去重）。
  E 有界：cursor / cache / 订阅者 / 续读会话 / 退避上限。
  F 红先证（两跑制 / 消融）：
    ① 旧「无 cursor 连接」→ 断言 `after_seq` 缺失（RED）；
    ② 旧 per-client 泵 → N 连接（RED：断言 ==1 失败）；
    ③ 旧「重连新建 canonicalizer」→ 断窗 terminal 被基线抑制（RED：断言送达 ==1 失败）。
"""

import asyncio
import json
import os
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlsplit

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

_OUT_DIR = ""
_SID = "ses_r15_e10"
_WATCHDOG: Optional[threading.Timer] = None
_OBSERVED: dict = {
    "global_connect_count": 0,
    "backfill_requests": [],
    "subscribers_peak": 0,
    "canonical_emitted": 0,
    "cursor_skipped": 0,
    "cursor_modes": {},
    "last_event_ids": [],
    "observations": [],
}


def _heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(
                {"step": step, **(extra or {})}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _iso(ms: int) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ms / 1000.0)) + ".%03dZ" % (ms % 1000)


def _native_row(seq: int, sid: str = _SID, event_id: Optional[str] = None,
                appended_ms: Optional[int] = None, reason: str = "completed") -> dict:
    event_id = event_id or f"evt_e10_{sid}_{seq:05d}"
    row = {
        "event_id": event_id,
        "aggregate_id": sid,
        "seq": int(seq),
        "type": "session.terminal",
        "durable": True,
        "data": {
            "session_id": sid,
            "reason": reason,
            "terminal_seq": int(seq),
        },
    }
    if appended_ms is not None:
        row["appended_at_ms"] = int(appended_ms)
    return row


def _is_canonical(frame: dict) -> bool:
    return (frame.get("type") == "session.status"
            and frame.get("state") == "terminal"
            and frame.get("status") == "idle"
            and isinstance(frame.get("terminal"), dict))


def _is_legacy_edge(frame: dict) -> bool:
    return (frame.get("type") == "session.idle"
            and frame.get("source_type") == "session.terminal"
            and frame.get("legacy") is True)


# ---- fake 核：全局流永远全量（复刻核真值），单会话流按 after_seq 严格续读 --------------

class _PumpFakeKernel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    lock = threading.Lock()
    rows: list = []
    global_requests: list = []
    session_requests: list = []
    compat_requests: int = 0
    hold_global = threading.Event()
    stop = threading.Event()

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    @classmethod
    def reset(cls) -> None:
        with cls.lock:
            cls.rows = []
            cls.global_requests = []
            cls.session_requests = []
            cls.compat_requests = 0
        cls.stop.clear()
        cls.hold_global.set()

    @classmethod
    def set_rows(cls, rows: list) -> None:
        with cls.lock:
            cls.rows = list(rows)

    @classmethod
    def add_row(cls, row: dict) -> None:
        with cls.lock:
            cls.rows.append(dict(row))

    @classmethod
    def global_count(cls) -> int:
        with cls.lock:
            return len(cls.global_requests)

    @classmethod
    def session_after_seqs(cls) -> list:
        with cls.lock:
            return [int(item["after_seq"]) for item in cls.session_requests
                    if item.get("after_seq") is not None]

    @classmethod
    def global_last_event_ids(cls) -> list:
        with cls.lock:
            return [item.get("last_event_id") for item in cls.global_requests]

    def _sse_open(self, cursor_mode: str = "") -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        if cursor_mode:
            self.send_header("X-Eureka-Sse-Cursor-Mode", cursor_mode)
        self.end_headers()

    def _write_row(self, row: dict) -> None:
        frame = (f"id: {row['event_id']}\n"
                 f"event: {row['type']}\n"
                 f"data: {json.dumps(row, ensure_ascii=False)}\n\n")
        self.wfile.write(frame.encode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(parsed.query).items() if v}
        path = parsed.path
        if path == "/event":
            with _PumpFakeKernel.lock:
                _PumpFakeKernel.compat_requests += 1
            self._sse_open()
            self.wfile.write(b"event: server.connected\n"
                             b"data: {\"type\":\"server.connected\",\"properties\":{}}\n\n")
            self.wfile.flush()
            # 保持 compat 流存活（模拟真实核长连），直到测试收尾。
            _PumpFakeKernel.stop.wait(timeout=20.0)
            return
        if path == "/api/event":
            session_id = query.get("session_id")
            last_event_id = self.headers.get("Last-Event-ID")
            with _PumpFakeKernel.lock:
                if session_id:
                    _PumpFakeKernel.session_requests.append({
                        "session_id": session_id,
                        "after_seq": query.get("after_seq"),
                    })
                    rows = [r for r in _PumpFakeKernel.rows
                            if r.get("aggregate_id") == session_id
                            and int(r.get("seq", -1)) > int(query.get("after_seq", "-1"))]
                else:
                    _PumpFakeKernel.global_requests.append({
                        "query": dict(query),
                        "last_event_id": last_event_id,
                    })
                    rows = list(_PumpFakeKernel.rows)
            cursor_mode = "last-event-id" if last_event_id else "full"
            self._sse_open(cursor_mode=cursor_mode)
            for row in rows:
                self._write_row(row)
            self.wfile.flush()
            if session_id:
                return
            # 全局流：hold_global=True 时保持存活（模拟真实核长连）；False 直接 EOF 触发重连。
            if _PumpFakeKernel.hold_global.is_set():
                deadline = time.monotonic() + 20.0
                while (not _PumpFakeKernel.stop.is_set()
                       and time.monotonic() < deadline):
                    time.sleep(0.02)
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()


# ---- 有界 / cursor 直调单测 ---------------------------------------------------------

class NativePumpUnit(unittest.TestCase):
    def setUp(self) -> None:
        bridge._bp4_run_start_seq_reset()

    def _row_now(self, seq: int, sid: str) -> dict:
        return _native_row(seq, sid=sid, appended_ms=int(time.time() * 1000) + 10000)

    def test_green_cursor_registry_bounded(self) -> None:
        pump = bridge._NativeTerminalPump(metrics=None, max_sessions=8, max_cache=4)
        for index in range(20):
            pump._ingest(self._row_now(seq=index, sid=f"ses_bounded_{index}"))
        state = pump.debug_state()
        self.assertEqual(8, state["cursors"], state)
        self.assertEqual(4, state["cache"], state)
        self.assertGreaterEqual(state["backoffMaxS"], 1.0)
        self.assertGreaterEqual(state["maxAttempts"], 1)

    def test_green_cursor_skips_already_processed(self) -> None:
        class _Recorder:
            def __init__(self) -> None:
                self.skipped = 0

            def mark_terminal_cursor_skipped(self) -> None:
                self.skipped += 1

        recorder = _Recorder()
        pump = bridge._NativeTerminalPump(metrics=recorder)
        delivered: list = []
        pump._subs[1] = delivered.append
        pump._ingest(self._row_now(seq=5, sid=_SID))
        first = len([f for f in delivered if _is_canonical(f)])
        self.assertEqual(1, first, "首条 terminal 应送达")
        pump._ingest(self._row_now(seq=5, sid=_SID))   # 回放同 seq
        pump._ingest(self._row_now(seq=4, sid=_SID))   # 更旧 seq（cursor 过滤）
        second = len([f for f in delivered if _is_canonical(f)])
        self.assertEqual(1, second, "seq <= cursor 的回放不得二次 canonical")
        self.assertGreaterEqual(recorder.skipped, 2, "cursor 过滤观测必须发生")

    def test_green_gap_terminal_emitted_once_by_cursor(self) -> None:
        pump = bridge._NativeTerminalPump(metrics=None)
        delivered: list = []
        pump._subs[1] = delivered.append
        pump._ingest(self._row_now(seq=1, sid=_SID))
        # 断窗期间产生 seq=2；重连后全局回放同时包含 1/2。
        pump._ingest(self._row_now(seq=2, sid=_SID))
        pump._ingest(self._row_now(seq=2, sid=_SID))  # 重复回放
        canon = [f for f in delivered if _is_canonical(f)]
        self.assertEqual(2, len(canon), "断窗 terminal 必须补发且恰一次")
        terminal_ids = [(f.get("terminal") or {}).get("terminal_event_id") for f in canon]
        self.assertEqual(len(set(terminal_ids)), len(terminal_ids))

    def test_green_duplicate_event_id_across_reconnect_once(self) -> None:
        pump = bridge._NativeTerminalPump(metrics=None)
        delivered: list = []
        pump._subs[1] = delivered.append
        row = self._row_now(seq=7, sid=_SID)
        row["event_id"] = "evt_e10_same"
        pump._ingest(row)
        # 模拟重连：cursor 清空也不得二次（canonicalizer 持久 event_id 去重）。
        with pump._lock:
            pump._cursors.clear()
        pump._ingest(dict(row))
        canon = [f for f in delivered if _is_canonical(f)]
        self.assertEqual(1, len(canon), "同 event_id 跨重连恰一次")


# ---- 端到端：单例泵 + fake 核 + 进程内桥 --------------------------------------------

class NativePumpBridge(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old = {
            "KERNEL_BASE_URL": kernel.KERNEL_BASE_URL,
            "KERNEL_TRANSPORT": kernel.KERNEL_TRANSPORT,
            "RECONNECT_BASE_DELAY": kernel.RECONNECT_BASE_DELAY,
            "MAX_RECONNECT_ATTEMPTS": kernel.MAX_RECONNECT_ATTEMPTS,
        }
        cls._env = {
            "EUREKA_NATIVE_PUMP_BACKOFF_BASE_S": os.environ.get("EUREKA_NATIVE_PUMP_BACKOFF_BASE_S"),
            "EUREKA_NATIVE_PUMP_MAX_ATTEMPTS": os.environ.get("EUREKA_NATIVE_PUMP_MAX_ATTEMPTS"),
            "EUREKA_NATIVE_PUMP_BACKFILL_TIMEOUT_S":
                os.environ.get("EUREKA_NATIVE_PUMP_BACKFILL_TIMEOUT_S"),
            "EUREKA_NATIVE_PUMP_MIN_HEALTHY_S":
                os.environ.get("EUREKA_NATIVE_PUMP_MIN_HEALTHY_S"),
        }
        os.environ["EUREKA_NATIVE_PUMP_BACKOFF_BASE_S"] = "0.02"
        os.environ["EUREKA_NATIVE_PUMP_MAX_ATTEMPTS"] = "6"
        os.environ["EUREKA_NATIVE_PUMP_MIN_HEALTHY_S"] = "0.05"
        os.environ["EUREKA_NATIVE_PUMP_BACKFILL_TIMEOUT_S"] = "2.0"
        # 本用例需要 N=20 并发下游订阅者（结构断言）：SSE 客户端 token 池缺省 8，
        # 仅本测试临时放宽（不改生产默认；tearDownClass 还原）。
        cls._old_sse_client_max = bridge.BRIDGE_SSE_CLIENT_MAX
        bridge.BRIDGE_SSE_CLIENT_MAX = max(32, int(cls._old_sse_client_max))
        cls.kernel_server = ThreadingHTTPServer(("127.0.0.1", 0), _PumpFakeKernel)
        cls.kernel_server.daemon_threads = True
        threading.Thread(target=cls.kernel_server.serve_forever, daemon=True).start()
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01
        kernel.MAX_RECONNECT_ATTEMPTS = 0
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        _PumpFakeKernel.stop.set()
        _PumpFakeKernel.hold_global.set()
        if cls.bridge_server:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if cls.kernel_server:
            cls.kernel_server.shutdown()
            cls.kernel_server.server_close()
        kernel.KERNEL_BASE_URL = cls._old["KERNEL_BASE_URL"]
        kernel.KERNEL_TRANSPORT = cls._old["KERNEL_TRANSPORT"]
        kernel.RECONNECT_BASE_DELAY = cls._old["RECONNECT_BASE_DELAY"]
        kernel.MAX_RECONNECT_ATTEMPTS = cls._old["MAX_RECONNECT_ATTEMPTS"]
        bridge.BRIDGE_SSE_CLIENT_MAX = cls._old_sse_client_max
        for key, value in cls._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def setUp(self) -> None:
        bridge._bp4_run_start_seq_reset()
        bridge._bp4_run_start_seq_record(_SID, 0)
        _PumpFakeKernel.reset()
        bridge._r15_reset_native_pump_for_tests(type(self).bridge_server)

    def _pump(self) -> Any:
        return type(self).bridge_server._native_pump

    def _wait(self, predicate, timeout_s: float = 8.0, label: str = "") -> bool:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if predicate():
                return True
            time.sleep(0.02)
        self.fail("等待超时: %s" % label)

    def _counters(self) -> dict:
        with httpx.Client(trust_env=False, timeout=5.0) as client:
            response = client.get(f"{self.bridge_url}/healthz")
        body = response.json()
        payload = body.get("data") if isinstance(body.get("data"), dict) else body
        return payload.get("bridgeCounters") or {}

    @staticmethod
    def _delta(before: dict, after: dict, key: str) -> int:
        return int(after.get(key, 0)) - int(before.get(key, 0))

    # ---- A：N 订阅者 → 上游建连常数 -----------------------------------------
    def test_green_n_subscribers_single_upstream(self) -> None:
        """结构性断言：泵的**订阅者数**与上游建连数解耦（1 条上游服务 N 订阅者）。"""
        _PumpFakeKernel.hold_global.set()  # 上游保持存活
        pump = self._pump()
        tokens: list = []
        counts: list = []
        for n in (1, 5, 20):
            while len(tokens) < n:
                tokens.append(pump.subscribe(lambda frame: None))
            self._wait(lambda: _PumpFakeKernel.global_count() >= 1,
                       timeout_s=8.0, label="first global connect")
            self._wait(lambda: pump.debug_state()["subscribers"] == n,
                       timeout_s=8.0, label="subscribers=%d" % n)
            time.sleep(0.15)  # 若存在 per-subscriber 泵，此处会暴露额外上游连接
            counts.append(_PumpFakeKernel.global_count())
            self.assertEqual(n, pump.debug_state()["subscribers"], counts)
        self.assertEqual(1, counts[0], "N=1 应只有 1 条上游连接: %s" % counts)
        self.assertEqual(1, counts[1], "N=5 上游建连不得随订阅者增长（实际 %s）" % counts)
        self.assertEqual(1, counts[2],
                         "N=20 上游建连不得随订阅者增长（实际 %s）" % counts)
        for token in tokens:
            pump.unsubscribe(token)
        _OBSERVED["global_connect_count"] += counts[-1]
        _OBSERVED["subscribers_peak"] = max(_OBSERVED["subscribers_peak"], 20)
        _OBSERVED["observations"].append({"case": "n_subscribers", "counts": counts})

    # ---- B/D：重连续读 cursor + 断窗补发恰一次 -------------------------------
    def test_green_reconnect_cursor_and_gap_once(self) -> None:
        _PumpFakeKernel.hold_global.clear()  # 每次连接后 EOF → 触发重连
        # run 不可判定 + 历史 appended：首轮回放走「历史抑制」；重连必须走 cursor 过滤
        # （terminalHistoricalSuppressed 不得因重连再增长）。
        bridge._bp4_run_start_seq_reset()
        row1 = _native_row(1, appended_ms=1760000000000)
        _PumpFakeKernel.set_rows([row1])
        pump = self._pump()
        pump.ensure_started()
        self._wait(lambda: pump._cursor_get(_SID) >= 1, timeout_s=8.0, label="cursor>=1")
        first_pass = self._counters()
        historical_first = int(first_pass.get("terminalHistoricalSuppressed", 0))
        self.assertGreaterEqual(historical_first, 1, "首轮回放历史抑制未发生: %s" % first_pass)
        # E9：重连必须携带 Last-Event-ID（核全局 native 流真实游标），而非全量 -1。
        self._wait(lambda: row1["event_id"] in
                   [x for x in _PumpFakeKernel.global_last_event_ids() if x],
                   timeout_s=8.0, label="reconnect Last-Event-ID")
        modes = first_pass.get("terminalPumpCursorModes") or {}
        self.assertGreaterEqual(int(modes.get("full", 0)), 1, modes)
        self._wait(lambda: int(((self._counters().get("terminalPumpCursorModes") or {})
                                .get("last-event-id", 0))) >= 1,
                   timeout_s=8.0, label="cursor mode last-event-id")
        counters_before_gap = self._counters()
        modes_before = counters_before_gap.get("terminalPumpCursorModes") or {}
        self.assertGreaterEqual(int(modes_before.get("last-event-id", 0)), 1, modes_before)
        # 断窗期间产生新 terminal（seq=2，appended=now → 非历史）。
        _PumpFakeKernel.add_row(_native_row(2, appended_ms=int(time.time() * 1000)))
        self._wait(lambda: pump._cursor_get(_SID) >= 2, timeout_s=8.0, label="cursor>=2")
        self._wait(lambda: len(_PumpFakeKernel.session_after_seqs()) >= 1,
                   timeout_s=8.0, label="backfill request")
        after_seqs = _PumpFakeKernel.session_after_seqs()
        self.assertTrue(all(seq >= 0 for seq in after_seqs),
                        "断窗续读不得使用 -1 全量: %s" % after_seqs)
        self.assertIn(1, after_seqs, "续读必须携带 lastSeen cursor: %s" % after_seqs)
        counters = self._counters()
        self.assertGreaterEqual(self._delta(first_pass, counters, "terminalPumpConnects"), 1)
        self.assertGreaterEqual(self._delta(first_pass, counters, "terminalPumpBackfills"), 1)
        self.assertGreaterEqual(self._delta(first_pass, counters, "terminalCursorSkipped"), 1,
                                "重连回放必须被 cursor 过滤（不得重复处理）: %s" % counters)
        self.assertEqual(0, self._delta(first_pass, counters, "terminalHistoricalSuppressed"),
                         "重连不得再产生历史回放抑制（cursor 先行）: %s" % counters)
        self.assertEqual(1, self._delta(first_pass, counters, "terminalCanonicalEmitted"),
                         "断窗 terminal 必须补发恰一次: %s" % counters)
        _OBSERVED["backfill_requests"].extend(after_seqs)
        _OBSERVED["cursor_skipped"] += self._delta(first_pass, counters, "terminalCursorSkipped")
        _OBSERVED["canonical_emitted"] += self._delta(
            first_pass, counters, "terminalCanonicalEmitted")
        modes_seen = counters.get("terminalPumpCursorModes") or {}
        for key, value in modes_seen.items():
            _OBSERVED["cursor_modes"][key] = int(value)
        _OBSERVED["last_event_ids"] = [
            item for item in _PumpFakeKernel.global_last_event_ids() if item][-3:]
        _OBSERVED["observations"].append({
            "case": "reconnect_cursor", "after_seqs": after_seqs, "counters": counters})

    def test_green_backoff_hard_cap_observed(self) -> None:
        """E 有界：连续短命连接不得无限热重连——超硬上限必须记 gaveUp（进冷却）。"""
        _PumpFakeKernel.hold_global.clear()
        _PumpFakeKernel.set_rows([])  # 无帧 + 立即 EOF = 短命连接
        pump = self._pump()
        before = self._counters()
        pump.ensure_started()
        self._wait(lambda: _PumpFakeKernel.global_count() >= 7, timeout_s=10.0,
                   label="reconnect attempts")
        self._wait(lambda: self._delta(before, self._counters(),
                                       "terminalPumpGaveUp") >= 1,
                   timeout_s=5.0, label="backoff hard cap")
        counters = self._counters()
        self.assertGreaterEqual(self._delta(before, counters, "terminalPumpReconnects"),
                                1, counters)

    def test_green_duplicate_replay_not_reemitted(self) -> None:
        _PumpFakeKernel.hold_global.clear()
        _PumpFakeKernel.set_rows([
            _native_row(1, event_id="evt_e10_dup", appended_ms=int(time.time() * 1000)),
            _native_row(1, event_id="evt_e10_dup", appended_ms=int(time.time() * 1000)),
        ])
        pump = self._pump()
        before = self._counters()
        pump.ensure_started()
        self._wait(lambda: _PumpFakeKernel.global_count() >= 3, timeout_s=8.0,
                   label="multiple reconnects")
        counters = self._counters()
        emitted = self._delta(before, counters, "terminalCanonicalEmitted")
        self.assertEqual(1, emitted, counters)
        self.assertGreaterEqual(self._delta(before, counters, "terminalCursorSkipped"), 1)
        _OBSERVED["canonical_emitted"] += emitted

    def test_green_pump_state_bounded(self) -> None:
        pump = self._pump()
        state = pump.debug_state()
        self.assertLessEqual(state["cursors"], state["maxSessions"])
        self.assertLessEqual(state["cache"], state["maxCache"])
        self.assertLessEqual(state["subscribers"], state["maxSubscribers"])
        self.assertTrue(state["backoffMaxS"] < float("inf"))


# ---- 红先证（旧语义消融） -----------------------------------------------------------

def _run_old_per_client_connects(n: int) -> int:
    """旧语义：每个订阅者各建一条无 cursor 的 `/api/event`（N 连接）。"""
    errors: list = []

    def _one() -> None:
        async def _run() -> None:
            handle = await kernel.connect_native_event_stream()
            try:
                async for _raw in handle.aiter_raw():
                    pass
            finally:
                await handle.aclose()
        try:
            asyncio.run(_run())
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=_one) for _ in range(n)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10.0)
    return len(errors)


def red_before_checks() -> dict:
    _PumpFakeKernel.reset()
    _PumpFakeKernel.hold_global.clear()
    _PumpFakeKernel.set_rows([_native_row(1, appended_ms=1760000000000)])
    results: list[dict] = []
    observations: list[dict] = []
    # 红先证独立进程：自起 ephemeral fake 核（不依赖 NativePumpBridge 的 class server）。
    red_kernel = ThreadingHTTPServer(("127.0.0.1", 0), _PumpFakeKernel)
    red_kernel.daemon_threads = True
    threading.Thread(target=red_kernel.serve_forever, daemon=True).start()
    _old_base = kernel.KERNEL_BASE_URL
    _old_transport = kernel.KERNEL_TRANSPORT
    kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{red_kernel.server_address[1]}"
    kernel.KERNEL_TRANSPORT = None
    try:
        return _red_before_checks_inner(results, observations)
    finally:
        _PumpFakeKernel.stop.set()
        _PumpFakeKernel.hold_global.set()
        red_kernel.shutdown()
        red_kernel.server_close()
        kernel.KERNEL_BASE_URL = _old_base
        kernel.KERNEL_TRANSPORT = _old_transport


def _red_before_checks_inner(results: list, observations: list) -> dict:

    def _probe(label: str, fn) -> None:
        try:
            fn()
        except AssertionError as exc:
            results.append({"label": label, "raised_assertion_error": True, "detail": str(exc)})
        else:
            results.append({"label": label, "raised_assertion_error": False, "detail": ""})

    def old_no_cursor() -> None:
        async def _run() -> None:
            handle = await kernel.connect_native_event_stream()
            await handle.aclose()
        asyncio.run(_run())
        queries = [item["query"] for item in _PumpFakeKernel.global_requests]
        observations.append({"case": "old_no_cursor", "queries": queries})
        _OBSERVED["global_connect_count"] += max(1, len(queries))
        _OBSERVED["observations"].append({"case": "red_old_no_cursor"})
        assert queries and all("after_seq" in q for q in queries), \
            "缺陷：旧连接未携带 after_seq（无法续读，只能 -1 全量）"

    def old_per_client_storm() -> None:
        base = _PumpFakeKernel.global_count()
        errors = _run_old_per_client_connects(20)
        total = _PumpFakeKernel.global_count() - base
        observations.append({"case": "old_per_client_storm",
                             "connections": total, "errors": errors})
        _OBSERVED["global_connect_count"] += max(0, total)
        _OBSERVED["observations"].append({"case": "red_old_per_client_storm",
                                          "connections": total})
        assert total == 1, "缺陷：旧 per-client 泵上游建连随订阅者线性增长（%d 条）" % total

    def old_gap_replay_dropped() -> None:
        # 旧语义：重连新建 canonicalizer（baseline=重连时刻），断窗 terminal
        # （appended 早于 baseline，run 不可判定）被作为历史丢弃。
        bridge._bp4_run_start_seq_reset()
        appended = 1760000000000
        _PumpFakeKernel.set_rows([_native_row(2, appended_ms=appended)])
        canon = bridge._Bp3NativeTerminalCanonicalizer(metrics=None,
                                                       baseline_ms=appended + 5000)
        frames = canon.observe(_native_row(2, appended_ms=appended))
        observations.append({"case": "old_gap_replay",
                             "frames": [f.get("type") for f in frames]})
        assert len([f for f in frames if _is_canonical(f)]) == 1, \
            "缺陷：旧重连基线把断窗 terminal 当历史丢弃（0 帧）"

    _probe("red_old_no_cursor", old_no_cursor)
    _probe("red_old_per_client_storm", old_per_client_storm)
    _probe("red_old_gap_replay_dropped", old_gap_replay_dropped)
    return {
        "red_results": results,
        "red_non_tautological": all(r["raised_assertion_error"] for r in results),
        "observations": observations,
        "defect_refs": {
            "no_cursor": "u0_kernel_adapter.connect_native_event_stream（修复前无 after_seq 参数）",
            "per_client_pump": "u0_http_bridge._stream_events（修复前每客户端 create_task 泵）",
            "fresh_baseline": "u0_http_bridge._Bp3NativeTerminalCanonicalizer（每客户端新建）",
        },
    }


# ---- 器械自检 ----------------------------------------------------------------------

def instrument_self_check() -> dict:
    return {
        "global_connect_count": _OBSERVED["global_connect_count"],
        "backfill_after_seqs": _OBSERVED["backfill_requests"],
        "subscribers_peak": _OBSERVED["subscribers_peak"],
        "canonical_emitted_seen": _OBSERVED["canonical_emitted"],
        "cursor_skipped_seen": _OBSERVED["cursor_skipped"],
        "cursor_modes_seen": dict(_OBSERVED["cursor_modes"]),
        "last_event_ids_seen": list(_OBSERVED["last_event_ids"]),
        "observation_count": len(_OBSERVED["observations"]),
        "observation_occurred": (
            _OBSERVED["global_connect_count"] > 0
            or bool(_OBSERVED["backfill_requests"])
            or _OBSERVED["subscribers_peak"] > 0),
    }


def _parse_out_arg() -> None:
    global _OUT_DIR
    argv = sys.argv[1:]
    kept: list = []
    index = 0
    while index < len(argv):
        if argv[index] == "--out" and index + 1 < len(argv):
            _OUT_DIR = argv[index + 1]
            index += 2
            continue
        kept.append(argv[index])
        index += 1
    sys.argv = [sys.argv[0]] + kept


def setUpModule() -> None:
    global _WATCHDOG
    _parse_out_arg()
    _WATCHDOG = threading.Timer(110.0, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def tearDownModule() -> None:
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
    if not _OUT_DIR:
        return
    os.makedirs(_OUT_DIR, exist_ok=True)
    payload = {
        "observed": {k: v for k, v in _OBSERVED.items() if k != "observations"},
        "instrument_self_check": instrument_self_check(),
    }
    with open(os.path.join(_OUT_DIR, "r15_native_pump_assertions.json"), "w",
              encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="", help="证据输出目录")
    parser.add_argument("--red-before", action="store_true",
                        help="消融复现修复前语义（两跑制第一跑）")
    args, _unknown = parser.parse_known_args(argv)
    global _OUT_DIR
    _OUT_DIR = args.out or _OUT_DIR
    _heartbeat("start", {"mode": "red-before" if args.red_before else "green"})

    if args.red_before:
        red = red_before_checks()
        instrument = instrument_self_check()
        payload = {"mode": "red-before", **red, "instrument": instrument}
        if not instrument["observation_occurred"]:
            code = 4  # UNDECIDABLE：观测动作未发生，不得报红
        else:
            code = 0 if red["red_non_tautological"] else 1
        if _OUT_DIR:
            os.makedirs(_OUT_DIR, exist_ok=True)
            with open(os.path.join(_OUT_DIR, "red_before.json"), "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        _heartbeat("done", {"exit": code})
        return code

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativePumpUnit)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(NativePumpBridge))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    instrument = instrument_self_check()
    payload = {
        "mode": "green",
        "tests_run": result.testsRun,
        "failures": [str(t) for t, _ in result.failures],
        "errors": [str(t) for t, _ in result.errors],
        "green_ok": result.wasSuccessful(),
        "instrument": instrument,
    }
    if result.wasSuccessful() and not instrument["observation_occurred"]:
        code = 4
    else:
        code = 0 if result.wasSuccessful() else 1
    if _OUT_DIR:
        os.makedirs(_OUT_DIR, exist_ok=True)
        with open(os.path.join(_OUT_DIR, "green_summary.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    _heartbeat("done", {"exit": code})
    return code


if __name__ == "__main__":
    sys.exit(main())
