# -*- coding: utf-8 -*-
"""R15 W1-E6：原生 `session.terminal` 送达 + canonical `session.status` + 去静默降级。

写面：仅本测试文件 + `test_reports/r15/w1/e6/**`；不写产品/public；不起 dev。
装置：纯进程内 canonicalizer 直调 + 本地 ephemeral fake 核（随机端口）+ 进程内桥
（随机端口）；不绑定 8770/4096/23336，不重启共享核/桥，不 kill。

契约（委派 §三/§四）：
  A 送达：原生 durable `session.terminal` → canonical `session.status`
    `{sessionID, runId:"rs<run_start_seq>"|null, state:"terminal", status:"idle",
      terminal:{reason,confirmedAt,eventId,seq,terminal_event_id}}`；不依赖 compat
    envelope 的 `appended_at_ms`。
  B 去静默降级：terminal 标记但 envelope 不完整 → `bridge.terminal_projection_unavailable`
    （fail-closed，无 `status`，不可清 busy），不得回退普通 `{sessionID,status:"idle"}`。
  C legacy edge：旧 `session.idle`（terminal-bearing）仅作 legacy 视图；canonical 唯一真相；
    非终态帧不得重复。
  D exactly-once：同 `(sessionId, runId)` 只发一次 canonical；重复只出 diagnostic；
    `run_start_seq=None` → `runId=null` 仍送达。
  F 无副作用：非终态事件流不变；counters add-only。

红先证（两跑制 / 手法 7 消融）：
  `--red-before`：真实核 compat 形状（只有 `terminal_seq`、无 `confirmed_at`/`seq`/
  `appended_at_ms`）经适配层映射；修复前会静默降级为普通 idle、且不存在原生通道
  （canonical 0 帧）。修复后同一输入出诊断帧、原生行出 canonical。
"""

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
_SID = "ses_r15_e6"
_WATCHDOG: Optional[threading.Timer] = None
_OBSERVED: dict = {
    "native_frames": 0,
    "canonical_frames": 0,
    "legacy_frames": 0,
    "adapter_diagnostics": 0,
    "adapter_plain_idle_for_terminal": 0,
    "canonical_by_terminal_id": {},
    "observations": [],
}

_APPENDED_MS = 1760000002500
_CONFIRMED_AT = "2026-11-18T00:00:02.500Z"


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


# ---- 真实核形状（模块i http_api._opencode_event_payload / store 行） --------------

def _native_row(seq: int = 9, sid: str = _SID, event_id: Optional[str] = None,
                appended_ms: Optional[int] = _APPENDED_MS,
                reason: str = "completed") -> dict:
    """核 `/api/event` 原生 durable 行（顶层含 event_id/aggregate_id/seq/appended_at_ms）。"""
    event_id = event_id or f"evt_e6_term_{seq:04d}"
    row = {
        "event_id": event_id,
        "aggregate_id": sid,
        "seq": seq,
        "type": "session.terminal",
        "durable": True,
        "fencing_token": 7,
        "schema_version": 1,
        "data": {
            "session_id": sid,
            "reason": reason,
            "terminal_seq": seq,
            "fencing_token": 7,
            "interrupt_id": None,
            "final_message_id": None,
            "failed_shard_id": None,
            "error_code": None,
            "error_details": None,
        },
    }
    if appended_ms is not None:
        row["appended_at_ms"] = appended_ms
    return row


def _compat_from_native(row: dict) -> dict:
    """复刻模块i compat 投影：`{id,type:"session.idle",properties=row.data+sessionID}`。

    只保留 envelope `id`；**丢弃**顶层 `seq/appended_at_ms/durable`——即 E5b 实证形状。
    """
    data = dict(row.get("data") or {})
    data.setdefault("sessionID", row.get("aggregate_id"))
    return {"id": row.get("event_id"), "type": "session.idle", "data": data}


def _map(event: dict) -> list:
    out = kernel._map_v1_event(kernel._normalize_event(event))
    _observe_adapter(event, out)
    return out


