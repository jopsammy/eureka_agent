from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\channels\subagentState.ts')
s = p.read_text(encoding='utf-8')
s = s.replace(
    "export type FailureKind = 'error' | 'human_aborted' | 'timeout'",
    "export type FailureKind = 'error' | 'human_aborted' | 'timeout'\nexport type EvidenceKind = 'action_receipt' | 'cancel_reason'"
)
s = s.replace(
'''export interface StateTransition {
  from: SubagentState[]
  to: SubagentState[]
  failureKind?: FailureKind[]
}''',
'''export interface StateTransition {
  from: SubagentState[]
  to: SubagentState[]
  failureKind?: FailureKind[]
  evidence?: EvidenceKind[]
}'''
)
s = s.replace(
    "  { from: ['unknown'], to: ['succeeded', 'failed', 'cancelled'] }",
'''  { from: ['unknown'], to: ['succeeded', 'failed', 'cancelled'] },
  {
    from: ['succeeded', 'failed', 'cancelled'],
    to: ['failed'],
    failureKind: ['human_aborted', 'timeout', 'error'],
    evidence: ['action_receipt', 'cancel_reason']
  }'''
)
s = s.replace(
    "export const isLegalPath = (from: SubagentState, to: SubagentState, failureKind?: FailureKind): boolean => {",
'''export const isLegalPath = (
  from: SubagentState,
  to: SubagentState,
  failureKind?: FailureKind,
  evidenceKind?: EvidenceKind
): boolean => {'''
)
s = s.replace(
'''      for (const next of t.to) {
        if (next === to) {
          if (to !== 'failed') return true''',
'''      for (const next of t.to) {
        if (next === to) {
          if (t.evidence && t.evidence.length > 0 && (!evidenceKind || !t.evidence.includes(evidenceKind))) continue
          if (to !== 'failed') return true'''
)
s = s.replace(
'''  toLifecycle: string | null | undefined,
  failureKind?: FailureKind
): void => {
  const from = stateFromChildLifecycle(fromLifecycle)
  const to = stateFromChildLifecycle(toLifecycle)
  if (!isLegalPath(from, to, failureKind)) {''',
'''  toLifecycle: string | null | undefined,
  failureKind?: FailureKind,
  evidenceKind?: EvidenceKind
): void => {
  const from = stateFromChildLifecycle(fromLifecycle)
  const to = stateFromChildLifecycle(toLifecycle)
  if (!isLegalPath(from, to, failureKind, evidenceKind)) {'''
)
p.write_text(s, encoding='utf-8')
print('main mirror updated')
