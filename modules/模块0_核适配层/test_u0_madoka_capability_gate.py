# -*- coding: utf-8 -*-
"""f26 W4-M1b · WP7 桥面 madoka 能力门控自测。

覆盖：
- `u0_madoka_capability_gate` 纯门控（chat 拒绝 / eureka 放行 / fail-closed）；
- 提示段 madoka 组合（chat 写空段 ⇒ 纪律段不注入）；
- 自压缩组合门（chat 态即便档位=指挥也不可达）；
- 桥端点的接线（源码级静态断言：checkpoint/blackbox/hsg/submit/summarize 均调用门控）。

运行（经 F40 适配器）：
    python -m pytest modules/模块0_核适配层/test_u0_madoka_capability_gate.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_madoka_capability_gate.py -q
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
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

import 模块0_核适配层.u0_madoka_capability_gate as cg  # noqa: E402
import 模块0_核适配层.u0_madoka_gate as mg  # noqa: E402
import 模块0_核适配层.u0_prompt_segment_sink as sink  # noqa: E402
import 模块3_控制面闸门.madoka_state as ms  # noqa: E402
import 模块3_控制面闸门.u7_mode_runtime as rt  # noqa: E402
import 模块7_档位配置器.u7_mode_configurator as u7  # noqa: E402

RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"

_BRIDGE_SOURCE = Path(__file__).with_name("u0_http_bridge.py")


def _compile(preset_name):
    return u7.compile_to_u3_strategy(u7.load_preset(preset_name))


class _MadokaTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = {
            ms.STATE_PATH_ENV: os.environ.get(ms.STATE_PATH_ENV),
            ms.AUDIT_PATH_ENV: os.environ.get(ms.AUDIT_PATH_ENV),
        }
        os.environ[ms.STATE_PATH_ENV] = str(Path(self._tmp.name) / "madoka_state.json")
        os.environ[ms.AUDIT_PATH_ENV] = str(Path(self._tmp.name) / "madoka_events.jsonl")
        ms.reset_for_test()
        rt.reset_runtime()
        rt.register_preset_compiler(_compile)

    def tearDown(self):
        rt.register_preset_compiler(None)
        rt.reset_runtime()
        ms.reset_for_test()
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()


class TestBridgeCapabilityGate(_MadokaTestBase):
    def test_eureka_allows_all_bridge_capabilities(self):
        for capability_id in cg.BRIDGE_CAPABILITY_IDS:
            self.assertIsNone(
                cg.bridge_rejection(capability_id),
                "eureka 态应放行 %s" % capability_id,
            )
            self.assertTrue(cg.bridge_capability_available(capability_id))

    def test_chat_rejects_all_bridge_capabilities_with_reason(self):
        mg.set_enabled(False, actor="test")
        for capability_id in cg.BRIDGE_CAPABILITY_IDS:
            rejection = cg.bridge_rejection(capability_id)
            self.assertIsNotNone(rejection, "chat 态应拒绝 %s" % capability_id)
            self.assertEqual(rejection["error"]["code"], cg.MADOKA_INACTIVE_CODE)
            self.assertEqual(rejection["error"]["capability"], capability_id)
            self.assertIn("madoka 未生效", rejection["error"]["message"])

    def test_unknown_capability_fail_closed(self):
        # eureka 态也必须 fail-closed 拒绝未知能力 id（不把未知面当可用）。
        rejection = cg.bridge_rejection("not-a-real-capability")
        self.assertIsNotNone(rejection)
        self.assertEqual(rejection["error"]["code"], cg.MADOKA_INACTIVE_CODE)

    def test_bridge_capabilities_are_subset_of_state_source(self):
        unknown = cg.BRIDGE_CAPABILITY_IDS - ms.MADOKA_CAPABILITY_IDS
        self.assertEqual(unknown, frozenset(), "桥面能力必须是单一状态源清单子集")


class TestSegmentMadokaComposition(_MadokaTestBase):
    def test_segment_mode_for_write(self):
        self.assertEqual(cg.segment_mode_for_write("指挥档", True), "指挥档")
        self.assertEqual(cg.segment_mode_for_write("指挥档", False), "")

    def test_chat_writes_empty_segment_eureka_writes_discipline(self):
        target = Path(self._tmp.name) / "active.md"
        eureka_text = sink.write_active_segment(
            cg.segment_mode_for_write("指挥档", True), path=target
        )
        self.assertIn("指挥模式行为纪律", eureka_text)
        chat_text = sink.write_active_segment(
            cg.segment_mode_for_write("指挥档", False), path=target
        )
        self.assertEqual(chat_text, "", "chat 态 active 段必须为空（纪律段不注入）")
        self.assertEqual(sink.read_active_segment(path=target), "")

    def test_compaction_composes_madoka_even_when_tier_command(self):
        rt.apply_mode("指挥档")
        self.assertTrue(mg.compaction_available("指挥档", gate=u7.self_compaction_gate))
        mg.set_enabled(False, actor="test")
        # 档位仍是指挥档（chat 态不生效），但 madoka 关 → 自压缩恒不可达。
        self.assertFalse(
            mg.compaction_available("指挥档", gate=u7.self_compaction_gate),
            "chat 态自压缩必须不可达（组合门外层）",
        )


class TestBridgeWiringStatic(unittest.TestCase):
    """源码级静态断言：桥端点确实调用门控/组合门（防止实现点漏接）。"""

    def setUp(self):
        self._src = _BRIDGE_SOURCE.read_text(encoding="utf-8")

    def test_gate_import_present(self):
        self.assertIn("u0_madoka_capability_gate as _cap_gate", self._src)

    def test_checkpoint_gated(self):
        self.assertIn('_reject_if_madoka_off("bridge-checkpoint-prompt")', self._src)

    def test_blackbox_gated(self):
        self.assertGreaterEqual(self._src.count('_reject_if_madoka_off("blackbox-capability")'), 3)

    def test_hsg_gated(self):
        self.assertGreaterEqual(self._src.count('_reject_if_madoka_off("u6-signal-gateway")'), 2)

    def test_submit_gated(self):
        self.assertIn('_reject_if_madoka_off("u0-bridge-spawn")', self._src)

    def test_summarize_uses_composed_gate(self):
        self.assertIn("_madoka_gate.compaction_available(", self._src)

    def test_segment_write_uses_capability_gate(self):
        self.assertIn("_cap_gate.segment_mode_for_write(", self._src)

    def test_red_first_wiring_counterfactual(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        # 反事实：若 checkpoint 未接线，本条期望命中 → 实际缺失 → 必须失败。
        self.assertIn(
            '_reject_if_madoka_off("bridge-checkpoint-prompt-UNWIRED")', self._src
        )


if __name__ == "__main__":
    unittest.main()
