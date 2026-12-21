/**
 * GUI 思考档位透传回归（reasoning-level-control · W3b · R5b）。
 *
 * 背景：`invoke` 接收 `AgentThinkingOptions`，此前只把 `agent` 透传给核；思考档位
 * （`variant` / 兼容别名 `reasoningLevel`）未随 prompt body 下发 ⇒ GUI 选择不生效。
 * 修复 = invoke 读取 variant 并透传到 prompt body 顶层 `variant` 字段；`auto` / 空不发送。
 *
 * 驱动真实 `runInvocation`（经 `invoke`），只替身外部 IO（kernel manager / 会话建 /
 * 事件订阅 / 桥请求）。断言对象 = **核收到的 prompt 请求体**（requestJson 捕获），可脱离
 * 真实核运行。
 *
 * 红先证（两跑制）：对**修复前**实现运行本文件 → 下列 GREEN 用例失败、`it.fails`
 * 反事实用例失败（证明判据能红）；修复后 → 全绿。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  ensureReady: vi.fn(),
  runBeforeFirstPrompt: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(async () => [])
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

type Mod = typeof import('../EurekaAgentService')
type ModelRef = { providerID: string; modelId: string }
type Captured = { path: string; body: any }

const PROMPT_RE = /\/api\/session\/[^/]+\/prompt$/

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return import('../EurekaAgentService')
}

const makeSession = (model: string) =>
  ({ id: 'cherry-reasoning-variant', agent_id: 'eureka', model }) as never

/** 只替身外部 IO；保留真实 runInvocation 顺序（与生产同形的 session.model → modelRef 映射）。 */
function wireService(service: any, captured: Captured[]): void {
  service.ensureSessionModel = async (s: any) => s
  service.syncKernelProvider = async (s: any): Promise<ModelRef | null> => {
    const m = s.model
    if (!m || typeof m !== 'string' || !m.includes(':')) return null
    const [providerID, modelId] = m.split(':')
    return { providerID, modelId }
  }
  service.createKernelSession = async () => 'ses_reasoning_variant'
  service.registerSessionRelay = () => undefined
  service.ensureStreamReady = async () => undefined
  service.subscribeTurn = () => ({ promise: Promise.resolve(), unsubscribe: () => undefined })
  service.requestJson = vi.fn(async (path: string, init: any) => {
    captured.push({ path, body: init?.body ? JSON.parse(init.body) : undefined })
    return {}
  })
}

async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((resolve) => setTimeout(resolve, stepMs))
  }
  return cond()
}

async function invokeOnce(
  service: any,
  model: string,
  thinkingOptions?: Record<string, unknown>
): Promise<void> {
  const stream = await service.invoke(
    'hi',
    makeSession(model),
    new AbortController(),
    undefined,
    thinkingOptions as never
  )
  stream.on('data', () => undefined)
}

const prompts = (captured: Captured[]) => captured.filter((c) => PROMPT_RE.test(c.path))

describe('GUI 思考档位透传（prompt 携带 variant）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockReset().mockResolvedValue(undefined)
    hoisted.runBeforeFirstPrompt.mockReset().mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('GREEN：thinkingOptions.variant="high" → prompt body.variant="high"', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA', { variant: 'high' })
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    const prompt = prompts(captured)[0]
    expect(prompt.body.variant).toBe('high')
  }, 8000)

  it('GREEN：兼容别名 reasoningLevel="medium" → prompt body.variant="medium"', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA', { reasoningLevel: 'medium' })
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    expect(prompts(captured)[0].body.variant).toBe('medium')
  }, 8000)

  it('GREEN：variant="auto" → 不发送（body 无 variant）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA', { variant: 'auto' })
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    expect(prompts(captured)[0].body).not.toHaveProperty('variant')
  }, 8000)

  it('GREEN：无 thinkingOptions → 不发送 variant（旧行为不变）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA')
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    expect(prompts(captured)[0].body).not.toHaveProperty('variant')
  }, 8000)

  it('GREEN：variant 与 model 共存（互不覆盖）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA', { variant: 'low' })
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    const body = prompts(captured)[0].body
    expect(body.variant).toBe('low')
    expect(body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
  }, 8000)

  it.fails('RED 反事实：修复前 variant 不透传（修复后该断言抛错 ⇒ it.fails 通过）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA', { variant: 'high' })
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    // 旧行为：body 无 variant。修复后此处必抛 AssertionError。
    expect(prompts(captured)[0].body).not.toHaveProperty('variant')
  }, 8000)
})
