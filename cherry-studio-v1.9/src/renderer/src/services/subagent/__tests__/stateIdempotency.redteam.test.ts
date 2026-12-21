/**
 * 红队验证（2026-12-15）：渲染层状态幂等 —— 状态机 / terminalFacts / 终态帧 / 词表双镜像。
 * 对应剧本 R-A01..A15（R-A05/A06/A07/A09/A10 的帧回调部分在 SubagentIdempotency.redteam.test.ts）。
 * 纪律：只读生产代码；本文件仅新增测试；发现 GAP 的失败断言保留。
 */
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { beforeEach, describe, expect, it, vi } from 'vitest'

const loggerMocks = vi.hoisted(() => ({
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))
vi.mock('@logger', () => ({ loggerService: { withContext: () => loggerMocks } }))

const fakeDb = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const table = {
    async put(record: { id: string }) {
      store.set(record.id, JSON.parse(JSON.stringify(record)))
    },
    async bulkPut(records: Array<{ id: string }>) {
      for (const record of records) store.set(record.id, JSON.parse(JSON.stringify(record)))
    },
    async update(key: string, changes: Record<string, unknown>) {
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...JSON.parse(JSON.stringify(changes)) })
      return 1
    },
    async get(key: string) {
      return store.get(key) ? JSON.parse(JSON.stringify(store.get(key))) : undefined
    }
  }
  return { table, reset: () => store.clear() }
})
vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fakeDb.table },
  db: { message_blocks: fakeDb.table }
}))
vi.mock('@renderer/store/messageBlock', () => ({
  updateOneBlock: (payload: { id: string; changes: Record<string, unknown> }) => ({
    type: 'messageBlock/updateOneBlock',
    payload
  }),
  MessageBlockStatus: {
    PENDING: 'pending',
    PROCESSING: 'processing',
    STREAMING: 'streaming',
    WRITING: 'writing',
    PAUSED: 'paused',
    SUCCESS: 'success',
    DONE: 'done',
    ERROR: 'error',
    FAILED: 'failed',
    CANCELLED: 'cancelled',
    UNKNOWN: 'unknown'
  },
  MessageBlockType: {
    MAIN_TEXT: 'main_text',
    SUBAGENT: 'subagent'
  }
}))
import { subagentStateRegistry, deriveProjections, mapMadokaStatus, SubagentStateError } from '../subagentState'
import {
  RESUMED_RUN_STALE_FRAME_GRACE_MS,
  clearTerminalFacts,
  currentRunIdOf,
  currentRunStartOf,
  isReplaySubagentStart,
  isStaleUnidentifiedFrameForChild,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  markResumedRunActive,
  noteRunIdEvidence,
  noteRunStartEvidence,
  rememberTerminalFact,
  resumedRunActiveAtOf,
  subscribeTerminalFacts,
  terminalFactHistoryOf,
  terminalFactOf,
  type TerminalFact
} from '../terminalFacts'
import {
  __resetTerminalFrameBlockDeferForTests,
  handleSubagentTerminal,
  isSubagentTerminalRawValue
} from '../subagentTerminal'

const factOf = (over: Partial<TerminalFact> = {}): TerminalFact => ({
  state: 'failed',
  endedAt: '2026-10-25T10:00:00.000Z',
  ...over
})

const clearFactStorageKeys = (): void => {
  for (const storage of [window.localStorage, window.sessionStorage]) {
    const keys: string[] = []
    for (let i = 0; i < storage.length; i += 1) {
      const key = storage.key(i)
      if (key && (key.startsWith('eureka:cluster-terminal-facts:') || key.startsWith('eureka:terminal-run-start:'))) {
        keys.push(key)
      }
    }
    for (const key of keys) storage.removeItem(key)
  }
}

beforeEach(() => {
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
  subagentStateRegistry.clear()
  clearTerminalFacts()
  clearFactStorageKeys()
  __resetTerminalFrameBlockDeferForTests()
  fakeDb.reset()
})

