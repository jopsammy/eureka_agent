from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
add = '''
    def test_r8_terminal_failed_without_evidence_is_fail_loud(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        reg.drive_to("c-strict", "running")
        reg.settle_from_evidence("c-strict", "succeeded")
        with self.assertRaises(m.SubagentStateError):
            reg.settle_from_evidence("c-strict", "failed", "human_aborted")
        self.assertEqual(reg.get("c-strict")["state"], "succeeded")
        # 显式 allow_terminal_noop 才允许 no-op（旧调用方兼容入口）
        self.assertEqual(
            reg.settle_from_evidence("c-strict", "failed", "human_aborted", allow_terminal_noop=True)["state"],
            "succeeded",
        )

'''
marker = '    def test_r5_subscription(self):'
s = s.replace(marker, add + marker, 1)
p.write_text(s, encoding='utf-8')
print('python strict test added')
