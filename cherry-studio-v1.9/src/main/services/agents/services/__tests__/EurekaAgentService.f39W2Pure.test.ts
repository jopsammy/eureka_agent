// f39 W2 pure helpers：K_target 归一 / subtreeActivity / affectedRuns 组装。
//
// 依据：.trae/specs/f39-unified-termination/spec.md §2.0.2/§2.1/§5.2；
//       w0/W0-K1_kernel_design.md §2.1/§4.1（truthiness 迁移）。
// 纪律：本文件只测**纯函数**（无网络/无核），红先证见各用例注释。

import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(),
    getSession: vi.fn(),
    registerKernelMirrorSession: vi.fn()
  }
}))

import {
  __resetF39RunIncarnationsForTest,
  buildTerminationAffect,
  computeSubtreeActivity,
  normalizeKernelInterruptResponse
} from '../EurekaAgentService'

beforeEach(() => {
  __resetF39RunIncarnationsForTest()
})

describe('f39 W2 normalizeKernelInterruptResponse（K_target 唯一地址）', () => {
  it('envelope unwrap + 只保留 ses_* + 去重', () => {
    const result = normalizeKernelInterruptResponse({
      data: { success: true, affectedSessionIds: ['ses_a', 'job_1', 'ses_a', 'ses_b'] }
    })
    expect(result.accepted).toBe(true)
    expect(result.affectedSessionIds).toEqual(['ses_a', 'ses_b'])
  })

  it('显式 accepted=false 不得被 truthiness 当受理（红先证口径）', () => {
    const result = normalizeKernelInterruptResponse({ success: false, affectedSessionIds: [] })
    expect(result.accepted).toBe(false)
    // 反事实：旧 `if (await interruptById(...))` 会把对象当 truthy 放行 ⇒ 本断言守迁移。
    expect(() => expect(result.accepted).toBe(true)).toThrow()
  })

  it('空 body（legacy 200）= 受理、K 为空、不伪造 id', () => {
    const result = normalizeKernelInterruptResponse(undefined)
    expect(result.accepted).toBe(true)
    expect(result.affectedSessionIds).toEqual([])
  })

  it('目标空闲时目标不在 K（正确排除）', () => {
    const result = normalizeKernelInterruptResponse({ data: { affectedSessionIds: ['ses_child'] } })
    expect(result.affectedSessionIds).not.toContain('ses_idle_target')
    expect(result.affectedSessionIds).toEqual(['ses_child'])
  })
})

describe('f39 W2 computeSubtreeActivity（activity-scoped 门）', () => {
  const child = { cherryId: 'session_child', kernelSessionId: 'ses_child' }

  it('target busy ⇒ active 且 runningSessionIds 含 target', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set(['ses_root']),
      registeredDescendants: [child]
    })
    expect(activity.active).toBe(true)
    expect(activity.activityUnknown).toBe(false)
    expect(activity.runningSessionIds).toContain('session_root')
  })

  it('target idle + 后代 running ⇒ 仍 active（不得 no-op）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set(['ses_child']),
      registeredDescendants: [child]
    })
    expect(activity.active).toBe(true)
    expect(activity.runningSessionIds).toEqual(['session_child'])
  })

  it('全静默 ⇒ active=false（唯一 no-op 条件）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set([]),
      registeredDescendants: [child]
    })
    expect(activity.active).toBe(false)
    expect(activity.activityUnknown).toBe(false)
  })

  it('busy 不可达 ⇒ activityUnknown=true 且 active=true（fail-closed，不判 completed）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: null,
      registeredDescendants: [child]
    })
    expect(activity.activityUnknown).toBe(true)
    expect(activity.active).toBe(true)
  })

  it('blocked-only（cherry registry）⇒ active', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set([]),
      registeredDescendants: [child],
      registryStates: { session_child: 'blocked' }
    })
    expect(activity.active).toBe(true)
    expect(activity.runningSessionIds).toContain('session_child')
  })

  // F39-LIVE-2 红先证（LIVE 实证：核全 idle 但 root 永久 requested/waiting_children）。
  // registry 的 `requested` = coordinator 无记录时的 idle 映射，不是「确有运行 run」的证据；
  // 核 busy 已知且不含该会话时不得计活动。反事实：旧实现 active=true ⇒ 本断言抛 AssertionError。
  it('核 idle + registry requested（无运行证据）⇒ active=false（requested 收敛）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set([]),
      registeredDescendants: [child],
      registryStates: { session_root: 'requested', session_child: 'requested' }
    })
    expect(activity.active).toBe(false)
    expect(activity.runningSessionIds).toEqual([])
    expect(activity.activityUnknown).toBe(false)
  })

  // F39-LIVE-2b 红先证（live 实证：C 核 idle 43min，coordinator 仍 'running' ⇒ root 永久 waiting_children）。
  // 核 busy 已知且不含该会话 = 核权威 idle；registry 的非终止态无核证据 ⇒ 收敛（真实 running 由 busyNow 保留）。
  it('核 idle + registry running（无核 busy 证据）⇒ active=false（stale running 收敛，不误杀真实 running）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set([]),
      registeredDescendants: [child],
      registryStates: { session_child: 'running' }
    })
    expect(activity.active).toBe(false)
    expect(activity.runningSessionIds).toEqual([])
    expect(activity.activityUnknown).toBe(false)
  })

  it('registry running + spawn 宽限内 ⇒ active=true（出生窗不误判静默）', () => {
    const now = Date.parse('2026-11-06T15:10:00.000Z')
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set([]),
      registeredDescendants: [child],
      registryStates: { session_child: 'running' },
      spawnGraceUntil: new Date(now + 30_000).toISOString(),
      nowMs: now
    })
    expect(activity.active).toBe(true)
  })

  it('registry requested + busy 不可判定 ⇒ fail-closed active=true', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: null,
      registeredDescendants: [child],
      registryStates: { session_root: 'requested' }
    })
    expect(activity.activityUnknown).toBe(true)
    expect(activity.active).toBe(true)
  })

  it('registry requested + spawn 宽限内 ⇒ active=true（出生窗不误判静默）', () => {
    const now = Date.parse('2026-11-06T15:10:00.000Z')
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set([]),
      registeredDescendants: [child],
      registryStates: { session_root: 'requested' },
      spawnGraceUntil: new Date(now + 30_000).toISOString(),
      nowMs: now
    })
    expect(activity.active).toBe(true)
  })

  it('真实 running 子会话不被 requested 收敛过滤掉（fail-closed 不误杀）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set(['ses_child']),
      registeredDescendants: [child],
      registryStates: { session_child: 'requested' }
    })
    expect(activity.active).toBe(true)
    expect(activity.runningSessionIds).toEqual(['session_child'])
  })

  it('kernel-only busy ⇒ active + 审计（不静默丢）', () => {
    const activity = computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set(['ses_ghost']),
      registeredDescendants: [child],
      kernelOnlyKernelIds: ['ses_ghost']
    })
    expect(activity.active).toBe(true)
    expect(activity.kernelOnlyAudit).toEqual(['ses_ghost'])
    expect(activity.runningSessionIds).not.toContain('ses_ghost')
  })
})

