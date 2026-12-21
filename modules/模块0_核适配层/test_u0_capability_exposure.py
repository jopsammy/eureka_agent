# -*- coding: utf-8 -*-
"""f26 WP3 · 自压缩暴露过滤 hook（通道 A + 红先证两跑制）。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_capability_exposure.py -q
红先证（反事实，必须 AssertionError）：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_capability_exposure.py -q -k red_first -vv
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_capability_exposure as exposure  # noqa: E402


def _gate_false(_mode_name):
    return False


def _gate_true(_mode_name):
    return True


def _gate_raises(_mode_name):
    raise RuntimeError("preset not found")


class CapabilityExposureTest(unittest.TestCase):
    def setUp(self):
        exposure.reset_gate()

    def tearDown(self):
        exposure.reset_gate()

    def test_compaction_tool_names(self):
        self.assertEqual(exposure.COMPACTION_TOOL_NAMES, frozenset({"compact", "summarize"}))

    def test_gate_false_removes_only_compaction_tools(self):
        tools = ["read", "compact", "bash", "summarize", "edit"]
        result = exposure.filter_exposed_tools(tools, "常规档", gate=_gate_false)
        self.assertEqual(result, ["read", "bash", "edit"])
        self.assertEqual(exposure.last_gate_status(), "injected")

    def test_gate_true_keeps_all_and_order(self):
        tools = ["read", "compact", "bash", "summarize", "edit"]
        result = exposure.filter_exposed_tools(tools, "狂奔档", gate=_gate_true)
        self.assertEqual(result, tools)
        self.assertEqual(exposure.last_gate_status(), "injected")

    def test_registered_gate_is_used_by_default(self):
        exposure.register_compaction_gate(_gate_false)
        self.assertIs(exposure.get_compaction_gate(), _gate_false)
        result = exposure.filter_exposed_tools(["compact", "read"], "常规档")
        self.assertEqual(result, ["read"])

    def test_no_gate_fails_closed(self):
        result = exposure.filter_exposed_tools(["read", "compact", "summarize"], "常规档")
        self.assertEqual(result, ["read"])
        self.assertEqual(exposure.last_gate_status(), "fail_closed")

    def test_gate_exception_fails_closed_without_dropping_others(self):
        result = exposure.filter_exposed_tools(
            ["read", "compact", "bash", "summarize"], "指挥档", gate=_gate_raises
        )
        self.assertEqual(result, ["read", "bash"])
        self.assertEqual(exposure.last_gate_status(), "fail_closed")

    def test_dict_tools_keep_identity_and_order(self):
        compact = {"name": "compact", "args": 1}
        bash = {"id": "bash", "args": 2}
        summarize = {"id": "summarize", "args": 3}
        read = {"name": "read", "args": 4}
        result = exposure.filter_exposed_tools(
            [compact, bash, summarize, read], "常规档", gate=_gate_false
        )
        self.assertEqual(result, [bash, read])
        self.assertIs(result[0], bash)
        self.assertIs(result[1], read)

    def test_dict_name_and_id_both_recognized(self):
        result = exposure.filter_exposed_tools(
            [{"name": "summarize"}, {"id": "compact"}, {"name": "read"}],
            "常规档",
            gate=_gate_false,
        )
        self.assertEqual(result, [{"name": "read"}])

    def test_is_tool_exposed(self):
        self.assertTrue(exposure.is_tool_exposed("read", "常规档", gate=_gate_false))
        self.assertFalse(exposure.is_tool_exposed("compact", "常规档", gate=_gate_false))
        self.assertFalse(exposure.is_tool_exposed({"id": "summarize"}, "常规档", gate=_gate_false))
        self.assertTrue(exposure.is_tool_exposed("compact", "狂奔档", gate=_gate_true))
        self.assertFalse(exposure.is_tool_exposed("compact", "常规档"))

    def test_register_rejects_non_callable(self):
        with self.assertRaises(TypeError):
            exposure.register_compaction_gate("not-callable")

    @unittest.skipUnless(
        os.environ.get("F26_RED_FIRST") == "1", "红先证仅在 F26_RED_FIRST=1 时启用"
    )
    def test_red_first_gate_false_keeps_compact(self):
        result = exposure.filter_exposed_tools(
            ["read", "compact", "bash"], "常规档", gate=_gate_false
        )
        self.assertIn("compact", result)


if __name__ == "__main__":
    unittest.main()
