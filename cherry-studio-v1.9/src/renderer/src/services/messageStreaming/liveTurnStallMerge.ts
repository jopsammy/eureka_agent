/**
 * 活跃回合「停滞」追加式合并安全网（2026-12-10，GN-004 返回后 GUI 冻结残修 B）。
 *
 * 背景（证据包 test_reports/gn004_freeze_20261210/）：
 *   GUI 活跃回合文本走 HTTP SSE（SessionMessageService.ts:212 `publishToBus:false`；
 *   messageThunk.ts:865-889），**不经 SessionStreamBus**——因此 SSE 停摆/写孤儿消息时
 *   不产生 dirty，`FinalReplyReconciler` 的 dirty 驱动对活跃回合失明；即使有 dirty，
 *   连续 busy 下 `probeKernelBusyNearRealTime` 恒 running=true ⇒ 永久 defer。
 *
 * 本模块提供**只追加/更新、绝不 REPLACE** 的内容级合并：
 *   - `planStallMerge`：纯函数，以 block id（= 核 part id 派生，`deriveBlockId` 同源）为键，
 *     选出与 live 消息 block 有交集的 snapshot assistant（当前回合，优先最后一条），返回
 *     动作计划（缺失追加 / 陈旧非流式更新 / streaming 跳过 / 无交集 no-op）。
 *   - `runStallMerge`：薄适配器（Redux thunk）——`dbService.fetchMessages(topicId)` 取核真值，
 *     用 store 现成 action（upsertOneBlock / updateOneBlock / messages updateMessage）执行计划。
 *
 * 硬约束（no-clobber）：
 *   - 绝不调用 `loadAgentSessionMessagesThunk` / `messagesReceived`（REPLACE 路径）；
 *   - 只对「已存在的活动 assistant 消息」做追加，不新建消息、不删除 block；
 *   - 已 streaming / processing / pending 的 live 块一律跳过（绝不覆盖正在流式的块）；
 *   - 追加仅补齐 live 消息缺失的 block（按 snapshot 顺序插入正确位次），幂等。
 *
 * 纪律：纯函数无 I/O、无 React（jsdom `renderer` project 红先证）；重依赖（db/store/actions）
 * 全部在 thunk 内动态 import，保证纯函数模块可被轻量单测导入。
 */

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { blockTextLength, isInFlightBlockStatus, toolCallIdentity, usesTextContent } from './projectionReducer'
import type { AppDispatch, RootState } from '@renderer/store'

/** 单个合并动作（append = 补齐缺失块；update = 用更长的 snapshot 内容刷新陈旧块）。 */
export interface StallMergeAction {
  /** 动作类别。 */
  kind: 'append' | 'update'
  /** 目标 block id（核 part id 派生）。 */
  blockId: string
  /** append 携带的 snapshot 块实体（update 时为 undefined）。 */
  block?: MessageBlock
  /** update 的字段补丁（content/updatedAt；append 时为 undefined）。 */
  changes?: Partial<MessageBlock>
  /** append 插入位置（相对 plan 时 liveMessage.blocks 的位次）。 */
  position: number
}

/** 合并计划（targetMessageId = 命中的 snapshot 回合消息 id；无交集/无 live 时为 null）。 */
export interface StallMergePlan {
  targetMessageId: string | null
  actions: StallMergeAction[]
  appended: number
  updated: number
}

export interface StallMergeResult {
  attempted: boolean
  appended: number
  updated: number
}

const EMPTY_PLAN: StallMergePlan = { targetMessageId: null, actions: [], appended: 0, updated: 0 }

// SR3（2026-12-10，INV-6）：块谓词（在飞态 / 文本块 / 文本长度 / tool 调用身份）统一由
// `projectionReducer` 单点提供，消除与快照归约路径的漂移。

function resolveMessageBlockIds(message: Message, blocksByMessageId: Map<string, string[]>): string[] {
  const own = Array.isArray(message.blocks) ? message.blocks : []
  if (own.length > 0) return own
  return blocksByMessageId.get(message.id) ?? []
}

// tool 调用身份判定（D3）由 `projectionReducer.toolCallIdentity` 单点提供（INV-6 单源）。

/**
 * 纯函数：计算停滞合并计划（add-only / 幂等 / 无交集 no-op）。
 *
 * 选择规则：从 snapshot 消息尾部向前，取**最后一条**与 live 消息 block 有交集的 assistant
 * （即当前回合；优先最后一条）。对命中回合的 block 序列，以 live 现有 block 的顺序为基准：
 * - 缺失块 → append（按 snapshot 相对顺序插到前一 snapshot 块之后）；
 * - 已存在且 live 非在飞、snapshot 文本更长 → update（仅 content/updatedAt）；
 * - 已存在但在飞（streaming/processing/pending）→ 跳过；
 * - 永不删除任何 block/message。
 */
