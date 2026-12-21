# -*- coding: utf-8 -*-
"""GB2 Wave3 · 产品查询端点接线自测（进程内起服 + mock 核；不依赖真实核 / CUI / dev 实例）。

覆盖（组级契约 §2.2）：
1. 路由落点：新路由**只**追加 `_BP2_NATIVE_ROUTES`，`_ROUTES` 42 条不动（add-only 红线）；
2. undo / recovery：200 **顶层** receipt（不包 data）、诚实 blocked、400 形状错误、
   503 madoka_inactive、503 ursl_executor_unavailable；
3. idempotency：`/api/idempotency` + alias `/api/capability/ledger`，rows 剔除 response、
   tombstone 不出现、过滤/limit/非法 limit；
4. children：由核 `/session` 的 parentID 派生、分页、截断、完整枚举才 404、形状漂移 502、
   上游错误 503；
5. HSG anchor：未接线 503 `hsg_not_ready`、接线后 200 透传、数据源抛错 503。

运行：经 F40 唯一入口适配器（见变更档 §测试结果）。
"""

import json
import os
import sys
import tempfile
import threading
import time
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
import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
import 模块0_核适配层.u0_gb2_endpoints as gb2  # noqa: E402
import 模块0_核适配层.u0_hsg_signal as hsg_signal  # noqa: E402
from 模块3_控制面闸门 import madoka_state  # noqa: E402
from 模块3_控制面闸门.undo_semantics import UrsLBridgeRouter  # noqa: E402
from 模块14_崔判官系统.cui.api import ControlServer, create_runtime  # noqa: E402


# ---- mock 核（只承载 children 派生所需的 GET /session） -----------------------------


class _MockKernelHandler(BaseHTTPRequestHandler):
    """mock prokaryon：`GET /session` 返回分页方言 {sessions, next_cursor}。"""

    protocol_version = "HTTP/1.1"
    #: 顺序消费的页（每页 = 响应 body）；空列表 = {sessions: [], next_cursor: None}
    SESSION_PAGES: list[dict] = []
    #: 非 None -> 该页直接以该 HTTP 状态返回错误
    STATUS_OVERRIDE: Optional[int] = None
    #: 非 None -> 直接返回该形状（用于形状漂移 502）
    SHAPE_OVERRIDE: Any = None
    calls: list[dict] = []

    def log_message(self, fmt: str, *args: Any) -> None:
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
        _MockKernelHandler.calls.append({"method": "GET", "path": self.path})
        if path == "/session":
            if _MockKernelHandler.STATUS_OVERRIDE is not None:
                self._send_json(
                    _MockKernelHandler.STATUS_OVERRIDE,
                    {"code": "MOCK_ERROR", "message": "mock upstream failure"},
                )
                return
            if _MockKernelHandler.SHAPE_OVERRIDE is not None:
                self._send_json(200, _MockKernelHandler.SHAPE_OVERRIDE)
                return
            pages = _MockKernelHandler.SESSION_PAGES
            page = pages.pop(0) if pages else {"sessions": [], "next_cursor": None}
            self._send_json(200, page)
            return
        if path == "/session/status":
            self._send_json(200, {})
            return
        self._send_json(404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "mock 404"})


def _start_server(handler_cls: type) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# ---- URSL 测试视图 / 执行器（真实 DTO 合同，非伪造语义层） --------------------------

#: 能编译出 UndoPlan 的最小真实视图（head/checkpoints/changes/turns 字段均按 dto 合同）。
_URSL_VIEW = {
    "head": {"seq": 2, "root": "root_b", "branch_id": "main", "coverage": "complete"},
    "checkpoints": [
        {
            "seq": 1,
            "root": "root_a",
            "branch_id": "main",
            "parents": [],
            "coverage": "complete",
            "covered": ["a.txt"],
        },
        {
            "seq": 2,
            "root": "root_b",
            "branch_id": "main",
            "parents": ["root_a"],
            "coverage": "complete",
            "covered": ["a.txt"],
        },
    ],
    "changes": [
        {
            "seq": 2,
            "root": "root_b",
            "object_ref": "a.txt",
            "capability": "revert",
            "effect": "reversible",
            "leg": "session",
            "action_id": "act_1",
            "turn_id": "t1",
        }
    ],
    "objects": {},
    "turns": [{"turn_id": "t1", "start_seq": 1, "end_seq": 2, "checkpoint_seq": 1}],
    "receipts": {},
}

