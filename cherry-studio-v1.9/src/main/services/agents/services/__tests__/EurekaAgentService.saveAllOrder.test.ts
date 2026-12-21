// E7-D saveAll 顺序断言（S4.5 T14 · Batch 4，设计书 v2 E7.2/E7.3 验收③）。
//
// 变更文档：.trae/documents/20260903_模块0_T14Batch4对抗与三重闸门.md。
//
// E7.3 验收③：「启动会话时 dirty 缓冲自动 saveAll 后才发执行指令（顺序断言）」。
// 承载机制（Batch 2 已落，本批验证非新实现）：EurekaAgentService.runInvocation
// 在 sendKernelPrompt 之前 await runBeforeFirstPrompt(...)（hooks 注册面 +
// 生产挂点结构性顺序）。saveAllDirty 语义以注册探针 handler 承载验证——机制
// 顺序保证成立，未来渲染层/面板侧 saveAll 作为 handler 注册即获同一保证。
//
// 现状登记（诚实边界）：渲染层全局 saveAllDirty（E7.2 launchAgent 前置）当前
// 未实现——Batch 3 编辑缓冲为组件级 dirty + Ctrl+S 手动保存；本族用例验证的
// 是 hooks 机制在生产挂点的顺序语义（对抗点：挂点被改为 fire-and-forget 时
// 本族红）。
//
// 测试模式：独立成文件同 EurekaAgentService.timing.test.ts（mock 重依赖链 +
// resetModules 每用例独立模块实例）；窗口化判据 N=2000ms。
// 红锚（先红后绿）：挂点 await 改 void → D1 红（prompt 先于 saveAll 完成到达）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn(),
  getKernelSessionMapping: vi.fn()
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
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping
  }
}))

import type { AgentStreamEvent } from '../../interfaces/AgentStreamInterface'

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

async function waitFor(cond: () => boolean, windowMs: number, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

type TimingModule = typeof import('../EurekaAgentService')

const envSnapshot = new Map<string, string | undefined>()

async function loadService(env: Record<string, string> = {}): Promise<{
  mod: TimingModule
  service: InstanceType<TimingModule['default']>
  registerHandler: typeof import('../../../idepanel/sessionBaseline')['registerBeforeFirstPrompt']
}> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  // 模块底部 wiring 已注册 E18 基线 handler——注销防 invoke 前置对工程根全量
  // 枚举拖慢用例（同 timing.test 先例）；随后注册本族 saveAll 探针 handler
  const { registerBeforeFirstPrompt, resetBeforeFirstPromptHandlers } = await import(
    '../../../idepanel/sessionBaseline'
  )
  resetBeforeFirstPromptHandlers()
  return { mod, service: new mod.default(), registerHandler: registerBeforeFirstPrompt }
}

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const matchSessionCreate = (url: string, init?: RequestInit) =>
  url.endsWith('/api/session') && init?.method === 'POST'
const matchPrompt = (url: string, init?: RequestInit) => /\/api\/session\/[^/]+\/prompt$/.test(url) && init?.method === 'POST'
const matchMessages = (url: string) => /\/api\/session\/[^/]+\/message$/.test(url)

describe('E7-D saveAll 顺序断言（E7.3 验收③：runBeforeFirstPrompt 先于 sendKernelPrompt await 完成）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.getKernelSessionMapping.mockReset()
  })

  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('D1 慢 saveAll handler（200ms）未完成前 prompt 不得下发；完成后 prompt 才到达（时间线顺序）', async () => {
    const { service, registerHandler } = await loadService()

    const timeline: Array<{ at: number; what: string }> = []
    let saveAllDone = false
    let promptObservedBeforeSaveAll = false

    registerHandler(async () => {
      timeline.push({ at: Date.now(), what: 'saveAll:start' })
      // 模拟 dirty 缓冲批量落盘耗时（对窗口观察足够显著）
      await new Promise((r) => setTimeout(r, 200))
      saveAllDone = true
      timeline.push({ at: Date.now(), what: 'saveAll:done' })
    })

    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      if (url.endsWith('/api/event')) {
        // 永不结束的受控流（事件通道挂起即可——本用例只观察 prompt 时序）
        return new Response(new ReadableStream<Uint8Array>({ start: () => undefined }), { status: 200 })
      }
      if (matchSessionCreate(url, init)) return jsonResponse({ data: { id: 'ses-d1' } })
      if (matchPrompt(url, init)) {
        timeline.push({ at: Date.now(), what: 'prompt:sent' })
        if (!saveAllDone) promptObservedBeforeSaveAll = true
        return jsonResponse({})
      }
      if (matchMessages(url)) return jsonResponse({ data: [] })
      if (url.includes('127.0.0.1:7777')) return jsonResponse({})
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('batch4-saveall-order', makeSession('cherry-d1'), new AbortController())
    stream.on('data', (e) => events.push(e))

    // 窗口判据：saveAll 200ms 慢路径内 prompt 绝不出现（红锚：挂点 void 化时
    // promptBeforeSaveAll=true——fire-and-forget 让首指令跑在缓冲落盘前）
    const promptSent = await waitFor(() => timeline.some((t) => t.what === 'prompt:sent'), 2000)
    expect(promptSent).toBe(true)
    expect(promptObservedBeforeSaveAll).toBe(false)

    // 时间线顺序：saveAll:done 先于 prompt:sent（顺序断言核心）
    const doneAt = timeline.find((t) => t.what === 'saveAll:done')?.at ?? 0
    const promptAt = timeline.find((t) => t.what === 'prompt:sent')?.at ?? 0
    expect(doneAt).toBeGreaterThan(0)
    expect(promptAt).toBeGreaterThanOrEqual(doneAt)

    // 收口：推终态回合事件（受控流不可 push，直接以 abort 收口亦可——断言已闭合，
    // 不依赖完整回合收尾；restoreAllMocks 清理挂起流）
    fetchMock.mockRestore()
  }, 8000)

  it('D2 双 handler 依序执行（saveAll → baseline）且 saveAll 失败降级不阻断 prompt（治理先例）', async () => {
    const { service, registerHandler } = await loadService()

    const order: string[] = []
    let promptObserved = false

    registerHandler(async () => {
      order.push('saveAll')
      throw new Error('simulated saveAll failure') // 失败降级 warn 不阻断（Batch 2 语义）
    })
    registerHandler(async () => {
      order.push('baseline')
    })

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      if (url.endsWith('/api/event')) {
        return new Response(new ReadableStream<Uint8Array>({ start: () => undefined }), { status: 200 })
      }
      if (matchSessionCreate(url, init)) return jsonResponse({ data: { id: 'ses-d2' } })
      if (matchPrompt(url, init)) {
        promptObserved = true
        return jsonResponse({})
      }
      if (matchMessages(url)) return jsonResponse({ data: [] })
      if (url.includes('127.0.0.1:7777')) return jsonResponse({})
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const stream = await service.invoke('batch4-hooks-degrade', makeSession('cherry-d2'), new AbortController())
    stream.on('data', () => undefined)

    const promptSent = await waitFor(() => promptObserved, 2000)
    // saveAll 失败 → 降级 warn，hooks 链继续（baseline 执行）且 prompt 正常下发
    expect(promptSent).toBe(true)
    expect(order).toEqual(['saveAll', 'baseline'])
  }, 8000)
})
