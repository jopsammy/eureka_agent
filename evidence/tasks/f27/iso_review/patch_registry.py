from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\subagentState.ts')
s = p.read_text(encoding='utf-8')
s = s.replace(
'''export interface SubagentStateRecord {
  sessionId: string
  state: SubagentState
  failureKind?: FailureKind
  stateVersion: number
  asOf: number
}''',
'''export interface SubagentStateRecord {
  sessionId: string
  state: SubagentState
  failureKind?: FailureKind
  stateVersion: number
  asOf: number
  /** 最近一次终态重置证据（action_receipt / cancel_reason）；普通转移不写。 */
  lastEvidence?: TransitionEvidence & { priorState: SubagentState }
  /** 终态重置审计（有界 16 条；普通转移不写）。 */
  audit?: Array<TransitionEvidence & { priorState: SubagentState }>
}''')
start = s.index('  apply(sessionId: string, to: SubagentState')
end = s.index('  spawn(sessionId: string, at?: number)')
new = '''  apply(
    sessionId: string,
    to: SubagentState,
    opts: {
      failureKind?: FailureKind
      at?: number
      evidence?: TransitionEvidence
    } = {}
  ): SubagentStateRecord {
    const cur = this.get(sessionId)
    if (cur.state === to && cur.failureKind === opts.failureKind) return cur
    assertLegalTransition(cur.state, to, opts.failureKind, opts.evidence)
    const at = opts.at ?? this.nowFn()
    const evidence = opts.evidence
      ? { ...opts.evidence, at: opts.evidence.at || at, priorState: cur.state }
      : undefined
    const next: SubagentStateRecord = {
      sessionId,
      state: to,
      failureKind: to === 'failed' ? opts.failureKind : undefined,
      stateVersion: STATE_VERSION,
      asOf: at,
      ...(evidence
        ? {
            lastEvidence: evidence,
            audit: [...(cur.audit ?? []), evidence].slice(-16)
          }
        : {})
    }
    this.records.set(sessionId, next)
    for (const l of this.listeners) {
      try {
        l(next)
      } catch {
        /* listener 隔离：单个订阅者异常不影响状态权威 */
      }
    }
    return next
  }

  /**
   * 依契约图逐步合法转移至目标（禁止跳步）。
   * 1.1.0：终态→failed 仅当携带 action_receipt / cancel_reason 证据时允许，
   * 且直接走 apply（不 remove、不重造历史）。
   */
  driveTo(
    sessionId: string,
    to: SubagentState,
    opts: { failureKind?: FailureKind; at?: number; evidence?: TransitionEvidence } = {}
  ): SubagentStateRecord {
    const cur = this.get(sessionId)
    if (cur.state === to) return cur
    if (isTerminalState(cur.state)) {
      if (cur.state === 'unknown' && (to === 'succeeded' || to === 'failed' || to === 'cancelled')) {
        // unknown 可逆：继续走图。
      } else if (to === 'failed' && opts.evidence) {
        // 终态重置边：证据门在 apply/assertLegalTransition 内求值。
        return this.apply(sessionId, 'failed', opts)
      } else {
        return cur
      }
    }
    const path = shortestTransitionPath(cur.state, to, opts.failureKind)
    if (!path) {
      throw new SubagentStateError(`driveTo: 从 ${cur.state} 无可达 ${to} 的合法路径`)
    }
    let last = cur
    for (let i = 0; i < path.length; i++) {
      const isLast = i === path.length - 1
      last = this.apply(sessionId, path[i], {
        failureKind: isLast ? opts.failureKind : undefined,
        at: opts.at,
        evidence: isLast ? opts.evidence : undefined
      })
    }
    return last
  }

'''
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('record/apply/drive updated')
