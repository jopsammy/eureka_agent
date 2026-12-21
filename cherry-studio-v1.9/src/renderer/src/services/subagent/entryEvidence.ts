/**
 * F34-R11（P5）入口 assistantText 证据：单一纯函数口径。
 *
 * 背景：`ClusterTreeEntry` 的根相位需要「本回合 assistant 文本非空」这一个布尔证据。
 * R10 之前它直接订阅 `store.messages` + `store.messageBlocks` 两片原始快照，任何流式块更新都会
 * 让入口重渲染（面板打开时级联重渲染整棵集群树面板，落在终端提交窗口内会推迟 commit）。
 *
 * R11 把该判定收敛到这里：
 * - `legacy` 臂 = 传入两片真实快照（行为与 R10 逐字一致）；
 * - `narrow` 臂 = 传入 `store.getState()` 最新片，但 hook 的**返回值是布尔**（原语），
 *   React 在值不变时 bail out。
 * 两臂必须同口径；因此判定只允许经由本函数，禁止在别处复制。
 *
 * 纪律：纯函数、零 I/O、只读、不缓存、不抛。
 */
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { hasAssistantTextInCurrentTurn } from '../../../../../../modules/模块12_集群树可视化/src/domain/assistantText'

interface MessageLike {
  id?: unknown
  role?: unknown
  blocks?: unknown
}

interface BlockLike {
  type?: unknown
  content?: unknown
}

export interface EntryEvidenceMessagesSlice {
  entities?: Record<string, MessageLike | null | undefined> | null
  messageIdsByTopic?: Record<string, readonly string[] | undefined> | null
}

export interface EntryEvidenceBlocksSlice {
  entities?: Record<string, BlockLike | null | undefined> | null
}

export interface EntryEvidenceInput {
  rootSessionId: string | null
  turnStartAtMs: number | null
  turnEndedAt: string | null
  boundaries: ReadonlyArray<{ originInputId?: unknown }> | null | undefined
  messages: EntryEvidenceMessagesSlice | null | undefined
  blocks: EntryEvidenceBlocksSlice | null | undefined
}

/**
 * 判定「本回合 origin 之后存在非空 assistant 主文本块」。
 * 口径与 `ClusterTreeTrigger` 旧 `useMemo` 逐字对齐（时间门 → origin 门 → topic 门 → 文本门）。
 */
export function computeAssistantTextEvidence(input: EntryEvidenceInput): boolean {
  const { rootSessionId, turnStartAtMs, turnEndedAt } = input
  if (turnStartAtMs === null || turnEndedAt === null) return false
  const endedMs = Date.parse(turnEndedAt)
  if (!Number.isFinite(endedMs) || endedMs < turnStartAtMs) return false
  const boundaries = Array.isArray(input.boundaries) ? input.boundaries : []
  const origin = boundaries[boundaries.length - 1]
  if (!origin) return false
  const topicId = rootSessionId ? buildAgentSessionTopicId(rootSessionId) : ''
  if (topicId === '') return false
  const ids = input.messages?.messageIdsByTopic?.[topicId] ?? []
  const entities = input.messages?.entities ?? {}
  const messages = ids
    .map((id) => entities[id])
    .filter((message): message is MessageLike => message !== undefined && message !== null)
  const blocks = input.blocks?.entities ?? {}
  const originInputId = typeof origin.originInputId === 'string' ? origin.originInputId : ''
  return hasAssistantTextInCurrentTurn(
    messages as never,
    originInputId,
    ((blockId: string) => (typeof blockId === 'string' ? blocks[blockId] : undefined)) as never
  )
}
