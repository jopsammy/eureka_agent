/**
 * f28 C5（2026-11-03，变更档 `.trae/documents/20261103_模块8_f28Topics状态数据链接线.md`）：
 * 会话栏回滚/分叉态**只读选择器**。
 *
 * 数据源（按优先级，全部为既有数据，不新造业务逻辑）：
 * 1. `useTopic` 输出的话题自带防御字段（`revert` / `forkedFrom` / `parentSessionId`）——
 *    与 `Topics.tsx` 既有 `resolveTopicSessionState` 语义一致；
 * 2. 既有 `messages` store 中该话题消息的 `metadata.eurekaTopicState` 标记——
 *    由 `useMessageOperations.useEurekaCapabilityActions` 在桥能力成功后投影（真实核响应）；
 * 3. f28 C5 reload 持久化（2026-11-04，批次档 `20261104_模块0_f28全量补干净.md`）：
 *    **UI 投影缓存**（localStorage `eureka:topic-state:<topicId>`），仅在 1/2 均未命中时兜底，
 *    使 reload 后徽标可恢复。该缓存不是第二套能力实现（I5）：服务端权威仍为核/session；
 *    写入方与清除方均为 `useMessageOperations`（能力成功 / unrevert 成功）。
 *
 * f28 W4-M2 Q5（2026-11-08，人类裁 Q5=B「缓存回收 + home 路径」）：
 * - 缓存值版本化 `{v:2, state, ts, scope}`（兼容旧纯字符串；旧值视为不过期）；
 * - **缓存回收** `reclaimTopicStateCache()`：回收 malformed / 过期（TTL）键；给出
 *   `validHomeTopicIds` 时额外回收「已删除 home 话题」的 home-scope 键（topic 删除回收）；
 * - **home 路径**：`useTopicState()` 订阅 assistants store，话题集合变化时自动回收
 *   home-scope 陈旧键（agent session 键只按 TTL 回收，避免误删）。
 *
 * 只读：本文件不 dispatch、不写业务 store；`useTopic.ts` 零改动（命名链归 f29）。
 */
import { useAppSelector } from '@renderer/store'
import type { MessagesState } from '@renderer/store/newMessage'
import type { Topic } from '@renderer/types'
import { useCallback, useEffect } from 'react'

export type TopicSessionState = 'revert' | 'fork'

/** 缓存条目作用域：home 话题 vs eureka agent 会话（回收策略不同）。 */
export type TopicStateScope = 'home' | 'agent'

/** 消息 metadata 上的回滚/分叉态标记键（写入方 = useMessageOperations）。 */
export const EUREKA_TOPIC_STATE_META_KEY = 'eurekaTopicState'

/** f28 C5 reload 持久化：UI 投影缓存的 localStorage 键前缀（按 topic id 隔离）。 */
export const EUREKA_TOPIC_STATE_STORAGE_PREFIX = 'eureka:topic-state:'

/** 缓存 TTL（默认 7 天；UI 投影缓存非权威，过期即回收，防无限增长）。 */
export const EUREKA_TOPIC_STATE_CACHE_TTL_MS = 7 * 24 * 60 * 60 * 1000

/** 缓存条目版本（v2 = 版本化对象；旧纯字符串按 legacy 兼容读取）。 */
export const EUREKA_TOPIC_STATE_CACHE_VERSION = 2

export function topicStateStorageKey(topicId: string): string {
  return `${EUREKA_TOPIC_STATE_STORAGE_PREFIX}${topicId}`
}

const storage = (): Storage | null => {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage
  } catch {
    return null
  }
}

const normalizeState = (value: string | null | undefined): TopicSessionState | null =>
  value === 'revert' || value === 'fork' ? value : null

type PersistedEntry = {
  state: TopicSessionState
  /** 写入时刻（ms）；旧纯字符串/未知 = 0（视为不过期，仅按 malformed/valid-set 回收）。 */
  ts: number
  scope?: TopicStateScope
}

/** 解析缓存原始值（v2 JSON 或 legacy 纯字符串）；不可解析返回 null。 */
function parsePersistedEntry(raw: string | null | undefined): PersistedEntry | null {
  if (!raw) return null
  const legacy = normalizeState(raw)
  if (legacy) return { state: legacy, ts: 0 }
  try {
    const obj = JSON.parse(raw) as Record<string, unknown>
    const state = normalizeState(obj?.state as string | undefined)
    if (!state) return null
    const ts = typeof obj.ts === 'number' && Number.isFinite(obj.ts) ? obj.ts : 0
    const scope = obj.scope === 'agent' || obj.scope === 'home' ? (obj.scope as TopicStateScope) : undefined
    return { state, ts, scope }
  } catch {
    return null
  }
}

function isExpired(entry: PersistedEntry, now: number, ttlMs: number): boolean {
  return entry.ts > 0 && now - entry.ts > ttlMs
}

/** 读取 UI 投影缓存（不可用/非法/过期一律 null，并在过期时顺手回收该键）。 */
export function readPersistedTopicState(
  topicId: string | null | undefined,
  now: number = Date.now(),
  ttlMs: number = EUREKA_TOPIC_STATE_CACHE_TTL_MS
): TopicSessionState | null {
  if (!topicId) return null
  const store = storage()
  if (!store) return null
  try {
    const key = topicStateStorageKey(topicId)
    const entry = parsePersistedEntry(store.getItem(key))
    if (!entry) {
      store.removeItem(key)
      return null
    }
    if (isExpired(entry, now, ttlMs)) {
      store.removeItem(key)
      return null
    }
    return entry.state
  } catch {
    return null
  }
}

