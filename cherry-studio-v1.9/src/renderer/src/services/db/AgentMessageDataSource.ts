/**
 * @deprecated Scheduled for removal in v2.0.0
 * --------------------------------------------------------------------------
 * ⚠️ NOTICE: V2 DATA&UI REFACTORING (by 0xfullex)
 * --------------------------------------------------------------------------
 * STOP: Feature PRs affecting this file are currently BLOCKED.
 * Only critical bug fixes are accepted during this migration phase.
 *
 * This file is being refactored to v2 standards.
 * Any non-critical changes will conflict with the ongoing work.
 *
 * 🔗 Context & Status:
 * - Contribution Hold: https://github.com/CherryHQ/cherry-studio/issues/10954
 * - v2 Refactor PR   : https://github.com/CherryHQ/cherry-studio/pull/10162
 * --------------------------------------------------------------------------
 */
import { loggerService } from '@logger'
import db, { type KernelMessageMapRow } from '@renderer/databases'
import store from '@renderer/store'
import type { AgentPersistedMessage } from '@renderer/types/agent'
import type { Message, MessageBlock, SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { IpcChannel } from '@shared/IpcChannel'
import { throttle } from 'lodash'
import { LRUCache } from 'lru-cache'

import { isUpcProjectionEnabled } from '../../utils/featureFlags'

import { SessionHistoryFetchGate } from './sessionHistoryFetchGate'
import type { MessageDataSource } from './types'
import { extractSessionId } from './types'

const logger = loggerService.withContext('AgentMessageDataSource')

// ===== E3 止血（2026-09-27，T9-B.2）：GetHistory 三值信封消费 ======================
// 「取不到」（unavailable）绝不进入 REPLACE 链——fetchMessages 以 HistoryUnavailableError
// 显式拒绝，由 loadAgentSessionMessagesThunk 转 markHistoryUnavailable 置标记，
// 本地 messageIdsByTopic/entities 逐字节不动（断点 B-6/B-7）。
// 与 main 侧 GetHistoryResult（EurekaAgentService.ts）结构同构（跨进程边界类型镜像）。
// 变更档：.trae/documents/20260927_模块0_E3会话召回止血三值.md
export type HistoryUnavailableReason =
  | 'mapping-missing'
  | 'kernel-unreachable'
  | 'fetch-error'
  | 'ipc-error'
  | 'session-gone'

const HISTORY_UNAVAILABLE_REASONS: readonly HistoryUnavailableReason[] = [
  'mapping-missing',
  'kernel-unreachable',
  'fetch-error',
  'ipc-error',
  'session-gone'
]

export class HistoryUnavailableError extends Error {
  readonly reason: HistoryUnavailableReason

  constructor(reason: HistoryUnavailableReason, message?: string) {
    super(message ?? `Agent session history unavailable: ${reason}`)
    this.name = 'HistoryUnavailableError'
    this.reason = reason
  }
}

// ===== T9-B.4 UPC ③：kernel_message_map 双轨对账桥 I/O ==============================
// 变更档：.trae/documents/20260927_模块0_UPC双路接入与rekey.md §二-④。
// 写侧 = BlockManager rekey 执行器（live stub 绑定核 record.id 时落行）；
// 读侧 = fetchMessages 历史 REPLACE 点对账（map 命中且 roundMessageId ∈ 历史集 →
// 丢弃本地 stub 同物去重；未命中 → 保留本地，融合裁决「未命中保留本地」fail-open）。

/** 写入/更新一条 stub uuid ↔ 核 id ↔ round_* 映射（主键 cherryMessageId 幂等）。 */
export async function upsertKernelMessageMap(row: KernelMessageMapRow): Promise<void> {
  await db.kernel_message_map.put(row)
}

/** 按 cherry（live stub）消息 id 查映射；未命中 → undefined（调用方按保留本地处理）。 */
export async function findKernelMessageMapByCherryId(
  cherryMessageId: string
): Promise<KernelMessageMapRow | undefined> {
  return await db.kernel_message_map.get(cherryMessageId)
}

/** main 侧 GetHistoryResult 的跨进程结构镜像（类型源 = EurekaAgentService.ts） */
type GetHistoryEnvelope = {
  status: 'ok' | 'confirmed-empty' | 'unavailable'
  messages: AgentPersistedMessage[]
  reason?: string
  /**
   * F20 RT / D2（2026-10-12，Track M 契约）：GetHistory 时核运行态透传——
   * running=true ⇒ 消费方（loadAgentSessionMessagesThunk）busy 回放（置 loading + 复位
   * exchangeGuard）。additive optional：旧载荷缺字段 ⇒ undefined ⇒ 不触发回放（不毒化）。
   */
  running?: boolean
  /**
   * P2 投影鲁棒化（2026-12-10）：快照权威投影版本（核 per-aggregate seq 水位）。
   * additive optional：旧载荷缺字段 ⇒ undefined ⇒ 版本门降级为 legacy（不阻断），
   * 但 turnId 分组 / 差集归约 / 非盲 REPLACE 仍生效。
   */
  projectionSeq?: number
  /**
   * 2026-12-11 上下文小水杯：核会话 id（history 信封下发；供实时压缩状态订阅）。
   * additive optional：旧载荷缺省 ⇒ undefined（不触发压缩纪元查询）。
   */
  kernelSessionId?: string
  /** 2026-12-11：最近一次压缩边界 seq（= 核 `operation.upto_seq`；缺失 ⇒ undefined）。 */
  lastCompactedSeq?: number
  /** 2026-12-11：最近一次压缩完成时间（ms；seq 缺失时的时间戳兜底）。 */
  lastCompactedAt?: number
  /** 2026-12-11：后端报告历史已压缩（边界可能不可判定）。 */
  hasAppliedCompaction?: boolean
}

/** fetchMessages 返回的快照形状（与 GetHistory 信封消费后的结构同构）。 */
export interface AgentSessionHistorySnapshot {
  messages: Message[]
  blocks: MessageBlock[]
  running?: boolean
  projectionSeq?: number
  kernelSessionId?: string
  lastCompactedSeq?: number
  lastCompactedAt?: number
  hasAppliedCompaction?: boolean
}

/**
 * 快照变化摘要（gate 的退避重置判据）：消息数/块数/末条消息关键字段/运行态/投影版本。
 * 仅用于检测「有无变化」，不承载业务语义。
 */
const sessionHistorySnapshotSignature = (snapshot: AgentSessionHistorySnapshot): string => {
  const messages = Array.isArray(snapshot.messages) ? snapshot.messages : []
  const blocks = Array.isArray(snapshot.blocks) ? snapshot.blocks : []
  const last = messages.length > 0 ? (messages[messages.length - 1] as Message & { updatedAt?: string }) : undefined
  return [
    messages.length,
    blocks.length,
    last?.id ?? '',
    last?.createdAt ?? '',
    last?.updatedAt ?? '',
    last?.status ?? '',
    last?.blocks?.length ?? 0,
    snapshot.running === true ? '1' : '0',
    snapshot.projectionSeq ?? '',
    snapshot.kernelSessionId ?? '',
    snapshot.lastCompactedSeq ?? '',
    snapshot.hasAppliedCompaction === true ? '1' : '0'
  ].join('|')
}

// ===== F19 R1（2026-10-06）：SUBAGENT 去重胜者选择——「最新终态优先」 ====================
// 变更档：.trae/documents/20261006_模块0_F19R1去重胜者最新终态优先.md
// e6c 实证（test_reports/f19_live/e6c_v43_dedup.json）：同 childSessionId 下新鲜
// done 块被陈旧 failed 块（flag off 期 uuid 存量 / 历史承载同 id 块）压在主视图外
// ——E4 的「先附着（最旧）胜者」把陈旧失败态留在视口（一般视口「委派异常」文案
// 真实来源）。胜者序（确定性全序，防 flapping）：
//   ① 终态新鲜度：done/success（核侧/覆盖收敛终态）> 无终态（unknown/restored
//      第三态与 writing/pending 等进行中）> failed/error（陈旧失败态载体，含
//      E1 前以 FAILED 作「未判定」载体的假失败存量）；
//   ② 同级 → 较新消息承载者优先（message createdAt；承载消息不在本批历史时
//      回退 block.createdAt——委派开始时间作承载新近度代理）；
//   ③ 再平手 → block id 字典序升序（确定性收口）。
// E4 既有性质保持：flag 无关确定性键、首挂载幂等、confirmed-empty REPLACE、
// 策略 B「权威宿主=历史消息」剥离语义——本策略仅决定「同 childSessionId / 同 id
// 多候选谁胜出」，不改变宿主权威方向（同 id 双源仅当挑战者层级严格更高才夺位）。

/** SUBAGENT 块候选的终态新鲜度层级（越大越优先：done/success=2 > 无终态=1 > failed/error=0） */
function subagentTerminalTier(status: MessageBlock['status'] | undefined): number {
  switch (status) {
    case MessageBlockStatus.DONE:
    case MessageBlockStatus.SUCCESS:
      return 2
    case MessageBlockStatus.FAILED:
    case MessageBlockStatus.ERROR:
      return 0
    default:
      return 1
  }
}

/** F21 R15 Lane F：块/消息 createdAt 解析（无效/缺失 ⇒ undefined；归并/覆盖判据的 fail-open 边界）。 */
function parseBlockTimeMs(value: unknown): number | undefined {
  if (typeof value !== 'string' || value.length === 0) return undefined
  const t = Date.parse(value)
  return Number.isFinite(t) ? t : undefined
}

/**
 * 同 childSessionId 两候选择胜（F2 面）。确定性全序（层级 → 承载新近度 → id 字典序），
 * 与迭代顺序无关；`carrierTime` = 承载消息新近度（message createdAt，缺省回退块自身）。
 */
function pickSubagentWinner(
  a: MessageBlock,
  b: MessageBlock,
  carrierTime: (block: MessageBlock) => number
): MessageBlock {
  const tierDiff = subagentTerminalTier(a.status) - subagentTerminalTier(b.status)
  if (tierDiff !== 0) return tierDiff > 0 ? a : b
  const timeDiff = carrierTime(a) - carrierTime(b)
  if (timeDiff !== 0) return timeDiff > 0 ? a : b
  return a.id <= b.id ? a : b
}

/**
 * Streaming message cache to track messages being streamed
 * Key: messageId, Value: { message, blocks, isComplete }
 */
const streamingMessageCache = new LRUCache<
  string,
  {
    message: Message
    blocks: MessageBlock[]
    isComplete: boolean
    sessionId: string
    agentSessionId?: string
  }
>({
  max: 100,
  ttl: 1000 * 60 * 5 // 5 minutes
})

/**
 * Throttled persisters for each message to batch updates during streaming
 */
const messagePersistThrottlers = new LRUCache<string, ReturnType<typeof throttle>>({
  max: 100,
  ttl: 1000 * 60 * 5,
  dispose: (throttler) => {
    throttler.cancel()
  }
})

/**
 * IPC-based implementation of MessageDataSource
 * Handles agent session messages through backend communication
 */
export class AgentMessageDataSource implements MessageDataSource {
  // ============ Helper Methods ============

  /**
   * Get or create a throttled persister for a message
   */
  private getMessagePersister(messageId: string): ReturnType<typeof throttle> {
    if (!messagePersistThrottlers.has(messageId)) {
      const persister = throttle(async () => {
        const cached = streamingMessageCache.get(messageId)
        if (!cached) return

        // 已停止向主进程写入消息副本（完全依赖 opencode 持久化）。
        // 内存缓存仅服务于当前会话流式显示；刷新后历史一律从 opencode 拉取。
        logger.debug(`Agent message ${messageId} kept in memory cache (no backend persistence)`, {
          sessionId: cached.sessionId,
          isComplete: cached.isComplete
        })
      }, 500)

      messagePersistThrottlers.set(messageId, persister)
    }

    return messagePersistThrottlers.get(messageId)!
  }

  /**
   * Check if a message is in streaming state based on status
   */
  private isMessageStreaming(message: Partial<Message>): boolean {
    return message.status?.includes('ing') ?? false
  }

  /**
   * Clean up resources for a message
   */
  private cleanupMessage(messageId: string): void {
    streamingMessageCache.delete(messageId)
    const throttler = messagePersistThrottlers.get(messageId)
    if (throttler) {
      throttler.cancel()
      messagePersistThrottlers.delete(messageId)
    }
  }

  private mergeBlockUpdates(existingBlocks: MessageBlock[], updates: MessageBlock[]): MessageBlock[] {
    if (existingBlocks.length === 0) {
      return [...updates]
    }

    const existingById = new Map(existingBlocks.map((block) => [block.id, block]))

    for (const update of updates) {
      if (!update?.id) {
        continue
      }
      existingById.set(update.id, update)
    }

    const merged: MessageBlock[] = []

    for (const original of existingBlocks) {
      const updated = existingById.get(original.id)
      if (updated) {
        merged.push(updated)
        existingById.delete(original.id)
      }
    }

    for (const update of updates) {
      if (!update?.id) {
        continue
      }
      if (!merged.some((block) => block.id === update.id)) {
        merged.push(update)
      }
    }

    return merged
  }

  // ============ Read Operations ============

  private readonly historyFetchGate = new SessionHistoryFetchGate<AgentSessionHistorySnapshot>()

  /**
   * 会话历史取数（2026-12-18，GetHistory 2s 自激修复）：
   * - `forceReload === false`（轮询语义，集群树 running 刷新）：经会话级 gate 单飞 + 最小间隔 +
   *   无变化指数退避；冷却期内返回上次快照（不重复 IPC）。
   * - `forceReload === true | undefined`（权威快照/显式强制语义）：绕过冷却强制取新，
   *   保持既有 AgentMessageDataSource 每次调用都向核取数的语义（三值/错误可重试不变），
   *   但仍共享在途单飞。
   */
  async fetchMessages(topicId: string, forceReload?: boolean): Promise<AgentSessionHistorySnapshot> {
    const sessionId = extractSessionId(topicId)
    const gateKey = sessionId || topicId
    return this.historyFetchGate.fetch(gateKey, () => this.fetchMessagesFresh(topicId), {
      force: forceReload !== false,
      signature: sessionHistorySnapshotSignature
    })
  }

  private async fetchMessagesFresh(topicId: string): Promise<AgentSessionHistorySnapshot> {
    try {
      const sessionId = extractSessionId(topicId)

      if (!window.electron?.ipcRenderer) {
        logger.warn('IPC renderer not available')
        // E3 止血：不再以 {[],[]} 冒充真空——「取不到」必须显式拒绝
        throw new HistoryUnavailableError('ipc-error')
      }

      // Fetch from agent backend（E3 止血：返回值已信封化为三值形态）
      const raw: unknown = await window.electron.ipcRenderer.invoke(IpcChannel.AgentMessage_GetHistory, { sessionId })

      let historicalMessages: AgentPersistedMessage[]
      // F20 RT / D2：信封 running（缺省 undefined = 旧载荷/未部署 Track M ⇒ 不触发回放）
      let kernelRunning: boolean | undefined
      // P2：快照投影版本（缺省 undefined = 旧载荷/P1 未落地 ⇒ 版本门 legacy 降级）
      let kernelProjectionSeq: number | undefined
      // 2026-12-11 上下文小水杯：核会话 id + 压缩纪元（缺省 = 旧载荷，不触发纪元）
      let kernelSessionId: string | undefined
      let kernelLastCompactedSeq: number | undefined
      let kernelLastCompactedAt: number | undefined
      let kernelHasAppliedCompaction: boolean | undefined
      if (Array.isArray(raw)) {
        // 过渡期双判：旧 main 裸数组形态按既有数组路径兼容
        historicalMessages = raw
      } else if (raw && typeof raw === 'object' && typeof (raw as GetHistoryEnvelope).status === 'string') {
        const envelope = raw as GetHistoryEnvelope
        if (envelope.status === 'unavailable') {
          const reason: HistoryUnavailableReason = HISTORY_UNAVAILABLE_REASONS.includes(
            envelope.reason as HistoryUnavailableReason
          )
            ? (envelope.reason as HistoryUnavailableReason)
            : 'ipc-error'
          logger.warn('Agent session history unavailable', { sessionId, reason })
          throw new HistoryUnavailableError(reason)
        }
        // ok / confirmed-empty：权威源，允许下游 REPLACE（confirmed-empty = 确证无消息，可收敛）
        historicalMessages = Array.isArray(envelope.messages) ? envelope.messages : []
        kernelRunning = envelope.running === true ? true : undefined
        kernelProjectionSeq =
          typeof envelope.projectionSeq === 'number' && Number.isFinite(envelope.projectionSeq)
            ? envelope.projectionSeq
            : undefined
        kernelSessionId =
          typeof envelope.kernelSessionId === 'string' && envelope.kernelSessionId.length > 0
            ? envelope.kernelSessionId
            : undefined
        kernelLastCompactedSeq =
          typeof envelope.lastCompactedSeq === 'number' &&
          Number.isFinite(envelope.lastCompactedSeq) &&
          envelope.lastCompactedSeq >= 0
            ? envelope.lastCompactedSeq
            : undefined
        kernelLastCompactedAt =
          typeof envelope.lastCompactedAt === 'number' &&
          Number.isFinite(envelope.lastCompactedAt) &&
          envelope.lastCompactedAt > 0
            ? envelope.lastCompactedAt
            : undefined
        kernelHasAppliedCompaction = envelope.hasAppliedCompaction === true ? true : undefined
      } else {
        // 非法载荷（null/undefined/非信封非数组）——不冒充真空
        logger.warn('Agent history IPC payload malformed', { sessionId })
        throw new HistoryUnavailableError('ipc-error')
      }

      const messages: Message[] = []
      const blocks: MessageBlock[] = []

      for (const persistedMsg of historicalMessages) {
        if (persistedMsg?.message) {
          messages.push(persistedMsg.message)
          if (persistedMsg.blocks && persistedMsg.blocks.length > 0) {
            blocks.push(...persistedMsg.blocks)
          }
        }
      }

      // ---- S2-b「委派显式展示」SUBAGENT block 本地还原 ---------------------------
      // SUBAGENT block 是 L0 Python 桥接注入的合成事件（subagent-start/finish），
      // 内核消息记录中无对应数据，内核重建后必然丢失——这是「完全依赖 opencode」
      // 原则的唯一例外，实时流已将其落库到本地 Dexie message_blocks 表，此处取回。
      // 策略 A：按 messageId 精确匹配（仅当实时流 assistantMsgId 恰等于内核重建
      // 消息 id 时命中；实际两者不一致——Cherry uuid vs opencode record.id，通常为空）
      // 策略 B（fallback）：按 metadata.topicId 取回本 topic 的 SUBAGENT blocks，
      // 附加到最后一条 assistant 消息的 blocks 数组末尾。
      // F19 R1（2026-10-06）：childSessionId 落选候选登记——胜者换人后 keptLocal
      // 对同 child 的陈旧块引用若不剥离，V4.3「同 childSessionId 引用数==1」将随
      // 胜者换人而回退（策略 B 消费，见 kernel_message_map 对账段）。
      const droppedSubagentBlockIds = new Set<string>()

      try {
        const messageIds = messages.map((m) => m.id)
        const messageIdSet = new Set(messageIds)

        const messageIdMatched = (await db.message_blocks.where('messageId').anyOf(messageIds).toArray()).filter(
          (b) => b.type === MessageBlockType.SUBAGENT
        )
        const topicMatched = (await db.message_blocks.toArray()).filter(
          (b) => b.type === MessageBlockType.SUBAGENT && b.metadata?.topicId === topicId
        )

        const seen = new Set<string>()
        const subagentBlocks: MessageBlock[] = []
        for (const block of [...messageIdMatched, ...topicMatched]) {
          if (seen.has(block.id)) continue
          seen.add(block.id)
          subagentBlocks.push(block)
        }

        // F19 E4 / 4.1（N-1 修，2026-10-05）：childSessionId 语义去重（存量兜底，
        // flag 无关）——flag off 期同 childSessionId 两次 start 产生的 uuid 双块
        //（create.ts 旧行为）在此收敛为一块，防同一委派渲染两次。
        // F19 R1（2026-10-06）：胜者从「createdAt 升序保首（最旧）」改为「最新终态
        // 优先」（pickSubagentWinner：终态层级 → 较新承载者 → id 字典序）——陈旧
        // failed 存量块不再遮蔽新鲜 done 终态块（e6c 产品级发现 #3，一般视口
        // 「委派异常」文案来源）。无 childSessionId 的块不受此去重影响（fail-open）。
        const messageCreatedAtById = new Map(messages.map((m) => [m.id, new Date(m.createdAt).getTime()]))
        // 承载消息新近度：承载消息在本批历史 ⇒ message createdAt；否则回退块自身
        // createdAt（委派开始时间作承载新近度代理——承载消息不在本批历史时无其
        // 他可复算信号，fail-open 不猜）
        const carrierTime = (block: MessageBlock): number =>
          messageCreatedAtById.get(block.messageId) ?? new Date(block.createdAt).getTime()
        const timeOrderedSubagentBlocks = [...subagentBlocks].sort(
          (a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime()
        )
        const childSessionWinner = new Map<string, MessageBlock>()
        const dedupedSubagentBlocks: MessageBlock[] = []
        for (const block of timeOrderedSubagentBlocks) {
          const childId = (block as SubagentMessageBlock).childSessionId
          if (!childId) {
            dedupedSubagentBlocks.push(block)
            continue
          }
          const currentWinner = childSessionWinner.get(childId)
          if (!currentWinner) {
            childSessionWinner.set(childId, block)
            dedupedSubagentBlocks.push(block)
            continue
          }
          const winner = pickSubagentWinner(currentWinner, block, carrierTime)
          const loser = winner === currentWinner ? block : currentWinner
          childSessionWinner.set(childId, winner)
          // 胜者占败者槽位（输出仍按 createdAt 升序稳定）
          dedupedSubagentBlocks[dedupedSubagentBlocks.indexOf(loser)] = winner
          droppedSubagentBlockIds.add(loser.id)
        }

        if (dedupedSubagentBlocks.length > 0) {
          const messagesById = new Map(messages.map((m) => [m.id, m]))
          // 按创建时间正序排列的 assistant 消息（合并回合后：一个回合一条消息）
          const assistantMessages = messages.filter((m) => m.role === 'assistant')
          const existingBlockIds = new Set(blocks.map((b) => b.id))
          const blockIdsByMessage = new Map<string, string[]>()
          // 附加目标按 SUBAGENT 创建时间就近匹配（而非统一末条）：委派块回到
          // 它所在回合的 assistant 消息上，保持与实时流的顺序一致
          const timeOrdered = [...assistantMessages].sort(
            (a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime()
          )

          // F19 E4 / 4.1（N-1 修，2026-10-05）：全局已挂载引用集——历史消息 blocks
          // 引用并集 + 本循环附加记账。任一 block id 已被任何消息引用 ⇒ 已有宿主，
          // 跳过附加（修前仅对目标消息自身 currentSet 查重 ⇒ 同块可挂两条消息；
          // 回退附加路径一并纳入同一去重面）。
          const referencedBlockIds = new Set<string>()
          for (const m of messages) {
            for (const bid of m.blocks ?? []) referencedBlockIds.add(bid)
          }
          // F19 R1（F1 面）：历史已承载块对象索引（同 id 夺位比较用；此位置 blocks
          // 仅含历史载荷——附加推入发生在本循环后段）
          const hostedBlockById = new Map(blocks.map((b) => [b.id, b]))

          for (const block of dedupedSubagentBlocks) {
            if (referencedBlockIds.has(block.id)) {
              // 已有宿主（历史消息携带或本循环早先附加）——不重复挂载。
              // F19 R1（F1 面，2026-10-06）：同 id 双源仅当挑战者终态层级**严格更高**
              // （如 Dexie 覆盖收敛 done vs 历史承载 stale failed）才夺位——替换扁平
              // blocks 中同 id 块对象（消息引用按 id 不变，V4.3 引用计数不受影响）；
              // 同级/低级挑战保持 E4 首附着语义恒等（id 既同，字典序退化，层级即语义）。
              const hostedBlock = hostedBlockById.get(block.id)
              if (
                hostedBlock &&
                hostedBlock !== block &&
                subagentTerminalTier(block.status) > subagentTerminalTier(hostedBlock.status)
              ) {
                const hostedIndex = blocks.indexOf(hostedBlock)
                if (hostedIndex >= 0) {
                  blocks[hostedIndex] = block
                  hostedBlockById.set(block.id, block)
                  logger.debug('SUBAGENT block displaced by fresher terminal state', {
                    topicId,
                    blockId: block.id,
                    hostedStatus: hostedBlock.status,
                    winnerStatus: block.status
                  })
                }
              }
              continue
            }
            let targetMessageId: string | null = null
            if (messageIdSet.has(block.messageId)) {
              targetMessageId = block.messageId
            } else {
              // createdAt 早于（或等于）委派块时间的最近一条 assistant 消息
              const blockTime = new Date(block.createdAt).getTime()
              const best = timeOrdered.filter((m) => new Date(m.createdAt).getTime() <= blockTime).at(-1)
              targetMessageId = best?.id ?? timeOrdered.at(-1)?.id ?? null
            }
            if (!targetMessageId) {
              logger.warn('SUBAGENT block skipped: no matching or fallback assistant message', {
                topicId,
                blockId: block.id,
                messageId: block.messageId
              })
              continue
            }
            if (!blockIdsByMessage.has(targetMessageId)) {
              blockIdsByMessage.set(targetMessageId, [])
            }
            blockIdsByMessage.get(targetMessageId)!.push(block.id)
            // F19 E4 / 4.1：附加记账进全局引用集（同一次 fetch 内同块只挂一条消息）
            referencedBlockIds.add(block.id)
            if (!existingBlockIds.has(block.id)) {
              blocks.push(block)
              existingBlockIds.add(block.id)
            }
          }

          for (const [messageId, blockIds] of blockIdsByMessage) {
            const message = messagesById.get(messageId)
            if (!message) continue
            const current = message.blocks ?? []
            const currentSet = new Set(current)
            const toAppend = blockIds.filter((id) => !currentSet.has(id))
            if (toAppend.length > 0) {
              // 按 createdAt 插入正确位置（而非追加到末尾）：内核重建的块本身
              // 已按 orderedParts 保序（text/tool 交错），SUBAGENT 若永远垫底，
              // 折叠后即出现「工具组置顶 → 语言输出 → 治理块」的分层。委派块
              // 回到它在回合时间线中的位置，与实时流的顺序一致。
              const allBlockIds = [...current, ...toAppend]
              const timeById = new Map<string, number>()
              for (const b of blocks) {
                if (allBlockIds.includes(b.id)) {
                  timeById.set(b.id, new Date(b.createdAt).getTime())
                }
              }
              message.blocks = allBlockIds.sort((a, b) => (timeById.get(a) ?? 0) - (timeById.get(b) ?? 0))
            }
          }
        }
      } catch (error) {
        logger.warn('Failed to load local SUBAGENT blocks for agent session', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }

      // ---- T9-B.4 UPC ③：kernel_message_map 双轨对账桥（历史 REPLACE 点）----------
      // 本地 topic 消息未被历史覆盖时：map 命中且 roundMessageId ∈ 历史集 → 丢弃 stub
      // （同物去重）；未命中 → 保留本地（融合裁决「未命中保留本地」fail-open），保留者
      // 按 createdAt 保序并入返回。flag off / 对账异常 → 跳过，行为恒等于现状。
      if (isUpcProjectionEnabled()) {
        try {
          const stateNow = store.getState()
          const localIds: string[] = stateNow.messages?.messageIdsByTopic?.[topicId] ?? []
          if (localIds.length > 0) {
            const historyIds = new Set(messages.map((m) => m.id))
            const keptLocal: Message[] = []
            for (const localId of localIds) {
              if (historyIds.has(localId)) continue
              const localMsg = stateNow.messages.entities[localId]
              if (!localMsg) continue
              const mapRow = await findKernelMessageMapByCherryId(localId)
              if (mapRow && historyIds.has(mapRow.roundMessageId)) continue // 同物去重
              keptLocal.push(localMsg)
            }
            if (keptLocal.length > 0) {
              // F19 E4 / 4.1（N-1 修，2026-10-05）：跨策略 block id 级去重——keptLocal
              // 消息 blocks 中已被历史（含策略 A 附加后）引用的 block id 剥离：权威宿主 =
              // 历史消息（策略 A 附加目标按时间就近，稳定）；keptLocal 是「未命中历史的
              // 本地残留」（fail-open 保留消息），剥离仅去重复引用不删消息（消息级去重
              // 属 Task 5.1/5.2 域）。修前策略 B 在策略 A 之后整体并入 ⇒ 同一 SUBAGENT
              // block id 可挂两条 message（「进子视图重放两遍」数据源之一）。
              // F19 R1（2026-10-06）：剥离面扩至 childSessionId 落选块——胜者策略改
              // 「最新终态优先」后，keptLocal 对同 child 陈旧败者的引用若不剥离，
              // 陈旧失败态将留在视口且 V4.3「同 child 引用数==1」随胜者换人回退；
              // 宿主权威方向不变（历史 = 权威宿主，败者一律让位）。
              const historyReferenced = new Set<string>()
              const keptLocalIds = new Set(keptLocal.map((m) => m.id))
              for (const m of messages) {
                if (keptLocalIds.has(m.id)) continue
                for (const bid of m.blocks ?? []) historyReferenced.add(bid)
              }

              // F21 R15 Lane F（F 案链②，m5 §二）：keptLocal「round 已覆盖碎片」剥离。
              // live 碎片（Cherry uuid、无 kernel_message_map 行）若其内容已被历史回合
              // 覆盖（同回合时间域内且最新块时刻 ≤ round 最新块时刻）⇒ 整条剥离——防
              // 「永久残留 + pending 僵尸工具挂到结论之后」。判据全 fail-open（任一
              // 不可判定 ⇒ 保留）：块实体缺席/时间不可解析/无覆盖 round/含 SUBAGENT 块
              //（R13C 委派卡资产保护）一律不剥离。
              const localBlockEntities = (
                stateNow as {
                  messageBlocks?: { entities?: Record<string, MessageBlock | undefined> }
                }
              ).messageBlocks?.entities
              const historyBlockById = new Map(blocks.map((b) => [b.id, b]))
              const historyAssistants = messages.filter((m) => m.role === 'assistant')
              const historyMaxBlockTimeCache = new Map<string, number | undefined>()
              const historyMaxBlockTime = (m: Message): number | undefined => {
                if (historyMaxBlockTimeCache.has(m.id)) return historyMaxBlockTimeCache.get(m.id)
                let max: number | undefined
                for (const bid of m.blocks ?? []) {
                  const t = parseBlockTimeMs(historyBlockById.get(bid)?.createdAt)
                  if (t !== undefined && (max === undefined || t > max)) max = t
                }
                historyMaxBlockTimeCache.set(m.id, max)
                return max
              }
              const isCoveredByHistoryRound = (local: Message): boolean => {
                if (local.role !== 'assistant') return false
                const blockIds = local.blocks ?? []
                if (blockIds.length === 0 || !localBlockEntities) return false
                const times: number[] = []
                for (const bid of blockIds) {
                  const block = localBlockEntities[bid]
                  if (!block) return false
                  if (block.type === MessageBlockType.SUBAGENT) return false
                  const t = parseBlockTimeMs(block.createdAt)
                  if (t === undefined) return false
                  times.push(t)
                }
                const localMax = Math.max(...times)
                // 同回合 round = 「createdAt ≤ 碎片最新块时刻」中最近的一条历史 assistant
                let round: Message | undefined
                let roundCreated = Number.NEGATIVE_INFINITY
                for (const h of historyAssistants) {
                  const ht = parseBlockTimeMs(h.createdAt)
                  if (ht === undefined || ht > localMax) continue
                  if (ht > roundCreated) {
                    roundCreated = ht
                    round = h
                  }
                }
                if (!round) return false
                const roundMax = historyMaxBlockTime(round)
                if (roundMax === undefined) return false
                return localMax <= roundMax
              }

              const reconciledKept: Message[] = []
              for (const local of keptLocal) {
                if (isCoveredByHistoryRound(local)) {
                  logger.debug('keptLocal fragment covered by history round; stripped', {
                    topicId,
                    messageId: local.id,
                    blockCount: local.blocks?.length ?? 0
                  })
                  continue
                }
                let out = local
                if (local.blocks && local.blocks.length > 0) {
                  const filtered = local.blocks.filter(
                    (bid) => !historyReferenced.has(bid) && !droppedSubagentBlockIds.has(bid)
                  )
                  if (filtered.length !== local.blocks.length) {
                    logger.debug('keptLocal stripped duplicate block references', {
                      topicId,
                      messageId: local.id,
                      before: local.blocks.length,
                      after: filtered.length
                    })
                    // F21 R15 Lane F（C 案渲染侧）：不可变构造——RTK/immer store 实体为
                    // 冻结对象，原地赋值抛 TypeError（m2 §三-放大环3 `:523` 前科）⇒
                    // reconcile degraded 整体降级吞掉 keptLocal 并入。
                    out = { ...local, blocks: filtered } as Message
                  }
                }
                reconciledKept.push(out)
              }
              if (reconciledKept.length > 0) {
                messages.push(...reconciledKept)
                messages.sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime())
              }
            }
          }
        } catch (reconcileError) {
          logger.warn('kernel_message_map reconcile degraded, fallback to history-only', {
            topicId,
            error: reconcileError instanceof Error ? reconcileError.message : String(reconcileError)
          })
        }
      }

      logger.info(`Loaded ${messages.length} messages for agent session ${sessionId}`, {
        blockCount: blocks.length
      })

      // F20 RT / D2：running 透传（undefined = 旧载荷/未部署 ⇒ 消费方按 false 处理）
      // P2：projectionSeq 透传（undefined = 旧载荷/P1 未落地 ⇒ 版本门 legacy 降级）
      // 2026-12-11：核会话 id + 压缩纪元透传（undefined = 旧载荷 ⇒ 不触发纪元过滤）
      return {
        messages,
        blocks,
        running: kernelRunning,
        projectionSeq: kernelProjectionSeq,
        kernelSessionId,
        lastCompactedSeq: kernelLastCompactedSeq,
        lastCompactedAt: kernelLastCompactedAt,
        hasAppliedCompaction: kernelHasAppliedCompaction
      }
    } catch (error) {
      logger.error(`Failed to fetch messages for agent session ${topicId}:`, error as Error)
      throw error
    }
  }

  // ============ Write Operations ============
  // oxlint-disable-next-line no-unused-vars
  async appendMessage(topicId: string, message: Message, blocks: MessageBlock[], _insertIndex?: number): Promise<void> {
    const sessionId = extractSessionId(topicId)
    if (!sessionId) {
      throw new Error(`Invalid agent session topicId: ${topicId}`)
    }

    try {
      const isStreaming = this.isMessageStreaming(message)
      const agentSessionId = message.agentSessionId ?? ''

      // Extract thoughtSignatures from blocks' metadata for Gemini persistence
      const thoughtSignatures: Record<string, string> = {}
      for (const block of blocks) {
        if (block.type === MessageBlockType.MAIN_TEXT && block.metadata?.thoughtSignature) {
          thoughtSignatures[block.id] = block.metadata.thoughtSignature
        }
      }

      // Add thoughtSignatures to message's providerMetadata for persistence
      const messageWithMetadata =
        Object.keys(thoughtSignatures).length > 0
          ? {
              ...message,
              providerMetadata: {
                ...message.providerMetadata,
                google: {
                  ...((message.providerMetadata as Record<string, unknown>)?.google as Record<string, unknown>),
                  geminiThoughtSignatures: thoughtSignatures
                }
              } as Message['providerMetadata']
            }
          : message

      // Always persist immediately for visibility in UI
      const payload: AgentPersistedMessage = {
        message: messageWithMetadata,
        blocks
      }

      // 不再写入主进程（完全依赖 opencode 持久化）；内存缓存仅用于当前会话流式显示
      void payload

      logger.info(`Saved ${message.role} message for agent session ${sessionId} (memory only)`, {
        messageId: message.id,
        blockCount: blocks.length,
        status: message.status,
        isStreaming
      })

      // If streaming, also set up cache for throttled updates
      if (isStreaming && message.role === 'assistant') {
        streamingMessageCache.set(message.id, {
          message,
          blocks,
          isComplete: false,
          sessionId,
          agentSessionId
        })

        // Set up throttled persister for future updates
        this.getMessagePersister(message.id)

        logger.debug(`Set up streaming cache for message ${message.id}`)
      } else {
        // Clean up any streaming cache for non-streaming messages
        this.cleanupMessage(message.id)
      }
    } catch (error) {
      logger.error(`Failed to save message for agent session ${topicId}:`, error as Error)
      throw error
    }
  }

  async updateMessage(topicId: string, messageId: string, updates: Partial<Message>): Promise<void> {
    const sessionId = extractSessionId(topicId)
    if (!sessionId) {
      throw new Error(`Invalid agent session topicId: ${topicId}`)
    }

    try {
      // 不再读写主进程副本（完全依赖 opencode）：仅更新内存缓存，
      // 供当前会话流式显示；刷新后历史一律从 opencode 拉取。
      const cacheEntry = streamingMessageCache.get(messageId)
      if (!cacheEntry) {
        logger.debug(`Message ${messageId} not in memory cache, skipping update (history comes from opencode)`)
        return
      }

      const updatedMessage = { ...cacheEntry.message, ...updates }
      streamingMessageCache.set(messageId, {
        ...cacheEntry,
        message: updatedMessage,
        agentSessionId: updatedMessage.agentSessionId ?? cacheEntry.agentSessionId
      })

      logger.info(`Updated message ${messageId} in agent session ${sessionId} (memory only)`)
    } catch (error) {
      logger.error(`Failed to update message ${messageId} in agent session ${topicId}:`, error as Error)
      throw error
    }
  }

  async updateMessageAndBlocks(
    topicId: string,
    messageUpdates: Partial<Message> & Pick<Message, 'id'>,
    blocksToUpdate: MessageBlock[]
  ): Promise<void> {
    const sessionId = extractSessionId(topicId)
    if (!sessionId) {
      throw new Error(`Invalid agent session topicId: ${topicId}`)
    }

    try {
      const isStreaming = this.isMessageStreaming(messageUpdates)
      const cached = streamingMessageCache.get(messageUpdates.id)

      // 不再读写主进程副本（完全依赖 opencode）：仅维护内存缓存供当前会话流式显示。
      // 刷新后历史一律从 opencode 拉取。
      let currentMessage: Message
      let currentBlocks: MessageBlock[]

      if (cached) {
        currentMessage = { ...cached.message, ...messageUpdates }
        currentBlocks = this.mergeBlockUpdates(cached.blocks ?? [], blocksToUpdate)
      } else {
        if (!messageUpdates.topicId || !messageUpdates.role) {
          logger.warn(`Incomplete message data for message ${messageUpdates.id}`)
          return
        }
        currentMessage = messageUpdates as Message
        currentBlocks = [...blocksToUpdate]
      }

      const agentSessionId = currentMessage.agentSessionId ?? cached?.agentSessionId ?? ''

      streamingMessageCache.set(messageUpdates.id, {
        message: currentMessage,
        blocks: currentBlocks,
        isComplete: !isStreaming,
        sessionId,
        agentSessionId
      })

      if (isStreaming) {
        const persister = this.getMessagePersister(messageUpdates.id)
        persister()
        logger.debug(`Updated streaming cache for message ${messageUpdates.id}`, {
          status: messageUpdates.status,
          blockCount: currentBlocks.length
        })
      } else {
        // 已完成：清内存缓存（历史已由 opencode 持久化）
        this.cleanupMessage(messageUpdates.id)
        logger.info(`Message ${messageUpdates.id} finalized for agent session ${sessionId} (memory only)`)
      }
    } catch (error) {
      logger.error(`Failed to update message and blocks for agent session ${topicId}:`, error as Error)
      throw error
    }
  }

  // oxlint-disable-next-line no-unused-vars
  async deleteMessage(topicId: string, _messageId: string): Promise<void> {
    // Agent session messages cannot be deleted individually
    logger.warn(`deleteMessage called for agent session ${topicId}, operation not supported`)

    // In a full implementation, you might want to:
    // 1. Implement soft delete in backend
    // 2. Or just hide from UI without actual deletion
  }

  // oxlint-disable-next-line no-unused-vars
  async deleteMessages(topicId: string, _messageIds: string[]): Promise<void> {
    // Agent session messages cannot be deleted in batch
    logger.warn(`deleteMessages called for agent session ${topicId}, operation not supported`)

    // In a full implementation, you might want to:
    // 1. Implement batch soft delete in backend
    // 2. Update local state accordingly
  }

  // oxlint-disable-next-line no-unused-vars
  async deleteMessagesByAskId(topicId: string, _askId: string): Promise<void> {
    // Agent session messages cannot be deleted
    logger.warn(`deleteMessagesByAskId called for agent session ${topicId}, operation not supported`)
  }

  // ============ Block Operations ============

  async updateBlocks(blocks: MessageBlock[]): Promise<void> {
    if (!blocks.length) {
      return
    }

    try {
      if (!window.electron?.ipcRenderer) {
        logger.warn('IPC renderer not available for agent block update')
        return
      }

      const state = store.getState()

      const sessionMessageMap = new Map<
        string,
        Map<
          string,
          {
            message: Message | undefined
            updates: MessageBlock[]
            baseBlocks?: MessageBlock[]
          }
        >
      >()

      for (const block of blocks) {
        const messageId = block.messageId
        if (!messageId) {
          logger.warn('Skipping block update without messageId')
          continue
        }

        const cached = streamingMessageCache.get(messageId)
        const storeMessage = cached?.message ?? state.messages.entities[messageId]

        if (!storeMessage) {
          logger.warn(`Unable to locate parent message ${messageId} for block update`)
          continue
        }

        const sessionId = cached?.sessionId ?? extractSessionId(storeMessage.topicId)
        if (!sessionId) {
          logger.warn(`Unable to determine session for message ${messageId}`)
          continue
        }

        if (!sessionMessageMap.has(sessionId)) {
          sessionMessageMap.set(sessionId, new Map())
        }

        const messageMap = sessionMessageMap.get(sessionId)!
        if (!messageMap.has(messageId)) {
          messageMap.set(messageId, {
            message: storeMessage,
            updates: [],
            baseBlocks: cached?.blocks
          })
        }

        messageMap.get(messageId)!.updates.push(block)
      }

      for (const [sessionId, messageMap] of sessionMessageMap) {
        for (const [messageId, pending] of messageMap) {
          const baseBlocks = pending.baseBlocks
          const message = pending.message

          if (!message) {
            logger.warn(`Failed to resolve message payload for ${messageId}, skipping block update`)
            continue
          }

          const mergedBlocks = this.mergeBlockUpdates(baseBlocks || [], pending.updates)
          const cacheEntry = streamingMessageCache.get(messageId)
          const agentSessionId = message.agentSessionId ?? cacheEntry?.agentSessionId ?? ''

          // 不再写主进程（完全依赖 opencode 持久化）：仅更新内存缓存
          streamingMessageCache.set(messageId, {
            message,
            blocks: mergedBlocks,
            isComplete: cacheEntry?.isComplete ?? false,
            sessionId,
            agentSessionId
          })

          logger.debug(`Updated blocks for message ${messageId} in agent session ${sessionId} (memory only)`, {
            blockCount: mergedBlocks.length
          })
        }
      }
    } catch (error) {
      logger.error('Failed to update agent message blocks:', error as Error)
      throw error
    }
  }

  // oxlint-disable-next-line no-unused-vars
  async deleteBlocks(_blockIds: string[]): Promise<void> {
    // Blocks cannot be deleted individually for agent sessions
    logger.warn('deleteBlocks called for agent session, operation not supported')
  }

  // ============ Batch Operations ============

  async clearMessages(topicId: string): Promise<void> {
    const sessionId = extractSessionId(topicId)

    if (!window.electron?.ipcRenderer) {
      logger.warn('IPC renderer not available for clear messages')
      return
    }

    // In a full implementation, you would call a backend endpoint to clear session
    // For now, we'll just log the attempt
    logger.info(`Clear messages requested for agent session ${sessionId}`)

    // You might want to implement:
    // await window.electron.ipcRenderer.invoke(
    //   IpcChannel.AgentMessage_ClearSession,
    //   { sessionId }
    // )
  }

  async topicExists(topicId: string): Promise<boolean> {
    try {
      const sessionId = extractSessionId(topicId)

      if (!window.electron?.ipcRenderer) {
        return false
      }
      return sessionId != null
    } catch (error) {
      return false
    }
  }

  async ensureTopic(topicId: string): Promise<void> {
    // Agent sessions are created externally, not by the chat interface
    // This is a no-op for agent sessions
    const sessionId = extractSessionId(topicId)
    logger.info(`ensureTopic called for agent session ${sessionId}, no action needed`)
  }

  async getRawTopic(topicId: string): Promise<{ id: string; messages: Message[] } | undefined> {
    try {
      // For agent sessions, fetch messages from backend and return in raw topic format
      const { messages } = await this.fetchMessages(topicId)
      return {
        id: topicId,
        messages
      }
    } catch (error) {
      logger.error(`Failed to get raw topic for agent session ${topicId}:`, error as Error)
      return undefined
    }
  }

  // ============ Additional Methods for Interface Compatibility ============

  async updateSingleBlock(blockId: string, updates: Partial<MessageBlock>): Promise<void> {
    const state = store.getState()
    const existingBlock = state.messageBlocks.entities[blockId]

    if (!existingBlock) {
      logger.warn(`Block ${blockId} not found in store for updateSingleBlock`)
      return
    }

    const mergedBlock = { ...existingBlock, ...updates } as MessageBlock
    await this.updateBlocks([mergedBlock])
  }

  /**
   * Get streaming cache info for a message ID if available.
   * Used by DbService for routing fallback when message is not in Redux state.
   */
  getStreamingCacheInfo(messageId: string): { sessionId: string; message?: Message } | undefined {
    const cached = streamingMessageCache.get(messageId)
    if (cached) {
      return {
        sessionId: cached.sessionId,
        message: cached.message
      }
    }
    return undefined
  }

  // oxlint-disable-next-line no-unused-vars
  async bulkAddBlocks(_blocks: MessageBlock[]): Promise<void> {
    // Agent session blocks are added through persistExchange
    logger.warn(`bulkAddBlocks called for agent session, operation not supported individually`)
  }

  // oxlint-disable-next-line no-unused-vars
  async updateFileCount(fileId: string, _delta: number, _deleteIfZero?: boolean): Promise<void> {
    // Agent sessions don't manage file reference counts locally
    logger.warn(`updateFileCount called for agent session file ${fileId}, operation not supported`)
  }

  // oxlint-disable-next-line no-unused-vars
  async updateFileCounts(_files: Array<{ id: string; delta: number; deleteIfZero?: boolean }>): Promise<void> {
    // Agent sessions don't manage file reference counts locally
    logger.warn(`updateFileCounts called for agent session, operation not supported`)
  }
}
