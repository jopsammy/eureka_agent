# -*- coding: utf-8 -*-
"""BP-7 / BP-8（F701-a W10）桥兼容回归 + 无双真相对账自测（契约级 + 红先证 + 器械自检）。

写面：仅本测试文件 + `test_reports/f701a/bp/bp78_20261116/**` 证据；不写产品/public/adapter。
装置：本地 ephemeral fake 核（随机端口）+ in-process 桥（随机端口）；不绑定 8770/4096/23390，
      不重启共享桥/核，不 spawn dev，不变量测（无 live）。

覆盖：
  BP-7 旧消费者兼容（fc-bp-7）
    7a 旧事件序列：text started/delta/ended、tool called/success/failed、step ended、status、terminal→idle
    7b 文本不重复（最终全文只经 ended，delta 只增量一次；spec/adapter 口径差异登记 UNDECIDABLE）
    7c tool 帧齐（callID/tool/input/result/error）
    7d 旧消息数组形状（最新在前；legacy 五键含 model；原生 `data.model` 补源 -> `model.id`）
    7e 旧门控 `/api/session/status` busy 集；terminal 不 busy；与 `/api/session/active` 同源
    + compat/native 同源对账（terminal_event_id/seq/reason/confirmed_at 一致）
  BP-8 无双真相对账（fc-bp-8）
    8a K2C=0（核有桥无=0；桥有核无=0）
    8b 无第二表/双写（静态扫描桥源码；hard 规则 0 命中）
    8c 缓存可失效（TTL=0 后重新读核；`source=kernel`）
    8d 冲突显式升级（同 event_id/seq 的 compat/native 事实不一致 -> `bridge.compat_native_conflict`）
    8e AEP 未越界（复用 BP-2 结论：本文件只做只读断言）
    错误码一致（404/409/502/503/504/400；无 `unknown error`）

红先证：每个新增判据先跑反事实断言（期望 AssertionError），GREEN 再正向通过。
器械自检：fake 核确实收到预期请求；静态扫描目标文件确实命中 `_message_cache`（证明扫的是桥文件）。
S3/S4：`active.observed_at_ms/stale` 缓存年龄语义、真实核 terminal→idle 行为 = 未观测（UNDECIDABLE），
        写入证据 `undecidable[]`，不得写成已证明。
"""

import json
import os
import re
import socket
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

_BRIDGE_SOURCE = os.path.join(_MODULE_ROOT, "u0_http_bridge.py")
_OUT_DIR = ""
_REDGREEN: dict = {"green": [], "red": [], "red_results": []}
# W14：跨用例证据快照（8c 缓存年龄 / 8d 冲突原文 / 7d 形状），最终写入 assertions JSON。
_W14_EVIDENCE: dict = {}
# 器械自检用：跨用例累计的 fake 核请求记录（逐用例 setUp 清 audit，不改历史）。
_AUDIT_HISTORY: list = []
_WATCHDOG: Optional[threading.Timer] = None


def _iso(ts: int = 1760000000000) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ts / 1000.0)) + ".000Z"


def _sha_digest(sid: str) -> str:
    import hashlib
    return "sha256:" + hashlib.sha256(sid.encode("utf-8")).hexdigest()


def _empty_terminal(sid: str) -> dict:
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
            "digest": _sha_digest(sid),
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


def _confirmed_terminal(sid: str, *, reason: str = "interrupted",
                        event_id: str = "evt_term_0005", seq: int = 5,
                        confirmed_ms: int = 1760000002400) -> dict:
    terminal = _empty_terminal(sid)
    terminal.update({
        "status": "confirmed",
        "transaction_id": "txn_bp3_0001",
        "terminal_id": "term_bp3_0001",
        "terminal_event_id": event_id,
        "reason": reason,
        "cause": "user_cancel",
        "forced": True,
        "accepted_at": _iso(1760000000000),
        "terminal_at": _iso(1760000001000),
        "confirmed_at": _iso(confirmed_ms),
        "seq": seq,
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
                terminal_confirmed: bool = False) -> dict:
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
        "unavailable_reason": None,
        "source": "kernel",
        "stale": False,
        "observed_at": _iso(),
    }


def _terminal_event(sid: str = "ses_x", seq: int = 5,
                    accepted_ms: int = 1760000000000,
                    confirmed_ms: int = 1760000002400,
                    event_id: Optional[str] = None,
                    reason: str = "interrupted") -> dict:
    """核 V2 `session.terminal` envelope（字段齐；供 raw / compat 两路径）。"""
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
            "reason": reason,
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


def _v1(eid: str, etype: str, properties: dict) -> dict:
    return {"id": eid, "type": etype, "properties": properties}


def _text_part(part_id: str, text: str, *, ended: bool = False,
               message_id: str = "msg_1") -> dict:
    part: dict = {"id": part_id, "type": "text", "text": text, "messageID": message_id}
    if ended:
        part["time"] = {"start": 1, "end": 2}
    return part


def _tool_part(call_id: str, status: str, *, tool: str = "bash",
               input_val: Optional[dict] = None, output: Any = None,
               error: Any = None, part_id: Optional[str] = None) -> dict:
    state: dict = {"status": status}
    if input_val is not None:
        state["input"] = input_val
    if output is not None:
        state["output"] = output
    if error is not None:
        state["error"] = error
    return {
        "id": part_id or f"prt_{call_id}",
        "type": "tool",
        "callID": call_id,
        "tool": tool,
        "messageID": "msg_1",
        "state": state,
    }


# ---- fake 核（ephemeral；只按核契约供数据，不镜像桥实现） --------------------------


class _FakeKernel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    audit: list = []
    status_body: dict = {}
    state_body: dict = {}
    state_by_sid: dict = {}
    native_messages: list = []
    legacy_mode: bool = False
    legacy_messages: list = []
    live_events: list = []

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _record(self) -> None:
        parsed = urlsplit(self.path)
        item = {
            "method": self.command,
            "path": parsed.path,
            "query": {k: v[0] for k, v in parse_qs(parsed.query).items() if v},
        }
        _FakeKernel.audit.append(item)
        _AUDIT_HISTORY.append(item)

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
            # 桥全局流已切原生 /api/event：live_events 经原生通道下发（兼容兼容帧/
            # 原生 durable 行，桥侧统一归一）；该 fake 不模拟 replay backlog。
            self._sse_open()
            for event in list(_FakeKernel.live_events):
                frame = ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n")
                self.wfile.write(frame.encode("utf-8"))
                self.wfile.flush()
            return

        if path == "/session/status":
            self._send_json(200, _FakeKernel.status_body)
            return

        match = re.match(r"^/session/([^/]+)/state$", path)
        if match:
            sid = match.group(1)
            body = _FakeKernel.state_by_sid.get(sid, _FakeKernel.state_body)
            self._send_json(200, body)
            return

        match = re.match(r"^/session/([^/]+)/message$", path)
        if match:
            sid = match.group(1)
            if _FakeKernel.legacy_mode:
                self._send_json(200, _FakeKernel.legacy_messages)
                return
            after = int(query.get("after_seq") or -1)
            limit = int(query.get("limit") or 50)
            rows = [row for row in _FakeKernel.native_messages
                    if int(row.get("seq", -1)) > after]
            self._send_json(200, {
                "session_id": sid,
                "messages": rows[:limit],
                "next_cursor": None,
            })
            return

        if re.match(r"^/api/session/([^/]+)/message$", path):
            self._send_json(200, {"data": []})
            return

        match = re.match(r"^/session/([^/]+)$", path)
        if match:
            self._send_json(200, {"id": match.group(1)})
            return

        self._send_json(404, {"error": "fake kernel 404"})


