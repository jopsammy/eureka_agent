// wave-5（2026-12-10）：turn watchdog 树级活动豁免 + 失败关闭 abort 核（防脑裂）。
//
// 变更档：.trae/documents/20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md
// F34 既定语义（archive anchors f34-subagent-hang-guard/spec.md）：
//   §九 L106 父等待 = 树级活动豁免（不算无活动）；
//   §八 L90 看门狗回合级→会话级（子代理无活动仲裁）；
//   L108 只 abort（不 delete）+ 确认；判据是对「无活动」而非「总时长」。
//
// 红先证三例（rules-MDLT §五）：
//   RED-A：busy 父 + 活跃子，连续 ≥25 窗不得失败关闭（改前会 fail-close）。
//   RED-B��2026-12-12 P3 更新：busy 父 + 无活跃子到 MAX ⇒ **升级人类 + 继续等，不杀**
//          （P3 变更档 20261212_模块0_看护守护slow非dead.md；旧语义「失败关闭+abort」被
//          人指令删除——慢/不可观测 ≠ 死。Guardrail ⑥：缺陷修复的必然连带，非放宽）。
//   RED-C��2026-12-12 P3 更新：tree 等待达兜底上限 ⇒ **升级 + 继续等，不杀活簇**
//          （同上；旧语义「失败关闭+abort」被删除）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn(),
  getKernelSessionMapping: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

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

type Mod = typeof import('../EurekaAgentService')

const BASE_ENV: Record<string, string> = {
  EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:4096',
  EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:8770',
  EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
  EUREKA_GOVERNANCE_HTTP_TIMEOUT_MS: '500',
  EUREKA_INTERRUPT_TIMEOUT_MS: '500'
}