// ============ R-A01 ============
describe('R-A01 noteRunIdEvidence 同 runId 重复「new-run」幂等', () => {
  it('R-A01：同 runId new-run x5 ⇒ 第 1 次 supersede+notify，后续不重复通知/不改历史', () => {
    const child = 'ra01-child'
    rememberTerminalFact(child, factOf({ endedAt: '2099-01-01T00:00:00.000Z' }))
    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    noteRunIdEvidence(child, 'rs42', 'new-run')
    expect(calls, '第 1 次 supersede 必须 notify').toBe(1)
    const snapshot = JSON.stringify(latestTerminalFactOf(child))
    for (let i = 0; i < 4; i += 1) {
      noteRunIdEvidence(child, 'rs42', 'new-run')
    }
    off()
    expect(calls, '重复 new-run 不得重复 notify').toBe(1)
    expect(JSON.stringify(latestTerminalFactOf(child)), '重复投递不得改写历史 fact').toBe(snapshot)
    expect(terminalFactOf(child), '旧 fact 不再压制').toBeUndefined()
    expect(currentRunIdOf(child)).toBe('rs42')
    // 反事实红锚：若旧 fact 仍压制或重复通知，上两断言已抛。
    expect(() => expect(calls).toBe(2)).toThrow()
  })

  it('【新增】GAP 候选：同 runId 的 new-run 证据在「该 run 已写终态 fact」后重放 ⇒ 误把当前 run 的终态 fact supersede', () => {
    const child = 'ra01-new-duplicate-after-terminal'
    // 新 run 建立（无旧 fact）→ 该 run 正常终止并写入终态 fact（同 runId）
    noteRunIdEvidence(child, 'rs42', 'new-run')
    rememberTerminalFact(child, factOf({ state: 'failed', runId: 'rs42', endedAt: '2026-10-25T10:00:00.000Z' }))
    expect(terminalFactOf(child), '前置：当前 run 终态 fact 有效').toBeTruthy()

    // 同一 new-run 证据重放（重连/帧重发/调用方重试）
    noteRunIdEvidence(child, 'rs42', 'new-run')

    expect(latestTerminalFactOf(child)?.supersededAt, '当前 run 的终态 fact 不得被同 run 重复证据作废').toBeNull()
    expect(terminalFactOf(child), '终态 fact 应持续压制（不得复活已终止 run）').toBeTruthy()
  })
})

// ============ R-A02 ============
describe('R-A02 rememberTerminalFact 重复投递单调幂等', () => {
  it('R-A02：同 run 重复同 endedAt / 更晚 endedAt ⇒ 返回原值、不重复 notify、历史不增', () => {
    const child = 'ra02-child'
    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    const first = rememberTerminalFact(child, factOf({ endedAt: '2026-10-25T10:00:00.000Z' }))
    expect(calls).toBe(1)
    const same = rememberTerminalFact(child, factOf({ endedAt: '2026-10-25T10:00:00.000Z' }))
    const later = rememberTerminalFact(child, factOf({ endedAt: '2026-10-25T10:01:00.000Z' }))
    off()
    expect(same).toBe(first)
    expect(later).toBe(first)
    expect(calls).toBe(1)
    expect(terminalFactOf(child)?.endedAt).toBe('2026-10-25T10:00:00.000Z')
    expect(terminalFactHistoryOf(child)).toHaveLength(0)
  })

  it('【新增】GAP 候选：乱序更早 endedAt 到达 ⇒ 覆盖已存更晚 endedAt（单调不可逆被破坏）', () => {
    const child = 'ra02-out-of-order'
    rememberTerminalFact(child, factOf({ endedAt: '2026-10-25T10:05:00.000Z' }))
    rememberTerminalFact(child, factOf({ endedAt: '2026-10-25T10:00:00.000Z' }))
    expect(terminalFactOf(child)?.endedAt, '迟到旧 fact 不得把已确认的更晚 endedAt 回退').toBe(
      '2026-10-25T10:05:00.000Z'
    )
  })

  it('R-A02 边界：非法 endedAt 写入拒绝且不 notify', () => {
    const child = 'ra02-invalid'
    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    const result = rememberTerminalFact(child, factOf({ endedAt: 'not-a-date' }))
    off()
    expect(result).toBeUndefined()
    expect(calls).toBe(0)
    expect(latestTerminalFactOf(child)).toBeUndefined()
  })
})