# ---- 测试基类 ---------------------------------------------------------------------


class TestBridgeCompatReconcile(unittest.TestCase):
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
        # 本文件不测断流重连；0 次重连避免 live 事件被重放两遍。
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
        _FakeKernel.audit.clear()
        _FakeKernel.status_body = {}
        _FakeKernel.state_body = {}
        _FakeKernel.state_by_sid = {}
        _FakeKernel.native_messages = []
        _FakeKernel.legacy_mode = False
        _FakeKernel.legacy_messages = []
        _FakeKernel.live_events = []
        coalescer = getattr(self.bridge_server, "_read_coalescer", None)
        if coalescer is not None:
            coalescer.clear()
        bridge._message_cache.clear()
        cache_audit = getattr(bridge, "_bp8_cache_audit", None)
        if cache_audit is not None:
            cache_audit.clear()
        # adapter 模块级运行期登记（part 类型关联 / called 去重 / TX-MAP 终止登记）逐用例清空。
        for name in ("_part_type_by_id", "_called_with_input"):
            registry = getattr(kernel, name, None)
            if isinstance(registry, (dict, set)):
                registry.clear()
        reset = getattr(kernel, "_terminal_compat_reset", None)
        if callable(reset):
            reset()
        # R15：run 级终止作用域依赖 BP-4 run 起点；逐用例清空（需要同 run 的用例显式登记）。
        bp4_reset = getattr(bridge, "_bp4_run_start_seq_reset", None)
        if callable(bp4_reset):
            bp4_reset()

    # ---- 证据/红先证小工具 -----------------------------------------------------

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

    def _request_count(self, path: str, method: str = "GET") -> int:
        return sum(1 for item in _FakeKernel.audit
                   if item["method"] == method and item["path"] == path)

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

    @staticmethod
    def _typed(frames: list) -> list:
        return [frame.get("type") for frame in frames if isinstance(frame, dict)]

    # ---- BP-7：旧事件整链 -----------------------------------------------------

    def _legacy_chain_events(self) -> list:
        return [
            _v1("evt_1", "message.part.updated",
                {"sessionID": "ses_x", "part": _text_part("prt_t1", "hello")}),
            _v1("evt_2", "message.part.delta",
                {"sessionID": "ses_x", "partID": "prt_t1", "field": "text",
                 "delta": " world", "messageID": "msg_1"}),
            _v1("evt_3", "message.part.updated",
                {"sessionID": "ses_x", "part": _text_part("prt_t1", "hello world", ended=True)}),
            _v1("evt_4", "message.part.updated",
                {"sessionID": "ses_x",
                 "part": _tool_part("call_1", "pending", input_val={"command": "ls"})}),
            _v1("evt_5", "message.part.updated",
                {"sessionID": "ses_x",
                 "part": _tool_part("call_1", "completed",
                                    input_val={"command": "ls"}, output="a.txt")}),
            _v1("evt_6", "message.part.updated",
                {"sessionID": "ses_x",
                 "part": _tool_part("call_2", "error",
                                    input_val={"command": "bad"}, error="boom")}),
            _v1("evt_7", "message.part.updated",
                {"sessionID": "ses_x",
                 "part": {"id": "prt_step", "type": "step-finish", "reason": "stop",
                          "messageID": "msg_1"}}),
            _v1("evt_8", "session.status",
                {"sessionID": "ses_x", "status": {"type": "idle"}}),
            _terminal_event(seq=9, event_id="evt_term_0009", confirmed_ms=1760000002400),
        ]

    def test_green_legacy_event_sequence_and_fields(self) -> None:
        _FakeKernel.live_events = self._legacy_chain_events()
        frames = self._frames(self._global_sse())
        types = self._typed(frames)
        expected = [
            "session.next.text.started",
            "session.next.text.delta",
            "session.next.text.ended",
            "session.next.tool.called",
            "session.next.tool.success",
            "session.next.tool.failed",
            "session.next.step.ended",
            "session.status",
            "session.idle",
        ]
        self.assertEqual(expected, types)
        by_type: dict = {}
        for frame in frames:
            by_type.setdefault(frame.get("type"), []).append(frame)
        # 7b 文本不重复：delta 只一次；ended 承载最终全文
        self.assertEqual(1, len(by_type["session.next.text.delta"]))
        self.assertEqual(" world", by_type["session.next.text.delta"][0]["data"]["delta"])
        self.assertEqual(1, len(by_type["session.next.text.started"]))
        self.assertEqual(1, len(by_type["session.next.text.ended"]))
        self.assertEqual("hello world",
                         by_type["session.next.text.ended"][0]["data"]["text"])
        # 7c tool 帧齐
        called = by_type["session.next.tool.called"][0]["data"]
        success = by_type["session.next.tool.success"][0]["data"]
        failed = by_type["session.next.tool.failed"][0]["data"]
        self.assertEqual("call_1", called["callID"])
        self.assertEqual("bash", called["tool"])
        self.assertEqual({"command": "ls"}, called["input"])
        self.assertEqual("call_1", success["callID"])
        self.assertEqual("a.txt", success["result"])
        self.assertEqual("call_2", failed["callID"])
        self.assertEqual("boom", failed["error"])
        # 7a/7d terminal→idle 与 additive terminal
        idle = by_type["session.idle"][0]
        self.assertEqual("session.terminal", idle.get("source_type"))
        self.assertIsInstance(idle.get("terminal"), dict)
        self.assertEqual("interrupted", idle["terminal"]["reason"])
        self.assertEqual("evt_term_0009", idle["terminal"]["terminal_event_id"])
        self.assertEqual(9, idle["terminal"]["seq"])
        self.assertEqual(_iso(1760000002400), idle["terminal"]["confirmed_at"])
        # 原始 session.terminal 不再双发
        self.assertNotIn("session.terminal", types)
        # 器械自检：fake 核确实收到原生 /api/event（live，桥已切原生全局流）
        self.assertGreaterEqual(self._request_count("/api/event"), 1)
        self._green("legacy_event_sequence_and_fields")

    def test_green_legacy_text_ended_full_text_caliber(self) -> None:
        """7b 补充口径：最终全文只经 ended 一次；delta 只承载增量，不重复全文。

        注：spec §3.3.1 原口径写「ended 不带 text」，但 adapter 现行实现
        `u0_kernel_adapter.py:2152-2158` 在 `time.end` 帧把 text 放在 ended；
        桥仅透传、本叶禁写 adapter。本用例钉**现行可消费口径**并把
        spec/adapter 差异登记为 UNDECIDABLE（见 tearDownModule.undecidable）。
        """
        _FakeKernel.live_events = self._legacy_chain_events()
        frames = self._frames(self._global_sse())
        started = [f for f in frames
                   if f.get("type") == "session.next.text.started"][0]["data"]
        deltas = [f for f in frames if f.get("type") == "session.next.text.delta"]
        ended = [f for f in frames
                 if f.get("type") == "session.next.text.ended"][0]["data"]
        self.assertEqual(1, len(deltas))
        self.assertEqual(" world", deltas[0]["data"]["delta"])
        self.assertNotEqual("hello world", deltas[0]["data"]["delta"],
                            "最终全文不得在 delta 重复")
        self.assertNotIn("text", started, "started 只报身份，不承载全文")
        self.assertEqual("hello world", ended.get("text"),
                         "ended 必须承载最终全文（现行 adapter 口径）")
        self._green("legacy_text_ended_full_text_caliber")

    def test_green_compat_native_terminal_parity(self) -> None:
        # 同一核真相：live terminal（compat idle）+ /state（native TerminalView）
        terminal = _confirmed_terminal("ses_x", event_id="evt_term_0009", seq=9)
        _FakeKernel.live_events = [
            _terminal_event(seq=9, event_id="evt_term_0009",
                            confirmed_ms=1760000002400)]
        _FakeKernel.state_body = _state_view(
            "ses_x", "terminal", active=False, terminal=terminal, terminal_confirmed=True)
        frames = self._frames(self._global_sse())
        idle = [f for f in frames if f.get("type") == "session.idle"][0]
        state = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(200, state.status_code, state.text)
        view = state.json()["data"]
        compat = idle["terminal"]
        native = view["terminal"]
        self.assertEqual(native["terminal_event_id"], compat["terminal_event_id"])
        self.assertEqual(native["seq"], compat["seq"])
        self.assertEqual(native["reason"], compat["reason"])
        self.assertEqual(native["confirmed_at"], compat["confirmed_at"])
        self.assertTrue(view["terminal_confirmed"])
        self._green("compat_native_terminal_parity")

    def test_green_legacy_message_array_shape(self) -> None:
        _FakeKernel.native_messages = [
            {"message_id": f"msg_{seq}", "role": "assistant" if seq % 2 else "user",
             "seq": seq, "created_at_ms": 1760000000000 + seq,
             "parts": [{"part_id": f"part_{seq}", "seq": seq, "type": "text",
                        "data": {"text": f"m{seq}"}}]}
            for seq in range(4)
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        items = response.json()["data"]
        # 最新在前
        created = [item.get("time", {}).get("created") for item in items]
        self.assertEqual(sorted(created, reverse=True), created)
        # 旧形状键保留 + seq/role additive
        for item in items:
            self.assertTrue({"id", "type", "time"} <= set(item))
            self.assertIn("seq", item)
            self.assertIn("role", item)
        self._green("legacy_message_array_shape")

    def test_green_legacy_message_legacy_core_shape_unchanged(self) -> None:
        _FakeKernel.legacy_mode = True
        _FakeKernel.legacy_messages = [
            {"info": {"id": "msg_a", "type": "user", "text": "hi",
                      "time": {"created": 1760000000000}}, "parts": []},
            {"info": {"id": "msg_b", "type": "assistant",
                      "content": [{"type": "text", "text": "hello"}],
                      "time": {"created": 1760000001000}}, "parts": []},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        items = response.json()["data"]
        self.assertEqual(2, len(items))
        self.assertEqual("msg_b", items[0]["id"])
        self.assertTrue({"id", "type", "time"} <= set(items[0]))
        self._green("legacy_message_legacy_core_shape_unchanged")

    def test_green_legacy_message_full_five_key_shape_with_model(self) -> None:
        """7d 契约级：旧数组条目五键 `[id,type,content,time,model]` 齐（legacy 核源）。"""
        _FakeKernel.legacy_mode = True
        _FakeKernel.legacy_messages = [
            {"info": {"id": "msg_a", "type": "user", "text": "hi",
                      "time": {"created": 1760000000000},
                      "model": {"id": "deepseek-flash", "providerID": "deepseek"}},
             "parts": []},
            {"info": {"id": "msg_b", "type": "assistant",
                      "content": [{"type": "text", "text": "hello"}],
                      "time": {"created": 1760000001000},
                      "model": {"id": "deepseek-flash", "providerID": "deepseek"}},
             "parts": []},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        items = response.json()["data"]
        self.assertEqual(2, len(items))
        for item in items:
            self.assertTrue(
                {"id", "type", "content", "time", "model"} <= set(item),
                f"旧消息五键形状缺失：{sorted(item)}")
            self.assertIsInstance(item.get("content"), list)
        self.assertEqual("msg_b", items[0]["id"], "最新在前")
        _W14_EVIDENCE["7d_legacy_keys"] = {
            "first_item_keys": sorted(items[0]),
            "model": items[0].get("model"),
        }
        self._green("legacy_message_full_five_key_shape_with_model")

    def test_green_native_message_shape_model_undecidable(self) -> None:
        """7d 原生投影四键可钉；本条 fixture 无 `data` -> 不伪造 `model`（补源见后续用例）。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "assistant", "seq": 1,
             "created_at_ms": 1760000000000,
             "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                        "data": {"text": "hi"}}]},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        item = response.json()["data"][0]
        self.assertTrue({"id", "type", "content", "time"} <= set(item))
        self.assertIsInstance(item.get("content"), list)
        # 本 fixture 无 `data.model` 源（原生 source = readmodel `rm_message.data.model`）；
        # 缺失不得补造。补源行为由 `test_green_native_message_model_*` 覆盖。
        self.assertNotIn("model", item)
        _W14_EVIDENCE["7d_native_keys"] = {
            "item_keys": sorted(item),
            "model_source": "absent",
            "verdict": "NOT_FABRICATED (source exists in data.model; see 7d_native_model_*)",
        }
        self._green("native_message_shape_model_undecidable")

    def test_green_native_message_model_from_data_str(self) -> None:
        """7d 补源（BP7D-MODEL）：原生 `data.model`(str) -> `record.model.id` 可读。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "assistant", "seq": 1,
             "created_at_ms": 1760000000000,
             "data": {"model": "deepseek-flash", "usage": {"total_tokens": 3}},
             "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                        "data": {"text": "hi"}}]},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        item = response.json()["data"][0]
        self.assertEqual({"id": "deepseek-flash"}, item.get("model"))
        # 旧消费者读点（Cherry `record.model.id`）
        self.assertEqual("deepseek-flash", item["model"]["id"])
        # 既有四键不退化
        self.assertTrue({"id", "type", "content", "time"} <= set(item))
        _W14_EVIDENCE["7d_native_model_str"] = {
            "model": item.get("model"),
            "readable_model_id": item["model"]["id"],
            "item_keys": sorted(item),
        }
        # 红非恒真：错误 id 期望必须 AssertionError
        self._red("native_model_str_wrong_id",
                  lambda: self.assertEqual("not-the-model", item["model"]["id"]))
        self._green("native_message_model_from_data_str")

    def test_green_native_message_model_dict_passthrough(self) -> None:
        """7d 补源：原生 `data.model`(dict) -> 原样透传（不重写、不补 provider）。"""
        native_model = {"id": "deepseek-flash", "providerID": "deepseek"}
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "assistant", "seq": 1,
             "created_at_ms": 1760000000000,
             "data": {"model": native_model},
             "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                        "data": {"text": "hi"}}]},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        item = response.json()["data"][0]
        self.assertEqual(native_model, item.get("model"))
        self.assertEqual("deepseek-flash", item["model"]["id"])
        _W14_EVIDENCE["7d_native_model_dict"] = {"model": item.get("model")}
        self._red("native_model_dict_provider_not_invented",
                  lambda: self.assertEqual("invented", item["model"].get("providerID")))
        self._green("native_message_model_dict_passthrough")

    def test_green_native_message_model_absent_or_unsupported_not_fabricated(self) -> None:
        """7d 补源：缺失 / 空串 / 非 str|dict 一律不写 model，且不崩（不伪造）。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_nodata", "role": "assistant", "seq": 1,
             "created_at_ms": 1760000000001, "parts": []},
            {"message_id": "msg_emptydata", "role": "assistant", "seq": 2,
             "created_at_ms": 1760000000002, "data": {}, "parts": []},
            {"message_id": "msg_emptystr", "role": "assistant", "seq": 3,
             "created_at_ms": 1760000000003, "data": {"model": ""}, "parts": []},
            {"message_id": "msg_int", "role": "assistant", "seq": 4,
             "created_at_ms": 1760000000004, "data": {"model": 123}, "parts": []},
            {"message_id": "msg_none", "role": "assistant", "seq": 5,
             "created_at_ms": 1760000000005, "data": {"model": None}, "parts": []},
            {"message_id": "msg_list", "role": "assistant", "seq": 6,
             "created_at_ms": 1760000000006, "data": {"model": ["x"]}, "parts": []},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        items = response.json()["data"]
        self.assertEqual(6, len(items))
        for item in items:
            self.assertNotIn("model", item, f"不得伪造 model：{item.get('id')}")
            self.assertTrue({"id", "type", "time"} <= set(item))
        _W14_EVIDENCE["7d_native_model_absent"] = {
            "ids": [item["id"] for item in items],
            "model_key_present": [i for i, item in enumerate(items) if "model" in item],
        }
        self._red("native_model_absent_must_not_be_invented",
                  lambda: self.assertIn("model", items[0]))
        self._green("native_message_model_absent_or_unsupported_not_fabricated")

    def test_green_native_message_top_level_model_not_confused(self) -> None:
        """7d 补源：只认 `data.model`；消息顶层 `model`（msg.model 语义）不被当 native 源。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "assistant", "seq": 1,
             "created_at_ms": 1760000000000,
             "model": "top-level-not-native",
             "parts": []},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        item = response.json()["data"][0]
        self.assertNotIn("model", item)
        _W14_EVIDENCE["7d_native_model_top_level_ignored"] = {
            "item_keys": sorted(item),
        }
        self._red("top_level_model_must_not_be_read",
                  lambda: self.assertEqual("top-level-not-native",
                                           (item.get("model") or {}).get("id")))
        self._green("native_message_top_level_model_not_confused")

    def test_green_legacy_gate_status_and_active_same_source(self) -> None:
        _FakeKernel.status_body = {
            "ses_busy": {"type": "busy"},
            "ses_idle": {"type": "idle"},
            "ses_terminal": {"type": "idle"},  # 核 status 把 terminal 归 idle
        }
        legacy = self.client.get(f"{self.bridge_url}/api/session/status")
        active = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(200, legacy.status_code, legacy.text)
        self.assertEqual(200, active.status_code, active.text)
        self.assertEqual(["ses_busy"], legacy.json()["data"])
        self.assertEqual(["ses_busy"], active.json()["data"]["session_ids"])
        self.assertEqual("kernel", active.json()["data"]["source"])
        self.assertNotIn("ses_terminal", legacy.json()["data"])
        self.assertGreaterEqual(self._request_count("/session/status"), 1)
        self._green("legacy_gate_status_and_active_same_source")

    # ---- BP-7 RED -------------------------------------------------------------

    def test_red_legacy_terminal_pressed_to_idle_boolean(self) -> None:
        _FakeKernel.live_events = self._legacy_chain_events()
        frames = self._frames(self._global_sse())
        idle = [f for f in frames if f.get("type") == "session.idle"][0]
        self._red("legacy_terminal_pressed_to_idle_boolean",
                  lambda: self.assertNotIn("terminal", idle))

    def test_red_legacy_text_ended_loses_full_text(self) -> None:
        _FakeKernel.live_events = self._legacy_chain_events()
        frames = self._frames(self._global_sse())
        ended = [f for f in frames
                 if f.get("type") == "session.next.text.ended"][0]
        self._red("legacy_text_ended_loses_full_text",
                  lambda: self.assertIsNone(ended["data"].get("text")))

    def test_red_legacy_text_delta_duplicated(self) -> None:
        _FakeKernel.live_events = self._legacy_chain_events()
        types = self._typed(self._frames(self._global_sse()))
        self._red("legacy_text_delta_duplicated",
                  lambda: self.assertEqual(2, types.count("session.next.text.delta")))

    def test_red_legacy_tool_frame_missing_call_id(self) -> None:
        _FakeKernel.live_events = self._legacy_chain_events()
        frames = self._frames(self._global_sse())
        called = [f for f in frames if f.get("type") == "session.next.tool.called"][0]
        self._red("legacy_tool_frame_missing_call_id",
                  lambda: self.assertIsNone(called["data"].get("callID")))

    def test_red_legacy_message_oldest_first(self) -> None:
        _FakeKernel.native_messages = [
            {"message_id": f"msg_{seq}", "role": "user", "seq": seq,
             "created_at_ms": 1760000000000 + seq,
             "parts": [{"part_id": f"p{seq}", "seq": seq, "type": "text",
                        "data": {"text": f"m{seq}"}}]}
            for seq in range(4)
        ]
        items = self.client.get(
            f"{self.bridge_url}/api/session/ses_x/message").json()["data"]
        created = [item.get("time", {}).get("created") for item in items]
        self._red("legacy_message_oldest_first",
                  lambda: self.assertEqual(sorted(created), created))

    # ---- BP-8：K2C 对账 -------------------------------------------------------

    def test_green_single_truth_k2c_zero(self) -> None:
        # 采用 BP-2 已登记口径：核 status 将 terminal 会话报为 idle（真实核行为 S4 UNDECIDABLE）。
        status = {
            "ses_busy": {"type": "busy"},
            "ses_idle": {"type": "idle"},
            "ses_term": {"type": "idle"},
        }
        _FakeKernel.status_body = status
        _FakeKernel.state_by_sid = {
            "ses_busy": _state_view("ses_busy", "running", active=True),
            "ses_idle": _state_view("ses_idle", "idle", active=False),
            "ses_term": _state_view("ses_term", "idle", active=False),
        }
        active = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(200, active.status_code, active.text)
        active_ids = set(active.json()["data"]["session_ids"])
        self.assertEqual({"ses_busy"}, active_ids)
        # 桥有核无 = 0：active ⊆ 核 status 全集
        self.assertTrue(active_ids <= set(status))
        # 核有桥无 = 0：每个核会话的 /state 均可读且归属一致（不 404）
        missing = []
        for sid in status:
            response = self.client.get(f"{self.bridge_url}/api/session/{sid}/state")
            if response.status_code != 200:
                missing.append((sid, response.status_code, response.text[:120]))
                continue
            if response.json()["data"].get("session_id") != sid:
                missing.append((sid, "session_id_mismatch", None))
        self.assertEqual([], missing, "K2C 非 0：核有桥无")
        self._green("single_truth_k2c_zero")

    def test_green_active_projection_is_kernel_predicate_no_second_set(self) -> None:
        # 无第二集合：`/active` 必须忠实等于核 busy 谓词（type != idle），桥不增删。
        # 若核把 terminal 报为 type=terminal，本谓词会把它算 busy —— 该后果取决真实核语义
        # （S4 UNDECIDABLE），不是桥侧可自行改判（adapter 写面，本叶禁写）。
        _FakeKernel.status_body = {
            "ses_busy": {"type": "busy"},
            "ses_idle": {"type": "idle"},
            "ses_term": {"type": "terminal"},
        }
        active = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(200, active.status_code, active.text)
        projected = set(active.json()["data"]["session_ids"])
        expected = {sid for sid, info in _FakeKernel.status_body.items()
                    if isinstance(info, dict) and info.get("type") != "idle"}
        self.assertEqual(expected, projected)
        self.assertEqual("kernel", active.json()["data"]["source"])
        self._green("active_projection_is_kernel_predicate_no_second_set")

    def test_red_active_must_not_invent_sessions(self) -> None:
        _FakeKernel.status_body = {
            "ses_busy": {"type": "busy"},
            "ses_idle": {"type": "idle"},
        }
        projected = set(self.client.get(
            f"{self.bridge_url}/api/session/active").json()["data"]["session_ids"])
        self._red("active_must_not_invent_sessions",
                  lambda: self.assertEqual({"ses_busy", "ghost"}, projected))

    def test_red_k2c_must_be_zero(self) -> None:
        status = {"ses_busy": {"type": "busy"}, "ses_idle": {"type": "idle"}}
        _FakeKernel.status_body = status
        _FakeKernel.state_by_sid = {
            "ses_busy": _state_view("ses_busy", "running", active=True),
            "ses_idle": _state_view("ses_idle", "idle", active=False),
        }
        missing = []
        for sid in status:
            response = self.client.get(f"{self.bridge_url}/api/session/{sid}/state")
            if response.status_code != 200:
                missing.append(sid)
        self._red("k2c_must_be_zero", lambda: self.assertTrue(missing))

    # ---- BP-8：缓存可失效 -----------------------------------------------------

    def test_green_cache_is_invalidatable_not_truth(self) -> None:
        _FakeKernel.status_body = {"ses_busy": {"type": "busy"}}
        coalescer = getattr(self.bridge_server, "_read_coalescer", None)
        if coalescer is None:
            self.skipTest("read coalescer 未启用（环境无 TTL 缓存）")
        original_ttl = coalescer._ttl
        original_cache_ttl = bridge._MESSAGE_CACHE_TTL
        try:
            coalescer._ttl = 0.0
            first = self.client.get(f"{self.bridge_url}/api/session/active")
            second = self.client.get(f"{self.bridge_url}/api/session/active")
            self.assertEqual(200, first.status_code, first.text)
            self.assertEqual(200, second.status_code, second.text)
            self.assertEqual("kernel", second.json()["data"]["source"])
            self.assertGreaterEqual(self._request_count("/session/status"), 2,
                                    "TTL=0 后必须重新读核（缓存可失效）")
            _FakeKernel.native_messages = [
                {"message_id": "msg_1", "role": "user", "seq": 1,
                 "created_at_ms": 1760000000000,
                 "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                            "data": {"text": "hi"}}]},
            ]
            bridge._MESSAGE_CACHE_TTL = 0.0
            bridge._message_cache.clear()
            self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
            self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
            self.assertGreaterEqual(self._request_count("/session/ses_x/message"), 2,
                                    "TTL=0 后消息不得复用旧缓存")
        finally:
            coalescer._ttl = original_ttl
            bridge._MESSAGE_CACHE_TTL = original_cache_ttl
        self._green("cache_is_invalidatable_not_truth")

    def test_green_message_cache_cached_at_ms_actual_write(self) -> None:
        """8c：`cached_at_ms` = 实际缓存写入时刻，并用于 TTL 判据/审计。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "user", "seq": 1,
             "created_at_ms": 1760000000000,
             "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                        "data": {"text": "hi"}}]},
        ]
        before_ms = int(time.time() * 1000)
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        after_ms = int(time.time() * 1000)
        self.assertEqual(200, response.status_code, response.text)
        entry = bridge._message_cache.get("ses_x")
        self.assertIsInstance(entry, dict, "缓存条目必须是含 cached_at_ms 的结构")
        cached_at_ms = entry.get("cached_at_ms")
        self.assertIsInstance(cached_at_ms, int)
        self.assertFalse(isinstance(cached_at_ms, bool))
        self.assertGreaterEqual(cached_at_ms, before_ms - 50)
        self.assertLessEqual(cached_at_ms, after_ms + 50)
        self.assertEqual(response.json()["data"], entry.get("data"))
        audit = list(getattr(bridge, "_bp8_cache_audit", []))
        writes = [row for row in audit
                  if row.get("event") == "write" and row.get("session_id") == "ses_x"]
        self.assertTrue(writes, "缓存写入必须留审计记录")
        self.assertEqual(cached_at_ms, writes[-1]["cached_at_ms"])
        self.assertEqual("kernel", writes[-1]["source"])
        # 第二次命中：不重复读核；年龄由实际 cached_at_ms 计算（非请求起始时刻伪造）
        count_before = self._request_count("/session/ses_x/message")
        second = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, second.status_code, second.text)
        self.assertEqual(count_before, self._request_count("/session/ses_x/message"),
                         "TTL 内应命中缓存")
        self.assertEqual(cached_at_ms, bridge._message_cache["ses_x"]["cached_at_ms"],
                         "命中不得改写缓存写入时刻")
        hits = [row for row in list(getattr(bridge, "_bp8_cache_audit", []))
                if row.get("event") == "hit" and row.get("session_id") == "ses_x"]
        self.assertTrue(hits, "缓存命中必须留审计记录")
        self.assertGreaterEqual(hits[-1]["age_ms"], 0)
        self.assertLess(hits[-1]["age_ms"], int(bridge._MESSAGE_CACHE_TTL * 1000) + 1)
        _W14_EVIDENCE["8c_cache"] = {
            "cached_at_ms": cached_at_ms,
            "write_audit": writes[-1],
            "hit_audit": hits[-1],
            "ttl_ms": int(bridge._MESSAGE_CACHE_TTL * 1000),
        }
        self._green("message_cache_cached_at_ms_actual_write")

    def test_green_message_cache_ttl_uses_cached_at_ms(self) -> None:
        """8c：过期判据用 cached_at_ms（篡改到过期 -> 必须重新读核）。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "user", "seq": 1,
             "created_at_ms": 1760000000000,
             "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                        "data": {"text": "hi"}}]},
        ]
        self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        entry = bridge._message_cache["ses_x"]
        stale_ms = int(time.time() * 1000) - int(bridge._MESSAGE_CACHE_TTL * 1000) - 50
        entry["cached_at_ms"] = stale_ms
        count_before = self._request_count("/session/ses_x/message")
        self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(count_before + 1, self._request_count("/session/ses_x/message"),
                         "cached_at_ms 过期后必须重新读核")
        self.assertGreater(bridge._message_cache["ses_x"]["cached_at_ms"], stale_ms)
        self._green("message_cache_ttl_uses_cached_at_ms")

    def test_red_cache_age_faked_from_request_start(self) -> None:
        """8c RED：若实现把未来 cached_at_ms 仍当命中（伪造年龄/恒真），本判据必须红。"""
        _FakeKernel.native_messages = [
            {"message_id": "msg_1", "role": "user", "seq": 1,
             "created_at_ms": 1760000000000,
             "parts": [{"part_id": "p1", "seq": 1, "type": "text",
                        "data": {"text": "hi"}}]},
        ]
        self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        bridge._message_cache["ses_x"]["cached_at_ms"] = int(time.time() * 1000) + 60_000
        count_before = self._request_count("/session/ses_x/message")
        self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self._red("cache_age_faked_from_request_start",
                  lambda: self.assertEqual(
                      count_before, self._request_count("/session/ses_x/message")))

    def test_red_cache_never_refreshes(self) -> None:
        _FakeKernel.status_body = {"ses_busy": {"type": "busy"}}
        coalescer = getattr(self.bridge_server, "_read_coalescer", None)
        if coalescer is None:
            self.skipTest("read coalescer 未启用（环境无 TTL 缓存）")
        original_ttl = coalescer._ttl
        try:
            coalescer._ttl = 0.0
            self.client.get(f"{self.bridge_url}/api/session/active")
            self.client.get(f"{self.bridge_url}/api/session/active")
        finally:
            coalescer._ttl = original_ttl
        count = self._request_count("/session/status")
        self._red("cache_never_refreshes", lambda: self.assertEqual(1, count))

    # ---- BP-8：错误码一致 -----------------------------------------------------

    def test_green_error_code_mapping_consistent(self) -> None:
        cases = [
            (kernel.TerminationError("TX_NOT_FOUND", "nf"), 404, "EUREKA_SESSION_NOT_FOUND"),
            (kernel.TerminationError("TX_SCHEMA_UNSUPPORTED", "schema"), 502,
             "BRIDGE_PROTOCOL_MISMATCH"),
            (kernel.TerminationError("TX_REPLAY_GAP", "gap"), 409, "TX_REPLAY_GAP"),
            (kernel.TerminationError("TX_UNAVAILABLE", "na"), 503, "EUREKA_NOT_READY"),
            (kernel.KernelTimeoutError("timeout"), 504, "BRIDGE_UPSTREAM_TIMEOUT"),
            (kernel.KernelShapeError("shape"), 502, "BRIDGE_PROTOCOL_MISMATCH"),
            (kernel.KernelConnectionError("down"), 503, "BRIDGE_UPSTREAM_UNAVAILABLE"),
            (ValueError("bad"), 400, "EUREKA_BAD_REQUEST"),
        ]
        for exc, status, code in cases:
            got_status, payload = bridge._bp2_map_upstream_error(exc)
            self.assertEqual(status, got_status, type(exc).__name__)
            self.assertEqual(code, payload["error"]["code"], type(exc).__name__)
            self.assertNotIn("unknown error", json.dumps(payload, ensure_ascii=False))
            self.assertIn("retryable", payload["error"])
        # 全局 Last-Event-ID 已支持（R1）：走原生 /api/event 锚点续接（不再 501）。
        response = self.client.get(
            f"{self.bridge_url}/api/event", headers={"Last-Event-ID": "evt_1"}, timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:300])
        self.assertGreaterEqual(self._request_count("/api/event"), 1)
        self._green("error_code_mapping_consistent")

    def test_red_error_maps_to_unknown(self) -> None:
        got_status, payload = bridge._bp2_map_upstream_error(
            kernel.KernelTimeoutError("timeout"))
        self._red("error_maps_to_unknown",
                  lambda: self.assertEqual("UNKNOWN_ERROR", payload["error"]["code"]))

    # ---- BP-8：冲突显式升级 ---------------------------------------------------

    def test_green_compat_native_conflict_escalated(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        forward, extras = tracker.observe(_terminal_event(seq=5))
        self.assertTrue(forward)
        self.assertEqual(1, len(extras))
        self.assertEqual("session.idle", extras[0]["type"])
        # 同 event_id/seq 的 compat idle，但事实字段冲突（reason/confirmed_at）
        conflicting = _confirmed_terminal(
            "ses_x", reason="failed", event_id="evt_term_0005", seq=5,
            confirmed_ms=1760000003000)
        forward2, extras2 = tracker.observe(_compat_idle_frame(terminal=conflicting))
        self.assertFalse(forward2, "冲突事件不得转发")
        self.assertEqual(1, len(extras2))
        frame = extras2[0]
        self.assertEqual("bridge.compat_native_conflict", frame["type"])
        self.assertEqual("BRIDGE_COMPAT_NATIVE_CONFLICT", frame["code"])
        self.assertTrue(frame["conflict"])
        self.assertEqual("not_projected", frame["action"])
        self.assertEqual("current_undecidable", frame["session_state"])
        self.assertEqual("evt_term_0005", frame["first"]["event_id"])
        self.assertEqual("interrupted", frame["first"]["reason"])
        self.assertEqual("failed", frame["current"]["reason"])
        self._green("compat_native_conflict_escalated")

    def test_green_conflict_frame_retains_both_raw_and_native_wins(self) -> None:
        """8d：冲突帧保留 compat/native 双方完整原文，并明确 native/kernel 胜。"""
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5, event_id="evt_term_0005"))
        conflicting = _confirmed_terminal(
            "ses_x", reason="failed", event_id="evt_term_0005", seq=5,
            confirmed_ms=1760000003000)
        _forward, extras = tracker.observe(_compat_idle_frame(terminal=conflicting))
        frame = extras[0]
        self.assertEqual("bridge.compat_native_conflict", frame["type"])
        self.assertEqual("current_undecidable", frame["session_state"])
        self.assertEqual("native", frame["winner"])
        self.assertEqual("kernel", frame["winner_source"])
        self.assertEqual("first", frame["winner_side"])
        self.assertEqual("native_wins", frame["resolution"])
        self.assertEqual("native", frame["first_view"])
        self.assertEqual("compat", frame["current_view"])
        self.assertEqual("session.terminal", frame["first_raw"]["type"])
        self.assertEqual("evt_term_0005", frame["first_raw"]["event_id"])
        self.assertEqual("session.idle", frame["current_raw"]["type"])
        self.assertEqual(5, frame["current_raw"]["seq"])
        # 既有描述符仍保留（向后兼容）
        self.assertEqual("interrupted", frame["first"]["reason"])
        self.assertEqual("failed", frame["current"]["reason"])
        _W14_EVIDENCE["8d_conflict"] = {
            "session_state": frame["session_state"],
            "winner": frame["winner"],
            "winner_source": frame["winner_source"],
            "winner_side": frame["winner_side"],
            "resolution": frame["resolution"],
            "first_view": frame["first_view"],
            "current_view": frame["current_view"],
            "first_raw_type": frame["first_raw"]["type"],
            "current_raw_type": frame["current_raw"]["type"],
        }
        self._green("conflict_frame_retains_both_raw_and_native_wins")

    def test_green_conflict_native_wins_when_native_is_current(self) -> None:
        """8d：native 后到时仍 native/kernel 胜（winner_side=current），语义不翻转。"""
        tracker = bridge._Bp3TerminalTracker()
        first = _confirmed_terminal(
            "ses_x", reason="interrupted", event_id="evt_term_0005", seq=5)
        tracker.observe(_compat_idle_frame(terminal=first))
        native = _terminal_event(seq=5, event_id="evt_term_0005", reason="failed")
        _forward, extras = tracker.observe(native)
        frame = extras[0]
        self.assertEqual("bridge.compat_native_conflict", frame["type"])
        self.assertEqual("current_undecidable", frame["session_state"])
        self.assertEqual("native", frame["winner"])
        self.assertEqual("current", frame["winner_side"])
        self.assertEqual("native_wins", frame["resolution"])
        self.assertEqual("compat", frame["first_view"])
        self.assertEqual("native", frame["current_view"])
        self.assertEqual("session.idle", frame["first_raw"]["type"])
        self.assertEqual("session.terminal", frame["current_raw"]["type"])
        self._green("conflict_native_wins_when_native_is_current")

    def test_red_conflict_frame_drops_raw_payload(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5, event_id="evt_term_0005"))
        conflicting = _confirmed_terminal(
            "ses_x", reason="failed", event_id="evt_term_0005", seq=5,
            confirmed_ms=1760000003000)
        _forward, extras = tracker.observe(_compat_idle_frame(terminal=conflicting))
        frame = extras[0]
        self._red("conflict_frame_drops_raw_payload",
                  lambda: self.assertNotIn("first_raw", frame))

    def test_red_conflict_frame_omits_native_winner(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5, event_id="evt_term_0005"))
        conflicting = _confirmed_terminal(
            "ses_x", reason="failed", event_id="evt_term_0005", seq=5,
            confirmed_ms=1760000003000)
        _forward, extras = tracker.observe(_compat_idle_frame(terminal=conflicting))
        frame = extras[0]
        self._red("conflict_frame_omits_native_winner",
                  lambda: self.assertNotEqual("native", frame.get("winner")))

    def test_green_duplicate_different_event_is_not_conflict(self) -> None:
        bridge._bp4_run_start_seq_record("ses_x", 0)  # 同 run（rs0）重复终止
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5, event_id="evt_term_0005"))
        forward, extras = tracker.observe(
            _terminal_event(seq=6, event_id="evt_term_0006"))
        self.assertFalse(forward)
        self.assertEqual(1, len(extras))
        self.assertEqual("bridge.post_terminal_event", extras[0]["type"])
        self.assertNotEqual("bridge.compat_native_conflict", extras[0]["type"])
        self._green("duplicate_different_event_is_not_conflict")

    def test_green_same_event_identical_is_not_conflict(self) -> None:
        problem = bridge._bp8_terminal_conflict_problem(
            {"event_id": "evt_term_0005", "seq": 5, "reason": "interrupted",
             "confirmed_at": _iso(1760000002400),
             "terminal_event_id": "evt_term_0005"},
            {"event_id": "evt_term_0005", "seq": 5, "reason": "interrupted",
             "confirmed_at": _iso(1760000002400),
             "terminal_event_id": "evt_term_0005"},
        )
        self.assertIsNone(problem)
        self.assertIsNotNone(bridge._bp8_terminal_conflict_problem(
            {"event_id": "evt_term_0005", "seq": 5, "reason": "interrupted",
             "confirmed_at": _iso(1760000002400)},
            {"event_id": "evt_term_0005", "seq": 5, "reason": "failed",
             "confirmed_at": _iso(1760000003000)},
        ))
        self._green("same_event_identical_is_not_conflict")

    def test_red_conflict_must_escalate(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5))
        conflicting = _confirmed_terminal(
            "ses_x", reason="failed", event_id="evt_term_0005", seq=5,
            confirmed_ms=1760000003000)
        _forward, extras = tracker.observe(_compat_idle_frame(terminal=conflicting))
        self._red("conflict_must_escalate",
                  lambda: self.assertNotEqual(
                      "bridge.compat_native_conflict", extras[0]["type"]))

    def test_green_ablation_conflict_helper_is_load_bearing(self) -> None:
        """消融（手法 7）：摘掉 _bp8_terminal_conflict_problem -> 回退 post_terminal。"""
        conflicting = _confirmed_terminal(
            "ses_x", reason="failed", event_id="evt_term_0005", seq=5,
            confirmed_ms=1760000003000)
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5))
        with mock.patch.object(
                bridge, "_bp8_terminal_conflict_problem", new=lambda *_: None):
            forward, extras = tracker.observe(_compat_idle_frame(terminal=conflicting))
        self.assertFalse(forward)
        self.assertEqual("bridge.post_terminal_event", extras[0]["type"])
        tracker2 = bridge._Bp3TerminalTracker()
        tracker2.observe(_terminal_event(seq=5))
        _forward2, extras2 = tracker2.observe(_compat_idle_frame(terminal=conflicting))
        self.assertEqual("bridge.compat_native_conflict", extras2[0]["type"])
        self._green("ablation_conflict_helper_is_load_bearing")

    # ---- BP-8：无第二表静态扫描 ----------------------------------------------

    _HARD_RULES = [
        ("H1_sqlite", re.compile(r"\bsqlite3\b")),
        ("H2_create_table", re.compile(r"\bCREATE\s+TABLE\b", re.I)),
        ("H3_insert", re.compile(r"\bINSERT\s+INTO\b", re.I)),
        ("H4_busy_sessions", re.compile(r"\bbusy_sessions\b")),
        ("H5_terminal_store",
         re.compile(r"\bterminal_(?:table|db|store|ledger|registry)\b")),
        ("H6_confirmed_true_assign",
         re.compile(r"terminal_confirmed[\"']?\]?\s*=\s*True\b")),
    ]

    @classmethod
    def _scan_second_truth(cls, text: str) -> list:
        hits = []
        for index, line in enumerate(text.splitlines(), 1):
            for rule_id, rx in cls._HARD_RULES:
                if rx.search(line):
                    hits.append({"id": rule_id, "line": index,
                                 "text": line.strip()[:160]})
        return hits

    def test_green_no_second_truth_table_in_bridge(self) -> None:
        with open(_BRIDGE_SOURCE, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        # 器械自检：扫的确实是桥文件（含 _message_cache 软设施）
        self.assertIn("_message_cache", text)
        hits = self._scan_second_truth(text)
        self.assertEqual([], hits, f"桥源码疑似第二真相：{hits[:5]}")
        self._green("no_second_truth_table_in_bridge")

    def test_red_static_scan_detects_synthetic_truth(self) -> None:
        synthetic = (
            "import sqlite3\n"
            "conn = sqlite3.connect('bridge_truth.db')\n"
            "cur.execute('INSERT INTO terminal_events VALUES (1)')\n"
            "busy_sessions.add(sid)\n"
            "state['terminal_confirmed'] = True\n"
        )
        hits = self._scan_second_truth(synthetic)
        ids = {hit["id"] for hit in hits}
        self.assertTrue(
            ids >= {"H1_sqlite", "H3_insert", "H4_busy_sessions",
                    "H6_confirmed_true_assign"},
            "器械自检：扫描器必须命中全部硬规则（否则 RED 无区分力）")
        self._red("static_scan_detects_synthetic_truth",
                  lambda: self.assertEqual([], hits))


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
    _AUDIT_HISTORY.clear()
    _W14_EVIDENCE.clear()
    # 代码级整轮墙（failsafe）：F40 亦设 120s case 墙；此处防装置自锁（§4.13 v46）。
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
        "fake_kernel_requests": list(_AUDIT_HISTORY),
        "message_cache_entries": {
            sid: {"cached_at_ms": entry.get("cached_at_ms"),
                  "data_count": len(entry.get("data") or [])}
            for sid, entry in bridge._message_cache.items()
            if isinstance(entry, dict)
        },
        "bp8_cache_audit": list(getattr(bridge, "_bp8_cache_audit", [])),
        "w14_evidence": dict(_W14_EVIDENCE),
        "instrument_self_check": {
            "status_request_seen": any(item["path"] == "/session/status"
                                       for item in _AUDIT_HISTORY),
            "state_request_seen": any(item["path"].endswith("/state")
                                      for item in _AUDIT_HISTORY),
            "message_request_seen": any(item["path"].endswith("/message")
                                        for item in _AUDIT_HISTORY),
            "live_event_request_seen": any(item["path"] == "/api/event"
                                           for item in _AUDIT_HISTORY),
            "scan_target_has_message_cache": "_message_cache" in open(
                _BRIDGE_SOURCE, encoding="utf-8", errors="replace").read(),
        },
        "undecidable": [
            {
                "id": "S3",
                "proposition": "active.observed_at_ms/stale 真实缓存年龄语义",
                "reason": "离线装置未独立测量 read-coalescer 时间戳；stale 恒 false 仅因 TTL 内读取",
                "verdict": "UNDECIDABLE",
                "handoff": "INT / 通道 B",
            },
            {
                "id": "S4",
                "proposition": "真实核 terminal→idle / terminal 的 status.type 表示（是否短暂 busy / 报 terminal 还是 idle）",
                "reason": "无 live / 不重启共享核桥；未观测。桥 active set 忠实等于核 busy 谓词（type != idle）",
                "verdict": "UNDECIDABLE",
                "handoff": "INT / 通道 B；如核报 type=terminal 需 adapter owner 裁决（本叶禁写 adapter）",
            },
            {
                "id": "7b_ended_text_spec_divergence",
                "proposition": "spec §3.3.1 / FC-BP-7 7b 要求 ended 不带全文；现行 adapter 在 ended 承载最终全文",
                "reason": "adapter `u0_kernel_adapter.py:2152-2158` 为 time.end 帧生成 ended(text=全文)，桥只透传；本叶禁写 adapter，旧消费者是否忽略 ended.text 未在真实 cherry 验证",
                "verdict": "UNDECIDABLE",
                "handoff": "adapter owner（TX）/ PL 裁决口径；INT 真实旧消费者回归",
            },
            {
                "id": "7d_model_native_resolved",
                "proposition": "原生消息兼容数组的 `model` 键（旧消费者 `record.model.id`）",
                "reason": "BP7D-MODEL：源为 readmodel `query.py:212,223`/`projector.py:1119`（`data.model`，assistant 为 str）；桥 compat 已 additive 补 `{\"id\": model}` / dict 原样；legacy 五键另证",
                "verdict": "PROVEN_OFFLINE (bridge compat)",
                "handoff": "INT / 通道 B：真实核消息 model 字段端到端（含 provider 语义）仍属 INT",
            },
            {
                "id": "8d_conflict_runtime_reachability",
                "proposition": "冲突升级在真实 TX-MAP 单发路径上的运行期可达性",
                "reason": "TX-MAP 单一 compat 输出使 adapter 先抑制 post-terminal；桥侧冲突升级为防御性（legacy/异常生产者可达），无 live",
                "verdict": "UNDECIDABLE",
                "handoff": "INT / 通道 B",
            },
        ],
    }
    with open(os.path.join(_OUT_DIR, "bp78_assertions.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    _parse_out_arg()
    unittest.main(verbosity=2)
