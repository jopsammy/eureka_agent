# -*- coding: utf-8 -*-
"""f28 WP2 · 桥层核能力路由适配（通道 A + 红先证两跑制）。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py -q
红先证（反事实，必须 AssertionError）：
    $env:F28_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py -q -k red_first -vv
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_session_capability_bridge as bridge  # noqa: E402
import 模块3_控制面闸门.capability_keys as capability_keys  # noqa: E402


_ROUTED_CASES = {
    "revert": {"message_id": "m1"},
    "unrevert": {},
    "compact": {"message_id": "m1"},
    "fork": {"message_id": "m1", "request_id": "r1"},
    "title.update": {"body": {"title": "新标题"}},
    "session.delete": {},
    "message.delete": {"message_id": "m1"},
    "part.delete": {"message_id": "m1", "part_id": "p1"},
    "part.update": {"message_id": "m1", "part_id": "p1"},
    "regenerate": {"message_id": "m1", "request_id": "r1"},
    "branch": {"message_id": "m1", "request_id": "r1"},
}


class SessionCapabilityBridgeTest(unittest.TestCase):
    def setUp(self):
        bridge.reset_key_deriver()

    def tearDown(self):
        bridge.reset_key_deriver()

    def test_capability_set_equals_mechanism_layer(self):
        self.assertEqual(len(bridge.CAPABILITIES), 12)
        self.assertEqual(tuple(bridge.CAPABILITIES), tuple(capability_keys.CAPABILITIES))
        self.assertEqual(set(bridge.CAPABILITY_ROUTES), set(capability_keys.CAPABILITIES))

    def test_every_route_shape(self):
        for capability, route in bridge.CAPABILITY_ROUTES.items():
            self.assertIn("method", route)
            self.assertIn("path", route)
            self.assertIn("idempotent", route)
            if capability == "export":
                self.assertIsNone(route["method"])
                self.assertIsNone(route["path"])
            else:
                self.assertIn(route["method"], {"POST", "PATCH", "DELETE"})
                self.assertTrue(route["path"].startswith("/session/"))
                self.assertNotIn("/api", route["path"])

    def test_build_request_all_routed_capabilities(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        for capability, kwargs in _ROUTED_CASES.items():
            with self.subTest(capability=capability):
                request = bridge.build_request(capability, "sid", **kwargs)
                self.assertEqual(
                    set(request),
                    {"capability", "method", "path", "idempotency_key", "body"},
                )
                self.assertEqual(request["capability"], capability)
                self.assertEqual(
                    request["method"], bridge.CAPABILITY_ROUTES[capability]["method"]
                )
                self.assertTrue(request["path"].startswith("/session/sid"))
                self.assertTrue(request["idempotency_key"].startswith("cap." + capability + ":sid"))

    def test_compact_maps_to_kernel_summarize(self):
        self.assertEqual(
            bridge.CAPABILITY_ROUTES["compact"]["path"],
            "/session/{session_id}/summarize",
        )
        bridge.register_key_deriver(capability_keys.idempotency_key)
        request = bridge.build_request("compact", "sid", message_id="m1")
        self.assertEqual(request["path"], "/session/sid/summarize")
        self.assertEqual(request["capability"], "compact")
        self.assertEqual(request["method"], "POST")

    def test_path_placeholder_replacement(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        part = bridge.build_request("part.update", "sid", message_id="m1", part_id="p1")
        self.assertEqual(part["path"], "/session/sid/message/m1/part/p1")
        message = bridge.build_request("message.delete", "sid", message_id="m1")
        self.assertEqual(message["path"], "/session/sid/message/m1")
        title = bridge.build_request("title.update", "sid", body={"title": "T"})
        self.assertEqual(title["path"], "/session/sid")

    def test_injected_key_matches_mechanism_layer(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        cases = [
            ("revert", {"message_id": "m1"}, ["m1"], None),
            ("part.update", {"message_id": "m1", "part_id": "p1"}, ["m1", "p1"], None),
            ("fork", {"message_id": "m1", "request_id": "r1"}, ["m1"], "r1"),
            ("title.update", {"body": {"title": "新标题"}}, ["新标题"], None),
            ("unrevert", {}, [], None),
        ]
        for capability, kwargs, targets, request_id in cases:
            with self.subTest(capability=capability):
                expected = capability_keys.idempotency_key(
                    capability, "sid", targets, request_id
                )
                request = bridge.build_request(capability, "sid", **kwargs)
                self.assertEqual(request["idempotency_key"], expected)

    def test_missing_deriver_raises(self):
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request("revert", "sid", message_id="m1")

    def test_explicit_key_without_deriver_is_accepted(self):
        request = bridge.build_request(
            "unrevert", "sid", idempotency_key="cap.unrevert:sid"
        )
        self.assertEqual(request["idempotency_key"], "cap.unrevert:sid")

    def test_explicit_key_must_match_deriver(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        matching = capability_keys.idempotency_key("revert", "sid", ["m1"])
        request = bridge.build_request(
            "revert", "sid", message_id="m1", idempotency_key=matching
        )
        self.assertEqual(request["idempotency_key"], matching)
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request(
                "revert", "sid", message_id="m1", idempotency_key="cap.revert:sid:other"
            )

    def test_missing_required_identifiers(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request("part.delete", "sid", message_id="m1")
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request("fork", "sid", message_id="m1")
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request("revert", "", message_id="m1")

    def test_unknown_capability(self):
        with self.assertRaises(bridge.UnknownCapabilityError):
            bridge.build_request("nope", "sid")
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.normalize_capability("nope")
        self.assertTrue(issubclass(bridge.UnknownCapabilityError, bridge.BridgeCapabilityError))
        self.assertTrue(issubclass(bridge.UnknownCapabilityError, ValueError))

    def test_export_has_no_kernel_route(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        self.assertIsNone(bridge.CAPABILITY_ROUTES["export"]["path"])
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request("export", "sid", idempotency_key="cap.export:sid")

    def test_branch_reuses_fork_route_and_keeps_id(self):
        self.assertEqual(
            bridge.CAPABILITY_ROUTES["branch"]["path"],
            bridge.CAPABILITY_ROUTES["fork"]["path"],
        )
        self.assertEqual(bridge.CAPABILITY_ROUTES["branch"]["reuse"], "fork")
        bridge.register_key_deriver(capability_keys.idempotency_key)
        request = bridge.build_request(
            "branch", "sid", message_id="m1", request_id="r1"
        )
        self.assertEqual(request["path"], "/session/sid/fork")
        self.assertEqual(request["capability"], "branch")
        self.assertTrue(request["idempotency_key"].startswith("cap.branch:sid:m1:"))

    def test_regenerate_reuses_prompt_route(self):
        self.assertEqual(
            bridge.CAPABILITY_ROUTES["regenerate"]["path"],
            "/session/{session_id}/prompt",
        )
        self.assertEqual(bridge.CAPABILITY_ROUTES["regenerate"]["reuse"], "prompt")
        bridge.register_key_deriver(capability_keys.idempotency_key)
        request = bridge.build_request(
            "regenerate", "sid", message_id="m1", request_id="r1"
        )
        self.assertEqual(request["path"], "/session/sid/prompt")
        self.assertEqual(request["capability"], "regenerate")

    def test_map_error_categories(self):
        cases = [
            (404, "not_found", False),
            (400, "invalid", False),
            (422, "invalid", False),
            (409, "conflict", False),
            (500, "server", True),
            (503, "server", True),
            (None, "network", True),
        ]
        for status, category, retryable in cases:
            with self.subTest(status=status):
                mapped = bridge.map_error(status, {"error": {"message": "boom"}})
                self.assertEqual(mapped["category"], category)
                self.assertEqual(mapped["retryable"], retryable)
                self.assertEqual(mapped["status"], status)
                self.assertEqual(mapped["message"], "boom")

    def test_map_error_plain_body(self):
        mapped = bridge.map_error(404, "no such session")
        self.assertEqual(mapped["message"], "no such session")
        mapped = bridge.map_error(None, None)
        self.assertEqual(mapped["message"], "网络不可达")

    def test_is_idempotent(self):
        for capability in bridge.CAPABILITIES:
            with self.subTest(capability=capability):
                expected = capability not in {"regenerate", "export"}
                self.assertEqual(bridge.is_idempotent(capability), expected)

    @unittest.skipUnless(
        os.environ.get("F28_RED_FIRST") == "1", "红先证仅在 F28_RED_FIRST=1 时启用"
    )
    def test_red_first_compact_path_is_compact(self):
        bridge.register_key_deriver(capability_keys.idempotency_key)
        request = bridge.build_request("compact", "sid", message_id="m1")
        self.assertEqual(request["path"], "/session/sid/compact")


if __name__ == "__main__":
    unittest.main()
