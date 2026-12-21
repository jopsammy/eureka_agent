# -*- coding: utf-8 -*-
"""用户消息撤回（rewind）桥端点自测（进程内起服 + mock 核；不依赖真实核 / CUI / dev 实例）。

覆盖（spec U5 / checklist W2）：
1. 路由落点：rewind 只追加独立 `_REWIND_ROUTES`；`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 15
   冻结表不动（add-only 红线）；
2. 内核 200 + URSL receipt（artifact=ok）-> 桥 200 顶层 receipt、session leg ok、
   artifact 腿取自 URSL、verdict=complete、不包 data；
3. 内核 200 + URSL blocked / 503 -> artifact 腿 blocked、verdict=partial（不得 complete）；
4. 内核 409 BUSY / 404 -> 200 `eureka.undo.blocked/1`（无 receipt）；
5. 404 无内核码（旧版无端点）-> 503 `rewind_executor_unavailable`；
6. 非最后 user 消息 -> artifact skipped、verdict=partial、不调用 URSL；
7. 红先证反事实：artifact skipped/blocked 时 verdict ≠ complete；
8. 缺 before_message_id -> 400 EUREKA_BAD_REQUEST。

写边界：本文件仅属 `模块0_核适配层/**`（W2 叶可新增测试文件）。不起 dev / 共享核 / 桥。
"""

import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from unittest import mock

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


# ---- mock 内核（承载 GET 历史 + POST rewind） -------------------------------------


class _MockRewindKernel(BaseHTTPRequestHandler):
    """mock prokaryon：GET /session/:sid/message（原生对象方言）+ POST /session/:sid/rewind。"""

    protocol_version = "HTTP/1.1"
    MESSAGES: list = []
    REWIND_STATUS: int = 200
    REWIND_BODY: Any = None
    calls: list = []

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003 - 覆写
        pass

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = (self.path or "").split("?", 1)[0]
        _MockRewindKernel.calls.append({"method": "GET", "path": self.path})
        if path.endswith("/message"):
            # /session/<sid>/message -> sid = 第 3 段
            parts = path.strip("/").split("/")
            sid = parts[1] if len(parts) >= 2 else ""
            self._send_json(
                200,
                {
                    "session_id": sid,
                    "messages": list(_MockRewindKernel.MESSAGES),
                    "next_cursor": None,
                },
            )
            return
        if path == "/session/status":
            self._send_json(200, {})
            return
        self._send_json(404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "mock 404"})

    def do_POST(self) -> None:
        path = (self.path or "").split("?", 1)[0]
        _MockRewindKernel.calls.append({"method": "POST", "path": self.path})
        # keep-alive（HTTP/1.1）：必须排空请求体，否则残余字节会污染下一个请求行。
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        if length > 0:
            self.rfile.read(length)
        if path.endswith("/rewind"):
            body = _MockRewindKernel.REWIND_BODY
            if body is None:
                body = {}
            self._send_json(_MockRewindKernel.REWIND_STATUS, body)
            return
        self._send_json(
            404, {"error": {"code": "EUREKA_ROUTE_NOT_FOUND", "message": "mock 404"}}
        )


def _start_server(handler_cls: type) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _msg(mid: str, role: str, seq: int) -> dict:
    return {
        "message_id": mid,
        "role": role,
        "seq": seq,
        "created_at_ms": seq * 1000,
        "parts": [],
    }


def _kernel_rewind_ok(before_seq: int, removed_events: int = 2) -> dict:
    return {
        "ok": True,
        "session_id": "ses_rw",
        "before_seq": before_seq,
        "removed_events": removed_events,
        "new_head_seq": before_seq - 1,
    }


def _ursl_receipt(artifact_status: str = "ok") -> dict:
    return {
        "v": "eureka.undo.receipt/1",
        "receipt_id": "rcpt_ursl_fixed",
        "request_id": "req_ursl",
        "legs": {
            "session": {"applied": ["s1"], "conflict": [], "skipped": [], "status": "ok"},
            "artifact": {
                "applied": ["a.txt"] if artifact_status == "ok" else [],
                "conflict": [],
                "skipped": [],
                "status": artifact_status,
            },
        },
        "verdict": "complete" if artifact_status == "ok" else "partial",
    }


def _ursl_blocked(reason: str = "no_safe_checkpoint") -> dict:
    return {
        "v": "eureka.undo.blocked/1",
        "request_id": "req_ursl",
        "session_id": "ses_rw",
        "status": "blocked",
        "reason": reason,
        "evidence": {"profile": "undo"},
        "ts": "2026-12-09T00:00:00Z",
    }