#: 无 turns/changes 的诚实视图（compile_intent 自然产出 BlockedOutcome）。
_URSL_EMPTY_VIEW = {
    "head": {"seq": 1, "root": "root_a", "branch_id": "main", "coverage": "complete"},
    "checkpoints": [
        {"seq": 1, "root": "root_a", "branch_id": "main", "parents": [], "coverage": "complete"}
    ],
    "changes": [],
    "objects": {},
    "turns": [],
    "receipts": {},
}


def _undo_intent(session_id: str, request_id: str = "req_undo_1") -> dict:
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": session_id,
        "kind": "action",
        "scope": {"kind": "turn", "ref": None, "paths": None},
        "policy": {
            "version": "ursl.policy/1",
            "mode": "in_place",
            "allow_partial": False,
            "confirmation": "none",
            "priority": "normal",
            "max_latency_ms": 0,
        },
    }


def _checkpoint_intent(
    session_id: str, seq: int, root: str, request_id: str = "req_cp_1"
) -> dict:
    """`scope.kind="checkpoint"` + 真实 {seq, root}（不依赖 changes/turns）。"""
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": session_id,
        "kind": "action",
        "scope": {"kind": "checkpoint", "ref": {"seq": int(seq), "root": str(root)}, "paths": None},
        "policy": {
            "version": "ursl.policy/1",
            "mode": "in_place",
            "allow_partial": False,
            "confirmation": "none",
            "priority": "normal",
            "max_latency_ms": 0,
        },
    }


def _publish_fixture_checkpoint(workspace: str, data_dir: str) -> dict:
    """在 tmp workspace / tmp CUI data dir（fs backend）真实发布一个 checkpoint。"""
    runtime = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
    try:
        ref = runtime.checkpoint(trigger_id="gb2-fixture", coverage="complete")
    finally:
        runtime.close()
    return {"seq": int(ref.seq), "root": str(ref.root)}


