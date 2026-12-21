# -*- coding: utf-8 -*-
"""f26 WP5 / f28 WP2 桥路由表自测（静态，不需启动桥）。

运行：``python -m pytest modules/模块0_核适配层/test_u0_bridge_f26_f28_routes.py -q``
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


class TestBridgeRoutes(unittest.TestCase):
    def _find(self, method, path):
        for pattern, m, handler in bridge._BridgeHandler._ROUTES:
            if m == method and pattern.match(path):
                return handler
        return None

    def test_mode_endpoints(self):
        self.assertEqual(self._find("POST", "/api/governance/mode"), "_handle_apply_mode")
        self.assertEqual(self._find("GET", "/api/governance/mode"), "_handle_get_mode")

    def test_madoka_state_endpoints(self):
        # f26 W4-M1 WP1：madoka 启闭状态（GET 公开读 / POST 机器令牌门）
        self.assertEqual(
            self._find("GET", "/api/madoka/state"), "_handle_get_madoka_state"
        )
        self.assertEqual(
            self._find("POST", "/api/madoka/state"), "_handle_set_madoka_state"
        )

    def test_capability_endpoints(self):
        cases = [
            ("POST", "/api/session/s1/revert", "_handle_session_revert"),
            ("POST", "/api/session/s1/unrevert", "_handle_session_unrevert"),
            ("POST", "/api/session/s1/summarize", "_handle_session_summarize"),
            ("POST", "/api/session/s1/fork", "_handle_session_fork"),
            ("PATCH", "/api/session/s1", "_handle_session_title_update"),
            ("DELETE", "/api/session/s1", "_handle_session_delete"),
            ("DELETE", "/api/session/s1/message/m1", "_handle_message_delete"),
            ("DELETE", "/api/session/s1/message/m1/part/p1", "_handle_part_delete"),
            ("PATCH", "/api/session/s1/message/m1/part/p1", "_handle_part_update"),
        ]
        for method, path, expected in cases:
            self.assertEqual(self._find(method, path), expected, f"{method} {path}")

    def test_existing_routes_not_shadowed(self):
        self.assertEqual(self._find("POST", "/api/session"), "_handle_create_session")
        self.assertEqual(
            self._find("POST", "/api/session/s1/prompt"), "_handle_send_prompt"
        )
        self.assertEqual(self._find("GET", "/api/event"), "_handle_sse")

    def test_do_patch_delete_declared(self):
        self.assertTrue(callable(getattr(bridge._BridgeHandler, "do_PATCH", None)))
        self.assertTrue(callable(getattr(bridge._BridgeHandler, "do_DELETE", None)))


if __name__ == "__main__":
    unittest.main()
