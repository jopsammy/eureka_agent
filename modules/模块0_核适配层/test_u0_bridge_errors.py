# -*- coding: utf-8 -*-
"""U0 桥接历史端点错误语义套件（D-T9B-1 止血，2026-09-27）。

变更文档：.trae/documents/20260927_模块0_桥历史端点核不可达错误语义.md。
缺陷台账：ledger/20 D-T9B-1（阻断级）——桥历史端点在核异常时可返回 200-empty，
被 cherry 三值消费语义误判 confirmed-empty（允许清空本地）= E3 桥侧复辟。

钉住的消费方契约（200-empty 唯二合法来源 = 核双源原始确证空）：
- R1 投影过滤为空（新 API 有真实消息但全部不可投影）-> 必须 502，禁 200-empty；
- R2 旧 API 形状漂移（无 data list）-> 必须 502，禁 200-empty；
- R3 缓存陈旧空（TTL 窗口内核死亡）-> 必须 502，禁 200-empty；
- G1 双源确证空 -> 200 + 空数组（confirmed-empty 语义保持可清空）；
- G2 核不可达 / 会话未知（404）-> 502（既有行为钉）；
- G3 正常非空路径逐字段不变（既有行为钉）。

mock 手法（popper-sword-coding 手法 #5）：桩核按核真实应答形状生成载荷——
未知会话 404 / 空会话 200 [] 与 {"data":[]}/非空 {info,parts} 数组均由
2026-09-27 活核只读探针标定（ses_bogus_probe_t9b2b / ses_f20aa3143ffeqFfh4Tdqej9B0u）。
窗口常量：本套件无新增时间窗；R3 在既有 _MESSAGE_CACHE_TTL=5.0s 窗口内即时完成
（不 sleep）；连接拒绝底噪沿用既有经验值（Windows ~2s），客户端超时 15s。

运行方式：在模块目录下执行 `python test_u0_bridge_errors.py`。
"""

import json
import os
import re
import socket
import sys
import threading
import time
import unittest
from typing import Any, Optional
from unittest import mock

import httpx

# 以包方式导入（保证 u0 包内相对导入正常）：注入 modules/ 与模块目录到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import test_u0_http_bridge as th  # noqa: E402  # 复用既有 mock 核 harness（手法 #7 同基线）


class _ErrMockKernelHandler(th._MockKernelHandler):
    """mock 核变体：历史消息两端点响应可类级配置（默认 = 活核标定的空会话形状）。

    NEW_API_MESSAGE_RESPONSE / LEGACY_MESSAGE_RESPONSE = (status, payload)。
    默认 (200, []) / (200, {"data": []}) —— 与活核空会话应答一致（G1 基线）。
    ADOPT_RESPONSE = (status, payload) 供 F701-a adopt-on-404（默认 404 = 账本无该会话）；
    adopted 置位后消息端点改返 AFTER_ADOPT_NEW（验证 404→adopt→重读 200）。
    """

    NEW_API_MESSAGE_RESPONSE: tuple = (200, [])
    LEGACY_MESSAGE_RESPONSE: tuple = (200, {"data": [], "cursor": {"previous": None, "next": None}})
    ADOPT_RESPONSE: tuple = (404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "adopt: no ledger"})
    AFTER_ADOPT_NEW: tuple = (200, [])
    adopted: bool = False

    def do_POST(self) -> None:
        self._record()
        if re.match(r"^/session/adopt$", self.path):
            status, payload = type(self).ADOPT_RESPONSE
            if int(status) < 400:
                type(self).adopted = True
            self._send_json(status, payload)
            return
        super().do_POST()

    def do_GET(self) -> None:
        self._record()
        if re.match(r"^/session/[^/]+/message$", self.path):
            status, payload = (type(self).AFTER_ADOPT_NEW if type(self).adopted
                               else type(self).NEW_API_MESSAGE_RESPONSE)
            self._send_json(status, payload)
            return
        if re.match(r"^/api/session/[^/]+/message$", self.path):
            status, payload = type(self).LEGACY_MESSAGE_RESPONSE
            self._send_json(status, payload)
            return
        super().do_GET()