# ---- 测试基类 ---------------------------------------------------------------------


class _RewindTestCase(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    kernel_url = ""
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls.kernel_server = _start_server(_MockRewindKernel)
        cls.kernel_url = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_BASE_URL = cls.kernel_url
        kernel.KERNEL_TRANSPORT = None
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
        kernel.KERNEL_BASE_URL = cls._old_base_url
        kernel.KERNEL_TRANSPORT = cls._old_transport

    def setUp(self) -> None:
        _MockRewindKernel.MESSAGES = []
        _MockRewindKernel.REWIND_STATUS = 200
        _MockRewindKernel.REWIND_BODY = None
        _MockRewindKernel.calls.clear()

    def _post(self, sid: str, payload: dict) -> httpx.Response:
        return self.client.post(
            f"{self.bridge_url}/api/session/{sid}/rewind", json=payload
        )

    def _last_user_messages(self, target_mid: str, is_last: bool) -> list:
        """构造历史：target 为最后一条 user（is_last=True）或其后仍有 user（False）。"""
        if is_last:
            return [
                _msg("msg_1", "user", 1),
                _msg("msg_2", "assistant", 2),
                _msg(target_mid, "user", 3),
            ]
        return [
            _msg(target_mid, "user", 1),
            _msg("msg_2", "assistant", 2),
            _msg("msg_4", "user", 4),
        ]


# ---- 1. 路由落点（add-only） -------------------------------------------------------


class TestRewindRoutePlacement(unittest.TestCase):
    def test_route_add_only_and_frozen_tables_untouched(self) -> None:
        routes = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._ROUTES]
        bp2 = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._BP2_NATIVE_ROUTES]
        rewind = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._REWIND_ROUTES]
        self.assertEqual(len(routes), 42, "_ROUTES 冻结 42 条不得变动")
        self.assertEqual(len(bp2), 15, "_BP2_NATIVE_ROUTES 冻结 15 条不得变动")
        self.assertEqual(
            rewind,
            [
                (
                    "POST",
                    r"^/api/session/(?P<sid>[^/]+)/rewind$",
                    "_handle_session_rewind",
                )
            ],
        )
        self.assertNotIn(
            r"^/api/session/(?P<sid>[^/]+)/rewind$",
            {p for _m, p, _h in routes},
            "rewind 不得混入 _ROUTES 冻结表",
        )


# ---- 2. 内核 200 + URSL receipt ---------------------------------------------------


