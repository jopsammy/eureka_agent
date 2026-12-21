from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\subagentState.ts')
s = p.read_text(encoding='utf-8')
old = '''  driveTo(
    sessionId: string,
    to: SubagentState,
    opts: { failureKind?: FailureKind; at?: number; evidence?: TransitionEvidence } = {}
  ): SubagentStateRecord {'''
new = '''  driveTo(
    sessionId: string,
    to: SubagentState,
    opts: {
      failureKind?: FailureKind
      at?: number
      evidence?: TransitionEvidence
      allowTerminalNoop?: boolean
    } = {}
  ): SubagentStateRecord {'''
assert old in s
s = s.replace(old, new, 1)
old2 = '''      } else if (to === 'failed' && opts.evidence) {
        // 终态重置边：证据门在 apply/assertLegalTransition 内求值。
        return this.apply(sessionId, 'failed', opts)
      } else {
        return cur
      }'''
new2 = '''      } else if (to === 'failed' && opts.evidence) {
        // 终态重置边：证据门在 apply/assertLegalTransition 内求值。
        return this.apply(sessionId, 'failed', opts)
      } else if (to === 'failed' && cur.state !== 'failed' && !opts.allowTerminalNoop) {
        throw new SubagentStateError(
          `终态重置缺少证据：${cur.state} → failed（须 action_receipt / cancel_reason）`
        )
      } else {
        return cur
      }'''
assert old2 in s
s = s.replace(old2, new2, 1)
old3 = '''  settleFromEvidence(sessionId: string, to: 'succeeded' | 'failed' | 'cancelled', failureKind?: FailureKind, at?: number): SubagentStateRecord {
    return this.driveTo(sessionId, to, { failureKind, at })
  }'''
new3 = '''  settleFromEvidence(
    sessionId: string,
    to: 'succeeded' | 'failed' | 'cancelled',
    failureKind?: FailureKind,
    at?: number,
    opts: { allowTerminalNoop?: boolean } = {}
  ): SubagentStateRecord {
    return this.driveTo(sessionId, to, { failureKind, at, ...opts })
  }'''
assert old3 in s
s = s.replace(old3, new3, 1)
p.write_text(s, encoding='utf-8')
print('renderer strict no-op added')