def _observe_adapter(event: dict, out: list) -> None:
    terminal_marked = (
        event.get("type") == "session.terminal"
        or kernel._terminal_compat_is_payload(event.get("data") or {}))
    if not terminal_marked:
        return
    unavailable_type = getattr(kernel, "TERMINAL_PROJECTION_UNAVAILABLE_TYPE",
                               "bridge.terminal_projection_unavailable")
    for frame in out:
        ftype = frame.get("type")
        if ftype == unavailable_type:
            _OBSERVED["adapter_diagnostics"] += 1
        if ftype == "session.status" and (frame.get("data") or {}).get("status") == "idle":
            _OBSERVED["adapter_plain_idle_for_terminal"] += 1
    _OBSERVED["observations"].append({
        "in_type": event.get("type"),
        "out_types": [f.get("type") for f in out],
        "out_status": [(f.get("data") or {}).get("status") for f in out],
    })


def _canonicalizer() -> Any:
    cls = bridge._Bp3NativeTerminalCanonicalizer
    return cls()


def _is_canonical(frame: dict) -> bool:
    return (frame.get("type") == "session.status"
            and frame.get("state") == "terminal"
            and frame.get("status") == "idle"
            and isinstance(frame.get("terminal"), dict))


def _is_legacy_edge(frame: dict) -> bool:
    return (frame.get("type") == "session.idle"
            and frame.get("source_type") == "session.terminal"
            and frame.get("legacy") is True)


def _observe_native(raw: dict, baseline_ms: Optional[int] = None) -> list:
    """原生行观测；修复前无原生通道 → 等价走旧 compat 路径（消融复现）。"""
    cls = getattr(bridge, "_Bp3NativeTerminalCanonicalizer", None)
    if cls is None:
        return kernel._map_v1_event(kernel._normalize_event(_compat_from_native(raw)))
    _OBSERVED["native_frames"] += 1
    frames = cls().observe(raw, baseline_ms=baseline_ms)
    for frame in frames:
        if _is_canonical(frame):
            _OBSERVED["canonical_frames"] += 1
            tid = (frame.get("terminal") or {}).get("terminal_event_id")
            _OBSERVED["canonical_by_terminal_id"][tid] = (
                _OBSERVED["canonical_by_terminal_id"].get(tid, 0) + 1)
        elif _is_legacy_edge(frame):
            _OBSERVED["legacy_frames"] += 1
    return frames


def _reset_all() -> None:
    bridge._bp4_run_start_seq_reset()
    kernel._terminal_compat_reset()
    kernel._set_run_scope_provider(bridge._bp4_run_start_seq_get)


# ---- 绿：canonicalizer / 适配层 ----------------------------------------------------

