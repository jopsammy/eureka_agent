# -*- coding: utf-8 -*-
"""f26 W4-M1b · WP7 kernel 配置 chatbox 投影自测。

覆盖：
- `chatbox_projection`：剥离 `agent.eureka` + 三族，保留 provider/model/其他 agent；
- `validate_chatbox_structure`：不要求 agent.eureka，只校验剩余值域；
- `apply_chatbox_config`：原子写、幂等、回读一致；
- 红先证：反事实（期望保留 eureka）必须失败。

运行（经 F40 适配器）：
    python -m pytest modules/模块3_控制面闸门/test_madoka_compiler_chatbox.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块3_控制面闸门/test_madoka_compiler_chatbox.py -q
"""

import json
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

import 模块3_控制面闸门.madoka_compiler as mc  # noqa: E402

RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"


def _full_config():
    return {
        "model": "Cherry-x/deepseek",
        "provider": {"Cherry-x": {"name": "Cherry-x", "models": {"deepseek": {"name": "deepseek"}}}},
        "agent": {
            "eureka": {"description": "Eureka", "mode": "all", "prompt": "You are Eureka"},
            "Homura": {"mode": "subagent", "prompt": "{file:Homura.md}"},
            "GN-004": {"mode": "subagent", "prompt": "{file:words.md}"},
            "Geass": {"mode": "subagent", "prompt": "{file:Geass.md}"},
            "general": {"permission": {"edit": {"**": "ask"}}},
        },
    }


class TestChatboxProjection(unittest.TestCase):
    def test_projection_strips_eureka_surface(self):
        projected = mc.chatbox_projection(_full_config())
        agents = projected.get("agent", {})
        for name in mc.EUREKA_ONLY_AGENTS:
            self.assertNotIn(name, agents, "chatbox 投影必须移除 %s" % name)
        self.assertIn("general", agents, "非 eureka agent 必须保留")
        self.assertEqual(projected["model"], "Cherry-x/deepseek")
        self.assertIn("provider", projected, "provider 必须保留")

    def test_projection_does_not_mutate_input(self):
        source = _full_config()
        mc.chatbox_projection(source)
        self.assertIn("eureka", source["agent"], "投影不得修改入参")

    def test_projection_drops_empty_agent_section(self):
        projected = mc.chatbox_projection(
            {"model": "m", "agent": {"eureka": {"mode": "all"}}}
        )
        self.assertNotIn("agent", projected)

    def test_is_eureka_only_agent(self):
        self.assertTrue(mc.is_eureka_only_agent("eureka"))
        self.assertTrue(mc.is_eureka_only_agent("GN-004"))
        self.assertFalse(mc.is_eureka_only_agent("general"))

    def test_validate_chatbox_accepts_stripped(self):
        mc.validate_chatbox_structure(mc.chatbox_projection(_full_config()))  # 不抛即通过

    def test_validate_chatbox_rejects_bad_value(self):
        with self.assertRaises(ValueError):
            mc.validate_chatbox_structure(
                {"agent": {"general": {"permission": {"edit": "bogus-effect"}}}}
            )


class TestApplyChatboxConfig(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._path = Path(self._tmp.name) / "opencode.json"
        self._path.write_text(json.dumps(_full_config(), ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_apply_strips_and_keeps_provider(self):
        changed = mc.apply_chatbox_config(str(self._path))
        self.assertTrue(changed)
        persisted = json.loads(self._path.read_text(encoding="utf-8"))
        self.assertNotIn("eureka", persisted.get("agent", {}))
        self.assertIn("provider", persisted)
        self.assertEqual(persisted["model"], "Cherry-x/deepseek")

    def test_apply_is_idempotent(self):
        self.assertTrue(mc.apply_chatbox_config(str(self._path)))
        self.assertFalse(mc.apply_chatbox_config(str(self._path)))

    def test_apply_no_eureka_surface_is_noop(self):
        only_general = {"provider": {}, "agent": {"general": {"permission": {}}}}
        self._path.write_text(json.dumps(only_general), encoding="utf-8")
        self.assertFalse(mc.apply_chatbox_config(str(self._path)))

    def test_cli_chatbox_apply(self):
        rc = mc.main(["--config", str(self._path), "--chatbox-apply"])
        self.assertEqual(rc, 0)
        persisted = json.loads(self._path.read_text(encoding="utf-8"))
        self.assertNotIn("eureka", persisted.get("agent", {}))

    def test_red_first_projection_keeps_eureka_counterfactual(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        mc.apply_chatbox_config(str(self._path))
        persisted = json.loads(self._path.read_text(encoding="utf-8"))
        # 反事实：若投影错误保留 eureka，本条期望 should-fail 会成立。
        self.assertIn("eureka", persisted.get("agent", {}))


if __name__ == "__main__":
    unittest.main()
