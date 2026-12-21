/**
 * 2026-12-15 · Cherry engage 首条提示探针控制器（f43 P5 真实链路保留 + 幽灵会话修复）。
 *
 * 语义契约：
 * - probeGovernanceHandshake：真实 GET /api/madoka/state，有界重试/退避，预算耗尽才失败；
 * - probeFirstPrompt：真实 create + prompt（不伪造 accepted），有界重试/退避；
 *   若内核直连 base 可用，使用内核支持的客户端 session_id 作为可持久识别探针标记
 *   （`ses_probe<hex>`）在请求前登记，create 超时/取消/无响应也能按 id 精确清理；
 *   探针 prompt 经桥真实受理；成功/失败/超时/取消后统一 interrupt + DELETE + 本地 mirror 清理；
 * - single-flight：共享底层探测，每个调用者独立受自身 AbortSignal 约束（joiner 已 abort
 *   立即返回；首调用者 abort 不传染其他 joiner；最后等待者取消才中止底层并收束清理）；
 * - 清理失败显式日志登记（cleanup_failed），不抛未捕获异常，不阻塞/不伪造激活结果。
 */
import { randomUUID } from 'node:crypto'

import { eurekaLocalFetch } from './eurekaLocalFetch'

export const PROBE_PROMPT_TEXT = 'eureka runtime first-prompt handshake'
export const PROBE_SESSION_PREFIX = 'ses_probe'
const PROBE_SESSION_RE = /^ses_probe[a-z0-9]{15,27}$/
const PROBE_LOCAL_MIRROR_CONFIRM_DELAY_MS = 60

const MAX_PROBE_SESSION_MARKERS = 128
const probeSessionIds = new Set<string>()

export function createEurekaProbeSessionId(): string {
  const suffix = randomUUID().replace(/-/g, '').slice(0, 18)
  return `${PROBE_SESSION_PREFIX}${suffix}`
}

export function markEurekaProbeSession(sessionId: string): void {
  if (!sessionId) return
  probeSessionIds.add(sessionId)
  while (probeSessionIds.size > MAX_PROBE_SESSION_MARKERS) {
    const oldest = probeSessionIds.values().next().value
    if (typeof oldest !== 'string') break
    probeSessionIds.delete(oldest)
  }
}

/**
 * 探针会话识别：进程内标记 ∪ 持久前缀格式（`ses_probe<hex>`，重启/冷启动差集仍可识别）。
 * 真实内核会话 id 为 `ses_` + 随机串；此命名仅由探针控制器主动生成，入口守卫不会误伤用户会话。
 */
export function isEurekaProbeSessionId(sessionId: string): boolean {
  return probeSessionIds.has(sessionId) || PROBE_SESSION_RE.test(sessionId)
}

export function resetEurekaProbeSessionMarkersForTests(): void {
  probeSessionIds.clear()
}

type FetchLike = (input: string | URL | Request, init?: RequestInit) => Promise<Response>

export interface EngageProbeLogger {
  info?: (message: string, meta?: unknown) => void
  warn: (message: string, meta?: unknown) => void
  error?: (message: string, meta?: unknown) => void
  debug?: (message: string, meta?: unknown) => void
}

export interface ProbeRetryPolicy {
  maxAttempts: number
  totalBudgetMs: number
  baseDelayMs: number
  maxDelayMs: number
}

export interface EngageProbeTimeouts {
  handshakeMs: number
  createMs: number
  promptMs: number
  cleanupMs: number
  interruptMs: number
  deleteMs: number
}

export interface EngageProbeOptions {
  signal?: AbortSignal
}

export interface EngageProbeDeps {
  resolveBaseUrl: () => string
  /** 内核直连 base（Prokaryon HTTP）：用于携带客户端 session_id 的确定性探针 create。 */
  resolveKernelBaseUrl?: () => string
  fetchImpl?: FetchLike
  sleep?: (ms: number, signal?: AbortSignal) => Promise<void>
  now?: () => number
  env?: Record<string, string | undefined>
  logger?: EngageProbeLogger
  cleanupLocalMirror?: (kernelSessionId: string) => Promise<void> | void
  markProbeSession?: (kernelSessionId: string) => void
  retry?: {
    handshake?: Partial<ProbeRetryPolicy>
    firstPrompt?: Partial<ProbeRetryPolicy>
  }
  timeouts?: Partial<EngageProbeTimeouts>
  localMirrorConfirmDelayMs?: number
}

