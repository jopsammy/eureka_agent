# -*- coding: utf-8 -*-
"""BP-3（F701-a W8）terminal 字段投影自测（契约级 + 红先证 + 器械自检）。

写面：仅本测试文件 + `test_reports/f701a/bp/bp3_20261116/**` 证据；不写产品/public。
装置：本地 ephemeral fake 核（随机端口）+ 进程内桥（随机端口）；不绑定 8770/4096，
      不重启共享桥/核，不 spawn dev。

覆盖（FC-BP-3 切片）：
  - **双输入路径**：① legacy/其他生产者原始 `session.terminal`；② TX-MAP 单一 compat 输出
    `session.idle` + `source_type="session.terminal"` + additive `terminal`（桥采用不双发）；
  - 兼容视图：`terminal` 对象字段逐项（event_id/terminal_event_id、seq/terminal_seq、reason、
    confirmed_at、fencing_token、interrupt_id/final_message_id/failed_shard_id、error_*、
    scope/cascade）；不再压成 idle 布尔；`confirmed_at` = 确认时刻（≠ accepted_at）；
  - 缺 V2 必需字段 -> fail-closed（不发 idle、不伪造 confirmed，发诊断帧）；
  - exactly-once：同会话只投影一次；terminal 之后的核事件不投影，报
    `bridge.post_terminal_event`（交 INT/TX 归因）；
  - 原生 envelope：`session.terminal` 原样保留；replay 中 terminal_seq != seq -> 502；
  - `/state`：confirmed 终止字段一致性（reason/event_id/seq/fencing/confirmed_at），
    非 confirmed 不得携带 confirmed_at（accepted≠confirmed）。

红先证：每个判据都有一条反事实断言（期望 AssertionError），证明判据非恒真。
器械自检：fake 核 audit 记录实际收到的请求（method/path），不镜像桥实现。
"""

import asyncio  # noqa: F401  （与桥/适配器同进程导入；保持环境一致）
import json
import os
import re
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
_REDGREEN: dict = {"green": [], "red": [], "red_results": []}
_WATCHDOG: Optional[threading.Timer] = None


def _iso(ts: int = 1760000000000) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ts / 1000.0)) + ".000Z"


def _empty_terminal(sid: str) -> dict:
    import hashlib
    digest = "sha256:" + hashlib.sha256(sid.encode("utf-8")).hexdigest()
    return {
        "schema_version": "1.0.0",
        "session_id": sid,
        "status": "none",
        "transaction_id": None,
        "terminal_id": None,
        "terminal_event_id": None,
        "reason": None,
        "cause": None,
        "error_code": None,
        "forced": None,
        "accepted_at": None,
        "terminal_at": None,
        "confirmed_at": None,
        "seq": None,
        "fencing_token": None,
        "scope": {
            "kind": "node",
            "digest": digest,
            "targets_total": 1,
            "confirmed": 0,
            "failed": 0,
            "missing": 0,
            "targets": [{"id": sid, "status": "pending"}],
        },
        "cascade": {"policy": "none", "ordering": "independent", "complete": False},
        "integrity": "unverified",
        "confirmed": False,
        "source": "kernel",
        "stale": False,
        "observed_at": _iso(),
    }


def _confirmed_terminal(sid: str) -> dict:
    terminal = _empty_terminal(sid)
    terminal.update({
        "status": "confirmed",
        "transaction_id": "txn_bp3_0001",
        "terminal_id": "term_bp3_0001",
        "terminal_event_id": "evt_term_0005",
        "reason": "interrupted",
        "cause": "user_cancel",
        "forced": True,
        "accepted_at": _iso(1760000000000),
        "terminal_at": _iso(1760000001000),
        "confirmed_at": _iso(1760000002400),
        "seq": 5,
        "fencing_token": 7,
        "scope": {
            "kind": "node",
            "digest": "sha256:" + "a" * 64,
            "targets_total": 1,
            "confirmed": 1,
            "failed": 0,
            "missing": 0,
            "targets": [{"id": sid, "status": "confirmed"}],
        },
        "cascade": {"policy": "none", "ordering": "independent", "complete": True},
        "integrity": "verified",
        "confirmed": True,
    })
    return terminal


