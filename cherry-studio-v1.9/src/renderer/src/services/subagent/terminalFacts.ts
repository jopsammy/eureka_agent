/**
 * R7：宿主内已确认终止事实（按 childSessionId 全局单调）。
 *
 * 为什么需要内存全局：reload 后 registry 会从 stale block.status（WRITING）重建；若只看
 * registry，主会话琥珀条/子代理卡会被历史重放复活。终止事实由 record 确认时写入，
 * 且页面生命周期内单调，不允许后续 stale/unknown 覆盖。
 *
 * f27 R8 E4（2026-10-26，变更档 20261026_模块0_R8E4同子会话重激活.md）：
 * 同一 `childSessionId` 可被多次委派（**新 run**）。R7 的 child 级单调会让旧 run 的
 * terminal fact 永久压制新 run（现场：fact.endedAt 15:28:00 / 新 run 块 createdAt 15:28:23
 * 仍显示已终止）。现引入 **run 维度**（GROUP_CONTRACT §1/§2）：
 * - `runStartedAt` = 本 fact 对应 run 的起点（缺失 = legacy 旧数据）；
 * - `isTerminalFactActiveForRun(fact, runStartedAtMs)` = 所有消费面统一的**有效性门**；
 * - `noteRunStartEvidence` = 记录当前 run 起点（live start / 新 run 块证据），并把更早
 *   run 的 fact 标 `supersededAt`（**保留历史，不删除**）。
 */
import { f02CommitMarkApplied } from './f02Probe'

/**
 * 终止事实状态：仅承载**永久终态**事实（cancelled=用户/治理显式终止；failed=真实失败）。
 * anyaforger-full-wiring U1a canonical 边界：
 * - `interrupted(resumable=true)`（可续中断/自动续跑等待）非终态 → 不得写 terminal fact；
 * - `interrupted(resumable=null)` 不可判定 → 不得臆测永久（不得写 cancelled fact）；
 * - 仅 `interrupted(resumable=false)`（用户显式 stop）映射 cancelled 并写 fact。
 * 既有 run 门 / supersede / 幂等单调语义不变。
 */
export type TerminalFactState = 'cancelled' | 'failed'

export interface TerminalFact {
  state: TerminalFactState
  endedAt: string
  reasonCode?: string | null
  note?: string | null
  frameId?: string | null
  actor?: string | null
  scope?: 'node' | 'subtree' | null
  /** 本 fact 对应 run 的起点（可选；缺失 = legacy 旧数据，按 §2 保守处理）。 */
  runStartedAt?: string | null
  /** 预留：稳定 run id（无稳定 id 时用 runStartedAt 比较）。 */
  runId?: string | null
  /** 该 fact 已被更新 run 证据作废（历史保留，不再压制）。 */
  supersededAt?: string | null
  supersededBy?: string | null
}

const facts = new Map<string, TerminalFact>()
/** 历史事实（同 child 多次终止；有界保留，不删除语义）。 */
const factHistory = new Map<string, TerminalFact[]>()
/** 每个 child 已观测到的当前 run 起点（ms）。 */
const currentRunStart = new Map<string, number>()
/** f39 W2：每个 child 已观测到的当前 runId（门优先于 runStartedAt；缺失回退时间门）。 */
const currentRunId = new Map<string, string>()
/**
 * RG-01（2026-12-15）：每个 child 最近一次消费过的 new-run 证据 runId。
 * 同一 runId 的 new-run 证据重复投递（该 run 已写终态 fact 后重放）必须幂等，不得二次 supersede 当前 fact。
 */
const newRunEvidenceIds = new Map<string, string>()
/**
 * RG-06/RG-11（2026-12-15）：已终态 run 身份标记（bounded FIFO 512）——finish/终态帧携带 runId 时登记；
 * 同 runId 的 resumed 重放必须按 replay 忽略，不得复活已终态 run。
 */
const TERMINAL_RUN_IDS_MAX = 512
const terminalRunIds = new Set<string>()
/**
 * ADV-1（2026-12-15）：run-start 证据允许的最大未来时钟偏差容差。
 * 超过此容差的未来 runStart（如 endedAt=2099 的异常 fact 经旧的 `oldEndedMs+1` 推导）视为不可信，
 * 拒绝写入/水合，避免不可信未来时刻把后续真实终态 fact 判为过期（读面长期 running）。
 */
