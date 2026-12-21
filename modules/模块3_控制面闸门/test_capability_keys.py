# -*- coding: utf-8 -*-
"""f28 WP1 能力幂等键派生自测（机制层纯函数）。

运行：``python -m pytest modules/模块3_控制面闸门/test_capability_keys.py -q``
红先证：``F28_RED_FIRST=1 python -m pytest ... -k red_first -q``
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.capability_keys as keys  # noqa: E402
from 模块3_控制面闸门.capability_keys import UnknownCapabilityError  # noqa: E402

RED_FIRST = os.environ.get("F28_RED_FIRST") == "1"


class TestKeyFormat(unittest.TestCase):
    # T1 定位型能力格式
    def test_revert_key_format(self):
        key = keys.idempotency_key("revert", "ses_1", ["msg_9", "part_2"])
        expected = "cap.cap.revert:ses_1:msg_9:part_2" if RED_FIRST else "cap.revert:ses_1:msg_9:part_2"
        self.assertEqual(key, expected)

    # T2 会话级能力（unrevert / session.delete）
    def test_session_level_keys(self):
        self.assertEqual(keys.idempotency_key("unrevert", "ses_1"), "cap.unrevert:ses_1")
        self.assertEqual(keys.idempotency_key("session.delete", "ses_1"), "cap.session.delete:ses_1")

    # T3 创造型能力必须携带 request_id
    def test_creative_requires_request_id(self):
        key = keys.idempotency_key("fork", "ses_1", ["msg_3"], request_id="req_7")
        self.assertEqual(key, "cap.fork:ses_1:msg_3:req_7")
        with self.assertRaises(ValueError):
            keys.idempotency_key("fork", "ses_1", ["msg_3"])

    # T4 非创造型不得携带 request_id（防双源）
    def test_non_creative_rejects_request_id(self):
        with self.assertRaises(ValueError):
            keys.idempotency_key("revert", "ses_1", ["msg_3"], request_id="req_7")

    # T5 未知能力
    def test_unknown_capability(self):
        with self.assertRaises(UnknownCapabilityError):
            keys.idempotency_key("drop_database", "ses_1")

    # T6 必填 target
    def test_target_required(self):
        with self.assertRaises(ValueError):
            keys.idempotency_key("revert", "ses_1")
        # 会话级能力不要求 target
        self.assertTrue(keys.idempotency_key("unrevert", "ses_1"))

    # T7 空段 / 冒号拒绝
    def test_segment_validation(self):
        with self.assertRaises(ValueError):
            keys.idempotency_key("revert", "")
        with self.assertRaises(ValueError):
            keys.idempotency_key("revert", "ses:1", ["msg_1"])

    # T8 同源：重复调用/不同调用点同键（纯函数确定性）
    def test_deterministic_and_same_source(self):
        a = keys.idempotency_key("compact", "ses_2", ["msg_5", "h_abc"])
        b = keys.idempotency_key("compact", "ses_2", ["msg_5", "h_abc"])
        self.assertEqual(a, b)

    # T9 parse 往返
    def test_parse_roundtrip(self):
        key = keys.idempotency_key("part.update", "ses_3", ["m1", "p1", "h1"])
        parsed = keys.parse_key(key)
        self.assertEqual(parsed["capability"], "part.update")
        self.assertEqual(parsed["session_id"], "ses_3")
        self.assertEqual(parsed["targets"], ["m1", "p1", "h1"])
        self.assertIsNone(parsed["request_id"])

        creative = keys.idempotency_key("branch", "ses_3", ["m1"], request_id="r2")
        parsed_creative = keys.parse_key(creative)
        self.assertEqual(parsed_creative["request_id"], "r2")

    # T10 requires_request_id
    def test_requires_request_id(self):
        self.assertTrue(keys.requires_request_id("fork"))
        self.assertFalse(keys.requires_request_id("revert"))
        with self.assertRaises(UnknownCapabilityError):
            keys.requires_request_id("nope")

    # 红先证反事实
    def test_red_first_wrong_prefix(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        self.assertEqual(keys.idempotency_key("revert", "ses_1", ["m"]), "cap.cap.revert:ses_1:m")


if __name__ == "__main__":
    unittest.main()