// ============ R-A03 ============
describe('R-A03 时间边界（相等 / 毫秒 / 时钟回拨 / fail-closed）', () => {
  const at = (iso: string): number => Date.parse(iso)

  it('run 起点 == endedAt ⇒ 同 run（仍有效）；+1ms ⇒ 新 run（无效）', () => {
    const fact = factOf({ endedAt: '2026-10-25T10:00:00.000Z', runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T10:00:00.000Z'))).toBe(true)
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T10:00:00.001Z'))).toBe(false)
  })

  it('时钟回拨（run 起点早于 fact.runStartedAt）⇒ 仍同 run 有效', () => {
    const fact = factOf({ endedAt: '2026-10-25T10:00:00.000Z', runStartedAt: '2026-10-25T09:30:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T08:00:00.000Z'))).toBe(true)
  })

  it('noteRunStartEvidence 边界：== endedAt 不 supersede；+1ms supersede', () => {
    const a = 'ra03-equal'
    rememberTerminalFact(a, factOf({ endedAt: '2026-10-25T10:00:00.000Z' }))
    noteRunStartEvidence(a, at('2026-10-25T10:00:00.000Z'), 'boundary')
    expect(latestTerminalFactOf(a)?.supersededAt ?? null, '相等不 supersede（防时钟错位复活）').toBeNull()
    expect(terminalFactOf(a)).toBeTruthy()
    noteRunStartEvidence(a, at('2026-10-25T10:00:00.001Z'), 'boundary')
    expect(latestTerminalFactOf(a)?.supersededAt).toBeTruthy()
    expect(terminalFactOf(a)).toBeUndefined()
  })

  it('不可解析 endedAt / run 起点未知 ⇒ fail-closed 有效（不洗成运行中）', () => {
    expect(isTerminalFactActiveForRun(factOf({ endedAt: 'x' }), at('2026-10-25T12:00:00.000Z'))).toBe(true)
    expect(isTerminalFactActiveForRun(factOf(), null)).toBe(true)
    expect(isTerminalFactActiveForRun(factOf(), undefined)).toBe(true)
  })
})

// ============ R-A04 ============
describe('R-A04 有效性门 runId / 时间两门混用口径', () => {
  const at = (iso: string): number => Date.parse(iso)

  it('两侧都有 runId：只按 runId 判（同有效 / 异无效，忽略时间）', () => {
    const fact = factOf({ runId: 'run-old', endedAt: '2099-01-01T00:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'), 'run-old')).toBe(true)
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'), 'run-new')).toBe(false)
    expect(isTerminalFactActiveForRun(fact, null, 'run-new')).toBe(false)
  })

  it('仅一侧有 runId ⇒ 回退时间门（与 terminalFactOf 缺第三参不变量一致）', () => {
    const factWithRun = factOf({ runId: 'run-a', endedAt: '2026-10-25T10:00:00.000Z' })
    expect(isTerminalFactActiveForRun(factWithRun, at('2026-10-25T09:00:00.000Z'), null), 'activeRunId 缺 ⇒ 时间门有效').toBe(true)
    expect(isTerminalFactActiveForRun(factWithRun, at('2026-10-25T11:00:00.000Z'), null), 'activeRunId 缺 ⇒ 时间门无效').toBe(false)
    const factNoRun = factOf({ endedAt: '2026-10-25T10:00:00.000Z' })
    expect(isTerminalFactActiveForRun(factNoRun, at('2026-10-25T09:00:00.000Z'), 'run-b'), 'fact 缺 runId ⇒ 时间门').toBe(true)
    expect(isTerminalFactActiveForRun(factNoRun, at('2026-10-25T11:00:00.000Z'), 'run-b')).toBe(false)
  })

  it('空白 runId 视同缺失；terminalFactOf 与第三参口径一致', () => {
    const child = 'ra04-child'
    rememberTerminalFact(child, factOf({ runId: 'run-1', endedAt: '2099-01-01T00:00:00.000Z' }))
    noteRunIdEvidence(child, 'run-2')
    expect(currentRunIdOf(child)).toBe('run-2')
    expect(terminalFactOf(child), 'terminalFactOf runId 不匹配 ⇒ 不压制').toBeUndefined()
    expect(
      isTerminalFactActiveForRun(latestTerminalFactOf(child), null, 'run-2'),
      '同 runId 门直接求值结果一致'
    ).toBe(false)
    expect(isTerminalFactActiveForRun(factOf({ runId: '   ' }), null)).toBe(true)
  })
})

// ============ R-A07/A08 terminalFacts 旁表 ============
describe('R-A07/A08 resumed grace 旁表边界', () => {
  it('R-A07/A08：grace 窗精确边界（<=3000 拦截 / 3001 放行）；重复 resumed 刷新；未知 child false', () => {
    const t0 = 1_700_000_000_000
    markResumedRunActive('ra07-grace', 'rs1', t0)
    expect(isStaleUnidentifiedFrameForChild('ra07-grace', t0 + RESUMED_RUN_STALE_FRAME_GRACE_MS)).toBe(true)
    expect(isStaleUnidentifiedFrameForChild('ra07-grace', t0 + RESUMED_RUN_STALE_FRAME_GRACE_MS + 1)).toBe(false)
    markResumedRunActive('ra07-grace', 'rs2', t0 + 5000)
    expect(resumedRunActiveAtOf('ra07-grace')).toBe(t0 + 5000)
    expect(isStaleUnidentifiedFrameForChild('ra07-grace', t0 + 5000 + 1)).toBe(true)
    expect(isStaleUnidentifiedFrameForChild('ra07-unknown', t0)).toBe(false)
    expect(isStaleUnidentifiedFrameForChild(null, t0)).toBe(false)
  })

  it('R-A08：resumed 无 runId 且旧 fact endedAt 在未来 ⇒ 时间证据不 supersede（边界行为钉定）', () => {
    const child = 'ra08-future-fact'
    rememberTerminalFact(child, factOf({ endedAt: '2099-01-01T00:00:00.000Z' }))
    noteRunStartEvidence(child, Date.now(), 'resumed-frame')
    expect(currentRunStartOf(child)).not.toBeNull()
    // 当前实现：时间门仍判 active（fail-closed），此断言记录该口径。
    expect(terminalFactOf(child), '未来 endedAt 下无 runId resumed 证据按 fail-closed 仍压制').toBeTruthy()
  })
})

