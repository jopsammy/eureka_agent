# -*- coding: utf-8 -*-
"""BP-4（F701-a W17 / I-1=1C）`run_start_seq` 桥侧生产填充自测（红先证 + 器械自检）。

写面：仅本测试文件 + `test_reports/f701a/bp/bp_runseq_w17_20261117/**` 证据；
不写产品/public/adapter。装置：本地 ephemeral fake 核 + in-process 桥（随机端口），
不绑定 8770/4096、不启 dev/live、不重启共享核/桥。

契约语义（public `session_state_view` / `terminal_view` 1.1.0，Geass 落盘）：
  - `run_start_seq` = 当前 run 开始时该 session 的事件 seq（与 `terminal_view.seq` 同域）；
  - `null` = 无 prompt 历史 / 起点不可判定，**不得当 0**；新 prompt = 新 run（覆盖）。

覆盖：
  G1 首次 prompt 前捕获 `/state.last_event_seq`(=7) -> `/state` 顶层与 terminal 同为 7；
  G2 第二个 prompt（核 seq 12）-> 覆盖为 12（旧值不沿用）；
  G3 无 prompt 历史 -> 显式 `null`（非 0）；
  G4 prompt 前 `/state` 失败 -> `null` 且 prompt 仍 200（捕获失败不阻断）；
  G5 `last_event_seq` 缺失 -> `state_seq` 回退 / 两者皆缺 -> `None`（单元级）；
  G6 map 有界（10000）+ reset 清理。

`G5` 为单元级：adapter 原生 `/state` 校验强制 `last_event_seq` 为 int，HTTP 层
无法构造「两者皆缺」视图；故该分支只在桥内 helper 上钉（不冒充 HTTP 绿）。
"""

import json
import os
import re
import sys
import threading
import time
import unittest
from unittest import mock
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

_PUBLIC_TERMINAL = os.path.join(
    os.path.dirname(os.path.dirname(_MODULE_ROOT)), "public", "schema", "terminal")
_SCHEMA_CACHE: dict = {}
_OUT_DIR = ""
_REDGREEN: dict = {"green": [], "red": [], "red_results": []}
_WATCHDOG: Optional[threading.Timer] = None
OBSERVED: dict = {}
AUDIT_ALL: list = []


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


def _state_view(sid: str, *, last_event_seq: Optional[int] = 7,
                state_seq: int = 3) -> dict:
    return {
        "schema_version": "1.0.0",
        "session_id": sid,
        "state_seq": state_seq,
        "state": "idle",
        "active": False,
        "active_executor": None,
        "last_event_seq": last_event_seq,
        "last_event_id": None,
        "terminal": _empty_terminal(sid),
        "terminal_confirmed": False,
        "accepted_at": None,
        "confirmed_at": None,
        "fencing_token": 2,
        "lease_valid": False,
        "unavailable_reason": None,
        "source": "kernel",
        "stale": False,
        "observed_at": _iso(),
    }


# ---- fake 核（只按核契约供数据；不镜像桥实现） --------------------------------------


class _FakeKernel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    audit: list = []
    state_body: dict = {}
    state_status: int = 200
    state_fail_once: bool = False
    prompt_status: int = 204

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _record(self) -> dict:
        parsed = urlsplit(self.path)
        item = {
            "method": self.command,
            "path": parsed.path,
            "query": {k: v[0] for k, v in parse_qs(parsed.query).items() if v},
        }
        _FakeKernel.audit.append(item)
        AUDIT_ALL.append(dict(item))
        return item

    def _read_body(self) -> Any:
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            return None
        if length <= 0:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            return None

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._record()
        path = urlsplit(self.path).path
        match = re.match(r"^/session/([^/]+)/state$", path)
        if match:
            if _FakeKernel.state_fail_once:
                _FakeKernel.state_fail_once = False
                self._send_json(500, {"error": "fake kernel state boom"})
                return
            self._send_json(_FakeKernel.state_status, _FakeKernel.state_body)
            return
        if path == "/session/status":
            self._send_json(200, [])
            return
        match = re.match(r"^/session/([^/]+)/message$", path)
        if match:
            self._send_json(200, {
                "session_id": match.group(1), "messages": [], "next_cursor": None})
            return
        if re.match(r"^/session/[^/]+$", path):
            self._send_json(200, {"id": path.rsplit("/", 1)[-1]})
            return
        self._send_json(404, {"error": "fake kernel 404"})

    def do_POST(self) -> None:
        self._read_body()
        self._record()
        path = urlsplit(self.path).path
        if re.match(r"^/session/[^/]+/prompt_async$", path):
            status = _FakeKernel.prompt_status
            if status == 204:
                self.send_response(204)
                self.end_headers()
                return
            self._send_json(status, {"error": "fake prompt failure"})
            return
        self._send_json(404, {"error": "fake kernel 404"})