def _lock_holder_pid(data_dir: str) -> Optional[int]:
    """读 `<data-dir>/lock.json` 的 holder pid；文件不存在 -> None（= 未被持有）。"""
    path = os.path.join(data_dir, "lock.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
    except (OSError, ValueError):
        return -1
    try:
        return int(payload.get("pid", -1))
    except (TypeError, ValueError):
        return -1


def _recovery_intent(session_id: str, request_id: str = "req_rec_1") -> dict:
    return {
        "v": "eureka.recovery.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": session_id,
        "reason": "operator",
        "authority": "human",
        "target": "last_safe",
        "quarantine": False,
        "policy": {"version": "ursl.policy/1", "allow_partial": False, "rto_target_ms": None},
    }


class _RecordingExecutor:
    def __init__(self) -> None:
        self.requests: list[dict] = []

    def __call__(self, request):
        self.requests.append(dict(request))
        paths = sorted(
            set(request.get("plan", {}).get("legs", {}).get("session") or [])
            | set(request.get("plan", {}).get("legs", {}).get("artifact") or [])
        )
        return {
            "status": "applied",
            "ts": "2026-11-18T00:00:00Z",
            "verify_passed": True,
            "legs": {
                "session": {
                    "applied": [
                        p
                        for p in paths
                        if p in (request.get("plan", {}).get("legs", {}).get("session") or [])
                    ],
                    "conflict": [],
                    "skipped": [],
                    "status": "ok",
                },
                "artifact": {
                    "applied": [
                        p
                        for p in paths
                        if p in (request.get("plan", {}).get("legs", {}).get("artifact") or [])
                    ],
                    "conflict": [],
                    "skipped": [],
                    "status": "ok",
                },
            },
            "residuals": [],
        }


# ---- 测试基类 ---------------------------------------------------------------------


class _Gb2TestCase(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    kernel_url = ""
    bridge_url = ""
    _tmpdir = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls._tmpdir = tempfile.mkdtemp(prefix="gb2endpoints_")
        # madoka 状态隔离：env 指向临时文件，reset 只影响临时路径（不碰产品状态文件）。
        cls._old_madoka_env = {
            "EUREKA_MADOKA_STATE_PATH": os.environ.get("EUREKA_MADOKA_STATE_PATH"),
            "EUREKA_MADOKA_AUDIT_PATH": os.environ.get("EUREKA_MADOKA_AUDIT_PATH"),
        }
        os.environ["EUREKA_MADOKA_STATE_PATH"] = os.path.join(cls._tmpdir, "madoka_state.json")
        os.environ["EUREKA_MADOKA_AUDIT_PATH"] = os.path.join(cls._tmpdir, "madoka_events.jsonl")
        madoka_state.reset_for_test()
        # ledger 隔离（env 覆盖 + 清缓存）
        cls._old_ledger_env = os.environ.get("EUREKA_CAPABILITY_LEDGER_PATH")
        cls._ledger_path = os.path.join(cls._tmpdir, "capability_ledger.jsonl")
        ledger.reset_for_tests(cls._ledger_path)
        # mock 核 + 桥
        cls.kernel_server = _start_server(_MockKernelHandler)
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
        # 恢复 env（不 reset_for_test：避免删除产品侧真实状态文件）
        for key, value in cls._old_madoka_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if cls._old_ledger_env is None:
            os.environ.pop("EUREKA_CAPABILITY_LEDGER_PATH", None)
        else:
            os.environ["EUREKA_CAPABILITY_LEDGER_PATH"] = cls._old_ledger_env
        ledger.reset_cache()
        gb2.reset_for_tests()

    def setUp(self) -> None:
        _MockKernelHandler.SESSION_PAGES = []
        _MockKernelHandler.STATUS_OVERRIDE = None
        _MockKernelHandler.SHAPE_OVERRIDE = None
        _MockKernelHandler.calls.clear()
        gb2.reset_for_tests()

    def tearDown(self) -> None:
        gb2.reset_for_tests()


# ---- 1. 路由落点（add-only 红线） --------------------------------------------------


class TestGb2RoutePlacement(unittest.TestCase):
    def test_new_routes_only_in_bp2_native_list(self) -> None:
        routes = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._ROUTES]
        bp2 = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._BP2_NATIVE_ROUTES]
        self.assertEqual(len(routes), 42, "_ROUTES 条数变化（test_u0_blackbox 冻结 42 条）")
        new_paths = {
            "undo": r"^/api/session/(?P<sid>[^/]+)/undo$",
            "recovery": r"^/api/session/(?P<sid>[^/]+)/recovery$",
            "idempotency": r"^/api/idempotency$",
            "capability_ledger": r"^/api/capability/ledger$",
            "children": r"^/api/session/(?P<sid>[^/]+)/children$",
            "hsg_anchor": r"^/api/hsg/anchor$",
        }
        for name, pattern in new_paths.items():
            self.assertNotIn(
                pattern, {p for _m, p, _h in routes}, f"{name} 不得追加进 _ROUTES"
            )
            self.assertIn(
                pattern, {p for _m, p, _h in bp2}, f"{name} 必须追加进 _BP2_NATIVE_ROUTES"
            )
        # 快照更新（add-only）：2 既有 + 6 gb2 + 7 后续新增（3 hsg: injection/segment,
        # snapshot, pending；1 session 列表；3 files: GET/POST/DELETE）。_ROUTES 仍冻结 42。
        self.assertEqual(len(bp2), 15, "_BP2_NATIVE_ROUTES 现为 2 既有 + 6 gb2 + 7 add-only")


# ---- 2. undo / recovery ----------------------------------------------------------


