/**
 * R2-1（W1-β / G2）· 原子终止帧 — 渲染层动作面（真实 Chromium headless）。
 *
 * 契约真相源：test_reports/f27/v10_3_contract/m13/contract.md §2.2/§2.3/§4 + G2 GROUP_CONTRACT §1/§4.1
 *   - 单步 terminateNode(id, scope, options?)：固定 4 实参（第 4 = 同帧 options 对象）。
 *   - 动作面键只有 terminateNode；不得暴露 sendParentMessage / clusterSendParentMessage。
 *   - ClusterTerminateResult.record = 唯一事实源投影；record 缺失 ⇒ 不伪造（unknown）。
 *   - 人类终止 = cancelled + human_terminated；registry 不得再写 failed(human_aborted)。
 *
 * 机测纪律（§4.13）：
 * - 器械自检：每案先断言观测动作确实发生（IPC 命中数 / mock 调用）。
 * - 红先证：新增/修改判据先以反事实断言证明「能红」（内联 expect(...).toThrow()）。
 */
import { cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { projectSubagentState, subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { clearTerminalFacts } from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { useClusterTreeActions, type ClusterTerminateOptions, type TerminalRecord } from '../useClusterTreeActions'

const eventMocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: eventMocks.emit, on: eventMocks.on }
}))

const ipc = {
  clusterTerminateNode: vi.fn(),
  clusterSendParentMessage: vi.fn()
}

function installApi(opts: { withParentMessage?: boolean } = {}): void {
  const streamApi: Record<string, unknown> = { clusterTerminateNode: ipc.clusterTerminateNode }
  if (opts.withParentMessage !== false) streamApi.clusterSendParentMessage = ipc.clusterSendParentMessage
  Object.defineProperty(window, 'api', {
    value: { ...(window as { api?: object }).api, agentSessionStream: streamApi },
    configurable: true,
    writable: true
  })
}

/** f39 2.0.0：15 基础字段 + 6 run 级字段（targetRunId 可选；本例提供）。 */
const RECORD_CORE_FIELDS: readonly string[] = [
  'frameId',
  'idempotencyKey',
  'targetSessionId',
  'parentSessionId',
  'scope',
  'affected',
  'actor',
  'state',
  'cause',
  'requestedAt',
  'confirmedAt',
  'evidence',
  'note',
  'tags',
  'reasonCode'
]

const RECORD_RUN_FIELDS: readonly string[] = [
  'targetRunId',
  'targetTurnId',
  'targetTurnSource',
  'affectedRuns',
  'kernelOnlySessionIds',
  'cascade'
]

const RECORD_FIELDS: readonly string[] = [...RECORD_CORE_FIELDS, ...RECORD_RUN_FIELDS]