export function planStallMerge(
  snapshotMessages: Message[],
  snapshotBlocks: MessageBlock[],
  liveMessage: Message | null,
  liveBlocks: MessageBlock[]
): StallMergePlan {
  if (!liveMessage) return EMPTY_PLAN
  const liveBlockIds = Array.isArray(liveMessage.blocks) ? liveMessage.blocks : []
  if (liveBlockIds.length === 0) return EMPTY_PLAN

  const snapshotBlockById = new Map<string, MessageBlock>()
  const blocksByMessageId = new Map<string, string[]>()
  for (const block of snapshotBlocks) {
    if (!block || !block.id) continue
    snapshotBlockById.set(block.id, block)
    const messageId = (block as { messageId?: string }).messageId
    if (!messageId) continue
    const list = blocksByMessageId.get(messageId) ?? []
    list.push(block.id)
    blocksByMessageId.set(messageId, list)
  }

  const liveIdSet = new Set(liveBlockIds)
  const liveBlockById = new Map<string, MessageBlock>()
  for (const block of liveBlocks) {
    if (block && block.id) liveBlockById.set(block.id, block)
  }
  // D3：live 已存在的 tool call 身份集合（旧核/身份缺失下 uuid 与派生 id 混用去重）。
  const liveToolIdentities = new Set<string>()
  for (const block of liveBlocks) {
    const identity = toolCallIdentity(block)
    if (identity) liveToolIdentities.add(identity)
  }

  // 选当前回合 snapshot assistant：从尾部找第一条 block 与 live 有交集者。
  let target: Message | null = null
  for (let i = snapshotMessages.length - 1; i >= 0; i--) {
    const candidate = snapshotMessages[i]
    if (!candidate || candidate.role !== 'assistant') continue
    const ids = resolveMessageBlockIds(candidate, blocksByMessageId)
    if (ids.some((id) => liveIdSet.has(id))) {
      target = candidate
      break
    }
  }
  if (!target) return EMPTY_PLAN

  const snapshotIds = resolveMessageBlockIds(target, blocksByMessageId)
  const working = [...liveBlockIds]
  const actions: StallMergeAction[] = []
  let previousPresentIndex = -1
  let appended = 0
  let updated = 0

  for (const blockId of snapshotIds) {
    if (!blockId) continue
    const snapshotBlock = snapshotBlockById.get(blockId)
    if (!snapshotBlock) continue
    const existingIndex = working.indexOf(blockId)

    if (existingIndex >= 0) {
      previousPresentIndex = existingIndex
      const liveBlock = liveBlockById.get(blockId)
      if (!liveBlock) continue
      if (isInFlightBlockStatus(liveBlock.status)) continue // 绝不 clobber 正在流式的块
      if (!usesTextContent(liveBlock) || !usesTextContent(snapshotBlock)) continue
      if (blockTextLength(snapshotBlock) <= blockTextLength(liveBlock)) continue
      const snapshotContent = (snapshotBlock as { content?: unknown }).content
      if (typeof snapshotContent !== 'string') continue
      const changes: Partial<MessageBlock> = { content: snapshotContent } as Partial<MessageBlock>
      if (snapshotBlock.updatedAt) {
        ;(changes as { updatedAt?: string }).updatedAt = snapshotBlock.updatedAt
      }
      actions.push({ kind: 'update', blockId, changes, position: existingIndex })
      updated += 1
    } else {
      // 2026-12-10 回合重放修复（变更档 20261210_模块8_回合重放与重复渲染修复.md）：
      // 缺失块之前若**尚无任何已 present 的快照块**（previousPresentIndex < 0），该块位于
      // 当前 live 已呈现序列之前，属更早回合——kernel 历史构造器把两 user 消息之间的连续
      // assistant 合并为一条、blocks 顺序拼接（EurekaAgentService.ts:3607）；新 prompt 尚未
      // 落入快照时，合并回合的当前 assistant 会把旧回合块排在当前回合块之前。修前此处以
      // insertAt=0 头部前插 ⇒ 人类所见「上回合大量内容闪到本次回复之上」，且停滞重跑重复
      // 前插 ⇒ 重复渲染。纪律：只允许在首个已 present 块之后追加连续后继缺失块。
      if (previousPresentIndex < 0) continue
      // D3 守卫：tool 块若 live 已存在同一调用身份（callID），跳过追加（防旧核/身份缺失路径
      // 下 uuid 与派生 id 混用产生同内容两块）。非 tool 块不受影响。
      const snapshotToolIdentity = toolCallIdentity(snapshotBlock)
      if (snapshotToolIdentity && liveToolIdentities.has(snapshotToolIdentity)) continue
      const insertAt = previousPresentIndex + 1
      actions.push({ kind: 'append', blockId, block: snapshotBlock, position: insertAt })
      working.splice(insertAt, 0, blockId)
      previousPresentIndex = insertAt
      appended += 1
    }
  }

  if (actions.length === 0) {
    // 命中当前回合但无需动作（全部已存在 / 在飞 / tool 身份已去重）⇒ 保留 target 标识、空动作。
    return { targetMessageId: target.id, actions: [], appended: 0, updated: 0 }
  }
  return { targetMessageId: target.id, actions, appended, updated }
}