class TestGb2UndoRecovery(_Gb2TestCase):
    def _inject(self, view: dict) -> _RecordingExecutor:
        executor = _RecordingExecutor()
        router = UrsLBridgeRouter(
            executor=executor,
            view_provider=lambda _sid: view,
            id_factory=lambda prefix: f"{prefix}_fixed",
        )
        gb2.set_composition_for_tests(router)
        return executor

    def test_undo_receipt_is_top_level_without_data_wrapper(self) -> None:
        executor = self._inject(_URSL_VIEW)
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_gb2_undo/undo",
            json=_undo_intent("ses_gb2_undo"),
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.receipt/1", body)
        self.assertNotIn("data", body, "undo 响应不得包 data（渲染层优先读顶层 v）")
        self.assertEqual(len(executor.requests), 1, "执行器必须被真实调用一次")

    def test_recovery_receipt_is_top_level(self) -> None:
        self._inject(_URSL_VIEW)
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_gb2_rec/recovery",
            json=_recovery_intent("ses_gb2_rec"),
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.recovery.receipt/1", body)
        self.assertNotIn("data", body)

    def test_undo_without_turns_returns_honest_blocked(self) -> None:
        executor = self._inject(_URSL_EMPTY_VIEW)
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_gb2_empty/undo",
            json=_undo_intent("ses_gb2_empty"),
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.blocked/1", body)
        self.assertEqual(body.get("reason"), "no_previous_turn", body)
        self.assertEqual(executor.requests, [], "blocked 不得触发执行器（不伪造 applied）")

    def test_real_cui_composition_empty_dag_returns_blocked(self) -> None:
        """真实组合根（memory backend + 空 DAG）：200 诚实 blocked（非 503、非假收据）。"""
        gb2.reset_for_tests()
        try:
            with mock.patch.dict(
                os.environ,
                {
                    "EUREKA_URSL_BACKEND": "memory",
                    "EUREKA_URSL_WORKSPACE": self._tmpdir,
                },
            ):
                resp = self.client.post(
                    f"{self.bridge_url}/api/session/ses_gb2_real/undo",
                    json=_undo_intent("ses_gb2_real"),
                )
        finally:
            gb2.reset_for_tests()
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.blocked/1", body)
        self.assertEqual(body.get("reason"), "no_previous_turn", body)

    def test_undo_madoka_off_returns_503(self) -> None:
        self._inject(_URSL_VIEW)
        with mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=False):
            resp = self.client.post(
                f"{self.bridge_url}/api/session/ses_gb2_off/undo",
                json=_undo_intent("ses_gb2_off"),
            )
        self.assertEqual(resp.status_code, 503, resp.text)
        error = resp.json().get("error") or {}
        self.assertEqual(error.get("code"), "madoka_inactive", error)
        self.assertEqual(error.get("capability"), "ursl-undo", error)

    def test_undo_executor_unavailable_returns_503(self) -> None:
        # 非法 backend -> CUI runtime 创建失败 -> UrslUnavailable -> 503（不伪 200）
        with mock.patch.dict(os.environ, {"EUREKA_URSL_BACKEND": "no-such-backend"}):
            resp = self.client.post(
                f"{self.bridge_url}/api/session/ses_gb2_noexec/undo",
                json=_undo_intent("ses_gb2_noexec"),
            )
        self.assertEqual(resp.status_code, 503, resp.text)
        error = resp.json().get("error") or {}
        self.assertEqual(error.get("code"), "ursl_executor_unavailable", error)
        self.assertIn("detail", error)

    def test_recovery_executor_unavailable_returns_503(self) -> None:
        with mock.patch.dict(os.environ, {"EUREKA_URSL_BACKEND": "no-such-backend"}):
            resp = self.client.post(
                f"{self.bridge_url}/api/session/ses_gb2_noexec/recovery",
                json=_recovery_intent("ses_gb2_noexec"),
            )
        self.assertEqual(resp.status_code, 503, resp.text)
        self.assertEqual(
            (resp.json().get("error") or {}).get("code"), "ursl_executor_unavailable"
        )

    def test_undo_malformed_envelope_returns_400(self) -> None:
        self._inject(_URSL_VIEW)
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_gb2_bad/undo", json={"bogus": True}
        )
        self.assertEqual(resp.status_code, 400, resp.text)
        self.assertIsInstance(resp.json().get("error"), str, resp.text)

    def test_undo_non_json_body_returns_400(self) -> None:
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_gb2_bad/undo",
            content=b"not-json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status_code, 400, resp.text)
        self.assertIsInstance(resp.json().get("error"), str, resp.text)