const RECORD = {
  frameId: 'trm_r2_0001',
  idempotencyKey: 'term:child-a:req_r2',
  targetSessionId: 'child-a',
  parentSessionId: 'root-a',
  scope: 'subtree',
  affected: ['child-a', 'child-b'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-24T01:00:00.000Z',
  confirmedAt: '2026-10-24T01:00:01.000Z',
  evidence: [
    { kind: 'action_receipt', id: 'act:trm_r2_0001', source: 'main', at: '2026-10-24T01:00:00.000Z' },
    { kind: 'idle_confirm', id: 'idle:ses_child_a:2026-10-24T01:00:01.000Z', source: 'kernel', at: '2026-10-24T01:00:01.000Z' }
  ],
  note: '方向不对了',
  tags: ['drift'],
  reasonCode: 'direction_drift',
  targetRunId: 'run:child-a:1',
  targetTurnId: null,
  targetTurnSource: 'unassigned',
  affectedRuns: [
    { sessionId: 'child-a', runId: 'run:child-a:1', state: 'cancelled', cause: 'human_terminated' },
    { sessionId: 'child-b', runId: 'run:child-b:1', state: 'cancelled', cause: 'cascade' }
  ],
  kernelOnlySessionIds: [],
  cascade: [{ sessionId: 'child-b', runId: 'run:child-b:1', state: 'cancelled', cause: 'cascade' }]
}

const COMPLIANT_RESULT = { ok: true, state: 'cancelled', scope: 'subtree', record: RECORD }

const OPTIONS: ClusterTerminateOptions = {
  note: '方向不对了',
  tags: ['drift'],
  reasonCode: 'direction_drift',
  idempotencyKey: 'term:child-a:req_r2'
}

beforeEach(() => {
  vi.spyOn(Date, 'now').mockReturnValue(1770000000000)
  ipc.clusterTerminateNode.mockReset().mockResolvedValue(COMPLIANT_RESULT)
  ipc.clusterSendParentMessage.mockReset().mockResolvedValue({ delivered: true })
  installApi()
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  eventMocks.emit.mockReset()
})

describe('R2-1 单步终止动作面（hook）', () => {
  it('R2-01 动作面键只有 terminateNode（无父留言键）', () => {
    const { result } = renderHook(() => useClusterTreeActions('root-a'))
    const keys = Object.keys(result.current)

    expect(keys, '自检：动作面暴露 terminateNode').toContain('terminateNode')
    expect(keys, 'R-M13-01：动作面键仅 terminateNode').toEqual(['terminateNode'])
    // 红先证：故意断言仍暴露 sendParentMessage —— 必抛（判据非恒真）
    expect(() => expect(keys).toContain('sendParentMessage')).toThrow()
  })

  it('R2-02 固定 4 实参：同帧 options 作为第 4 个对象实参透传', async () => {
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    await result.current.terminateNode('child-a', 'subtree', OPTIONS)

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    expect(ipc.clusterTerminateNode, '单步 = 同帧 options（camelCase）').toHaveBeenCalledWith(
      'child-a',
      'subtree',
      'root-a',
      OPTIONS
    )
    // 红先证：故意断言 options 未随行 —— 必抛
    expect(() => expect(ipc.clusterTerminateNode.mock.calls[0][3]).toBeUndefined()).toThrow()
  })

  it('R2-03 缺省 options：仍固定 4 实参（第 4 = {}，activity-scoped subtree）', async () => {
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    await result.current.terminateNode('child-a', 'subtree')

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生').toHaveBeenCalledTimes(1)
    expect(ipc.clusterTerminateNode.mock.calls[0]).toEqual(['child-a', 'subtree', 'root-a', {}])
    // 红先证：故意断言只有 3 实参 —— 必抛
    expect(() => expect(ipc.clusterTerminateNode.mock.calls[0].length).toBe(3)).toThrow()
  })

  it('R2-04 record 投影驱动 registry=cancelled（A1 affected 含 target + run 级字段）', async () => {
    const child = RECORD.targetSessionId
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    const terminated = await result.current.terminateNode(child, 'subtree', OPTIONS)

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生').toHaveBeenCalledTimes(1)
    const record = (terminated as { record?: Record<string, unknown> }).record
    expect(record, 'V-M4：结果必须承载 record').toBeDefined()
    expect(Object.keys(record as object).length, 'f39 record 21 字段').toBe(21)
    expect(Object.keys(record as object).sort(), 'record 字段集严格（核心 + run 级）').toEqual(
      [...RECORD_FIELDS].sort()
    )
    expect(record?.affected, 'A1：target 有 run ⇒ 进入 affected').toContain(child)
    expect((record?.affectedRuns as unknown[]).length, 'run 级受影响集合非空').toBeGreaterThan(0)
    const projected = projectSubagentState(child) as { state: string; failureKind?: string }
    expect(projected.state, 'H1=A：registry 纠正为 cancelled').toBe('cancelled')
    expect(projected.failureKind, 'R-M13-06：不得写 human_aborted').not.toBe('human_aborted')
    // 红先证：故意断言 registry=failed —— 必抛
    expect(() => expect(projected.state).toBe('failed')).toThrow()
  })

  it('R2-09 终止 record 同时发宿主事实事件（供 VM/工时冻结；target + cascade 后代）', async () => {
    const child = RECORD.targetSessionId
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const events: Array<{ id?: string; state?: string; endedAt?: string }> = []
    const sessionEvents: Array<{ id?: string; state?: string; endedAt?: string }> = []
    const onTerminal = (event: Event): void => {
      events.push((event as CustomEvent<{ id?: string; state?: string; endedAt?: string }>).detail)
    }
    const onSessionTerminal = (event: Event): void => {
      sessionEvents.push((event as CustomEvent<{ id?: string; state?: string; endedAt?: string }>).detail)
    }
    window.addEventListener('eureka:cluster-terminal', onTerminal)
    window.addEventListener('eureka:session-terminal', onSessionTerminal)
    try {
      const { result } = renderHook(() => useClusterTreeActions('root-a'))
      await result.current.terminateNode(child, 'subtree', OPTIONS)
      expect(
        events.find((event) => event.id === child),
        '自检：目标节点的宿主事实事件实际发出'
      ).toMatchObject({
        id: child,
        state: 'cancelled',
        endedAt: RECORD.confirmedAt
      })
      expect(
        events.find((event) => event.id === 'child-b'),
        'subtree 受影响后代也获得同一终态事实'
      ).toMatchObject({
        id: 'child-b',
        state: 'cancelled',
        endedAt: RECORD.confirmedAt
      })
    } finally {
      window.removeEventListener('eureka:cluster-terminal', onTerminal)
    }
  })

  it('R2-05 record 缺失 + ok/cancelled：允许收据纠偏 cancelled（不伪造 record）', async () => {
    ipc.clusterTerminateNode.mockResolvedValueOnce({ ok: true, state: 'cancelled', scope: 'subtree' })
    const child = 'r2-no-record-cancelled'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    const terminated = (await result.current.terminateNode(child, 'subtree')) as { record?: unknown }

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生').toHaveBeenCalledTimes(1)
    expect(terminated.record, 'R-M13-25：缺失 record 不得伪造').toBeUndefined()
    expect(projectSubagentState(child).state, '动作收据纠偏 cancelled').toBe('cancelled')
    // 红先证：故意断言 result 带 record —— 必抛
    expect(() => expect(terminated.record).toBeDefined()).toThrow()
  })

  it('R2-06 record 缺失 + unknown：不纠偏（unknown 不得读成已终止）', async () => {
    ipc.clusterTerminateNode.mockResolvedValueOnce({ ok: false, state: 'unknown', scope: 'subtree' })
    const child = 'r2-unknown-no-record'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    await result.current.terminateNode(child, 'subtree')

    expect(projectSubagentState(child).state, 'unknown 不纠偏（仍 running）').toBe('running')
    // 红先证：故意断言被纠偏为终态 —— 必抛
    expect(() => expect(projectSubagentState(child).state).toBe('cancelled')).toThrow()
  })

  it('R2-07 failed record（guard/timeout）：registry 走 failed + failureKind=error', async () => {
    const child = 'r2-record-failed'
    const failedRecord = {
      ...RECORD,
      targetSessionId: child,
      affected: [child, 'child-b'],
      actor: 'guard',
      state: 'failed',
      cause: 'timeout',
      targetRunId: `run:${child}:1`,
      affectedRuns: [
        { sessionId: child, runId: `run:${child}:1`, state: 'failed', cause: 'timeout' },
        { sessionId: 'child-b', runId: 'run:child-b:1', state: 'cancelled', cause: 'cascade' }
      ],
      cascade: [{ sessionId: 'child-b', runId: 'run:child-b:1', state: 'cancelled', cause: 'cascade' }]
    }
    ipc.clusterTerminateNode.mockResolvedValueOnce({
      ok: true,
      state: 'failed',
      scope: 'subtree',
      record: failedRecord
    })
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    await result.current.terminateNode(child, 'subtree')

    const projected = projectSubagentState(child) as { state: string; failureKind?: string }
    expect(projected.state, 'record.state=failed 驱动 registry failed').toBe('failed')
    expect(projected.failureKind, 'failureKind 仅 failed 时给 error').toBe('error')
    // 红先证：故意断言 cancelled —— 必抛
    expect(() => expect(projected.state).toBe('cancelled')).toThrow()
  })

  it('R2-08 仅提供 clusterTerminateNode 时正常成功（零父投递依赖）', async () => {
    installApi({ withParentMessage: false })
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    const terminated = await result.current.terminateNode('child-a', 'subtree', OPTIONS)

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生').toHaveBeenCalledTimes(1)
    expect((terminated as { ok: boolean }).ok).toBe(true)
    expect(ipc.clusterSendParentMessage, 'R-M13-01/02：零父投递 IPC').not.toHaveBeenCalled()
    // 红先证：故意断言父投递发生 —— 必抛
    expect(() => expect(ipc.clusterSendParentMessage).toHaveBeenCalled()).toThrow()
  })

  it('R2-09 越权/fail-loud：IPC 拒绝原样上抛（不吞不降级）', async () => {
    ipc.clusterTerminateNode.mockRejectedValueOnce(new Error('FORBIDDEN'))
    const { result } = renderHook(() => useClusterTreeActions('attacker'))

    await expect(result.current.terminateNode('victim', 'subtree')).rejects.toThrow('FORBIDDEN')
    // 红先证：故意断言已成功 —— 必抛
    expect(() => expect(ipc.clusterTerminateNode).not.toHaveBeenCalled()).toThrow()
  })

  it('R2-10 缺 actor：入口 fail-loud（不发 IPC）', async () => {
    const { result } = renderHook(() => useClusterTreeActions(''))

    await expect(result.current.terminateNode('child-a', 'subtree')).rejects.toThrow('actorSessionId')
    expect(ipc.clusterTerminateNode).not.toHaveBeenCalled()
  })

  it('R2-11 preload 面缺失：显式抛错（不静默 no-op）', async () => {
    installApi({ withParentMessage: true })
    Object.defineProperty(window, 'api', { value: {}, configurable: true, writable: true })
    const { result } = renderHook(() => useClusterTreeActions('root-a'))

    await expect(result.current.terminateNode('child-a', 'subtree')).rejects.toThrow('cluster')
  })
})

// ==========================================================================
// f27 R8 E2 — subtree affected propagation (renderer layer)
//
// Live defect (test_reports/f27/r8/e2/pre_fix.json): the main process returned
// record.affected=[] for a running grandchild that the kernel had already stopped,
// so this hook only dispatched the target and the grandchild kept running in UI.
// These cases pin the renderer side of the propagation contract.
// ==========================================================================

const E2_ROOT = 'r8-root'
const E2_MIDDLE = 'r8-middle'
const E2_GRAND = 'r8-grand'
const E2_SECOND = 'r8-grand-2'

/**
 * f39 2.0.0 run 级 record：
 * - target 有运行 run ⇒ target 进入 affected（A1）+ targetRunId；
 * - target 空闲 ⇒ target 不进 affected、targetRunId=null（activity-scoped S10）；
 * - 后代 run 由 cascade 覆盖。
 */
function e2Record(affected: string[], target = E2_MIDDLE): TerminalRecord {
  const descendants = affected.filter((id) => id !== target)
  const targetHasRun = affected.includes(target)
  return {
    ...RECORD,
    frameId: 'trm_r8_e2',
    idempotencyKey: 'term:r8-middle:req',
    targetSessionId: target,
    parentSessionId: E2_ROOT,
    scope: 'subtree',
    affected,
    targetRunId: targetHasRun ? `run:${target}:1` : null,
    affectedRuns: [
      ...(targetHasRun
        ? [
            {
              sessionId: target,
              runId: `run:${target}:1`,
              state: 'cancelled' as const,
              cause: 'human_terminated' as const
            }
          ]
        : []),
      ...descendants.map((id) => ({
        sessionId: id,
        runId: `run:${id}:1`,
        state: 'cancelled' as const,
        cause: 'cascade' as const
      }))
    ],
    cascade: descendants.map((id) => ({
      sessionId: id,
      runId: `run:${id}:1`,
      state: 'cancelled' as const,
      cause: 'cascade' as const
    })),
    kernelOnlySessionIds: [],
    note: null,
    tags: [],
    reasonCode: 'direction_drift'
  } as unknown as TerminalRecord
}

interface E2Block {
  id: string
  type: string
  childSessionId: string
  status: string
  decision?: string | null
}

function installE2Store(children: string[]): {
  dispatch: ReturnType<typeof vi.fn>
  entities: Record<string, E2Block>
} {
  const entities: Record<string, E2Block> = {}
  children.forEach((child, index) => {
    entities[`r8-block-${index}`] = {
      id: `r8-block-${index}`,
      type: MessageBlockType.SUBAGENT,
      childSessionId: child,
      status: MessageBlockStatus.WRITING,
      decision: null
    }
  })
  const dispatch = vi.fn()
  Object.defineProperty(window, 'store', {
    value: { getState: () => ({ messageBlocks: { entities } }), dispatch },
    configurable: true,
    writable: true
  })
  return { dispatch, entities }
}

function armE2(): { terminal: Array<{ id?: string }>; unmapped: Array<{ id?: string }>; off: () => void } {
  const terminal: Array<{ id?: string }> = []
  const unmapped: Array<{ id?: string }> = []
  const onTerminal = (e: Event): void => {
    terminal.push((e as CustomEvent<{ id?: string }>).detail)
  }
  const onUnmapped = (e: Event): void => {
    unmapped.push((e as CustomEvent<{ id?: string }>).detail)
  }
  window.addEventListener('eureka:cluster-terminal', onTerminal)
  window.addEventListener('eureka:cluster-terminal-unmapped', onUnmapped)
  return {
    terminal,
    unmapped,
    off: () => {
      window.removeEventListener('eureka:cluster-terminal', onTerminal)
      window.removeEventListener('eureka:cluster-terminal-unmapped', onUnmapped)
    }
  }
}

describe('R8-E2 subtree affected propagation', () => {
  it('E2-R1 affected ids reach registry + events + block store (A1: target + cascade descendants)', async () => {
    for (const id of [E2_MIDDLE, E2_GRAND, E2_SECOND]) subagentStateRegistry.remove(id)
    clearTerminalFacts()
    subagentStateRegistry.ingestBlockStatus(E2_MIDDLE, 'writing')
    subagentStateRegistry.ingestBlockStatus(E2_GRAND, 'writing')
    subagentStateRegistry.ingestBlockStatus(E2_SECOND, 'writing')
    ipc.clusterTerminateNode.mockResolvedValueOnce({
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      record: e2Record([E2_MIDDLE, E2_GRAND, E2_SECOND])
    })
    const { dispatch } = installE2Store([E2_MIDDLE, E2_GRAND, E2_SECOND])
    const ev = armE2()
    try {
      const { result } = renderHook(() => useClusterTreeActions(E2_ROOT))
      await result.current.terminateNode(E2_MIDDLE, 'subtree')

      expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生').toHaveBeenCalledTimes(1)
      expect(projectSubagentState(E2_MIDDLE).state).toBe('cancelled')
      expect(projectSubagentState(E2_GRAND).state, 'grandchild registry must converge').toBe('cancelled')
      expect(projectSubagentState(E2_SECOND).state, 'second grandchild registry must converge').toBe('cancelled')

      const counts: Record<string, number> = {}
      for (const e of ev.terminal) counts[e.id ?? ''] = (counts[e.id ?? ''] ?? 0) + 1
      expect(counts[E2_MIDDLE]).toBe(1)
      expect(counts[E2_GRAND], 'grandchild event exactly once').toBe(1)
      expect(counts[E2_SECOND], 'second grandchild event exactly once').toBe(1)

      const updates = dispatch.mock.calls.filter((c) => c[0]?.type === 'messageBlocks/updateOneBlock')
      expect(updates.length, '自检：三块均被更新').toBe(3)
      for (const [action] of updates) expect(action.payload.changes.status).toBe('cancelled')
      expect(ev.unmapped).toEqual([])

      // 红先证：故意断言「只更新 target（后代仍 running）」——必抛（判据非恒真）
      expect(() => expect(projectSubagentState(E2_GRAND).state).toBe('running')).toThrow()
    } finally {
      ev.off()
    }
  })

  it('E2-R2 affected id without a block mapping leaves an explicit trace (no silent drop)', async () => {
    const ghost = 'r8-ghost'
    subagentStateRegistry.remove(E2_MIDDLE)
    subagentStateRegistry.remove(ghost)
    clearTerminalFacts()
    subagentStateRegistry.ingestBlockStatus(E2_MIDDLE, 'writing')
    ipc.clusterTerminateNode.mockResolvedValueOnce({
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      record: e2Record([E2_MIDDLE, ghost])
    })
    installE2Store([E2_MIDDLE])
    const ev = armE2()
    try {
      const { result } = renderHook(() => useClusterTreeActions(E2_ROOT))
      await result.current.terminateNode(E2_MIDDLE, 'subtree')

      expect(projectSubagentState(ghost).state, 'registry can converge without a block').toBe('cancelled')
      expect(ev.terminal.filter((e) => e.id === ghost).length, 'event still emitted for ghost').toBe(1)
      expect(ev.unmapped.map((e) => e.id), 'missing block mapping must be explicit').toContain(ghost)
      // 红先证：故意断言「静默丢弃」——必抛
      expect(() => expect(ev.unmapped.length).toBe(0)).toThrow()
    } finally {
      ev.off()
    }
  })

  it('E2-R3 f39 S10：target 空闲 + 后代 running ⇒ activity-scoped；target 不伪造进 affected', async () => {
    for (const id of [E2_MIDDLE, E2_GRAND]) subagentStateRegistry.remove(id)
    clearTerminalFacts()
    // target（E2_MIDDLE）空闲；仅后代 E2_GRAND 运行。
    subagentStateRegistry.ingestBlockStatus(E2_GRAND, 'writing')
    ipc.clusterTerminateNode.mockResolvedValueOnce({
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      // affected 只含后代（A1：target 无运行 run 不进入）；targetRunId=null（可缺省）。
      record: e2Record([E2_GRAND])
    })
    installE2Store([E2_MIDDLE, E2_GRAND])
    const ev = armE2()
    try {
      const { result } = renderHook(() => useClusterTreeActions(E2_ROOT))
      await result.current.terminateNode(E2_MIDDLE, 'subtree')

      expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生').toHaveBeenCalledTimes(1)
      expect(projectSubagentState(E2_GRAND).state, '后代运行 run 应收敛').toBe('cancelled')
      expect(ev.terminal.filter((e) => e.id === E2_GRAND).length, '后代事件发一次').toBe(1)
      expect(projectSubagentState(E2_MIDDLE).state, 'target 空闲不得被伪造为已终止').not.toBe('cancelled')
      expect(ev.terminal.filter((e) => e.id === E2_MIDDLE).length, 'target 不在 affected ⇒ 不发 target 事件').toBe(0)
      // 红先证：故意断言 idle target 也被收敛 —— 必抛（判据非恒真）
      expect(() => expect(ev.terminal.filter((e) => e.id === E2_MIDDLE).length).toBe(1)).toThrow()
    } finally {
      ev.off()
    }
  })
})