// ============ R-A12 mapMadokaStatus 双镜像 ============
describe('R-A12 mapMadokaStatus 双镜像语义表', () => {
  const mainPath = resolve(process.cwd(), 'src/main/services/agents/services/channels/subagentState.ts')

  const parseMainMapMadoka = (): Record<string, { to?: string; failureKind?: string } | null> => {
    const src = readFileSync(mainPath, 'utf-8')
    const start = src.indexOf('export const mapMadokaStatus')
    const end = src.indexOf('\n}', start)
    const body = src.slice(start, end)
    const out: Record<string, { to?: string; failureKind?: string } | null> = {}
    let pending: string[] = []
    for (const rawLine of body.split('\n')) {
      const line = rawLine.trim()
      const caseMatch = line.match(/^case '([^']+)':$/)
      if (caseMatch) {
        pending.push(caseMatch[1])
        continue
      }
      if (line.startsWith('return {')) {
        const to = line.match(/to:\s*'([^']+)'/)?.[1]
        const fk = line.match(/failureKind:\s*'([^']+)'/)?.[1]
        for (const token of pending) out[token] = { to, ...(fk ? { failureKind: fk } : {}) }
        pending = []
        continue
      }
      if (line === 'return null') {
        for (const token of pending) out[token] = null
        pending = []
      }
    }
    return out
  }

  it('R-A12：渲染表逐 token 符合冻结语义（中间态→blocked 非运行；未映射→null）', () => {
    const expected: Record<string, { to: string; failureKind?: string } | null> = {
      running: { to: 'running' },
      awaiting_human: { to: 'blocked' },
      recovery_required: { to: 'blocked' },
      submitted: { to: 'blocked' },
      decision_approved: { to: 'blocked' },
      succeeded: { to: 'succeeded' },
      execution_succeeded: { to: 'succeeded' },
      failed: { to: 'failed', failureKind: 'error' },
      execution_failed: { to: 'failed', failureKind: 'error' },
      human_approved: { to: 'running' },
      dispatching: { to: 'running' },
      executing: { to: 'running' },
      rejected: { to: 'cancelled' },
      cancelled: { to: 'cancelled' },
      execution_cancelled: { to: 'cancelled' },
      interrupted: { to: 'cancelled' },
      completed: { to: 'succeeded' },
      done: { to: 'succeeded' }
    }
    for (const [token, exp] of Object.entries(expected)) {
      expect(mapMadokaStatus(token), `token=${token}`).toEqual(exp)
    }
    for (const unknown of ['', 'unknown', '已闭合', 'execution_pending', 'SUBMITTED', 'blocked']) {
      expect(mapMadokaStatus(unknown), `词表外 ${JSON.stringify(unknown)} 必须 fail-closed null`).toBeNull()
    }
    expect(mapMadokaStatus(null)).toBeNull()
    expect(mapMadokaStatus(undefined)).toBeNull()
    // blocked 非运行（人类感知不得显示 running）
    const blocked = mapMadokaStatus('submitted')
    expect(blocked && deriveProjections(blocked.to).isRunning).toBe(false)
    expect(blocked && deriveProjections(blocked.to).isBlocked).toBe(true)
  })

  it('R-A12：主进程镜像与渲染侧逐 token 同表（双镜像漂移守护）', () => {
    expect(existsSync(mainPath), '主进程镜像文件应存在').toBe(true)
    const main = parseMainMapMadoka()
    const rendererTokens = Object.keys(main)
    expect(rendererTokens.length, '解析到主进程词表').toBeGreaterThan(10)
    for (const token of rendererTokens) {
      expect(mapMadokaStatus(token), `双镜像 token=${token} 漂移`).toEqual(main[token] as never)
    }
    // 反方向：渲染侧所有已知 token 均应在主镜像出现
    const rendererKnown = [
      'running',
      'awaiting_human',
      'recovery_required',
      'submitted',
      'decision_approved',
      'succeeded',
      'execution_succeeded',
      'failed',
      'execution_failed',
      'human_approved',
      'dispatching',
      'executing',
      'rejected',
      'cancelled',
      'execution_cancelled',
      'interrupted',
      'completed',
      'done'
    ]
    for (const token of rendererKnown) {
      expect(Object.prototype.hasOwnProperty.call(main, token), `主镜像缺 token=${token}`).toBe(true)
    }
  })
})