class _ErrBridgeTestCase(unittest.TestCase):
    """基类：桩核（可配历史端点）+ 独立桥实例；配置逐用例复位。"""

    kernel_server: Optional[Any] = None
    bridge_server: Optional[Any] = None
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls.kernel_server = th._start_server(_ErrMockKernelHandler)
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_TRANSPORT = None
        _MockReset.reset()
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        # 连接拒绝路径含 Windows ~2s OS 底噪（既有经验值，见
        # test_sse_kernel_unreachable_returns_500 注释），客户端超时 15s 留足余量
        cls.client = httpx.Client(trust_env=False, timeout=15.0)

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
        _MockReset.reset()
        bridge._message_cache.clear()
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{self.kernel_server.server_address[1]}"

    def _history(self, sid: str = "ses_t9b") -> "httpx.Response":
        return self.client.get(f"{self.bridge_url}/api/session/{sid}/message")

    def _dead_port(self) -> int:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]  # bind 后 close，端口空闲（与既有用例同款）


class _MockReset:
    """桩核配置复位（默认值 = 活核标定空会话形状）。"""

    @staticmethod
    def reset() -> None:
        _ErrMockKernelHandler.NEW_API_MESSAGE_RESPONSE = (200, [])
        _ErrMockKernelHandler.LEGACY_MESSAGE_RESPONSE = (
            200, {"data": [], "cursor": {"previous": None, "next": None}},
        )
        _ErrMockKernelHandler.ADOPT_RESPONSE = (
            404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "adopt: no ledger"},
        )
        _ErrMockKernelHandler.AFTER_ADOPT_NEW = (200, [])
        _ErrMockKernelHandler.adopted = False
        th._MockKernelHandler.captured.clear()
        th._MockKernelHandler.fail_paths.clear()