export const MAX_RUN_START_FUTURE_SKEW_MS = 60_000
/**
 * GAP-4（2026-12-15）：resumed 新 run 建立时刻/runId（用于无 runId 乱序旧帧的有界 grace 窗）。
 * 取舍：取 3000ms —— 覆盖 bridge finish/terminal 在途乱序窗（D4 实证 246ms 量级，留 >10x 余量），
 * 同时足够短以免压制合法的新 run 无 runId 终态帧（窗口过后按既有路径正常处理）。
 */
export const RESUMED_RUN_STALE_FRAME_GRACE_MS = 3_000
const resumedRunMarks = new Map<string, { runId: string | null; at: number }>()
const listeners = new Set<() => void>()

const FACT_STORAGE_PREFIX = 'eureka:cluster-terminal-facts:'
const RUN_START_STORAGE_PREFIX = 'eureka:terminal-run-start:'
const HISTORY_MAX = 8

const parseMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

const storageOf = (): Storage[] => {
  if (typeof window === 'undefined') return []
  return [window.localStorage, window.sessionStorage].filter(Boolean) as Storage[]
}

const persistRunStart = (id: string, ms: number): void => {
  try {
    for (const storage of storageOf()) {
      storage.setItem(RUN_START_STORAGE_PREFIX + id, new Date(ms).toISOString())
    }
  } catch {
    /* storage unavailable: in-memory evidence still applies for this renderer */
  }
}

const rememberHistory = (id: string, fact: TerminalFact): void => {
  const list = factHistory.get(id) ?? []
  list.push(fact)
  if (list.length > HISTORY_MAX) list.splice(0, list.length - HISTORY_MAX)
  factHistory.set(id, list)
}

/**
 * 有效性门（GROUP_CONTRACT §2）：该 fact 是否仍应压制该 id 的当前展示/运行态。
 * 返回 false ⇒ fact 视为历史（保留存储但不再压制）。
 *
 * 判据（R8 叶 R 口径修正，2026-10-26 GN-004 BLOCKER-1）：
 * - 已 supersede ⇒ inactive；
 * - **新 run 的判据 = run 起点严格晚于本 fact 的 `endedAt`**（旧 run 已终止之后才开始）——
 *   不是晚于 `fact.runStartedAt`。原因：live start 用 renderer 时钟登记 run 起点，可能比
 *   首个捕获块的 `createdAt` 早数毫秒（`t_live <= t_block`）；若按 `fact.runStartedAt >=
 *   runStartedAt` 比较，同一 run 会被误判为新 run ⇒ 旧/当前 fact 被 supersede + 复活已终止
 *   run（方向性错误）。事实与运行起点都 <= endedAt ⇒ 同 run，继续压制（含毫秒错位）。
 * - 任一时间不可解析 / run 起点未知 ⇒ 保守有效（fail-closed，不把未知洗成运行中）。
 */
export const isTerminalFactActiveForRun = (
  fact: TerminalFact | null | undefined,
  runStartedAtMs: number | null | undefined,
  activeRunId?: string | null
): boolean => {
  if (!fact) return false
  if (fact.supersededAt) return false
  // f39 W2：runId 门优先（同一 run 才生效）；任一侧缺 runId ⇒ 回退 runStartedAt 时间门。
  const currentRunId = typeof activeRunId === 'string' && activeRunId.trim() !== '' ? activeRunId : null
  const factRunId = typeof fact.runId === 'string' && fact.runId.trim() !== '' ? fact.runId : null
  if (currentRunId && factRunId) return currentRunId === factRunId
  const endedMs = parseMs(fact.endedAt)
  const runMs =
    typeof runStartedAtMs === 'number' && Number.isFinite(runStartedAtMs) ? runStartedAtMs : null
  if (endedMs === null) return true // 终止时刻不可解析：fail-closed
  if (runMs === null) return true // run 起点未知：fail-closed
  return runMs <= endedMs
}

/** legacy = 无 run 起点（UI 需标注来源为历史记录）。 */
export const isLegacyTerminalFact = (fact: TerminalFact | null | undefined): boolean =>
  Boolean(fact) && parseMs(fact?.runStartedAt) === null

