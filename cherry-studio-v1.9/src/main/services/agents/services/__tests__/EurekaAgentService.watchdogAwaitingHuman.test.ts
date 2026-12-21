// 2026-12-15（GAP-04/08）：watchdog「等待人类回答」语义修复（红先证 → GREEN）。
//
// 变更档：.trae/documents/20261215_模块0_watchdog等待人类语义修复.md
// 判据：
//   1. pending question（/state suspend_kind=question 或既有 question relay 未收尾）+ 无事件
//      ⇒ busyWindows 不增长、无 kernel slow/unobservable、无 root_pacing 误导、不 kill；
//   2. 新事件 / question replied ⇒ 清零 busyWindows 与 unknown 计时，恢复正常 busy 计数；
//   3. pending question 时 root_pacing（如 /state 不可达兜底）文案 = 等待人类回答（未卡死/未终止）；
//   4. 非等待人类的真 slow（busy 零事件达 MAX）⇒ 既有 P3 行为不变（升级 + 继续等，不杀）。
//
// 红先证：对改前源码，用例 1 必红（busyWindows 累计达 MAX → 发 slow/unobservable root_pacing），
// 用例 2 必红（事件/回答后不清零），用例 3 必红（文案写“内核不可观测”）。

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
  EUREKA_INTERRUPT_TIMEOUT_MS: '500',
  EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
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
const isQuestionReply = (url: string) => /\/question\/[^/]+\/(reply|reject)$/.test(url)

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
    await new Promise((r) => setTimeout(r, 10))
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

interface LogCapture {
  warn: Array<{ msg: string; fields?: Record<string, any> }>
  info: Array<{ msg: string; fields?: Record<string, any> }>
  warnSpy: ReturnType<typeof vi.spyOn>
  infoSpy: ReturnType<typeof vi.spyOn>
}

async function captureLogs(): Promise<LogCapture> {
  // resetModules 后须动态 import 当前注册面的 @logger 替身，且 EurekaAgentService 的
  // `withContext` 返回同一实例（同 timing 测试既有做法）。
  const { loggerService } = await import('@logger')
  const capture: LogCapture = { warn: [], info: [], warnSpy: null as never, infoSpy: null as never }
  capture.warnSpy = vi
    .spyOn(loggerService as unknown as { warn: (...a: unknown[]) => void }, 'warn')
    .mockImplementation((...args: unknown[]) => {
      capture.warn.push({ msg: String(args[0]), fields: args[1] as Record<string, any> | undefined })
    })
  capture.infoSpy = vi
    .spyOn(loggerService as unknown as { info: (...a: unknown[]) => void }, 'info')
    .mockImplementation((...args: unknown[]) => {
      capture.info.push({ msg: String(args[0]), fields: args[1] as Record<string, any> | undefined })
    })
  return capture
}

