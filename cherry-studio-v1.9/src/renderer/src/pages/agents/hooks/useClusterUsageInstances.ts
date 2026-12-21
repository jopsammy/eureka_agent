/**
 * f27 R9-3（2026-10-27）：跨回合 usage 的宿主装配（cherry 渲染层，H 单写）。
 *
 * 数据源（PLAN.md C-3 / CP-V SUP-R9-06）：
 * - **当前 topic** 的 TOOL 块（`toolName === 'task'`）的 `arguments.task_id`——
 *   同时接受 object `{ task_id }` 与 JSON 字符串两种历史形态（非法/缺失跳过，不伪造）；
 * - 回合归属按消息顺序：任务块所在消息落在哪个 `RootTurnBoundary.originInputId` 之后；
 *   `turnId = originInputId`（本版回合身份 = 因果原点，不新增 turnKey）。
 *
 * 纪律：
 * - 节点身份恒为 `childSessionId`（instanceId 只作呈现注记，SUP-R9-06）；
 * - 只读 store；不改 registry / block / Dexie / terminalFacts；
 * - 纯函数可独立单测（`collectTaskUsages` / `parseTaskIdArgument` / `planHostUsage`）。
 */
import store from '@renderer/store'
import type { Message, MessageBlock, ToolMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useMemo, useSyncExternalStore } from 'react'

import {
  annotateUsageNodes,
  planUsageInstances,
  type RootTurnBoundary,
  type UsageChildInput,
  type UsageInstance,
  type UsageNodeAnnotation,
  type UsageTaskUsageInput,
  type UsageTurnInput
} from '@eureka/cluster-tree'

export interface TaskUsageRow {
  childSessionId: string
  turnId: string
  /** task 工具块真实创建时间（ms）；缺失 ⇒ null（工时不可判定）。 */
  atMs: number | null
}

const nonEmptyId = (value: unknown): value is string => typeof value === 'string' && value.trim() !== ''

const toMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const parsed = Date.parse(value)
  return Number.isFinite(parsed) ? parsed : null
}

/**
 * 归一化 `task_id`：object `{ task_id }` / JSON 字符串 / 裸 id 字符串。
 * 非法形态返回 null（不猜）。
 */
export const parseTaskIdArgument = (value: unknown): string | null => {
  if (typeof value === 'string') {
    const trimmed = value.trim()
    if (trimmed === '') return null
    if (trimmed.startsWith('{')) {
      try {
        return parseTaskIdArgument(JSON.parse(trimmed))
      } catch {
        return null
      }
    }
    return trimmed
  }
  if (value !== null && typeof value === 'object' && !Array.isArray(value)) {
    const record = value as Record<string, unknown>
    // task_id 是显式续接入口；sessionId / childSessionId 是 task tool part 上的 child
    // 会话 id 兜底来源（F39-LIVE-1：live 中 arguments.task_id 为核 id，且部分形态只落
    // metadata.sessionId）。值空间由调用方/规划层归一，不在此猜。
    const raw = record.task_id ?? record.taskId ?? record.sessionId ?? record.childSessionId
    if (typeof raw === 'string' && raw.trim() !== '') return raw.trim()
    return null
  }
  return null
}

/**
 * 真实 renderer 读取顺序（R9 G2-FIX，2026-10-27；GN-004 r7 P2-1 收紧）：
 * 1. 顶层 `arguments`（迁移代码写入的旧形态）；
 * 2. 顶层 `input`；
 * 3. `metadata.rawMcpToolResponse.arguments`——**真实 ToolMessageBlock 的唯一来源**
 *    （`toolCallbacks.ts` 只把参数写进 metadata，`createToolBlock` 不传 arguments）。
 * **逐源解析**：任一源为「空对象 / 非法字符串 / 无 task_id」都不得遮蔽后续源
 * （旧实现遇非 null 空对象即返回 ⇒ 未来顶层写 `{}` 会复发 V3 症状）。
 */