/**
 * 写入 UI 投影缓存（写入失败静默——缓存只是投影兜底，不阻断能力动作）。
 * `scope` 用于区分 home 话题 / agent 会话，回收时只对 home-scope 做「已删除话题」回收。
 */
export function writePersistedTopicState(
  topicId: string | null | undefined,
  state: TopicSessionState,
  scope?: TopicStateScope,
  now: number = Date.now()
): void {
  if (!topicId) return
  try {
    const payload = { v: EUREKA_TOPIC_STATE_CACHE_VERSION, state, ts: now, ...(scope ? { scope } : {}) }
    storage()?.setItem(topicStateStorageKey(topicId), JSON.stringify(payload))
  } catch {
    // ignore quota / privacy mode
  }
}

/** 清除 UI 投影缓存（unrevert 成功 / 明确回收时调用）。 */
export function clearPersistedTopicState(topicId: string | null | undefined): void {
  if (!topicId) return
  try {
    storage()?.removeItem(topicStateStorageKey(topicId))
  } catch {
    // ignore
  }
}

/** 列出当前 localStorage 中全部 f28 投影缓存键（测试/回收用）。 */
export function listPersistedTopicStateKeys(): string[] {
  const store = storage()
  if (!store) return []
  const keys: string[] = []
  try {
    for (let i = 0; i < store.length; i += 1) {
      const key = store.key(i)
      if (key && key.startsWith(EUREKA_TOPIC_STATE_STORAGE_PREFIX)) keys.push(key)
    }
  } catch {
    return []
  }
  return keys
}

/**
 * f28 W4-M2 Q5：缓存回收。
 * - 回收 malformed / 过期（TTL）条目；
 * - 给出 `validHomeTopicIds` 时，额外回收 **home-scope 且话题已不存在** 的条目
 *   （topic 删除回收）。agent-scope 条目不受 valid 集影响（只按 TTL），避免误删会话态。
 * 返回被回收的 topic id 列表（供测试/观测）。
 */
export function reclaimTopicStateCache(
  options: {
    validHomeTopicIds?: Iterable<string>
    now?: number
    ttlMs?: number
  } = {}
): string[] {
  const store = storage()
  if (!store) return []
  const now = options.now ?? Date.now()
  const ttlMs = options.ttlMs ?? EUREKA_TOPIC_STATE_CACHE_TTL_MS
  const validHome = options.validHomeTopicIds ? new Set(options.validHomeTopicIds) : null
  // 仅在有效 home 集合非空时执行「删除话题回收」，避免首帧空集合误删全部 home 缓存。
  const pruneDeletedHome = validHome !== null && validHome.size > 0
  const removed: string[] = []
  for (const key of listPersistedTopicStateKeys()) {
    const topicId = key.slice(EUREKA_TOPIC_STATE_STORAGE_PREFIX.length)
    const entry = parsePersistedEntry(store.getItem(key))
    const expired = entry ? isExpired(entry, now, ttlMs) : true
    const deletedHome = pruneDeletedHome && entry?.scope === 'home' && !validHome?.has(topicId)
    if (!entry || expired || deletedHome) {
      try {
        store.removeItem(key)
        removed.push(topicId)
      } catch {
        // ignore
      }
    }
  }
  return removed
}

type TopicWithSessionState = Topic & {
  revert?: unknown
  forkedFrom?: unknown
  parentSessionId?: unknown
}

/**
 * 纯选择器：`topic` = `useTopic` 输出；`messages` = 既有 messages store 切片。
 * 返回 `revert` / `fork` / `null`（无状态）。revert 优先于 fork（沿用 Topics.tsx 语义）。
 */
export function selectTopicSessionState(
  messages: MessagesState | undefined,
  topic: Topic | null | undefined
): TopicSessionState | null {
  if (!topic) return null

  const candidate = topic as TopicWithSessionState
  if (candidate.revert) return 'revert'
  if (candidate.forkedFrom || candidate.parentSessionId) return 'fork'

  const ids = messages?.messageIdsByTopic?.[topic.id] ?? []
  let forked = false
  for (const id of ids) {
    const value = messages?.entities?.[id]?.metadata?.[EUREKA_TOPIC_STATE_META_KEY]
    if (value === 'revert') return 'revert'
    if (value === 'fork') forked = true
  }
  if (forked) return 'fork'

  // f28 C5 reload 持久化：进程内 store 未命中时，回落 UI 投影缓存（localStorage）。
  return readPersistedTopicState(topic.id)
}

/**
 * 供 `Topics` 的 `getSessionState?: (topic) => 'revert' | 'fork' | null` 直接使用。
 * 订阅 messages store，话题消息 metadata 变化（能力成功投影）后自动重算。
 *
 * f28 W4-M2 Q5：同时订阅 assistants store，home 话题集合变化（尤其删除）时自动回收
 * home-scope 陈旧缓存（home 路径的缓存回收）。
 */
export function useTopicState(): (topic: Topic) => TopicSessionState | null {
  const messages = useAppSelector((state) => state.messages)
  const assistants = useAppSelector((state) => state.assistants?.assistants)

  useEffect(() => {
    const validHomeTopicIds = new Set<string>()
    for (const assistant of assistants ?? []) {
      for (const topic of assistant?.topics ?? []) {
        if (topic?.id) validHomeTopicIds.add(topic.id)
      }
    }
    reclaimTopicStateCache({ validHomeTopicIds })
  }, [assistants])

  return useCallback((topic: Topic) => selectTopicSessionState(messages, topic), [messages])
}
