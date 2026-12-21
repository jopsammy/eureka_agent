/**
 * C3（2026-12-09）内核相位 chunk 契约红绿锚（主进程）。
 *
 * 变更档：.trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md §二 C3。
 *
 * 契约：
 *   - 内核 `session.status(phase=..., tools=[...], phase_started_at_ms=...)` →
 *     `buildKernelPhaseChunk` 产出 `{type:'eureka-agent-phase', phase, tools(≤3), atMs,
 *     sessionId, kernelSessionId}`（非文本，不物化 assistant）。
 *   - 该 chunk 必须被 `shouldPublishChunkToBus(false, ...)` 放行（publishToBus=false 的
 *     chatbox 会话也要进 bus，供 agents/其它订阅侧消费）。
 *   - `session.status` 本身不被 `mapToTextStreamPart` 映射为文本活动（返回 null）。
 *
 * 红先证（两跑制）：修前 `buildKernelPhaseChunk` 未导出 ⇒ 本用例红（typeof undefined）。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('@main/services/idepanel/sessionBaseline', () => ({
  runBeforeFirstPrompt: vi.fn(),
  resetBeforeFirstPromptHandlers: vi.fn()
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(),
    updateSession: vi.fn()
  }
}))

type Module = typeof import('../EurekaAgentService')

const loadModule = async (): Promise<Module> => {
  vi.resetModules()
  return import('../EurekaAgentService')
}

const phaseEvent = (over: Record<string, unknown> = {}) =>
  ({
    type: 'session.status',
    data: {
      sessionID: 'ses_kernel_phase',
      status: 'busy',
      phase: 'tool_call',
      tools: ['write', 'edit', 'read', 'bash'],
      phase_started_at_ms: 1_796_000_000_000,
      ...over
    }
  }) as Parameters<Module['buildKernelPhaseChunk']>[0]

describe('C3 内核相位 chunk（buildKernelPhaseChunk / bus carve-out / 非文本活动）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('session.status(phase) → eureka-agent-phase chunk（tools 去重/≤3，atMs 透传）', async () => {
    const mod = await loadModule()
    expect(typeof mod.buildKernelPhaseChunk, 'buildKernelPhaseChunk 必须导出').toBe('function')
    const chunk = mod.buildKernelPhaseChunk(phaseEvent(), 'cherry_1', 'ses_kernel_phase')
    expect(chunk).not.toBeNull()
    expect(chunk?.type).toBe('eureka-agent-phase')
    expect(chunk?.phase).toBe('tool_call')
    expect(chunk?.tools).toEqual(['write', 'edit', 'read'])
    expect(chunk?.atMs).toBe(1_796_000_000_000)
    expect(chunk?.sessionId).toBe('cherry_1')
    expect(chunk?.kernelSessionId).toBe('ses_kernel_phase')
  })

  it('无 phase 的 session.status / 非 status 事件 → null（不产生相位 chunk）', async () => {
    const mod = await loadModule()
    expect(mod.buildKernelPhaseChunk(phaseEvent({ phase: undefined }), 'c', 'k')).toBeNull()
    expect(
      mod.buildKernelPhaseChunk({ type: 'session.next.text.delta', data: { phase: 'x' } } as never, 'c', 'k')
    ).toBeNull()
  })

  it('phase chunk 不被 publishToBus=false 过滤（carve-out 放行）', async () => {
    const mod = await loadModule()
    expect(mod.shouldPublishChunkToBus(false, { type: 'eureka-agent-phase', phase: 'tool_call' })).toBe(true)
    // 对照：普通文本 delta 仍受 publishToBus=false 抑制（既有契约不回归）
    expect(mod.shouldPublishChunkToBus(false, { type: 'text-delta', text: 'x' })).toBe(false)
  })

  it('session.status 不被映射为文本活动（phase 不作为 text activity）', async () => {
    const mod = await loadModule()
    expect(mod.mapToTextStreamPart(phaseEvent() as never)).toBeNull()
  })
})