const sourcesOf = (block: ToolMessageBlock): unknown[] => {
  const typed = block as { arguments?: unknown; input?: unknown }
  const blockMetadata = block.metadata as
    | {
        sessionId?: unknown
        childSessionId?: unknown
        rawMcpToolResponse?: { arguments?: unknown; sessionId?: unknown; childSessionId?: unknown }
      }
    | undefined
  const meta = blockMetadata?.rawMcpToolResponse
  // F39-LIVE-1：task tool part 的 child 会话 id 可能只出现在 metadata.sessionId /
  // metadata.childSessionId（或 rawMcpToolResponse 同名键）；arguments 仍是显式 task_id 优先源。
  return [
    typed.arguments,
    typed.input,
    meta?.arguments,
    blockMetadata?.sessionId,
    blockMetadata?.childSessionId,
    meta?.sessionId,
    meta?.childSessionId
  ]
}

/**
 * F39-LIVE-1b：task 工具 **response** 文本携带真实 child 会话 id
 * （`<task id="ses_..." state="...">`）。live 中续接回合的 `arguments` 会被清空为 `{}`，
 * 且 `metadata.sessionId` 未转发到 renderer，response 是唯一跨回合可得的来源。
 * 只从 `<task id=...>` 取 id；缺失/非法 ⇒ null（不猜）。
 */
const TASK_RESPONSE_CHILD_RE = /<task\b[^>]*\bid=["']([^"']+)["']/i

const responseTextOf = (block: ToolMessageBlock): string | null => {
  const resp = (block.metadata as { rawMcpToolResponse?: { response?: unknown } } | undefined)
    ?.rawMcpToolResponse?.response
  if (typeof resp === 'string' && resp.trim() !== '') return resp
  if (resp !== null && typeof resp === 'object') {
    for (const key of ['text', 'output', 'content', 'message']) {
      const value = (resp as Record<string, unknown>)[key]
      if (typeof value === 'string' && value.trim() !== '') return value
    }
  }
  return null
}

const responseChildIdOf = (block: ToolMessageBlock): string | null => {
  const text = responseTextOf(block)
  if (text === null) return null
  const match = TASK_RESPONSE_CHILD_RE.exec(text)
  const id = match?.[1]?.trim()
  return id !== undefined && id !== '' ? id : null
}

const taskIdOf = (block: ToolMessageBlock): string | null => {
  for (const source of sourcesOf(block)) {
    const parsed = parseTaskIdArgument(source)
    if (parsed !== null) return parsed
  }
  return responseChildIdOf(block)
}

const loweredToolName = (value: unknown): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value.trim().toLowerCase() : null

const metadataToolName = (block: ToolMessageBlock): string | null => {
  const meta = (block.metadata as { rawMcpToolResponse?: { tool?: { name?: unknown } } } | undefined)
    ?.rawMcpToolResponse
  return loweredToolName(meta?.tool?.name)
}

const isTaskToolBlock = (block: MessageBlock | undefined): block is ToolMessageBlock => {
  if (!block || block.type !== MessageBlockType.TOOL) return false
  const toolBlock = block as ToolMessageBlock
  return loweredToolName(toolBlock.toolName) === 'task' || metadataToolName(toolBlock) === 'task'
}

/**
 * 纯函数：从当前 topic 消息序列里提取 task 使用（含回合归属）。
 *
 * @param boundaries 非续接 user 回合边界（消息顺序；`originInputId` = user 消息 id）
 */