class TestRewindReceipt(_RewindTestCase):
    def test_kernel_ok_and_ursl_receipt_complete(self) -> None:
        _MockRewindKernel.MESSAGES = self._last_user_messages("msg_3", is_last=True)
        _MockRewindKernel.REWIND_STATUS = 200
        _MockRewindKernel.REWIND_BODY = _kernel_rewind_ok(before_seq=3, removed_events=2)
        urls_receipt = _ursl_receipt("ok")
        with mock.patch.object(
            bridge._gb2, "handle_ursl", return_value=(200, urls_receipt)
        ) as patched:
            resp = self._post("ses_rw", {"before_message_id": "msg_3", "request_id": "req_a"})
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.receipt/1", body)
        self.assertNotIn("data", body, "rewind 收据必须是顶层对象（不包 data）")
        self.assertEqual(body["legs"]["session"]["status"], "ok")
        self.assertEqual(
            body["legs"]["artifact"], urls_receipt["legs"]["artifact"],
            "artifact 腿必须取自 URSL receipt",
        )
        self.assertEqual(body["verdict"], "complete")
        # D1：target.root / new_ref.root 必须是非空稳定串（空串会被渲染层 asString 判 null）
        self.assertEqual(body["target"]["seq"], 3)
        self.assertEqual(body["target"]["coverage"], "complete")
        self.assertTrue(body["target"]["root"], "target.root 不得为空串（D1）")
        self.assertEqual(body["target"]["root"], "ses_rw")
        self.assertTrue(body["new_ref"]["root"], "new_ref.root 不得为空串")
        self.assertEqual(body["new_ref"]["seq"], 2)
        # D2：顶层 coverage 存在；artifact=ok 时 skipped/residuals 为空
        self.assertEqual(body["coverage"], "complete")
        self.assertEqual(body["skipped"], [])
        self.assertEqual(body["residuals"], [])
        self.assertEqual(body["status"], "applied")
        self.assertEqual(body["request_id"], "req_a")
        # URSL intent 形状（kind=turn / scope.kind=turn）
        patched.assert_called_once()
        action, sid, intent = patched.call_args.args
        self.assertEqual(action, "undo")
        self.assertEqual(sid, "ses_rw")
        self.assertEqual(intent["v"], "eureka.undo.intent/1")
        self.assertEqual(intent["kind"], "turn")
        self.assertEqual(intent["scope"], {"kind": "turn", "ref": None, "paths": None})
        self.assertEqual(intent["session_id"], "ses_rw")

    def test_kernel_ok_and_ursl_blocked_is_partial(self) -> None:
        _MockRewindKernel.MESSAGES = self._last_user_messages("msg_3", is_last=True)
        _MockRewindKernel.REWIND_BODY = _kernel_rewind_ok(before_seq=3)
        with mock.patch.object(
            bridge._gb2, "handle_ursl", return_value=(200, _ursl_blocked("no_safe_checkpoint"))
        ):
            resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body["v"], "eureka.undo.receipt/1")
        self.assertEqual(body["legs"]["artifact"]["status"], "blocked")
        self.assertEqual(body["verdict"], "partial")
        self.assertNotEqual(body["verdict"], "complete", "artifact blocked 不得 complete")
        # D2：artifact blocked 的诚实原因在顶层 skipped + residuals 可见（不改变 verdict）。
        self.assertEqual(body["coverage"], "complete")
        self.assertTrue(body["target"]["root"], "target.root 不得为空串（D1）")
        self.assertEqual(len(body["skipped"]), 1, body["skipped"])
        self.assertEqual(body["skipped"][0]["path"], "artifact")
        self.assertEqual(body["skipped"][0]["leg"], "artifact")
        self.assertEqual(body["skipped"][0]["reason"], "no_safe_checkpoint")
        self.assertEqual(len(body["residuals"]), 1, body["residuals"])
        residual = body["residuals"][0]
        self.assertEqual(residual["kind"], "OBS")
        self.assertEqual(residual["disposition"], "IN_SCOPE_UNRESOLVED")
        self.assertEqual(residual["ref"], "artifact")
        self.assertIn("no_safe_checkpoint", residual["description"])
        self.assertFalse(residual["compensable"])

    def test_kernel_ok_and_ursl_503_is_partial(self) -> None:
        _MockRewindKernel.MESSAGES = self._last_user_messages("msg_3", is_last=True)
        _MockRewindKernel.REWIND_BODY = _kernel_rewind_ok(before_seq=3)
        with mock.patch.object(
            bridge._gb2,
            "handle_ursl",
            return_value=(503, {"error": {"code": "ursl_executor_unavailable"}}),
        ):
            resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body["legs"]["artifact"]["status"], "blocked")
        self.assertEqual(body["verdict"], "partial")
        self.assertNotEqual(body["verdict"], "complete")
        # D2：503 blocked 同样在顶层 skipped/residuals 可见。
        self.assertEqual(body["skipped"][0]["reason"], "ursl_executor_unavailable")
        self.assertEqual(body["residuals"][0]["ref"], "artifact")


# ---- 3. 内核失败映射（blocked，无 receipt） ----------------------------------------


