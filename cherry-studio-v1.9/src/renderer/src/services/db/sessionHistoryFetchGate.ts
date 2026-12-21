/**
 * 会话历史快照取数闸门（2026-12-18，GetHistory 2s 级自激修复）。
 *
 * 变更档：.trae/documents/20261218_模块0_GetHistory自激与OOM重载修复.md
 * 现场证据：test_reports/incident_20261217_oom/raw/app_log_key_excerpts.txt
 *
 * 职责（单一取数口）：
 * - 按 sessionId 单飞（in-flight 共享同一 Promise，不重复 IPC）；
 * - 最小间隔冷却：冷却期内（非 force）返回上次成功快照，不打 IPC；
 * - 无变化指数退避：结果签名与上次相同 ⇒ 区间翻倍直到 maxIntervalMs；
 *   签名变化（新消息/新回合/摘要变化）⇒ 重置回 baseIntervalMs，及时放行；
 * - 失败不缓存为成功：错误原样抛出（调用方可重试），不改写上次快照/冷却状态；
 * - force=true 绕过冷却（权威快照/显式重载语义），但仍共享在途单飞。
 *
 * 语义边界：本模块只做并发/限频，不解析载荷；三值信封、不可用错误等由
 * AgentMessageDataSource.fetchMessagesFresh 处理并原样透传。
 */

export const DEFAULT_SESSION_HISTORY_FETCH_BASE_INTERVAL_MS = 5000
export const DEFAULT_SESSION_HISTORY_FETCH_MAX_INTERVAL_MS = 30000

export interface SessionHistoryFetchGateOptions {
  /** 最小间隔 / 变化后的基础间隔（ms）；默认 5000。 */
  baseIntervalMs?: number
  /** 无变化指数退避上限（ms）；默认 30000。 */
  maxIntervalMs?: number
  /** 可注入时钟（测试）；默认 Date.now。 */
  now?: () => number
}

export interface SessionHistoryFetchGateCallOptions<T> {
  /** true = 绕过冷却强制取新（仍共享在途单飞）。 */
  force?: boolean
  /** 结果摘要签名（用于变化检测/退避重置）；缺省 = 不检测变化（按无变化退避）。 */
  signature?: (result: T) => string
  /** 是否可缓存为冷却快照；缺省 true（空结果也缓存，避免空会话轮询打穿）。 */
  cacheable?: (result: T) => boolean
}

export interface SessionHistoryFetchGateStats {
  /** 实际执行 fetcher 的次数（≈ IPC 次数）。 */
  fetches: number
  /** 冷却期命中上次快照的次数（未打 IPC）。 */
  cacheHits: number
  /** 在途单飞合并的次数（未打 IPC）。 */
  coalesced: number
}

export interface SessionHistoryFetchGateState {
  inFlight: boolean
  hasCached: boolean
  lastFetchAt: number
  nextAllowedAt: number
  intervalMs: number
}

interface GateEntry<T> {
  inflight: Promise<T> | null
  lastResult: T | undefined
  hasCached: boolean
  lastFetchAt: number
  nextAllowedAt: number
  intervalMs: number
  lastSignature: string | null
  stats: SessionHistoryFetchGateStats
}

export class SessionHistoryFetchGate<T> {
  private readonly baseIntervalMs: number
  private readonly maxIntervalMs: number
  private readonly now: () => number
  private readonly entries = new Map<string, GateEntry<T>>()

  constructor(options: SessionHistoryFetchGateOptions = {}) {
    const base = options.baseIntervalMs ?? DEFAULT_SESSION_HISTORY_FETCH_BASE_INTERVAL_MS
    const max = options.maxIntervalMs ?? DEFAULT_SESSION_HISTORY_FETCH_MAX_INTERVAL_MS
    this.baseIntervalMs = Math.max(1, base)
    this.maxIntervalMs = Math.max(this.baseIntervalMs, max)
    this.now = options.now ?? Date.now
  }

  private newEntry(): GateEntry<T> {
    return {
      inflight: null,
      lastResult: undefined,
      hasCached: false,
      lastFetchAt: 0,
      nextAllowedAt: 0,
      intervalMs: this.baseIntervalMs,
      lastSignature: null,
      stats: { fetches: 0, cacheHits: 0, coalesced: 0 }
    }
  }

  private getEntry(sessionId: string): GateEntry<T> {
    let entry = this.entries.get(sessionId)
    if (!entry) {
      entry = this.newEntry()
      this.entries.set(sessionId, entry)
    }
    return entry
  }

  fetch(
    sessionId: string,
    fetcher: () => Promise<T>,
    options: SessionHistoryFetchGateCallOptions<T> = {}
  ): Promise<T> {
    const entry = this.getEntry(sessionId)
    if (entry.inflight) {
      entry.stats.coalesced += 1
      return entry.inflight
    }
    const nowMs = this.now()
    if (!options.force && entry.hasCached && nowMs < entry.nextAllowedAt) {
      entry.stats.cacheHits += 1
      return Promise.resolve(entry.lastResult as T)
    }

    entry.stats.fetches += 1
    // 在微任务中启动 fetcher：确保外层先完成 inflight 赋值（同步抛错也不会把在途项卡死）。
    let started: Promise<T>
    started = Promise.resolve().then(async () => {
      try {
        const result = await fetcher()
        const cacheable = options.cacheable ? options.cacheable(result) : true
        const signature = options.signature ? options.signature(result) : null
        if (cacheable) {
          const changed = entry.lastSignature === null || signature === null || signature !== entry.lastSignature
          if (changed) {
            entry.intervalMs = this.baseIntervalMs
          } else {
            entry.intervalMs = Math.min(
              this.maxIntervalMs,
              Math.max(this.baseIntervalMs, entry.intervalMs * 2)
            )
          }
          entry.lastSignature = signature
          entry.lastResult = result
          entry.hasCached = true
          entry.lastFetchAt = this.now()
          entry.nextAllowedAt = entry.lastFetchAt + entry.intervalMs
        } else {
          entry.hasCached = false
          entry.lastResult = undefined
          entry.lastSignature = signature
          entry.lastFetchAt = this.now()
          entry.nextAllowedAt = 0
          entry.intervalMs = this.baseIntervalMs
        }
        return result
      }
      // 失败：不缓存、不改写上次快照/冷却，原样抛出供调用方重试。
      finally {
        if (entry.inflight === started) entry.inflight = null
      }
    })
    entry.inflight = started
    return started
  }

  peek(sessionId: string): T | undefined {
    const entry = this.entries.get(sessionId)
    return entry?.hasCached ? entry.lastResult : undefined
  }

  getState(sessionId: string): SessionHistoryFetchGateState | undefined {
    const entry = this.entries.get(sessionId)
    if (!entry) return undefined
    return {
      inFlight: entry.inflight !== null,
      hasCached: entry.hasCached,
      lastFetchAt: entry.lastFetchAt,
      nextAllowedAt: entry.nextAllowedAt,
      intervalMs: entry.intervalMs
    }
  }

  getStats(sessionId: string): SessionHistoryFetchGateStats {
    const entry = this.entries.get(sessionId)
    return entry ? { ...entry.stats } : { fetches: 0, cacheHits: 0, coalesced: 0 }
  }

  reset(sessionId?: string): void {
    if (typeof sessionId === 'string') {
      this.entries.delete(sessionId)
    } else {
      this.entries.clear()
    }
  }
}
