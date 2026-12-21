/**
 * 独立验证叶（对抗性）——GUI「回合模型/provider 跟随」从人类语义独立复算。
 *
 * 人类语义（唯一判据）：运行回合期间同一 provider；**再次人类输入并改变 provider 后应跟随**。
 *
 * 与实现叶测试（`EurekaAgentService.promptModelBinding.test.ts`）的关键区别：
 *  - 实现叶把 `createKernelSession` 整个替身掉（返回固定 id），**没有**触发复用核会话时的
 *    `POST /api/session/:id/agent` bind 分支，也没有校验 bind 与 prompt 是否一致；
 *  - 本验证叶**保留真实 `runInvocation` + 真实 `createKernelSession` + 真实 `sendKernelPrompt`**，
 *    只替身外部 IO（kernel manager / provider 目录 / SSE 订阅 / 桥请求）。断言对象 = 桥收到的
 *    实际请求体（create / bind / prompt），可脱离真实核运行。
 *
 * 冻结语义（回合内不变）不在客户端强求：本测试证明客户端**不会**在 busy 中重发改动
 * （每回合只在回合开始发一次 prompt），变更跟随发生在“新回合”。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  ensureReady: vi.fn(),
  runBeforeFirstPrompt: vi.fn(),
  getAvailableProviders: vi.fn(async () => [] as unknown[])
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: hoisted.getAvailableProviders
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
type Captured = { path: string; body: any }

const CREATE_RE = /^\/api\/session$/
const BIND_RE = /^\/api\/session\/[^/]+\/agent$/
const PROMPT_RE = /^\/api\/session\/[^/]+\/prompt$/

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return import('../EurekaAgentService')
}

const makeSession = (model: string) => ({ id: 'cherry-verify', agent_id: 'eureka', model }) as never

/**
 * 只替身外部 IO。真实保留 runInvocation / createKernelSession / sendKernelPrompt。
 * `syncKernelProvider` 替身 = 生产同形的 `provider:model` 切分（该映射为**既有**行为，
 * 已被 prokaryonProviderId 等用例钉死；本叶聚焦**新增 payload 传播**，不在此重复 provider 目录/写盘）。
 */
function wireService(service: any, captured: Captured[]): void {
  service.syncKernelProvider = async (s: any): Promise<{ providerID: string; modelId: string } | null> => {
    const m = s.model
    if (!m || typeof m !== 'string' || !m.includes(':')) return null
    const [providerID, modelId] = m.split(':')
    if (!providerID || !modelId) return null
    return { providerID, modelId }
  }
  service.registerSessionRelay = (): void => undefined
  service.ensureStreamReady = async (): Promise<void> => undefined
  service.subscribeTurn = () => ({ promise: Promise.resolve(), unsubscribe: () => undefined })
  service.requestJson = vi.fn(async (path: string, init: any) => {
    const body = init?.body ? JSON.parse(init.body) : undefined
    captured.push({ path, body })
    // 2026-12-10 C：复用分支新增「订阅前 canonical 终态基线」GET /state；提供合法无终态视图
    // （本文件聚焦 prompt/model 传播，不重复终态语义；非断言放宽——既有断言与判据不变）。
    if (/\/state$/.test(path)) {
      return { data: { session_id: 'ses_state_probe', state: 'idle', terminal: null, terminal_confirmed: false } }
    }
    if (CREATE_RE.test(path)) return { data: { id: 'ses_created' } }
    return {}
  })
}

async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function invokeOnce(service: any, model: string, lastAgentSessionId?: string): Promise<void> {
  const stream = await service.invoke('hi', makeSession(model), new AbortController(), lastAgentSessionId)
  stream.on('data', () => undefined)
}

const prompts = (c: Captured[]) => c.filter((x) => PROMPT_RE.test(x.path))
const creates = (c: Captured[]) => c.filter((x) => CREATE_RE.test(x.path))
const binds = (c: Captured[]) => c.filter((x) => BIND_RE.test(x.path))