export interface EurekaEngageProbe {
  probeGovernanceHandshake(options?: EngageProbeOptions): Promise<{ ok: boolean; detail?: string }>
  probeFirstPrompt(options?: EngageProbeOptions): Promise<{ accepted: boolean; detail?: string }>
}

const DEFAULT_HANDSHAKE_RETRY: ProbeRetryPolicy = {
  maxAttempts: 4,
  totalBudgetMs: 6_000,
  baseDelayMs: 250,
  maxDelayMs: 1_000
}

const DEFAULT_FIRST_PROMPT_RETRY: ProbeRetryPolicy = {
  maxAttempts: 3,
  totalBudgetMs: 10_000,
  baseDelayMs: 400,
  maxDelayMs: 1_600
}

const DEFAULT_TIMEOUTS: EngageProbeTimeouts = {
  handshakeMs: 2_000,
  createMs: 3_500,
  promptMs: 5_000,
  cleanupMs: 2_000,
  interruptMs: 1_000,
  deleteMs: 1_000
}

const CLEANUP_DELETE_RETRY_DELAYS_MS = [0, 150, 300, 650]

const noopLogger: EngageProbeLogger = { warn: () => {} }

function errMsg(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function abortError(): Error {
  const error = new Error('aborted')
  error.name = 'AbortError'
  return error
}

function timeoutError(timeoutMs: number): Error {
  const error = new Error(`timeout after ${Math.max(1, Math.round(timeoutMs))}ms`)
  error.name = 'TimeoutError'
  return error
}

function defaultSleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(abortError())
      return
    }
    const timer = setTimeout(() => {
      cleanup()
      resolve()
    }, ms)
    const onAbort = (): void => {
      clearTimeout(timer)
      cleanup()
      reject(abortError())
    }
    const cleanup = (): void => {
      signal?.removeEventListener('abort', onAbort)
    }
    signal?.addEventListener('abort', onAbort, { once: true })
  })
}

function resolvePolicy(base: ProbeRetryPolicy, override?: Partial<ProbeRetryPolicy>): ProbeRetryPolicy {
  const merged = { ...base, ...(override ?? {}) }
  return {
    maxAttempts: Math.max(1, Math.floor(Number(merged.maxAttempts) || 1)),
    totalBudgetMs: Math.max(1, Number(merged.totalBudgetMs) || base.totalBudgetMs),
    baseDelayMs: Math.max(0, Number(merged.baseDelayMs) || 0),
    maxDelayMs: Math.max(0, Number(merged.maxDelayMs) || 0)
  }
}

function resolveTimeouts(override?: Partial<EngageProbeTimeouts>): EngageProbeTimeouts {
  const merged = { ...DEFAULT_TIMEOUTS, ...(override ?? {}) }
  const out = {} as EngageProbeTimeouts
  for (const key of Object.keys(DEFAULT_TIMEOUTS) as Array<keyof EngageProbeTimeouts>) {
    const value = Number(merged[key])
    out[key] = Number.isFinite(value) && value > 0 ? value : DEFAULT_TIMEOUTS[key]
  }
  return out
}

function backoffDelay(policy: ProbeRetryPolicy, attempt: number): number {
  const delay = policy.baseDelayMs * 2 ** Math.max(0, attempt - 1)
  return Math.max(0, Math.min(policy.maxDelayMs || delay, delay))
}

function resolveModel(env: Record<string, string | undefined>): { provider: string; modelId: string } {
  const modelEnv = String(env.EUREKA_KERNEL_DEFAULT_MODEL ?? '')
  const sep = modelEnv.includes(':') ? ':' : modelEnv.includes('/') ? '/' : ''
  const [envProvider, envModel] = sep ? modelEnv.split(sep, 2) : ['', '']
  const provider = (envProvider || 'deepseek').trim()
  const modelId = (envModel || 'deepseek-flash').trim()
  return { provider, modelId }
}

