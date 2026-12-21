# -*- coding: utf-8 -*-
"""f28 C3 · 生产桥对 `u0_session_capability_bridge` 全量路由表的消费（通道 A）。

判据：
1. 12 能力路由表中，**有核路由**的 11 条全部被生产外部端点覆盖
   （regenerate→prompt 复用、branch→fork 复用、export→本地无路由）；
2. 生产构造点 `_build_capability_request` 产出的 method/path 与
   `CAPABILITY_ROUTES` 完全一致（路径不再手写）；
3. 生产 handler `_forward_capability` 确实调用该构造点。

运行：
    python -m pytest modules/模块0_核适配层/test_f28_route_coverage.py -q
红先证（反事实，必须 AssertionError）：
    $env:F28_ROUTE_RED="1"; python -m pytest modules/模块0_核适配层/test_f28_route_coverage.py -q -k red_first -vv
"""

import inspect
import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as http_bridge  # noqa: E402
import 模块0_核适配层.u0_session_capability_bridge as cap_bridge  # noqa: E402
import 模块3_控制面闸门.capability_keys as capability_keys  # noqa: E402


#: 核路由模板 → 生产外部端点（None = 复用既有路由 / 本地能力）
_EXTERNAL_ROUTES = {
    "revert": ("POST", "/api/session/s1/revert"),
    "unrevert": ("POST", "/api/session/s1/unrevert"),
    "compact": ("POST", "/api/session/s1/summarize"),
    "fork": ("POST", "/api/session/s1/fork"),
    "title.update": ("PATCH", "/api/session/s1"),
    "session.delete": ("DELETE", "/api/session/s1"),
    "message.delete": ("DELETE", "/api/session/s1/message/m1"),
    "part.delete": ("DELETE", "/api/session/s1/message/m1/part/p1"),
    "part.update": ("PATCH", "/api/session/s1/message/m1/part/p1"),
    "regenerate": ("POST", "/api/session/s1/prompt"),
    "branch": ("POST", "/api/session/s1/fork"),
}


_HANDLER_CAPS = {
    "_handle_session_revert": "revert",
    "_handle_session_unrevert": "unrevert",
    "_handle_session_summarize": "compact",
    "_handle_session_fork": "fork",
    "_handle_session_title_update": "title.update",
    "_handle_session_delete": "session.delete",
    "_handle_message_delete": "message.delete",
    "_handle_part_delete": "part.delete",
    "_handle_part_update": "part.update",
}


def _handler_binds_route_table(source: str, capability: str) -> bool:
    """A handler must go through `_forward_capability` + its capability id, never a literal path."""
    return (
        "_forward_capability" in source
        and f'"{capability}"' in source
        and "_forward_kernel" not in source
    )


def _find(method, path):
    for pattern, m, handler in http_bridge._BridgeHandler._ROUTES:
        if m == method and pattern.match(path):
            return handler
    return None