// ============ R-A13 registry ============
describe('R-A13 subagentStateRegistry 重复/冲突终态幂等', () => {
  it('R-A13：重复 ingest 同状态幂等（不新增通知）；冲突终态不可逆；非法边 apply fail-loud 不污染', () => {
    const child = 'ra13-child'
    let notifications = 0
    const off = subagentStateRegistry.subscribe(() => {
      notifications += 1
    })
    subagentStateRegistry.driveTo(child, 'running', { at: 1 })
    const runningNotices = notifications
    // 重复 ingest running x5：投影/状态不变
    for (let i = 0; i < 5; i += 1) subagentStateRegistry.ingestMadokaStatus(child, 'running')
    expect(notifications, '同态重复 ingest 不重复通知').toBe(runningNotices)
    subagentStateRegistry.settleFromEvidence(child, 'failed', 'error', 2, { allowTerminalNoop: true })
    const failedNotices = notifications
    // 冲突终态：cancelled/succeeded 不得覆盖 failed
    subagentStateRegistry.settleFromEvidence(child, 'cancelled', undefined, 3, { allowTerminalNoop: true })
    subagentStateRegistry.ingestMadokaStatus(child, 'succeeded')
    expect(subagentStateRegistry.project(child).state).toBe('failed')
    expect(notifications, '被拒绝的终态冲突不产生通知').toBe(failedNotices)

    // 直接 apply 非法边 fail-loud 且不污染
    let thrown: unknown
    try {
      subagentStateRegistry.apply(child, 'running')
    } catch (error) {
      thrown = error
    }
    expect(thrown).toBeInstanceOf(SubagentStateError)
    expect(subagentStateRegistry.project(child).state).toBe('failed')
    off()
  })

  it('R-A13：unknown 为唯一可逆终态（可转 succeeded/failed/cancelled；driveTo unknown→running 拒绝不污染）', () => {
    const child = 'ra13-unknown'
    subagentStateRegistry.ingestBlockStatus(child, 'unknown')
    expect(subagentStateRegistry.project(child).state).toBe('unknown')
    subagentStateRegistry.driveTo(child, 'running')
    expect(subagentStateRegistry.project(child).state, 'unknown→running 无合法边 ⇒ 保持 unknown').toBe('unknown')
    subagentStateRegistry.ingestCanonicalTerminal(child, {
      run_start_seq: 2,
      terminal: {
        status: 'confirmed',
        confirmed: true,
        integrity: 'verified',
        source: 'kernel',
        transaction_id: 't1',
        terminal_id: 'term1',
        terminal_event_id: 'evt1',
        confirmed_at: '2026-10-25T10:00:00Z',
        seq: 2,
        fencing_token: 1,
        schema_version: '1.1.0',
        scope: { kind: 'node' },
        cascade: { policy: 'none' },
        reason: 'completed'
      }
    })
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
  })
})

// ============ R-A09 isReplaySubagentStart 矩阵 ============
describe('R-A09 isReplaySubagentStart 判定矩阵', () => {
  it('R-A09：restored / 同 task / 无 task / 既有终态块 / 新 task / 无既有块', () => {
    expect(isReplaySubagentStart({ restored: true, eventTask: '新任务', existing: { task: '旧', status: 'writing' }, hasPriorTerminal: false })).toBe(true)
    expect(isReplaySubagentStart({ restored: false, eventTask: 'A', existing: { task: 'A', status: 'writing' }, hasPriorTerminal: true })).toBe(true)
    expect(isReplaySubagentStart({ restored: false, eventTask: '', existing: { task: 'A', status: 'writing' }, hasPriorTerminal: true })).toBe(true)
    expect(isReplaySubagentStart({ restored: false, eventTask: '   ', existing: { task: 'A', status: 'writing' }, hasPriorTerminal: true })).toBe(true)
    expect(isReplaySubagentStart({ restored: false, eventTask: 'A', existing: { task: 'A', status: 'done' }, hasPriorTerminal: false })).toBe(true)
    expect(isReplaySubagentStart({ restored: false, eventTask: 'B', existing: { task: 'A', status: 'done' }, hasPriorTerminal: false })).toBe(false)
    expect(isReplaySubagentStart({ restored: false, eventTask: 'A', existing: { task: 'A', status: 'writing' }, hasPriorTerminal: false })).toBe(false)
    // 无既有块 ⇒ 首次出生，不按 replay
    expect(isReplaySubagentStart({ restored: false, eventTask: 'A', existing: null, hasPriorTerminal: true })).toBe(false)
    // 既有块 task=null/空 且无 prior ⇒ 非 replay
    expect(isReplaySubagentStart({ restored: false, eventTask: 'A', existing: { task: null, status: 'writing' }, hasPriorTerminal: false })).toBe(false)
  })
})

