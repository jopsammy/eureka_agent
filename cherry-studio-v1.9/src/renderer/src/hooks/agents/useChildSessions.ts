import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import type { ChildSessionEntity } from '@renderer/types'
import { useCallback, useEffect, useRef, useState } from 'react'

import { useAgentClient } from './useAgentClient'

/**
 * F5（2026-09-05）：委派区数据源——从 sessions 表（parent_session_id 子会话）读取
 * 治理子会话，替代原 useDelegatedSubagentBlocks 的「消息流 SUBAGENT block」数据源。
 *
 * F19 R4b（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md）：数据源由
 * 「直接子」扩为**按 parent 链全量子树**（e8nest 实证：两口径都只收 depth-1 ⇒ 孙辈
 * 结构性缺席；`buildLayeredDelegation`/`data-delegation-depth` 机制在位但无 depth≥2 输入）。
 * 实现 = 有界 BFS（visited 去重、调用数上限、逐节点 fail-soft 不阻塞已得层）；
 * 返回序 = BFS（父先于孙）。F5 订阅语义（SUBAGENT_MANIFESTED 触发 reload）与返回值契约不变。
 *
 * R3-3（2026-10-24，变更档 20261024_模块0_R2R3终止与回合治理批.md §2.1 R3-3）：
 * ① 64 上限由**静默 break** 改为**显式截断计数**（`omitted` / `truncated`）；
 * ② `parent_session_id` 空/畸形/错父行**不再静默混入 childSessions（静默挂根/挂错父）**，
 *    改为落 `orphans`（fail-loud 可见）；③ 计数守恒
 *    `seen === childSessions.length + omitted + orphans.length`（重复 id 去重后不重复计 seen）。
 * 本 hook 的 `childSessions`/`reload` 语义与既有完全一致（F5 订阅、DELEGATION_SUBTREE_REFRESH、
 * focus/visibility 补偿路径不变），新增字段为**加性返回面**。
 *
 * G2-F（2026-10-28，变更档 20261028_模块0_F27孙辈子树刷新缺口修复.md）：`SUBAGENT_MANIFESTED`
 * 命中口径由「parent === root」扩为「parent === root **或** parent ∈ 最近一次成功 reload 的
 * 子树 id 集」——孙辈（parent = depth≥1 节点）登记后同样触发 reload；未知外部 parent 仍不
 * reload（跨会话隔离不变）。`DELEGATION_SUBTREE_REFRESH` 语义零改动。
 */
/**
 * 采集安全界（**不是产品硬上限**）。
 *
 * 人类 N 口径裁决（2026-11-15）：`MAX_SUBTREE_NODES=64` 是 F19 R4b 的 BFS 采集防御界
 * （原常量即下方 `DEFAULT_SUBTREE_COLLECT_LIMIT`；**行号会漂移，以符号为准**；
 *  deprecated 别名 `MAX_SUBTREE_NODES` 见下方；变更档 `20261006_模块0_F19R4嵌套呈现三缺口.md` R4b-1；
 * 2026-10-21 GN-004 已指出「真实路径永远到不了 160」），**不得继续作为产品语义硬上限**。
 * 本阶段实验/验收基线最高 160；N>160 的产品问题留未来迭代。
 */
export const DEFAULT_SUBTREE_COLLECT_LIMIT = 256

/** 单次采集时间预算（ms）；超时 ⇒ `truncatedReason='time_budget'` + `nextParents`（可续采）。 */
export const DEFAULT_SUBTREE_COLLECT_TIME_BUDGET_MS = 2000

/**
 * D7（F702 面-D）：自动续采安全界（**chunk 数**，非产品深度/节点上限）。
 *
 * 单 chunk 仍受 `DEFAULT_SUBTREE_COLLECT_LIMIT`（256）与 2s 时间预算约束，但命中后
 * **不再终止**——`collectChildSessionsToDepth` 会按 `nextParents` 续采下一 chunk，直至
 * 目标深度（默认全量子树）或下列**有界**安全界之一：
 * - chunk 数达 `maxChunks`（默认 8）；
 * - 进度停滞（chunk 无任何新观测）。
 * 256 / 2s 仅是**采集安全界**（人类 N 口径 2026-11-15：不是产品硬上限）。
 */
export const DEFAULT_SUBTREE_COLLECT_MAX_CHUNKS = 8

/** D7：单波次并发查询的 parent 数（有限并发批；1 = 旧串行语义）。 */
export const DEFAULT_SUBTREE_COLLECT_CONCURRENCY = 4

/**
 * 旧 256 BFS 路径回退开关（回退点：面-D D7 失败回退 = 单 chunk 旧路径，记录成本）。
 * `globalThis.__eureka_subtree_legacy_bfs === true` ⇒ 回到单次 `collectChildSessionsBfs`。
 */
export function resolveLegacyBfsMode(): boolean {
  try {
    return (globalThis as unknown as Record<string, unknown>).__eureka_subtree_legacy_bfs === true
  } catch {
    return false
  }
}

/**
 * 总量采信上限解析（**测试/探针覆盖点**，不是产品硬上限）：
 * - 显式 `globalThis.__eureka_subtree_collect_limit` 覆盖 ⇒ 该值同时作为**总量上限**
 *   （保留 R3-3 / N 口径「采集界可配置」的既有语义：设置 64 即采集 64 后显式截断）；
 * - 未覆盖 ⇒ `Infinity`（受 `maxChunks` 有界安全界约束，不因 256 节点截断）。
 */