# ---- 3. idempotency ---------------------------------------------------------------


class TestGb2Idempotency(_Gb2TestCase):
    def _seed(self) -> None:
        ledger.reset_for_tests(self._ledger_path)
        ledger.record(
            "cap.fork:ses_a:req_1",
            "fork",
            {"id": "ses_child_1", "agent": "eureka"},
            request_id="req_1",
            session_id="ses_a",
            resource_ids=["ses_child_1"],
        )
        ledger.record(
            "cap.compact:ses_b:req_2",
            "compact",
            {"id": "ses_b", "summary": "secret-text"},
            request_id="req_2",
            session_id="ses_b",
            resource_ids=["ses_b"],
        )
        ledger.record(
            "cap.fork:ses_c:req_3",
            "fork",
            {"id": "ses_child_3"},
            request_id="req_3",
            session_id="ses_c",
            resource_ids=["ses_child_3"],
        )
        ledger.invalidate("cap.fork:ses_c:req_3", reason="test_tombstone")

    def test_projection_strips_response_and_excludes_tombstones(self) -> None:
        self._seed()
        resp = self.client.get(f"{self.bridge_url}/api/idempotency")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["ledger_path"], self._ledger_path)
        keys = {row["key"] for row in data["rows"]}
        self.assertEqual(keys, {"cap.fork:ses_a:req_1", "cap.compact:ses_b:req_2"})
        self.assertEqual(data["count"], 2)
        for row in data["rows"]:
            self.assertNotIn("response", row, "rows 必须剔除 response（体积 + 隐私）")
            self.assertIn("resource_ids", row)
        self.assertTrue(data["key_derivation"]["available"], data["key_derivation"])
        self.assertEqual(len(data["key_derivation"]["capabilities"]), 12)

    def test_filters_and_limits(self) -> None:
        self._seed()
        only_fork = self.client.get(f"{self.bridge_url}/api/idempotency?capability=fork")
        self.assertEqual(only_fork.status_code, 200, only_fork.text)
        self.assertEqual(only_fork.json()["data"]["count"], 1)
        by_session = self.client.get(
            f"{self.bridge_url}/api/idempotency?session_id=ses_b"
        )
        self.assertEqual(by_session.json()["data"]["rows"][0]["key"], "cap.compact:ses_b:req_2")
        by_key = self.client.get(
            f"{self.bridge_url}/api/idempotency?key=cap.fork:ses_a:req_1"
        )
        self.assertEqual(by_key.json()["data"]["count"], 1)
        limited = self.client.get(f"{self.bridge_url}/api/idempotency?limit=1")
        self.assertEqual(limited.json()["data"]["count"], 1)

    def test_illegal_limit_returns_400(self) -> None:
        for value in ("0", "501", "abc", "-3"):
            resp = self.client.get(f"{self.bridge_url}/api/idempotency?limit={value}")
            self.assertEqual(resp.status_code, 400, f"limit={value} -> {resp.text}")
            self.assertEqual(
                (resp.json().get("error") or {}).get("code"), "EUREKA_BAD_REQUEST"
            )

    def test_alias_capability_ledger_same_payload(self) -> None:
        self._seed()
        direct = self.client.get(f"{self.bridge_url}/api/idempotency").json()["data"]
        alias = self.client.get(f"{self.bridge_url}/api/capability/ledger").json()["data"]
        self.assertEqual(direct, alias)


# ---- 4. children ------------------------------------------------------------------