// ============ R-A14 hydrate ============
describe('R-A14 terminalFacts hydrate 重复初始化 / 脏数据', () => {
  const FACT_PREFIX = 'eureka:cluster-terminal-facts:'
  const RUN_PREFIX = 'eureka:terminal-run-start:'

  const loadFresh = async () => {
    vi.resetModules()
    return import('../terminalFacts')
  }

  it('R-A14：重复初始化幂等；localStorage/sessionStorage 重复键首见优先（既有单调方向）；run-start 使旧 fact 失活', async () => {
    const endedAt = '2026-10-25T10:00:00.000Z'
    window.localStorage.setItem(FACT_PREFIX + 'root-a', JSON.stringify({ c1: { state: 'cancelled', endedAt } }))
    window.sessionStorage.setItem(
      FACT_PREFIX + 'root-b',
      JSON.stringify({ c1: { state: 'failed', endedAt: '2026-10-25T10:05:00.000Z' } })
    )
    window.localStorage.setItem(RUN_PREFIX + 'c2', '2026-10-25T10:06:00.000Z')
    window.localStorage.setItem(
      FACT_PREFIX + 'root-c',
      JSON.stringify({ c2: { state: 'cancelled', endedAt: '2026-10-25T10:00:00.000Z' } })
    )

    const m1 = await loadFresh()
    const s1 = {
      c1: m1.terminalFactOf('c1'),
      c2Active: m1.terminalFactOf('c2')
    }
    // 既有单调方向（terminalFacts.batch.r15 F2-MONOTONIC 钉定）：已存更早 endedAt 不被后到更晚覆盖。
    expect(s1.c1?.endedAt, '重复键按既有单调方向保留先存 fact').toBe(endedAt)
    expect(s1.c2Active, 'run-start 晚于 endedAt ⇒ 旧 fact 不压制新 run').toBeUndefined()
    expect(m1.latestTerminalFactOf('c2')?.endedAt, '旧 fact 仍在（不删除）').toBe('2026-10-25T10:00:00.000Z')

    const m2 = await loadFresh()
    expect({ c1: m2.terminalFactOf('c1'), c2Active: m2.terminalFactOf('c2') }, '重复初始化收敛同一快照').toEqual(s1)
    expect(m2.terminalFactHistoryOf('c1'), '重复初始化不产生重复历史').toHaveLength(0)
  })

  it('R-A14 脏值：非法 state / 不可解析 endedAt 被跳过（fail-safe）', async () => {
    window.localStorage.setItem(
      FACT_PREFIX + 'root-dirty',
      JSON.stringify({
        badState: { state: 'succeeded', endedAt: '2026-10-25T10:00:00.000Z' },
        badTime: { state: 'failed', endedAt: 'not-a-date' },
        good: { state: 'cancelled', endedAt: '2026-10-25T10:00:00.000Z' }
      })
    )
    const m = await loadFresh()
    expect(m.terminalFactOf('badState')).toBeUndefined()
    expect(m.terminalFactOf('badTime')).toBeUndefined()
    expect(m.terminalFactOf('good')?.state).toBe('cancelled')
  })

  it('【新增】GAP 候选：一个损坏 JSON 桶使 hydrate 整体中止 ⇒ 其它合法桶全部丢失（顺序相关）', async () => {
    window.localStorage.setItem(FACT_PREFIX + 'root-1-corrupt', '{not-json')
    // 放在损坏桶之后（遍历顺序）的合法桶
    window.localStorage.setItem(
      FACT_PREFIX + 'root-2-valid',
      JSON.stringify({ healthy: { state: 'failed', endedAt: '2026-10-25T10:00:00.000Z' } })
    )
    const m = await loadFresh()
    expect(m.terminalFactOf('healthy'), '单个损坏桶不得导致其它合法持久化 fact 丢失').toBeTruthy()
  })

  it('R-A14 超大历史：大量持久化键初始化有界完成（不崩、不重复）', async () => {
    const big: Record<string, { state: string; endedAt: string }> = {}
    for (let i = 0; i < 1000; i += 1) {
      big[`bulk-${i}`] = { state: 'cancelled', endedAt: '2026-10-25T10:00:00.000Z' }
    }
    window.localStorage.setItem(FACT_PREFIX + 'root-bulk', JSON.stringify(big))
    const m = await loadFresh()
    let hydrated = 0
    for (let i = 0; i < 1000; i += 1) {
      if (m.terminalFactOf(`bulk-${i}`)) hydrated += 1
    }
    expect(hydrated).toBe(1000)
    expect(m.terminalFactHistoryOf('bulk-0')).toHaveLength(0)
  })
})