describe('GAP-04/08：pending question + 无事件 ⇒ 不累计 busyWindows / 不误报 slow / 不 kill', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('suspend_kind=question + 无事件持续多窗 ⇒ busyWindows 恒 0、无 root_pacing/slow 日志、pending', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    let interruptFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isInterrupt(url)) {
        interruptFetches += 1
        return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
      }
      if (isState(url)) {
        stateFetches += 1
        return jsonResponse({
          data: {
            session_id: 'ses-gap04-q',
            state: 'running',
            liveness: 'suspended',
            suspend_kind: 'question',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
      }
      if (isStatus(url)) return jsonResponse({ data: [] })
      if (isChildren(url)) return jsonResponse([])
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-gap04-q', 'cherry-gap04-q', chunks)
    try {
      // 器械自检：看门狗对账确实多次发生（≥6 窗，远大于 MAX=3）
      expect(await waitFor(() => stateFetches >= 6, 2500), 'state 对账应 ≥6 次').toBe(true)
      expect(await settleOutcome(turn.promise, 200), '等待人类不得 fail-close').toBe('pending')
      expect(interruptFetches, '不得 abort 核').toBe(0)
      expect(isRootPacingEscalation(chunks), '等待人类不得发 slow/unobservable root_pacing').toBe(false)
      const slowLogs = logs.warn.filter((l) => l.msg.includes('kernel slow/unobservable'))
      expect(slowLogs, '不得出现 slow/unobservable 误报').toEqual([])
      const firedLogs = logs.warn.filter((l) => l.msg.includes('Eureka turn watchdog fired'))
      expect(firedLogs.length, '看门狗窗口确实触发过').toBeGreaterThanOrEqual(6)
      expect(
        firedLogs.every((l) => l.fields?.busyWindows === 0),
        '等待人类期间 busyWindows 不得增长'
      ).toBe(true)
      const awaitingLogs = logs.info.filter((l) => l.msg.includes('awaiting human answer'))
      expect(awaitingLogs.length, '应进入等待人类相位日志').toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('新事件 / question replied ⇒ 清零 busyWindows 并恢复正常 busy 计数', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '4',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    let replyFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isInterrupt(url)) return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
      if (isQuestionReply(url)) {
        replyFetches += 1
        return jsonResponse({ data: { accepted: true } })
      }
      if (isState(url)) {
        stateFetches += 1
        return jsonResponse({
          data: {
            session_id: 'ses-gap04-reset',
            state: 'running',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
      }
      if (isStatus(url)) return jsonResponse({ data: [] })
      if (isChildren(url)) return jsonResponse([])
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-gap04-reset', 'cherry-gap04-reset', chunks)
    try {
      // 先累积到 busyWindows>=1
      expect(
        await waitFor(
          () =>
            logs.warn.some(
              (l) => l.msg.includes('Eureka turn watchdog fired') && (l.fields?.busyWindows ?? 0) >= 1
            ),
          1500
        ),
        '先应累积至少 1 个 busyWindow'
      ).toBe(true)

      // ① 新事件到达 ⇒ 清零（下一次 fired 的 busyWindows 应为 0）
      const beforeEventIdx = logs.warn.length
      sse.push({ type: 'session.next.text.delta', sessionID: 'ses-gap04-reset', data: { delta: 'x' } })
      expect(
        await waitFor(
          () =>
            logs.warn
              .slice(beforeEventIdx)
              .some((l) => l.msg.includes('Eureka turn watchdog fired') && l.fields?.busyWindows === 0),
          1500
        ),
        '新事件后 busyWindows 应清零（下一窗从 0 起算）'
      ).toBe(true)

      // ② question replied（经既有 relay/reply 路径）⇒ 清零并恢复正常 busy 计数
      mod.kernelQuestionRelay.register('call-gap04-r', 'que-gap04-r', 'ses-gap04-reset')
      const beforeReplyIdx = logs.warn.length
      const ok = await mod.resolveKernelQuestionDecision('call-gap04-r', { answers: [['yes']] })
      expect(ok).toBe(true)
      expect(replyFetches).toBe(1)
      expect(mod.kernelQuestionRelay.hasPendingForSession('ses-gap04-reset')).toBe(false)
      expect(
        await waitFor(
          () =>
            logs.warn
              .slice(beforeReplyIdx)
              .some((l) => l.msg.includes('Eureka turn watchdog fired') && l.fields?.busyWindows === 0),
          1500
        ),
        'question replied 后 busyWindows 应清零'
      ).toBe(true)
      expect(isRootPacingEscalation(chunks), 'MAX=4 内不应误升级').toBe(false)
      expect(stateFetches).toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('pending question + /state 不可达 ⇒ root_pacing 文案为等待人类回答（不写内核不可观测）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
      EUREKA_TURN_WATCHDOG_RETRY_BASE_MS: '20'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isInterrupt(url)) return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
      if (isState(url)) {
        stateFetches += 1
        throw new Error('ConnectionAbortedError: connection aborted (probe timeout)')
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    mod.kernelQuestionRelay.register('call-gap04-u', 'que-gap04-u', 'ses-gap04-unreach')
    const turn = subscribe(service, 'ses-gap04-unreach', 'cherry-gap04-unreach', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        '不可达仍应升级 root_pacing（不 kill）'
      ).toBe(true)
      const escalation = chunks.find(
        (c) => c?.type === 'eureka-u6-signal' && c?.signal?.payload?.kind === 'root_pacing'
      )
      const content = String(escalation?.signal?.payload?.content ?? '')
      expect(content, 'pending question 文案应为等待人类回答').toContain('等待人类回答')
      expect(content, '不得写未卡死/未终止语义缺失').toContain('未卡死/未终止')
      expect(content, '不得写内核不可观测').not.toContain('不可观测')
      const slowLogs = logs.warn.filter((l) => l.msg.includes('kernel slow/unobservable'))
      expect(slowLogs, 'pending question 不得记 slow/unobservable').toEqual([])
      const awaitingLogs = logs.warn.filter((l) => l.msg.includes('awaiting human answer'))
      expect(awaitingLogs.length).toBeGreaterThan(0)
      expect(stateFetches).toBeGreaterThanOrEqual(3)
      expect(await settleOutcome(turn.promise, 200), '不得 fail-close').toBe('pending')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('回归：非等待人类的真 slow（busy 零事件达 MAX）⇒ 既有 P3 升级行为不变', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let interruptFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isInterrupt(url)) {
        interruptFetches += 1
        return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
      }
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-gap04-slow',
            state: 'running',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
      }
      if (isStatus(url)) return jsonResponse({ data: [] })
      if (isChildren(url)) return jsonResponse([])
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-gap04-slow', 'cherry-gap04-slow', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        '真 slow 仍必须升级（P3 不变）'
      ).toBe(true)
      const escalation = chunks.find(
        (c) => c?.type === 'eureka-u6-signal' && c?.signal?.payload?.kind === 'root_pacing'
      )
      const content = String(escalation?.signal?.payload?.content ?? '')
      expect(content, '非等待语境应使用中性文案').toContain('内核仍在运行但暂无新事件')
      expect(content, '中性文案不得声称不可观测').not.toContain('不可观测')
      const slowLogs = logs.warn.filter((l) => l.msg.includes('kernel slow/unobservable'))
      expect(slowLogs.length, '非等待 slow 的既有升级日志语义保留').toBeGreaterThan(0)
      expect(await settleOutcome(turn.promise, 200), 'P3：不得 fail-close').toBe('pending')
      expect(interruptFetches, '不得 abort 核').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})