/**
 * 薄适配器（Redux thunk）：拉取核真值快照并执行停滞合并计划（add-only，绝不 REPLACE）。
 *
 * - 取数：`dbService.fetchMessages(topicId)`（= AgentMessage_GetHistory 核真值，与
 *   `loadAgentSessionMessagesThunk` 同源），只读消费 messages/blocks；
 * - 选区：store 中**最后一条带 block 的 assistant** 作为 live 消息（不新建消息）；
 * - 应用：缺失块 upsertOneBlock（messageId 归一到 live 消息）+ 单次 updateMessage 写入
 *   `blocks`（live 原序 + 追加）；陈旧块 updateOneBlock（只改 content/updatedAt）。
 */
export const runStallMerge =
  (sessionId: string) =>
  async (
    dispatch: AppDispatch,
    getState: () => Pick<RootState, 'messages' | 'messageBlocks'>
  ): Promise<StallMergeResult> => {
    const [{ dbService }, { upsertOneBlock, updateOneBlock }, { newMessagesActions }, { buildAgentSessionTopicId }] =
      await Promise.all([
        import('@renderer/services/db'),
        import('@renderer/store/messageBlock'),
        import('@renderer/store/newMessage'),
        import('@renderer/utils/agentSession')
      ])

    const topicId = buildAgentSessionTopicId(sessionId)
    const snapshot = await dbService.fetchMessages(topicId)
    const snapshotMessages = Array.isArray(snapshot.messages) ? snapshot.messages : []
    const snapshotBlocks = Array.isArray(snapshot.blocks) ? snapshot.blocks : []

    const state = getState()
    const messagesState = state.messages
    const blockState = state.messageBlocks
    const ids = messagesState?.messageIdsByTopic?.[topicId] ?? []

    let liveMessage: Message | null = null
    for (let i = ids.length - 1; i >= 0; i--) {
      const candidate = messagesState?.entities?.[ids[i]]
      if (candidate && candidate.role === 'assistant' && (candidate.blocks?.length ?? 0) > 0) {
        liveMessage = candidate
        break
      }
    }
    if (!liveMessage) return { attempted: true, appended: 0, updated: 0 }

    const liveBlockIds = Array.isArray(liveMessage.blocks) ? liveMessage.blocks : []
    const liveBlocks = liveBlockIds
      .map((id) => blockState?.entities?.[id])
      .filter((block): block is MessageBlock => Boolean(block))

    const plan = planStallMerge(snapshotMessages, snapshotBlocks, liveMessage, liveBlocks)
    if (plan.actions.length === 0) return { attempted: true, appended: 0, updated: 0 }

    const finalBlocks = [...liveBlockIds]
    let appended = 0
    let updated = 0
    for (const action of plan.actions) {
      if (action.kind === 'append' && action.block) {
        dispatch(upsertOneBlock({ ...action.block, messageId: liveMessage.id }))
        const position = Math.max(0, Math.min(action.position, finalBlocks.length))
        if (!finalBlocks.includes(action.blockId)) {
          finalBlocks.splice(position, 0, action.blockId)
          appended += 1
        }
      } else if (action.kind === 'update' && action.changes) {
        dispatch(updateOneBlock({ id: action.blockId, changes: action.changes }))
        updated += 1
      }
    }

    if (appended > 0) {
      dispatch(
        newMessagesActions.updateMessage({
          topicId,
          messageId: liveMessage.id,
          updates: { blocks: finalBlocks }
        })
      )
    }

    return { attempted: true, appended, updated }
  }