def _state_view(sid: str, state: str, *, active: bool, terminal: Optional[dict] = None,
                terminal_confirmed: bool = False,
                unavailable_reason: Optional[str] = None) -> dict:
    terminal = terminal or _empty_terminal(sid)
    return {
        "schema_version": "1.0.0",
        "session_id": sid,
        "state_seq": 3,
        "state": state,
        "active": active,
        "active_executor": None,
        "last_event_seq": 7,
        "last_event_id": None,
        "terminal": terminal,
        "terminal_confirmed": terminal_confirmed,
        "accepted_at": terminal.get("accepted_at") if terminal_confirmed else None,
        "confirmed_at": terminal.get("confirmed_at") if terminal_confirmed else None,
        "fencing_token": 2,
        "lease_valid": active,
        "unavailable_reason": unavailable_reason,
        "source": "kernel",
        "stale": False,
        "observed_at": _iso(),
    }


def _terminal_event(sid: str = "ses_x", seq: int = 5,
                    accepted_ms: int = 1760000000000,
                    confirmed_ms: int = 1760000002400,
                    event_id: Optional[str] = None) -> dict:
    """核 V2 `session.terminal` envelope（字段齐；供 compat/原生两面）。"""
    event_id = event_id or f"evt_term_{seq:04d}"
    return {
        "event_id": event_id,
        "aggregate_id": sid,
        "seq": seq,
        "type": "session.terminal",
        "durable": True,
        "fencing_token": 7,
        "schema_version": 1,
        "appended_at_ms": confirmed_ms + 100,
        "causation_id": None,
        "correlation_id": None,
        "data": {
            "session_id": sid,
            "transaction_id": "txn_bp3_0001",
            "terminal_id": "term_bp3_0001",
            "idempotency_key": "idem_bp3_0001",
            "reason": "interrupted",
            "cause": "user_cancel",
            "error_code": None,
            "forced": True,
            "scope_kind": "node",
            "scope_digest": "sha256:" + "a" * 64,
            "cascade_policy": "none",
            "cascade_ordering": "independent",
            "accepted_at": _iso(accepted_ms),
            "terminal_at": _iso(accepted_ms + 1000),
            "committed_at": _iso(accepted_ms + 2000),
            "confirmed_at": _iso(confirmed_ms),
            "lease_id": "lease_bp3_0001",
            "executor_shard_id": None,
            "interrupt_id": "int_bp3_1",
            "final_message_id": "msg_bp3_9",
            "failed_shard_id": None,
            "error_details": None,
            "actor": "human",
            "state": "confirmed",
            "terminal_seq": seq,
            "cascade_complete": True,
            "payload": None,
        },
    }


def _part_event(seq: int, sid: str = "ses_x") -> dict:
    return {
        "event_id": f"evt_{seq}",
        "aggregate_id": sid,
        "seq": seq,
        "type": "part.text",
        "durable": True,
        "fencing_token": 7,
        "schema_version": 1,
        "appended_at_ms": 1760000000000 + seq,
        "data": {"sessionID": sid, "seq": seq, "text": f"t{seq}"},
    }


def _compat_idle_frame(sid: str = "ses_x", terminal: Optional[dict] = None) -> dict:
    """TX-MAP adapter 单一 compat 输出形状（`session.idle` + additive terminal）。"""
    terminal = dict(terminal or _confirmed_terminal(sid))
    event_id = terminal.get("terminal_event_id") or "evt_term_0005"
    seq = terminal.get("seq")
    return {
        "id": event_id,
        "event_id": event_id,
        "type": "session.idle",
        "source_type": "session.terminal",
        "sessionID": sid,
        "aggregate_id": sid,
        "seq": seq,
        "durable": True,
        "terminal_reason": terminal.get("reason"),
        "terminal_event_id": event_id,
        "confirmed_at": terminal.get("confirmed_at"),
        "data": {
            "sessionID": sid,
            "status": "idle",
            "seq": seq,
            "terminal_reason": terminal.get("reason"),
            "terminal_event_id": event_id,
            "confirmed_at": terminal.get("confirmed_at"),
            "terminal_confirmed": terminal.get("confirmed") is True,
            "terminal": terminal,
        },
        "terminal": terminal,
    }