export function resolveSubtreeTotalLimit(): number {
  try {
    const raw = (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
    if (typeof raw === 'number' && Number.isFinite(raw) && raw > 0) return Math.floor(raw)
  } catch {
    /* ignore */
  }
  return Number.POSITIVE_INFINITY
}

/**
 * 默认采集界解析（**集中读取点**）：`globalThis.__eureka_subtree_collect_limit`（正数）
 * 覆盖，否则 `DEFAULT_SUBTREE_COLLECT_LIMIT`。读取不缓存，便于测试/探针覆盖。
 */
export function resolveSubtreeCollectLimit(): number {
  try {
    const raw = (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
    if (typeof raw === 'number' && Number.isFinite(raw) && raw > 0) return Math.floor(raw)
  } catch {
    /* ignore */
  }
  return DEFAULT_SUBTREE_COLLECT_LIMIT
}

/**
 * @deprecated **不是产品硬上限**。仅为历史引用保留，值 = 默认采集安全界。
 * 产品逻辑不得再以它为截断依据；新代码用 `resolveSubtreeCollectLimit()`。
 */
export const MAX_SUBTREE_NODES = DEFAULT_SUBTREE_COLLECT_LIMIT

/** 单行查询函数（可注入，便于纯函数单测；生产 = AgentApiClient.listChildSessions）。 */
export type ListChildSessionsFn = (
  agentId: string,
  parentSessionId: string
) => Promise<{ data?: unknown } | null | undefined>

export interface ChildSessionBfsResult {
  childSessions: ChildSessionEntity[]
  /** 因采集界/时间预算被丢弃的已观测行数（显式截断计数）。 */
  omitted: number
  /** 是否发生截断（limit / time_budget 任一）。 */
  truncated: boolean
  /** 截断原因（显式；`null` = 未截断）。 */
  truncatedReason: 'limit' | 'time_budget' | null
  /** 续采入口：未展开/被截断的 parent 列表（可回传给 `resumeParents`）。 */
  nextParents: string[]
  /** 本次已访问 id（供续采去重；已排除 overflow 未收集行）。 */
  visitedIds: string[]
  /** 空/畸形/错 parent 行：不进入 childSessions、不静默挂根，显式可见。 */
  orphans: ChildSessionEntity[]
  /** 已观测的去重行总数（守恒：seen === childSessions.length + omitted + orphans.length）。 */
  seen: number
  /** 因单次查询超预算而 fail-soft 的节点数（不计入 seen/omitted/orphans）。 */
  queryTimeouts: number
  /** D7 加性观测面：`id → 相对起始 parent 的深度`（root=0；用于续采/目标深度）。 */
  depths?: Record<string, number>
}

export interface SubtreeCollectOptions {
  /** 覆盖默认时间预算（ms；0/负数 = 不限时，仅受 limit 约束）。 */
  timeBudgetMs?: number
  /** 续采：上一次返回的 `nextParents`。 */
  resumeParents?: readonly string[]
  /** 续采：上一次返回的 `visitedIds`（避免重复收集/重复 seen）。 */
  visited?: ReadonlySet<string>
  /** 可注入时钟（测试时间预算；生产缺省 Date.now）。 */
  now?: () => number
  /** D7：同一波次有限并发查询的 parent 数（默认 1 = 旧串行语义）。 */
  concurrency?: number
  /** D7：起始 parent 深度（默认 0）。 */
  startDepth?: number
  /** D7：续采 parent 深度表（id → depth；未命中的回退 `startDepth`）。 */
  startDepths?: ReadonlyMap<string, number>
  /** D7：目标深度（含；root=0；默认 Infinity ⇒ 全量子树；达到深度只收集不展开）。 */
  targetDepth?: number
}

/**
 * 单次查询超时哨兵（不 reject，避免悬挂 promise 产生未处理拒绝）。
 * `time_budget` 必须覆盖**单个 `await list()`**：预算耗尽时该节点查询 fail-soft，
 * 计入 `queryTimeouts`，**不**计入 seen/omitted/orphans（不破坏守恒）。
 */
const QUERY_TIMEOUT = Symbol('is_query_timeout')

const withQueryTimeout = async <T>(
  promise: Promise<T>,
  remainingMs: number
): Promise<T | typeof QUERY_TIMEOUT> => {
  if (!Number.isFinite(remainingMs)) return promise
  const ms = Math.max(1, remainingMs)
  let timer: ReturnType<typeof setTimeout> | null = null
  try {
    return await Promise.race<T | typeof QUERY_TIMEOUT>([
      promise,
      new Promise<typeof QUERY_TIMEOUT>((resolve) => {
        timer = setTimeout(() => resolve(QUERY_TIMEOUT), ms)
      })
    ])
  } finally {
    if (timer !== null) clearTimeout(timer)
  }
}

/**
 * 纯 BFS 收集器（R3-3 + N 口径裁决）：visited 去重、逐节点 fail-soft、父先于孙；
 * `limit`（默认 `resolveSubtreeCollectLimit()`，**非产品硬上限**）只限制单次返回的节点数，
 * 超限行进入 `omitted` 并给出 `nextParents`（可续采，不静默丢弃）；单次采集受
 * `timeBudgetMs` 约束（**覆盖单个 `await list()` 与行循环**），超时返回
 * `truncatedReason='time_budget'`（**不得无界循环/无界等待**）。
 * 孤儿语义不变：空/空白/缺失/错父行归 `orphans` 且不入队。
 */
export const collectChildSessionsBfs = async (
  agentId: string,
  parentSessionId: string,
  list: ListChildSessionsFn,
  limit: number = resolveSubtreeCollectLimit(),
  options: SubtreeCollectOptions = {}
): Promise<ChildSessionBfsResult> => {
  const maxNodes = Number.isFinite(limit) ? Math.max(0, Math.floor(limit)) : resolveSubtreeCollectLimit()
  const now = options.now ?? (() => Date.now())
  const budgetRaw = Number.isFinite(options.timeBudgetMs)
    ? Number(options.timeBudgetMs)
    : DEFAULT_SUBTREE_COLLECT_TIME_BUDGET_MS
  const budgetMs = Math.max(0, budgetRaw)
  const startedAt = now()
  const deadline = budgetMs > 0 ? startedAt + budgetMs : Number.POSITIVE_INFINITY

  const childSessions: ChildSessionEntity[] = []
  const orphans: ChildSessionEntity[] = []
  const visited = new Set<string>(options.visited ? [...options.visited] : [])
  // 续采入口：去重 + 上限（≤ maxNodes+1：本函数产出的 nextParents 至多 = 1 个 deferred 父 + ≤limit 个未展开父）
  // + 稳定顺序（保持输入序）。**不得把第 limit+1 个真实父丢掉**（复审 C）。
  const resumeParents: string[] = []
  const resumeSeen = new Set<string>()
  const resumeCap = Math.max(1, maxNodes + 1)
  if (Array.isArray(options.resumeParents)) {
    for (const id of options.resumeParents) {
      if (typeof id !== 'string' || id.trim() === '' || resumeSeen.has(id)) continue
      resumeSeen.add(id)
      resumeParents.push(id)
      if (resumeParents.length >= resumeCap) break
    }
  }
  const queue: string[] = resumeParents.length > 0 ? [...resumeParents] : [parentSessionId]
  const overflowIds = new Set<string>()
  const deferredParents: string[] = []
  let omitted = 0
  let seen = 0
  let queryTimeouts = 0
  let truncatedReason: 'limit' | 'time_budget' | null = null

  while (queue.length > 0) {
    if (truncatedReason !== null) break
    if (now() >= deadline) {
      truncatedReason = 'time_budget'
      if (deferredParents.length === 0) deferredParents.push(...queue.slice(0, 1))
      break
    }
    const current = queue.shift()!
    let rows: unknown[] = []
    const remainingMs = deadline - now()
    try {
      const response = await withQueryTimeout(list(agentId, current), remainingMs)
      if (response === QUERY_TIMEOUT) {
        // 该节点查询超预算 ⇒ fail-soft（不计 seen/omitted/orphans），保持守恒；
        // 整个采集按 time_budget 收束，父节点留待续采。
        queryTimeouts += 1
        truncatedReason = 'time_budget'
        if (!deferredParents.includes(current)) deferredParents.push(current)
        break
      }
      rows = Array.isArray(response?.data) ? response.data : []
    } catch {
      continue // fail-soft：单节点查询失败不阻塞已得层（委派区保留可见深度）
    }
    let rowIndex = 0
    for (const raw of rows) {
      // 行循环也受预算约束（每 64 行检查一次；超时则记 deferred 父，可续采）。
      if ((rowIndex++ & 0x3f) === 0 && now() >= deadline) {
        truncatedReason = 'time_budget'
        if (!deferredParents.includes(current)) deferredParents.push(current)
        break
      }
      const row = raw as ChildSessionEntity | null | undefined
      if (!row || typeof row.id !== 'string' || row.id.trim() === '' || visited.has(row.id)) continue
      visited.add(row.id)
      seen += 1
      const declaredParent = row.parent_session_id
      const parentMatchesCurrent =
        typeof declaredParent === 'string' && declaredParent.trim() !== '' && declaredParent === current
      if (!parentMatchesCurrent) {
        // R3-3 orphan：空/空白/缺失 parent 或错父 ⇒ 显式可见、不进 childSessions、不入队。
        orphans.push(row)
        continue
      }
      if (childSessions.length >= maxNodes) {
        // 超限：显式计数 + 记录 overflow（续采时从 visited 中排除，避免"看似已收"）。
        omitted += 1
        overflowIds.add(row.id)
        if (deferredParents.length === 0) deferredParents.push(current)
        truncatedReason = truncatedReason ?? 'limit'
        continue
      }
      childSessions.push(row)
      queue.push(row.id)
    }
  }

  const visitedIds = [...visited].filter((id) => !overflowIds.has(id))
  const nextParents = [...new Set([...deferredParents, ...queue])]
  const truncated = truncatedReason !== null
  return {
    childSessions,
    omitted,
    truncated,
    truncatedReason,
    nextParents,
    visitedIds,
    orphans,
    seen,
    queryTimeouts
  }
}

/**
 * D7 有限并发批 chunk 采集器（F702 面-D / W4-11）。
 *
 * 与 `collectChildSessionsBfs` 的**单 chunk 契约完全一致**（limit/time_budget/omitted/
 * orphans/seen/queryTimeouts 语义不变，守恒成立），额外支持：
 * - `concurrency > 1`：同一 BFS 波次内并发查询多个 parent（有限并发批，减少逐 parent 串行冷等）；
 *   结果仍按波次输入序展开 ⇒ 输出保持父先于孙的 BFS 序。
 * - `targetDepth`：达到目标深度的节点只收集、不再展开下探。
 * - `depths`：返回 `id → 深度`，供上层跨 chunk 续采/目标深度判定。
 *
 * 有界性：单 chunk 仍受 limit 与 time_budget 约束；**不无界循环**（队列只会被已访问 id 去重）。
 */
export const collectChildSessionsBatched = async (
  agentId: string,
  parentSessionId: string,
  list: ListChildSessionsFn,
  limit: number = resolveSubtreeCollectLimit(),
  options: SubtreeCollectOptions = {}
): Promise<ChildSessionBfsResult> => {
  const maxNodes = Number.isFinite(limit) ? Math.max(0, Math.floor(limit)) : resolveSubtreeCollectLimit()
  const now = options.now ?? (() => Date.now())
  const budgetRaw = Number.isFinite(options.timeBudgetMs)
    ? Number(options.timeBudgetMs)
    : DEFAULT_SUBTREE_COLLECT_TIME_BUDGET_MS
  const budgetMs = Math.max(0, budgetRaw)
  const startedAt = now()
  const deadline = budgetMs > 0 ? startedAt + budgetMs : Number.POSITIVE_INFINITY
  const concurrency = Math.max(
    1,
    Math.floor(Number.isFinite(options.concurrency) ? Number(options.concurrency) : 1)
  )
  const targetDepth = Number.isFinite(options.targetDepth)
    ? Math.max(0, Math.floor(Number(options.targetDepth)))
    : Number.POSITIVE_INFINITY

  const childSessions: ChildSessionEntity[] = []
  const orphans: ChildSessionEntity[] = []
  const visited = new Set<string>(options.visited ? [...options.visited] : [])
  const depthById = new Map<string, number>()
  if (options.startDepths) {
    for (const [id, depth] of options.startDepths) {
      if (typeof id === 'string' && Number.isFinite(depth)) depthById.set(id, Number(depth))
    }
  }

  const startDepthDefault = Number.isFinite(options.startDepth)
    ? Math.max(0, Math.floor(Number(options.startDepth)))
    : 0
  const resumeSeen = new Set<string>()
  const resumeParents: string[] = []
  const resumeCap = Math.max(1, maxNodes + 1)
  if (Array.isArray(options.resumeParents)) {
    for (const id of options.resumeParents) {
      if (typeof id !== 'string' || id.trim() === '' || resumeSeen.has(id)) continue
      resumeSeen.add(id)
      resumeParents.push(id)
      if (resumeParents.length >= resumeCap) break
    }
  }
  const queue: Array<{ id: string; depth: number }> = (
    resumeParents.length > 0 ? resumeParents : [parentSessionId]
  ).map((id) => ({ id, depth: depthById.get(id) ?? startDepthDefault }))
  const overflowIds = new Set<string>()
  const deferredParents: string[] = []
  let omitted = 0
  let seen = 0
  let queryTimeouts = 0
  let truncatedReason: 'limit' | 'time_budget' | null = null

  while (queue.length > 0) {
    if (truncatedReason !== null) break
    if (now() >= deadline) {
      truncatedReason = 'time_budget'
      if (deferredParents.length === 0 && queue.length > 0) deferredParents.push(queue[0].id)
      break
    }
    const wave: Array<{ id: string; depth: number }> = []
    while (wave.length < concurrency && queue.length > 0) {
      const item = queue.shift()!
      // 达到目标深度：只收集、不展开（不把下一层入队，也不再查询它）。
      if (item.depth >= targetDepth) continue
      wave.push(item)
    }
    if (wave.length === 0) {
      if (queue.length === 0) break
      continue
    }
    const remainingMs = deadline - now()
    const outcomes = await Promise.all(
      wave.map(async (item) => {
        try {
          const response = await withQueryTimeout(list(agentId, item.id), remainingMs)
          if (response === QUERY_TIMEOUT) return { item, timeout: true as const }
          const data = response?.data
          return { item, rows: Array.isArray(data) ? data : [] }
        } catch {
          return { item, failed: true as const }
        }
      })
    )
    for (const outcome of outcomes) {
      if (outcome.timeout) {
        // 该节点查询超预算 ⇒ fail-soft（不计 seen/omitted/orphans），父节点留待续采。
        queryTimeouts += 1
        truncatedReason = 'time_budget'
        if (!deferredParents.includes(outcome.item.id)) deferredParents.push(outcome.item.id)
        continue
      }
      if ('failed' in outcome) continue
      let rowIndex = 0
      for (const raw of outcome.rows) {
        // 行循环也受预算约束（每 64 行检查一次；超时则记 deferred 父，可续采）。
        if ((rowIndex++ & 0x3f) === 0 && now() >= deadline) {
          truncatedReason = 'time_budget'
          if (!deferredParents.includes(outcome.item.id)) deferredParents.push(outcome.item.id)
          break
        }
        const row = raw as ChildSessionEntity | null | undefined
        if (!row || typeof row.id !== 'string' || row.id.trim() === '' || visited.has(row.id)) continue
        visited.add(row.id)
        seen += 1
        const childDepth = outcome.item.depth + 1
        depthById.set(row.id, childDepth)
        const declaredParent = row.parent_session_id
        const parentMatchesCurrent =
          typeof declaredParent === 'string' && declaredParent.trim() !== '' && declaredParent === outcome.item.id
        if (!parentMatchesCurrent) {
          // R3-3 orphan：显式可见、不进 childSessions、不入队。
          orphans.push(row)
          continue
        }
        if (childSessions.length >= maxNodes) {
          omitted += 1
          overflowIds.add(row.id)
          if (deferredParents.length === 0) deferredParents.push(outcome.item.id)
          truncatedReason = truncatedReason ?? 'limit'
          continue
        }
        childSessions.push(row)
        if (childDepth < targetDepth) queue.push({ id: row.id, depth: childDepth })
      }
      if (truncatedReason === 'time_budget') break
    }
  }

  const visitedIds = [...visited].filter((id) => !overflowIds.has(id))
  const nextParents = [...new Set([...deferredParents, ...queue.map((entry) => entry.id)])]
  return {
    childSessions,
    omitted,
    truncated: truncatedReason !== null,
    truncatedReason,
    nextParents,
    visitedIds,
    orphans,
    seen,
    queryTimeouts,
    depths: Object.fromEntries(depthById)
  }
}

/** D7 续采结果 = 单 chunk 契约 + `chunks`（实际续采轮数，观测面）。 */
export interface CollectToDepthResult extends ChildSessionBfsResult {
  chunks: number
}

export interface CollectToDepthOptions extends SubtreeCollectOptions {
  /** 续采 chunk 上限（有界安全界；默认 `DEFAULT_SUBTREE_COLLECT_MAX_CHUNKS`）。 */
  maxChunks?: number
  /** 总量上限（默认 `resolveSubtreeTotalLimit()`：显式覆盖值或 Infinity）。 */
  totalLimit?: number
  /** 整轮总时间预算（ms；默认 Infinity，仍受每 chunk 预算 × maxChunks 有界约束）。 */
  overallTimeBudgetMs?: number
}

/**
 * D7（F702 面-D / W4-11）：**目标深度不因 256 节点 / 2s 预算截断**的续采采集器。
 *
 * 逐 chunk 调用 `collectChildSessionsBatched`：命中 limit/time_budget 且仍有 `nextParents`
 * 时，按 `visited` + `startDepths` 续采下一 chunk，直至：
 * - 队列耗尽（全量子树已采集）⇒ `truncated=false`；
 * - 达到 `targetDepth`（若设置）；
 * - 总量达 `totalLimit`（仅显式覆盖时）⇒ 保留 `truncated=true` + `truncatedReason`；
 * - chunk 数达 `maxChunks` / 进度停滞 / 整轮预算耗尽 ⇒ 保留显式截断语义。
 *
 * **截断计数语义**（不得静默丢弃）：`seen = childSessions + omitted + orphans`；
 * `omitted` = 到本轮结束时仍**未被收集**的已观测有效行数（续采后补回的行不再计 omitted）。
 */
export const collectChildSessionsToDepth = async (
  agentId: string,
  parentSessionId: string,
  list: ListChildSessionsFn,
  limit: number = resolveSubtreeCollectLimit(),
  options: CollectToDepthOptions = {}
): Promise<CollectToDepthResult> => {
  const now = options.now ?? (() => Date.now())
  const maxChunks = Number.isFinite(options.maxChunks)
    ? Math.max(1, Math.floor(Number(options.maxChunks)))
    : DEFAULT_SUBTREE_COLLECT_MAX_CHUNKS
  const totalLimit = Number.isFinite(options.totalLimit)
    ? Math.max(0, Math.floor(Number(options.totalLimit)))
    : resolveSubtreeTotalLimit()
  const overallBudget = Number.isFinite(options.overallTimeBudgetMs)
    ? Number(options.overallTimeBudgetMs)
    : Number.POSITIVE_INFINITY
  const startedAt = now()

  const collected = new Map<string, ChildSessionEntity>()
  const order: string[] = []
  const orphanById = new Map<string, ChildSessionEntity>()
  const seenIds = new Set<string>()
  const depthById = new Map<string, number>()
  const visited = new Set<string>(options.visited ? [...options.visited] : [])
  let resumeParents: string[] = Array.isArray(options.resumeParents) ? [...options.resumeParents] : []
  let chunks = 0
  let queryTimeouts = 0
  let lastReason: 'limit' | 'time_budget' | null = null
  let lastNextParents: string[] = []

  while (chunks < maxChunks) {
    if (Number.isFinite(overallBudget) && now() - startedAt >= overallBudget) {
      lastReason = 'time_budget'
      lastNextParents = resumeParents.length > 0 ? [...resumeParents] : [parentSessionId]
      break
    }
    chunks += 1
    const chunk = await collectChildSessionsBatched(agentId, parentSessionId, list, limit, {
      ...options,
      resumeParents,
      visited,
      startDepths: depthById,
      startDepth: options.startDepth
    })

    for (const row of chunk.childSessions) {
      if (!collected.has(row.id)) order.push(row.id)
      collected.set(row.id, row)
    }
    for (const row of chunk.orphans) orphanById.set(row.id, row)
    const chunkDepths = chunk.depths ?? {}
    for (const id of Object.keys(chunkDepths)) seenIds.add(id)
    for (const [id, depth] of Object.entries(chunkDepths)) depthById.set(id, depth)
    for (const id of chunk.visitedIds) visited.add(id)
    queryTimeouts += chunk.queryTimeouts
    lastNextParents = chunk.nextParents
    lastReason = chunk.truncatedReason

    if (Number.isFinite(totalLimit) && collected.size >= totalLimit) {
      if (lastReason === null && chunk.truncated) lastReason = 'limit'
      break
    }
    if (!chunk.truncated) {
      lastReason = null
      lastNextParents = []
      break
    }
    if (chunk.nextParents.length === 0) {
      lastReason = null
      lastNextParents = []
      break
    }
    const progressed = chunk.childSessions.length > 0 || chunk.orphans.length > 0 || Object.keys(chunkDepths).length > 0
    if (!progressed) break
    resumeParents = chunk.nextParents
  }

  const childSessions = order.map((id) => collected.get(id)).filter((row): row is ChildSessionEntity => Boolean(row))
  const orphans = [...orphanById.values()]
  let omitted = 0
  for (const id of seenIds) {
    if (!collected.has(id) && !orphanById.has(id)) omitted += 1
  }
  const seen = seenIds.size
  const truncated = lastNextParents.length > 0
  return {
    childSessions,
    omitted,
    truncated,
    truncatedReason: truncated ? (lastReason ?? 'limit') : null,
    nextParents: truncated ? lastNextParents : [],
    visitedIds: [...visited],
    orphans,
    seen,
    queryTimeouts,
    depths: Object.fromEntries(depthById),
    chunks
  }
}

export interface UseChildSessionsResult {
  childSessions: ChildSessionEntity[]
  reload: () => Promise<void>
  /** R3-3 加性返回面：因采集界/时间预算被丢弃的已观测行数。 */
  omitted: number
  /** R3-3 加性返回面：是否发生截断。 */
  truncated: boolean
  /** 加性返回面：截断原因（`limit` / `time_budget` / null）。 */
  truncatedReason: 'limit' | 'time_budget' | null
  /** 加性返回面：续采 parent 列表（调用方可知"还有更多"，不静默截断）。 */
  nextParents: string[]
  /** 加性返回面：因单次查询超预算而 fail-soft 的节点数（观测面；不计入三桶）。 */
  queryTimeouts: number
  /** R3-3 加性返回面：空/畸形/错 parent 行（fail-loud 可见，未静默挂根）。 */
  orphans: ChildSessionEntity[]
}

export const useChildSessions = (
  agentId: string | null,
  parentSessionId: string | null
): UseChildSessionsResult => {
  const client = useAgentClient()
  const [childSessions, setChildSessions] = useState<ChildSessionEntity[]>([])
  const [omitted, setOmitted] = useState(0)
  const [truncated, setTruncated] = useState(false)
  const [truncatedReason, setTruncatedReason] = useState<'limit' | 'time_budget' | null>(null)
  const [nextParents, setNextParents] = useState<string[]>([])
  const [queryTimeouts, setQueryTimeouts] = useState(0)
  const [orphans, setOrphans] = useState<ChildSessionEntity[]>([])

  // G2-F（2026-10-28，f27 R9）：最近一次成功 reload 的子树 id 集（含 rootId 归属校验）。
  // 孙辈（B 的 parent = A）登记时 SUBAGENT_MANIFESTED 的 parent 不是 root；原判据只认
  // root 精确匹配 ⇒ 孙辈事件被丢弃，只能等 DELEGATION_SUBTREE_REFRESH（≥15s 节流、
  // 块结算即停）/focus 补偿。root 回合结算后两条路径都不再触发 ⇒ 孙辈永久缺席
  // （v4_f34_t3 03:28 DOM 仅 depth 0..1 实证）。用 ref 承载避免 effect 依赖抖动
  // （不得因订阅依赖变化反复重订阅），未知外部 parent 仍不 reload（跨会话隔离）。
  const subtreeRef = useRef<{ rootId: string | null; ids: Set<string> }>({ rootId: null, ids: new Set() })
  // GN-004 r7 P2-3：并发 reload 的旧结果不得覆盖新结果（单调序号）。
  const reloadSeqRef = useRef(0)

  // D7（F702 面-D）：增量合并的主状态（按 id 去重 + 首见序），供事件驱动只拉单子树后 merge。
  const sessionMapRef = useRef<Map<string, ChildSessionEntity>>(new Map())
  const orderRef = useRef<string[]>([])
  const orphanMapRef = useRef<Map<string, ChildSessionEntity>>(new Map())
  const seenIdsRef = useRef<Set<string>>(new Set())
  const statsRef = useRef<{
    omitted: number
    seen: number
    queryTimeouts: number
    truncated: boolean
    truncatedReason: 'limit' | 'time_budget' | null
    nextParents: string[]
  }>({ omitted: 0, seen: 0, queryTimeouts: 0, truncated: false, truncatedReason: null, nextParents: [] })

  const publish = useCallback(() => {
    const rows = orderRef.current
      .map((id) => sessionMapRef.current.get(id))
      .filter((row): row is ChildSessionEntity => Boolean(row))
    const stats = statsRef.current
    setChildSessions(rows)
    setOmitted(stats.omitted)
    setTruncated(stats.truncated)
    setTruncatedReason(stats.truncatedReason)
    setNextParents(stats.nextParents)
    setQueryTimeouts(stats.queryTimeouts)
    setOrphans([...orphanMapRef.current.values()])
    // 刷新「当前子树可达集合」，供 SUBAGENT_MANIFESTED 识别孙辈 parent / 增量下探。
    subtreeRef.current = { rootId: parentSessionId, ids: new Set(rows.map((row) => row.id)) }
  }, [parentSessionId])

  const commitFull = useCallback(
    (result: ChildSessionBfsResult) => {
      sessionMapRef.current = new Map(result.childSessions.map((row) => [row.id, row]))
      orderRef.current = result.childSessions.map((row) => row.id)
      orphanMapRef.current = new Map(result.orphans.map((row) => [row.id, row]))
      const depthEntries = result.depths ?? {}
      const seeded = new Set(Object.keys(depthEntries))
      if (seeded.size === 0) {
        for (const row of result.childSessions) seeded.add(row.id)
        for (const row of result.orphans) seeded.add(row.id)
      }
      seenIdsRef.current = seeded
      statsRef.current = {
        omitted: result.omitted,
        seen: result.seen,
        queryTimeouts: result.queryTimeouts,
        truncated: result.truncated,
        truncatedReason: result.truncatedReason,
        nextParents: result.nextParents
      }
      publish()
    },
    [publish]
  )

  // D7 增量合并：只把单子树拉取结果并入主状态（不重扫整棵树）。
  const commitIncremental = useCallback(
    (result: ChildSessionBfsResult) => {
      for (const row of result.childSessions) {
        if (!sessionMapRef.current.has(row.id)) orderRef.current.push(row.id)
        sessionMapRef.current.set(row.id, row)
      }
      for (const row of result.orphans) orphanMapRef.current.set(row.id, row)
      const depthEntries = result.depths ?? {}
      for (const id of Object.keys(depthEntries)) seenIdsRef.current.add(id)
      if (Object.keys(depthEntries).length === 0) {
        for (const row of result.childSessions) seenIdsRef.current.add(row.id)
        for (const row of result.orphans) seenIdsRef.current.add(row.id)
      }
      let omittedCount = 0
      for (const id of seenIdsRef.current) {
        if (!sessionMapRef.current.has(id) && !orphanMapRef.current.has(id)) omittedCount += 1
      }
      const previous = statsRef.current
      statsRef.current = {
        omitted: omittedCount,
        seen: seenIdsRef.current.size,
        queryTimeouts: previous.queryTimeouts + result.queryTimeouts,
        truncated: result.truncated || previous.truncated,
        truncatedReason: result.truncated ? result.truncatedReason : previous.truncatedReason,
        nextParents: result.truncated ? result.nextParents : previous.nextParents
      }
      publish()
    },
    [publish]
  )

  const applyEmpty = useCallback(() => {
    // 使所有在途 reload 失效（r8 P2-a）：清空/换根后旧 parent 的结果不得回填。
    reloadSeqRef.current += 1
    subtreeRef.current = { rootId: null, ids: new Set() }
    sessionMapRef.current = new Map()
    orderRef.current = []
    orphanMapRef.current = new Map()
    seenIdsRef.current = new Set()
    statsRef.current = { omitted: 0, seen: 0, queryTimeouts: 0, truncated: false, truncatedReason: null, nextParents: [] }
    setChildSessions([])
    setOmitted(0)
    setTruncated(false)
    setTruncatedReason(null)
    setNextParents([])
    setQueryTimeouts(0)
    setOrphans([])
  }, [])

  const reload = useCallback(async () => {
    if (!agentId || !parentSessionId) {
      applyEmpty()
      return
    }
    const seq = reloadSeqRef.current + 1
    reloadSeqRef.current = seq
    try {
      // 回退点（面-D D7）：`__eureka_subtree_legacy_bfs === true` ⇒ 旧单 chunk 256 BFS。
      const result = resolveLegacyBfsMode()
        ? await collectChildSessionsBfs(agentId, parentSessionId, (agent, parent) => client.listChildSessions(agent, parent))
        : await collectChildSessionsToDepth(
            agentId,
            parentSessionId,
            (agent, parent) => client.listChildSessions(agent, parent),
            resolveSubtreeCollectLimit(),
            { concurrency: DEFAULT_SUBTREE_COLLECT_CONCURRENCY }
          )
      // 过期结果（已有更新的 reload 发起）⇒ 丢弃，避免旧树覆盖新树。
      if (seq !== reloadSeqRef.current) return
      commitFull(result)
    } catch {
      if (seq !== reloadSeqRef.current) return
      applyEmpty()
    }
  }, [agentId, parentSessionId, client, applyEmpty, commitFull])

  // D7 增量下探：事件携带已知子树 parent 时，只拉该 parent 子树并 merge（不重扫 root 全树）。
  const pullSubtree = useCallback(
    async (ancestorId: string) => {
      if (!agentId || !parentSessionId) return
      const epoch = reloadSeqRef.current
      try {
        const result = await collectChildSessionsToDepth(
          agentId,
          ancestorId,
          (agent, parent) => client.listChildSessions(agent, parent),
          resolveSubtreeCollectLimit(),
          { concurrency: DEFAULT_SUBTREE_COLLECT_CONCURRENCY }
        )
        // 全量 reload 已推进 / 根已切换 ⇒ 丢弃本次增量（全量结果优先）。
        if (epoch !== reloadSeqRef.current) return
        if (subtreeRef.current.rootId !== parentSessionId) return
        commitIncremental(result)
      } catch {
        // fail-soft：增量失败保留已得视图（下次事件/兜底全量再对账）。
      }
    },
    [agentId, parentSessionId, client, commitIncremental]
  )

  useEffect(() => {
    void reload()
  }, [reload])

  // F5（2026-09-05 委派区时序缺陷修复）：子会话经 registerChildSession 登记进
  // sessions 表时 activeSessionId 未变，仅靠上面 reload 依赖变化不会重拉。此处订阅
  // SUBAGENT_MANIFESTED（subagentCallbacks 建块后广播），命中本 hook 归属后触发刷新，
  // 使委派区在子会话登记后即时出现（与 activeSessionId 变化路径并列，非替代）。
  // G2-F：命中口径 = root 精确匹配 **或** parent 属于最近一次成功 reload 的子树内节点。
  // D7（F702 面-D）：**已知孙辈 parent 走增量下探**（只拉该 parent 子树），消除全量重扫；
  // root 事件 / 旧 legacy 路径仍走全量 reload；未知外部 parent 不刷新（跨会话隔离）。
  useEffect(() => {
    const off = EventEmitter.on(EVENT_NAMES.SUBAGENT_MANIFESTED, (payload: unknown) => {
      const { parentSessionId: manifestParentId } = (payload ?? {}) as { parentSessionId?: string | null }
      const isRootParent = manifestParentId === parentSessionId
      const knownSubtreeParent =
        typeof manifestParentId === 'string' &&
        manifestParentId.trim() !== '' &&
        subtreeRef.current.rootId === parentSessionId &&
        subtreeRef.current.ids.has(manifestParentId)
      if (!isRootParent && !knownSubtreeParent) return
      if (
        typeof manifestParentId === 'string' &&
        !isRootParent &&
        knownSubtreeParent &&
        !resolveLegacyBfsMode()
      ) {
        void pullSubtree(manifestParentId)
        return
      }
      void reload()
    })
    return () => {
      off()
    }
  }, [parentSessionId, reload, pullSubtree])

  // G2-FIX / GN-004 r7 P1-1（2026-10-28）：**核镜像登记面新增边沿**。
  //
  // 为什么不能只靠 SUBAGENT_MANIFESTED：嵌套 subagent-start/intent 帧只 publish 到
  // **父（子会话）频道**，root 视图只订阅 root 频道 ⇒ 孙辈帧 listenerCount=0 被总线丢弃
  // （r7 日志 03:22:10/12/27 三重吻合）。主进程在核镜像登记新增时广播
  // `AgentSession_ListChanged`（`onKernelMirrorRegistryUpdated` → `broadcastSessionsListChanged`），
  // 这是 root 视图唯一能收到「孙辈 DB 行已登记」的边沿；此处订阅并短去抖 reload（幂等 BFS）。
  // 未知 agentId（null = 全局）也刷新；定向 agentId 不匹配则跳过。无定时器/无无界循环。
  // D7：本边沿**无 parent 提示** ⇒ 走有界兜底全量 reload（不臆造增量父）。
  useEffect(() => {
    if (!agentId) return
    type ListChangedApi = (callback: (data: { agentId?: string | null }) => void) => (() => void) | undefined
    const api = (window as unknown as { api?: { agentSessionStream?: { onSessionsListChanged?: ListChangedApi } } })
      .api?.agentSessionStream?.onSessionsListChanged
    if (typeof api !== 'function') return
    let timer: ReturnType<typeof setTimeout> | null = null
    const off = api((data) => {
      const changedAgent = typeof data?.agentId === 'string' && data.agentId.trim() !== '' ? data.agentId : null
      if (changedAgent !== null && changedAgent !== agentId) return
      if (timer !== null) clearTimeout(timer)
      timer = setTimeout(() => {
        timer = null
        void reload()
      }, 60)
    })
    return () => {
      if (timer !== null) clearTimeout(timer)
      off?.()
    }
  }, [agentId, reload])

  // F20 批3 Track R / D-4（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）：
  // 委派子树刷新信号——孙辈 spawn 窗内无 renderer 出生事件（块未到场 ⇒ SUBAGENT_MANIFESTED
  // 不发）而 DB 行已由主进程 1s 热扫（R4c）登记；AgentChat 卫生反查 running 证据分支
  // 节流发射本信号（≥15s 一次，payload.sessionId = 发射方根会话），此处按根会话过滤后
  // 触发兜底全量 reload（无 parent 提示，不臆造增量父）。复用既有 reload 原语与卫生反查
  // 15s 节拍（零新周期面）；自限：块全结算 ⇒ 卫生定时器停 ⇒ 信号停。
  useEffect(() => {
    const off = EventEmitter.on(EVENT_NAMES.DELEGATION_SUBTREE_REFRESH, (payload: unknown) => {
      const { sessionId } = (payload ?? {}) as { sessionId?: string | null }
      if (sessionId !== parentSessionId) return
      void reload()
    })
    return () => {
      off()
    }
  }, [parentSessionId, reload])

  // E19 修复②-4（T9-J.3，GES 断连窗口补偿）：GES/桥重连在 renderer 无可订阅
  // 边沿（EventService 与 IPC 面均无该信号，J.1 §5.2-4 勘察）——以 window focus
  // 与 visibilitychange→visible 为 renderer 侧补偿边沿：断连窗口内主进程直写
  // DB 落库的子行（SUBAGENT_MANIFESTED 链断、activeSessionId 未变，双刷新路径
  // 均不触发）在用户回到窗口时经 reload 对账（对账收口分支 c）。与上两路径
  // 并列，非替代。无 parent 提示 ⇒ 兜底全量 reload。
  useEffect(() => {
    const trigger = () => void reload()
    const onVisibility = () => {
      if (document.visibilityState === 'visible') trigger()
    }
    window.addEventListener('focus', trigger)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      window.removeEventListener('focus', trigger)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [reload])

  return { childSessions, reload, omitted, truncated, truncatedReason, nextParents, queryTimeouts, orphans }
}
