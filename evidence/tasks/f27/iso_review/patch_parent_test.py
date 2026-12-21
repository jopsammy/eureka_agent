from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
add = '''
    def test_a_parent_form_cancel_reason_uses_metadata_child_id(self):
        """A HARD-1 父形：cause.sessionId=父，metadata.sessionId=子，必须识别子。"""
        child = "ses_child_parent_form"
        parent = "ses_parent_form"
        self.synth.consume(_created(child, parent, TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "id": "evt_parent_form",
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "type": "tool",
                        "tool": "task",
                        "state": {
                            "status": "error",
                            "metadata": {
                                "sessionId": child,
                                "parentSessionId": parent,
                                "cancelReason": {
                                    "reason": "hung",
                                    "sessionId": parent,
                                    "silenceMs": 42_000,
                                    "source": "arbiter",
                                },
                            },
                        },
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["failureKind"], "timeout")

'''
marker = '\nif __name__ == "__main__":'
s = s.replace(marker, add + marker, 1)
p.write_text(s, encoding='utf-8')
print('parent-form test added')
