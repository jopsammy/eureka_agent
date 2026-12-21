# -*- coding: utf-8 -*-
"""f26 W4-M1 · Q1 四表面语义分离：U3 策略 / 编排消费 / madoka 门控自测。

运行：
    python -m pytest modules/模块3_控制面闸门/test_madoka_q1_semantics.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块3_控制面闸门/test_madoka_q1_semantics.py -q
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.madoka_orchestrator as mo  # noqa: E402
import 模块3_控制面闸门.madoka_state as ms  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402
import 模块3_控制面闸门.u7_mode_runtime as rt  # noqa: E402
import 模块7_档位配置器.u7_mode_configurator as u7  # noqa: E402

RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"


def _compile(preset_name):
    return u7.compile_to_u3_strategy(u7.load_preset(preset_name))


_CONTRACT = {
    "submission_type": "contract",
    "target": "sandbox/demo.json",
    "what": "demo",
    "why": "demo",
}
_ANCHOR_SKIP = {
    "submission_type": "anchor",
    "target": "S3a:Case1:anchor-01",
    "what": "demo",
    "why": "demo",
    "skip_human_review": True,
}


class TestQ1Semantics(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = {
            ms.STATE_PATH_ENV: os.environ.get(ms.STATE_PATH_ENV),
            ms.AUDIT_PATH_ENV: os.environ.get(ms.AUDIT_PATH_ENV),
        }
        os.environ[ms.STATE_PATH_ENV] = str(Path(self._tmp.name) / "madoka_state.json")
        os.environ[ms.AUDIT_PATH_ENV] = str(Path(self._tmp.name) / "madoka_events.jsonl")
        ms.reset_for_test()
        self._saved_rules = dict(gate._RULE_REGISTRY)
        gate._RULE_REGISTRY.clear()
        rt.reset_runtime()
        rt.register_preset_compiler(_compile)

    def tearDown(self):
        gate._RULE_REGISTRY.clear()
        gate._RULE_REGISTRY.update(self._saved_rules)
        rt.register_preset_compiler(None)
        rt.reset_runtime()
        ms.reset_for_test()
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    # ---- 表面① U7 → 表面③ U3 策略 ----
    def test_command_strategy_is_human_approved(self):
        view = rt.apply_mode("指挥档")
        self.assertEqual(view.decision_source, "human_approved")
        self.assertIs(view.human_approval_required, True)
        self.assertIs(rt.is_human_approval_required(), True)
        self.assertEqual(rt.get_decision_source(), "human_approved")

    def test_madness_strategy_is_preauthorized_but_court_active(self):
        view = rt.apply_mode("狂奔档")
        self.assertEqual(view.decision_source, "preauthorized")
        self.assertIs(view.human_approval_required, False)
        self.assertIs(view.review_court_active, True)
        self.assertIs(rt.is_human_approval_required(), False)
        self.assertEqual(rt.get_decision_source(), "preauthorized")
        self.assertIs(rt.is_review_court_active(), True)

    def test_coerce_strategy_defaults_by_mode_name(self):
        view = rt.coerce_strategy(
            {
                "default_reply": "allow",
                "ec7_enabled": False,
                "auto_continue": True,
                "review_court_active": True,
                "mode_name": "狂奔档",
            }
        )
        self.assertEqual(view.decision_source, "preauthorized")
        self.assertIs(view.human_approval_required, False)

    def test_coerce_strategy_rejects_bad_decision_source(self):
        with self.assertRaises(rt.ModeRuntimeError):
            rt.coerce_strategy(
                {
                    "default_reply": "allow",
                    "ec7_enabled": True,
                    "auto_continue": True,
                    "review_court_active": True,
                    "decision_source": "bogus",
                }
            )

    # ---- 表面③ U3 编排消费策略 ----
    def test_orchestrator_consumes_preauthorized_strategy(self):
        madness = rt.compile_mode("狂奔档")
        command = rt.compile_mode("指挥档")
        self.assertIs(
            mo.is_human_review_required(_CONTRACT, strategy=madness), False
        )
        self.assertIs(
            mo.is_human_review_required(_CONTRACT, strategy=command), True
        )

    def test_orchestrator_keeps_skip_path_for_non_preauthorized(self):
        command = rt.compile_mode("指挥档")
        self.assertIs(
            mo.is_human_review_required(_ANCHOR_SKIP, strategy=command), False
        )

    def test_orchestrator_backward_compatible_without_strategy(self):
        self.assertIs(
            mo.is_human_review_required(_CONTRACT, mode_name="狂奔档"), False
        )
        self.assertIs(mo.is_human_review_required(_CONTRACT), True)

    # ---- WP1 启闭对档位 / auto_continue 的门控 ----
    def test_auto_continue_off_in_chat_even_with_strategy(self):
        rt.apply_mode("指挥档")
        self.assertIs(rt.is_auto_continue_enabled(), True)
        ms.set_enabled(False, actor="test")
        self.assertIs(rt.is_auto_continue_enabled(), False, "chat 态不得自动续跑")
        self.assertIs(rt.is_review_court_active(), False, "chat 态无治理审查庭")
        self.assertIs(rt.is_human_approval_required(), True, "chat 态保守不放行")
        ms.set_enabled(True, actor="test")
        self.assertIs(rt.is_auto_continue_enabled(), True)

    def test_red_first_madness_requires_human_approval(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        view = rt.apply_mode("狂奔档")
        self.assertIs(view.human_approval_required, True)


if __name__ == "__main__":
    unittest.main()