describe('f39 W8/T10 runId 贯通（主进程 runIncarnations = 投影单一源）', () => {
  const child = { cherryId: 'session_child', kernelSessionId: 'ses_child' }
  const T0 = Date.parse('2026-11-07T00:00:00.000Z')

  const snapshot = (overrides: Record<string, unknown> = {}) =>
    computeSubtreeActivity({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      busyKernelIds: new Set(['ses_child']),
      registeredDescendants: [child],
      bindRunIds: true,
      nowMs: T0,
      ...overrides
    })

  const runIdOf = (activity: ReturnType<typeof computeSubtreeActivity>, sessionId: string) =>
    activity.runningRuns.find((run) => run.sessionId === sessionId)?.runId

  it('活动投影的 runId 与终止 record 的 runId 逐字一致（同一 runIncarnations）', () => {
    const activity = snapshot()
    const projected = runIdOf(activity, 'session_child')
    expect(projected).toBe(`run:session_child:${T0}:1`)

    const affect = buildTerminationAffect({
      targetSessionId: 'session_child',
      targetKernelSessionId: 'ses_child',
      targetRunning: true,
      transaction: { actor: 'human', state: 'cancelled', cause: 'human_terminated' },
      registeredDescendants: [],
      outcomes: [],
      activity,
      nowMs: T0,
      root: false
    })
    expect(affect.targetRunId).toBe(projected)
    // 红先证：错配必须被发现（判据非恒真）。
    expect(() => expect(affect.targetRunId).toBe(`${projected}:wrong`)).toThrow()
  })

  it('确认非活动 ⇒ incarnation 结束；再次活动 = 新 runId（seq 递增）', () => {
    const first = runIdOf(snapshot(), 'session_child')
    const idle = snapshot({ busyKernelIds: new Set([]) })
    expect(idle.runningRuns).toEqual([])
    const second = runIdOf(snapshot({ nowMs: T0 + 5_000 }), 'session_child')
    expect(second).toBeDefined()
    expect(second).not.toBe(first)
    expect(second).toMatch(/^run:session_child:\d+:2$/)
    // 反事实：新 run 不得复用旧 runId。
    expect(() => expect(second).toBe(first)).toThrow()
  })

  it('bindRunIds 缺省 ⇒ 不产生 runId（纯函数不伪造，单测/复算可重复）', () => {
    const activity = snapshot({ bindRunIds: false })
    expect(activity.runningRuns).toHaveLength(1)
    expect(activity.runningRuns[0].runId).toBeUndefined()
  })

  it('activityUnknown ⇒ 不结束已知会话的 incarnation（fail-closed）', () => {
    const first = runIdOf(snapshot(), 'session_child')
    snapshot({ busyKernelIds: null })
    const again = runIdOf(snapshot({ nowMs: T0 + 1_000 }), 'session_child')
    expect(again).toBe(first)
  })
})