class TestGb2Children(_Gb2TestCase):
    def test_children_derived_from_parent_id(self) -> None:
        _MockKernelHandler.SESSION_PAGES = [
            {
                "sessions": [
                    {"session_id": "ses_root", "parentID": None, "agent": "eureka"},
                    {"session_id": "ses_c1", "parentID": "ses_root", "agent": "eureka"},
                    {"session_id": "ses_c2", "parentID": "ses_root", "agent": "homura"},
                    {"session_id": "ses_other", "parentID": "ses_zzz", "agent": "eureka"},
                ],
                "next_cursor": None,
            }
        ]
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_root/children")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["session_id"], "ses_root")
        self.assertEqual(data["count"], 2)
        self.assertEqual({c["session_id"] for c in data["children"]}, {"ses_c1", "ses_c2"})
        self.assertTrue(data["target_found"])
        self.assertFalse(data["truncated"])
        self.assertEqual(data["source"], "kernel:/session")

    def test_unknown_sid_returns_404_only_when_enumeration_complete(self) -> None:
        _MockKernelHandler.SESSION_PAGES = [
            {"sessions": [{"session_id": "ses_root", "parentID": None}], "next_cursor": None}
        ]
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_missing/children")
        self.assertEqual(resp.status_code, 404, resp.text)
        self.assertEqual(
            (resp.json().get("error") or {}).get("code"), "EUREKA_SESSION_NOT_FOUND"
        )

    def test_pagination_walks_all_pages(self) -> None:
        _MockKernelHandler.SESSION_PAGES = [
            {
                "sessions": [{"session_id": "ses_root", "parentID": None}],
                "next_cursor": "c1",
            },
            {
                "sessions": [{"session_id": "ses_c9", "parentID": "ses_root"}],
                "next_cursor": None,
            },
        ]
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_root/children")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["children"][0]["session_id"], "ses_c9")
        self.assertFalse(data["truncated"])

    def test_truncated_when_page_cap_reached_never_404(self) -> None:
        _MockKernelHandler.SESSION_PAGES = [
            {"sessions": [{"session_id": f"ses_p{i}", "parentID": None}], "next_cursor": f"c{i}"}
            for i in range(gb2.CHILDREN_MAX_PAGES)
        ]
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_nowhere/children")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertTrue(data["truncated"])
        self.assertFalse(data["target_found"], "截断时 target_found 只表达已枚举范围")

    def test_shape_mismatch_returns_502(self) -> None:
        # 裸数组（legacy 方言）不是 prokaryon 契约 -> 502，不得解析成空数组
        _MockKernelHandler.SHAPE_OVERRIDE = [{"session_id": "ses_root"}]
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_root/children")
        self.assertEqual(resp.status_code, 502, resp.text)
        self.assertEqual(
            (resp.json().get("error") or {}).get("code"), "BRIDGE_PROTOCOL_MISMATCH"
        )

    def test_upstream_error_maps_to_503(self) -> None:
        _MockKernelHandler.STATUS_OVERRIDE = 500
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_root/children")
        self.assertEqual(resp.status_code, 503, resp.text)
        self.assertEqual(
            (resp.json().get("error") or {}).get("code"), "BRIDGE_UPSTREAM_UNAVAILABLE"
        )


# ---- 5. HSG anchor ----------------------------------------------------------------


class TestGb2HsgAnchor(_Gb2TestCase):
    def test_not_wired_returns_503_hsg_not_ready(self) -> None:
        with mock.patch.object(hsg_signal, "anchor_snapshot", None, create=True):
            resp = self.client.get(f"{self.bridge_url}/api/hsg/anchor")
        self.assertEqual(resp.status_code, 503, resp.text)
        error = resp.json().get("error") or {}
        self.assertEqual(error.get("code"), "hsg_not_ready", error)
        self.assertEqual(error.get("status"), "on_hold_hsg", error)
        self.assertEqual(error.get("capability"), "hsg.anchor", error)
        self.assertIn("message", error)

    def test_wired_snapshot_passes_through(self) -> None:
        seen: list[Any] = []

        def _fake_snapshot(session_id=None):
            seen.append(session_id)
            return {"seq": 7, "root": "root_x"}

        with mock.patch.object(hsg_signal, "anchor_snapshot", _fake_snapshot, create=True):
            resp = self.client.get(
                f"{self.bridge_url}/api/hsg/anchor?session_id=ses_hsg"
            )
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(resp.json()["data"], {"seq": 7, "root": "root_x"})
        self.assertEqual(seen, ["ses_hsg"])

    def test_snapshot_failure_returns_503_not_fake_200(self) -> None:
        def _boom(session_id=None):
            raise RuntimeError("hsg store down")

        with mock.patch.object(hsg_signal, "anchor_snapshot", _boom, create=True):
            resp = self.client.get(f"{self.bridge_url}/api/hsg/anchor")
        self.assertEqual(resp.status_code, 503, resp.text)
        self.assertEqual(
            (resp.json().get("error") or {}).get("code"), "hsg_anchor_unavailable"
        )