class NativeTerminalGreen(unittest.TestCase):
    def setUp(self) -> None:
        _reset_all()

    # ---- B：去静默降级 --------------------------------------------------------
    def test_green_incomplete_terminal_is_diagnostic_not_idle(self) -> None:
        out = _map(_compat_from_native(_native_row(seq=9)))
        self.assertEqual(1, len(out), [f.get("type") for f in out])
        frame = out[0]
        self.assertEqual(kernel.TERMINAL_PROJECTION_UNAVAILABLE_TYPE, frame.get("type"))
        self.assertTrue(frame.get("fail_closed"))
        self.assertIs(frame.get("confirmed"), False)
        self.assertIsInstance(frame.get("reason"), str)
        self.assertTrue(frame.get("reason"))
        # 不得携带可清 busy 的 status / terminal additive
        self.assertNotIn("status", frame)
        self.assertNotIn("status", frame.get("data") or {})
        self.assertNotIn("terminal", frame.get("data") or {})

    def test_green_terminal_diagnostic_bounded_dedupe(self) -> None:
        first = _map(_compat_from_native(_native_row(seq=9)))
        second = _map(_compat_from_native(_native_row(seq=9)))
        self.assertEqual(1, len(first))
        self.assertEqual([], second, "同一 terminal 事件诊断不得重复刷屏")

    def test_green_legacy_idle_without_terminal_payload_unchanged(self) -> None:
        out = _map({"id": "evt_legacy", "type": "session.idle",
                    "data": {"sessionID": _SID, "status": "idle"}})
        self.assertEqual(1, len(out))
        self.assertEqual("session.status", out[0].get("type"))
        self.assertEqual("idle", (out[0].get("data") or {}).get("status"))

    # ---- A：canonical 形状 ----------------------------------------------------
    def test_green_canonical_shape_with_run_id(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        frames = _observe_native(_native_row(seq=9))
        canon = [f for f in frames if _is_canonical(f)]
        self.assertEqual(1, len(canon), [f.get("type") for f in frames])
        frame = canon[0]
        self.assertEqual(_SID, frame.get("sessionID"))
        self.assertEqual("rs0", frame.get("runId"))
        self.assertEqual("terminal", frame.get("state"))
        self.assertEqual("idle", frame.get("status"))
        terminal = frame["terminal"]
        self.assertEqual("completed", terminal.get("reason"))
        self.assertEqual("evt_e6_term_0009", terminal.get("eventId"))
        self.assertEqual(9, terminal.get("seq"))
        self.assertEqual("evt_e6_term_0009", terminal.get("terminal_event_id"))
        self.assertEqual(_iso(_APPENDED_MS), terminal.get("confirmedAt"))
        # legacy edge 同事件追加（旧视图）
        legacy = [f for f in frames if _is_legacy_edge(f)]
        self.assertEqual(1, len(legacy), "legacy edge 缺失")
        self.assertEqual(9, legacy[0].get("seq"))

    def test_green_run_id_null_still_delivered(self) -> None:
        frames = _observe_native(_native_row(seq=9), baseline_ms=0)
        canon = [f for f in frames if _is_canonical(f)]
        self.assertEqual(1, len(canon), "runId 不可判定时仍须送达")
        self.assertIn("runId", canon[0])
        self.assertIsNone(canon[0]["runId"])

    def test_green_appended_at_missing_fail_closed(self) -> None:
        frames = _observe_native(_native_row(seq=9, appended_ms=None), baseline_ms=0)
        self.assertFalse([f for f in frames if _is_canonical(f)],
                         "缺 confirmed 来源不得构造 canonical")
        self.assertTrue([f for f in frames
                         if f.get("type") == bridge._BP3_PROJECTION_UNAVAILABLE_TYPE],
                        "缺字段必须显式 fail-closed 诊断")

    def test_green_reason_missing_fail_closed(self) -> None:
        row = _native_row(seq=9)
        row["data"].pop("reason", None)
        frames = _observe_native(row, baseline_ms=0)
        self.assertFalse([f for f in frames if _is_canonical(f)])
        self.assertTrue([f for f in frames
                         if f.get("type") == bridge._BP3_PROJECTION_UNAVAILABLE_TYPE])

    # ---- D：exactly-once / 去重 -----------------------------------------------
    def test_green_exactly_once_same_run(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        canon = _canonicalizer()
        first = canon.observe(_native_row(seq=9, event_id="evt_dup_a"))
        second = canon.observe(_native_row(seq=10, event_id="evt_dup_b"))
        self.assertEqual(1, len([f for f in first if _is_canonical(f)]))
        self.assertEqual([], [f for f in second if _is_canonical(f)],
                         "同 run 第二个 terminal 不得二次 canonical")
        diag = [f for f in second if f.get("type") == bridge._BP3_POST_TERMINAL_TYPE]
        self.assertEqual(1, len(diag))
        self.assertEqual("duplicate_terminal_not_projected", diag[0].get("action"))
        self.assertIs(diag[0].get("duplicate"), True)

    def test_green_duplicate_same_event_only_diagnostic(self) -> None:
        canon = _canonicalizer()
        first = canon.observe(_native_row(seq=9, event_id="evt_dup_same"), baseline_ms=0)
        second = canon.observe(_native_row(seq=9, event_id="evt_dup_same"), baseline_ms=0)
        self.assertEqual(1, len([f for f in first if _is_canonical(f)]))
        self.assertEqual([], [f for f in second if _is_canonical(f)])
        self.assertTrue([f for f in second
                         if f.get("type") == bridge._BP3_POST_TERMINAL_TYPE])

    def test_green_run_id_unknown_new_terminal_event_allowed(self) -> None:
        canon = _canonicalizer()
        first = canon.observe(_native_row(seq=5, event_id="evt_r5"), baseline_ms=0)
        second = canon.observe(_native_row(seq=8, event_id="evt_r8"), baseline_ms=0)
        self.assertEqual(1, len([f for f in first if _is_canonical(f)]))
        self.assertEqual(1, len([f for f in second if _is_canonical(f)]),
                         "run 不可判定时不同 terminal 事件视为可能的新 run")

    # ---- 历史回放抑制 / 非终态不重复 ------------------------------------------
    def test_green_historical_replay_suppressed(self) -> None:
        canon = _canonicalizer()
        frames = canon.observe(_native_row(seq=9), baseline_ms=_APPENDED_MS + 1)
        self.assertEqual([], frames, "订阅前的历史 terminal 不得产生 canonical（假 idle）")

    def test_green_non_terminal_native_row_ignored(self) -> None:
        canon = _canonicalizer()
        row = {"event_id": "evt_part", "aggregate_id": _SID, "seq": 3,
               "type": "part.text", "data": {"sessionID": _SID, "text": "x"}}
        self.assertEqual([], canon.observe(row))


# ---- 端到端：fake 核 + 进程内桥 ----------------------------------------------------

_FAKE_KERNEL_LOCK = threading.Lock()


class _FakeKernel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    audit: list = []
    live_events: list = []
    native_rows: list = []
    native_served = threading.Event()
    api_requests = 0
    api_second = threading.Event()

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _record(self) -> None:
        parsed = urlsplit(self.path)
        _FakeKernel.audit.append({"method": self.command, "path": parsed.path,
                                  "query": {k: v[0] for k, v in parse_qs(parsed.query).items() if v}})

    def _sse_open(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

    def do_GET(self) -> None:
        self._record()
        path = urlsplit(self.path).path
        if path == "/event":
            self._sse_open()
            for event in list(_FakeKernel.live_events):
                self.wfile.write(
                    ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
            # 确定性：等原生行已被服务再结束 compat 流（避免 canonical 入队竞态）。
            _FakeKernel.native_served.wait(timeout=3.0)
            # R15 W1-E10：单例泵异步消费原生行——留出有界窗口完成 ingest/广播，
            # 再关 compat 流（纯测试时序，不改变产品语义）。
            time.sleep(0.25)
            return
        if path == "/api/event":
            with _FAKE_KERNEL_LOCK:
                _FakeKernel.api_requests += 1
                if _FakeKernel.api_requests >= 2:
                    _FakeKernel.api_second.set()
            self._sse_open()
            # 桥全局流已切原生 /api/event：live_events 需以原生 durable 行形状
            # 与 native_rows 一并下发（旧实现仅经 compat /event 下发 live_events）。
            raw_live = []
            for index, event in enumerate(list(_FakeKernel.live_events)):
                props = dict(event.get("properties") or {})
                sid = props.get("sessionID") or event.get("sessionID") or _SID
                raw_live.append({
                    "event_id": event.get("id") or f"evt_live_{index}",
                    "aggregate_id": sid,
                    "seq": index + 1,
                    "type": event.get("type"),
                    "data": props,
                    "durable": True,
                    "appended_at_ms": _APPENDED_MS - 100 + index,
                })
            for row in raw_live + list(_FakeKernel.native_rows):
                frame = (f"id: {row['event_id']}\n"
                         f"event: {row['type']}\n"
                         f"data: {json.dumps(row, ensure_ascii=False)}\n\n")
                self.wfile.write(frame.encode("utf-8"))
            self.wfile.flush()
            _FakeKernel.native_served.set()
            # 等泵的第二条 /api/event 连接也到位后再留 ingest 窗口（事件驱动为主，
            # 固定 sleep 仅作微小调度余量，避免慢机偶发时序红）。
            _FakeKernel.api_second.wait(timeout=2.0)
            time.sleep(1.0)
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()


class NativeTerminalBridge(unittest.TestCase):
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
        cls.kernel_server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeKernel)
        cls.kernel_server.daemon_threads = True
        threading.Thread(target=cls.kernel_server.serve_forever, daemon=True).start()
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01
        kernel.MAX_RECONNECT_ATTEMPTS = 0
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "client", None):
            cls.client.close()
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

    def setUp(self) -> None:
        _reset_all()
        # R15 W1-E10：原生通道改为桥内单例泵——每个用例复位泵（cursor/cache/canonicalizer），
        # 保持本文件既有 16 用例的「每客户端独立观察」语义与断言强度不变。
        bridge._r15_reset_native_pump_for_tests(type(self).bridge_server)
        bridge._bp4_run_start_seq_record(_SID, 0)
        _FakeKernel.audit = []
        _FakeKernel.native_served.clear()
        with _FAKE_KERNEL_LOCK:
            _FakeKernel.api_requests = 0
        _FakeKernel.api_second.clear()
        _FakeKernel.live_events = [
            {"id": "evt_txt_1", "type": "part.text",
             "properties": {"sessionID": _SID, "text": "hello"}},
            {"id": "evt_status_1", "type": "session.status",
             "properties": {"sessionID": _SID, "status": "busy"}},
        ]
        _FakeKernel.native_rows = [_native_row(seq=9)]

    def tearDown(self) -> None:
        # 停止单例泵并等待本用例 fake 连接处理收尾，避免残留连接污染下一用例计数。
        try:
            pump = getattr(type(self).bridge_server, "_native_pump", None)
            if pump is not None:
                pump.stop()
        except Exception:
            pass
        time.sleep(0.35)

    @staticmethod
    def _frames(text: str) -> list:
        frames: list = []
        for block in text.split("\n\n"):
            data_lines = [line[5:].strip() for line in block.splitlines()
                          if line.startswith("data:")]
            if not data_lines:
                continue
            try:
                frames.append(json.loads("\n".join(data_lines)))
            except ValueError:
                continue
        return frames

    def test_green_bridge_emits_canonical_and_legacy_from_native(self) -> None:
        response = self.client.get(f"{self.bridge_url}/api/event", timeout=10.0)
        self.assertEqual(200, response.status_code, response.text[:300])
        frames = self._frames(response.text)
        canon = [f for f in frames if _is_canonical(f)]
        self.assertEqual(1, len(canon), [f.get("type") for f in frames])
        self.assertEqual("rs0", canon[0].get("runId"))
        legacy = [f for f in frames if _is_legacy_edge(f)]
        self.assertEqual(1, len(legacy), "legacy edge 缺失")
        # 器械自检：原生通道确实被订阅（fake 核收到 /api/event）
        self.assertTrue(any(item["path"] == "/api/event" for item in _FakeKernel.audit),
                        "原生通道未订阅（observation did not occur）")
        _OBSERVED["native_frames"] += len([f for f in frames if _is_canonical(f)])
        _OBSERVED["canonical_frames"] += len(canon)
        _OBSERVED["legacy_frames"] += len(legacy)
        _OBSERVED["canonical_by_terminal_id"][canon[0]["terminal"]["terminal_event_id"]] = len(canon)

    def test_green_no_duplicate_non_terminal_frames(self) -> None:
        response = self.client.get(f"{self.bridge_url}/api/event", timeout=10.0)
        frames = self._frames(response.text)
        texts = [f for f in frames if f.get("type") == "part.text"]
        statuses = [f for f in frames if f.get("type") == "session.status"
                    and f.get("state") != "terminal"]
        self.assertEqual(1, len(texts), "文本事件被原生通道重复投递")
        self.assertEqual(1, len(statuses), "busy 状态事件被原生通道重复投递")

    def test_green_duplicate_native_terminal_only_one_canonical(self) -> None:
        _FakeKernel.native_rows = [
            _native_row(seq=9, event_id="evt_e6_dup"),
            _native_row(seq=9, event_id="evt_e6_dup"),
        ]
        response = self.client.get(f"{self.bridge_url}/api/event", timeout=10.0)
        frames = self._frames(response.text)
        canon = [f for f in frames if _is_canonical(f)]
        self.assertEqual(1, len(canon), "重复原生 terminal 不得二次 canonical")
        diag = [f for f in frames if f.get("type") == bridge._BP3_POST_TERMINAL_TYPE]
        self.assertTrue(diag, "重复 terminal 应出 diagnostic")

    def test_green_bridge_counters_exposed(self) -> None:
        self.client.get(f"{self.bridge_url}/api/event", timeout=10.0)
        health = self.client.get(f"{self.bridge_url}/healthz", timeout=5.0)
        body = health.json()
        payload = body.get("data") if isinstance(body.get("data"), dict) else body
        counters = payload.get("bridgeCounters") or {}
        diag = {"counters": counters, "status": health.status_code}
        self.assertGreaterEqual(counters.get("terminalNativeFrames", 0), 1,
                                json.dumps(diag, ensure_ascii=False))
        self.assertGreaterEqual(counters.get("terminalCanonicalEmitted", 0), 1)
        self.assertGreaterEqual(counters.get("terminalLegacyEdgeEmitted", 0), 1)


# ---- 红先证（修复前语义） ----------------------------------------------------------

def red_before_checks() -> dict:
    _reset_all()
    results: list[dict] = []
    observations: list[dict] = []

    def _probe(label: str, fn) -> None:
        try:
            fn()
        except AssertionError as exc:
            results.append({"label": label, "raised_assertion_error": True, "detail": str(exc)})
        else:
            results.append({"label": label, "raised_assertion_error": False, "detail": ""})

    def no_silent_idle() -> None:
        out = _map(_compat_from_native(_native_row(seq=9)))
        observations.append({"case": "no_silent_idle",
                             "out_types": [f.get("type") for f in out],
                             "out_status": [(f.get("data") or {}).get("status") for f in out]})
        idle = [f for f in out if f.get("type") == "session.status"
                and (f.get("data") or {}).get("status") == "idle"]
        assert not idle, "缺陷：terminal 标记被静默降级为普通 idle（可清 busy）"
        assert any(f.get("type") == kernel.TERMINAL_PROJECTION_UNAVAILABLE_TYPE for f in out), \
            "缺陷：缺 fail-closed 诊断"

    def canonical_delivered() -> None:
        frames = _observe_native(_native_row(seq=9))
        observations.append({"case": "canonical_delivered",
                             "out_types": [f.get("type") for f in frames]})
        canon = [f for f in frames if _is_canonical(f)]
        assert len(canon) == 1, "缺陷：原生 terminal 未送达 canonical（0 帧）"

    _probe("red_no_silent_idle", no_silent_idle)
    _probe("red_canonical_delivered", canonical_delivered)
    return {
        "red_results": results,
        "red_non_tautological": all(r["raised_assertion_error"] for r in results),
        "observations": observations,
        "defect_refs": {
            "silent_downgrade": "u0_kernel_adapter.py::_map_v1_event session.idle terminal fallback "
                                "（修复前 :2749-2762）",
            "no_native_channel": "u0_http_bridge.py::_stream_events 仅消费 compat /event"
                                 "（修复前无原生 /api/event 订阅）",
            "compat_envelope_loss": "模块i session/http_api.py:155-168 丢弃 seq/appended_at_ms/durable",
        },
    }


# ---- 器械自检 ----------------------------------------------------------------------

def instrument_self_check() -> dict:
    double = {tid: n for tid, n in _OBSERVED["canonical_by_terminal_id"].items() if n > 1}
    per_instance = [None, None]
    cls = getattr(bridge, "_Bp3NativeTerminalCanonicalizer", None)
    if cls is not None:
        _reset_all()
        bridge._bp4_run_start_seq_record(_SID, 0)
        canon = cls()
        first = canon.observe(_native_row(seq=9, event_id="evt_selfcheck_once"), baseline_ms=0)
        second = canon.observe(_native_row(seq=9, event_id="evt_selfcheck_once"), baseline_ms=0)
        per_instance = [
            len([f for f in first if _is_canonical(f)]),
            len([f for f in second if _is_canonical(f)]),
        ]
    return {
        "native_frame_count": int(_OBSERVED["native_frames"]),
        "canonical_frame_count": int(_OBSERVED["canonical_frames"]),
        "legacy_frame_count": int(_OBSERVED["legacy_frames"]),
        "adapter_diagnostic_count": int(_OBSERVED["adapter_diagnostics"]),
        "adapter_plain_idle_for_terminal": int(_OBSERVED["adapter_plain_idle_for_terminal"]),
        "canonical_double_emit": double,
        "canonical_double_emit_count": sum(double.values()) - len(double) if double else 0,
        "canonical_per_instance": per_instance,
        "canonical_per_instance_double": bool(
            per_instance[0] is not None
            and (per_instance[0] > 1 or per_instance[1] > 0)),
        "observation_count": len(_OBSERVED["observations"]),
        "observation_occurred": (
            _OBSERVED["canonical_frames"] > 0
            or _OBSERVED["adapter_diagnostics"] > 0
            or _OBSERVED["adapter_plain_idle_for_terminal"] > 0
            or _OBSERVED["legacy_frames"] > 0
            or _OBSERVED["native_frames"] > 0),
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
    payload = {"observed": {k: v for k, v in _OBSERVED.items() if k != "observations"},
               "instrument_self_check": instrument_self_check()}
    with open(os.path.join(_OUT_DIR, "r15_native_terminal_assertions.json"), "w",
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

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativeTerminalGreen)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(NativeTerminalBridge))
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
