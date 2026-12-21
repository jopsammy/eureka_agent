// F05-D10（2026-11-08）：B03-D10 消费侧兜底——settled 回合丢弃的 subagent-start
// 仍须完成账本登记（registerChildSession 幂等补锚 + 向父会话 bus 具现）。
//
// 缺陷锚（f24_d10_review_brief §5）：E28 归属补发经桥侧异步投递，晚于同一回合
// text.ended→step.ended；消费侧 turn 已 settle ⇒ turn-listener DROPPED(settled) +
// relay SKIPPED(active-turn) ⇒ registerChildSession 从未调用 ⇒ 委派区「暂无委派」+
// DB 孩子未挂父。
//
// 本用例以确定性时序复现：同一 tick 内先 dispatch step.ended（settle），紧随其后
// dispatch subagent-start（不 await，微任务未 flush ⇒ activeTurns 仍在、settled 已真）。
// 修复前 settled 分支直接 return（registerChildSession=0）= 红；修复后兜底登记 = 绿。
//
// 模块加载纪律与 timing.test.ts 同款（resetModules + 手动 mock 重依赖链）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession
  }
}))

type KernelEvent = Record<string, unknown>

function createControlledSse() {
  let controller!: ReadableStreamDefaultController<Uint8Array>
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      controller = c
    }
  })
  const encoder = new TextEncoder()
  return {
    response: new Response(stream, { status: 200 }),
    push(event: KernelEvent) {
      controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`))
    }
  }
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

type Mod = typeof import('../EurekaAgentService')

async function loadService(): Promise<{ mod: Mod; service: InstanceType<Mod['default']> }> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return { mod, service: new mod.default() }
}

function dispatchEvent(mod: Mod, event: KernelEvent): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
}

describe('F05-D10 settled-turn subagent-start 账本兜底（消费侧最终一致）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockResolvedValue('cherry-child-d10')
    delete process.env.EUREKA_SUBAGENT_DELEGATION
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('R-D10 红→绿：settled 后到达的 subagent-start 仍登记孩子 + 向父会话具现', async () => {
    const { mod, service } = await loadService()
    // 器械隔离：流桥真实现会触发 coordinator→GES fetch（生产链由 MDLT 承证）。
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')

    const sse = createControlledSse()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (url.endsWith('/api/session')) return jsonResponse({ data: { id: 'ses-d10' } })
      if (/\/api\/session\/[^/]+\/prompt$/.test(url)) return jsonResponse({})
      if (url.includes('127.0.0.1:7777')) return jsonResponse({})
      if (/127\.0\.0\.1:4096\/session\/[^/]+$/.test(url)) return jsonResponse({ data: { id: 'mirrored' } })
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const stream = await service.invoke('F05-D10 probe', makeSession('cherry-d10'), new AbortController())
    stream.on('data', () => undefined)

    // 等待 turn-listener + relay 均订阅到本会话核频道（runInvocation 订阅已建立）。
    const subscribed = await waitFor(() => mod.globalEventStream.hasSubscribers('ses-d10'), 3000)
    expect(subscribed).toBe(true)

    // D10 确定性时序：同一 tick 内先 settle，再迟到 subagent-start（微任务未 flush）。
    dispatchEvent(mod, {
      type: 'session.next.step.ended',
      sessionID: 'ses-d10',
      data: { finish: 'stop' }
    })
    dispatchEvent(mod, {
      type: 'subagent-start',
      sessionID: 'ses-d10',
      subagent: { name: 'Homura', kind: 'governance' },
      ref: 'S2:步1',
      childSessionId: 'ses-child-d10',
      parentSessionId: 'ses-d10',
      task: '写治理锚点: S2:步1'
    })

    // 修复前（红）：settled 分支直接 return ⇒ registerChildSession 恒 0 次。
    const registered = await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)
    expect(registered).toBe(true)
    const call = hoisted.registerChildSession.mock.calls[0]
    expect(call[0]).toBe('cherry-d10')
    expect(call[1]).toBe('ses-child-d10')
    expect(call[2]).toBe('Homura')

    // 具现：向父会话 bus 投递 subagent-start raw 帧（渲染层委派块/委派区数据源）。
    const startFrame = await waitFor(() =>
      publishSpy.mock.calls.some(
        (c) =>
          (c[1] as { chunk?: { rawValue?: { type?: string } } })?.chunk?.rawValue?.type === 'subagent-start'
      )
    )
    expect(startFrame).toBe(true)
    const frame = publishSpy.mock.calls
      .map((c) => c[1] as { chunk?: { rawValue?: Record<string, unknown> } })
      .find((e) => e?.chunk?.rawValue?.type === 'subagent-start')
    expect(frame?.chunk?.rawValue?.parentSessionId).toBe('cherry-d10')
    expect(frame?.chunk?.rawValue?.childKernelSessionId).toBe('ses-child-d10')
  })

  it('G-D10a 守护：settled 后到达的非 subagent-start（如 text.delta）不触发登记', async () => {
    const { mod, service } = await loadService()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)

    const sse = createControlledSse()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (url.endsWith('/api/session')) return jsonResponse({ data: { id: 'ses-d10g' } })
      if (/\/api\/session\/[^/]+\/prompt$/.test(url)) return jsonResponse({})
      if (url.includes('127.0.0.1:7777')) return jsonResponse({})
      if (/127\.0\.0\.1:4096\/session\/[^/]+$/.test(url)) return jsonResponse({ data: { id: 'mirrored' } })
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const stream = await service.invoke('guard', makeSession('cherry-d10g'), new AbortController())
    stream.on('data', () => undefined)
    expect(await waitFor(() => mod.globalEventStream.hasSubscribers('ses-d10g'), 3000)).toBe(true)

    dispatchEvent(mod, { type: 'session.next.step.ended', sessionID: 'ses-d10g', data: { finish: 'stop' } })
    dispatchEvent(mod, { type: 'session.next.text.delta', sessionID: 'ses-d10g', data: { delta: 'late' } })

    // 给足微任务/定时器窗口，确认非 subagent-start 事件不产生登记。
    await new Promise((r) => setTimeout(r, 150))
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  })

  it('G-D10b 归属失败关闭：settled 后到达缺归属 subagent-start 不登记（不静默挂根）', async () => {
    const { mod, service } = await loadService()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)

    const sse = createControlledSse()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (url.endsWith('/api/session')) return jsonResponse({ data: { id: 'ses-d10o' } })
      if (/\/api\/session\/[^/]+\/prompt$/.test(url)) return jsonResponse({})
      if (url.includes('127.0.0.1:7777')) return jsonResponse({})
      if (/127\.0\.0\.1:4096\/session\/[^/]+$/.test(url)) return jsonResponse({ data: { id: 'mirrored' } })
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const stream = await service.invoke('orphan', makeSession('cherry-d10o'), new AbortController())
    stream.on('data', () => undefined)
    expect(await waitFor(() => mod.globalEventStream.hasSubscribers('ses-d10o'), 3000)).toBe(true)

    dispatchEvent(mod, { type: 'session.next.step.ended', sessionID: 'ses-d10o', data: { finish: 'stop' } })
    // 缺 parentSessionId/sessionID 的 subagent-start：subagentEventOwner 为空 → fail-closed。
    dispatchEvent(mod, {
      type: 'subagent-start',
      childSessionId: 'ses-orphan-d10',
      ref: 'S2:orphan',
      task: '无主'
    })

    await new Promise((r) => setTimeout(r, 150))
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  })
})
