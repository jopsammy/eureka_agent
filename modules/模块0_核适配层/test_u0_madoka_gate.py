# -*- coding: utf-8 -*-
"""f26 W4-M1 · U0 madoka 门控消费点 + Q14 auto_continue 自测。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_madoka_gate.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_madoka_gate.py -q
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

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.u0_madoka_gate as mg  # noqa: E402
import 模块3_控制面闸门.madoka_state as ms  # noqa: E402
import 模块3_控制面闸门.u7_mode_runtime as rt  # noqa: E402
import 模块7_档位配置器.u7_mode_configurator as u7  # noqa: E402

RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"


def _compile(preset_name):
    return u7.compile_to_u3_strategy(u7.load_preset(preset_name))


class _FakeStore:
    def __init__(self, snapshot):
        self._snapshot = snapshot

    def snapshot(self, _submission_id):
        return dict(self._snapshot)


class TestMadokaGate(unittest.TestCase):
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

    def test_default_snapshot_is_eureka(self):
        snap = mg.snapshot()
        self.assertTrue(snap["enabled"])
        self.assertEqual(snap["mode"], ms.MADOKA_ON)
        self.assertIn("capabilities", snap)
        self.assertGreater(snap["capabilities"]["available"], 0)

    def test_chat_disables_governance_and_capabilities(self):
        self.assertTrue(mg.governance_available())
        mg.set_enabled(False, actor="test")
        self.assertFalse(mg.is_madoka_enabled())
        self.assertFalse(mg.governance_available())
        self.assertFalse(mg.capability_available("geass-registration"))
        self.assertTrue(mg.capability_available("madoka-switch"))

    def test_compaction_gate_composes_madoka(self):
        rt.apply_mode("指挥档")
        self.assertTrue(
            mg.compaction_available("指挥档", gate=u7.self_compaction_gate)
        )
        mg.set_enabled(False, actor="test")
        self.assertFalse(
            mg.compaction_available("指挥档", gate=u7.self_compaction_gate),
            "chat 态自压缩必须不可达",
        )

    def test_auto_continue_and_review_court_follow_state(self):
        rt.apply_mode("指挥档")
        self.assertTrue(mg.auto_continue_available())
        self.assertTrue(mg.review_court_available())
        mg.set_enabled(False, actor="test")
        self.assertFalse(mg.auto_continue_available())
        self.assertFalse(mg.review_court_available())
        self.assertTrue(mg.human_approval_required())


class TestAutoContinue(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved_env = {
            ms.STATE_PATH_ENV: os.environ.get(ms.STATE_PATH_ENV),
            ms.AUDIT_PATH_ENV: os.environ.get(ms.AUDIT_PATH_ENV),
        }
        os.environ[ms.STATE_PATH_ENV] = str(Path(self._tmp.name) / "madoka_state.json")
        os.environ[ms.AUDIT_PATH_ENV] = str(Path(self._tmp.name) / "madoka_events.jsonl")
        ms.reset_for_test()
        rt.reset_runtime()
        rt.register_preset_compiler(_compile)
        self._saved_store = gov._SUBMISSION_STORE
        self.prompt_calls = []
        self._saved_prompt = gov._STATE.get("send_prompt_fn")
        gov.configure(send_prompt_fn=self._mock_send_prompt)
        gov._reset_auto_continue_for_test()

    def tearDown(self):
        gov._SUBMISSION_STORE = self._saved_store
        gov.configure(send_prompt_fn=None)
        gov._STATE["send_prompt_fn"] = self._saved_prompt
        gov._reset_auto_continue_for_test()
        rt.register_preset_compiler(None)
        rt.reset_runtime()
        ms.reset_for_test()
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    async def _mock_send_prompt(self, session_id, prompt, agent=None):
        self.prompt_calls.append((session_id, prompt, agent))

    def _use_snapshot(self, **overrides):
        snapshot = {
            "status": "execution_succeeded",
            "session_id": "ses_parent",
        }
        snapshot.update(overrides)
        gov._SUBMISSION_STORE = _FakeStore(snapshot)

    def test_command_tier_auto_continues_once(self):
        rt.apply_mode("指挥档")
        self._use_snapshot()
        self.assertTrue(gov._maybe_auto_continue("sub_1"))
        self.assertEqual(len(self.prompt_calls), 1)
        session, text, agent = self.prompt_calls[0]
        self.assertEqual(session, "ses_parent")
        self.assertEqual(agent, "eureka")
        self.assertIn("自动续跑", text)

    def test_chat_state_never_auto_continues(self):
        rt.apply_mode("指挥档")
        ms.set_enabled(False, actor="test")
        self._use_snapshot()
        self.assertFalse(gov._maybe_auto_continue("sub_1"))
        self.assertEqual(self.prompt_calls, [])

    def test_non_success_status_does_not_continue(self):
        rt.apply_mode("指挥档")
        self._use_snapshot(status="execution_failed")
        self.assertFalse(gov._maybe_auto_continue("sub_1"))
        self.assertEqual(self.prompt_calls, [])

    def test_missing_session_does_not_continue(self):
        rt.apply_mode("指挥档")
        self._use_snapshot(session_id="")
        self.assertFalse(gov._maybe_auto_continue("sub_1"))
        self.assertEqual(self.prompt_calls, [])

    def test_idempotent_per_submission(self):
        rt.apply_mode("指挥档")
        self._use_snapshot()
        self.assertTrue(gov._maybe_auto_continue("sub_1"))
        self.assertFalse(gov._maybe_auto_continue("sub_1"))
        self.assertEqual(len(self.prompt_calls), 1)

    def test_session_budget(self):
        rt.apply_mode("指挥档")
        self._use_snapshot()
        for index in range(1, 7):
            gov._maybe_auto_continue("sub_%d" % index)
        self.assertEqual(
            len(self.prompt_calls), gov.AUTO_CONTINUE_MAX_PER_SESSION
        )

    def test_red_first_chat_still_continues(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        rt.apply_mode("指挥档")
        ms.set_enabled(False, actor="test")
        self._use_snapshot()
        self.assertTrue(gov._maybe_auto_continue("sub_1"))


if __name__ == "__main__":
    unittest.main()
