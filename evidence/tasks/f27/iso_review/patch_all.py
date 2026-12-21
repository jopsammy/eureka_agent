from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
s = s.replace('    "FAILURE_KINDS",\n', '    "FAILURE_KINDS",\n    "EVIDENCE_KINDS",\n')
s = s.replace('    "settle_session",\n', '    "settle_session",\n    "reconcile_terminal",\n')
p.write_text(s, encoding='utf-8')
print('all updated')