/**
 * reload 后同步恢复：不能等 React effect（否则首帧仍会被 stale block 点亮）。
 * 先恢复 run 起点证据（新 run 可能已作废旧 fact），再恢复事实。
 */
const hydrateFromSessionStorage = (): void => {
  try {
    const storages = storageOf()
    for (const storage of storages) {
      const keys: string[] = []
      for (let index = 0; index < storage.length; index += 1) {
        const key = storage.key(index)
        if (key && key.startsWith(RUN_START_STORAGE_PREFIX)) keys.push(key)
      }
      for (const key of keys) {
        try {
          const id = key.slice(RUN_START_STORAGE_PREFIX.length)
          const ms = parseMs(storage.getItem(key) ?? null)
          if (!id || ms === null) continue
          // ADV-1：拒绝持久化残留的无界未来 runStart（防跨 reload 时间投毒）。
          if (ms > Date.now() + MAX_RUN_START_FUTURE_SKEW_MS) continue
          const prev = currentRunStart.get(id)
          if (prev === undefined || ms > prev) currentRunStart.set(id, ms)
        } catch {
          /* 单桶损坏跳过（RG-03） */
        }
      }
    }
    // localStorage = 同机 App 重启级；sessionStorage = 旧版本/同标签页兼容。
    for (const storage of storages) {
      const keys: string[] = []
      for (let index = 0; index < storage.length; index += 1) {
        const key = storage.key(index)
        if (key && key.startsWith(FACT_STORAGE_PREFIX)) keys.push(key)
      }
      for (const key of keys) {
        try {
          const parsed = JSON.parse(storage.getItem(key) ?? '{}') as Record<string, Partial<TerminalFact>>
          if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) continue
          for (const [id, value] of Object.entries(parsed)) {
            if (value?.state !== 'cancelled' && value?.state !== 'failed') continue
            if (typeof value.endedAt !== 'string' || !Number.isFinite(Date.parse(value.endedAt))) continue
            const existing = facts.get(id)
            if (existing && parseMs(existing.endedAt) !== null && parseMs(existing.endedAt)! <= Date.parse(value.endedAt)) {
              continue
            }
            facts.set(id, {
              state: value.state,
              endedAt: value.endedAt,
              reasonCode: typeof value.reasonCode === 'string' ? value.reasonCode : null,
              note: typeof value.note === 'string' ? value.note : null,
              frameId: typeof value.frameId === 'string' ? value.frameId : null,
              actor: typeof value.actor === 'string' ? value.actor : null,
              scope: value.scope === 'node' || value.scope === 'subtree' ? value.scope : null,
              runStartedAt: typeof value.runStartedAt === 'string' ? value.runStartedAt : null,
              runId: typeof value.runId === 'string' ? value.runId : null,
              supersededAt: typeof value.supersededAt === 'string' ? value.supersededAt : null,
              supersededBy: typeof value.supersededBy === 'string' ? value.supersededBy : null
            })
          }
        } catch {
          /* 单桶损坏跳过，其它合法桶继续（RG-03） */
          continue
        }
      }
    }
  } catch {
    /* storage unavailable: stay empty, facts still arrive via events */
  }
}

hydrateFromSessionStorage()

const notifyNow = (): void => {
  for (const listener of listeners) {
    try {
      listener()
    } catch {
      /* listener isolation */
    }
  }
}

// F2（R15.5d）：一个终止事件内 `noteRunIdEvidence` → `rememberTerminalFact` 会各发一次
// notify；批原语只抑制通知（写入顺序/单调语义不变），在批结束只通知一次。
let notifyBatchDepth = 0
let notifyBatchDirty = false

const notify = (): void => {
  if (notifyBatchDepth > 0) {
    notifyBatchDirty = true
    return
  }
  notifyNow()
}

/** 把一个终止事件内的多次写（noteRunIdEvidence → rememberTerminalFact）合成一次 notify。 */
export const runFactsBatch = <T>(fn: () => T): T => {
  notifyBatchDepth += 1
  try {
    return fn()
  } finally {
    notifyBatchDepth -= 1
    if (notifyBatchDepth === 0 && notifyBatchDirty) {
      notifyBatchDirty = false
      notifyNow()
    }
  }
}

