from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
old = '        self.assertEqual(sorted(m.FAILURE_KINDS), sorted(doc["properties"]["failureKinds"]["default"]))'
new = old + '\n        self.assertEqual(sorted(m.EVIDENCE_KINDS), sorted(doc["properties"]["evidenceKinds"]["default"]))'
assert old in s
s = s.replace(old, new)
old2 = '        self.assertFalse(m.is_legal_transition("unknown", "running"))'
new2 = old2 + '''
        self.assertFalse(m.is_legal_transition("succeeded", "failed", "human_aborted"))
        self.assertTrue(m.is_legal_transition("succeeded", "failed", "human_aborted", "action_receipt"))
        self.assertTrue(m.is_legal_transition("failed", "failed", "human_aborted", "cancel_reason"))'''
assert old2 in s
s = s.replace(old2, new2)
p.write_text(s, encoding='utf-8')
print('py tests updated')
