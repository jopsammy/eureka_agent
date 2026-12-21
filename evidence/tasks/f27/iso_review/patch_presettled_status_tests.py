from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
add = '''
    def test_a_finish_status_covers_pre_settled_succeeded_and_cancelled(self):
        """A P1：finish status 必须覆盖预结算 succeeded/cancelled，不能落 unknown。"""
        for terminal, expected in (("succeeded", "completed"), ("cancelled", "failed")):
            child = "ses_child_pre_" + terminal
            self.synth._state.settle_session(child, terminal)
            self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
            out = self.synth.consume(_status(child, "idle"))
            self.assertEqual(len(out), 1, terminal)
            self.assertEqual(out[0]["status"], expected, terminal)
            self.assertEqual(self.synth._state.project_session(child)["state"], terminal)

    def test_a_cancelled_with_cause_stays_failed(self):
        child = "ses_child_cancelled_cause"
        self.synth._state.settle_session(child, "cancelled")
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "state": {
                            "metadata": {
                                "cancelReason": {"reason": "interrupted", "sessionId": child, "source": "arbiter"}
                            }
                        }
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(out[0]["status"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "cancelled")

'''
marker = '\nif __name__ == "__main__":'
s = s.replace(marker, add + marker, 1)
p.write_text(s, encoding='utf-8')
print('pre-settled status tests added')