# ---- 6. L-1：CUI 写锁 = 请求作用域（不得长期持有） ---------------------------------


class TestGb2LockScope(_Gb2TestCase):
    """判据：请求返回后 `<data-dir>/lock.json` 不由桥进程持有；空闲期不持锁。"""

    def _prepare(self, tag: str) -> tuple[str, str, dict]:
        base = os.path.join(self._tmpdir, f"lock_{tag}")
        workspace = os.path.join(base, "ws")
        data_dir = os.path.join(base, "cui")
        os.makedirs(workspace, exist_ok=True)
        ref = _publish_fixture_checkpoint(workspace, data_dir)
        return workspace, data_dir, ref

    def _env(self, workspace: str, data_dir: str) -> dict:
        return {
            "EUREKA_URSL_WORKSPACE": workspace,
            "EUREKA_CUI_DATA_DIR": data_dir,
            "EUREKA_URSL_BACKEND": "fs",
        }

    def test_request_scope_releases_lock_and_second_request_works(self) -> None:
        workspace, data_dir, ref = self._prepare("a")
        with mock.patch.dict(os.environ, self._env(workspace, data_dir)):
            gb2.reset_for_tests()
            first = self.client.post(
                f"{self.bridge_url}/api/session/ses_lock_a/undo",
                json=_checkpoint_intent("ses_lock_a", ref["seq"], ref["root"], "req_lock_a1"),
            )
            holder_after_first = _lock_holder_pid(data_dir)
            second = self.client.post(
                f"{self.bridge_url}/api/session/ses_lock_a/undo",
                json=_checkpoint_intent("ses_lock_a", ref["seq"], ref["root"], "req_lock_a2"),
            )
            holder_after_second = _lock_holder_pid(data_dir)
            gb2.reset_for_tests()

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        for label, holder in (("1st", holder_after_first), ("2nd", holder_after_second)):
            self.assertFalse(
                holder is not None and holder == os.getpid(),
                f"{label} undo 后桥进程仍持有 CUI 写锁（holder_pid={holder}）",
            )
        # 最强证据：外部 runtime 能立刻重新拿到写锁（说明桥不持锁）
        probe = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
        try:
            self.assertFalse(probe.write_locked, "桥请求结束后外部 CUI 写者仍被降级为 read-only")
        finally:
            probe.close()

    def test_second_request_after_router_reset_replays_from_journal(self) -> None:
        """请求作用域不丢幂等重放：新 runtime 从 journal 回放 `undo_execution`。"""
        workspace, data_dir, ref = self._prepare("b")
        intent = _checkpoint_intent("ses_lock_b", ref["seq"], ref["root"], "req_lock_b1")
        with mock.patch.dict(os.environ, self._env(workspace, data_dir)):
            gb2.reset_for_tests()
            first = self.client.post(
                f"{self.bridge_url}/api/session/ses_lock_b/undo", json=intent
            )
            first_body = first.json()
            # 丢弃进程内 router/ReceiptIndex（模拟桥重启后的新实例）
            gb2.reset_for_tests()
            second = self.client.post(
                f"{self.bridge_url}/api/session/ses_lock_b/undo", json=intent
            )
            second_body = second.json()
            gb2.reset_for_tests()

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first_body.get("v"), "eureka.undo.receipt/1", first_body)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second_body.get("v"), "eureka.undo.receipt/1", second_body)
        self.assertEqual(
            second_body.get("status"),
            "noop",
            f"第二次（新 runtime）应经 journal 回放为 noop，实际 {second_body.get('status')!r}",
        )
        self.assertEqual(first_body.get("request_intent_key"), second_body.get("request_intent_key"))

    def test_other_writer_lock_yields_honest_blocked_write_locked(self) -> None:
        """他者持锁 -> runtime 只读 -> 执行器返回 blocked(write_locked)，200 诚实 blocked。"""
        workspace, data_dir, ref = self._prepare("c")
        holder = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
        try:
            self.assertFalse(holder.write_locked, "fixture 未能取得写锁")
            with mock.patch.dict(os.environ, self._env(workspace, data_dir)):
                gb2.reset_for_tests()
                resp = self.client.post(
                    f"{self.bridge_url}/api/session/ses_lock_c/undo",
                    json=_checkpoint_intent("ses_lock_c", ref["seq"], ref["root"], "req_lock_c1"),
                )
                gb2.reset_for_tests()
        finally:
            holder.close()

        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.blocked/1", body)
        self.assertEqual(body.get("reason"), "write_locked", body)


