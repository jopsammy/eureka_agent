/**
 * f27 R5 第二批 / L1：根回合 meta（开始时间 / 回合耗时 / 回合工具数）。
 *
 * 数据源（只读消费，不新增状态源；FIX_SPEC2 §B / FIX_SPEC3 R5-16 / R5-22）：
 * - 回合边界 = 根会话**非续接** user 消息（`selectRootTurnBoundaries`；`[治理回传]`
 *   user 消息按共享判据跳过 —— 同回合续接，不产生新回合/新 origin）；
 * - `startedAt` = 最后一条非续接 user 消息的 `createdAt`（缺失时用该消息块最早时间兜底）；
 * - `endedAt`  = 该 user 之后最后一条 assistant 的 `updatedAt ?? createdAt`，并对该消息
 *   所有块的时间取最大（核侧合并 assistant 时真正的结束时间常落在最后块）；
 * - `turnMs`   = running ? now - start : (end ? end - start : null)（running 由 hook 1s tick 驱动）；
 * - `toolCount`= user 之后所有消息引用的 `MessageBlockType.TOOL` 块数；
 * - `summary`  = 最后一条非续接 user 消息的 `MAIN_TEXT` 块按 `\n` 拼接（生产侧不截断）。
 *
 * 纪律：纯派生 / 不猜 displayName、不造时间；读不到 ⇒ null（running 时 tick 仅 1s，卸载清）。
 * 非法/未结束/负时长 ⇒ null（R5-16：不伪造 00:00）。
 * `useRootTurnMeta` **不依赖 Redux Provider**——直接经 store 单例 + `useSyncExternalStore` 订阅
 * `state.messages`（稳定对象引用），块取 `state.messageBlocks.entities`。
 */
import store from '@renderer/store'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react'

// R1 (2026-10-25): pure time formatting lives in module 12 domain (single source).
import { formatClock, formatDuration } from '../../../../../../../modules/模块12_集群树可视化/src/domain/time'
// R5-01/R5-22: turn boundaries + continuation predicate are module 12 domain single source.
import {
  selectRootTurnBoundaries,
  type RootTurnBoundary,
  type TurnBlockLookup
} from '../../../../../../../modules/模块12_集群树可视化/src/domain/turnTimeline'

export { formatClock, formatDuration }
export type { RootTurnBoundary }

export interface RootTurnMeta {
  startedAt: string | null
  endedAt: string | null
  turnMs: number | null
  toolCount: number | null
  running: boolean
  /** 最后一条非续接 user 消息的 `MAIN_TEXT` 拼接（全文，不截断）；无 user / 无文本 ⇒ null。 */
  summary: string | null
  /** R5-01/R5-22：非续接 user 回合边界（消息顺序；供历史重算消费）。 */
  boundaries: readonly RootTurnBoundary[]
}

export interface RootTurnMetaOptions {
  running?: boolean
  now?: number
}

const nonEmpty = (value: unknown): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value : null

const toTime = (iso: string | null | undefined): number | null => {
  if (typeof iso !== 'string' || iso.trim() === '') return null
  const parsed = Date.parse(iso)
  return Number.isFinite(parsed) ? parsed : null
}

/** 消息 + 其块的最大真实时间（核侧合并 assistant 的结束时间常落在最后块）；无有效时间 → null。 */
const messageEndTimeOf = (
  message: Message | undefined,
  blocksById: Record<string, MessageBlock | undefined>
): string | null => {
  if (!message) return null
  let endMs = -Infinity
  let endIso: string | null = null
  const consider = (iso: unknown): void => {
    const ms = toTime(typeof iso === 'string' ? iso : null)
    if (ms !== null && ms > endMs) {
      endMs = ms
      endIso = iso as string
    }
  }
  consider(message.updatedAt)
  consider(message.createdAt)
  for (const blockId of message.blocks ?? []) {
    const block = blocksById?.[blockId]
    if (!block) continue
    consider((block as { updatedAt?: unknown }).updatedAt)
    consider(block.createdAt)
  }
  return endIso
}

const countToolBlocks = (
  messages: readonly Message[],
  fromIndex: number,
  blocksById: Record<string, MessageBlock | undefined>
): number => {
  let count = 0
  for (let index = fromIndex; index < messages.length; index += 1) {
    const message = messages[index]
    if (!message) continue
    for (const blockId of message.blocks ?? []) {
      const block = blocksById?.[blockId]
      if (block && block.type === MessageBlockType.TOOL) count += 1
    }
  }
  return count
}

const blockLookupOf = (blocksById: Record<string, MessageBlock | undefined>): TurnBlockLookup => (blockId) =>
  typeof blockId === 'string' ? blocksById[blockId] : undefined

const EMPTY_META = (running: boolean, boundaries: readonly RootTurnBoundary[] = []): RootTurnMeta => ({
  startedAt: null,
  endedAt: null,
  turnMs: null,
  toolCount: null,
  running,
  summary: null,
  boundaries
})