// ============ R-A15 clear ============
describe('R-A15 clearTerminalFacts 隔离完整性', () => {
  it('R-A15：清内存事实/历史/runStart/runId/grace + run-start storage；重放旧帧无残留', () => {
    const child = 'ra15-child'
    rememberTerminalFact(child, factOf())
    noteRunIdEvidence(child, 'rs1', 'new-run')
    noteRunStartEvidence(child, Date.parse('2026-10-25T09:00:00.000Z'), 'x')
    markResumedRunActive(child, 'rs1', Date.now())
    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    clearTerminalFacts()
    off()
    expect(latestTerminalFactOf(child)).toBeUndefined()
    expect(terminalFactHistoryOf(child)).toHaveLength(0)
    expect(currentRunStartOf(child)).toBeNull()
    expect(currentRunIdOf(child)).toBeNull()
    expect(resumedRunActiveAtOf(child)).toBeNull()
    expect(calls, 'clear 触发通知一次').toBe(1)
    expect(window.localStorage.getItem('eureka:terminal-run-start:' + child)).toBeNull()
  })

  it('【新增】GAP 候选：clearTerminalFacts 不清理持久化 fact 桶 ⇒ 模块重载后旧 fact 复活（隔离不完整）', async () => {
    const FACT_PREFIX = 'eureka:cluster-terminal-facts:'
    const child = 'ra15-reload-child'
    window.localStorage.setItem(
      FACT_PREFIX + 'root-ra15',
      JSON.stringify({ [child]: { state: 'failed', endedAt: '2026-10-25T10:00:00.000Z' } })
    )
    clearTerminalFacts()
    // 直接检查持久化源是否被清
    expect(window.localStorage.getItem(FACT_PREFIX + 'root-ra15'), 'clear 后不应残留 fact 桶').toBeNull()
    vi.resetModules()
    const fresh = await import('../terminalFacts')
    expect(fresh.terminalFactOf(child), '重载后不得复活已清理的 fact').toBeUndefined()
  })
})

// ============ R-A11 subagentTerminal 帧 ============
describe('R-A11 subagentTerminal 重复/乱序终态帧', () => {
  type Entities = Record<string, Record<string, unknown>>

  const makeBlock = (over: Record<string, unknown> = {}) => ({
    id: 'blk-ra11',
    messageId: 'msg-ra11',
    type: 'subagent',
    createdAt: '2026-12-15T00:00:00.000Z',
    status: 'writing',
    subagent: { name: 'worker', kind: 'task' },
    ref: 'task-ra11',
    childSessionId: 'child-ra11',
    task: 'ra11',
    ...over
  })

  const makeDeps = (entities: Entities) => {
    const dispatch = vi.fn((action: unknown) => {
      const payload = (action as { payload?: { id?: string; changes?: Record<string, unknown> } }).payload
      if (payload?.id && payload.changes && entities[payload.id]) {
        entities[payload.id] = { ...entities[payload.id], ...payload.changes }
      }
      return action
    })
    return {
      deps: { dispatch, getState: () => ({ messageBlocks: { entities } }) },
      dispatch
    }
  }

  const frame = (over: Record<string, unknown> = {}) => ({
    type: 'subagent-terminal',
    childSessionId: 'child-ra11',
    terminal: 'cancelled',
    cause: 'stop-confirmed',
    atMs: 1_700_000_000_000,
    ...over
  })

  it('R-A11：重复 terminal 帧幂等（第二次无副作用/禁降级）；冲突终态不改写', async () => {
    const child = 'child-ra11'
    const entities: Entities = { 'blk-ra11': makeBlock({ childSessionId: child }) }
    const { deps } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const replaced = vi.fn()
    const original = (globalThis as { __eureka_p5_store_first?: unknown }).__eureka_p5_store_first
    ;(globalThis as { __eureka_p5_store_first?: unknown }).__eureka_p5_store_first = false
    try {
      const r1 = await handleSubagentTerminal(frame({ childSessionId: child }), deps)
      expect(r1.accepted).toBe(true)
      expect(r1.written).toBe(1)
      expect(entities['blk-ra11'].status).toBe('cancelled')
      expect(subagentStateRegistry.project(child).state).toBe('cancelled')
      const snap = JSON.stringify({ block: entities['blk-ra11'], state: subagentStateRegistry.project(child).state })

      let notifications = 0
      const off = subagentStateRegistry.subscribe(() => {
        notifications += 1
      })
      const r2 = await handleSubagentTerminal(frame({ childSessionId: child }), deps)
      const r3 = await handleSubagentTerminal(
        frame({ childSessionId: child, terminal: 'succeeded', decision: 'late success' }),
        deps
      )
      off()
      expect(r2.accepted).toBe(true)
      expect(r2.written, '重复帧不得再写块').toBe(0)
      expect(r2.skipped).toBe(1)
      expect(r3.written, '冲突终态不得降级/覆盖').toBe(0)
      expect(notifications, '重复/冲突帧不得触发状态机通知').toBe(0)
      expect(JSON.stringify({ block: entities['blk-ra11'], state: subagentStateRegistry.project(child).state })).toBe(snap)
      expect(replaced).not.toHaveBeenCalled()
    } finally {
      ;(globalThis as { __eureka_p5_store_first?: unknown }).__eureka_p5_store_first = original
    }
  })

  it('R-A11：runId 不匹配 / resumed 无 runId grace 内 ⇒ 拒写；匹配 runId ⇒ 正常结算', async () => {
    const child = 'child-ra11-run'
    const entities: Entities = { 'blk-ra11-run': makeBlock({ id: 'blk-ra11-run', childSessionId: child }) }
    const { deps } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    noteRunIdEvidence(child, 'rs-new', 'new-run')
    markResumedRunActive(child, 'rs-new', Date.now())
    ;(globalThis as { __eureka_p5_store_first?: unknown }).__eureka_p5_store_first = false
    const old = await handleSubagentTerminal(
      frame({ childSessionId: child, terminal: 'failed', reason: 'error', runId: 'rs-old' }),
      deps
    )
    expect(old.accepted).toBe(true)
    expect(old.written).toBe(0)
    expect(old.skipped).toBe(1)
    expect(entities['blk-ra11-run'].status).toBe('writing')
    const unidentified = await handleSubagentTerminal(frame({ childSessionId: child, terminal: 'cancelled' }), deps)
    expect(unidentified.written).toBe(0)
    expect(entities['blk-ra11-run'].status).toBe('writing')
    const matched = await handleSubagentTerminal(
      frame({ childSessionId: child, terminal: 'succeeded', runId: 'rs-new' }),
      deps
    )
    expect(matched.written).toBe(1)
    expect(entities['blk-ra11-run'].status).toBe('done')
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
  })

  it('R-A11 / R-E10：非法帧 fail-closed 零写入（NaN atMs / 域外 terminal / 非 failed 带 reason / runId 非字符串）', async () => {
    const child = 'child-ra11-bad'
    const entities: Entities = { 'blk-ra11': makeBlock({ id: 'blk-ra11-bad', childSessionId: child }) }
    const { deps } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    for (const bad of [
      frame({ childSessionId: child, atMs: Number.NaN }),
      frame({ childSessionId: child, terminal: 'bogus' }),
      frame({ childSessionId: child, terminal: 'succeeded', reason: 'error' }),
      frame({ childSessionId: child, runId: 123 }),
      null,
      {},
      'subagent-terminal'
    ]) {
      expect(isSubagentTerminalRawValue(bad)).toBe(false)
      const r = await handleSubagentTerminal(bad, deps)
      expect(r.accepted).toBe(false)
      expect(r.written).toBe(0)
    }
    expect(entities['blk-ra11'].status).toBe('writing')
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })

  it('R-E09 帧风暴：同一 terminal 帧 x20 ⇒ 仅首帧写入一次，registry 无重复通知', async () => {
    const child = 'child-ra11-storm'
    const entities: Entities = { 'blk-ra11-storm': makeBlock({ id: 'blk-ra11-storm', childSessionId: child }) }
    const { deps } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    ;(globalThis as { __eureka_p5_store_first?: unknown }).__eureka_p5_store_first = false
    let written = 0
    let notifications = 0
    const off = subagentStateRegistry.subscribe(() => {
      notifications += 1
    })
    for (let i = 0; i < 20; i += 1) {
      const r = await handleSubagentTerminal(frame({ childSessionId: child, terminal: 'cancelled' }), deps)
      written += r.written
    }
    off()
    expect(written).toBe(1)
    expect(notifications).toBeLessThanOrEqual(2)
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')
  })
})