# ---- 7. L-2：真实收据全链（真实发布 checkpoint + checkpoint 作用域） -----------------


class TestGb2RealReceipt(_Gb2TestCase):
    def _prepare(self, tag: str) -> tuple[str, str, dict]:
        base = os.path.join(self._tmpdir, f"receipt_{tag}")
        workspace = os.path.join(base, "ws")
        data_dir = os.path.join(base, "cui")
        os.makedirs(workspace, exist_ok=True)
        ref = _publish_fixture_checkpoint(workspace, data_dir)
        return workspace, data_dir, ref

    def test_undo_checkpoint_scope_returns_real_receipt(self) -> None:
        workspace, data_dir, ref = self._prepare("undo")
        env = {
            "EUREKA_URSL_WORKSPACE": workspace,
            "EUREKA_CUI_DATA_DIR": data_dir,
            "EUREKA_URSL_BACKEND": "fs",
        }
        calls: list[dict] = []
        original_undo = ControlServer.undo

        def _counting_undo(control_self, request, **kwargs):
            calls.append(dict(request))
            return original_undo(control_self, request, **kwargs)

        with mock.patch.dict(os.environ, env):
            gb2.reset_for_tests()
            with mock.patch.object(ControlServer, "undo", _counting_undo):
                resp = self.client.post(
                    f"{self.bridge_url}/api/session/ses_real_undo/undo",
                    json=_checkpoint_intent(
                        "ses_real_undo", ref["seq"], ref["root"], "req_real_undo_1"
                    ),
                )
            holder = _lock_holder_pid(data_dir)
            gb2.reset_for_tests()

        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body.get("v"), "eureka.undo.receipt/1", body)
        self.assertNotIn("data", body)
        self.assertIn("status", body)
        self.assertIn("verdict", body)
        target = body.get("target") or {}
        self.assertEqual(target.get("seq"), ref["seq"], body)
        self.assertEqual(target.get("root"), ref["root"], body)
        self.assertEqual(len(calls), 1, "ControlServer.undo 必须被真实调用一次")
        self.assertFalse(
            holder is not None and holder == os.getpid(), "undo 后仍持有 CUI 写锁"
        )

    def test_recovery_returns_real_receipt(self) -> None:
        workspace, data_dir, ref = self._prepare("recovery")
        env = {
            "EUREKA_URSL_WORKSPACE": workspace,
            "EUREKA_CUI_DATA_DIR": data_dir,
            "EUREKA_URSL_BACKEND": "fs",
        }
        calls: list[dict] = []
        original_recovery = ControlServer.recovery

        def _counting_recovery(control_self, request, **kwargs):
            calls.append(dict(request))
            return original_recovery(control_self, request, **kwargs)

        with mock.patch.dict(os.environ, env):
            gb2.reset_for_tests()
            with mock.patch.object(ControlServer, "recovery", _counting_recovery):
                resp = self.client.post(
                    f"{self.bridge_url}/api/session/ses_real_rec/recovery",
                    json=_recovery_intent("ses_real_rec", "req_real_rec_1"),
                )
            holder = _lock_holder_pid(data_dir)
            gb2.reset_for_tests()

        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        # 夹具下 compile_recovery 能产出真实 RecoveryPlan -> 收据（非 blocked）。
        self.assertEqual(body.get("v"), "eureka.recovery.receipt/1", body)
        self.assertIn("status", body)
        self.assertIn("verdict", body)
        self.assertEqual(len(calls), 1, "ControlServer.recovery 必须被真实调用一次")
        self.assertFalse(
            holder is not None and holder == os.getpid(), "recovery 后仍持有 CUI 写锁"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