/**
 * 纯计算：给定有序消息数组 + 块索引，派生根回合 meta。
 * R5-22：`[治理回传]` user 消息跳过（同回合续接）；无**非续接** user 消息 ⇒ 全 null（不猜测）。
 */
export const computeRootTurnMeta = (
  messages: readonly Message[],
  blocksById: Record<string, MessageBlock | undefined>,
  opts: RootTurnMetaOptions = {}
): RootTurnMeta => {
  const running = opts.running === true
  const list = Array.isArray(messages) ? messages : []
  const blockOf = blockLookupOf(blocksById)
  const boundaries = selectRootTurnBoundaries(list, blockOf)
  const origin = boundaries.length > 0 ? boundaries[boundaries.length - 1] : null

  if (!origin) {
    return EMPTY_META(running, boundaries)
  }

  // 当前回合起点消息（按 id 定位；消息顺序权威）。
  let userIndex = -1
  for (let index = list.length - 1; index >= 0; index -= 1) {
    if (list[index]?.id === origin.originInputId) {
      userIndex = index
      break
    }
  }
  if (userIndex < 0) {
    return EMPTY_META(running, boundaries)
  }

  const startedAt = origin.startedAt

  let endedAt: string | null = null
  for (let index = list.length - 1; index > userIndex; index -= 1) {
    const message = list[index]
    if (message?.role !== 'assistant') continue
    endedAt = messageEndTimeOf(message, blocksById)
    break
  }

  let turnMs: number | null = null
  const startMs = toTime(startedAt)
  if (startMs !== null) {
    if (running) {
      const now = typeof opts.now === 'number' && Number.isFinite(opts.now) ? opts.now : Date.now()
      const delta = now - startMs
      // R5-16：时钟倒挂/非法 ⇒ null（不伪造 0 / 00:00）。
      turnMs = Number.isFinite(delta) && delta >= 0 ? delta : null
    } else {
      const endMs = toTime(endedAt)
      if (endMs !== null) {
        const delta = endMs - startMs
        // R5-16：非运行态 delta=0 只可能是同刻伪结束（无有效 assistant 正文）。
        // 显示 00:00 会误导为真实耗时，故置 null 省略，不伪造 1s。
        turnMs = Number.isFinite(delta) && delta > 0 ? delta : null
      }
    }
  }

  return {
    startedAt: nonEmpty(startedAt),
    endedAt,
    turnMs,
    toolCount: countToolBlocks(list, userIndex + 1, blocksById),
    running,
    summary: origin.summary,
    boundaries
  }
}

const getMessagesSnapshot = () => store.getState().messages
const getBlocksSnapshot = () => store.getState().messageBlocks

/** 根回合 meta hook（不依赖 Provider；running 时 1s tick）。 */
export const useRootTurnMeta = (sessionId: string | null, running: boolean): RootTurnMeta => {
  const topicId = useMemo(
    () => (sessionId ? buildAgentSessionTopicId(sessionId) : ''),
    [sessionId]
  )
  const messagesState = useSyncExternalStore(store.subscribe, getMessagesSnapshot, getMessagesSnapshot)
  // R5-22：边界/摘要依赖块内容（`[治理回传]` 前缀、MAIN_TEXT），必须同时订阅块实体表。
  const blocksState = useSyncExternalStore(store.subscribe, getBlocksSnapshot, getBlocksSnapshot)
  const [tick, setTick] = useState(0)
  // 边界内容稳定化：running tick 会重算 meta，但边界数组身份不应每 tick 变化
  // （宿主以 boundaries 作为回合计划 useMemo 依赖；避免每秒重建树/历史快照）。
  const boundariesRef = useRef<{ key: string; value: readonly RootTurnBoundary[] }>({ key: '', value: [] })

  useEffect(() => {
    if (!running) return
    const timer = setInterval(() => setTick((value) => value + 1), 1000)
    return () => clearInterval(timer)
  }, [running])

  return useMemo(() => {
    if (topicId === '') return EMPTY_META(running)
    const ids = messagesState?.messageIdsByTopic?.[topicId] ?? []
    const entities = messagesState?.entities ?? {}
    const messages: Message[] = []
    for (const id of ids) {
      const message = entities[id]
      if (message) messages.push(message)
    }
    const blocks = blocksState?.entities ?? {}
    const meta = computeRootTurnMeta(messages, blocks as Record<string, MessageBlock | undefined>, {
      running,
      now: Date.now()
    })
    const key = meta.boundaries
      .map((boundary) => `${boundary.originInputId}|${boundary.startedAt ?? ''}|${boundary.summary ?? ''}`)
      .join('\u0000')
    if (boundariesRef.current.key !== key) boundariesRef.current = { key, value: meta.boundaries }
    return meta.boundaries === boundariesRef.current.value
      ? meta
      : { ...meta, boundaries: boundariesRef.current.value }
  }, [blocksState, messagesState, running, tick, topicId])
}
