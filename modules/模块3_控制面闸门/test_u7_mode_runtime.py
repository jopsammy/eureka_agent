# -*- coding: utf-8 -*-
"""f26 WP2 档位注入运行时自测（U7 → U3）。

运行：``python -m pytest modules/模块3_控制面闸门/test_u7_mode_runtime.py -q``
红先证：``F26_RED_FIRST=1 python -m pytest ... -k red_first -q``
"""

import json
import os
import sys
import tempfile
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_PROJECT_ROOT = os.path.dirname(_PACKAGE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402
import 模块3_控制面闸门.u7_mode_runtime as rt  # noqa: E402
from 模块3_控制面闸门.u7_mode_runtime import ModeRuntimeError  # noqa: E402
import 模块7_档位配置器.u7_mode_configurator as u7  # noqa: E402

_PUBLIC_PRESETS = os.path.join(
    _PROJECT_ROOT, "public", "config_template", "governance_mode_preset.presets.json"
)

RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"


def _compile(preset_name):
    return u7.compile_to_u3_strategy(u7.load_preset(preset_name))


def _write_council_presets(tmpdir):
    """构造含第四档的临时 presets（public 未落盘前跑议会档测试用；不改 public）。"""
    with open(_PUBLIC_PRESETS, "r", encoding="utf-8") as handle:
        document = json.load(handle)
    modes = document["modes"]
    if "指挥·议会档" not in modes:
        council = dict(modes["指挥档"])
        council["mode_name"] = "指挥·议会档"
        council["description"] = "议会（测试临时真值）"
        modes["指挥·议会档"] = council
    document["version"] = "1.2.0"
    target = os.path.join(tmpdir, "presets_council.json")
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(document, handle, ensure_ascii=False)
    return target


class _AskRule:
    name = "f26-test-ask-rule"

    def decide(self, context):  # noqa: ANN001
        return "ask"


class _DenyRule:
    name = "f26-test-deny-rule"

    def decide(self, context):  # noqa: ANN001
        return "deny"


class TestTierApplication(unittest.TestCase):
    def setUp(self):
        self._saved_rules = dict(gate._RULE_REGISTRY)
        gate._RULE_REGISTRY.clear()
        rt.reset_runtime()
        rt.register_preset_compiler(_compile)

    def tearDown(self):
        gate._RULE_REGISTRY.clear()
        gate._RULE_REGISTRY.update(self._saved_rules)
        rt.register_preset_compiler(None)
        rt.reset_runtime()

    # T1 常规档（贤者）
    def test_sage_applies_ask(self):
        expected = "allow" if RED_FIRST else "ask"
        view = rt.apply_mode("常规档")
        self.assertEqual(view.default_reply, expected)
        self.assertEqual(gate.get_default_reply(), expected)
        self.assertTrue(gate.is_ec7_enabled())
        self.assertEqual(gate.evaluate({}), expected)

    # T2 指挥档
    def test_command_applies_allow_with_ec7(self):
        expected = "ask" if RED_FIRST else "allow"
        view = rt.apply_mode("指挥档")
        self.assertEqual(view.default_reply, expected)
        self.assertTrue(view.ec7_enabled)
        self.assertTrue(view.auto_continue)
        self.assertTrue(view.review_court_active)
        self.assertEqual(gate.evaluate({}), expected)

    # T3 狂奔档（疯狂）
    def test_madness_applies_allow_without_ec7(self):
        view = rt.apply_mode("狂奔档")
        self.assertEqual(view.default_reply, "allow")
        self.assertFalse(view.ec7_enabled)
        self.assertTrue(view.review_court_active)
        self.assertFalse(gate.is_ec7_enabled())
        self.assertEqual(gate.evaluate({}), "allow")

    # T4 EC-7 关闭后 ask 规则降级为 allow，deny 仍 deny（审查庭/治理拒绝不受影响）
    def test_ec7_off_downgrades_ask_but_not_deny(self):
        rt.apply_mode("狂奔档")
        gate.register_decision_rule(_AskRule())
        self.assertEqual(gate.evaluate({}), "allow")
        gate.register_decision_rule(_DenyRule())
        self.assertEqual(gate.evaluate({}), "deny")

    # T5 指挥档 EC-7 开启：ask 规则保持 ask（设计分叉仍可请示）
    def test_command_keeps_ask(self):
        rt.apply_mode("指挥档")
        gate.register_decision_rule(_AskRule())
        expected = "allow" if RED_FIRST else "ask"
        self.assertEqual(gate.evaluate({}), expected)

    # T6 review_court_active=False 必须拒绝（I1/I12）
    def test_review_court_must_stay_active(self):
        with self.assertRaises(ModeRuntimeError):
            rt.apply_strategy(
                {
                    "default_reply": "allow",
                    "ec7_enabled": True,
                    "auto_continue": True,
                    "review_court_active": False,
                }
            )

    # T7 未注入编译器 → ModeRuntimeError（不静默兜底）
    def test_compile_mode_requires_compiler(self):
        rt.register_preset_compiler(None)
        with self.assertRaises(ModeRuntimeError):
            rt.compile_mode("常规档")

    # T8 重复应用幂等
    def test_repeated_apply_is_idempotent(self):
        first = rt.apply_mode("指挥档")
        second = rt.apply_mode("指挥档")
        self.assertEqual(first, second)
        self.assertEqual(gate.get_default_reply(), "allow")
        self.assertTrue(gate.is_ec7_enabled())

    # T9 未知档位向上抛 PresetNotFoundError
    def test_unknown_preset_propagates(self):
        with self.assertRaises(u7.PresetNotFoundError):
            rt.apply_mode("不存在档位")

    # T10 reset 恢复默认（透传档）
    def test_reset_restores_defaults(self):
        rt.apply_mode("狂奔档")
        rt.reset_runtime()
        self.assertEqual(gate.get_default_reply(), "allow")
        self.assertTrue(gate.is_ec7_enabled())
        self.assertIsNone(rt.get_strategy())

    # 红先证判据（反事实）——仅 RED_FIRST=1 时收集
    def test_red_first_sage_is_allow(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        view = rt.apply_mode("常规档")
        self.assertEqual(view.default_reply, "allow")


class TestCouncilApplication(unittest.TestCase):
    """2026-12-08：第四档「指挥·议会档」运行期应用（规则面等同指挥档）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._saved = os.environ.get(u7.ENV_PRESETS_PATH)
        os.environ[u7.ENV_PRESETS_PATH] = _write_council_presets(self._tmp.name)
        self.addCleanup(self._restore_env)
        self._saved_rules = dict(gate._RULE_REGISTRY)
        gate._RULE_REGISTRY.clear()
        rt.reset_runtime()
        rt.register_preset_compiler(_compile)

    def _restore_env(self):
        if self._saved is None:
            os.environ.pop(u7.ENV_PRESETS_PATH, None)
        else:
            os.environ[u7.ENV_PRESETS_PATH] = self._saved

    def tearDown(self):
        gate._RULE_REGISTRY.clear()
        gate._RULE_REGISTRY.update(self._saved_rules)
        rt.register_preset_compiler(None)
        rt.reset_runtime()

    def test_council_applies_like_command(self):
        view = rt.apply_mode("指挥·议会档")
        self.assertEqual(view.default_reply, "allow")
        self.assertTrue(view.ec7_enabled)
        self.assertTrue(view.auto_continue)
        self.assertTrue(view.review_court_active)
        self.assertTrue(view.human_approval_required)
        self.assertEqual(rt.get_mode_name(), "指挥·议会档")
        self.assertEqual(gate.evaluate({}), "allow")

    def test_council_repeated_apply_idempotent(self):
        first = rt.apply_mode("指挥·议会档")
        second = rt.apply_mode("指挥·议会档")
        self.assertEqual(first, second)
        self.assertEqual(rt.get_mode_name(), "指挥·议会档")


if __name__ == "__main__":
    unittest.main()