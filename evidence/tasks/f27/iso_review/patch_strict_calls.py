from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\subagentTerminal.ts')
s = p.read_text(encoding='utf-8')
old = '''    subagentStateRegistry.settleFromEvidence(
      childSessionId,
      terminal,
      terminal === 'failed' ? (reason as FailureKind) : undefined
    )'''
new = '''    subagentStateRegistry.settleFromEvidence(
      childSessionId,
      terminal,
      terminal === 'failed' ? (reason as FailureKind) : undefined,
      undefined,
      { allowTerminalNoop: true }
    )'''
assert old in s
p.write_text(s.replace(old, new), encoding='utf-8')

p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\delegationAbort.ts')
s = p.read_text(encoding='utf-8')
old = "subagentStateRegistry.settleFromEvidence(childSessionId, 'failed', 'human_aborted')"
new = "subagentStateRegistry.settleFromEvidence(childSessionId, 'failed', 'human_aborted', undefined, { allowTerminalNoop: true })"
assert old in s
p.write_text(s.replace(old, new), encoding='utf-8')
print('call sites updated')