/**
 * 记录「当前 run 起点」证据（live start / 新 run 块 createdAt / restored 权威 running）。
 * 只在新证据更晚时更新；把**更早 run** 的 fact 标 superseded（历史保留，不删除）。
 */
export const noteRunStartEvidence = (
  id: string,
  runStartedAtMs: number | null | undefined,
  source = 'unknown'
): void => {
  if (!id) return
  const ms =
    typeof runStartedAtMs === 'number' && Number.isFinite(runStartedAtMs) ? runStartedAtMs : null
  if (ms === null) return
  // ADV-1：拒绝无界未来 runStart 证据（不写内存/不落 storage），防其把后续真实终态判为旧 run。
  if (ms > Date.now() + MAX_RUN_START_FUTURE_SKEW_MS) return
  const prev = currentRunStart.get(id)
  if (prev !== undefined && prev >= ms) return
  currentRunStart.set(id, ms)
  persistRunStart(id, ms)
  const existing = facts.get(id)
  if (existing) {
    const endedMs = parseMs(existing.endedAt)
    // 与有效性门同口径（GN-004 WARNING-B）：只有「新 run 起点严格晚于旧 fact 终止时刻」
    // 才把旧 fact 标历史。不得用 fact.runStartedAt < ms——live start 的 renderer 时钟
    // 可比首块 createdAt 早数毫秒，同 run 会被误 supersede。
    const priorRun = endedMs !== null && ms > endedMs
    if (priorRun) {
      // f39 W2：新 run 已开始 ⇒ 旧 runId 不得继续充当当前 run 门。
      currentRunId.delete(id)
      if (!existing.supersededAt) {
        facts.set(id, { ...existing, supersededAt: new Date().toISOString(), supersededBy: source })
      }
    }
  }
  notify()
}

/** 当前已观测到的 run 起点（ms；null = 未知）。 */
export const currentRunStartOf = (id: string | null | undefined): number | null =>
  id ? currentRunStart.get(id) ?? null : null

/**
 * f39 W2：记录「当前 runId」证据（record/event 携带稳定 run id 时调用）。
 * 消费侧优先 `fact.runId === currentRunId`；runId 不可得时回退 `runStartedAt` 时间门。
 */
export const noteRunIdEvidence = (
  id: string,
  runId: string | null | undefined,
  source = 'unknown'
): void => {
  if (!id) return
  const normalized = typeof runId === 'string' && runId.trim() !== '' ? runId : null
  if (!normalized) return
  const sameRunId = currentRunId.get(id) === normalized
  // 非 new-run 的重复 runId 仍早退（保持既有幂等语义）。
  if (sameRunId && source !== 'new-run') return
  if (source === 'new-run') {
    // RG-01（2026-12-15）：同 runId 的 new-run 证据重复投递（该 run 已写终态 fact 后重放）幂等：
    // 已消费过同一 runId 的 new-run 证据 ⇒ 不再 supersede 当前 run 终态 fact。
    if (newRunEvidenceIds.get(id) === normalized) return
    newRunEvidenceIds.set(id, normalized)
  }
  let changed = !sameRunId
  currentRunId.set(id, normalized)
  if (source === 'new-run') {
    // GAP-3：新 run 证据即使 runId 与旧 fact.runId 相同（复用/碰撞）也必须强制 supersede
    // 旧 fact（历史保留，不删除），不得因 currentRunId 同值早退；RG-01 的重复投递已在上方拦截。
    const existing = facts.get(id)
    if (existing && !existing.supersededAt) {
      facts.set(id, { ...existing, supersededAt: new Date().toISOString(), supersededBy: source })
      changed = true
    }
  }
  if (changed) notify()
}

/**
 * RG-07（2026-12-15）：正向 resumed 帧（无 runId）明确表示新 run 开始——强制把既有终态 fact
 * 标为历史（历史保留、不删除），避免 endedAt 在未来（时钟偏差）时出现「块 WRITING 但读面被 fact 压制」。
 * 与 noteRunStartEvidence 的时间门区分：仅 resumed 帧路径调用；不改变 noteRunStartEvidence 语义。
 */
export const supersedeTerminalFactForNewRun = (id: string | null | undefined, source = 'resumed-frame'): void => {
  if (!id) return
  const existing = facts.get(id)
  if (!existing || existing.supersededAt) return
  facts.set(id, { ...existing, supersededAt: new Date().toISOString(), supersededBy: source })
  notify()
}