class TestBridgeRunStartSeq(unittest.TestCase):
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
        kernel.MAX_RECONNECT_ATTEMPTS = 1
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
        _FakeKernel.audit.clear()
        _FakeKernel.state_body = _state_view("ses_x", last_event_seq=7)
        _FakeKernel.state_status = 200
        _FakeKernel.state_fail_once = False
        _FakeKernel.prompt_status = 204
        reset = getattr(bridge, "_bp4_run_start_seq_reset", None)
        if reset is not None:
            reset()
        coalescer = getattr(self.bridge_server, "_read_coalescer", None)
        if coalescer is not None:
            coalescer.clear()
        bridge._message_cache.clear()
        # b7 兜底轮询与 HSG 注入不属本判据面：替身化以隔离（不镜像被测实现）。
        self._patches = [
            unittest.mock.patch.object(bridge, "_b7_register_prompt_turn",
                                       side_effect=lambda sid: "tok_bp4"),
            unittest.mock.patch.object(bridge, "_b7_start_prompt_poll",
                                       side_effect=lambda sid, token: None),
            unittest.mock.patch.object(bridge._hsg_signal, "prepare_prompt",
                                       side_effect=lambda sid, text: (text, [])),
        ]
        for patch in self._patches:
            patch.start()

    def tearDown(self) -> None:
        for patch in reversed(self._patches):
            patch.stop()

    # ---- 工具 ----------------------------------------------------------------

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

    def _prompt(self, sid: str = "ses_x") -> "httpx.Response":
        return self.client.post(
            f"{self.bridge_url}/api/session/{sid}/prompt",
            json={"prompt": {"text": "hello"}})

    def _state(self, sid: str = "ses_x") -> dict:
        response = self.client.get(f"{self.bridge_url}/api/session/{sid}/state")
        self.assertEqual(200, response.status_code, response.text)
        return response.json()["data"]

    def _request_count(self, path: str, method: str = "GET") -> int:
        return sum(1 for item in _FakeKernel.audit
                   if item["method"] == method and item["path"] == path)

    def _validate_state_schema(self, payload: dict) -> None:
        try:
            import jsonschema
        except ImportError:  # pragma: no cover —— 契约测试环境应有 jsonschema
            self.skipTest("jsonschema 不可用")
        if not _SCHEMA_CACHE:
            with open(os.path.join(_PUBLIC_TERMINAL, "session_state_view.schema.json"),
                      encoding="utf-8") as handle:
                _SCHEMA_CACHE["state"] = json.load(handle)
            with open(os.path.join(_PUBLIC_TERMINAL, "terminal_view.schema.json"),
                      encoding="utf-8") as handle:
                _SCHEMA_CACHE["terminal"] = json.load(handle)
        store = {
            _SCHEMA_CACHE["state"]["$id"]: _SCHEMA_CACHE["state"],
            _SCHEMA_CACHE["terminal"]["$id"]: _SCHEMA_CACHE["terminal"],
        }
        resolver = jsonschema.RefResolver.from_schema(_SCHEMA_CACHE["state"], store=store)
        jsonschema.Draft7Validator(_SCHEMA_CACHE["state"], resolver=resolver).validate(payload)

    # ---- G1：首次 prompt 捕获并双位暴露 ---------------------------------------

    def test_green_prompt_captures_and_exposes_run_start_seq(self) -> None:
        response = self._prompt("ses_x")
        self.assertEqual(200, response.status_code, response.text)
        view = self._state("ses_x")
        self.assertIn("run_start_seq", view)
        self.assertEqual(7, view["run_start_seq"])
        self.assertIsInstance(view["run_start_seq"], int)
        self.assertIn("run_start_seq", view["terminal"])
        self.assertEqual(7, view["terminal"]["run_start_seq"])
        self._validate_state_schema(view)
        # 器械自检：观测动作确实发生（prompt 命中 + state 至少两次：capture + 读取）
        self.assertGreaterEqual(self._request_count("/session/ses_x/prompt_async", "POST"), 1)
        self.assertGreaterEqual(self._request_count("/session/ses_x/state", "GET"), 2)
        OBSERVED["g1"] = {"run_start_seq": view["run_start_seq"],
                          "terminal_run_start_seq": view["terminal"]["run_start_seq"],
                          "state_requests": self._request_count("/session/ses_x/state"),
                          "prompt_requests":
                              self._request_count("/session/ses_x/prompt_async", "POST")}
        # 判据非恒真：错误期望必须 AssertionError
        self._red("g1_wrong_seq_must_red",
                  lambda: self.assertEqual(99, view["run_start_seq"]))
        self._red("g1_run_seq_absent_would_red",
                  lambda: self.assertIn("run_start_seq", {"terminal": view["terminal"]}))
        self._green("g1_prompt_captures_run_start_seq")

    # ---- G2：新 prompt 覆盖旧值 ---------------------------------------------

    def test_green_new_prompt_overwrites_old_run_start_seq(self) -> None:
        self.assertEqual(200, self._prompt("ses_x").status_code)
        self.assertEqual(7, self._state("ses_x")["run_start_seq"])
        _FakeKernel.state_body = _state_view("ses_x", last_event_seq=12)
        self.assertEqual(200, self._prompt("ses_x").status_code)
        view = self._state("ses_x")
        self.assertEqual(12, view["run_start_seq"])
        self.assertEqual(12, view["terminal"]["run_start_seq"])
        self._validate_state_schema(view)
        OBSERVED["g2"] = {"after_second_prompt": view["run_start_seq"]}
        self._red("g2_stale_value_must_red",
                  lambda: self.assertEqual(7, view["run_start_seq"]))
        self._green("g2_new_prompt_overwrites")

    # ---- G3：无 prompt 历史 -> null（不得当 0） ------------------------------

    def test_green_no_prompt_history_is_null_not_zero(self) -> None:
        view = self._state("ses_x")
        self.assertIn("run_start_seq", view)
        self.assertIsNone(view["run_start_seq"])
        self.assertIsNone(view["terminal"]["run_start_seq"])
        self._validate_state_schema(view)
        OBSERVED["g3"] = {"run_start_seq": view["run_start_seq"]}
        self._red("g3_zero_must_red",
                  lambda: self.assertEqual(0, view["run_start_seq"]))
        self._green("g3_unknown_null_not_zero")

    # ---- G4：捕获失败 -> null 且 prompt 仍成功 -------------------------------

    def test_green_capture_failure_null_but_prompt_succeeds(self) -> None:
        _FakeKernel.state_fail_once = True
        response = self._prompt("ses_x")
        self.assertEqual(200, response.status_code, response.text)
        # 核当前报告 seq=7，但 capture 失败已记 unknown：不得事后补填/伪造 0。
        _FakeKernel.state_body = _state_view("ses_x", last_event_seq=7)
        view = self._state("ses_x")
        self.assertIsNone(view["run_start_seq"])
        self.assertIsNone(view["terminal"]["run_start_seq"])
        self._validate_state_schema(view)
        OBSERVED["g4"] = {"run_start_seq": view["run_start_seq"],
                          "prompt_status": response.status_code,
                          "state_failed_before_prompt": True}
        self._red("g4_fill_from_later_state_must_red",
                  lambda: self.assertEqual(7, view["run_start_seq"]))
        self._green("g4_capture_failure_null_prompt_ok")

    # ---- G5：seq 取值优先级（单元级） ---------------------------------------

    def test_green_state_seq_fallback_priority(self) -> None:
        pick = getattr(bridge, "_bp4_state_seq_value")
        self.assertEqual(7, pick({"last_event_seq": 7, "state_seq": 3}))
        self.assertEqual(3, pick({"last_event_seq": None, "state_seq": 3}))
        self.assertEqual(3, pick({"state_seq": 3}))
        self.assertIsNone(pick({"last_event_seq": None, "state_seq": None}))
        self.assertIsNone(pick({}))
        self.assertEqual(1, pick({"last_event_seq": True, "state_seq": 1}))
        self.assertIsNone(pick({"last_event_seq": True}))
        self.assertIsNone(pick({"last_event_seq": -1, "state_seq": -2}))
        self.assertIsNone(pick(None))
        OBSERVED["g5"] = {"unit_level": True,
                          "priority": "last_event_seq > state_seq > None"}
        self._red("g5_zero_fallback_must_red",
                  lambda: self.assertEqual(0, pick({"last_event_seq": 7})))
        self._green("g5_state_seq_fallback")

    # ---- G6：有界 map + reset ------------------------------------------------

    def test_green_map_bounded_and_reset(self) -> None:
        record = getattr(bridge, "_bp4_run_start_seq_record")
        getter = getattr(bridge, "_bp4_run_start_seq_get")
        record("ses_a", 7)
        self.assertEqual(7, getter("ses_a"))
        record("ses_a", None)
        self.assertIsNone(getter("ses_a"))  # None 覆盖旧值（旧值不沿用）
        limit = 10000
        for index in range(limit + 1):
            record(f"ses_bulk_{index}", index)
        internal = bridge._bp4_run_start_seq
        self.assertLessEqual(len(internal), limit)
        self.assertNotIn("ses_bulk_0", internal)  # 最旧被清理
        self.assertIn(f"ses_bulk_{limit}", internal)
        # 判据非恒真：按同一 dict 断言「无界」形态必须 AssertionError（reset 前）。
        self._red("g6_unbounded_would_red",
                  lambda: self.assertLess(len(internal), 2))
        bridge._bp4_run_start_seq_reset()
        self.assertEqual(0, len(bridge._bp4_run_start_seq))
        OBSERVED["g6"] = {"bounded_max": limit,
                          "evicted_oldest": True,
                          "reset_clears": True}
        self._green("g6_map_bounded_and_reset")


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
        "observed": dict(OBSERVED),
        "fake_kernel_requests": list(AUDIT_ALL),
        "instrument_self_check": {
            "state_request_seen": any(item["path"].endswith("/state")
                                      for item in AUDIT_ALL),
            "prompt_request_seen": any(item["path"].endswith("/prompt_async")
                                       for item in AUDIT_ALL),
        },
    }
    with open(os.path.join(_OUT_DIR, "bp4_runseq_assertions.json"), "w",
              encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    _parse_out_arg()
    unittest.main(verbosity=2)