// ============ ADV-1（独立验证残余，2026-12-15 加固续） ============
describe('ADV-1 未来 endedAt + 权威 running 时间投毒', () => {
  it('ADV-1：无界未来 runStart 证据被拒绝，未来 endedAt fact 不得压制后续实时失败 fact', () => {
    const child = 'adv1-future-poison'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    expect(terminalFactOf(child), '前置：未来 endedAt fact 初始有效').toBeTruthy()

    // 模拟旧实现产生的无界未来 runStart 证据（verify_hardening ADV-1 最小复现）
    noteRunStartEvidence(child, Date.parse('2099-01-01T00:00:00.000Z') + 1, 'authority-running')
    expect(currentRunStartOf(child), '无界未来 runStart 必须被拒绝（不写内存/不持久化）').toBeNull()

    const failed = rememberTerminalFact(child, {
      state: 'failed',
      endedAt: new Date().toISOString()
    })
    expect(failed).toBeTruthy()
    expect(terminalFactOf(child)?.state, '后续实时失败 fact 必须可见/终态生效').toBe('failed')
    expect(latestTerminalFactOf(child)?.supersededAt ?? null, '实时终态不得被标旧 run 过期').toBeNull()
  })

  it('ADV-1：持久化残留的无界未来 run-start 在重载水合时被拒绝', async () => {
    const child = 'adv1-persisted-poison'
    window.localStorage.setItem('eureka:terminal-run-start:' + child, '2099-01-01T00:00:00.000Z')
    vi.resetModules()
    const fresh = await import('../terminalFacts')
    expect(fresh.currentRunStartOf(child), 'hydrate 不得水合无界未来 runStart').toBeNull()
    fresh.rememberTerminalFact(child, { state: 'failed', endedAt: new Date().toISOString() })
    expect(fresh.terminalFactOf(child)?.state).toBe('failed')
  })
})