/** RG-06/RG-11：登记某 child 的某 runId 已进入终态（bounded FIFO 512）。 */
export const markRunIdTerminal = (id: string | null | undefined, runId: string | null | undefined): void => {
  if (!id) return
  const normalized = typeof runId === 'string' && runId.trim() !== '' ? runId : null
  if (!normalized) return
  const key = `${id}\u0000${normalized}`
  if (terminalRunIds.has(key)) return
  terminalRunIds.add(key)
  while (terminalRunIds.size > TERMINAL_RUN_IDS_MAX) {
    const first = terminalRunIds.values().next().value as string | undefined
    if (first === undefined) break
    terminalRunIds.delete(first)
  }
}

/** RG-06/RG-11：该 child 的该 runId 是否已确认终态（resumed 重放须忽略）。 */
export const isRunIdTerminal = (id: string | null | undefined, runId: string | null | undefined): boolean => {
  if (!id) return false
  const normalized = typeof runId === 'string' && runId.trim() !== '' ? runId : null
  if (!normalized) return false
  return terminalRunIds.has(`${id}\u0000${normalized}`)
}

/**
 * GAP-4：登记 resumed 建立的新 run 活跃标记（刷新 grace 窗；同 child 新 resumed 覆盖旧标记）。
 */
export const markResumedRunActive = (
  id: string | null | undefined,
  runId?: string | null,
  atMs: number = Date.now()
): void => {
  if (!id) return
  const normalized = typeof runId === 'string' && runId.trim() !== '' ? runId : null
  const at = typeof atMs === 'number' && Number.isFinite(atMs) ? atMs : Date.now()
  resumedRunMarks.set(id, { runId: normalized, at })
}

/** GAP-4：当前是否处于 resumed 新 run 的有界 grace 窗内（用于拒绝无 runId 的疑似旧帧）。 */
export const isStaleUnidentifiedFrameForChild = (
  id: string | null | undefined,
  now: number = Date.now()
): boolean => {
  if (!id) return false
  const mark = resumedRunMarks.get(id)
  if (!mark) return false
  return now - mark.at <= RESUMED_RUN_STALE_FRAME_GRACE_MS
}

/** GAP-4/GAP-6：resumed 活跃标记时刻（null = 无标记；供 positive 证据新鲜度判定）。 */
export const resumedRunActiveAtOf = (id: string | null | undefined): number | null =>
  id ? resumedRunMarks.get(id)?.at ?? null : null

/** 当前 runId（null = 未知；用于诊断/历史展示）。 */
export const currentRunIdOf = (id: string | null | undefined): string | null =>
  id ? currentRunId.get(id) ?? null : null

/**
 * ADV-2（2026-12-15）：真新 run 边界（非 replay live-start / 权威 running 新 run）轮换 run 身份——
 * 把旧 currentRunId 注销为已终态（旧 runId 的迟到 finish 须被识别为 stale 并忽略），当前 runId 清空，
 * 等待新 run 自己的 runId 证据（或 finish）建立新身份。
 */
export const rotateRunIdentityForNewRun = (id: string | null | undefined): void => {
  if (!id) return
  const prev = currentRunId.get(id)
  if (prev) {
    currentRunId.delete(id)
    markRunIdTerminal(id, prev)
  }
  // 旧 run 的终态 fact 若携带 runId（即使 currentRunId 未登记），也登记为已终态 → 旧 run finish 重放 stale。
  const latestFact = facts.get(id)
  const factRunId = typeof latestFact?.runId === 'string' && latestFact.runId.trim() !== '' ? latestFact.runId : null
  if (factRunId) markRunIdTerminal(id, factRunId)
}

/**
 * 写事实：同 run 只有更早的 endedAt 才能覆盖（单调不可逆）；
 * 新 run 的终止允许替换旧 run 的 fact（旧 fact 进历史）。
 * 旧数据/调用方未给 runStartedAt 时：若已知当前 run 起点且终止时刻不早于它，补录为该起点；
 * 终止时刻早于已知 run 起点 ⇒ 该 fact 属更早 run ⇒ 直接标 superseded（不压制新 run）。
 */