export const collectTaskUsages = (
  messages: readonly Message[],
  blocksById: Record<string, MessageBlock | undefined>,
  boundaries: readonly RootTurnBoundary[]
): TaskUsageRow[] => {
  const list = Array.isArray(messages) ? messages : []
  const bounds = Array.isArray(boundaries) ? boundaries.filter((b) => nonEmptyId(b?.originInputId)) : []
  if (list.length === 0 || bounds.length === 0) return []

  const messageIndex = new Map<string, number>()
  list.forEach((message, index) => {
    if (message && nonEmptyId(message.id) && !messageIndex.has(message.id)) messageIndex.set(message.id, index)
  })

  // 边界按消息位置升序（只保留能在消息序列中定位的边界）。
  const boundaryPositions = bounds
    .map((boundary) => ({ boundary, index: messageIndex.get(boundary.originInputId) ?? -1 }))
    .filter((entry) => entry.index >= 0)
    .sort((a, b) => a.index - b.index)
  if (boundaryPositions.length === 0) return []

  const rows: TaskUsageRow[] = []
  const seen = new Set<string>()
  for (let index = 0; index < list.length; index += 1) {
    let active: RootTurnBoundary | null = null
    for (const entry of boundaryPositions) {
      if (entry.index <= index) active = entry.boundary
      else break
    }
    if (!active) continue
    const message = list[index]
    if (!message) continue
    for (const blockId of message.blocks ?? []) {
      const block = nonEmptyId(blockId) ? blocksById[blockId] : undefined
      if (!isTaskToolBlock(block)) continue
      const childSessionId = taskIdOf(block)
      if (childSessionId === null) continue
      const key = `${active.originInputId}\u0000${childSessionId}\u0000${block.id}`
      if (seen.has(key)) continue
      seen.add(key)
      rows.push({ childSessionId, turnId: active.originInputId, atMs: toMs(block.createdAt) })
    }
  }
  return rows
}

export interface HostUsagePlan {
  instances: UsageInstance[]
  annotations: Readonly<Record<string, UsageNodeAnnotation>>
  /** 当前回合 origin（= 最后一条非续接 user 消息 id）。 */
  currentTurnOrigin: string | null
  /** 当前回合被复用的真实 child id（宿主据此把旧 child 加回当前树；nodeId 不变）。 */
  currentReuseSessionIds: string[]
  /** 当前回合复用实例的 usage 区间（HUD 工时用；不得用旧 created_at）。 */
  reuseIntervals: Readonly<
    Record<string, { firstSeenAt: number | null; lastSeenAt: number | null; workTimeMs: number | null }>
  >
  usageInstanceCount: number
  /** 有 usage 证据但创建 origin 不可解析的 child（显式 unassigned，绝不用当前回合冒充 origin）。 */
  unassignedUsageChildIds: string[]
}

export interface HostUsageInput {
  messages: readonly Message[]
  blocksById: Record<string, MessageBlock | undefined>
  boundaries: readonly RootTurnBoundary[]
  children: readonly UsageChildInput[]
}

const EMPTY_USAGE_PLAN: HostUsagePlan = {
  instances: [],
  annotations: {},
  currentTurnOrigin: null,
  currentReuseSessionIds: [],
  reuseIntervals: {},
  usageInstanceCount: 0,
  unassignedUsageChildIds: []
}