async function loadModule(env: Record<string, string> = {}): Promise<Mod> {
  const merged = { ...BASE_ENV, ...env }
  const saved: Record<string, string | undefined> = {}
  for (const [k, v] of Object.entries(merged)) {
    saved[k] = process.env[k]
    process.env[k] = v
  }
  try {
    vi.resetModules()
    const mod = await import('../EurekaAgentService')
    const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
    resetBeforeFirstPromptHandlers()
    return mod
  } finally {
    for (const [k, v] of Object.entries(saved)) {
      if (v === undefined) delete process.env[k]
      else process.env[k] = v
    }
  }
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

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
    push(event: Record<string, unknown>) {
      controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`))
    }
  }
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

const isState = (url: string) => /\/api\/session\/[^/]+\/state$/.test(url)
const isStatus = (url: string) => /\/api\/session\/status(\?|$)/.test(url)
const isChildren = (url: string) => /\/session\/[^/]+\/children$/.test(url)
const isInterrupt = (url: string) => /\/api\/session\/[^/]+\/interrupt$/.test(url)

type TurnHandle = { promise: Promise<void>; unsubscribe: () => void }
function subscribe(
  service: unknown,
  sid: string,
  cherryId: string,
  chunks: Array<Record<string, any>> = []
): TurnHandle {
  const calls = service as unknown as {
    subscribeTurn: (s: string, ac: AbortController, emit: (c: unknown) => void, session: unknown) => TurnHandle
  }
  return calls.subscribeTurn(sid, new AbortController(), (c) => chunks.push(c as Record<string, any>), makeSession(cherryId))
}

function isRootPacingEscalation(chunks: Array<Record<string, any>>): boolean {
  return chunks.some(
    (c) =>
      c?.type === 'eureka-u6-signal' &&
      c?.signal?.payload?.kind === 'root_pacing' &&
      typeof c?.signal?.payload?.content === 'string'
  )
}

async function waitFor(pred: () => boolean, timeoutMs: number): Promise<boolean> {
  const t0 = Date.now()
  while (Date.now() - t0 < timeoutMs) {
    if (pred()) return true
    await new Promise((r) => setTimeout(r, 15))
  }
  return pred()
}

async function settleOutcome(
  p: Promise<unknown>,
  timeoutMs: number
): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), timeoutMs))
  ])
}

interface Harness {
  stateFetches: number
  statusFetches: number
  childrenFetches: number
  interruptFetches: number
}

/**
 * busy 父 + 可配后代忙碌状态。返回可读取的观测计数（器械自检）。
 */
function installFetch(options: {
  parent: string
  childId: string
  childBusy: boolean
  state?: string
}): Harness {
  const h: Harness = { stateFetches: 0, statusFetches: 0, childrenFetches: 0, interruptFetches: 0 }
  const sse = createControlledSse()
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (url.endsWith('/api/event')) return sse.response
    if (isInterrupt(url)) {
      h.interruptFetches += 1
      return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
    }
    if (isState(url)) {
      h.stateFetches += 1
      return jsonResponse({
        data: {
          session_id: options.parent,
          state: options.state ?? 'running',
          terminal: { status: 'none' },
          terminal_confirmed: false
        }
      })
    }
    if (isStatus(url)) {
      h.statusFetches += 1
      return jsonResponse({ data: options.childBusy ? [options.childId] : [] })
    }
    if (isChildren(url)) {
      h.childrenFetches += 1
      if (url.includes(encodeURIComponent(options.parent))) {
        return jsonResponse([{ id: options.childId }])
      }
      return jsonResponse([])
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return h
}

describe('wave-5 RED-A：busy 父 + 活跃子 = 父等待豁免（不 fail-close）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('连续 ≥25 个 busy 窗口（MAX=3）仍 pending：树级活动不进入失败关闭', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installFetch({ parent: 'ses-w5-a', childId: 'ses-w5-a-child1', childBusy: true })

    const turn = subscribe(service, 'ses-w5-a', 'cherry-w5-a')
    try {
      // 器械自检 + ≥25 窗：看门狗确实多次对账（窗口远大于 MAX=3）
      expect(
        await (async () => {
          const t0 = Date.now()
          while (Date.now() - t0 < 1200) {
            if (h.stateFetches >= 25) return true
            await new Promise((r) => setTimeout(r, 20))
          }
          return h.stateFetches >= 25
        })(),
        `看门狗窗口应 ≥25（实际 ${h.stateFetches}）`
      ).toBe(true)
      // 红→绿关键：树活跃 ⇒ 父等待，不失败关闭
      expect(await settleOutcome(turn.promise, 300), '父等待不得失败关闭').toBe('pending')
      expect(h.childrenFetches, '应进行过树活动只读探测').toBeGreaterThan(0)
      expect(h.interruptFetches, '父等待不应 abort 核').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})

describe('wave-5 RED-B（P3 更新）：busy 父 + 无活跃子到 MAX ⇒ 升级 + 继续等，不杀', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('无活跃后代持续 busy 达 MAX ⇒ 发 root_pacing + pending（不 reject / 不 interrupt）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const h = installFetch({ parent: 'ses-w5-b', childId: 'ses-w5-b-child1', childBusy: false })
    const chunks: Array<Record<string, any>> = []

    const turn = subscribe(service, 'ses-w5-b', 'cherry-w5-b', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        '达 MAX 必须升级人类信号（root_pacing），不得静默杀'
      ).toBe(true)
      expect(await settleOutcome(turn.promise, 250), 'P3：不可再 fail-close 杀活簇').toBe('pending')
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('wave-5 RED-C（P3 更新）：父等待达兜底上限 ⇒ 升级 + 继续等，不杀活簇', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('活跃子长期存在但达 TREE_MAX_WAIT ⇒ 发 root_pacing + pending（不 reject / 不 interrupt）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '999',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '120',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const h = installFetch({ parent: 'ses-w5-c', childId: 'ses-w5-c-child1', childBusy: true })
    const chunks: Array<Record<string, any>> = []

    const turn = subscribe(service, 'ses-w5-c', 'cherry-w5-c', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        '兜底上限到点必须升级（不得静默杀活簇）'
      ).toBe(true)
      expect(await settleOutcome(turn.promise, 250), 'P3：兜底上限也不得 fail-close').toBe('pending')
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})