describe('独立验证：GUI 新回合 prompt 携带当前 model（真实 create/bind/prompt 请求体）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockReset().mockResolvedValue(undefined)
    hoisted.runBeforeFirstPrompt.mockReset().mockResolvedValue(undefined)
    hoisted.getAvailableProviders.mockReset().mockResolvedValue([])
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('新建分支首回合：create 与 prompt 携带同一 model（首轮不变，无副作用）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA')
    expect(await waitFor(() => creates(captured).length >= 1 && prompts(captured).length >= 1)).toBe(true)

    expect(creates(captured)).toHaveLength(1)
    expect(creates(captured)[0].body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
    expect(prompts(captured)).toHaveLength(1)
    expect(prompts(captured)[0].body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
    // 新建分支不应出现 bind 请求
    expect(binds(captured)).toHaveLength(0)
  }, 8000)

  it('复用分支：第二次人类输入换 provider → prompt 跟随新 provider，且 bind 与 prompt 一致', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    // 回合 1：新建（providerA）
    await invokeOnce(service, 'providerA:modelA')
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)

    // 回合 2：人类切到 providerB 后再发 → 复用核会话（lastAgentSessionId 非空）
    await invokeOnce(service, 'providerB:modelB', 'ses_created')
    expect(await waitFor(() => prompts(captured).length >= 2)).toBe(true)

    // 仅首回合新建一次，第二回合复用（不新建）
    expect(creates(captured)).toHaveLength(1)
    // 第二回合走了 bind 分支
    expect(binds(captured)).toHaveLength(1)
    const bind = binds(captured)[0]
    expect(bind.path).toBe('/api/session/ses_created/agent')
    expect(bind.body.model).toEqual({ provider: 'providerB', model_id: 'modelB' })

    const p = prompts(captured)
    expect(p).toHaveLength(2)
    expect(p[0].body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
    // 关键判据：新回合请求体跟随新 provider/model
    expect(p[1].body.model).toEqual({ id: 'modelB', providerID: 'providerB' })

    // bind 与 prompt 必须一致（不得 bind 旧值 + prompt 新值 或反之）
    expect(p[1].body.model.id).toBe(bind.body.model.model_id)
    expect(p[1].body.model.providerID).toBe(bind.body.model.provider)
  }, 8000)

  it('复用分支（首回合即复用）：bind 与 prompt 携带同一 model', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'providerA:modelA', 'ses_reuse')
    expect(await waitFor(() => binds(captured).length >= 1 && prompts(captured).length >= 1)).toBe(true)

    expect(binds(captured)).toHaveLength(1)
    expect(binds(captured)[0].body.model).toEqual({ provider: 'providerA', model_id: 'modelA' })
    expect(prompts(captured)).toHaveLength(1)
    expect(prompts(captured)[0].body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
    expect(binds(captured)[0].body.model.model_id).toBe(prompts(captured)[0].body.model.id)
    expect(binds(captured)[0].body.model.provider).toBe(prompts(captured)[0].body.model.providerID)
  }, 8000)

  it('modelRef=null（session.model 无 provider:model 形）：新建/复用都不带 model（旧行为不变）', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    await invokeOnce(service, 'nomodel') // 新建
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)
    expect(creates(captured)[0].body).not.toHaveProperty('model')
    expect(prompts(captured)[0].body).not.toHaveProperty('model')

    await invokeOnce(service, 'nomodel', 'ses_created') // 复用
    expect(await waitFor(() => prompts(captured).length >= 2)).toBe(true)
    expect(binds(captured)).toHaveLength(1)
    expect(binds(captured)[0].body).not.toHaveProperty('model')
    expect(prompts(captured)[1].body).not.toHaveProperty('model')
  }, 8000)

  it.fails('RED 反事实：注入旧 sendKernelPrompt（不带 model）→ 「model 必须存在」判据失败', async () => {
    const mod = await loadModule()
    const service = new mod.default({ publishToBus: false }) as any
    const captured: Captured[] = []
    wireService(service, captured)

    // 临时注入「改前」行为：prompt 请求体不带 model（等价于回退前代码路径）。
    service.sendKernelPrompt = async (
      kernelSessionId: string,
      prompt: string,
      _signal: AbortSignal,
      workdir?: string | null,
      agent = 'eureka'
    ): Promise<void> => {
      const payload: any = { prompt: { text: prompt }, agent }
      if (workdir) payload.location = { directory: workdir.replace(/\\/g, '/') }
      await service.requestJson(`/api/session/${kernelSessionId}/prompt`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
    }

    await invokeOnce(service, 'providerA:modelA')
    expect(await waitFor(() => prompts(captured).length >= 1)).toBe(true)
    const prompt = prompts(captured)[0]
    // 修复后期望 prompt 携带 model；旧行为此处为 undefined → 断言抛错 ⇒ it.fails 通过。
    expect(prompt.body.model).toEqual({ id: 'modelA', providerID: 'providerA' })
  }, 8000)
})