/**
 * 单次 HTTP 超时封装：
 * - 外部 signal abort → 抛 AbortError（调用者取消）；
 * - 自身 timer 到期 → 抛 TimeoutError（可重试的瞬时失败，绝不复用 AbortError）；
 * - 即使 fetch 替身不响应 abort，timer 直接 reject race，避免无限挂起。
 */
async function fetchWithTimeout(
  fetchImpl: FetchLike,
  url: string,
  init: RequestInit,
  timeoutMs: number,
  outerSignal?: AbortSignal
): Promise<Response> {
  if (outerSignal?.aborted) throw abortError()
  const controller = new AbortController()
  let timedOut = false
  let rejectRace: ((error: Error) => void) | null = null
  const raceGuard = new Promise<never>((_resolve, reject) => {
    rejectRace = reject
  })
  raceGuard.catch(() => {})
  const timerMs = Math.max(1, timeoutMs)
  const onAbort = (): void => {
    controller.abort()
    rejectRace?.(abortError())
  }
  outerSignal?.addEventListener('abort', onAbort, { once: true })
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
    rejectRace?.(timeoutError(timerMs))
  }, timerMs)
  try {
    return await Promise.race([fetchImpl(url, { ...init, signal: controller.signal }), raceGuard])
  } catch (error) {
    if (outerSignal?.aborted) throw abortError()
    if (timedOut) throw timeoutError(timerMs)
    throw error
  } finally {
    clearTimeout(timer)
    outerSignal?.removeEventListener('abort', onAbort)
  }
}

interface SharedWaiter<T> {
  finish: (result: T) => void
}

interface SharedState<T> {
  controller: AbortController
  waiters: Set<SharedWaiter<T>>
  abortedResolvers: Array<() => void>
  promise: Promise<void>
  settled: boolean
  result?: T
}

interface SharedRunner<T> {
  run(callerSignal?: AbortSignal): Promise<T>
}

/** 共享底层探测 + 逐调用者取消（single-flight 且不发生跨调用者 signal 串扰）。 */
function createSharedRunner<T>(execute: (signal: AbortSignal) => Promise<T>, abortedResult: T): SharedRunner<T> {
  let current: SharedState<T> | null = null

  async function waitSettledWithoutResult(state: SharedState<T>, callerSignal?: AbortSignal): Promise<boolean> {
    if (state.settled) return true
    if (!callerSignal) {
      await state.promise.catch(() => undefined)
      return true
    }
    if (callerSignal.aborted) return false
    return await new Promise<boolean>((resolve) => {
      let done = false
      const finish = (value: boolean): void => {
        if (done) return
        done = true
        callerSignal.removeEventListener('abort', onAbort)
        resolve(value)
      }
      const onAbort = (): void => finish(false)
      callerSignal.addEventListener('abort', onAbort, { once: true })
      state.promise.then(
        () => finish(!callerSignal.aborted),
        () => finish(!callerSignal.aborted)
      )
    })
  }

  async function run(callerSignal?: AbortSignal): Promise<T> {
    if (callerSignal?.aborted) return abortedResult

    let state = current
    if (state && !state.settled && state.controller.signal.aborted) {
      // 上一轮已由最后一个等待者取消，正在收束清理：先等它结束再开新探测（避免并发重复 create）
      const ok = await waitSettledWithoutResult(state, callerSignal)
      if (!ok) return abortedResult
      state = current
    }
    if (!state) {
      const controller = new AbortController()
      const waiters = new Set<SharedWaiter<T>>()
      const abortedResolvers: Array<() => void> = []
      const nextState: SharedState<T> = {
        controller,
        waiters,
        abortedResolvers,
        promise: Promise.resolve(),
        settled: false
      }
      nextState.promise = Promise.resolve()
        .then(() => execute(controller.signal))
        .catch(() => abortedResult)
        .then((result) => {
          nextState.settled = true
          nextState.result = result
          const active = [...waiters]
          waiters.clear()
          for (const waiter of active) waiter.finish(result)
          const aborted = abortedResolvers.splice(0)
          for (const finish of aborted) finish()
          if (current === nextState) current = null
        })
      current = nextState
      state = nextState
    }

    const joined = state
    if (joined.settled) return joined.result as T

    return await new Promise<T>((resolve) => {
      let settled = false
      let waiter: SharedWaiter<T>
      const onAbort = (): void => {
        if (settled) return
        joined.waiters.delete(waiter)
        if (joined.waiters.size > 0) {
          // 还有其他活跃等待者：本调用者立即 aborted 返回，共享探测继续服务其他 joiner
          waiter.finish(abortedResult)
          return
        }
        // 最后活跃等待者取消：中止底层探测，但等其清理收束后再返回（保证不残留幽灵）
        joined.abortedResolvers.push(() => waiter.finish(abortedResult))
        if (!joined.controller.signal.aborted) joined.controller.abort()
      }
      waiter = {
        finish: (result: T) => {
          if (settled) return
          settled = true
          callerSignal?.removeEventListener('abort', onAbort)
          resolve(result)
        }
      }
      joined.waiters.add(waiter)
      callerSignal?.addEventListener('abort', onAbort, { once: true })
      if (joined.settled) {
        joined.waiters.delete(waiter)
        waiter.finish(joined.result as T)
      }
    })
  }

  return { run }
}