export const rememberTerminalFact = (id: string, fact: TerminalFact): TerminalFact | undefined => {
  if (!id) return undefined
  const endedMs = parseMs(fact.endedAt)
  if (endedMs === null) return undefined
  // ADV-1：已知 run 起点若处于无界未来（时间投毒残留），不得用它把实时真实终态 fact 判为旧 run。
  const rawKnownRun = currentRunStart.get(id)
  const knownRun =
    rawKnownRun !== undefined && rawKnownRun <= Date.now() + MAX_RUN_START_FUTURE_SKEW_MS
      ? rawKnownRun
      : undefined
  const factRunMs = parseMs(fact.runStartedAt)
  const normalized: TerminalFact = {
    state: fact.state,
    endedAt: fact.endedAt,
    reasonCode: fact.reasonCode ?? null,
    note: fact.note ?? null,
    frameId: fact.frameId ?? null,
    actor: fact.actor ?? null,
    scope: fact.scope ?? null,
    runStartedAt: factRunMs !== null ? (fact.runStartedAt as string) : null,
    runId: fact.runId ?? null,
    supersededAt: fact.supersededAt ?? null,
    supersededBy: fact.supersededBy ?? null
  }
  if (normalized.runStartedAt === null && knownRun !== undefined && endedMs >= knownRun) {
    // GROUP_CONTRACT §1 来源 2：终止事件发生时已知的当前 run 起点。
    normalized.runStartedAt = new Date(knownRun).toISOString()
  }
  const normalizedRunMs = parseMs(normalized.runStartedAt)
  // 与有效性门同口径（GN-004 WARNING-B）：fact 属于更早 run 的判据 = 其**终止时刻**
  // 早于当前 run 起点（endedMs < knownRun），而不是 fact.runStartedAt < knownRun
  // （毫秒错位会把同 run 的 fact 立即误标 superseded）。
  const priorRun = endedMs !== null && knownRun !== undefined && endedMs < knownRun
  if (!normalized.supersededAt && priorRun) {
    normalized.supersededAt = new Date().toISOString()
    normalized.supersededBy = 'new-run-evidence'
  }
  const existing = facts.get(id)
  if (existing) {
    const existingRunMs = parseMs(existing.runStartedAt)
    const sameRun = existingRunMs === normalizedRunMs
    // RG-02（2026-12-15）：同 run 已存 fact 不可被后续投递覆盖（无论更晚或乱序更早 endedAt）——
    // 首次确认即单调不可逆（与 F2-MONOTONIC 既有方向一致）。
    if (sameRun && !existing.supersededAt) {
      return existing
    }
    rememberHistory(id, existing)
  }
  facts.set(id, normalized)
  // R17-A3 W11：事实实际写入 store 的只读 mark（instrument 关闭时早退）。
  f02CommitMarkApplied(id)
  notify()
  return normalized
}