/** 纯函数：宿主 usage 装配（回合 + usages + 创建 origin → 实例 / 注记 / 视图补节点）。 */
export const planHostUsage = (input: HostUsageInput): HostUsagePlan => {
  const boundaries = Array.isArray(input.boundaries) ? input.boundaries : []
  const currentTurnOrigin = boundaries.length > 0 ? boundaries[boundaries.length - 1].originInputId : null
  if (currentTurnOrigin === null) return EMPTY_USAGE_PLAN

  const turns: UsageTurnInput[] = boundaries.map((boundary, index) => ({
    id: boundary.originInputId,
    originInputId: boundary.originInputId,
    startedAtMs: toMs(boundary.startedAt),
    endedAtMs: toMs(boundaries[index + 1]?.startedAt)
  }))

  const rows = collectTaskUsages(input.messages, input.blocksById, boundaries)
  const endByTurn = new Map(turns.map((turn) => [turn.id, turn.endedAtMs ?? null]))
  const usages: UsageTaskUsageInput[] = rows.map((row) => ({
    childSessionId: row.childSessionId,
    turnId: row.turnId,
    atMs: row.atMs,
    endedAtMs: endByTurn.get(row.turnId) ?? null
  }))

  const plan = planUsageInstances({
    turns,
    usages,
    children: input.children,
    // 真实 renderer 的 children 只带部分创建证据：不可解析时必须显式 unassigned，
    // 不得回退到「最早观测回合」冒充创建 origin（R9 G2-U）。
    originFallback: 'unassigned'
  })
  const annotations = annotateUsageNodes(plan.instances, currentTurnOrigin)
  const currentReuseSessionIds = Object.keys(annotations).sort()

  // 有 usage 行（collectTaskUsages 命中）且属于 input.children，但在 plan.instances 中
  // 不存在 origin 实例（instanceId === childSessionId）⇒ 显式 unassigned（去重 + 稳定排序）。
  const instanceIds = new Set(plan.instances.map((instance) => instance.instanceId))
  const declaredChildIds = new Set(
    (Array.isArray(input.children) ? input.children : [])
      .map((child) => child?.childSessionId)
      .filter((childSessionId): childSessionId is string => nonEmptyId(childSessionId))
  )
  // F39-LIVE-1：usage 行可能携带核 id；unassigned 判定须按 cherry id（与 declared/实例同空间）。
  const kernelToCherry = new Map<string, string>()
  for (const child of Array.isArray(input.children) ? input.children : []) {
    const kernelSessionId = typeof child?.kernelSessionId === 'string' ? child.kernelSessionId.trim() : ''
    if (kernelSessionId !== '' && typeof child?.childSessionId === 'string' && child.childSessionId.trim() !== '') {
      kernelToCherry.set(kernelSessionId, child.childSessionId)
    }
  }
  const unassignedUsageChildIds = [
    ...new Set(rows.map((row) => kernelToCherry.get(row.childSessionId) ?? row.childSessionId))
  ]
    .filter((childSessionId) => declaredChildIds.has(childSessionId) && !instanceIds.has(childSessionId))
    .sort()
  const reuseIntervals: Record<
    string,
    { firstSeenAt: number | null; lastSeenAt: number | null; workTimeMs: number | null }
  > = {}
  for (const instance of plan.instances) {
    if (instance.instanceId === instance.sessionId) continue
    if (instance.usageOriginInputId !== currentTurnOrigin) continue
    if (!(instance.sessionId in annotations)) continue
    reuseIntervals[instance.sessionId] = {
      firstSeenAt: instance.firstSeenAt,
      lastSeenAt: instance.lastSeenAt,
      workTimeMs: typeof instance.workTimeMs === 'number' && Number.isFinite(instance.workTimeMs)
        ? instance.workTimeMs
        : null
    }
  }

  return {
    instances: plan.instances,
    annotations,
    currentTurnOrigin,
    currentReuseSessionIds,
    reuseIntervals,
    usageInstanceCount: currentReuseSessionIds.length,
    unassignedUsageChildIds
  }
}

const getMessagesSnapshot = () => store.getState().messages
const getBlocksSnapshot = () => store.getState().messageBlocks

export interface UseClusterUsageInput {
  rootSessionId: string | null
  boundaries: readonly RootTurnBoundary[]
  children: readonly UsageChildInput[]
}

/**
 * 宿主持有：当前 topic 的 usage 实例 / 注记 / 当前回合复用 child。
 * 只读 store（与 `useRootTurnMeta` 同口径）；无有效数据 ⇒ 空计划（不抛、不伪造）。
 */
export const useClusterUsageInstances = ({
  rootSessionId,
  boundaries,
  children
}: UseClusterUsageInput): HostUsagePlan => {
  const topicId = useMemo(
    () => (rootSessionId ? buildAgentSessionTopicId(rootSessionId) : ''),
    [rootSessionId]
  )
  const messagesState = useSyncExternalStore(store.subscribe, getMessagesSnapshot, getMessagesSnapshot)
  const blocksState = useSyncExternalStore(store.subscribe, getBlocksSnapshot, getBlocksSnapshot)

  return useMemo(() => {
    if (topicId === '') return EMPTY_USAGE_PLAN
    const ids = messagesState?.messageIdsByTopic?.[topicId] ?? []
    const entities = messagesState?.entities ?? {}
    const messages: Message[] = []
    for (const id of ids) {
      const message = entities[id]
      if (message) messages.push(message)
    }
    const blocks = (blocksState?.entities ?? {}) as Record<string, MessageBlock | undefined>
    return planHostUsage({ messages, blocksById: blocks, boundaries, children })
  }, [blocksState, boundaries, children, messagesState, topicId])
}

export type { UsageNodeAnnotation, UsageInstance }
