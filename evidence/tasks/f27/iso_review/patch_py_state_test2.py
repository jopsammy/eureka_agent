from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
marker = '    def test_r5_subscription(self):'
add = '''    def test_r7_evidence_terminal_reset_audit(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1_000_000)
        reg.drive_to("c-ev", "running")
        reg.settle_from_evidence("c-ev", "succeeded")
        with self.assertRaises(m.SubagentStateError):
            reg.apply("c-ev", "failed", "human_aborted")
        corrected = reg.reconcile_terminal("c-ev", "human_aborted", {
            "kind": "action_receipt", "id": "receipt-py-1", "source": "main_process_action", "at": 1_000_001,
        })
        self.assertEqual(corrected["state"], "failed")
        self.assertEqual(corrected["lastEvidence"]["priorState"], "succeeded")
        self.assertEqual(corrected["audit"][-1]["id"], "receipt-py-1")

'''
assert marker in s
s = s.replace(marker, add + marker)
p.write_text(s, encoding='utf-8')
print('py registry test added')
