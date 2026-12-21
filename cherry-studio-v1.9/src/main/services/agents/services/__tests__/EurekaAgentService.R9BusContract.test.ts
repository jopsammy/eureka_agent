/**
 * R9（G-GATE，2026-10-27）：emitChunk → SessionStreamBus 契约（GUI 会话 publishToBus=false）。
 *
 * 背景：R9 live 在 dev-14 实证——GUI 会话经 `SessionMessageService` 以
 * `publishToBus=false` 创建（防文本双渲染）；turn 内 `subagent-intent` / `subagent-start`
 * 只进 HTTP SSE，被渲染层 adapter 静默忽略 ⇒ ghost 永远不可见（V2b 阻断）。
 * 修复 = `shouldPublishChunkToBus` carve-out（非文本帧 + U6 信号）。
 *
 * 本用例**驱动真实 `runInvocation` 的 emitChunk 闭包**（只替身外部 IO：
 * kernel manager / 会话登记 / 事件订阅），同时观察两条通道：
 *   - HTTP SSE（`aiStream.emit('data')`）⇒ 全量（含文本）；
 *   - SessionStreamBus（IPC → renderer）⇒ 仅 U6 + intent/start/cancel；
 *     文本不得上 bus = 不得双渲染（`publishToBus=false` 的既有契约不回归）。
 *
 * 红先证：交付记录含「移除修复」变异跑——carve-out 还原为仅 U6 时本用例必红。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  ensureReady: vi.fn(),
  runBeforeFirstPrompt: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('@main/services/idepanel/sessionBaseline', () => ({
  runBeforeFirstPrompt: hoisted.runBeforeFirstPrompt,
  resetBeforeFirstPromptHandlers: vi.fn()
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(),
    updateSession: vi.fn()
  }
}))

import type { AgentStreamEvent } from '../../interfaces/AgentStreamInterface'

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

const chunkTypeOf = (chunk: unknown): string => {
  const c = chunk as { type?: string; rawValue?: { type?: string } }
  return c?.type === 'raw' ? `raw:${String(c.rawValue?.type)}` : String(c?.type)
}

type ContractModule = typeof import('../EurekaAgentService')

const loadModule = async (): Promise<ContractModule> => {
  vi.resetModules()
  return import('../EurekaAgentService')
}

describe('R9 emitChunk → SessionStreamBus 契约（publishToBus=false）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockReset().mockResolvedValue(undefined)
    hoisted.runBeforeFirstPrompt.mockReset().mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('SSE 全量；bus 仅 intent/start/U6（文本不上 bus ⇒ 不双渲染）', async () => {
    const mod = await loadModule()
    vi.spyOn(mod.globalEventStream, 'waitUntilConnected').mockResolvedValue(undefined)

    const service = new mod.default({ publishToBus: false }) as unknown as Record<string, unknown> & {
      invoke: typeof mod.default.prototype.invoke
    }
    const session = makeSession('cherry-parent-r9bus')

    // 外部 IO 全替身：本用例只验证 emitChunk 的路由契约（不触核/桥/DB）。
    service.ensureSessionModel = async (s: unknown) => s
    service.syncKernelProvider = async () => null
    service.createKernelSession = async () => 'ses_r9bus'
    service.registerSessionRelay = () => undefined
    service.sendKernelPrompt = async () => undefined
    const emitted: unknown[] = []
    service.subscribeTurn = (
      _kernelSessionId: string,
      _abortController: AbortController,
      emit: (chunk: unknown) => void
    ) => {
      const chunks = [
        { type: 'text-delta', text: '文本', textDelta: '文本' },
        {
          type: 'raw',
          rawValue: {
            type: 'subagent-intent',
            childKernelSessionId: 'ses_child_r9bus',
            parentKernelSessionId: 'ses_r9bus',
            parentSessionId: 'cherry-parent-r9bus',
            ref: '',
            intentKey: 'ses_r9bus:ses_child_r9bus',
            task: 't',
            subagent: { name: 'eureka', kind: 'task' },
            atMs: 1,
            source: 'main-subagent-start',
            restored: 'unknown'
          }
        },
        {
          type: 'raw',
          rawValue: { type: 'subagent-start', childKernelSessionId: 'ses_child_r9bus', childSessionId: 'cherry-child' }
        },
        {
          type: 'raw',
          rawValue: {
            type: 'subagent-intent-cancelled',
            childKernelSessionId: 'ses_child_r9bus',
            intentKey: 'ses_r9bus:ses_child_r9bus',
            atMs: 2,
            reason: 'register-null'
          }
        },
        { type: 'eureka-u6-signal', signal: { signal_id: 'sig-r9bus', kind: 'question' } }
      ]
      for (const chunk of chunks) {
        emitted.push(chunk)
        emit(chunk)
      }
      return { promise: Promise.resolve(), unsubscribe: () => undefined }
    }

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const busChunks: unknown[] = []
    const unsubscribe = sessionStreamBus.subscribe('cherry-parent-r9bus', (event) => {
      const chunk = (event as { chunk?: unknown }).chunk
      if (chunk) busChunks.push(chunk)
    })

    const sseEvents: AgentStreamEvent[] = []
    const stream = await service.invoke('prompt', session, new AbortController())
    stream.on('data', (event: AgentStreamEvent) => sseEvents.push(event))

    const deadline = Date.now() + 2_000
    while (Date.now() < deadline && !sseEvents.some((e) => e.type === 'complete')) {
      await new Promise((resolve) => setTimeout(resolve, 10))
    }
    unsubscribe()

    const sseChunkTypes = sseEvents
      .filter((e) => e.type === 'chunk')
      .map((e) => chunkTypeOf((e as { chunk?: unknown }).chunk))
    // 器械自检：SSE 侧确实观测到全部帧（含 init 与文本）。
    expect(sseChunkTypes).toContain('text-delta')
    expect(sseChunkTypes).toEqual(
      expect.arrayContaining([
        'raw:init',
        'text-delta',
        'raw:subagent-intent',
        'raw:subagent-start',
        'raw:subagent-intent-cancelled',
        'eureka-u6-signal'
      ])
    )

    const busTypes = busChunks.map(chunkTypeOf)
    expect(busTypes, 'bus 仅非文本 carve-out；文本不得双发').toEqual([
      'raw:subagent-intent',
      'raw:subagent-start',
      'raw:subagent-intent-cancelled',
      'eureka-u6-signal'
    ])
    // 红先证（反事实）：修前（仅 U6 carve-out）intent/start 被抑制，本断言必抛；
    // 同时证明文本确实未上 bus（否则会双渲染）。
    expect(() => expect(busTypes).toContain('raw:subagent-intent')).not.toThrow()
    expect(() => expect(busTypes).toContain('text-delta')).toThrow()
    expect(emitted, '器械自检：subscribeTurn 替身确实投递了全部帧').toHaveLength(5)
  })
})