export function createEurekaEngageProbe(deps: EngageProbeDeps): EurekaEngageProbe {
  const fetchImpl: FetchLike = deps.fetchImpl ?? (eurekaLocalFetch as unknown as FetchLike)
  const sleep = deps.sleep ?? defaultSleep
  const now = deps.now ?? (() => Date.now())
  const env = deps.env ?? process.env
  const logger = deps.logger ?? noopLogger
  const markProbeSession = deps.markProbeSession ?? markEurekaProbeSession
  const handshakeRetry = resolvePolicy(DEFAULT_HANDSHAKE_RETRY, deps.retry?.handshake)
  const firstPromptRetry = resolvePolicy(DEFAULT_FIRST_PROMPT_RETRY, deps.retry?.firstPrompt)
  const timeouts = resolveTimeouts(deps.timeouts)
  const confirmDelayMs =
    typeof deps.localMirrorConfirmDelayMs === 'number' && deps.localMirrorConfirmDelayMs >= 0
      ? deps.localMirrorConfirmDelayMs
      : PROBE_LOCAL_MIRROR_CONFIRM_DELAY_MS
  const handshakeRunner = createSharedRunner<{ ok: boolean; detail?: string }>((signal) => runHandshake(signal), {
    ok: false,
    detail: 'madoka state probe aborted'
  })
  const firstPromptRunner = createSharedRunner<{ accepted: boolean; detail?: string }>(
    (signal) => runFirstPrompt(signal),
    { accepted: false, detail: 'first prompt probe aborted' }
  )

  async function runHandshake(signal: AbortSignal): Promise<{ ok: boolean; detail?: string }> {
    const base = deps.resolveBaseUrl()
    if (!base) return { ok: false, detail: 'bridge base unresolved (cannot read madoka state)' }
    const startedAt = now()
    let lastDetail = ''

    for (let attempt = 1; attempt <= handshakeRetry.maxAttempts; attempt++) {
      if (signal.aborted) return { ok: false, detail: 'madoka state probe aborted' }
      const remaining = handshakeRetry.totalBudgetMs - (now() - startedAt)
      if (remaining <= 0) break

      let outcome: { ok: boolean; detail: string }
      try {
        const res = await fetchWithTimeout(
          fetchImpl,
          `${base}/api/madoka/state`,
          {},
          Math.min(timeouts.handshakeMs, remaining),
          signal
        )
        if (!res.ok) {
          outcome = { ok: false, detail: `madoka state HTTP ${res.status}` }
        } else {
          const payload = (await res.json().catch(() => ({}))) as { data?: { enabled?: unknown } }
          const enabled = payload?.data?.enabled === true
          outcome = {
            ok: enabled,
            detail: enabled ? 'madoka enabled (governance active)' : 'madoka not enabled (chatbox)'
          }
        }
      } catch (error) {
        if (signal.aborted) return { ok: false, detail: 'madoka state probe aborted' }
        outcome = { ok: false, detail: `madoka state fetch error: ${errMsg(error)}` }
      }

      if (outcome.ok) return { ok: true, detail: outcome.detail }
      lastDetail = outcome.detail
      if (attempt >= handshakeRetry.maxAttempts) break

      const remainingAfter = handshakeRetry.totalBudgetMs - (now() - startedAt)
      const delay = backoffDelay(handshakeRetry, attempt)
      if (remainingAfter <= 0 || delay > remainingAfter) break
      if (delay > 0) {
        try {
          await sleep(delay, signal)
        } catch {
          if (signal.aborted) return { ok: false, detail: 'madoka state probe aborted' }
          break
        }
      }
    }

    return { ok: false, detail: lastDetail || 'madoka state probe budget exhausted' }
  }

  async function cleanupLocalMirrorRow(sessionId: string): Promise<boolean> {
    if (!deps.cleanupLocalMirror) return true
    try {
      await deps.cleanupLocalMirror(sessionId)
      return true
    } catch (error) {
      logger.warn('Eureka first-prompt probe local mirror cleanup failed', {
        sessionId,
        cleanup_failed: true,
        error: errMsg(error)
      })
      return false
    }
  }

  async function cleanupProbeSession(
    base: string,
    sessionId: string,
    headers: Record<string, string>
  ): Promise<{ ok: boolean; detail?: string }> {
    const cleanupStartedAt = now()
    const encodedId = encodeURIComponent(sessionId)
    let kernelDeleted = false
    let lastErr = ''

    // 1) interrupt：让 busy/suspended-question 会话尽快进入 terminal，供 purge 通过 busy 预检。
    //    清理阶段不复用调用方已取消 signal（取消也必须完成清理）。
    try {
      await fetchWithTimeout(
        fetchImpl,
        `${base}/api/session/${encodedId}/interrupt`,
        { method: 'POST', headers, body: JSON.stringify({}) },
        timeouts.interruptMs
      )
    } catch (error) {
      lastErr = `interrupt error: ${errMsg(error)}`
    }

    // 2) delete：有界重试拦截 409（busy/worker 回收窗口）与瞬态 5xx/网络错误。
    for (let attempt = 0; attempt < CLEANUP_DELETE_RETRY_DELAYS_MS.length; attempt++) {
      const remaining = timeouts.cleanupMs - (now() - cleanupStartedAt)
      if (attempt > 0 && remaining <= 0) break
      const delay = CLEANUP_DELETE_RETRY_DELAYS_MS[attempt]
      if (delay > 0) {
        if (remaining < delay) break
        try {
          await sleep(delay)
        } catch {
          break
        }
      }
      try {
        const res = await fetchWithTimeout(
          fetchImpl,
          `${base}/api/session/${encodedId}`,
          { method: 'DELETE' },
          Math.min(timeouts.deleteMs, Math.max(1, timeouts.cleanupMs - (now() - cleanupStartedAt)))
        )
        if (res.ok || res.status === 404) {
          kernelDeleted = true
          break
        }
        lastErr = `delete session HTTP ${res.status}`
        if (res.status === 409) {
          try {
            await fetchWithTimeout(
              fetchImpl,
              `${base}/api/session/${encodedId}/interrupt`,
              { method: 'POST', headers, body: JSON.stringify({}) },
              timeouts.interruptMs
            )
          } catch {
            /* best-effort：下一轮 delete 仍可能成功 */
          }
          continue
        }
        if (res.status >= 400 && res.status < 500 && res.status !== 429) break
      } catch (error) {
        lastErr = `delete session error: ${errMsg(error)}`
      }
    }

    // 3) 本地 mirror 行清理（有界二次确认：覆盖 insert 与 cleanup 交叠的迟到提交）。
    let localOk = await cleanupLocalMirrorRow(sessionId)
    if (deps.cleanupLocalMirror) {
      if (confirmDelayMs > 0) {
        await new Promise((resolve) => setTimeout(resolve, confirmDelayMs))
      }
      const secondOk = await cleanupLocalMirrorRow(sessionId)
      localOk = localOk && secondOk
    }

    if (!kernelDeleted) {
      logger.warn('Eureka first-prompt probe cleanup failed', {
        sessionId,
        kernelDeleted,
        cleanup_failed: true,
        detail: lastErr || 'kernel session cleanup failed'
      })
      return { ok: false, detail: lastErr || 'kernel session cleanup failed' }
    }
    if (!localOk) {
      logger.warn('Eureka first-prompt probe cleanup failed', {
        sessionId,
        kernelDeleted,
        cleanup_failed: true,
        detail: lastErr || 'local mirror cleanup failed'
      })
      return { ok: false, detail: lastErr || 'local mirror cleanup failed' }
    }
    logger.info?.('Eureka first-prompt probe session cleaned', { sessionId })
    return { ok: true }
  }

  async function runFirstPrompt(signal: AbortSignal): Promise<{ accepted: boolean; detail?: string }> {
    const base = deps.resolveBaseUrl()
    if (!base) return { accepted: false, detail: 'bridge base unresolved (cannot send first prompt)' }
    const kernelBaseRaw = deps.resolveKernelBaseUrl?.()
    const kernelBase = typeof kernelBaseRaw === 'string' ? kernelBaseRaw.replace(/\/+$/, '') : ''
    const deterministicKernelCreate = Boolean(kernelBase)
    const headers = { 'Content-Type': 'application/json' }
    const { provider, modelId } = resolveModel(env)
    const startedAt = now()
    let lastDetail = ''

    if (!deterministicKernelCreate) {
      logger.warn('Eureka first-prompt probe kernel base unresolved; using bridge create without deterministic id', {
        detail: 'create timeout/abort cannot be reclaimed by id'
      })
    }

    for (let attempt = 1; attempt <= firstPromptRetry.maxAttempts; attempt++) {
      if (signal.aborted) return { accepted: false, detail: 'first prompt probe aborted' }
      const remaining = firstPromptRetry.totalBudgetMs - (now() - startedAt)
      if (remaining <= 0) break

      const attemptSessionIds = new Set<string>()
      let plannedProbeId = ''
      let promptSessionId = ''
      let attemptDetail = ''
      let attemptAccepted = false
      let createUnconfirmed = false

      if (deterministicKernelCreate) {
        plannedProbeId = createEurekaProbeSessionId()
        // 请求前登记（+持久前缀）：事件早于 create 响应也能被 mirror 守卫拦住
        markProbeSession(plannedProbeId)
        attemptSessionIds.add(plannedProbeId)
      }

      try {
        if (deterministicKernelCreate) {
          const createBody = JSON.stringify({
            session_id: plannedProbeId,
            agent: 'eureka',
            model: { provider, model_id: modelId }
          })
          const created = await fetchWithTimeout(
            fetchImpl,
            `${kernelBase}/session`,
            { method: 'POST', headers, body: createBody },
            Math.min(timeouts.createMs, remaining),
            signal
          )
          if (!created.ok) {
            attemptDetail = `create session HTTP ${created.status}`
          } else {
            const payload = (await created.json().catch(() => ({}))) as {
              data?: { id?: unknown; sessionID?: unknown; session_id?: unknown }
              id?: unknown
              sessionID?: unknown
              session_id?: unknown
            }
            const rawId =
              payload?.data?.id ??
              payload?.data?.sessionID ??
              payload?.data?.session_id ??
              payload?.id ??
              payload?.sessionID ??
              payload?.session_id
            const sessionId = typeof rawId === 'string' && rawId ? rawId : plannedProbeId
            if (sessionId !== plannedProbeId) {
              markProbeSession(sessionId)
              attemptSessionIds.add(sessionId)
            } else {
              markProbeSession(sessionId)
            }
            promptSessionId = sessionId
          }
        } else {
          const createBody = JSON.stringify({ agent: 'eureka', model: { provider, model_id: modelId } })
          const created = await fetchWithTimeout(
            fetchImpl,
            `${base}/api/session`,
            { method: 'POST', headers, body: createBody },
            Math.min(timeouts.createMs, remaining),
            signal
          )
          if (!created.ok) {
            attemptDetail = `create session HTTP ${created.status}`
          } else {
            const payload = (await created.json().catch(() => ({}))) as {
              data?: { id?: unknown; sessionID?: unknown }
              id?: unknown
              sessionID?: unknown
            }
            const rawId = payload?.data?.id ?? payload?.data?.sessionID ?? payload?.id ?? payload?.sessionID
            const sessionId = typeof rawId === 'string' && rawId ? rawId : ''
            if (!sessionId) {
              attemptDetail = 'create session returned no id'
            } else {
              markProbeSession(sessionId)
              attemptSessionIds.add(sessionId)
              promptSessionId = sessionId
            }
          }
        }
      } catch (error) {
        createUnconfirmed = true
        if (signal.aborted) {
          attemptDetail = 'first prompt probe aborted'
        } else {
          attemptDetail = `first prompt error: ${errMsg(error)}`
        }
      }

      if (promptSessionId && !signal.aborted) {
        const promptRemaining = firstPromptRetry.totalBudgetMs - (now() - startedAt)
        try {
          const sent = await fetchWithTimeout(
            fetchImpl,
            `${base}/api/session/${encodeURIComponent(promptSessionId)}/prompt`,
            {
              method: 'POST',
              headers,
              body: JSON.stringify({ prompt: { text: PROBE_PROMPT_TEXT } })
            },
            Math.min(timeouts.promptMs, Math.max(1, promptRemaining)),
            signal
          )
          attemptAccepted = sent.ok
          attemptDetail = `session ${promptSessionId} prompt HTTP ${sent.status}`
        } catch (error) {
          if (signal.aborted) {
            attemptDetail = 'first prompt probe aborted'
          } else {
            attemptDetail = `first prompt error: ${errMsg(error)}`
          }
        }
      }

      // 清理本轮所有已知/预定探针 id（含 create 超时/取消无响应的确定性 id）
      for (const sessionId of attemptSessionIds) {
        try {
          const cleanup = await cleanupProbeSession(base, sessionId, headers)
          if (!cleanup.ok) {
            attemptDetail = attemptDetail
              ? `${attemptDetail} (cleanup failed: ${cleanup.detail ?? 'unknown'})`
              : `cleanup failed: ${cleanup.detail ?? 'unknown'}`
          }
        } catch (error) {
          const detail = errMsg(error)
          attemptDetail = attemptDetail ? `${attemptDetail} (cleanup failed: ${detail})` : `cleanup failed: ${detail}`
          logger.warn('Eureka first-prompt probe cleanup threw', {
            sessionId,
            cleanup_failed: true,
            error: detail
          })
        }
      }

      if (!deterministicKernelCreate && createUnconfirmed && !promptSessionId) {
        // 旧桥 create 无法携带客户端 id：不盲目重试制造多个不可回收会话，显式登记残余。
        logger.warn('Eureka first-prompt probe create timed out/aborted without session id', {
          cleanup_failed: true,
          detail: attemptDetail || 'unknown'
        })
        return {
          accepted: false,
          detail: attemptDetail ? `${attemptDetail} (unreclaimable probe create)` : 'unreclaimable probe create'
        }
      }

      if (attemptAccepted) return { accepted: true, detail: attemptDetail }
      if (signal.aborted) return { accepted: false, detail: attemptDetail || 'first prompt probe aborted' }

      lastDetail = attemptDetail || 'first prompt failed'
      if (attempt >= firstPromptRetry.maxAttempts) break

      const remainingAfter = firstPromptRetry.totalBudgetMs - (now() - startedAt)
      const delay = backoffDelay(firstPromptRetry, attempt)
      if (remainingAfter <= 0 || delay > remainingAfter) break
      if (delay > 0) {
        try {
          await sleep(delay, signal)
        } catch {
          if (signal.aborted) {
            return { accepted: false, detail: 'first prompt probe aborted' }
          }
          break
        }
      }
    }

    return { accepted: false, detail: lastDetail || 'first prompt probe budget exhausted' }
  }

  return {
    probeGovernanceHandshake(options = {}) {
      return handshakeRunner.run(options.signal)
    },
    probeFirstPrompt(options = {}) {
      return firstPromptRunner.run(options.signal)
    }
  }
}