class TestRewindKernelFailure(_RewindTestCase):
    def test_kernel_409_busy_maps_to_blocked(self) -> None:
        _MockRewindKernel.REWIND_STATUS = 409
        _MockRewindKernel.REWIND_BODY = {
            "error": {"code": "EUREKA_REWIND_BUSY", "message": "busy"}
        }
        with mock.patch.object(
            bridge._gb2, "handle_ursl", side_effect=AssertionError("不得调用 URSL")
        ):
            resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.blocked/1", body)
        self.assertEqual(body["status"], "blocked")
        self.assertEqual(body["reason"], "write_locked")
        self.assertNotEqual(body.get("v"), "eureka.undo.receipt/1", "不得假 200 receipt")

    def test_kernel_409_forbidden_maps_to_blocked(self) -> None:
        _MockRewindKernel.REWIND_STATUS = 409
        _MockRewindKernel.REWIND_BODY = {
            "error": {"code": "EUREKA_REWIND_FORBIDDEN_TARGET", "message": "forbidden"}
        }
        resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.blocked/1")
        self.assertEqual(body["reason"], "no_action_target")

    def test_kernel_404_session_not_found_maps_to_blocked(self) -> None:
        _MockRewindKernel.REWIND_STATUS = 404
        _MockRewindKernel.REWIND_BODY = {
            "error": {"code": "EUREKA_SESSION_NOT_FOUND", "message": "not found"}
        }
        resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.blocked/1")
        self.assertEqual(body["reason"], "no_previous_turn")
        self.assertNotIn("receipt_id", body)

    def test_kernel_404_without_kernel_code_is_503_unavailable(self) -> None:
        # 旧版内核无 rewind 端点：404 但无 EUREKA_* 码 -> 执行器不可用（不得假 blocked）。
        _MockRewindKernel.REWIND_STATUS = 404
        _MockRewindKernel.REWIND_BODY = {"message": "route not found"}
        resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 503, resp.text)
        body = resp.json()
        self.assertEqual(body["error"]["code"], "rewind_executor_unavailable")

    def test_missing_before_message_id_is_400(self) -> None:
        resp = self._post("ses_rw", {"request_id": "req_x"})
        self.assertEqual(resp.status_code, 400, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "EUREKA_BAD_REQUEST")

    def test_kernel_400_maps_to_bridge_400(self) -> None:
        # D5：内核 EUREKA_BAD_REQUEST（目标非法）-> 桥 400（不再落 500），不产 receipt。
        _MockRewindKernel.REWIND_STATUS = 400
        _MockRewindKernel.REWIND_BODY = {
            "error": {"code": "EUREKA_BAD_REQUEST", "message": "before_message_id 不是 user 消息"}
        }
        with mock.patch.object(
            bridge._gb2, "handle_ursl", side_effect=AssertionError("不得调用 URSL")
        ):
            resp = self._post("ses_rw", {"before_message_id": "msg_3"})
        self.assertEqual(resp.status_code, 400, resp.text)
        body = resp.json()
        self.assertEqual(body["error"]["code"], "EUREKA_BAD_REQUEST")
        self.assertIn("不是 user 消息", body["error"]["message"])
        self.assertNotIn("v", body, "400 不得产 receipt")


# ---- 4. 非最后 user 消息：artifact skipped，不调用 URSL ----------------------------


class TestRewindNonLastUser(_RewindTestCase):
    def test_non_last_user_artifact_skipped_partial(self) -> None:
        _MockRewindKernel.MESSAGES = self._last_user_messages("msg_1", is_last=False)
        _MockRewindKernel.REWIND_BODY = _kernel_rewind_ok(before_seq=1, removed_events=3)
        with mock.patch.object(
            bridge._gb2, "handle_ursl", side_effect=AssertionError("非最后 user 不得调用 URSL")
        ) as patched:
            resp = self._post("ses_rw", {"before_message_id": "msg_1"})
        self.assertEqual(resp.status_code, 200, resp.text)
        patched.assert_not_called()
        body = resp.json()
        self.assertEqual(body["v"], "eureka.undo.receipt/1")
        artifact = body["legs"]["artifact"]
        self.assertEqual(artifact["status"], "skipped")
        self.assertEqual(artifact["skipped"][0]["reason"], "artifact_leg_unresolved")
        self.assertEqual(body["verdict"], "partial")
        self.assertNotEqual(body["verdict"], "complete", "非最后 user 的消息撤回不得 complete")
        # D1 + D2：target.root 非空；artifact skipped 在顶层 skipped/residuals 可见。
        self.assertTrue(body["target"]["root"], "target.root 不得为空串（D1）")
        self.assertEqual(body["coverage"], "complete")
        self.assertEqual(body["skipped"][0]["reason"], "artifact_leg_unresolved")
        self.assertEqual(body["skipped"][0]["path"], "artifact")
        self.assertEqual(body["residuals"][0]["ref"], "artifact")
        self.assertEqual(body["residuals"][0]["kind"], "OBS")


# ---- 5. 红先证反事实：skipped/blocked 不得 complete --------------------------------


class TestRewindVerdictHonesty(unittest.TestCase):
    def test_counterfactual_skipped_artifact_must_not_be_complete(self) -> None:
        # 正向判据
        self.assertEqual(bridge._rewind_verdict(True, "ok"), "complete")
        self.assertEqual(bridge._rewind_verdict(True, "not_required"), "complete")
        self.assertEqual(bridge._rewind_verdict(True, "skipped"), "partial")
        self.assertEqual(bridge._rewind_verdict(True, "blocked"), "partial")
        # 反事实：若实现把 skipped 误判为 complete，下列断言会失败（红先证）。
        self.assertNotEqual(
            bridge._rewind_verdict(True, "skipped"), "complete",
            "artifact skipped 时 verdict 不得 complete（spec U5 / G-U5）",
        )
        self.assertNotEqual(
            bridge._rewind_verdict(True, "blocked"), "complete",
            "artifact blocked 时 verdict 不得 complete",
        )


if __name__ == "__main__":
    unittest.main()
