/**
 * sessionStreamIpc 订阅引用计数修复（2026-12-10，GN-004 返回后 GUI 冻结残修 A）。
 *
 * 缺陷：`activeSubscriptions` 原为 `Map<string, () => void>` 单句柄；Subscribe 已有即幂等返回
 * （无计数，sessionStreamIpc.ts:510），Unsubscribe 无条件 `unsub()+delete`（:539-544）。
 * 同 id 两个订阅者并存时，第二个不建 bus listener；第一个退订即删唯一 listener ⇒ 仍挂载的
 * 视图永久收不到链 B 帧（H-C）。
 *
 * 目标（add-only，IPC 载荷/返回值不变）：句柄升级为 `{count, unsubscribe}`；Subscribe 已有则
 * count+1；Unsubscribe 有则 count-1，归零才 unsub+delete；缺失则幂等返回。
 *
 * 红先证（两跑制）：本测试在旧实现下 case①（双订阅 + 单退订后 bus listener 仍在、后续 chunk
 * 仍转发）与 case②（单退订后 listener 计数应为 1）必红；修复后全绿。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => {
  // 带真实登记语义的 bus 替身：subscribe 加入 session listener 集、unsubscribe 移除；
  // busEmit 只触达仍登记的 listener——使「退订误杀」在旧实现下可判红（captured 回调无效）。
  const listeners = new Map<string, Set<(chunk: unknown) => void>>()
  const busSubscribe = vi.fn((sessionId: string, listener: (chunk: unknown) => void) => {
    let set = listeners.get(sessionId)
    if (!set) {
      set = new Set()
      listeners.set(sessionId, set)
    }
    set.add(listener)
    return () => {
      set!.delete(listener)
    }
  })
  const busEmit = (sessionId: string, chunk: unknown): void => {
    const set = listeners.get(sessionId)
    if (!set) return
    for (const listener of [...set]) listener(chunk)
  }
  const listenerCount = (sessionId: string): number => listeners.get(sessionId)?.size ?? 0

  return {
    handle: vi.fn(),
    send: vi.fn(),
    busSubscribe,
    busEmit,
    listenerCount,
    onRegistryUpdated: vi.fn(),
    onTerminalRecordProduced: vi.fn()
  }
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
      webContents: { send: hoisted.send }
    })
  }
}))

vi.mock('../ChannelMessageHandler', () => ({
  channelMessageHandler: { abortSession: vi.fn() }
}))

vi.mock('../SessionStreamBus', () => ({
  GLOBAL_STREAM_CHANNEL: '$global',
  sessionStreamBus: { subscribe: hoisted.busSubscribe, publish: vi.fn() }
}))

vi.mock('../../EurekaAgentService', () => {
  class KernelSessionViewError extends Error {
    code = 'unknown'
  }
  return {
    childSessionCoordinator: { getState: vi.fn(() => 'idle') },
    computeSubtreeActivity: vi.fn(),
    getGovernanceChildLifecycle: vi.fn(),
    getGovernanceChildStatus: vi.fn(),
    getKernelActiveSessions: vi.fn(),
    getKernelBusySessionIdsCoalesced: vi.fn(async () => []),
    getKernelSessionState: vi.fn(),
    getSessionRunningState: vi.fn(async () => ({ running: false, source: 'unknown' })),
    KernelSessionViewError,
    globalEventStream: { isConnected: true },
    isGovernanceStopConfirmedState: vi.fn(),
    isStopMirrorWakeEnabled: vi.fn(() => true),
    listKernelSessionsFromKernel: vi.fn(async () => []),
    onKernelMirrorRegistryUpdated: hoisted.onRegistryUpdated,
    onTerminalRecordProduced: hoisted.onTerminalRecordProduced,
    requestHumanGlobalStopWithRetry: vi.fn(async () => ({})),
    resolveGovernanceChildId: vi.fn(async (id: string) => id),
    restoreDelegationBlocksForView: vi.fn(async () => {}),
    sendClusterParentMessage: vi.fn(),
    sessionRelay: {
      isDirty: vi.fn(() => false),
      clearDirty: vi.fn(),
      layeredDelegation: vi.fn(() => ({ byDepth: [] })),
      resolveParentRelay: vi.fn(() => null),
      findByCherryId: vi.fn(() => null)
    },
    setStopMirrorWakeEnabled: vi.fn(),
    stopGovernanceChild: vi.fn(),
    terminateClusterNode: vi.fn(),
    terminalRecordStore: { get: vi.fn(), list: vi.fn(() => []), getByFrameId: vi.fn() }
  }
})

import { IpcChannel } from '@shared/IpcChannel'

const SUBSCRIBE_CHANNEL = IpcChannel.AgentSessionStream_Subscribe
const UNSUBSCRIBE_CHANNEL = IpcChannel.AgentSessionStream_Unsubscribe

type Handler = (event: unknown, payload: unknown) => unknown

async function registerAndGetHandlers(): Promise<Map<string, Handler>> {
  const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>
  ;(mod.registerSessionStreamIpc as () => void)()
  return new Map(hoisted.handle.mock.calls.map((call) => [call[0] as string, call[1] as Handler] as const))
}

beforeEach(() => {
  hoisted.handle.mockClear()
  hoisted.send.mockClear()
  hoisted.busSubscribe.mockClear()
  hoisted.onRegistryUpdated.mockReset().mockImplementation(() => () => {})
  hoisted.onTerminalRecordProduced.mockReset().mockImplementation(() => () => {})
})

describe('sessionStreamIpc 订阅引用计数（add-only）', () => {
  it('① 双订阅 + 单退订 ⇒ bus listener 仍在、后续 chunk 仍转发', async () => {
    const handlers = await registerAndGetHandlers()
    const subscribe = handlers.get(SUBSCRIBE_CHANNEL) as Handler
    const unsubscribe = handlers.get(UNSUBSCRIBE_CHANNEL) as Handler
    const sid = 'sess-ref-a'

    expect(await subscribe({}, { sessionId: sid })).toEqual({ success: true })
    expect(await subscribe({}, { sessionId: sid })).toEqual({ success: true })
    // 幂等：只为该会话建立一个 bus listener（第二次是计数 +1，不重复建）
    expect(hoisted.busSubscribe.mock.calls.filter((call) => call[0] === sid)).toHaveLength(1)

    // 首个退订：计数 2→1，listener 必须仍在（旧实现此处会误杀 ⇒ 计数 0）
    await unsubscribe({}, { sessionId: sid })
    expect(hoisted.listenerCount(sid), '单退订后仍有一个订阅者持有 listener').toBe(1)

    // 后续 chunk 仍可转发（旧实现 listener 已被删 ⇒ busEmit 无触达 ⇒ send 不被调用 = 红）
    hoisted.send.mockClear()
    hoisted.busEmit(sid, { sessionId: sid, agentId: '', type: 'chunk', chunk: { type: 'tool-call' } })
    expect(hoisted.send, '剩余订阅者仍应收到后续 chunk').toHaveBeenCalled()
  })

  it('② 双退订 ⇒ listener 移除，后续 emit 不再转发', async () => {
    const handlers = await registerAndGetHandlers()
    const subscribe = handlers.get(SUBSCRIBE_CHANNEL) as Handler
    const unsubscribe = handlers.get(UNSUBSCRIBE_CHANNEL) as Handler
    const sid = 'sess-ref-b'

    await subscribe({}, { sessionId: sid })
    await subscribe({}, { sessionId: sid })

    await unsubscribe({}, { sessionId: sid })
    expect(hoisted.listenerCount(sid), '首个退订后仍剩 1 个引用').toBe(1)

    await unsubscribe({}, { sessionId: sid })
    expect(hoisted.listenerCount(sid), '归零后 bus listener 必须移除').toBe(0)

    hoisted.send.mockClear()
    hoisted.busEmit(sid, { sessionId: sid, agentId: '', type: 'chunk', chunk: { type: 'tool-call' } })
    expect(hoisted.send, '归零后不得再转发').not.toHaveBeenCalled()
  })

  it('③ 单订阅单退订 ⇒ 建一个 listener、退订即移除', async () => {
    const handlers = await registerAndGetHandlers()
    const subscribe = handlers.get(SUBSCRIBE_CHANNEL) as Handler
    const unsubscribe = handlers.get(UNSUBSCRIBE_CHANNEL) as Handler
    const sid = 'sess-ref-c'

    expect(await subscribe({}, { sessionId: sid })).toEqual({ success: true })
    expect(hoisted.busSubscribe.mock.calls.filter((call) => call[0] === sid)).toHaveLength(1)
    expect(hoisted.listenerCount(sid)).toBe(1)

    await unsubscribe({}, { sessionId: sid })
    expect(hoisted.listenerCount(sid)).toBe(0)
    expect(hoisted.busSubscribe.mock.calls.filter((call) => call[0] === sid)).toHaveLength(1)
  })

  it('④ 未知 id 退订 ⇒ 幂等返回，不建 listener、不抛', async () => {
    const handlers = await registerAndGetHandlers()
    const unsubscribe = handlers.get(UNSUBSCRIBE_CHANNEL) as Handler
    const sid = 'sess-ref-never-subscribed'

    expect(await unsubscribe({}, { sessionId: sid })).toEqual({ success: true })
    expect(hoisted.busSubscribe.mock.calls.filter((call) => call[0] === sid)).toHaveLength(0)
  })
})
