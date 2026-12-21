/**
 * f27 WP-D（B1/IS1）：集群树动作渠道段——新 channel 注册 + 薄委托 + 拒绝不吞（fail-loud）。
 *
 * 变更档：.trae/documents/20261017_模块0_f27WP-D终止与上级留言.md
 * 渠道（就地定义，同 `get-kernel-running-state` 先例）：
 *   - `agent-session-stream:cluster-terminate`（载荷 `{sessionId, scope, actorSessionId}`）；
 *   - `agent-session-stream:cluster-send-parent-message`（载荷 `{parentSessionId, text, actorSessionId}`）。
 *
 * 判据：
 * - 两 channel 均在 registerSessionStreamIpc 注册（观测动作发生性自检）；
 * - 处理器为**薄委托**：载荷字段逐一透传至动作段函数；返回值原样回传；
 * - 动作段 rejection（越权/MISSING_ACTOR）**不得被吞**——原样上抛（fail-loud 红线）。
 *
 * 红先证：实现前两 channel 未注册（handler 找不到 ⇒ 断言红）；实现后全绿。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => {
  const state = {
    registryListener: null as null | ((update: unknown) => void),
    onRegistryUpdated: vi.fn(),
    handle: vi.fn(),
    terminateClusterNode: vi.fn(),
    sendClusterParentMessage: vi.fn(),
    // f39 W3：subtreeActivity 聚合依赖（默认 fail-closed；单测逐案覆写）。
    computeSubtreeActivity: vi.fn(),
    getKernelBusySessionIdsCoalesced: vi.fn(async () => [] as string[]),
    listKernelSessionsFromKernel: vi.fn(
      async (): Promise<Array<{ kernelSessionId: string; parentKernelSessionId?: string }>> => []
    ),
    resolveGovernanceChildId: vi.fn(async (id: string) => id),
    layeredDelegation: vi.fn(() => ({ byDepth: [] as Array<Array<{ id: string }>> }))
  }
  return state
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('electron', () => ({ ipcMain: { handle: hoisted.handle } }))

vi.mock('../../../../WindowService', () => ({
  windowService: {
    getMainWindow: () => ({
      isDestroyed: () => false,
      webContents: { send: vi.fn() }
    })
  }
}))

vi.mock('../ChannelMessageHandler', () => ({
  channelMessageHandler: { abortSession: vi.fn() }
}))

vi.mock('../SessionStreamBus', () => ({
  GLOBAL_STREAM_CHANNEL: '$global',
  sessionStreamBus: { subscribe: vi.fn(), publish: vi.fn() }
}))

vi.mock('../../EurekaAgentService', () => ({
  childSessionCoordinator: { getState: vi.fn(() => 'idle') },
  computeSubtreeActivity: hoisted.computeSubtreeActivity,
  getGovernanceChildLifecycle: vi.fn(),
  getGovernanceChildStatus: vi.fn(),
  getKernelBusySessionIdsCoalesced: hoisted.getKernelBusySessionIdsCoalesced,
  getSessionRunningState: vi.fn(),
  globalEventStream: { isConnected: true },
  isGovernanceStopConfirmedState: vi.fn(),
  listKernelSessionsFromKernel: hoisted.listKernelSessionsFromKernel,
  onKernelMirrorRegistryUpdated: hoisted.onRegistryUpdated,
  onTerminalRecordProduced: vi.fn(),
  resolveGovernanceChildId: hoisted.resolveGovernanceChildId,
  restoreDelegationBlocksForView: vi.fn(async () => {}),
  sessionRelay: {
    isDirty: vi.fn(() => false),
    clearDirty: vi.fn(),
    layeredDelegation: hoisted.layeredDelegation
  },
  stopGovernanceChild: vi.fn(),
  stopSessionCascade: vi.fn(async () => ({})),
  terminateClusterNode: hoisted.terminateClusterNode,
  sendClusterParentMessage: hoisted.sendClusterParentMessage
}))

import { IpcChannel } from '@shared/IpcChannel'

const TERMINATE_CHANNEL = 'agent-session-stream:cluster-terminate'
const MESSAGE_CHANNEL = 'agent-session-stream:cluster-send-parent-message'

type Handler = (event: unknown, payload: unknown) => unknown

function registeredHandlers(): Map<string, Handler> {
  return new Map(hoisted.handle.mock.calls.map((call) => [call[0] as string, call[1] as Handler] as const))
}

beforeEach(() => {
  hoisted.handle.mockClear()
  hoisted.terminateClusterNode.mockReset().mockResolvedValue({ ok: true, state: 'failed', scope: 'node' })
  hoisted.sendClusterParentMessage.mockReset().mockResolvedValue({ delivered: true })
  hoisted.computeSubtreeActivity.mockReset()
  hoisted.getKernelBusySessionIdsCoalesced.mockReset().mockResolvedValue([])
  hoisted.listKernelSessionsFromKernel.mockReset().mockResolvedValue([])
  hoisted.resolveGovernanceChildId.mockReset().mockImplementation(async (id: string) => id)
  hoisted.layeredDelegation.mockReset().mockReturnValue({ byDepth: [] })
  hoisted.onRegistryUpdated.mockReset().mockImplementation((listener: (update: unknown) => void) => {
    hoisted.registryListener = listener
    return () => {
      hoisted.registryListener = null
    }
  })
})

describe('f27 WP-D：集群树动作渠道段（新 channel 注册 + 薄委托）', () => {
  it('渠道注册（自检）：cluster-terminate / cluster-send-parent-message 两 handler 均在册', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    expect(typeof mod.registerSessionStreamIpc, 'registerSessionStreamIpc 必须导出').toBe('function')
    ;(mod.registerSessionStreamIpc as () => void)()
    const handlers = registeredHandlers()
    // 器械自检（观测动作发生性）：目标锚点命中数 > 0（F27 WP-D 两 channel）
    expect(typeof handlers.get(TERMINATE_CHANNEL), '自检：终止 channel 处理器已注册').toBe('function')
    expect(typeof handlers.get(MESSAGE_CHANNEL), '自检：留言 channel 处理器已注册').toBe('function')
    // 存量面未被破坏（烟测：既有 interrupt 通道仍在册）
    expect(typeof handlers.get(IpcChannel.AgentSessionStream_InterruptGovernanceChild)).toBe('function')
  })

  it('薄委托（终止）：{sessionId, scope, actorSessionId} 逐字段透传 + 返回值原样回传', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    hoisted.terminateClusterNode.mockResolvedValueOnce({ ok: true, state: 'failed', scope: 'subtree' })
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    const r = await handler({}, { sessionId: 'd2', scope: 'subtree', actorSessionId: 'main' })
    expect(hoisted.terminateClusterNode, '自检：委托动作发生').toHaveBeenCalledWith('d2', 'subtree', 'main')
    expect(r).toEqual({ ok: true, state: 'failed', scope: 'subtree' }) // 返回值原样（薄委托不加工）
  })

  it('薄委托（留言）：{parentSessionId, text, actorSessionId} 逐字段透传 + 返回值原样回传', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handler = registeredHandlers().get(MESSAGE_CHANNEL) as Handler
    const r = await handler({}, { parentSessionId: 'd1', text: 'note', actorSessionId: 'main' })
    expect(hoisted.sendClusterParentMessage, '自检：委托动作发生').toHaveBeenCalledWith('d1', 'note', 'main')
    expect(r).toEqual({ delivered: true })
  })

  it('fail-loud 红线：动作段 rejection 原样上抛（渠道段不得吞掉越权拒绝）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    hoisted.terminateClusterNode.mockRejectedValueOnce(
      Object.assign(new Error('越权控制被拒：actor=s1 非 target=d2 的祖先（§5.5 fail-loud）'), {
        name: 'SubagentControlError',
        code: 'FORBIDDEN'
      })
    )
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    await expect(handler({}, { sessionId: 'd2', scope: 'node', actorSessionId: 's1' })).rejects.toThrow(
      '越权控制被拒'
    )
  })

  it('RED 反事实：注册判据有区分力——故意断言「未注册」⇒ 必抛', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handlers = registeredHandlers()
    expect(typeof handlers.get(TERMINATE_CHANNEL)).toBe('function') // 正向
    // 红先证：故意断言「终止 channel 未注册」——必然抛 AssertionError
    expect(() => expect(typeof handlers.get(TERMINATE_CHANNEL)).toBe('undefined')).toThrow()
  })
})

// ============================================================================================
// R2-2（2026-10-24）：M13 record 载体——4 键可选载荷透传 / record 原样回传 / 3 实参旧锁
//                          / legacy 通道保留 / 无 catch / 终止链零父留言
//
// 契约真相源：`test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §4.2 + m13 contract §2.3.1 / §3.2
// 纪律：渠道段是薄委托（逐字段透传 + 原样回传 + 拒绝不上抛即红线），不做任何加工/兜底。
// ============================================================================================

const TERMINAL_RECORD_FIXTURE = {
  frameId: 'trm_ipc_0001',
  idempotencyKey: 'term:d2:req-0001',
  targetSessionId: 'd2',
  parentSessionId: 'main',
  scope: 'subtree',
  affected: ['d2a'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-24T00:00:00.000Z',
  confirmedAt: '2026-10-24T00:00:01.000Z',
  evidence: [
    { kind: 'action_receipt', id: 'act:trm_ipc_0001', source: 'main', at: '2026-10-24T00:00:00.000Z' },
    { kind: 'idle_confirm', id: 'idle:d2:confirmed', source: 'kernel', at: '2026-10-24T00:00:01.000Z' }
  ],
  note: null,
  tags: [],
  reasonCode: null
}

describe('f27 R2-2：M13 record 载体（4 键可选载荷 / 原样回传 / 3 实参旧锁 / legacy / 无 catch）', () => {
  it('4 键可选载荷原样透传（字段不漏、不改名）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    await handler(
      {},
      {
        sessionId: 'd2',
        scope: 'subtree',
        actorSessionId: 'main',
        idempotencyKey: 'term:d2:req-0001',
        note: '方向不对了',
        tags: ['drift'],
        reasonCode: 'direction_drift'
      }
    )
    expect(hoisted.terminateClusterNode, '自检：委托动作发生').toHaveBeenCalledTimes(1)
    expect(hoisted.terminateClusterNode).toHaveBeenCalledWith('d2', 'subtree', 'main', {
      idempotencyKey: 'term:d2:req-0001',
      note: '方向不对了',
      tags: ['drift'],
      reasonCode: 'direction_drift'
    })
  })

  it('返回 record 原样回传（同 frameId，不加工、不重建）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const resolution = {
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      record: TERMINAL_RECORD_FIXTURE
    }
    hoisted.terminateClusterNode.mockResolvedValueOnce(resolution)
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    const r = (await handler({}, { sessionId: 'd2', scope: 'subtree', actorSessionId: 'main' })) as {
      record?: { frameId?: string }
    }
    expect(r).toBe(resolution)
    expect(r.record).toBe(TERMINAL_RECORD_FIXTURE)
    expect(r.record?.frameId).toBe('trm_ipc_0001')
  })

  it('3 实参旧载荷仍恰为 3 实参（不注入 undefined 可选键）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    await handler({}, { sessionId: 'd2', scope: 'node', actorSessionId: 'main' })
    const calls = hoisted.terminateClusterNode.mock.calls
    expect(calls).toHaveLength(1)
    expect(calls[0], 'preloadActorForward 旧锁：3 实参调用 ⇒ 主进程仍按 3 实参委托').toHaveLength(3)
    expect(hoisted.terminateClusterNode).toHaveBeenCalledWith('d2', 'node', 'main')
  })

  it('legacy cluster-send-parent-message 仍注册且仍委托（1.1.0 保留，2.0.0 才删）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handler = registeredHandlers().get(MESSAGE_CHANNEL) as Handler
    expect(typeof handler, '自检：legacy 通道处理器命中').toBe('function')
    await handler({}, { parentSessionId: 'd1', text: 'legacy', actorSessionId: 'main' })
    expect(hoisted.sendClusterParentMessage).toHaveBeenCalledTimes(1)
    expect(hoisted.sendClusterParentMessage).toHaveBeenCalledWith('d1', 'legacy', 'main')
  })

  it('无 catch：handler 拒绝原样上抛（同一 Error 实例，不包装不吞）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const rejection = Object.assign(new Error('缺少 actorSessionId（§5.5 fail-loud）'), {
      name: 'SubagentControlError',
      code: 'MISSING_ACTOR'
    })
    hoisted.terminateClusterNode.mockRejectedValueOnce(rejection)
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    await expect(handler({}, { sessionId: 'd2', scope: 'node' })).rejects.toBe(rejection)
  })

  it('终止链不调用 legacy 父留言 handler（spy 断言 0 次）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    await handler(
      {},
      {
        sessionId: 'd2',
        scope: 'node',
        actorSessionId: 'main',
        idempotencyKey: 'term:d2:req-0002',
        note: null,
        tags: [],
        reasonCode: 'human_withdrawal'
      }
    )
    expect(hoisted.terminateClusterNode).toHaveBeenCalledTimes(1)
    expect(hoisted.sendClusterParentMessage, 'R-M13-01：终止链零父留言').toHaveBeenCalledTimes(0)
  })

  it('红先证：3 实参旧锁判据非恒真（反事实断言 4 实参必抛）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handler = registeredHandlers().get(TERMINATE_CHANNEL) as Handler
    await handler({}, { sessionId: 'd2', scope: 'node', actorSessionId: 'main' })
    const call = hoisted.terminateClusterNode.mock.calls[0]
    expect(call).toHaveLength(3)
    expect(() => expect(call).toHaveLength(4)).toThrow()
  })
})

describe('f39 W3：cluster-subtree-activity（聚合快照 + fail-closed）', () => {
  const ACTIVITY_CHANNEL = 'agent-session-stream:cluster-subtree-activity'

  it('渠道注册（自检）+ 聚合调用 computeSubtreeActivity 的原样响应', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    ;(mod.registerSessionStreamIpc as () => void)()
    const handlers = registeredHandlers()
    expect(typeof handlers.get(ACTIVITY_CHANNEL), '自检：subtree-activity 处理器已注册').toBe('function')
    // 红先证（反事实）：若 handler 未注册，本断言必抛（证明注册判据非恒真）。
    expect(() => expect(typeof handlers.get(ACTIVITY_CHANNEL)).toBe('undefined')).toThrow()

    ;(mod.__resetSubtreeActivityCachesForTest as (() => void) | undefined)?.()
    hoisted.layeredDelegation.mockReturnValue({ byDepth: [[{ id: 'session_root' }]] })
    hoisted.resolveGovernanceChildId.mockImplementation(async (id: string) =>
      id === 'session_root' ? 'ses_root' : id
    )
    hoisted.getKernelBusySessionIdsCoalesced.mockResolvedValue(['ses_root'])
    hoisted.listKernelSessionsFromKernel.mockResolvedValue([
      { kernelSessionId: 'ses_root' },
      { kernelSessionId: 'ses_ko', parentKernelSessionId: 'ses_root' }
    ])
    const computed = {
      sessionId: 'session_root',
      active: true,
      runningRuns: [],
      runningSessionIds: [],
      activityUnknown: false,
      source: 'mixed' as const,
      observedAt: '2026-11-06T00:00:00.000Z'
    }
    hoisted.computeSubtreeActivity.mockReturnValue(computed)

    const handler = handlers.get(ACTIVITY_CHANNEL) as Handler
    const r = await handler({}, { sessionId: 'session_root' })

    expect(hoisted.computeSubtreeActivity, '自检：聚合计算发生').toHaveBeenCalledTimes(1)
    const input = hoisted.computeSubtreeActivity.mock.calls[0][0] as Record<string, unknown>
    expect(input).toMatchObject({
      sessionId: 'session_root',
      kernelRootSessionId: 'ses_root',
      kernelOnlyKernelIds: ['ses_ko'],
      registryStates: { session_root: 'idle' }
    })
    expect([...(input.busyKernelIds as Set<string>)]).toEqual(['ses_root'])
    expect(r).toEqual(computed)
  })

  it('聚合快照：已登记后代映射 + kernel-only + registry 状态一并注入', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    hoisted.layeredDelegation.mockReturnValue({
      byDepth: [[{ id: 'session_root' }], [{ id: 'session_a' }]]
    })
    const compute = vi.fn((input: unknown) => input as never)
    await (mod.buildSubtreeActivityForSession as (
      sessionId: string,
      deps: Record<string, unknown>
    ) => Promise<unknown>)('session_root', {
      resolveKernelId: async (id: string) =>
        id === 'session_root' ? 'ses_root' : id === 'session_a' ? 'ses_a' : id,
      getBusyKernelIds: async () => ['ses_a'],
      listKernelSessions: async () => [
        { kernelSessionId: 'ses_root' },
        { kernelSessionId: 'ses_a', parentKernelSessionId: 'ses_root' },
        { kernelSessionId: 'ses_ko', parentKernelSessionId: 'ses_a' }
      ],
      getRegistryState: () => 'running',
      compute
    })

    expect(compute, '自检：compute 被调用').toHaveBeenCalledTimes(1)
    const input = compute.mock.calls[0][0] as Record<string, unknown>
    expect(input.registeredDescendants).toEqual([{ cherryId: 'session_a', kernelSessionId: 'ses_a' }])
    expect(input.kernelOnlyKernelIds).toEqual(['ses_ko'])
    expect(input.registryStates).toEqual({ session_root: 'running', session_a: 'running' })
    expect([...(input.busyKernelIds as Set<string>)]).toEqual(['ses_a'])
  })

  it('fail-closed：busy 不可达 ⇒ busyKernelIds=null（activityUnknown；不得当静默）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
    hoisted.layeredDelegation.mockReturnValue({ byDepth: [[{ id: 'session_root' }]] })
    const compute = vi.fn((input: unknown) => input as never)
    await (mod.buildSubtreeActivityForSession as (
      sessionId: string,
      deps: Record<string, unknown>
    ) => Promise<unknown>)('session_root', {
      resolveKernelId: async () => 'ses_root',
      getBusyKernelIds: async () => {
        throw new Error('kernel busy unavailable')
      },
      listKernelSessions: async () => [{ kernelSessionId: 'ses_root' }],
      getRegistryState: () => 'idle',
      compute
    })

    const input = compute.mock.calls[0][0] as Record<string, unknown>
    expect(input.busyKernelIds, 'busy 不可达 ⇒ null（fail-closed unknown）').toBeNull()
    expect(() => expect(input.busyKernelIds).toEqual(new Set())).toThrow()
  })
})
