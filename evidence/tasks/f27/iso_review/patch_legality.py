from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\subagentState.ts')
s = p.read_text(encoding='utf-8')
start = s.index('export const isLegalTransition')
end = s.index('export const deriveProjections')
new = '''export const isLegalTransition = (
  from: unknown,
  to: unknown,
  failureKind?: FailureKind,
  evidence?: Pick<TransitionEvidence, 'kind'>
): boolean => {
  if (typeof from !== 'string' || typeof to !== 'string') return false
  if (!STATE_SET.has(from) || !STATE_SET.has(to)) return false
  if (from === to) return true
  for (const t of TRANSITIONS) {
    if (!t.from.includes(from as SubagentState)) continue
    if (!t.to.includes(to as SubagentState)) continue
    if (t.evidence && t.evidence.length > 0) {
      if (!evidence || !t.evidence.includes(evidence.kind)) continue
    }
    if (to !== 'failed') return true
    if (!t.failureKind || t.failureKind.length === 0) return true
    if (failureKind === undefined) return true
    if (t.failureKind.includes(failureKind)) return true
  }
  return false
}

/** 非法转移 fail-loud（禁止静默兜底）。 */
export const assertLegalTransition = (
  from: unknown,
  to: unknown,
  failureKind?: FailureKind,
  evidence?: Pick<TransitionEvidence, 'kind'>
): void => {
  if (typeof from !== 'string' || !STATE_SET.has(from)) {
    throw new SubagentStateError(`非法状态值 from=${String(from)}（不在封闭枚举内）`)
  }
  if (typeof to !== 'string' || !STATE_SET.has(to)) {
    throw new SubagentStateError(`非法状态值 to=${String(to)}（不在封闭枚举内）`)
  }
  if (!isLegalTransition(from, to, failureKind, evidence)) {
    throw new SubagentStateError(
      `非法状态转移 ${from} → ${to}${failureKind ? `(${failureKind})` : ''}${
        evidence ? `[${evidence.kind}]` : ''
      }（违背 subagent_state.schema.json 转移表）`
    )
  }
}

'''
p.write_text(s[:start] + new + s[end:], encoding='utf-8')
print('legality updated')