# ---- fake 核（ephemeral；只按核契约供数据） ---------------------------------------

class _FakeKernel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    audit: list = []
    state_body: dict = {}
    state_status: int = 200
    live_events: list = []
    backlog_rows: list = []

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _record(self) -> None:
        parsed = urlsplit(self.path)
        _FakeKernel.audit.append({
            "method": self.command,
            "path": parsed.path,
            "query": {k: v[0] for k, v in parse_qs(parsed.query).items() if v},
        })

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _sse_open(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

    def do_GET(self) -> None:
        self._record()
        parsed = urlsplit(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items() if v}

        if path == "/event":
            self._sse_open()
            for event in list(_FakeKernel.live_events):
                self.wfile.write(
                    ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
            return

        if path == "/api/event":
            self._sse_open()
            sid = query.get("session_id") or ""
            after = int(query.get("after_seq") or -1)
            # 桥全局流已切原生 /api/event：live_events 与 backlog_rows 一并经原生
            # 通道下发（live_events 为原生 durable 行形状或兼容帧，桥侧统一归一）。
            rows = list(_FakeKernel.backlog_rows) + list(_FakeKernel.live_events)
            for row in rows:
                row_sid = row.get("aggregate_id")
                if sid and row_sid not in (sid, None):
                    continue
                if int(row.get("seq", -1)) <= after:
                    continue
                frame = (
                    f"id: {row.get('event_id') or row.get('id')}\n"
                    f"event: {row.get('type')}\n"
                    f"data: {json.dumps(row, ensure_ascii=False)}\n\n"
                )
                self.wfile.write(frame.encode("utf-8"))
            self.wfile.flush()
            return

        match = re.match(r"^/session/([^/]+)/state$", path)
        if match:
            self._send_json(_FakeKernel.state_status, _FakeKernel.state_body)
            return

        self._send_json(404, {"error": "fake kernel 404"})


# ---- 测试基类 ---------------------------------------------------------------------

class TestBridgeTerminalProjection(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    kernel_url = ""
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
        cls.kernel_url = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_BASE_URL = cls.kernel_url
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01
        # 本文件不测断流重连（BP-2 已测）；0 次重连避免 live 事件被重放两遍。
        kernel.MAX_RECONNECT_ATTEMPTS = 0
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        cls.bridge_server._native_pump = None  # 本套件只钉主全局流，隔离共享 terminal 泵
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
        _FakeKernel.state_body = {}
        _FakeKernel.state_status = 200
        _FakeKernel.live_events = []
        _FakeKernel.backlog_rows = []
        # TX-MAP 在 adapter 侧有模块级 post-terminal 登记（有界）；逐用例清空，
        # 避免跨用例状态污染（测试器械卫生，不改产品语义）。
        reset = getattr(kernel, "_terminal_compat_reset", None)
        if callable(reset):
            reset()
        # R15：run 级终止作用域依赖 BP-4 run 起点；逐用例清空（用例内显式登记同 run）。
        bp4_reset = getattr(bridge, "_bp4_run_start_seq_reset", None)
        if callable(bp4_reset):
            bp4_reset()

    # ---- 工具 -----------------------------------------------------------------

    def _green(self, label: str) -> None:
        _REDGREEN["green"].append(label)

    def _red(self, label: str, fn: Any) -> None:
        try:
            fn()
        except AssertionError:
            _REDGREEN["red"].append(label)
            _REDGREEN["red_results"].append(
                {"label": label, "raised_assertion_error": True})
            return
        _REDGREEN["red_results"].append(
            {"label": label, "raised_assertion_error": False})
        raise AssertionError(f"RED 反事实未触发（判据可能恒真）: {label}")

    def _global_sse(self) -> str:
        response = self.client.get(f"{self.bridge_url}/api/event", timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        return response.text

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

    def _terminal_frames(self, text: str) -> list:
        return [frame for frame in self._frames(text)
                if isinstance(frame, dict) and frame.get("type") == "session.idle"]

    # ---- 兼容视图：session.idle + terminal additive ---------------------------

    def test_green_adapter_compat_idle_carries_terminal_fields(self) -> None:
        # TX-MAP 单一 compat 输出：adapter 把原始 terminal 映射为一条 `session.idle`
        # （source_type/terminal additive）；桥必须采用并校验，不得再要求原始 terminal。
        _FakeKernel.live_events = [_terminal_event(seq=5)]
        text = self._global_sse()
        idle = self._terminal_frames(text)
        self.assertEqual(1, len(idle), text[:800])
        frame = idle[0]
        terminal = frame["terminal"]
        self.assertEqual("session.idle", frame["type"])
        self.assertEqual("session.terminal", frame["source_type"])
        self.assertEqual("ses_x", frame["sessionID"])
        self.assertEqual("idle", frame["data"]["status"])
        self.assertTrue(frame["data"]["terminal_confirmed"])
        self.assertEqual("evt_term_0005", terminal["event_id"])
        self.assertEqual("evt_term_0005", terminal["terminal_event_id"])
        self.assertEqual(5, terminal["seq"])
        self.assertEqual(5, terminal["terminal_seq"])
        self.assertEqual("interrupted", terminal["reason"])
        self.assertEqual("interrupted", terminal["terminal_reason"])
        self.assertEqual(_iso(1760000002400), terminal["confirmed_at"])
        self.assertEqual(7, terminal["fencing_token"])
        self.assertEqual("int_bp3_1", terminal["interrupt_id"])
        self.assertEqual("msg_bp3_9", terminal["final_message_id"])
        self.assertIn("failed_shard_id", terminal)
        self.assertIn("error_code", terminal)
        self.assertIn("error_details", terminal)
        self.assertEqual("confirmed", terminal["status"])
        self.assertTrue(terminal["confirmed"])
        self.assertEqual("verified", terminal["integrity"])
        self.assertEqual(1, terminal["scope"]["targets_total"])
        self.assertEqual("none", terminal["cascade"]["policy"])
        self.assertTrue("attribution_unavailable" in terminal)
        self.assertTrue("scope_unavailable" in terminal)
        # 单一输出：不得同时出现原始 session.terminal（否则双发/双收口）
        self.assertEqual(0, text.count('"type": "session.terminal"'),
                         "TX-MAP 单发契约：不得同时转发原始 session.terminal")
        self.assertEqual(1, text.count('"type": "session.idle"'))
        self.assertNotIn("bridge.terminal_projection_unavailable", text)
        self.assertGreaterEqual(
            sum(1 for item in _FakeKernel.audit if item["path"] == "/api/event"), 1)
        self._green("adapter_compat_idle_carries_terminal_fields")

    def test_green_confirmed_at_not_accepted_at(self) -> None:
        _FakeKernel.live_events = [
            _terminal_event(seq=5, accepted_ms=1760000000000,
                            confirmed_ms=1760000002400)]
        frame = self._terminal_frames(self._global_sse())[0]
        terminal = frame["terminal"]
        self.assertEqual(_iso(1760000002400), terminal["confirmed_at"])
        self.assertEqual(_iso(1760000000000), terminal["accepted_at"])
        self.assertNotEqual(terminal["confirmed_at"], terminal["accepted_at"])
        self.assertEqual("event.confirmed_at", terminal["confirmed_at_source"])
        self._green("confirmed_at_not_accepted_at")

    def test_green_missing_v2_fields_fail_closed(self) -> None:
        event = _terminal_event(seq=5)
        del event["data"]["transaction_id"]
        _FakeKernel.live_events = [event]
        text = self._global_sse()
        self.assertEqual([], self._terminal_frames(text), "缺字段不得投影成 idle")
        self.assertNotIn('"confirmed": true', text)
        diagnostics = [frame for frame in self._frames(text)
                       if frame.get("type") == "bridge.terminal_projection_unavailable"]
        self.assertEqual(1, len(diagnostics), text[:800])
        self.assertTrue(diagnostics[0]["fail_closed"])
        self.assertFalse(diagnostics[0]["confirmed"])
        self.assertIn("TX_UNAVAILABLE", diagnostics[0]["reason"])
        self._green("missing_v2_fields_fail_closed")

    def test_green_post_terminal_not_projected(self) -> None:
        # adapter 侧 post-terminal 门（TX-MAP）先抑制；桥采用 compat idle 后再无事件。
        # R15：显式声明同 run（run 起点 0，事件 seq 5/6 均属 rs0）。
        bridge._bp4_run_start_seq_record("ses_x", 0)
        _FakeKernel.live_events = [
            _terminal_event(seq=5),
            _part_event(6),
        ]
        text = self._global_sse()
        self.assertEqual(1, len(self._terminal_frames(text)))
        self.assertNotIn('"type": "part.text"', text, "terminal 之后的核事件不得投影")
        self.assertEqual(0, text.count('"type": "session.terminal"'))
        self._green("post_terminal_not_projected")

    def test_green_duplicate_terminal_exactly_once(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）
        _FakeKernel.live_events = [
            _terminal_event(seq=5, event_id="evt_term_0005"),
            _terminal_event(seq=6, event_id="evt_term_0006"),
        ]
        text = self._global_sse()
        self.assertEqual(1, len(self._terminal_frames(text)), "重复 terminal 不得二次收口")
        self.assertEqual(0, text.count('"type": "session.terminal"'))
        self.assertEqual(1, text.count('"type": "session.idle"'))
        self._green("duplicate_terminal_exactly_once")

    # ---- 桥 tracker 单元：双输入路径（legacy raw / TX-MAP compat） --------------

    def test_green_tracker_legacy_raw_terminal_projection(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        forward, extras = tracker.observe(_terminal_event(seq=5))
        self.assertTrue(forward)
        self.assertEqual(1, len(extras))
        frame = extras[0]
        self.assertEqual("session.idle", frame["type"])
        self.assertEqual("session.terminal", frame["source_type"])
        self.assertEqual("evt_term_0005", frame["terminal"]["event_id"])
        self.assertEqual(_iso(1760000002400), frame["terminal"]["confirmed_at"])
        self._green("tracker_legacy_raw_terminal_projection")

    def test_green_tracker_adopts_compat_idle_without_double(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        forward, extras = tracker.observe(_compat_idle_frame())
        self.assertTrue(forward, "compat idle 应原样采用")
        self.assertEqual([], extras, "不得二次投影/双发 idle")
        self._green("tracker_adopts_compat_idle_without_double")

    def test_green_tracker_two_paths_no_double_idle(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）
        first = bridge._Bp3TerminalTracker()
        f1, e1 = first.observe(_compat_idle_frame())
        f2, e2 = first.observe(_terminal_event(seq=6, event_id="evt_term_0006"))
        self.assertTrue(f1)
        self.assertEqual([], e1)
        self.assertFalse(f2, "compat 已采用后，raw terminal 不得再投影")
        self.assertEqual(1, len(e2))
        self.assertEqual("bridge.post_terminal_event", e2[0]["type"])

        second = bridge._Bp3TerminalTracker()
        f3, e3 = second.observe(_terminal_event(seq=5))
        f4, e4 = second.observe(_compat_idle_frame())
        self.assertTrue(f3)
        self.assertEqual(1, len(e3))
        self.assertEqual("session.idle", e3[0]["type"])
        self.assertFalse(f4, "raw 已投影后，compat idle 不得双发")
        self.assertEqual(1, len(e4))
        self.assertEqual("bridge.post_terminal_event", e4[0]["type"])
        self._green("tracker_two_paths_no_double_idle")

    def test_green_tracker_post_terminal_diagnostic(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_compat_idle_frame())
        forward, extras = tracker.observe(_part_event(6))
        self.assertFalse(forward)
        self.assertEqual(1, len(extras))
        self.assertEqual("bridge.post_terminal_event", extras[0]["type"])
        self.assertEqual("rs0", extras[0]["runId"])
        self.assertEqual("part.text", extras[0]["source_event_type"])
        self.assertEqual("evt_term_0005", extras[0]["first_terminal_event_id"])
        self._green("tracker_post_terminal_diagnostic")

    def test_green_tracker_invalid_compat_idle_fail_closed(self) -> None:
        terminal = _confirmed_terminal("ses_x")
        del terminal["transaction_id"]
        tracker = bridge._Bp3TerminalTracker()
        forward, extras = tracker.observe(_compat_idle_frame(terminal=terminal))
        self.assertFalse(forward, "缺 V2 字段的 compat idle 不得转发")
        self.assertEqual(1, len(extras))
        self.assertEqual("bridge.terminal_projection_unavailable", extras[0]["type"])
        self.assertTrue(extras[0]["fail_closed"])
        self.assertFalse(extras[0]["confirmed"])
        self.assertIn("transaction_id", extras[0]["reason"])
        self._green("tracker_invalid_compat_idle_fail_closed")

    # ---- /state confirmed 字段一致性 ------------------------------------------

    def test_green_state_confirmed_terminal_consistent(self) -> None:
        terminal = _confirmed_terminal("ses_x")
        _FakeKernel.state_body = _state_view(
            "ses_x", "terminal", active=False, terminal=terminal,
            terminal_confirmed=True)
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(200, response.status_code, response.text)
        view = response.json()["data"]
        self.assertTrue(view["terminal_confirmed"])
        self.assertEqual("evt_term_0005", view["terminal"]["terminal_event_id"])
        self.assertEqual(5, view["terminal"]["seq"])
        self.assertEqual("interrupted", view["terminal"]["reason"])
        self.assertEqual(view["terminal"]["confirmed_at"], view["confirmed_at"])
        self._green("state_confirmed_terminal_consistent")

    def test_green_state_unconfirmed_carrying_confirmed_at_502(self) -> None:
        view = _state_view("ses_x", "running", active=True)
        view["confirmed_at"] = _iso(1760000002400)  # accepted≠confirmed 混淆
        _FakeKernel.state_body = view
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(502, response.status_code, response.text)
        self.assertEqual("BRIDGE_PROTOCOL_MISMATCH", response.json()["error"]["code"])
        self._green("state_unconfirmed_carrying_confirmed_at_502")

    def test_green_state_confirmed_without_confirmed_at_502(self) -> None:
        terminal = _confirmed_terminal("ses_x")
        terminal["confirmed_at"] = None
        view = _state_view("ses_x", "terminal", active=False, terminal=terminal,
                           terminal_confirmed=True)
        view["confirmed_at"] = None
        _FakeKernel.state_body = view
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        # adapter（TX 投影）与桥消费方契约都 fail-closed：503 TX_UNAVAILABLE 或 502 均可，
        # 但不得 200（不伪造 confirmed）。
        self.assertIn(response.status_code, (502, 503), response.text)
        self._green("state_confirmed_without_confirmed_at_502")

    # ---- 原生 envelope / replay ------------------------------------------------

    def test_green_native_replay_terminal_envelope(self) -> None:
        _FakeKernel.backlog_rows = [_part_event(0), _terminal_event(seq=1)]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=-1", timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        text = response.text
        self.assertIn("event: session.terminal", text)
        self.assertIn("id: evt_term_0001", text)
        self.assertIn(f'"confirmed_at": "{_iso(1760000002400)}"', text)
        self._green("native_replay_terminal_envelope")

    def test_green_native_replay_terminal_seq_mismatch_502(self) -> None:
        terminal = _terminal_event(seq=1)
        terminal["data"]["terminal_seq"] = 2  # 违反 terminal_seq == seq
        _FakeKernel.backlog_rows = [_part_event(0), terminal]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=-1", timeout=5.0)
        self.assertEqual(502, response.status_code, response.text[:500])
        self.assertEqual("BRIDGE_PROTOCOL_MISMATCH", response.json()["error"]["code"])
        self._green("native_replay_terminal_seq_mismatch_502")

    def test_green_native_replay_post_terminal_suppressed(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 回放事件同 run（rs0）
        _FakeKernel.backlog_rows = [
            _part_event(0), _terminal_event(seq=1), _part_event(2)]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=-1", timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        text = response.text
        self.assertIn("id: evt_term_0001", text)
        self.assertNotIn("id: evt_2", text, "terminal 之后的核事件不得投影")
        self.assertIn("bridge.post_terminal_event", text)
        self._green("native_replay_post_terminal_suppressed")

    # ---- RED（反事实；判据非恒真） --------------------------------------------

    def test_red_tracker_compat_idle_dropped(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        forward, _extras = tracker.observe(_compat_idle_frame())
        self._red("tracker_compat_idle_dropped",
                  lambda: self.assertFalse(forward))

    def test_red_tracker_compat_idle_double_emitted(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        _forward, extras = tracker.observe(_compat_idle_frame())
        self._red("tracker_compat_idle_double_emitted",
                  lambda: self.assertEqual(1, len(extras)))

    def test_red_tracker_post_terminal_forwarded(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_compat_idle_frame())
        forward, _extras = tracker.observe(_part_event(6))
        self._red("tracker_post_terminal_forwarded",
                  lambda: self.assertTrue(forward))

    def test_red_terminal_pressed_to_idle_boolean(self) -> None:
        _FakeKernel.live_events = [_terminal_event(seq=5)]
        frame = self._terminal_frames(self._global_sse())[0]
        self._red("terminal_pressed_to_idle_boolean",
                  lambda: self.assertNotIn("terminal", frame))

    def test_red_confirmed_at_from_accepted_at(self) -> None:
        _FakeKernel.live_events = [
            _terminal_event(seq=5, accepted_ms=1760000000000,
                            confirmed_ms=1760000002400)]
        terminal = self._terminal_frames(self._global_sse())[0]["terminal"]
        self._red("confirmed_at_from_accepted_at",
                  lambda: self.assertEqual(_iso(1760000000000), terminal["confirmed_at"]))

    def test_red_post_terminal_forwarded(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）
        _FakeKernel.live_events = [_terminal_event(seq=5), _part_event(6)]
        text = self._global_sse()
        self._red("post_terminal_forwarded",
                  lambda: self.assertIn('"type": "part.text"', text))

    def test_red_duplicate_terminal_double_idle(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）
        _FakeKernel.live_events = [
            _terminal_event(seq=5, event_id="evt_term_0005"),
            _terminal_event(seq=6, event_id="evt_term_0006"),
        ]
        text = self._global_sse()
        self._red("duplicate_terminal_double_idle",
                  lambda: self.assertEqual(2, text.count('"type": "session.idle"')))

    def test_red_state_accepted_as_confirmed(self) -> None:
        view = _state_view("ses_x", "running", active=True)
        view["confirmed_at"] = _iso(1760000002400)
        _FakeKernel.state_body = view
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self._red("state_accepted_as_confirmed",
                  lambda: self.assertEqual(200, response.status_code))


# ---- 证据落盘 ---------------------------------------------------------------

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
    # 代码级整轮墙（failsafe）：F40 亦设 120s case 墙；防装置自锁（§4.13 v46）。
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
        "green_count": len(_REDGREEN["green"]),
        "red_count": len(_REDGREEN["red"]),
        "green": list(_REDGREEN["green"]),
        "red": list(_REDGREEN["red"]),
        "red_results": list(_REDGREEN["red_results"]),
        "red_non_tautological": bool(_REDGREEN["red_results"]) and all(
            item["raised_assertion_error"] for item in _REDGREEN["red_results"]),
        "fake_kernel_requests": list(_FakeKernel.audit),
        "instrument_self_check": {
            "live_event_request_seen": any(item["path"] == "/api/event"
                                           for item in _FakeKernel.audit),
            "replay_request_seen": any(item["path"] == "/api/event"
                                       for item in _FakeKernel.audit),
            "state_request_seen": any(item["path"].endswith("/state")
                                      for item in _FakeKernel.audit),
        },
    }
    with open(os.path.join(_OUT_DIR, "bp3_assertions.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    _parse_out_arg()
    unittest.main(verbosity=2)
