/**
 * GUI(eureka agents 页) 回合模型/provider 跟随回归（红先证两跑）。
 *
 * 背景：核会话复用后，模型只靠 `POST /api/session/:id/agent` bind 传播；一旦 bind 被
 * 跳过/失败但核会话仍被复用，prompt 请求体不带 model ⇒ 会话锁死在首次请求的模型/provider，
 * 人类新输入切换 provider 后不跟随。修复 = 每个新回合的 prompt 携带当前 modelRef
 * （回合内不变，核 busy+变更 → 409 冻结语义保留）。
 *
 * 本用例驱动真实 `runInvocation`（经 `invoke`），只替身外部 IO（kernel manager / 会话建 /
 * 事件订阅 / 桥请求）。断言对象 = **核收到的 prompt 请求体**（requestJson 捕获），
 * 可脱离真实核运行。
 *
 * 红先证：改前跑 → GREEN 用例失败、`it.fails` 反事实用例失败（旧行为不带 model 断言成立，
 * 证明判据能红）；改后跑 → 全绿。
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
  ({ id: 'cherry-model-follow', agent_id: 'eureka', model }) as never

/**
 * 只替身外部 IO；保留真实 runInvocation 顺序（ensureSessionModel/syncKernelProvider 用
 * 与生产同形的 session.model → modelRef 映射，避免 provider 目录/写盘噪声）。
 */
function wireService(service: any, captured: Captured[]): void {
  service.ensureSessionModel = async (s: any) => s
  service.syncKernelProvider = async (s: any): Promise<ModelRef | null> => {
    const m = s.model
    if (!m || typeof m !== 'string' || !m.includes(':')) return null
    const [providerID, modelId] = m.split(':')
    return { providerID, modelId }
  }
  service.createKernelSession = async () => 'ses_model_follow'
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

async function invokeOnce(mod: Mod, service: any, model: string): Promise<void> {
  const stream = await service.invoke('hi', makeSession(model), new AbortController())
  stream.on('data', () => undefined)
}

const countPrompts = (captured: Captured[]) => captured.filter((c) => PROMPT_RE.test(c.path)).length

describe('GUI 回合模型/provider 跟随（prompt 携带当前 modelRef）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockReset().mockResolvedValue(undefined)
    hoisted.runBeforeFirstPrompt.mockReset().mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('GREEN：第二次 invoke 且 session.model 变更 → 两次 prompt 各带当前 model，第二次为新 provider/model', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(mod, service, 'providerA:modelA')
    expect(await waitFor(() => countPrompts(captured) >= 1)).toBe(true)

    await invokeOnce(mod, service, 'providerB:modelB')
    expect(await waitFor(() => countPrompts(captured) >= 2)).toBe(true)

    const prompts = captured.filter((c) => PROMPT_RE.test(c.path))
    expect(prompts).toHaveLength(2)
    // 首次 invoke：携带与 bind 一致的 model（不破坏回合语义）
    expect(prompts[0].body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
    // 第二次 = 新 provider/model（跟随人类新输入）
    expect(prompts[1].body.model).toEqual({ id: 'modelB', providerID: 'providerB' })
  }, 8000)

  it('GREEN：modelRef=null（session.model 无 provider:model 形）→ prompt body 不带 model（旧行为不变）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(mod, service, 'nomodel')
    expect(await waitFor(() => countPrompts(captured) >= 1)).toBe(true)

    const prompt = captured.find((c) => PROMPT_RE.test(c.path))!
    expect(prompt.body).not.toHaveProperty('model')
  }, 8000)

  it.fails('RED 反事实：修复前第二次 prompt 不带 model（修复后该断言抛错 ⇒ it.fails 通过）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(mod, service, 'providerA:modelA')
    expect(await waitFor(() => countPrompts(captured) >= 1)).toBe(true)
    await invokeOnce(mod, service, 'providerB:modelB')
    expect(await waitFor(() => countPrompts(captured) >= 2)).toBe(true)

    const prompts = captured.filter((c) => PROMPT_RE.test(c.path))
    // 旧行为：第二次 prompt 无 model。修复后此处必抛 AssertionError。
    expect(prompts[1].body).not.toHaveProperty('model')
  }, 8000)
})
