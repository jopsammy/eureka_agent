# -*- coding: utf-8 -*-
"""D-B2-3 桥接召回路由测试（f13-infra-sweep 支线 B2/T2 通道 A 补测）。

被测面（u0_http_bridge.py，仅路由层——路由→handler→参数传递→响应形状）：
1. GET /api/governance/child/:sid/status  -> _handle_child_submission_status
   -> governance_query_by_child_session(params["sid"])（S3b 回传修复召回入口）
2. GET /api/governance/session/:sid/submissions -> _handle_session_submissions
   -> governance_list_by_session(params["sid"])（S3b 可见性修复轮询数据源）

验证口径：mock bridge 模块命名空间中的两个治理函数（底层行为已由
test_u0_governance_submission.py L1 单测覆盖，不重测），断言：
  - 路由命中正确 handler 且 URL 段 sid 原样透传给治理函数
  - 治理函数返回的 dict 等值透传为 200 {"data": ...}（含 ok:False 形状不改写）
  - 路由正则不越段（深路径不误命中）

运行方式：cwd=modules/模块0_核适配层 执行
  python -m pytest test_u0_gov_recall_routes.py -v
"""

import os
import sys
import threading
import unittest
from typing import Any, Dict, List

import httpx

# 以包方式导入（与 test_u0_http_bridge.py 同模式）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


class _FakeGovFn:
    """桥接层治理替身：记录每次收到的 sid，返回预设 result dict。"""

    def __init__(self, result: Dict[str, Any]) -> None:
        self.result = result
        self.calls: List[str] = []

    def __call__(self, sid: str) -> Dict[str, Any]:
        self.calls.append(sid)
        return self.result


class _GovRecallRouteTestCase(unittest.TestCase):
    """基类：起桥接（随机端口，两端点不触核故无需 mock 核）+ 挂治理替身。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_query = bridge.governance_query_by_child_session
        cls._old_list = bridge.governance_list_by_session
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        # 复用单客户端（trust_env=False 直连，消除 Windows 本机每请求构造成本）
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.close()
        cls.bridge_server.shutdown()
        cls.bridge_server.server_close()
        bridge.governance_query_by_child_session = cls._old_query
        bridge.governance_list_by_session = cls._old_list

    def _mount(self, module_attr: str, result: Dict[str, Any]) -> _FakeGovFn:
        fake = _FakeGovFn(result)
        setattr(bridge, module_attr, fake)
        return fake


class TestChildSubmissionStatusRoute(_GovRecallRouteTestCase):
    """GET /api/governance/child/:sid/status（按治理子会话反查召回入口）。"""

    def test_hit_passthrough_and_sid_param(self) -> None:
        """命中：治理函数返回已知快照 -> 200 {"data": ...} 等值透传，URL 段 sid 原样传入。"""
        snapshot = {
            "ok": True,
            "submission_id": "sub_recall_1",
            "status": "execution_succeeded",
            "childSessionId": "child_recall_1",
            "execution": {"conclusion": {"conclusion": "通过", "evidence": ["e1"]}},
        }
        fake = self._mount("governance_query_by_child_session", snapshot)

        resp = self.client.get(f"{self.bridge_url}/api/governance/child/child_recall_1/status")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"data": snapshot}, "响应应为治理返回的等值透传")
        self.assertEqual(fake.calls, ["child_recall_1"], "URL 段 sid 必须原样透传给治理函数")

    def test_unknown_keeps_shape(self) -> None:
        """未命中（ok:False）：路由层不吞错不改写，unknown 形状原样进入 data。"""
        unknown = {
            "ok": False,
            "status": "unknown",
            "message": "未找到子会话对应的上交记录：child_nope",
        }
        self._mount("governance_query_by_child_session", unknown)

        resp = self.client.get(f"{self.bridge_url}/api/governance/child/child_nope/status")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"data": unknown}, "ok:False 形状必须原样透传（HTTP 200 + data 包裹）")

    def test_deep_path_not_matched(self) -> None:
        """路由边界：child 段内含斜杠的深路径不命中（[^/]+ 不越段）-> 404，治理函数不被调。"""
        fake = self._mount(
            "governance_query_by_child_session",
            {"ok": True, "submission_id": "x", "status": "awaiting_human"},
        )

        resp = self.client.get(f"{self.bridge_url}/api/governance/child/a/b/status")

        self.assertEqual(resp.status_code, 404)
        self.assertIn("error", resp.json())
        self.assertEqual(fake.calls, [], "未命中路由不得触达治理函数")


class TestSessionSubmissionsRoute(_GovRecallRouteTestCase):
    """GET /api/governance/session/:sid/submissions（渲染层轮询数据源）。"""

    def test_hit_passthrough_and_sid_param(self) -> None:
        """命中：治理函数返回投影列表 -> 200 {"data": ...} 等值透传，sid 原样传入。"""
        listing = {
            "ok": True,
            "submissions": [
                {
                    "submission_id": "sub_s2",
                    "status": "execution_succeeded",
                    "dispatch": {"child_session_id": "child_gn004"},
                    "execution": {"conclusion": {"conclusion": "SOFT_BLOCK"}},
                },
                {"submission_id": "sub_s3", "status": "awaiting_human", "dispatch": {}, "execution": {}},
            ],
        }
        fake = self._mount("governance_list_by_session", listing)

        resp = self.client.get(f"{self.bridge_url}/api/governance/session/ses_main_9f2a7c/submissions")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"data": listing}, "响应应为治理返回的等值透传")
        self.assertEqual(fake.calls, ["ses_main_9f2a7c"], "URL 段 sid 必须原样透传给治理函数")

    def test_error_keeps_shape(self) -> None:
        """异常口径（ok:False）：查询失败形状（message + 空列表）原样透传。"""
        failed = {"ok": False, "message": "查询失败：store unavailable", "submissions": []}
        self._mount("governance_list_by_session", failed)

        resp = self.client.get(f"{self.bridge_url}/api/governance/session/ses_broken/submissions")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"data": failed}, "ok:False 形状必须原样透传（HTTP 200 + data 包裹）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