class RouteCoverageTest(unittest.TestCase):
    def _req(self, capability):
        bridge = cap_bridge
        bridge.register_key_deriver(capability_keys.idempotency_key)
        cases = {
            "revert": {"message_id": "m1"},
            "unrevert": {},
            "compact": {},
            "fork": {"message_id": "m1", "request_id": "r1"},
            "title.update": {"body": {"title": "T"}},
            "session.delete": {},
            "message.delete": {"message_id": "m1"},
            "part.delete": {"message_id": "m1", "part_id": "p1"},
            "part.update": {"message_id": "m1", "part_id": "p1"},
            "regenerate": {"message_id": "m1", "request_id": "r1"},
            "branch": {"message_id": "m1", "request_id": "r1"},
        }
        return http_bridge._build_capability_request(
            capability, "sid", **cases[capability]
        )

    def test_capability_sets_identical(self):
        self.assertEqual(tuple(cap_bridge.CAPABILITIES), tuple(capability_keys.CAPABILITIES))
        self.assertEqual(set(cap_bridge.CAPABILITY_ROUTES), set(_EXTERNAL_ROUTES) | {"export"})

    def test_every_routed_capability_has_production_endpoint(self):
        for capability, route in cap_bridge.CAPABILITY_ROUTES.items():
            with self.subTest(capability=capability):
                if route["path"] is None:
                    self.assertEqual(capability, "export")
                    self.assertIsNone(_EXTERNAL_ROUTES.get(capability))
                    continue
                method, path = _EXTERNAL_ROUTES[capability]
                handler = _find(method, path)
                self.assertIsNotNone(handler, f"{capability}: 生产端点缺失 {method} {path}")

    def test_production_builds_path_from_route_table(self):
        for capability in _EXTERNAL_ROUTES:
            with self.subTest(capability=capability):
                request = self._req(capability)
                route = cap_bridge.CAPABILITY_ROUTES[capability]
                self.assertEqual(request["method"], route["method"])
                expected = route["path"].format(
                    session_id="sid", message_id="m1", part_id="p1"
                )
                self.assertEqual(request["path"], expected)
                self.assertTrue(request["idempotency_key"].startswith("cap." + capability))
                self.assertNotIn("/api", request["path"])

    def test_each_capability_handler_binds_route_table(self):
        """per-handler guard: every capability handler must use `_forward_capability(<id>)`."""
        for handler, capability in _HANDLER_CAPS.items():
            with self.subTest(handler=handler):
                source = inspect.getsource(getattr(http_bridge._BridgeHandler, handler))
                self.assertTrue(
                    _handler_binds_route_table(source, capability),
                    f"{handler} 仍可能手写核路径（旁路 _build_capability_request）",
                )

    def test_production_forwarder_consumes_builder(self):
        source = inspect.getsource(http_bridge._BridgeHandler._forward_capability)
        self.assertIn("_build_capability_request", source)
        kernel_source = inspect.getsource(http_bridge._BridgeHandler._forward_kernel)
        self.assertNotIn("/session/'", kernel_source)

    def test_compact_session_level_target(self):
        bridge = cap_bridge
        bridge.register_key_deriver(capability_keys.idempotency_key)
        request = bridge.build_request("compact", "sid")
        self.assertEqual(request["path"], "/session/sid/summarize")
        self.assertEqual(request["idempotency_key"], "cap.compact:sid:session")

    def test_branch_reuses_fork_endpoint(self):
        self.assertEqual(_EXTERNAL_ROUTES["branch"], _EXTERNAL_ROUTES["fork"])
        self.assertEqual(
            self._req("branch")["path"], self._req("fork")["path"]
        )

    @unittest.skipUnless(
        os.environ.get("F28_ROUTE_RED") == "1", "红先证仅在 F28_ROUTE_RED=1 时启用"
    )
    def test_red_first_compact_wrong_path(self):
        # 反事实：若生产仍手写 compact 路径 /session/{sid}/compact，则本断言失败。
        self.assertEqual(self._req("compact")["path"], "/session/sid/compact")

    @unittest.skipUnless(
        os.environ.get("F28_ROUTE_RED") == "1", "红先证仅在 F28_ROUTE_RED=1 时启用"
    )
    def test_red_first_export_has_kernel_route(self):
        # 反事实：export 为本地能力，若被误判为有核路由即失败。
        self.assertIsNotNone(cap_bridge.CAPABILITY_ROUTES["export"]["path"])

    @unittest.skipUnless(
        os.environ.get("F28_ROUTE_RED") == "1", "红先证仅在 F28_ROUTE_RED=1 时启用"
    )
    def test_red_first_bypass_handler_is_detected(self):
        # 反事实：旧式旁路 handler（手写 /session/ 路径）必须被 per-handler 守卫判为不合格。
        bypass = (
            "def _handle_session_revert(self, params):\n"
            "    self._forward_kernel('POST', f\"/session/{params['sid']}/revert\", None)\n"
        )
        self.assertTrue(_handler_binds_route_table(bypass, "revert"))


if __name__ == "__main__":
    unittest.main()
