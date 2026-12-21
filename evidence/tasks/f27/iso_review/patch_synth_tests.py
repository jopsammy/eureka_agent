from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
marker = '''

if __name__ == "__main__":'''
add = '''
    def test_a_late_cancel_reason_corrects_already_completed(self):
        """A HARD-1：idle 先 completed，随后 cancelReason 到 → correction failed（证据门）。"""
        child = "ses_child_cancel_late"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        first = self.synth.consume(_status(child, "idle"))
        self.assertEqual(first[0]["status"], "completed")
        late = self.synth.consume(
            {
                "id": "evt_late_cause",
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "type": "tool",
                        "tool": "task",
                        "state": {
                            "status": "error",
                            "metadata": {
                                "cancelReason": {
                                    "reason": "interrupted",
                                    "sessionId": child,
                                    "source": "arbiter",
                                }
                            },
                        },
                    }
                },
            }
        )
        self.assertEqual(len(late), 1)
        self.assertEqual(late[0]["type"], "subagent-finish")
        self.assertEqual(late[0]["status"], "failed")
        self.assertTrue(late[0]["correction"])
        self.assertEqual(self.synth._state.project_session(child)["state"], "failed")
        # 同一 cause 重放不得重复 correction
        self.assertEqual(
            self.synth.consume(
                {
                    "id": "evt_late_cause",
                    "type": "message.part.updated",
                    "data": {"part": {"state": {"metadata": {"cancelReason": {"reason": "interrupted", "sessionId": child}}}}},
                }
            ),
            [],
        )

    def test_a_idle_without_busy_finishes_completed_for_real_short_task(self):
        """A HARD-1 liveness：出生即 idle（但 birth 已 feed busy）不再永久 settling。"""
        child = "ses_child_short"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "completed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "succeeded")

    def test_a_engine_interrupted_is_not_human_aborted(self):
        """A HARD-1 归因：source=engine 的 interrupted 不得冒充 human_aborted。"""
        child = "ses_child_cancel_engine"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "state": {
                            "metadata": {
                                "cancelReason": {"reason": "interrupted", "sessionId": child, "source": "engine"}
                            }
                        }
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(out[0]["status"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["failureKind"], "error")'''
assert marker in s
s = s.replace(marker, add + marker)
p.write_text(s, encoding='utf-8')
print('synth tests added')
