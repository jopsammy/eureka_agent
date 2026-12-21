from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
add = '''
    def test_a_cause_does_not_override_presettled_success(self):
        """A HARD-1：registry 已预结算 succeeded 时，cause 到达不得让 finish 硬编码 failed。"""
        child = "ses_child_presettled"
        self.synth._state.settle_session(child, "succeeded")
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "id": "evt_presettled_cause",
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
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "completed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "succeeded")

'''
marker = '\nif __name__ == "__main__":'
s = s.replace(marker, add + marker, 1)
p.write_text(s, encoding='utf-8')
print('presettled test added')