export const subscribeTerminalFacts = (listener: () => void): (() => void) => {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

const REASON_TEXT: Record<string, string> = {
  direction_drift: '方向不对',
  human_withdrawal: '计划/情况有变',
  human_note: '其他原因',
  insufficient_evidence: '证据不够（历史记录）'
}

/** stale/authority 回填的 decision 不是上级真实汇报；不得当最终汇报展示。 */
export const isStaleTerminalDecision = (text: string | null | undefined): boolean =>
  typeof text === 'string' && /权威状态戳|状态对账|历史重放|已恢复运行态|已重开委派块|仍在运行/.test(text)

/**
 * R8 叶 R（2026-10-26）：restored/replay 块判定。
 *
 * restored 帧**新建**的块 `createdAt` = 重放建块时刻（不是被重放 run 的起点）；若把它当
 * run 起点证据，历史 restored running 帧就会在终止后把旧 run「复活」（反事实：fact 10:00、
 * reload 建块 11:00 ⇒ 误判新 run）。故此类块不得作新 run 证据。
 *
 * 判据：新块显式 `metadata.eurekaRestored === true`；旧持久化块回退 stale authority
 * decision 文案（`isStaleTerminalDecision`）。两者皆无 ⇒ 正常块（live start / 真实新 run）。
 */
export const isRestoredReplayBlock = (
  block: { decision?: string | null; metadata?: Record<string, unknown> | null } | null | undefined
): boolean => {
  if (!block) return false
  if (block.metadata && block.metadata.eurekaRestored === true) return true
  return isStaleTerminalDecision(block.decision)
}

/**
 * R8 E4 修正（2026-10-26 现场回归）：判定一个 `subagent-start` 是否只是宿主/桥重启后的
 * 旧 child 重发，而不是真正的「新 run」。
 *
 * 不能只看 `restored !== true`：实测重启后 4 个已 cancelled 的旧 child 会以 live start
 * （无 restored 标记）重发，若按新 run 无条件重开，会把旧终止块全部复活。
 *
 * 新 run 证据 = 既有块存在旧 terminal fact ∧ 本次 start.task 与既有块 task 不同
 * （语义层再次委派通常给新任务）；restored=true / 同 task / 无 task 的重发均按 replay。
 * 无既有块（首次出生）或旧块无 terminal fact ⇒ 不是 replay。
 */
/** W2：既有块终态 token 集（succeeded 旧块可能无 terminal fact，仍属 prior terminal 证据）。 */
const isPriorTerminalBlockToken = (status?: string | null): boolean =>
  status === 'done' ||
  status === 'success' ||
  status === 'failed' ||
  status === 'error' ||
  status === 'cancelled' ||
  status === 'unknown'

export const isReplaySubagentStart = (args: {
  restored?: boolean
  eventTask?: string | null
  existing?: { task?: string | null; status?: string | null } | null
  hasPriorTerminal: boolean
}): boolean => {
  if (args.restored === true) return true
  const priorTerminal = args.hasPriorTerminal || isPriorTerminalBlockToken(args.existing?.status)
  if (!args.existing || !priorTerminal) return false
  const eventTask = typeof args.eventTask === 'string' ? args.eventTask.trim() : ''
  const existingTask = typeof args.existing.task === 'string' ? args.existing.task.trim() : ''
  return eventTask === '' || eventTask === existingTask
}

/** 终止后向上级/详情投影的确定性摘要（不覆盖真实汇报；用于清掉 stale authority decision）。 */
export const terminalFactText = (fact: TerminalFact): string => {
  const detail = [fact.reasonCode ? REASON_TEXT[fact.reasonCode] : null, fact.note]
    .filter((part): part is string => typeof part === 'string' && part.trim() !== '')
    .join(' · ')
  if (fact.state === 'cancelled') return detail ? `人类终止 · ${detail}` : '人类终止（无理由）'
  return detail ? `执行失败 · ${detail}` : '执行失败'
}

/**
 * **有效**终止事实（消费面唯一入口；已被新 run 作废的 fact 不返回）。
 * 无 run 起点证据时按 fail-closed 视为有效（不把未知洗成运行中）。
 */
export const terminalFactOf = (id: string | null | undefined): TerminalFact | undefined => {
  if (!id) return undefined
  const fact = facts.get(id)
  if (!fact) return undefined
  return isTerminalFactActiveForRun(fact, currentRunStart.get(id) ?? null, currentRunId.get(id) ?? null)
    ? fact
    : undefined
}

/** 原始/历史最新 fact（诊断与历史展示用；可能已被新 run 作废）。 */
export const latestTerminalFactOf = (id: string | null | undefined): TerminalFact | undefined =>
  id ? facts.get(id) : undefined

/** 同 child 的历史终止事实（有界；最旧在前）。 */
export const terminalFactHistoryOf = (id: string | null | undefined): TerminalFact[] =>
  id ? [...(factHistory.get(id) ?? [])] : []

/** 测试/隔离用。 */
export const clearTerminalFacts = (): void => {
  facts.clear()
  factHistory.clear()
  currentRunStart.clear()
  currentRunId.clear()
  newRunEvidenceIds.clear()
  terminalRunIds.clear()
  resumedRunMarks.clear()
  try {
    for (const storage of storageOf()) {
      const keys: string[] = []
      for (let index = 0; index < storage.length; index += 1) {
        const key = storage.key(index)
        if (
          key &&
          (key.startsWith(RUN_START_STORAGE_PREFIX) || key.startsWith(FACT_STORAGE_PREFIX))
        ) {
          keys.push(key)
        }
      }
      for (const key of keys) storage.removeItem(key)
    }
  } catch {
    /* storage unavailable */
  }
  notify()
}
