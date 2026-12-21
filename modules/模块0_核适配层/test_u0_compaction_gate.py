# -*- coding: utf-8 -*-
"""f26 WP3 自压缩暴露准入自测（fail-closed + 单一真相源 + 默认档）。

运行：``python -m pytest modules/模块0_核适配层/test_u0_compaction_gate.py -q``
红先证：``F26_WP3_RED_FIRST=1 python -m pytest ... -k red_first -q``
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_capability_exposure as exposure  # noqa: E402
import 模块3_控制面闸门.u7_mode_runtime as runtime  # noqa: E402
import 模块7_档位配置器.u7_mode_configurator as u7  # noqa: E402

RED_FIRST = os.environ.get("F26_WP3_RED_FIRST") == "1"


class TestCompactionExposure(unittest.TestCase):
    def test_three_tier_gate(self):
        sage = exposure.is_compaction_exposed("常规档", gate=u7.self_compaction_gate)
        cmd = exposure.is_compaction_exposed("指挥档", gate=u7.self_compaction_gate)
        mad = exposure.is_compaction_exposed("狂奔档", gate=u7.self_compaction_gate)
        expected_sage = True if RED_FIRST else False
        self.assertIs(sage, expected_sage)
        self.assertTrue(cmd)
        self.assertTrue(mad)

    def test_no_gate_fail_closed(self):
        exposure.reset_gate()
        self.assertFalse(exposure.is_compaction_exposed("指挥档"))

    def test_gate_exception_fail_closed(self):
        def boom(_mode):
            raise RuntimeError("gate down")

        self.assertFalse(exposure.is_compaction_exposed("指挥档", gate=boom))

    def test_default_mode_from_truth_source(self):
        self.assertEqual(u7.default_mode_name(), "常规档")
        self.assertFalse(
            exposure.is_compaction_exposed(u7.default_mode_name(), gate=u7.self_compaction_gate)
        )

    def test_runtime_mode_name_single_source(self):
        runtime.reset_runtime()
        runtime.register_preset_compiler(
            lambda name: u7.compile_to_u3_strategy(u7.load_preset(name))
        )
        try:
            self.assertIsNone(runtime.get_mode_name())
            runtime.apply_mode("指挥档")
            self.assertEqual(runtime.get_mode_name(), "指挥档")
            runtime.reset_runtime()
            self.assertIsNone(runtime.get_mode_name())
        finally:
            runtime.register_preset_compiler(None)
            runtime.reset_runtime()

    def test_bridge_summarize_uses_gate(self):
        """静态：人类手动压缩入口与档位解耦；删档位门、保留 madoka 门。

        用户 2026-12-10 语义纠正：桥 POST /api/session/:sid/summarize 是**人类手动入口**，
        不得再被 ``self_compaction_gate`` / ``compaction_available`` 的档位门拒绝；
        仍需 madoka（chatbox 不可达）门。agent 自压缩暴露语义不变（见 test_three_tier_gate）。
        """
        import 模块0_核适配层.u0_http_bridge as bridge

        src = open(bridge.__file__, encoding="utf-8").read()
        start = src.index("def _handle_session_summarize")
        end = src.index("def _handle_session_fork", start)
        body = src[start:end]
        self.assertNotIn("compaction_available", body)
        self.assertNotIn("self_compaction_gate", body)
        self.assertIn("is_madoka_enabled", body)
        self.assertIn("503", body)
        # agent 自压缩暴露未放宽：sage（常规档）仍 false。
        self.assertFalse(
            exposure.is_compaction_exposed("常规档", gate=u7.self_compaction_gate)
        )

    def test_red_first_sage_exposed(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        self.assertTrue(exposure.is_compaction_exposed("常规档", gate=u7.self_compaction_gate))


if __name__ == "__main__":
    unittest.main()
