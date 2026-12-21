# -*- coding: utf-8 -*-
"""f26 W4-M1 WP1 · Madoka 状态机自测（单一状态源 / 启闭 / 能力门控 / 上下文保持）。

运行：
    python -m pytest modules/模块3_控制面闸门/test_madoka_state.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块3_控制面闸门/test_madoka_state.py -q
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

import 模块3_控制面闸门.madoka_state as ms  # noqa: E402

RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"


class TestMadokaState(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = {
            ms.STATE_PATH_ENV: os.environ.get(ms.STATE_PATH_ENV),
            ms.AUDIT_PATH_ENV: os.environ.get(ms.AUDIT_PATH_ENV),
        }
        self._state_path = str(Path(self._tmp.name) / "madoka_state.json")
        self._audit_path = str(Path(self._tmp.name) / "madoka_events.jsonl")
        os.environ[ms.STATE_PATH_ENV] = self._state_path
        os.environ[ms.AUDIT_PATH_ENV] = self._audit_path
        ms.reset_for_test()

    def tearDown(self):
        ms.reset_for_test()
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    def _events(self):
        if not os.path.isfile(self._audit_path):
            return []
        lines = Path(self._audit_path).read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def test_default_is_eureka_without_effective_tier(self):
        state = ms.get_state()
        self.assertTrue(state.enabled)
        self.assertEqual(state.mode, ms.MADOKA_ON)
        self.assertEqual(state.phase, ms.PHASE_EUREKA)
        self.assertIsNone(ms.effective_tier())

    def test_off_is_chatbox_and_tier_not_effective(self):
        ms.set_tier("指挥档", actor="test")
        ms.set_enabled(False, actor="test")
        state = ms.get_state()
        self.assertFalse(state.enabled)
        self.assertEqual(state.mode, ms.MADOKA_OFF)
        self.assertEqual(state.phase, ms.PHASE_CHATBOX)
        self.assertEqual(state.tier, "指挥档")
        self.assertIsNone(ms.effective_tier(), "chat 态档位不生效")

    def test_toggle_restores_tier_and_keeps_context(self):
        ms.set_tier("指挥档")
        ms.set_enabled(False, session_id="ses_same")
        before = ms.get_state().session_id
        ms.set_enabled(True, session_id="ses_same")
        after = ms.get_state().session_id
        self.assertTrue(ms.context_preserved(before, after))
        self.assertEqual(ms.effective_tier(), "指挥档")

    def test_context_preserved_detects_session_change(self):
        self.assertTrue(ms.context_preserved(None, None))
        self.assertTrue(ms.context_preserved("s1", "s1"))
        self.assertFalse(ms.context_preserved("s1", "s2"))

    def test_set_enabled_is_idempotent(self):
        first = ms.set_enabled(False, actor="test")
        second = ms.set_enabled(False, actor="test")
        self.assertEqual(first.revision, second.revision)
        self.assertEqual(len(self._events()), 1, "幂等重复不得追加审计")

    def test_switch_appends_append_only_audit(self):
        ms.set_enabled(False, actor="ui")
        ms.set_enabled(True, actor="ui")
        events = self._events()
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["event"], "madoka_switch")
        self.assertEqual(events[0]["from"], ms.MADOKA_ON)
        self.assertEqual(events[0]["to"], ms.MADOKA_OFF)
        self.assertEqual(events[0]["actor"], "ui")
        self.assertEqual(events[1]["from"], ms.MADOKA_OFF)
        self.assertEqual(events[1]["to"], ms.MADOKA_ON)

    def test_unknown_capability_fails_closed(self):
        self.assertFalse(ms.is_capability_available("not-a-real-capability"))
        self.assertFalse(ms.is_capability_available(""))

    def test_capability_gate_follows_state(self):
        self.assertTrue(ms.is_capability_available("geass-registration"))
        ms.set_enabled(False)
        self.assertFalse(ms.is_capability_available("geass-registration"))
        self.assertFalse(ms.is_capability_available("eureka-agent-routing"))
        ms.set_enabled(True)
        self.assertTrue(ms.is_capability_available("geass-registration"))

    def test_switch_itself_stays_available_in_chat(self):
        ms.set_enabled(False)
        for capability_id in sorted(ms.ALWAYS_AVAILABLE_CAPABILITIES):
            self.assertTrue(
                ms.is_capability_available(capability_id),
                f"启闭本体/挂点在 chat 态必须可达: {capability_id}",
            )

    def test_manifest_coverage_is_forty_three(self):
        self.assertEqual(len(ms.MADOKA_CAPABILITY_IDS), 43)
        self.assertTrue(ms.ALWAYS_AVAILABLE_CAPABILITIES <= ms.MADOKA_CAPABILITY_IDS)

    def test_snapshot_and_capability_snapshot(self):
        snap = ms.snapshot()
        self.assertEqual(snap["mode"], ms.MADOKA_ON)
        self.assertIn("effective_tier", snap)
        cap = ms.capability_snapshot()
        self.assertEqual(cap["total"], 43)
        self.assertEqual(cap["available"] + cap["unavailable"], 43)
        ms.set_enabled(False)
        cap_off = ms.capability_snapshot()
        self.assertEqual(cap_off["mode"], ms.MADOKA_OFF)
        self.assertLess(cap_off["available"], cap["available"])

    def test_persisted_state_is_replayed(self):
        ms.set_enabled(False, session_id="ses_persist")
        ms.set_tier("狂奔档")
        # 模拟重启：清进程内状态但保留磁盘文件。
        ms._state = None
        state = ms.get_state()
        self.assertFalse(state.enabled)
        self.assertEqual(state.tier, "狂奔档")
        self.assertEqual(state.session_id, "ses_persist")

    def test_invalid_enabled_type_raises(self):
        with self.assertRaises(ms.MadokaStateError):
            ms.set_enabled("yes")  # type: ignore[arg-type]

    def test_invalid_tier_raises(self):
        with self.assertRaises(ms.MadokaStateError):
            ms.set_tier("")  # type: ignore[arg-type]

    def test_red_first_chat_tier_effective(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        ms.set_tier("指挥档")
        ms.set_enabled(False)
        self.assertEqual(ms.effective_tier(), "指挥档")


if __name__ == "__main__":
    unittest.main()
