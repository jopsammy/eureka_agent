/**
 * 2026-12-15 · engage 首条提示探针幽灵会话修复（红先证 / 通道 A）。
 *
 * 覆盖：
 * - governance handshake 有界重试/退避（延迟 ready 窗口成功；超时按 TimeoutError 重试；持续失败预算耗尽才 degraded）；
 * - firstPrompt 真实走 create+prompt（内核确定性 session_id + 桥 prompt），成功后 interrupt/DELETE 清理
 *   kernel 会话与本地 mirror（无 ghost / 无 busy）；
 * - create 超时/取消 → 请求前已登记确定性 id，可按 id 清理且重试不泄漏；
 * - 镜像登记迟到竞态 → 二次本地清理覆盖；single-flight 逐调用者取消（joiner 已 abort 立即返回；首调用 abort 不传染）；
 * - 清理失败显式日志（cleanup_failed）但不抛异常、不伪造 accepted。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  createEurekaEngageProbe,
  isEurekaProbeSessionId,
  PROBE_PROMPT_TEXT,
  resetEurekaProbeSessionMarkersForTests
} from '../eurekaEngageProbe'
import { createGovernanceRuntimeProvider } from '../EurekaRuntimeManager'

const json = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' }
  })

const abortErr = (): Error => Object.assign(new Error('aborted'), { name: 'AbortError' })

interface FakeSession {
  state: 'idle' | 'busy' | 'suspended_question' | 'terminal'
  promptText?: string
}

function createFakeBridge() {
  const sessions = new Map<string, FakeSession>()
  // 模拟 kernel mirror 出生登记竞态：create 响应返回前本地镜像先出现一行可见会话
  const localVisible = new Set<string>()
  const calls: string[] = []
  const createBodies: Array<Record<string, unknown>> = []
  const promptBodies: Array<Record<string, unknown>> = []
  const createdIds: string[] = []
  const markedBeforeCreate: boolean[] = []
  let nextId = 0

  const resetSession = (id: string, state: FakeSession['state'] = 'idle'): void => {
    sessions.set(id, { state })
    localVisible.add(id)
    createdIds.push(id)
  }

  const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const url = new URL(String(input))
    const method = (init?.method ?? 'GET').toUpperCase()
    const path = url.pathname
    calls.push(`${method} ${path}`)

    if (method === 'GET' && path === '/api/madoka/state') {
      return json({ data: { enabled: true } })
    }
    // 内核直连确定性 create：POST /session（携带客户端 session_id）
    if (method === 'POST' && path === '/session') {
      const raw = typeof init?.body === 'string' ? init.body : '{}'
      const body = JSON.parse(raw) as Record<string, unknown>
      createBodies.push(body)
      const provided = typeof body.session_id === 'string' && body.session_id ? body.session_id : ''
      const id = provided || `ses_test${String(++nextId).padStart(20, '0')}`
      markedBeforeCreate.push(isEurekaProbeSessionId(id))
      if (!sessions.has(id)) resetSession(id)
      return json({ id, session_id: id, agent: 'eureka' }, 201)
    }
    // 旧桥 create（无确定性 id；仅作兼容回退路径测试）
    if (method === 'POST' && path === '/api/session') {
      const raw = typeof init?.body === 'string' ? init.body : '{}'
      createBodies.push(JSON.parse(raw) as Record<string, unknown>)
      const id = `ses_test${String(++nextId).padStart(20, '0')}`
      resetSession(id)
      return json({ data: { id } })
    }
    const promptMatch = /^\/api\/session\/([^/]+)\/prompt$/.exec(path)
    if (method === 'POST' && promptMatch) {
      const sid = decodeURIComponent(promptMatch[1])
      const raw = typeof init?.body === 'string' ? init.body : '{}'
      const parsed = JSON.parse(raw) as { prompt?: { text?: string } }
      promptBodies.push(parsed as Record<string, unknown>)
      const sess = sessions.get(sid)
      if (!sess) return json({ error: { message: 'not found' } }, 404)
      sess.promptText = parsed.prompt?.text
      // dummy prompt 触发了 EC-7 选择题：会话进入 suspended question 等价忙态
      sess.state = 'suspended_question'
      return json({ data: { id: sid, accepted: true } })
    }
    const interruptMatch = /^\/api\/session\/([^/]+)\/interrupt$/.exec(path)
    if (method === 'POST' && interruptMatch) {
      const sid = decodeURIComponent(interruptMatch[1])
      const sess = sessions.get(sid)
      if (sess) sess.state = 'terminal'
      return json({ data: { session_id: sid, terminal_reason: 'interrupted' } })
    }
    const deleteMatch = /^\/api\/session\/([^/]+)$/.exec(path)
    if (method === 'DELETE' && deleteMatch) {
      const sid = decodeURIComponent(deleteMatch[1])
      const sess = sessions.get(sid)
      if (!sess) return json({ data: { already_absent: true, purged: [] } })
      if (sess.state === 'busy' || sess.state === 'suspended_question') {
        return json({ error: { code: 'EUREKA_PURGE_BUSY', message: 'busy' } }, 409)
      }
      sessions.delete(sid)
      return json({ data: { ok: true, already_absent: false, purged: [sid] } })
    }
    return json({ error: { message: `unexpected route ${method} ${path}` } }, 404)
  })

  return {
    fetchImpl,
    sessions,
    localVisible,
    calls,
    createBodies,
    promptBodies,
    createdIds,
    markedBeforeCreate,
    resetSession,
    busySessions: () =>
      [...sessions.entries()].filter(([, s]) => s.state === 'busy' || s.state === 'suspended_question')
  }
}

function makeHarness(
  options: {
    fake?: ReturnType<typeof createFakeBridge>
    fetchImpl?: typeof fetch
    retry?: { handshake?: Record<string, number>; firstPrompt?: Record<string, number> }
    timeouts?: Record<string, number>
    env?: Record<string, string | undefined>
    cleanupLocalMirror?: (id: string) => Promise<void> | void
    kernelBaseUrl?: string
    localMirrorConfirmDelayMs?: number
  } = {}
) {
  const fake = options.fake ?? createFakeBridge()
  const sleeps: number[] = []
  const logger = {
    info: vi.fn(),
    warn: vi.fn(),
    error: vi.fn(),
    debug: vi.fn()
  }
  const cleanupLocalMirror =
    options.cleanupLocalMirror ??
    ((id: string) => {
      fake.localVisible.delete(id)
    })
  const kernelBaseUrl = options.kernelBaseUrl === undefined ? 'http://127.0.0.1:23336' : options.kernelBaseUrl
  const controller = createEurekaEngageProbe({
    resolveBaseUrl: () => 'http://127.0.0.1:23333',
    resolveKernelBaseUrl: () => kernelBaseUrl,
    fetchImpl: (options.fetchImpl ?? fake.fetchImpl) as never,
    sleep: async (ms: number, signal?: AbortSignal) => {
      if (signal?.aborted) throw abortErr()
      sleeps.push(ms)
    },
    now: () => 1_000,
    env: options.env ?? {},
    logger,
    cleanupLocalMirror,
    localMirrorConfirmDelayMs: options.localMirrorConfirmDelayMs ?? 5,
    retry: {
      handshake: {
        maxAttempts: 3,
        totalBudgetMs: 5_000,
        baseDelayMs: 10,
        maxDelayMs: 50,
        ...(options.retry?.handshake ?? {})
      },
      firstPrompt: {
        maxAttempts: 3,
        totalBudgetMs: 5_000,
        baseDelayMs: 10,
        maxDelayMs: 50,
        ...(options.retry?.firstPrompt ?? {})
      }
    },
    timeouts: {
      handshakeMs: 100,
      createMs: 100,
      promptMs: 100,
      cleanupMs: 3_000,
      interruptMs: 50,
      deleteMs: 50,
      ...(options.timeouts ?? {})
    }
  })
  return { fake, controller, sleeps, logger }
}

function ctx() {
  return {
    operationId: 'op-engage',
    trigger: 'click' as const,
    priority: 'foreground' as const,
    appInstanceId: 'app-1',
    configFingerprint: 'fp-1',
    signal: new AbortController().signal,
    handles: {}
  }
}

const isCreateCall = (call: string): boolean => call === 'POST /session'

describe('engage probe · governance handshake 有界重试', () => {
  beforeEach(() => resetEurekaProbeSessionMarkersForTests())
  afterEach(() => vi.restoreAllMocks())

  it('启动窗口瞬时失败（网络错/503）→ 退避重试后成功（延迟 ready）', async () => {
    let calls = 0
    const fetchImpl = vi.fn(async () => {
      calls += 1
      if (calls === 1) throw new Error('fetch failed')
      if (calls === 2) return json({ error: { message: 'starting' } }, 503)
      return json({ data: { enabled: true } })
    })
    const { controller, sleeps } = makeHarness({ fetchImpl: fetchImpl as never })
    const res = await controller.probeGovernanceHandshake()
    expect(res.ok).toBe(true)
    expect(res.detail).toContain('madoka enabled')
    expect(calls).toBe(3)
    expect(sleeps).toEqual([10, 20])
  })

  it('F1: handshake 请求自身超时按 TimeoutError 重试（不被误判为 aborted）', async () => {
    let calls = 0
    const fetchImpl = vi.fn((_input: string | URL | Request, init?: RequestInit) => {
      calls += 1
      if (calls === 1) {
        return new Promise<Response>((_resolve, reject) => {
          const signal = init?.signal
          if (signal?.aborted) return reject(abortErr())
          signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
        })
      }
      return Promise.resolve(json({ data: { enabled: true } }))
    })
    const { controller } = makeHarness({
      fetchImpl: fetchImpl as never,
      timeouts: { handshakeMs: 20 },
      retry: { handshake: { maxAttempts: 4, totalBudgetMs: 2_000, baseDelayMs: 1, maxDelayMs: 2 } }
    })
    const res = await controller.probeGovernanceHandshake()
    expect(res.ok).toBe(true)
    expect(calls).toBe(2)
    expect(res.detail).toContain('madoka enabled')
  })

  it('madoka 尚未 enabled（启动竞态）→ 重试后 enabled 成功', async () => {
    let calls = 0
    const fetchImpl = vi.fn(async () => {
      calls += 1
      return json({ data: { enabled: calls >= 2 } })
    })
    const { controller, sleeps } = makeHarness({ fetchImpl: fetchImpl as never })
    const res = await controller.probeGovernanceHandshake()
    expect(res.ok).toBe(true)
    expect(calls).toBe(2)
    expect(sleeps).toEqual([10])
  })

  it('持续不可达 → 有界重试耗尽后返回 ok=false（不无限等）', async () => {
    const fetchImpl = vi.fn(async () => {
      throw new Error('connect ECONNREFUSED')
    })
    const { controller, sleeps } = makeHarness({ fetchImpl: fetchImpl as never })
    const res = await controller.probeGovernanceHandshake()
    expect(res.ok).toBe(false)
    expect(res.detail).toContain('connect ECONNREFUSED')
    expect(fetchImpl).toHaveBeenCalledTimes(3)
    expect(sleeps).toEqual([10, 20])
  })

  it('GAP-5: 默认预算有界（handshake <= 6s 仿真时钟，不拖死 engage）', async () => {
    let clock = 0
    const sleeps: number[] = []
    const fetchImpl = vi.fn(async () => {
      throw new Error('down')
    })
    const controller = createEurekaEngageProbe({
      resolveBaseUrl: () => 'http://127.0.0.1:23333',
      resolveKernelBaseUrl: () => 'http://127.0.0.1:23336',
      fetchImpl: fetchImpl as never,
      sleep: async (ms: number) => {
        sleeps.push(ms)
        clock += ms
      },
      now: () => clock,
      env: {},
      logger: { warn: () => {} },
      cleanupLocalMirror: () => {},
      localMirrorConfirmDelayMs: 0
    })
    const res = await controller.probeGovernanceHandshake()
    expect(res.ok).toBe(false)
    expect(fetchImpl.mock.calls.length).toBeLessThanOrEqual(4)
    expect(clock).toBeLessThanOrEqual(6_000)
    expect(sleeps.reduce((sum, ms) => sum + ms, 0)).toBeLessThanOrEqual(6_000)
  })
})

describe('engage probe · firstPrompt 真实链路 + 无幽灵', () => {
  beforeEach(() => resetEurekaProbeSessionMarkersForTests())
  afterEach(() => vi.restoreAllMocks())

  it('真实走 create+prompt，成功后 interrupt/delete 清理 kernel 会话与本地可见镜像（无 busy）', async () => {
    const { fake, controller } = makeHarness()
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(res.detail).toMatch(/prompt HTTP 200/)

    // 真实链路被验证：内核确定性 create + 桥 prompt 均被调用
    expect(fake.calls).toContain('POST /session')
    expect(fake.createdIds).toHaveLength(1)
    const sid = fake.createdIds[0]
    expect(sid).toMatch(/^ses_probe[0-9a-f]{18}$/)
    expect(fake.markedBeforeCreate).toEqual([true])
    expect(fake.calls).toContain(`POST /api/session/${sid}/prompt`)
    expect(fake.promptBodies).toHaveLength(1)
    expect((fake.promptBodies[0] as { prompt?: { text?: string } }).prompt?.text).toBe(PROBE_PROMPT_TEXT)
    const createBody = fake.createBodies[0] as {
      session_id?: string
      agent?: string
      model?: { provider?: string; model_id?: string }
    }
    expect(createBody.session_id).toBe(sid)
    expect(createBody.agent).toBe('eureka')
    expect(createBody.model).toEqual({ provider: 'deepseek', model_id: 'deepseek-flash' })

    // 清理：interrupt → delete → 本地镜像清理；无残留会话 / 无 busy
    expect(fake.calls).toContain(`POST /api/session/${sid}/interrupt`)
    expect(fake.calls).toContain(`DELETE /api/session/${sid}`)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
    expect(isEurekaProbeSessionId(sid)).toBe(true)
  })

  it('自定义环境模型透传为 create body（provider:model）', async () => {
    const { fake, controller } = makeHarness({ env: { EUREKA_KERNEL_DEFAULT_MODEL: 'openai:gpt-4.1' } })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    const body = fake.createBodies[0] as { model?: unknown }
    expect(body.model).toEqual({ provider: 'openai', model_id: 'gpt-4.1' })
  })

  it('F1/F2: create 自身超时 → 按预定 id 清理后重试成功（不泄漏）', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let createCall = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'POST' && path === '/session') {
        createCall += 1
        if (createCall === 1) {
          // 服务端已建会话（含计划 id），但响应丢失直到客户端超时
          const serverPromise = baseFetch(input, init)
          await Promise.resolve()
          void serverPromise
          await new Promise<void>((_resolve, reject) => {
            const signal = init?.signal
            if (signal?.aborted) return reject(abortErr())
            signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
          })
        }
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({
      fake,
      fetchImpl: fetchImpl as never,
      timeouts: { createMs: 20 },
      retry: { firstPrompt: { maxAttempts: 3, totalBudgetMs: 2_000, baseDelayMs: 1, maxDelayMs: 2 } }
    })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(fake.createdIds).toHaveLength(2)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
    expect(fake.calls).toContain(`DELETE /api/session/${fake.createdIds[0]}`)
  })

  it('F2: create 自身超时且后续持续失败 → 仍按预定 id 清理，无泄漏会话', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'POST' && path === '/session') {
        const serverPromise = baseFetch(input, init)
        await Promise.resolve()
        void serverPromise
        await new Promise<void>((_resolve, reject) => {
          const signal = init?.signal
          if (signal?.aborted) return reject(abortErr())
          signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
        })
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({
      fake,
      fetchImpl: fetchImpl as never,
      timeouts: { createMs: 15 },
      retry: { firstPrompt: { maxAttempts: 2, totalBudgetMs: 500, baseDelayMs: 1, maxDelayMs: 2 } }
    })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(false)
    expect(fake.createdIds).toHaveLength(2)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
  })

  it('prompt 持续拒绝 → 重试有界失败，且每次尝试的会话都被清理（无重复幽灵/无 busy）', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const url = String(input)
      if (/\/api\/session\/[^/]+\/prompt$/.test(new URL(url).pathname)) {
        return json({ error: { code: 'EUREKA_BAD_REQUEST', message: 'rejected' } }, 400)
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(false)
    expect(res.detail).toContain('prompt HTTP 400')
    expect(fake.createdIds).toHaveLength(3)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
    // 每次会话都 interrupt + delete，且 delete 先于下一次 create
    const firstCreate = fake.calls.findIndex(isCreateCall)
    const firstDelete = fake.calls.findIndex((c) => c.startsWith('DELETE /api/session/'))
    const createCallIndexes = fake.calls.map((c, i) => ({ c, i })).filter(({ c }) => isCreateCall(c))
    expect(firstDelete).toBeGreaterThan(firstCreate)
    expect(createCallIndexes[1].i).toBeGreaterThan(firstDelete)
  })

  it('首次 prompt 网络失败 → 清理首会话后再重试并成功（无并发/无残留）', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let promptAttempts = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const path = new URL(String(input)).pathname
      if (/\/api\/session\/[^/]+\/prompt$/.test(path)) {
        promptAttempts += 1
        if (promptAttempts === 1) throw new Error('socket hang up')
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(fake.createdIds).toHaveLength(2)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
    const firstDeleteIndex = fake.calls.findIndex((c) => c.startsWith('DELETE /api/session/'))
    const secondCreateIndex = fake.calls.lastIndexOf('POST /session')
    expect(firstDeleteIndex).toBeGreaterThan(-1)
    expect(secondCreateIndex).toBeGreaterThan(firstDeleteIndex)
  })

  it('F1: prompt 自身超时（非外部 abort）→ 视为可重试瞬时失败，清理后重试成功', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let promptAttempts = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const path = new URL(String(input)).pathname
      if (/\/api\/session\/[^/]+\/prompt$/.test(path) && promptAttempts === 0) {
        promptAttempts += 1
        return new Promise<Response>((_resolve, reject) => {
          const signal = init?.signal
          if (signal?.aborted) return reject(abortErr())
          signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
        })
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({
      fake,
      fetchImpl: fetchImpl as never,
      timeouts: { promptMs: 20 },
      retry: { firstPrompt: { maxAttempts: 2, totalBudgetMs: 2_000, baseDelayMs: 1, maxDelayMs: 2 } }
    })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(fake.createdIds).toHaveLength(2)
    expect(fake.sessions.size).toBe(0)
    expect(fake.localVisible.size).toBe(0)
  })

  it('F3: 镜像登记迟到插入（cleanup 首轮未见行）→ 二次确认清理覆盖，最终无可见行', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let cleanupCalls = 0
    let cleanupSawLateRow = false
    let racedId = ''
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'POST' && path === '/session') {
        const res = await baseFetch(input, init)
        const payload = (await res.clone().json()) as { id?: string }
        racedId = payload.id ?? ''
        // 初始 create 的即时光标移除，模拟镜像登记 insert 在 cleanup 首轮之后 25ms 才提交
        if (racedId) {
          fake.localVisible.delete(racedId)
          setTimeout(() => fake.localVisible.add(racedId), 25)
        }
        return res
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({
      fake,
      fetchImpl: fetchImpl as never,
      localMirrorConfirmDelayMs: 80,
      cleanupLocalMirror: async (id: string) => {
        cleanupCalls += 1
        if (fake.localVisible.has(id)) {
          cleanupSawLateRow = true
          fake.localVisible.delete(id)
        }
      }
    })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(cleanupCalls).toBeGreaterThanOrEqual(2)
    expect(cleanupSawLateRow).toBe(true)
    expect(racedId).not.toBe('')
    expect(fake.localVisible.has(racedId)).toBe(false)
    expect(fake.sessions.size).toBe(0)
    expect(isEurekaProbeSessionId(racedId)).toBe(true)
  })

  it('并发调用 single-flight：同一在途探针共享结果，不重复建会话', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      if ((init?.method ?? 'GET').toUpperCase() === 'POST' && new URL(String(input)).pathname === '/session') {
        await new Promise((resolve) => setTimeout(resolve, 5))
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const [a, b] = await Promise.all([controller.probeFirstPrompt(), controller.probeFirstPrompt()])
    expect(a.accepted).toBe(true)
    expect(b.accepted).toBe(true)
    expect(fake.createdIds).toHaveLength(1)
    expect(fake.sessions.size).toBe(0)
    expect(fake.localVisible.size).toBe(0)
  })

  it('F4: joiner 调用前已 abort → 立即返回 aborted，不等待/不触发额外 create', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      if ((init?.method ?? 'GET').toUpperCase() === 'POST' && new URL(String(input)).pathname === '/session') {
        await new Promise((resolve) => setTimeout(resolve, 10))
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const aborted = new AbortController()
    aborted.abort()
    const pA = controller.probeFirstPrompt()
    const pB = controller.probeFirstPrompt({ signal: aborted.signal })
    const b = await pB
    expect(b.accepted).toBe(false)
    expect(b.detail).toContain('aborted')
    const a = await pA
    expect(a.accepted).toBe(true)
    expect(fake.createdIds).toHaveLength(1)
    expect(fake.sessions.size).toBe(0)
  })

  it('F4: 首调用者 abort 不传染 joiner（joiner 继续成功，单会话单次 probe）', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let promptCalls = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'POST' && /\/api\/session\/[^/]+\/prompt$/.test(path)) {
        promptCalls += 1
        await new Promise((resolve) => setTimeout(resolve, 25))
        // 真实网络只响应内部分配的 signal；首调用者的 abort 不应传到共享底层 fetch
        if (init?.signal?.aborted) throw abortErr()
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const acA = new AbortController()
    const acB = new AbortController()
    const pA = controller.probeFirstPrompt({ signal: acA.signal })
    const pB = controller.probeFirstPrompt({ signal: acB.signal })
    setTimeout(() => acA.abort(), 5)
    const [a, b] = await Promise.all([pA, pB])
    expect(a.accepted).toBe(false)
    expect(a.detail).toContain('aborted')
    expect(b.accepted).toBe(true)
    expect(promptCalls).toBe(1)
    expect(fake.createdIds).toHaveLength(1)
    expect(fake.sessions.size).toBe(0)
    expect(fake.localVisible.size).toBe(0)
  })

  it('取消（AbortSignal）中断 prompt → 仍清理已创建会话并返回未受理', async () => {
    const abort = new AbortController()
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const path = new URL(String(input)).pathname
      if (/\/api\/session\/[^/]+\/prompt$/.test(path)) {
        await new Promise<void>((_resolve, reject) => {
          const signal = init?.signal
          if (signal?.aborted) {
            reject(abortErr())
            return
          }
          signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
          setTimeout(() => abort.abort(), 1)
        })
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const res = await controller.probeFirstPrompt({ signal: abort.signal })
    expect(res.accepted).toBe(false)
    expect(res.detail).toContain('aborted')
    expect(fake.createdIds).toHaveLength(1)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
    expect(fake.calls).toContain(`DELETE /api/session/${fake.createdIds[0]}`)
    // 取消后不再发起下一次尝试
    expect(fake.calls.filter(isCreateCall)).toHaveLength(1)
  })

  it('F2: 取消发生在 create 阶段 → 服务端已建会话仍按预定 id 清理（无泄漏/不重试）', async () => {
    const abort = new AbortController()
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'POST' && path === '/session') {
        const serverPromise = baseFetch(input, init)
        await Promise.resolve()
        void serverPromise
        await new Promise<void>((_resolve, reject) => {
          const signal = init?.signal
          if (signal?.aborted) return reject(abortErr())
          signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
          setTimeout(() => abort.abort(), 1)
        })
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({
      fake,
      fetchImpl: fetchImpl as never,
      timeouts: { createMs: 1_000 },
      retry: { firstPrompt: { maxAttempts: 3, totalBudgetMs: 5_000, baseDelayMs: 1, maxDelayMs: 2 } }
    })
    const res = await controller.probeFirstPrompt({ signal: abort.signal })
    expect(res.accepted).toBe(false)
    expect(res.detail).toContain('aborted')
    expect(fake.createdIds).toHaveLength(1)
    expect(fake.sessions.size).toBe(0)
    expect(fake.busySessions()).toEqual([])
    expect(fake.localVisible.size).toBe(0)
    expect(fake.calls).toContain(`DELETE /api/session/${fake.createdIds[0]}`)
  })

  it('清理删除失败 → 显式日志登记（cleanup_failed）、仍执行本地清理、不抛异常且不伪造 accepted=false', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let deleteAttempts = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'DELETE' && /^\/api\/session\/[^/]+$/.test(path)) {
        deleteAttempts += 1
        return json({ error: { message: 'kernel unavailable' } }, 503)
      }
      return baseFetch(input, init)
    })
    const { controller, logger } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(res.detail).toContain('cleanup failed')
    expect(deleteAttempts).toBeGreaterThanOrEqual(1)
    expect(fake.localVisible.size).toBe(0)
    expect(logger.warn).toHaveBeenCalled()
    const cleanupWarn = logger.warn.mock.calls.find(([message]) => /cleanup failed/i.test(String(message)))
    expect(cleanupWarn).toBeDefined()
    expect((cleanupWarn?.[1] as { cleanup_failed?: boolean } | undefined)?.cleanup_failed).toBe(true)
  })

  it('桥 create 回退（内核 base 不可用）→ 兼容路径仍清理已返回 id 的会话', async () => {
    const { fake, controller } = makeHarness({ kernelBaseUrl: '' })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(true)
    expect(fake.calls).toContain('POST /api/session')
    expect(fake.sessions.size).toBe(0)
    expect(fake.localVisible.size).toBe(0)
  })

  it('GAP-5: 默认 firstPrompt 预算有界（仿真时钟 <= 10s 预算 + 清理，持续失败快速收束）', async () => {
    let clock = 0
    const fetchImpl = vi.fn(async () => {
      throw new Error('down')
    })
    const controller = createEurekaEngageProbe({
      resolveBaseUrl: () => 'http://127.0.0.1:23333',
      resolveKernelBaseUrl: () => 'http://127.0.0.1:23336',
      fetchImpl: fetchImpl as never,
      sleep: async (ms: number) => {
        clock += ms
      },
      now: () => clock,
      env: {},
      logger: { warn: () => {} },
      cleanupLocalMirror: () => {},
      localMirrorConfirmDelayMs: 0
    })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(false)
    expect(clock).toBeLessThanOrEqual(10_000)
  })

  it('桥 create 回退超时 → 不盲目重试制造多个不可回收会话（显式 cleanup_failed）', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let createCalls = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const method = (init?.method ?? 'GET').toUpperCase()
      const path = new URL(String(input)).pathname
      if (method === 'POST' && path === '/api/session') {
        createCalls += 1
        const serverPromise = baseFetch(input, init)
        await Promise.resolve()
        void serverPromise
        return new Promise<Response>((_resolve, reject) => {
          const signal = init?.signal
          if (signal?.aborted) return reject(abortErr())
          signal?.addEventListener('abort', () => reject(abortErr()), { once: true })
        })
      }
      return baseFetch(input, init)
    })
    const { controller, logger } = makeHarness({
      fake,
      fetchImpl: fetchImpl as never,
      kernelBaseUrl: '',
      timeouts: { createMs: 15 },
      retry: { firstPrompt: { maxAttempts: 3, totalBudgetMs: 1_000, baseDelayMs: 1, maxDelayMs: 2 } }
    })
    const res = await controller.probeFirstPrompt()
    expect(res.accepted).toBe(false)
    expect(createCalls).toBe(1)
    expect(res.detail).toContain('unreclaimable probe create')
    expect(
      logger.warn.mock.calls.some(([, meta]) => (meta as { cleanup_failed?: boolean })?.cleanup_failed === true)
    ).toBe(true)
  })
})

describe('engage 激活集成 · 延迟 ready 与失败不误建', () => {
  beforeEach(() => resetEurekaProbeSessionMarkersForTests())
  afterEach(() => vi.restoreAllMocks())

  it('延迟 ready：handshake 瞬时失败重试后成功 + firstPrompt 成功 → governance ok 且无 ghost', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    let hsCalls = 0
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      if (new URL(String(input)).pathname === '/api/madoka/state') {
        hsCalls += 1
        if (hsCalls === 1) return json({ error: { message: 'starting' } }, 503)
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const provider = createGovernanceRuntimeProvider({
      handshake: (signal) => controller.probeGovernanceHandshake({ signal }),
      firstPrompt: (signal) => controller.probeFirstPrompt({ signal })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handshake).toBe(true)
    expect(outcome.firstPromptAccepted).toBe(true)
    expect(fake.createdIds).toHaveLength(1)
    expect(fake.sessions.size).toBe(0)
    expect(fake.localVisible.size).toBe(0)
  })

  it('handshake 持续失败 → governance degraded，且不触发 firstPrompt（不误建会话）', async () => {
    const fake = createFakeBridge()
    const baseFetch = fake.fetchImpl
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      if (new URL(String(input)).pathname === '/api/madoka/state') {
        return json({ error: { message: 'down' } }, 503)
      }
      return baseFetch(input, init)
    })
    const { controller } = makeHarness({ fake, fetchImpl: fetchImpl as never })
    const provider = createGovernanceRuntimeProvider({
      handshake: (signal) => controller.probeGovernanceHandshake({ signal }),
      firstPrompt: (signal) => controller.probeFirstPrompt({ signal })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('degraded')
    expect(outcome.errorCode).toBe('governance_handshake_failed')
    expect(fake.calls.filter(isCreateCall)).toHaveLength(0)
    expect(fake.sessions.size).toBe(0)
    expect(fake.localVisible.size).toBe(0)
  })
})