class TestBridgeHistoryThreeValue(_ErrBridgeTestCase):
    """D-T9B-1：200-empty 唯二合法来源 = 核双源原始确证空；其余一律 502/504。"""

    # ---- R1：投影过滤为空（新 API 有真实消息但全部不可投影） --------------------

    def test_r1_projection_filtered_empty_must_not_be_200(self) -> None:
        """新 API 返回非空数组但条目全不可投影 -> 修前 200-empty（E3 复辟）-> 修后 502。"""
        _ErrMockKernelHandler.NEW_API_MESSAGE_RESPONSE = (
            200, [{"foo": 1}, {"bar": 2}],  # 非空但无 info dict -> _project_message 全 None
        )
        resp = self._history()
        self.assertEqual(resp.status_code, 502, "投影过滤为空不得 200-empty（取不到≠确证空）")
        self.assertEqual(resp.json()["error"]["name"], "KernelHistoryUnverifiableError")

    # ---- R2：旧 API 形状漂移（新 API 空 + 旧 API 无 data list） ------------------

    def test_r2_legacy_shape_drift_must_not_be_200(self) -> None:
        """旧 API 应答无 data list -> 修前 return [] -> 200-empty -> 修后 502。"""
        _ErrMockKernelHandler.LEGACY_MESSAGE_RESPONSE = (200, {"messages": [{"id": "m1"}]})
        resp = self._history()
        self.assertEqual(resp.status_code, 502, "旧 API 形状漂移不得 200-empty")
        self.assertEqual(resp.json()["error"]["name"], "KernelHistoryUnverifiableError")

    # ---- R3：缓存陈旧空（TTL 窗口内核死亡仍供 200-empty） ------------------------

    def test_r3_stale_cached_empty_not_served_when_kernel_down(self) -> None:
        """确证空（修前会写缓存）后杀核，TTL 内再取 -> 修前缓存供 200-empty -> 修后 502。"""
        # 第一次：双源确证空 -> 200 []（修前副作用：空结果写入 _message_cache）
        resp = self._history()
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"], [])
        # 杀核（指向死端口），TTL=5s 窗口内立即再取（不 sleep，确定性触发）
        dead_port = self._dead_port()
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{dead_port}"
        # 夹具隔离：禁用重锚（否则会重锚到真实活核而得到 404，偏离「核不可达」意图）。
        with mock.patch.object(kernel, "candidate_kernel_ports", return_value=[dead_port]):
            resp = self._history()
        self.assertEqual(resp.status_code, 502, "核死亡后不得供陈旧 200-empty")
        self.assertEqual(resp.json()["error"]["name"], "KernelConnectionError")

    # ---- G1：confirmed-empty 语义保持（双源确证空 -> 200 + 空数组） ---------------

    def test_g1_confirmed_empty_stays_200(self) -> None:
        """新 API 空 list + 旧 API data 空 list = 核确证空 -> 200-empty 放行（可清空语义）。"""
        resp = self._history()
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"], [])

    # ---- G2：既有错误语义钉（核不可达 / 会话未知 -> 502） -------------------------

    def test_g2_kernel_unreachable_maps_502(self) -> None:
        """核不可达（连接拒绝）-> 502 KernelConnectionError（既有行为钉，禁 200-empty）。"""
        dead_port = self._dead_port()
        kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{dead_port}"
        # D15（f36 W8）：夹具隔离——只保留死口候选，避免重锚到本机真实 canonical 核。
        with mock.patch.object(kernel, "candidate_kernel_ports", return_value=[dead_port]):
            resp = self._history()
        self.assertEqual(resp.status_code, 502)
        self.assertEqual(resp.json()["error"]["name"], "KernelConnectionError")
        self.assertIn("核不可达", resp.json()["error"]["message"])  # 请求确已发出（I7 自证）

    def test_g2_unknown_session_maps_404(self) -> None:
        """F701-a Fork-C=A：会话未知（404 + 账本无）→ adopt 也 404 → 明确 404（不再无脑 502）。"""
        _ErrMockKernelHandler.NEW_API_MESSAGE_RESPONSE = (404, {"error": "not found"})
        _ErrMockKernelHandler.LEGACY_MESSAGE_RESPONSE = (404, {"error": "not found"})
        _ErrMockKernelHandler.ADOPT_RESPONSE = (404, {"code": "EUREKA_SESSION_NOT_FOUND"})
        resp = self._history("ses_ghost")
        self.assertEqual(resp.status_code, 404, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "EUREKA_SESSION_NOT_FOUND")

    def test_g4_adopt_on_404_recovers_history(self) -> None:
        """F701-a Fork-C=A：404（核重启运行态丢失）→ adopt 成功 → 重读 200（不 502、不假空）。"""
        _ErrMockKernelHandler.NEW_API_MESSAGE_RESPONSE = (404, {"error": "not found"})
        _ErrMockKernelHandler.LEGACY_MESSAGE_RESPONSE = (404, {"error": "not found"})
        _ErrMockKernelHandler.ADOPT_RESPONSE = (200, {"session_id": "ses_ghost", "state": "terminal"})
        _ErrMockKernelHandler.AFTER_ADOPT_NEW = (200, th._MockKernelHandler.MOCK_MESSAGES)
        resp = self._history("ses_ghost")
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(len(resp.json()["data"]), 2)
        # adopt 确已发出（幂等入口被调用）
        self.assertEqual(self._request_count("/session/adopt", "POST"), 1)

    def _request_count(self, path: str, method: str = "GET") -> int:
        return sum(1 for item in th._MockKernelHandler.captured
                   if item.get("method") == method and item.get("path") == path)

    # ---- G3：正常非空路径逐字段不变（既有行为钉） ---------------------------------

    def test_g3_normal_nonempty_unchanged(self) -> None:
        """新 API 合法非空数组 -> 200 投影列表（倒序、字段归一），与修前逐字段一致。"""
        _ErrMockKernelHandler.NEW_API_MESSAGE_RESPONSE = (200, th._MockKernelHandler.MOCK_MESSAGES)
        resp = self._history()
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["id"], "msg_2")  # created 1755000010 最新在前
        self.assertEqual(data[0]["type"], "assistant")
        self.assertEqual(data[0]["content"][0]["text"], "已创建 hello.txt")
        self.assertEqual(data[1]["id"], "msg_1")
        self.assertEqual(data[1]["time"]["created"], 1755000000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