describe('f39 W2 buildTerminationAffect（run 级权威）', () => {
  const child = { cherryId: 'session_child', kernelSessionId: 'ses_child' }
  const other = { cherryId: 'session_other', kernelSessionId: 'ses_other' }
  const activity = computeSubtreeActivity({
    sessionId: 'session_root',
    kernelRootSessionId: 'ses_root',
    busyKernelIds: new Set(['ses_root', 'ses_child']),
    registeredDescendants: [child, other]
  })

  it('非 root：target run 首位 + 后代 cascade；kernel-only 进 kernelOnlySessionIds', () => {
    const affect = buildTerminationAffect({
      targetSessionId: 'session_root',
      targetKernelSessionId: 'ses_root',
      targetRunning: true,
      transaction: { actor: 'human', state: 'cancelled', cause: 'human_terminated' },
      abortK: { accepted: true, affectedSessionIds: ['ses_root', 'ses_child', 'ses_unmapped'] },
      registeredDescendants: [child, other],
      outcomes: [{ kernelSessionId: 'ses_child', state: 'cancelled' }],
      activity,
      nowMs: Date.parse('2026-11-06T00:00:00.000Z'),
      root: false
    })
    expect(affect.affected).toEqual(['session_root', 'session_child'])
    expect(affect.affectedRuns[0]).toMatchObject({
      sessionId: 'session_root',
      state: 'cancelled',
      cause: 'human_terminated'
    })
    expect(affect.cascade.map((entry) => entry.sessionId)).toEqual(['session_child'])
    expect(affect.kernelOnlySessionIds).toEqual(['ses_unmapped'])
    // RED 反事实：kernel-only 核 id 不得混入 cherry 面 affected。
    expect(() => expect(affect.affected).toContain('ses_unmapped')).toThrow()
    expect(affect.targetRunId).toBeTruthy()
  })

  it('root 例外：根 run 不进 affectedRuns / affected，由 targetRunId 承载', () => {
    const affect = buildTerminationAffect({
      targetSessionId: 'session_root',
      targetKernelSessionId: 'ses_root',
      targetRunning: true,
      transaction: { actor: 'human', state: 'cancelled', cause: 'human_terminated' },
      abortK: { accepted: true, affectedSessionIds: ['ses_root', 'ses_child'] },
      registeredDescendants: [child],
      outcomes: [{ kernelSessionId: 'ses_child', state: 'cancelled' }],
      activity,
      nowMs: Date.parse('2026-11-06T00:00:00.000Z'),
      root: true
    })
    expect(affect.affected).toEqual(['session_child'])
    expect(affect.affectedRuns.map((run) => run.sessionId)).toEqual(['session_child'])
    expect(affect.targetRunId).toBeTruthy()
    expect(() => expect(affect.affected).toContain('session_root')).toThrow()
  })

  it('K 与 outcomes 同子去重（按 (sessionId,runId)）', () => {
    const affect = buildTerminationAffect({
      targetSessionId: 'session_root',
      targetKernelSessionId: 'ses_root',
      targetRunning: false,
      transaction: { actor: 'human', state: 'cancelled', cause: 'human_terminated' },
      abortK: { accepted: true, affectedSessionIds: ['ses_child'] },
      registeredDescendants: [child],
      outcomes: [{ kernelSessionId: 'ses_child', state: 'cancelled' }],
      activity,
      nowMs: Date.parse('2026-11-06T00:00:00.000Z'),
      root: false
    })
    expect(affect.affectedRuns).toHaveLength(1)
    expect(affect.affected).toEqual(['session_child'])
  })

  it('同 session 终止后再次终止 = 新 run incarnation（旧记录不覆盖，runId 变）', () => {
    const args = {
      targetSessionId: 'session_root',
      targetKernelSessionId: 'ses_root',
      targetRunning: false,
      transaction: { actor: 'human' as const, state: 'cancelled' as const, cause: 'human_terminated' as const },
      abortK: { accepted: true, affectedSessionIds: ['ses_child'] },
      registeredDescendants: [child],
      outcomes: [{ kernelSessionId: 'ses_child', state: 'cancelled' }],
      activity,
      root: false
    }
    const first = buildTerminationAffect({ ...args, nowMs: Date.parse('2026-11-06T00:00:00.000Z') })
    const second = buildTerminationAffect({ ...args, nowMs: Date.parse('2026-11-06T01:00:00.000Z') })
    expect(first.affectedRuns[0].runId).not.toBe(second.affectedRuns[0].runId)
  })
})
