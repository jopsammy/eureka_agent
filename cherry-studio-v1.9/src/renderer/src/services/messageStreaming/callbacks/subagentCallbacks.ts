import { loggerService } from '@logger'
import db from '@renderer/databases'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { persistDelegationBlockFields } from '@renderer/services/delegationAbort'
import type { RootState } from '@renderer/store'
import type { MessageBlock, SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { legacyKindFor, safeResolve } from '@renderer/services/subagent/subagentSpec'
import {
  coerceLegacyState,
  deriveProjections,
  isTerminalState,
  mapMadokaStatus,
  readCanonicalResumable,
  subagentStateRegistry
} from '@renderer/services/subagent/subagentState'
import {
  currentRunIdOf,
  isReplaySubagentStart,
  isRestoredReplayBlock,
  isRunIdTerminal,
  isStaleTerminalDecision,
  isStaleUnidentifiedFrameForChild,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  markResumedRunActive,
  markRunIdTerminal,
  noteRunIdEvidence,
  noteRunStartEvidence,
  rotateRunIdentityForNewRun,
  supersedeTerminalFactForNewRun,
  terminalFactOf,
  terminalFactText
} from '@renderer/services/subagent/terminalFacts'
import { createSubagentBlock } from '@renderer/utils/messageUtils/create'

import type { BlockManager } from '../BlockManager'

const logger = loggerService.withContext('SubagentCallbacks')

/**
 * U1a：interrupted(resumable=true) → registry 等待态 blocked。
 * 终态（含可逆 unknown）记录经既有合法重开原语（remove + 合法 re-ingest）驱动；
 * 非终态直接 ingest（不直接 apply 绕过状态机）。
 */
const ingestInterruptedWaiting = (childSessionId: string): void => {
  const rec = subagentStateRegistry.get(childSessionId)
  if (subagentStateRegistry.has(childSessionId) && deriveProjections(rec.state).isTerminal) {
    subagentStateRegistry.reopenMadokaStatus(childSessionId, 'interrupted', undefined, true)
  } else {
    subagentStateRegistry.ingestMadokaStatus(childSessionId, 'interrupted', undefined, true)
  }
}

/**
 * R-1（2026-12-15）：resumed 幂等去重表提升为**模块级有界 FIFO**（跨 createSubagentCallbacks
 * 实例共享，同 renderer 进程内有效）。页面 reload 产生新模块实例自然清空 —— reload 后对仍运行
 * child 重放 resumed 应允许重开，因此**不做**跨 reload 持久化（不写 storage）。
 */
export const HANDLED_RESUMED_RUNS_MAX = 512
const handledResumedRuns = new Set<string>()
const markResumedRunHandled = (key: string): void => {
  handledResumedRuns.add(key)
  while (handledResumedRuns.size > HANDLED_RESUMED_RUNS_MAX) {
    const first = handledResumedRuns.values().next().value as string | undefined
    if (first === undefined) break
    handledResumedRuns.delete(first)
  }
}

/** 测试隔离用：清空跨实例 resumed 去重表（仅公开 reset，不弱化判据）。 */
export const __resetHandledResumedRunsForTests = (): void => {
  handledResumedRuns.clear()
}

/**
 * F20 B6-3d I-3（2026-10-07，变更档 20261007_模块8_F20B63d渲染回调修复.md）：
 * 委派行**终态集**——整块 put 禁降级守卫判据（done/success/failed/error/cancelled 任一即为已结算，
 * 不得被回写 writing/unknown）。与 subagentTerminalTier（AgentMessageDataSource 去重胜者
 * 序）语义不同：tier 序为「胜者新鲜度」（failed 陈旧失败态垫底），本集为「可逆性」
 * （failed/cancelled 亦终态、不可逆——WAL 实证 failed(human_aborted)→writing 回退即破坏项）。
 */
const DELEGATION_ROW_SETTLED_STATUSES: ReadonlySet<MessageBlockStatus> = new Set([
  MessageBlockStatus.DONE,
  MessageBlockStatus.SUCCESS,
  MessageBlockStatus.FAILED,
  MessageBlockStatus.ERROR,
  // R9 P0（2026-10-27）：取消为独立终态，同受整块 put 禁降级保护。
  MessageBlockStatus.CANCELLED
])

/**
 * W2（2026-12-15）：既有块终态集（含第三态 UNKNOWN）——作为 replay 判定的 prior terminal
 * 证据（修复 succeeded 旧块无 terminal fact 时 `hasPriorTerminal=false` 被误判新 run 而复活）。
 */
const isPriorTerminalBlockStatus = (status?: string | null): boolean =>
  status === MessageBlockStatus.DONE ||
  status === MessageBlockStatus.SUCCESS ||
  status === MessageBlockStatus.FAILED ||
  status === MessageBlockStatus.ERROR ||
  status === MessageBlockStatus.CANCELLED ||
  status === MessageBlockStatus.UNKNOWN

/**
 * F21 R18 J2（2026-10-12，变更档 20261012_模块8_R18委派卡丢帧链修复.md §2.1）：
 * 孤儿 finish 缓冲边界（§4.16 规则 4 精神，禁无界）——容量上限（溢出 FIFO 逐最旧 + warn）
 * 与 TTL（惰性剪枝：入队/消费时剪，超期 warn）。零 timer、零循环，全部 O(≤上限) 同步操作。
 */
const ORPHAN_FINISH_BUFFER_MAX = 50
const ORPHAN_FINISH_TTL_MS = 60_000

/**
 * F20 批4 R-1/B1（2026-10-13，主档 §三 P0-B1）：UNKNOWN×running 写回冷却（防抖）——
 * 同 childSessionId 冷却窗内不重复反查写回。标定与 AgentChat
 * SELF_HEAL_LOOKUP_COOLDOWN_MS / D-4 DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS 同源
 * （反查链路最坏单次时延 10s × 1.5 安全系数 = 15s）；就地定义 = 避免 service→page/hook
 * 反向依赖（三处同值同标定，各注各源）。
 */
const RESTORED_RUNNING_WRITEBACK_COOLDOWN_MS = 15_000

/** 归属键归一化（缓冲/配对共用）：非空串 → 原值；其余（空串 / undefined / null）→ null。 */
const normalizeOwnershipKey = (value: unknown): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value : null

/** 孤儿 finish 缓冲条目（F21 R18 J2-1）。 */
interface OrphanFinishEntry {
  /** 原始 finish 载荷（归位时按同一收口原语消费）。 */
  event: SubagentFinishRawValue
  ref: string
  /** cherry 寻址空间 id（若有；当前桥侧不产出，保留未来形态兼容）。 */
  cherryId: string | null
  /** 核会话 id（J2-2 透传形态；与 cherryId 不同键空间，不得混键）。 */
  kernelId: string | null
  enqueuedAt: number
}

interface SubagentCallbacksDependencies {
  blockManager: BlockManager
  assistantMsgId: string
  topicId: string
  getState: () => RootState
}

/** Python 桥接注入的 subagent-start 事件载荷（经 TextStreamPart raw chunk 透传）。 */
interface SubagentStartRawValue {
  type: 'subagent-start'
  subagent?: { name: string; kind: string }
  ref?: string
  /** 归属键（≡ f8 规则 2 delegationId）：缺省/空串由 createSubagentBlock 归一化为 null */
  childSessionId?: string | null
  /** 核会话 id（主进程 handleSubagentStart 双键发射；F21 R18 J2-2：核 id 索引建键源）。 */
  childKernelSessionId?: string | null
  /** 归属键（≡ f8 规则 2 parentDelegationId）：缺省由 createSubagentBlock 归一化为 null */
  parentSessionId?: string | null
  task?: string
  /**
   * W2（2026-12-15）冻结契约：复活/新 run 正向帧（主进程在直接父 cherry 频道发）——
   * `{ type:'subagent-start', resumed:true, runId, childSessionId, childKernelSessionId,
   *    parentSessionId }`。在 replay/duplicate 判定之前消费。
   */
  resumed?: boolean
  /** 稳定新 run 身份（优先核 run_id "rs<run_start_seq>"，否则主进程单调串）。 */
  runId?: string
  /**
   * E51-c 二批（主进程 isRestoredSubagentStart 打标）：该 start 系 kernel 会话映射加载
   * 重放的历史子会话帧（非本回合实时 spawn，恒无配对 finish）——诞生即终态（F19 E1 起
   * 载体 = 第三态 UNKNOWN「历史重放·未判定」），不得以 WRITING 落块（否则逃逸 T1/T2
   * → delegatedRunning 恒真 → r2 提交锁）。live 帧不带此键（零增量）。
   */
  restored?: boolean
  /**
   * F20 批4 刀1①（2026-10-13，主档 §五-2 帧契约）：restored 帧的**权威状态戳**——
   * 主进程发帧前批取 busy mirror / 父 task part 缓存派生（M 轨产）。R 轨消费（本文件
   * handleSubagentStart）：present ⇒ 块初始状态取该值（'running'→WRITING 桶、
   * 'succeeded'/'failed'→直接结算）；**缺省/词表外 ⇒ 现行为 UNKNOWN（fail-closed：
   * M 轨未产 / 旧主进程兼容，不冒充）**。live 帧不带此键（零增量）。接口语义单向冻结
   * （M/R 并行安全），不依赖 M 轨实现进度。
   */
  status?: 'running' | 'succeeded' | 'failed'
}

/** Python 桥接注入的 subagent-finish 事件载荷。 */
interface SubagentFinishRawValue {
  type: 'subagent-finish'
  ref?: string
  /** 归属主键（唯一）；cherry 寻址空间。缺省回退核 id 索引 / ref 配对。 */
  childSessionId?: string | null
  /**
   * 核会话 id（F21 R18 J2-2）：桥侧 finish 帧的 `childSessionId` 键 = 核 spawn 句柄 id
   * （`report_submission_execution` / 任务合成器），经主进程 `mapSubagentFinish` 条件透传
   * 为本键——与块主键（cherry）不同键空间，走 `childKernelToBlockIdMap` 索引配对。
   */
  childKernelSessionId?: string | null
  anchorPath?: string
  status?: string
  decision?: string
  /** A 1.1.0：晚到 cancelReason 的纠正帧（终态重置须 cancel_reason 证据）。 */
  correction?: boolean
  /**
   * GAP-4（2026-12-15，跨层契约 additive）：主进程在 finish 帧携带 runId（与 resumed run 一致）；
   * 有 runId 时按 currentRunIdOf 门过滤乱序旧 run 帧；缺省时在 resumed 新 run grace 窗内忽略。
   */
  runId?: string
  failureKind?: 'error' | 'human_aborted' | 'timeout' 
  cause?: { reason?: string; source?: string; sessionId?: string; silenceMs?: number }
  /**
   * anyaforger-full-wiring U1a（additive）：canonical interrupted 三态（差量透传）。
   * true=可续中断等待自动续跑（非终态）；false=用户显式 stop 永久取消；null=不可判定（不臆测永久）。
   * 读取序：axes.terminal_resumable 权威 → terminal_resumable → resumable。
   */
  resumable?: boolean | null
  terminal_resumable?: boolean | null
  axes?: { terminal_resumable?: boolean | null; lifecycle?: string } | null
}

export const createSubagentCallbacks = (deps: SubagentCallbacksDependencies) => {
  const { blockManager, assistantMsgId, topicId, getState } = deps

  // f14 SB4 / E56（plans/01 §5.2 消灭单指针族）：配对**主键 = childSessionId（唯一）**；
  // `ref`（如 'S2:步N'）**降为审计字段 / 回退键**——渲染层契约允许同 ref 多次委派
  // （`useDelegatedSubagentBlocks` 明示「不按 ref 去重」），以 ref 为主键会静默丢块/错配。
  const childToBlockIdMap = new Map<string, string>()
  // ref → blockId：仅作**回退配对**（旧事件缺 childSessionId 时）与审计。
  const refToBlockIdMap = new Map<string, string>()
  // F21 R18 J2-2（2026-10-12，变更档 §2.2）：核 id → blockId——finish 帧的
  // `childKernelSessionId`（桥侧 childSessionId 键 = 核会话 id）经此索引精确配对。
  // 键空间纪律：核 id 与 cherry 主键（childToBlockIdMap）**不得混键**——混键会令
  // findBlockIdByKey 的 cid 分支吞掉 ref 回退（修复前语义更差）。
  const childKernelToBlockIdMap = new Map<string, string>()

  /**
   * F21 R18 J2-1（2026-10-12，变更档 §2.1）：**孤儿 finish 缓冲**——finish 先于块创建
   * 到达（start 走异步登记 ⇒ 建块晚于 finish 发布，D4 实证 246ms 乱序窗）且载荷无
   * childSessionId（桥非 submission 路径）时，修复前直接 warn 丢弃 ⇒ 卡滞留 WRITING 至
   * 15s 自愈兜底。现改为**有界暂存**，待 start 建块（配对表就位）时同 tick 归位收口。
   * 边界见 ORPHAN_FINISH_BUFFER_MAX / ORPHAN_FINISH_TTL_MS 注；跨 callback 实例窗口不
   * 覆盖（保留既有 15s 自愈兜底，不删）。
   */
  const orphanFinishes: OrphanFinishEntry[] = []

  /** 惰性剪枝：超 TTL 条目移出 + warn（真丢信号；替代修复前「入即丢」的静默面）。 */
  const pruneOrphanFinishes = (now: number): void => {
    for (let i = orphanFinishes.length - 1; i >= 0; i--) {
      const entry = orphanFinishes[i]
      if (now - entry.enqueuedAt <= ORPHAN_FINISH_TTL_MS) continue
      orphanFinishes.splice(i, 1)
      logger.warn('[subagent-finish] orphan finish expired unmatched (dropped)', {
        ref: entry.ref,
        childSessionId: entry.cherryId,
        childKernelSessionId: entry.kernelId,
        ageMs: now - entry.enqueuedAt
      })
    }
  }

  /** 入队（容量溢出 FIFO 逐最旧 + warn——§4.16 规则 4：禁无界缓冲）。 */
  const enqueueOrphanFinish = (event: SubagentFinishRawValue): void => {
    const now = Date.now()
    pruneOrphanFinishes(now)
    orphanFinishes.push({
      event,
      ref: event.ref || '',
      cherryId: normalizeOwnershipKey(event.childSessionId),
      kernelId: normalizeOwnershipKey(event.childKernelSessionId),
      enqueuedAt: now
    })
    while (orphanFinishes.length > ORPHAN_FINISH_BUFFER_MAX) {
      const evicted = orphanFinishes.shift()
      logger.warn('[subagent-finish] orphan finish buffer capacity exceeded — oldest evicted (dropped)', {
        ref: evicted?.ref,
        childSessionId: evicted?.cherryId,
        childKernelSessionId: evicted?.kernelId,
        capacity: ORPHAN_FINISH_BUFFER_MAX
      })
    }
  }

  /**
   * F20 B6-3d（F-3 + I-3，2026-10-07，变更档 20261007_模块8_F20B63d渲染回调修复.md）：
   * SUBAGENT 整块 put 的 **re-put 禁降级守卫**——put 前读同键现值，两类命中即跳过整块写：
   *
   * - **F-3 补产活体豁免**：现值 `writing`（活体）∧ 入参 `unknown`（restored 补产第三态）
   *   ⇒ 跳过——阻断「confirmed-empty 误判 → REPLACE 清 store → 重挂载补产 → 覆盖活体 →
   *   unknown」链的渲染层持久化段（B6-3c §2.5，R3 两块 WAL 版本序列直接实证；
   *   R4a 去重只查 store，REPLACE 清空后空转 ⇒ 守卫必须落在持久化边界）。
   * - **I-3 终态禁降级**：现值已终态（DELEGATION_ROW_SETTLED_STATUSES）∧ 入参非终态
   *   ⇒ 跳过——终态行不得被回写 writing/unknown（WAL 实证 failed(human_aborted)→writing
   *   / done→writing 回退，B6-1 §八-4 同族；对齐写者分权表：终态收口归
   *   finish / delegationAbort / E2 / C4 四站，创建站点不得整块回退他人终态）。
   *
   * 跳过时**一并跳过 R4b 同身份收敛**（本守卫调用方 persistSubagentBlockCreated 内）——
   * 未写入不得删他人行（防「保留 blk 键行、误删 uuid 活行」的数据丢失形态）。
   * `get` 缺席（测试替身/异常形态）或读取异常 ⇒ fail-open 保持旧行为（R4b 收敛对
   * filter/bulkDelete 缺席同款纪律）；**无现值（正常创建语义）不受任何影响**。
   */
  const rePutGuardSkips = async (block: SubagentMessageBlock): Promise<boolean> => {
    const table = db.message_blocks as unknown as {
      get?: (key: string) => Promise<MessageBlock | undefined>
    }
    if (typeof table.get !== 'function') return false
    let existing: MessageBlock | undefined
    try {
      existing = await table.get(block.id)
    } catch {
      return false
    }
    if (!existing) return false
    const incomingSettled = DELEGATION_ROW_SETTLED_STATUSES.has(block.status)
    const existingSettled = DELEGATION_ROW_SETTLED_STATUSES.has(existing.status)
    if (existingSettled && !incomingSettled) {
      logger.info('F20 B6-3d I-3: terminal delegation row kept (no-downgrade re-put skipped)', {
        blockId: block.id,
        childSessionId: block.childSessionId,
        existingStatus: existing.status,
        incomingStatus: block.status
      })
      return true
    }
    if (existing.status === MessageBlockStatus.WRITING && block.status === MessageBlockStatus.UNKNOWN) {
      logger.info('F20 B6-3d F-3: live delegation row kept (restored re-put skipped)', {
        blockId: block.id,
        childSessionId: block.childSessionId
      })
      return true
    }
    return false
  }

  /**
   * start（创建）落库：SUBAGENT block 写入本地 Dexie message_blocks 表。
   *
   * ⚠️ agent 会话消息持久化完全依赖 opencode 内核、Cherry 不存消息副本；
   * 但 SUBAGENT block 是 L0 Python 桥接注入的合成事件，内核消息记录中没有
   * 对应数据，内核重建后必然丢失——这是「完全依赖 opencode」原则的唯一例外，
   * 必须本地落库才能在会话重开后还原委派链。topicId 写入 metadata，供
   * AgentMessageDataSource.fetchMessages 按 topic 限定取回（message_blocks 为
   * 全应用共享表，避免跨 topic 串台）。
   *
   * 幂等语义（f8 收口）：start 的语义是"新建记录"——此刻该记录在 Dexie 中尚不存在
   * （block id = childSessionId 在场时的确定性键 blk_subagent_<child>，否则新建 uuid；
   * placeholder 分支经 F19 R4b 确定性重键后与直建路径同键；agent-session 路由不写
   * message_blocks；重复 start 由 findBlockIdByRef 拦截），**无他人字段可覆盖**
   * ⇒ 单一所有者，允许整块 `put`（create / upsert）。
   *
   * F19 R4b（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md §5.6-5）：
   * **同身份收敛**——put 后清除同 `(metadata.topicId, childSessionId)` 的其它 id 存量行。
   * 修复前 placeholder 分支以占位 uuid 落库，reload 后重开视图的 restore 补产帧产生
   * 同 child 同 topic 多行（live 实证 22b12b81…/8f726204…）；配合确定性键重键（见
   * handleSubagentStart placeholder 分支），历史重复行亦归并为确定性键一行。
   * 幂等（无同身份行 ⇒ 零动作）；测试替身/异常形态缺 filter/bulkDelete 表能力 ⇒
   * 跳过（fail-soft，不炸落库链）。
   *
   * F20 B6-3d（F-3 + I-3）：put 前置 `rePutGuardSkips` 禁降级守卫——同键现值为
   * 活体（writing）或终态时，restored 补产 / 非终态入参的整块 put 被跳过（见
   * rePutGuardSkips 注）；守卫跳过 ⇒ 一并跳过 R4b 收敛（未写入不删他人行）。
   */
  const persistSubagentBlockCreated = (block: SubagentMessageBlock): Promise<void> => {
    // F21 R18 J2：返回落库 promise——孤儿缓冲归位（consumeOrphanFinishesForStart）必须链在
    // **建块落库之后**（同 tick 消费会与「guard-get → put(WRITING 快照)」链竞速：create-put
    // 的 put 晚于 settle 的字段级 update 落地 ⇒ Dexie 被 WRITING 快照覆写（store↔Dexie 分叉，
    // 红先证实证）。链后消费使 settle 的 update 恒在 create-put 之后 ⇒ 终态 DONE 稳定。
    return (async () => {
      if (await rePutGuardSkips(block)) return
      await db.message_blocks.put({ ...block, metadata: { ...block.metadata, topicId } })
      await convergeDelegationRowsByIdentity(block).catch((error) => {
        logger.warn('F19 R4b: delegation row convergence failed (rows kept)', {
          blockId: block.id,
          error
        })
      })
    })().catch((error) => {
      logger.warn('Failed to persist SUBAGENT block to local DB', { blockId: block.id, ref: block.ref, error })
    })
  }

  /**
   * F19 R4b：同 `(topicId, childSessionId)` 持久层收敛——只保留本次写入行。
   *
   * message_blocks 表无 childSessionId 索引（schema `'id, messageId, file.id'`），走
   * `filter` 全表扫描；仅 start 建块（低频）触发，量级与既有 `fetchMessages` 的
   * `toArray` 同阶，可接受。删除仅按同身份（type=subagent + child + topic）+ id 不等，
   * 不触任何其它块。
   */
  const convergeDelegationRowsByIdentity = async (block: SubagentMessageBlock): Promise<void> => {
    const childSessionId = block.childSessionId
    if (!childSessionId) return
    const table = db.message_blocks as unknown as {
      filter?: (fn: (row: MessageBlock) => boolean) => { toArray: () => Promise<MessageBlock[]> }
      bulkDelete?: (keys: string[]) => Promise<number>
    }
    if (typeof table.filter !== 'function' || typeof table.bulkDelete !== 'function') return
    const duplicates = await table
      .filter(
        (row) =>
          row.type === MessageBlockType.SUBAGENT &&
          row.childSessionId === childSessionId &&
          row.metadata?.topicId === topicId &&
          row.id !== block.id
      )
      .toArray()
    if (duplicates.length === 0) return
    await table.bulkDelete(duplicates.map((row) => row.id))
    logger.info('F19 R4b: duplicated delegation rows converged by identity', {
      childSessionId,
      keptBlockId: block.id,
      removedBlockIds: duplicates.map((row) => row.id)
    })
  }

  /**
   * finish（完成）落库：**字段级写入，只写本站点自有字段**。
   *
   * 委派块为**多所有权**记录（f8 收口）：finish 拥有 `{ status, anchorPath, decision }`；
   * 中止生产者拥有 `failureReason`；自愈收口拥有 `status/decision`。任一站点**绝不整块回写**——
   * 否则会以 store 快照覆盖他人字段（lost update）。复用既有字段级原语
   * `persistDelegationBlockFields`（`db.message_blocks.update(id, fields)` 浅合并；仅记录
   * 不存在时兜底 `put`）⇒ 交错时互不覆盖、同值重复写无副作用。
   * `metadata.topicId` **仅在兜底 upsert（记录不存在）时使用**，正常路径不重写 metadata。
   */
  const persistSubagentBlockFinished = (
    blockId: string,
    fields: Partial<SubagentMessageBlock>,
    block: SubagentMessageBlock
  ): void => {
    void persistDelegationBlockFields(blockId, fields, {
      ...block,
      metadata: { ...block.metadata, topicId }
    }).catch((error) => {
      logger.warn('Failed to persist SUBAGENT block to local DB', { blockId, ref: block.ref, error })
    })
  }

  /**
   * 配对查找（§5.2）：**主键 = childSessionId（唯一）**，ref 为回退/审计。
   *
   * - 有 childSessionId ⇒ 按 childSessionId 配对（同 ref 多路并列各自独立，不丢块）；
   * - 无 childSessionId（旧事件/补投重放）⇒ 回退按 ref 配对（向后兼容）。
   * - 只匹配「当前回合」的 block：messageBlocks 为全应用共享实体表，
   *   历史回合/其他 topic 的 SUBAGENT block（含持久化还原的残留）不得被误命中。
   */
  const findBlockIdByKey = (childSessionId: string | null | undefined, ref: string): string | null => {
    const cid = typeof childSessionId === 'string' && childSessionId.trim() !== '' ? childSessionId : null
    if (cid) {
      const cached = childToBlockIdMap.get(cid)
      if (cached) return cached
    } else {
      const cachedRef = refToBlockIdMap.get(ref)
      if (cachedRef) return cachedRef
    }

    const entities = getState().messageBlocks.entities
    for (const block of Object.values(entities)) {
      if (!block || block.type !== MessageBlockType.SUBAGENT || block.messageId !== assistantMsgId) continue
      const sub = block
      if (cid) {
        if (sub.childSessionId === cid) {
          childToBlockIdMap.set(cid, block.id)
          return block.id
        }
      } else if (sub.ref === ref) {
        refToBlockIdMap.set(ref, block.id)
        return block.id
      }
    }
    return null
  }

  /**
   * finish 专用配对（F21 R18 J2-2，变更档 §2.2）：三腿——
   * ① cherry 主键（现有路径；未来帧若携带 cherry childSessionId）；
   * ② 核 id 索引（J2-2 透传的 `childKernelSessionId`——桥侧 childSessionId 键的真身，
   *   同 ref 多委派场景下精确命中各自块，修掉 ref 误配）；
   * ③ ref 回退（**无条件保留**——修复前语义：id 缺省/未命中时按 ref 配对，不得弱化；
   *   核 id 在场但未命中（如 reload 后索引为空）仍回退，与修复前逐位同语义）。
   */
  const findBlockIdForFinish = (event: SubagentFinishRawValue): string | null => {
    const ref = event.ref || ''
    const cherryId = normalizeOwnershipKey(event.childSessionId)
    if (cherryId) {
      const hit = findBlockIdByKey(cherryId, ref)
      if (hit) return hit
    }
    const kernelId = normalizeOwnershipKey(event.childKernelSessionId)
    if (kernelId) {
      const hit = childKernelToBlockIdMap.get(kernelId)
      if (hit) return hit
    }
    return findBlockIdByKey(null, ref)
  }

  /**
   * finish 收口原语（F21 R18 J2 抽取）：直配路径（handleSubagentFinish）与孤儿缓冲归位
   * （consumeOrphanFinishesForStart）**共用同一收口**——smartBlockUpdate(isComplete=true)
   * + 字段级 persist + registry 结算 + 配对表清理。语义与修复前逐位一致（仅抽取）。
   */
  /**
   * GAP-4（2026-12-15）：finish 帧 run 身份门——乱序旧 run 的 finish 不得收口 resumed 新 run。
   * - 帧带 runId：currentRunIdOf(child) 存在且 ≠ 帧 runId ⇒ stale（丢弃）；
   * - 帧无 runId：处于 resumed 新 run 有界 grace 窗内 ⇒ 视为可能的旧在途帧（丢弃）；窗过后照常。
   */
  const isStaleFinishFrameForChild = (
    event: SubagentFinishRawValue,
    childSessionId: string | null | undefined
  ): boolean => {
    const child = normalizeOwnershipKey(childSessionId)
    if (!child) return false
    const frameRunId = normalizeOwnershipKey(event.runId)
    if (frameRunId) {
      const activeRunId = currentRunIdOf(child)
      if (activeRunId !== null) return activeRunId !== frameRunId
      // ADV-2（2026-12-15）：新 run 边界轮换后 currentRunId 为空——旧终态 runId 的迟到 finish
      // 必须按 stale 忽略；未见过的 runId（新 run 自己的 finish）仍放行以建立新身份。
      return isRunIdTerminal(child, frameRunId)
    }
    return isStaleUnidentifiedFrameForChild(child)
  }

  const failureKindFromFinishCause = (event: SubagentFinishRawValue): 'human_aborted' | 'timeout' | 'error' => {
    if (event.failureKind) return event.failureKind
    const reason = event.cause?.reason
    if (reason === 'hung' || reason === 'timeout' || reason === 'timed_out') return 'timeout'
    if (reason === 'interrupted') return event.cause?.source === 'engine' ? 'error' : 'human_aborted'
    return 'error'
  }

  const settleFinishOnBlock = (blockId: string, event: SubagentFinishRawValue): void => {
    const ref = event.ref || ''
    // GAP-4：run 身份门（finish 收口原语级防护——直配与孤儿归位共用）。
    const targetBlock = getState().messageBlocks.entities[blockId] as SubagentMessageBlock | undefined
    const targetChildId =
      normalizeOwnershipKey(targetBlock?.childSessionId) ?? normalizeOwnershipKey(event.childSessionId)
    if (targetChildId && isStaleFinishFrameForChild(event, targetChildId)) {
      logger.info('[subagent-finish] stale frame ignored (run gate)', {
        ref,
        childSessionId: targetChildId,
        frameRunId: normalizeOwnershipKey(event.runId),
        activeRunId: currentRunIdOf(targetChildId),
        blockId
      })
      return
    }
    // anyaforger-full-wiring U1a：canonical interrupted 三态（axes/terminal_resumable/resumable）。
    // - true：可续中断（自动续跑等待/可重开）→ 非终态、不写 terminal fact，registry 进 blocked；
    // - false：用户显式 stop → 继续走 cancelled 终态；
    // - null/缺省：不可判定 → fail-closed，不臆测永久取消（不改块/不转终态）。
    const eventInterrupted = event.status === 'interrupted'
    const interruptedResumable = eventInterrupted ? readCanonicalResumable(event) : undefined
    if (eventInterrupted) {
      const interruptedChildId = targetChildId ?? normalizeOwnershipKey(event.childSessionId)
      if (interruptedResumable === true) {
        if (interruptedChildId) {
          try {
            ingestInterruptedWaiting(interruptedChildId)
          } catch (error) {
            logger.debug('[subagent-finish] resumable interrupted ingest rejected (registry wins)', {
              childSessionId: interruptedChildId,
              error: error instanceof Error ? error.message : String(error)
            })
          }
        }
        logger.info('[subagent-finish] interrupted(resumable=true) → waiting auto-resume (non-terminal)', {
          ref,
          childSessionId: interruptedChildId,
          runId: normalizeOwnershipKey(event.runId)
        })
        return
      }
      if (interruptedResumable === null || interruptedResumable === undefined) {
        logger.info('[subagent-finish] interrupted(resumable=undecidable) ignored (no permanent guess)', {
          ref,
          childSessionId: interruptedChildId
        })
        return
      }
    }
    // RG-06/RG-11（2026-12-15）：finish 帧携带 runId 时登记 run 终态身份（同 run resumed 重放须忽略）；
    // 若该 runId 不同于已登记 currentRunId（含 terminal 帧缺失/乱序），视为新 run 的 finish：
    // 记录新 run 证据并允许更新本次终态展示字段（仍不改受保护的终态 status）。
    const frameRunId = normalizeOwnershipKey(event.runId)
    const priorKnownRunId = targetChildId ? currentRunIdOf(targetChildId) : null
    const newRunFinish = frameRunId !== null && priorKnownRunId !== frameRunId
    if (frameRunId && targetChildId) {
      if (newRunFinish) noteRunIdEvidence(targetChildId, frameRunId, 'new-run')
      markRunIdTerminal(targetChildId, frameRunId)
    }
    // C（2026-10-21 1.1.0）：finish 帧 status 如实映射；终态默认不可逆。
    // 唯一例外：correction=true + 失败 + 已有 DONE，且携带 cancel_reason 证据（晚到 cause）。
    // R1-2（W1-β / G1，2026-10-23）：finish 证据门——只有**明确完成族**
    //（completed/succeeded/done/success）才落 DONE；明确失败族落 FAILED；明确取消族（cancelled）
    // 落 CANCELLED（R9 P0，2026-10-27）；明确 unknown 落 UNKNOWN；其余（缺省/undefined、
    // running/pending/processing/streaming/idle、词表外如「已闭合」）一律 UNKNOWN
    //（fail-closed，禁止默认成功）。组级契约：unknown 是一等终态，不得洗成 succeeded。
    const prior = targetBlock
    const priorTerminal =
      prior?.status === MessageBlockStatus.DONE ||
      prior?.status === MessageBlockStatus.FAILED ||
      // R9 P0（2026-10-27）：CANCELLED 是与 DONE/FAILED 同级的终态——无 correction 时不得被
      // failed/再次 finish 降级（修前不在保护集 ⇒ 取消块会被后续帧覆写为 FAILED）。
      prior?.status === MessageBlockStatus.CANCELLED
    const priorUnknown = prior?.status === MessageBlockStatus.UNKNOWN
    // R9 P0：取消与失败分开——cancelled 不再并入失败族（修前 ⇒ block FAILED）。
    // U1a：interrupted(resumable=false)（用户显式 stop）同属取消族。
    const eventCancelled = event.status === 'cancelled' || (eventInterrupted && interruptedResumable === false)
    const eventFailed = event.status === 'failed' || event.status === 'error'
    const eventCompleted =
      event.status === 'completed' ||
      event.status === 'succeeded' ||
      event.status === 'done' ||
      event.status === 'success'
    const correctionAllowed = event.correction === true && eventFailed && (priorTerminal || priorUnknown)
    // RG-05（2026-12-15）：终态保护覆盖展示字段（decision/anchorPath）——无 correction 且非新 run finish
    // 的重复/冲突 finish 不改写既有终态展示文案；写入既有值保持字段级 persist 同值幂等（既有套件契约）。
    const preserveTerminal = priorTerminal && !correctionAllowed && !newRunFinish
    const nextStatus = preserveTerminal
      ? prior!.status
      : eventCancelled
        ? MessageBlockStatus.CANCELLED
        : eventFailed
          ? MessageBlockStatus.FAILED
          : eventCompleted
            ? MessageBlockStatus.DONE
            : MessageBlockStatus.UNKNOWN
    const changes: Partial<SubagentMessageBlock> = preserveTerminal
      ? {
          status: prior!.status,
          anchorPath: prior!.anchorPath,
          decision: prior!.decision
        }
      : {
          status: nextStatus,
          anchorPath: event.anchorPath,
          decision: event.decision
        }
    blockManager.smartBlockUpdate(blockId, changes, MessageBlockType.SUBAGENT, true)
    const updatedBlock = getState().messageBlocks.entities[blockId] as SubagentMessageBlock | undefined
    if (updatedBlock) {
      persistSubagentBlockFinished(blockId, changes, updatedBlock)
      if (updatedBlock.childSessionId) {
        if (correctionAllowed) {
          const at = Date.now()
          subagentStateRegistry.reconcileTerminalFromEvidence(
            updatedBlock.childSessionId,
            failureKindFromFinishCause(event),
            {
              kind: 'cancel_reason',
              id: `finish:${updatedBlock.childSessionId}:${at}`,
              source: event.cause?.source || 'bridge_task_part',
              at
            }
          )
        } else {
          // R9 P0（2026-10-27）：投影 ingest 不得成为崩溃源——block status 是投影，不是转移证据。
          // registry 已收敛为另一终态时状态机按契约 fail-loud；此处隔离，仅留痕不抛。
          try {
            subagentStateRegistry.ingestBlockStatus(updatedBlock.childSessionId, nextStatus)
          } catch (error) {
            // wave-2A（2026-12-10）：安全拒绝（无证据终态重置）属预期，降噪 warn→debug；
            // 行为不变（不抛、registry 保持权威终态）。
            logger.debug('R9 P0 safe ingest (subagent-finish): registry rejected block projection', {
              childSessionId: updatedBlock.childSessionId,
              nextStatus,
              error: error instanceof Error ? error.message : String(error)
            })
          }
        }
      }
    } else {
      logger.warn('SUBAGENT block missing from store on finish', { ref, blockId })
    }
    const finishedChildId = updatedBlock?.childSessionId ?? event.childSessionId ?? null
    if (finishedChildId) childToBlockIdMap.delete(finishedChildId)
    const finishedKernelId = normalizeOwnershipKey(event.childKernelSessionId)
    if (finishedKernelId) childKernelToBlockIdMap.delete(finishedKernelId)
    refToBlockIdMap.delete(ref)
    logger.info('SUBAGENT block updated (done)', {
      ref,
      childSessionId: finishedChildId,
      anchorPath: event.anchorPath,
      correction: correctionAllowed
    })
  }

  /**
   * R8 E4（2026-10-26，变更档 20261026_模块0_R8E4同子会话重激活.md）：
   * run 维度辅助——同一 childSessionId 的新 run 必须能把旧 run 的终止事实降为历史。
   * 只调用既有合法原语（`reopenMadokaStatus` = remove + 合法 re-ingest），不改 TRANSITIONS。
   */
  const RUN_REACTIVATED_DECISION = 'run 重激活：同一子会话再次委派，运行中'

  const parseTimeMs = (value?: string | null): number | null => {
    if (!value) return null
    const ms = Date.parse(value)
    return Number.isFinite(ms) ? ms : null
  }

  const childBlocks = (childSessionId: string): SubagentMessageBlock[] => {
    const entities = getState().messageBlocks.entities as Record<string, SubagentMessageBlock | undefined>
    return Object.values(entities).filter(
      (block): block is SubagentMessageBlock =>
        !!block && block.type === MessageBlockType.SUBAGENT && block.childSessionId === childSessionId
    )
  }

  /**
   * restored 帧证据时刻 = block **createdAt**（run 起点，GROUP_CONTRACT §1 来源 1）。
   *
   * 口径修正（2026-10-26 live 实证，见 e4/live_postfix_snapshot.json / E4.3d）：
   * 不用 `updatedAt`——它会被无关写入（Dexie 回灌 / 其它消费面 update）刷新为「当前时刻」，
   * 若拿它当「新 run 证据」会令 reload 后的历史 restored running 帧把已终止 run 复活
   *（实证：qdcfc9lb4 / 1wln91q18 的 updatedAt 被刷到 17:25:54Z，误判为新 run）。
   * `updatedAt` 只保留给「同一 run 内 asOf 残留卫生」使用（见 useSubagentRunning 注）。
   */
  const childEvidenceMs = (childSessionId: string | null | undefined): number | null => {
    const cid = normalizeOwnershipKey(childSessionId)
    if (!cid) return null
    let best: number | null = null
    for (const block of childBlocks(cid)) {
      // R8 叶 R（防反向）：restored/replay 块的 createdAt 是重放建块时刻，不是 run 起点；
      // 已终态块也不能为新 run 作证（终止后的 restored running 帧不得复活旧 run）。
      if (isRestoredReplayBlock(block)) continue
      if (deriveProjections(coerceLegacyState(block.status)).isTerminal) continue
      const ms = parseTimeMs(block.createdAt)
      if (ms !== null && (best === null || ms > best)) best = ms
    }
    return best
  }

  /** 新 run 证据成立：同 child 终态块回 WRITING + 清 stale authority decision（字段级 persist）。 */
  const reopenChildBlocksAsRunning = (childSessionId: string, options?: { preserveReplayMark?: boolean }): void => {
    for (const block of childBlocks(childSessionId)) {
      const isTerminal = deriveProjections(coerceLegacyState(block.status)).isTerminal
      const staleDecision = isStaleTerminalDecision(block.decision)
      const isReplayBlock = isRestoredReplayBlock(block)
      if (!isTerminal && !staleDecision && !isReplayBlock) continue
      const changes: Partial<SubagentMessageBlock> = { decision: RUN_REACTIVATED_DECISION }
      // R8 叶 R：真新 run 复用曾由 restored 帧建过的确定性块时清 replay 标记。
      // 2026-12-17：restored 权威状态消费不是真新 run 证据，不得清 replay 标记（否则后续
      // replay 判定失效、旧 run 再被复活）。
      if (isReplayBlock && !options?.preserveReplayMark) {
        changes.metadata = { ...(block.metadata ?? {}), eurekaRestored: false }
      }
      if (isTerminal) changes.status = MessageBlockStatus.WRITING
      blockManager.smartBlockUpdate(block.id, changes, MessageBlockType.SUBAGENT, true)
      const updated = getState().messageBlocks.entities[block.id] as SubagentMessageBlock | undefined
      if (updated) persistSubagentBlockFinished(block.id, changes, updated)
    }
  }

  /**
   * C1（2026-12-17 人类裁决）：restored interrupted 三态的非运行落点——已有未终态块
   * （含 stale WRITING）不得继续呈现运行中，落为第三态/取消终态；已终态块不降级。
   */
  const settleRestoredInterruptedBlocks = (
    childSessionId: string,
    nextStatus: MessageBlockStatus,
    decision: string
  ): void => {
    for (const block of childBlocks(childSessionId)) {
      const terminal = deriveProjections(coerceLegacyState(block.status)).isTerminal
      // UNKNOWN（第三态）与 legacy SUCCESS/ERROR 污染态允许被 interrupted 终态改写为 CANCELLED；
      // 其它真实终态（DONE/FAILED/CANCELLED）不降级。
      const upgradableOnCancel =
        nextStatus === MessageBlockStatus.CANCELLED &&
        (block.status === MessageBlockStatus.UNKNOWN ||
          block.status === MessageBlockStatus.SUCCESS ||
          block.status === MessageBlockStatus.ERROR)
      if (terminal && !upgradableOnCancel) continue
      if (block.status === nextStatus && block.decision === decision) continue
      const changes: Partial<SubagentMessageBlock> = { status: nextStatus, decision }
      blockManager.smartBlockUpdate(block.id, changes, MessageBlockType.SUBAGENT, true)
      const updated = getState().messageBlocks.entities[block.id] as SubagentMessageBlock | undefined
      if (updated) persistSubagentBlockFinished(block.id, changes, updated)
    }
  }

  /**
   * C1：interrupted(resumable=null/缺失) 非运行停靠——仅当 registry 仍处运行投影时
   * 落到合法等待态 blocked（不重开 running、不臆测永久终态）。
   */
  const parkInterruptedUndecidable = (childSessionId: string): void => {
    try {
      const rec = subagentStateRegistry.get(childSessionId)
      if (deriveProjections(rec.state).isRunning) {
        subagentStateRegistry.driveTo(childSessionId, 'blocked')
      }
    } catch {
      /* terminal/legal-edge rejected: keep existing non-running state */
    }
  }

  /**
   * R1-2（W1-β / G1，2026-10-23）：restored 早退路径的**权威状态消费**。
   *
   * 早退（块已在场 / 本 topic 已有同 child 块）只省「建块」，不得丢弃帧载荷里的权威状态戳
   *（M 轨产：busy mirror / 父 task part 缓存）。修前两处早退裸 return ⇒ 同 child 历史
   * `done` 块在 `subagent-start {restored:true,status:'running'}` 后 registry 仍停留
   * `succeeded`（假完成）。本函数只消费**帧内已给的权威戳**：
   * - `running` ⇒ 运行态；registry 已终态（含 `unknown`）时经既有 `reopenMadokaStatus`
   *   原语走 legal path `requested→spawning→running`（`unknown→running` 边未授权，不得
   *   直接 apply）；
   * - `succeeded` / `failed` ⇒ 对应终态（经 `ingestMadokaStatus` 合法路径）；
   * - 缺省 / 词表外 ⇒ **不伪造**（保持现态，绝不洗成 succeeded）。
   * 不新建第二状态源、不改 `TRANSITIONS`、不改 schema。
   */
  const consumeRestoredAuthorityStatus = (
    childSessionId: string | null | undefined,
    status: string | undefined,
    reason: 'duplicate-in-message' | 'restored-duplicate-in-topic',
    evidenceAtMs?: number | null,
    options?: { resumable?: boolean | null; freshRun?: boolean }
  ): void => {
    const cid = normalizeOwnershipKey(childSessionId)
    if (!cid) return
    // C1（2026-12-17 人类裁决）：canonical interrupted 三态不得呈现为 running/等待自动续跑；
    // true→blocked（已中断·可续，非运行）、false→cancelled、null/缺失→非运行（不重开 running）。
    if (status === 'interrupted') {
      const resumable = options?.resumable
      if (resumable === true) {
        try {
          ingestInterruptedWaiting(cid)
        } catch (error) {
          logger.debug('subagent-start(restored) resumable interrupted ingest rejected (registry wins)', {
            childSessionId: cid,
            error: error instanceof Error ? error.message : String(error)
          })
        }
        settleRestoredInterruptedBlocks(cid, MessageBlockStatus.UNKNOWN, '权威状态戳：已中断·可续（非运行）')
        logger.info('subagent-start(restored) interrupted(resumable=true) → waiting blocked (non-running)', {
          childSessionId: cid,
          reason
        })
        return
      }
      if (resumable === false) {
        try {
          subagentStateRegistry.ingestMadokaStatus(cid, 'interrupted', undefined, false)
        } catch (error) {
          logger.debug('subagent-start(restored) permanent interrupted ingest rejected (registry wins)', {
            childSessionId: cid,
            error: error instanceof Error ? error.message : String(error)
          })
        }
        settleRestoredInterruptedBlocks(cid, MessageBlockStatus.CANCELLED, '权威状态戳：已中断·不可续（用户显式终止）')
        logger.info('subagent-start(restored) interrupted(resumable=false) → cancelled (terminal)', {
          childSessionId: cid,
          reason
        })
        return
      }
      parkInterruptedUndecidable(cid)
      settleRestoredInterruptedBlocks(cid, MessageBlockStatus.UNKNOWN, '权威状态戳：已中断·可续性不可判定（非运行）')
      logger.info('subagent-start(restored) interrupted(resumable=undecidable) → non-running (no reopen)', {
        childSessionId: cid,
        reason
      })
      return
    }
    if (status === 'running') {
      // R8 E4：restored running 必须过「证据时刻 > fact.endedAt」门（GROUP_CONTRACT §2）——
      // 历史重放帧不得复活已终止 run。
      const fact = latestTerminalFactOf(cid)
      const evidence =
        typeof evidenceAtMs === 'number' && Number.isFinite(evidenceAtMs) ? evidenceAtMs : null
      if (fact) {
        if (isTerminalFactActiveForRun(fact, evidence)) {
          logger.info('subagent-start(restored) running rejected: terminal fact still active for this run', {
            childSessionId: cid,
            status,
            reason,
            evidenceAtMs: evidence
          })
          return
        }
        if (evidence === null) {
          logger.info('subagent-start(restored) running rejected: no evidence time (fail-closed)', {
            childSessionId: cid,
            status,
            reason
          })
          return
        }
        noteRunStartEvidence(cid, evidence, 'restored-running-authority')
      } else if (options?.freshRun !== true && evidence === null) {
        // C1 问题5（2026-12-17）：无 terminal fact 且无 fresh-run 证据 —— restored 重放帧不是
        // 新 run 证据，不得重开 restored replay/终态块为 WRITING，也不得把 registry 驱动回 running。
        logger.info('subagent-start(restored) running rejected: no terminal fact and no fresh-run evidence', {
          childSessionId: cid,
          status,
          reason,
          evidenceAtMs: evidence
        })
        return
      }
      // W2：无 fact 分支同步重开终态块（仅当证据门放行：fresh-run 证据/时间晚于 fact）；
      // 有 fact 时上方 fail-closed 门仍拦截历史重放（不反复活旧 run）。
      reopenChildBlocksAsRunning(cid, { preserveReplayMark: true })
      // 终态（succeeded/failed/unknown）× 权威 running：重开原语；非终态直接驱动。
      if (isTerminalState(subagentStateRegistry.project(cid).state)) {
        subagentStateRegistry.reopenMadokaStatus(cid, 'running')
      } else {
        subagentStateRegistry.ingestMadokaStatus(cid, 'running')
      }
      logger.info('subagent-start(restored) authority status consumed', { childSessionId: cid, status, reason })
      return
    }
    if (status === 'succeeded' || status === 'failed') {
      subagentStateRegistry.ingestMadokaStatus(cid, status)
      logger.info('subagent-start(restored) authority terminal consumed', { childSessionId: cid, status, reason })
    }
  }

  /**
   * 孤儿 finish 归位（F21 R18 J2-1）：start 建块 + 配对表就位后同 tick 消费匹配项。
   * 匹配判据（id 键优先；ref 仅对**无任何 id** 的条目兜底——f8「同 ref 多次委派」防误配）：
   * ① entry.cherryId ∧ start.cherryId 相等；② entry.kernelId ∧ start.kernelId 相等；
   * ③ entry 无 id ∧ entry.ref 非空 ∧ 与 start.ref 相等（D4 案例形态：ref-only finish）。
   */
  const consumeOrphanFinishesForStart = (
    start: { ref: string; cherryId: string | null; kernelId: string | null },
    blockId: string | null
  ): void => {
    if (orphanFinishes.length === 0 || !blockId) return
    pruneOrphanFinishes(Date.now())
    if (orphanFinishes.length === 0) return
    const remaining: OrphanFinishEntry[] = []
    let consumed = 0
    for (const entry of orphanFinishes) {
      const matched =
        (entry.cherryId !== null && start.cherryId !== null && entry.cherryId === start.cherryId) ||
        (entry.kernelId !== null && start.kernelId !== null && entry.kernelId === start.kernelId) ||
        (entry.cherryId === null && entry.kernelId === null && entry.ref !== '' && entry.ref === start.ref)
      if (!matched) {
        remaining.push(entry)
        continue
      }
      settleFinishOnBlock(blockId, entry.event)
      consumed++
    }
    if (consumed > 0) {
      orphanFinishes.splice(0, orphanFinishes.length, ...remaining)
      logger.info('[subagent-finish] orphan finish consumed on block creation', {
        consumed,
        blockId,
        ref: start.ref,
        remaining: remaining.length
      })
    }
  }

  /**
   * F19 R4a（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md）：restored 补产帧的
   * **逐会话（topic）作用域**占位检查。
   *
   * 订阅补产（主进程 restoreDelegationBlocksForView）在每次视图打开时对**该层直接子**重发
   * restored 帧；重开视图 = 新 assistant 消息 ⇒ 逐消息的 `findBlockIdByKey` 不命中旧块 ⇒
   * 重复走建块路径（同 child 消息引用重复附着 + 冷建 assistant 消息；块 id 虽确定性键不增行，
   * 引用面已违反「重复事件不重登/不重块」）。本检查在 restored 分支前置：本 topic 下
   * （跨 messageId）已有同 childSessionId 的 SUBAGENT 块 ⇒ skip。仅约束 restored 帧——
   * live 帧逐消息幂等语义不变（非重复建块职责在 DataSource R1 胜者去重）。
   *
   * F21 R13-C 案3（2026-10-11，变更档 .trae/documents/20261011_模块8_R13C_委派双渲染.md §1.3）：
   * 旧实现以 `messages[sub.messageId]` 解析既有块的 topic——UPC rekey
   * （BlockManager.executePendingRekey → newMessage.rekeyMessage）移除 live stub 实体后，
   * 块对象的 `messageId` 可**悬空**（指向已不存在 stub；本会话实证 messageId=008b8dfc…、
   * entities 无该键、kmm 表证明已 rekey 至 round_msg_*）⇒ 解析恒 undefined ⇒ 本检查 fail-open
   * 返回 false ⇒ **重复建块 + 向补产 carrier 消息重复附着**（人类可见「上面一条、下面又一条」
   * 双渲染；同族亦产生同消息内 [SUB,SUB] 双引用）。现改为**优先经 topic 消息引用面扫描**：
   * topicIds → 各 message.blocks → 块实体按 (type=SUBAGENT ∧ childSessionId) 命中——不再依赖
   * 块自身 messageId 可解析性；`messageIdsByTopic` 缺失（测试桩/异常形态）时回退旧路径，
   * fail-open 纪律保持（不新增阻塞面）。
   */
  const hasRestoredBlockInTopic = (childSessionId: string): boolean => {
    if (!childSessionId) return false
    const state = getState()
    const messages = state.messages?.entities as
      | Record<string, { topicId?: string; blocks?: string[] } | undefined>
      | undefined
    if (!messages) return false // 测试桩/异常形态缺 messages 面：fail-open 保持旧行为

    // F21 R13-C：主判据——topic 引用面扫描（对 rekey 悬空 messageId 免疫）。
    const topicMessageIds = (state.messages as { messageIdsByTopic?: Record<string, string[]> } | undefined)
      ?.messageIdsByTopic?.[topicId]
    if (Array.isArray(topicMessageIds)) {
      for (const messageId of topicMessageIds) {
        const message = messages[messageId]
        if (!message || !Array.isArray(message.blocks)) continue
        for (const blockId of message.blocks) {
          const block = state.messageBlocks.entities[blockId] as SubagentMessageBlock | undefined
          if (block && block.type === MessageBlockType.SUBAGENT && block.childSessionId === childSessionId) {
            return true
          }
        }
      }
    }

    // 回退（旧法，最大兼容）：块 messageId 直指本 topic 消息（messageIdsByTopic 缺失形态）。
    for (const block of Object.values(state.messageBlocks.entities)) {
      const sub = block as SubagentMessageBlock | undefined
      if (!sub || sub.type !== MessageBlockType.SUBAGENT || sub.childSessionId !== childSessionId) continue
      const message = messages[sub.messageId]
      if (message && message.topicId === topicId) return true
    }
    return false
  }

  /**
   * F20 批4 R-1/B1（2026-10-13，主档 §三 P0-B1 + §五-2）：UNKNOWN 块 × 权威 running 的
   * **写回通道**——建块即反查返回 running 时不再裸 return：对同 child 全部 UNKNOWN 块
   * （R2 全量迭代同构：跨 messageId 既有第三态块一并收敛）执行 D-3 同款**重开原语**
   * （registry `reopenMadokaStatus` = remove+re-ingest ⇒ 投影 running；契约
   * unknown→running 边未授权，原语绕开〔主档 §五-2 冻结〕）+ 块写回 WRITING
   * （smartBlockUpdate + 字段级 persist 写通 Dexie——C3 幂等纪律）。
   *
   * 刀口纪律：仅权威源信号（ok===true〔调用方守卫〕∧ mapMadokaStatus→running）；
   * coverable = 仅 UNKNOWN（终态/活体不写回——终态写回语义零变化，不降级他人终态）；
   * 防抖 = 同 child 15s 冷却（实例闭包级记账——重复触发由 coverable 过滤 + 逐 topic
   * 去重兜底，冷却窗防 churn 重发帧的冗余写回；见 RESTORED_RUNNING_WRITEBACK_COOLDOWN_MS 注）。
   */
  const restoredRunningWritebackAt = new Map<string, number>()
  const writeBackUnknownToRunning = (childSessionId: string, kernelStatus: string, deliveredBlockId: string): void => {
    // C1（2026-12-17）：canonical interrupted 三态是明确的非运行语义，绝不得走 running 写回。
    if (kernelStatus === 'interrupted') {
      logger.info('F20 批4 B1 skipped: interrupted status is non-running (C1)', {
        childSessionId,
        kernelStatus,
        deliveredBlockId
      })
      return
    }
    // R8 E4：宿主已确认终止且该 fact 对本 run 仍有效 ⇒ 权威反查不得把已终止 run 洗回运行中
    //（fail-closed）。新 run 已 supersede 旧 fact 时 terminalFactOf 返回 undefined，正常放行。
    if (terminalFactOf(childSessionId)) {
      logger.info('F20 批4 B1 skipped: terminal fact still active for this run (fail-closed)', {
        childSessionId,
        kernelStatus,
        deliveredBlockId
      })
      return
    }
    const now = Date.now()
    const prev = restoredRunningWritebackAt.get(childSessionId)
    if (prev && now - prev < RESTORED_RUNNING_WRITEBACK_COOLDOWN_MS) return
    restoredRunningWritebackAt.set(childSessionId, now)
    const entities = getState().messageBlocks.entities as Record<string, SubagentMessageBlock | undefined>
    const coverable = Object.values(entities).filter(
      (block): block is SubagentMessageBlock =>
        !!block &&
        block.type === MessageBlockType.SUBAGENT &&
        block.childSessionId === childSessionId &&
        block.status === MessageBlockStatus.UNKNOWN
    )
    if (coverable.length === 0) return
    subagentStateRegistry.reopenMadokaStatus(childSessionId, kernelStatus)
    let covered = 0
    for (const block of coverable) {
      const changes: Partial<SubagentMessageBlock> = {
        status: MessageBlockStatus.WRITING,
        decision: '权威对账：子会话仍在运行，已恢复运行态'
      }
      blockManager.smartBlockUpdate(block.id, changes, MessageBlockType.SUBAGENT, true)
      const updated = getState().messageBlocks.entities[block.id] as SubagentMessageBlock | undefined
      if (updated) {
        persistSubagentBlockFinished(block.id, changes, updated)
        covered++
      }
    }
    if (covered > 0) {
      logger.info('F20 批4 B1: restored UNKNOWN block re-opened by authority running', {
        childSessionId,
        kernelStatus,
        coveredBlocks: covered,
        deliveredBlockId
      })
    }
  }

  /**
   * F19 批次2 Task 2.4（E1 C4 核态对账覆盖）：restored 第三态块的**反查命中覆盖**。
   *
   * - 通道：window.api.agentSessionStream.getGovernanceChildStatus（与 AgentChat S3b
   *   自愈同 IPC 通道；actor = 归属父会话 parentSessionId，SB4b/O1「谁在发起」）。
   * - 命中真实终态（mapMadokaStatus → succeeded/failed）⇒ 第三态被真实终态覆盖
   *   （DONE/FAILED）——不锁死（spec E1.2 C4；状态机侧 = 契约可逆转移 unknown→终态）。
   * - 未命中（!ok——task 类子会话无治理事务）/ 非终态（running 等）/ 无 window.api
   *   （测试环境）⇒ 保持第三态（V1.2）；自愈对 task 类的扩展覆盖 = E2/Task 3（本批不做）。
   * - 覆盖守卫：可覆盖集 = 第三态 UNKNOWN + legacy 'success'/'error' 污染态；真实终态
   *   （DONE/FAILED）与活跃态（WRITING）不覆盖——真实 finish 抢先收口不二次写。
   *
   * F19 R2（2026-10-06，e6c #1/#2，变更档 20261006_模块0_F19R2覆盖竞态与状态分叉.md）：
   * - **全量迭代**：覆盖对**同 childSessionId 的全部可覆盖块**（跨 messageId 的既有
   *   第三态块一并收敛——e6c 实测同 child 多块形态；不按签名/交付块短路）；
   * - **终态写通 Dexie**：每块覆盖时字段级 persist（C3 幂等模式）——旧实现守卫跳过时
   *   连 Dexie 写通一并取消 ⇒ store↔Dexie 分叉 ⇒ 重载回退第三态（e6c xt6b15yvx）；
   * - **禁降级**：覆盖只升终态（UNKNOWN/污染态 → DONE/FAILED），绝不写 UNKNOWN 覆盖
   *   已有终态；DONE/FAILED 一经写入不被后续反查回滚。
   */
  const reconcileRestoredTerminal = (
    childSessionId: string,
    actorSessionId: string | undefined,
    deliveredBlockId: string
  ): void => {
    const bridge = (window as unknown as {
      api?: { agentSessionStream?: { getGovernanceChildStatus?: (id: string, actor?: string) => Promise<unknown> } }
    }).api?.agentSessionStream?.getGovernanceChildStatus
    if (typeof bridge !== 'function') {
      logger.debug('F19 E1 C4: window.api unavailable — third state kept', { childSessionId })
      return
    }
    void Promise.resolve(bridge(childSessionId, actorSessionId))
      .then((raw) => {
        const result = raw as {
          ok?: boolean
          status?: string
          decision?: string
          resumable?: boolean | null
          terminal_resumable?: boolean | null
          axes?: { terminal_resumable?: boolean | null } | null
        } | null
        if (!result || !result.ok || !result.status) return
        // U1a：canonical interrupted 三态透传（不把 resumable=true 压成 cancelled 终态）。
        const resultResumable = readCanonicalResumable(result)
        if (result.status === 'interrupted') {
          // C1（人类 2026-12-17 裁决）：interrupted 三态一律非运行；restored 新建时若带
          // status='running' 已落 WRITING，这里必须同步降为非运行块（复核 F3 收口）。
          if (resultResumable === true) {
            try {
              ingestInterruptedWaiting(childSessionId)
            } catch (error) {
              logger.debug('F19 E1 C4: resumable interrupted ingest rejected (registry wins)', {
                childSessionId,
                error: error instanceof Error ? error.message : String(error)
              })
            }
            settleRestoredInterruptedBlocks(
              childSessionId,
              MessageBlockStatus.UNKNOWN,
              '权威状态戳：已中断·可续（非运行）'
            )
            logger.info('F19 E1 C4: interrupted(resumable=true) → interrupted·resumable (non-running, keep third state)', {
              childSessionId,
              deliveredBlockId
            })
            return
          }
          if (resultResumable === false) {
            try {
              subagentStateRegistry.ingestMadokaStatus(childSessionId, 'interrupted', undefined, false)
            } catch (error) {
              logger.debug('F19 E1 C4: permanent interrupted ingest rejected (registry wins)', {
                childSessionId,
                error: error instanceof Error ? error.message : String(error)
              })
            }
            settleRestoredInterruptedBlocks(
              childSessionId,
              MessageBlockStatus.CANCELLED,
              '权威状态戳：已中断·不可续（用户显式终止）'
            )
            logger.info('F19 E1 C4: interrupted(resumable=false) → cancelled (non-running)', {
              childSessionId,
              deliveredBlockId
            })
            return
          }
          parkInterruptedUndecidable(childSessionId)
          settleRestoredInterruptedBlocks(
            childSessionId,
            MessageBlockStatus.UNKNOWN,
            '权威状态戳：已中断·可续性不可判定（非运行）'
          )
          logger.info('F19 E1 C4: interrupted(resumable=undecidable) → non-running (keep third state)', {
            childSessionId,
            deliveredBlockId
          })
          return
        }
        const settle = resultResumable !== undefined ? mapMadokaStatus(result.status, resultResumable) : mapMadokaStatus(result.status)
        // F20 批4 R-1/B1（主档 §三 P0-B1）：权威 running 不再裸 return——UNKNOWN 块经
        // D-3 同款重开原语写回 WRITING（registry reopenMadokaStatus + 块写回 + persist；
        // 15s 冷却防抖）。修前 `!isTerminal ⇒ return`：反查 100% 成功也白查（13/13 全
        // running 桥日志实证）⇒ UNKNOWN 栖息。终态语义零变化（下方覆盖路径不动）。
        if (settle && settle.to === 'running') {
          writeBackUnknownToRunning(childSessionId, result.status, deliveredBlockId)
          return
        }
        const interruptedCancelled = result.status === 'interrupted' && resultResumable === false
        if (!settle || settle.to === 'blocked') return
        if (!deriveProjections(settle.to).isTerminal && !interruptedCancelled) return
        if (settle.to !== 'succeeded' && settle.to !== 'failed' && !interruptedCancelled) return
        const terminalStatus =
          settle.to === 'failed'
            ? MessageBlockStatus.FAILED
            : settle.to === 'cancelled'
              ? MessageBlockStatus.CANCELLED
              : MessageBlockStatus.DONE
        // R2 全量迭代：同 child 的所有可覆盖块（第三态 UNKNOWN + legacy 污染态）
        const entities = getState().messageBlocks.entities as Record<string, SubagentMessageBlock | undefined>
        const coverable = Object.values(entities).filter(
          (block): block is SubagentMessageBlock =>
            !!block &&
            block.type === MessageBlockType.SUBAGENT &&
            block.childSessionId === childSessionId &&
            (block.status === MessageBlockStatus.UNKNOWN ||
              block.status === MessageBlockStatus.SUCCESS ||
              block.status === MessageBlockStatus.ERROR)
        )
        let covered = 0
        for (const block of coverable) {
          const changes: Partial<SubagentMessageBlock> = {
            status: terminalStatus,
            decision: result.decision
          }
          blockManager.smartBlockUpdate(block.id, changes, MessageBlockType.SUBAGENT, true)
          const updated = getState().messageBlocks.entities[block.id] as SubagentMessageBlock | undefined
          if (updated) {
            persistSubagentBlockFinished(block.id, changes, updated) // 终态写通 Dexie（C3 幂等）
            covered++
          }
        }
        if (covered > 0) {
          if (resultResumable !== undefined) {
            subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status, undefined, resultResumable)
          } else {
            subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status)
          }
          logger.info('F19 E1 C4 + R2: restored third state covered by governance terminal', {
            childSessionId,
            kernelStatus: result.status,
            blockStatus: terminalStatus,
            coveredBlocks: covered,
            deliveredBlockId
          })
        }
      })
      .catch((error) => {
        logger.warn('F19 E1 C4: governance reconcile failed (third state kept)', { childSessionId, error })
      })
  }

  /**
   * 处理 subagent-start：创建 SUBAGENT block（状态 writing）。
   * 复用 thinking/tool 的 placeholder 转换模式：占位符存在则转换，否则新建 block。
   */
  const handleSubagentStart = (event: SubagentStartRawValue): void => {
    const ref = event.ref || ''
    const startChildId = normalizeOwnershipKey(event.childSessionId)
    const startKernelId = normalizeOwnershipKey(event.childKernelSessionId)
    const isResumed = event.resumed === true
    // §5.2：主键 = childSessionId；仅当 childSessionId 相同（真重复）才幂等 skip。
    // W2：核 id 索引腿补充（resumed 帧契约带 childKernelSessionId）。
    let existingBlockId = findBlockIdByKey(event.childSessionId, ref)
    if (!existingBlockId && startKernelId) {
      const kernelHit = childKernelToBlockIdMap.get(startKernelId)
      if (kernelHit && getState().messageBlocks.entities[kernelHit]) existingBlockId = kernelHit
    }
    const existingBlock = existingBlockId
      ? (getState().messageBlocks.entities[existingBlockId] as SubagentMessageBlock | undefined)
      : undefined

    // W2（2026-12-15）冻结契约：复活/新 run 正向帧（resumed:true）在 replay/duplicate 判定
    // **之前**消费。序：记录新 run 证据 → 作废旧 fact → registry 重开 running → 块回 WRITING。
    // 幂等：同 (childId, runId) 重复帧无副作用；无现存块则继续走正常建块（不按 replay）。
    if (isResumed) {
      // RG-12（2026-12-15）：resumed 帧必须携带 childSessionId；缺 child 不得凭 ref 回退命中重开
      // 既有 child（fail-closed，零副作用）。
      if (!startChildId) {
        logger.warn('subagent-start(resumed) missing childSessionId — ignored (fail-closed)', {
          ref,
          childKernelSessionId: event.childKernelSessionId ?? null
        })
        return
      }
      const resumedChildId = startChildId
      const runId = normalizeOwnershipKey(event.runId)
      const runKey = runId ? `${resumedChildId}\u0000${runId}` : null
      // RG-06/RG-11（2026-12-15）：同 runId 的 resumed 帧若该 run 已确认终态（finish/terminal 登记
      // 或同 run 未 superseded 终态 fact），按 replay 忽略——不得复活已终止 run / 作废其终态 fact。
      const replayCandidateBlock =
        existingBlock ?? getState().messageBlocks.entities[childBlocks(resumedChildId)[0]?.id ?? ''] ?? childBlocks(resumedChildId)[0]
      const latestFactForReplay = latestTerminalFactOf(resumedChildId)
      const sameRunTerminalReplay = (() => {
        if (!runId) return false
        if (isRunIdTerminal(resumedChildId, runId)) return true
        if (!latestFactForReplay || latestFactForReplay.supersededAt) return false
        const factRunId = normalizeOwnershipKey(latestFactForReplay.runId)
        const activeRunId = currentRunIdOf(resumedChildId)
        const sameRunIdentity = factRunId === runId || activeRunId === runId
        if (!sameRunIdentity) return false
        // restored 重放占位块（历史重放身份待核）仍允许被正向 resumed 重开（既有 GAP-3/ADV-1 兼容）。
        if (isRestoredReplayBlock(replayCandidateBlock)) return false
        // 未来 endedAt（时钟偏差/异常事实）不作 replay 依据，按正向 resumed 证据处理。
        const endedMs = Date.parse(latestFactForReplay.endedAt)
        if (Number.isFinite(endedMs) && endedMs > Date.now()) return false
        return true
      })()
      if (sameRunTerminalReplay) {
        markResumedRunHandled(runKey as string)
        logger.info('subagent-start(resumed) ignored: run already terminal (replay)', {
          ref,
          childSessionId: resumedChildId,
          runId
        })
        if (existingBlockId) {
          consumeOrphanFinishesForStart(
            { ref, cherryId: startChildId, kernelId: startKernelId },
            existingBlockId
          )
        }
        return
      }
      if (resumedChildId) {
        const blocksToReopen = childBlocks(resumedChildId).filter((block) => {
          const terminal = deriveProjections(coerceLegacyState(block.status)).isTerminal
          return terminal || isStaleTerminalDecision(block.decision) || isRestoredReplayBlock(block)
        })
        const registryRec = subagentStateRegistry.get(resumedChildId)
        const registryRunning =
          subagentStateRegistry.has(resumedChildId) && deriveProjections(registryRec.state).isRunning
        const runIdChanged = runId ? currentRunIdOf(resumedChildId) !== runId : false
        const noStateChange = blocksToReopen.length === 0 && registryRunning && !runIdChanged
        if (runKey && (handledResumedRuns.has(runKey) || noStateChange)) {
          markResumedRunHandled(runKey)
          logger.debug('subagent-start(resumed) duplicate frame skipped (idempotent)', {
            ref,
            childSessionId: resumedChildId,
            runId
          })
          if (existingBlockId) {
            consumeOrphanFinishesForStart(
              { ref, cherryId: startChildId, kernelId: startKernelId },
              existingBlockId
            )
          }
          return
        }
        if (!runKey && noStateChange) {
          logger.debug('subagent-start(resumed) no state change', { ref, childSessionId: resumedChildId })
          if (existingBlockId) {
            consumeOrphanFinishesForStart(
              { ref, cherryId: startChildId, kernelId: startKernelId },
              existingBlockId
            )
          }
          return
        }
        if (runKey) markResumedRunHandled(runKey)
        if (runId) noteRunIdEvidence(resumedChildId, runId, 'new-run')
        else {
          noteRunStartEvidence(resumedChildId, Date.now(), 'resumed-frame')
          // RG-07（2026-12-15）：无 runId 的正向 resumed 帧仍须使旧 fact 失活（含 endedAt 在未来
          // 的时钟偏差场景），避免「块 WRITING 但读面被 fact 压制」自相矛盾。
          supersedeTerminalFactForNewRun(resumedChildId, 'resumed-frame')
        }
        // GAP-4：登记 resumed 新 run 活跃标记（刷新 grace 窗；同 child 新 resumed 覆盖）。
        markResumedRunActive(resumedChildId, runId)
        if (!registryRunning || runIdChanged) {
          subagentStateRegistry.reopenMadokaStatus(resumedChildId, 'running')
        }
        reopenChildBlocksAsRunning(resumedChildId)
        logger.info('subagent-start(resumed) new run applied', {
          ref,
          childSessionId: resumedChildId,
          runId,
          existingBlockId
        })
      } else {
        logger.warn('subagent-start(resumed) missing childSessionId — fallthrough to normal create', {
          ref,
          childKernelSessionId: event.childKernelSessionId ?? null
        })
      }
      if (existingBlockId) {
        consumeOrphanFinishesForStart(
          { ref, cherryId: startChildId, kernelId: startKernelId },
          existingBlockId
        )
        return
      }
    }

    // R8 E4 修正（2026-10-26 现场回归）：`restored` 缺失 ≠ 新 run。宿主/桥重启后会把
    // 旧 child 以 live start 形态重发（ref/childId/task 与既有块相同），若按「非 restored」
    // 无条件重开，会把历史终止块全部复活（实测 4/4 旧 cancelled 在 restart 后变 writing）。
    // 「新 run」证据 = 已登记块存在旧 terminal fact ∧ start.task 与旧块 task 不同
    //（用户语义层再次委派通常给新任务）；restored=true 或同 task 重发一律按 replay 处理。
    // W2 修正：succeeded 旧块可能无 terminal fact —— 既有块本身为终态（DONE/SUCCESS/
    // FAILED/ERROR/CANCELLED/UNKNOWN）亦为 prior terminal 证据（仅既有块终态且无 resumed
    // 帧时按 replay 处理；不同 task 仍是真新 run，R8 语义保持）。
    const eventTask = typeof event.task === 'string' ? event.task.trim() : ''
    const priorFactChildId = startChildId ?? normalizeOwnershipKey(existingBlock?.childSessionId)
    const hasPriorTerminal =
      Boolean(latestTerminalFactOf(priorFactChildId)) || isPriorTerminalBlockStatus(existingBlock?.status)
    const replayStart = isResumed
      ? false
      : isReplaySubagentStart({
          restored: event.restored,
          eventTask,
          existing: existingBlock,
          hasPriorTerminal
        })
    if (startChildId && !replayStart && !isResumed) {
      // RG-09（2026-12-15）：同 child 同 task 的重复 live-start（既有块已活跃且 registry 非终态）
      // 幂等：不重复 noteRunStartEvidence（不刷新 runStart/不重复 notify）、不重复写块。
      const currentRecord = subagentStateRegistry.get(startChildId)
      const existingActive =
        !!existingBlock && !deriveProjections(coerceLegacyState(existingBlock.status)).isTerminal
      const registryTerminal =
        subagentStateRegistry.has(startChildId) && deriveProjections(currentRecord.state).isTerminal
      const duplicateActiveLiveStart = existingActive && !registryTerminal
      if (!duplicateActiveLiveStart) {
        // ADV-2（2026-12-15）：真新 run 边界（非 replay live-start）轮换 run 身份——
        // 旧 currentRunId/旧 fact runId 注销为已终态，使旧 run finish/terminal 重放 stale 忽略；
        // 新 run 自己的 finish（新 runId 或之后证据）仍可正常建立身份并结算。
        rotateRunIdentityForNewRun(startChildId)
        noteRunStartEvidence(startChildId, Date.now(), 'live-start')
        const current = subagentStateRegistry.get(startChildId)
        if (!subagentStateRegistry.has(startChildId) || deriveProjections(current.state).isTerminal) {
          subagentStateRegistry.reopenMadokaStatus(startChildId, 'running')
        }
        reopenChildBlocksAsRunning(startChildId)
      }
    }
    if (existingBlockId) {
      logger.debug('subagent-start duplicate (childSessionId matched), skip create', {
        ref,
        childSessionId: event.childSessionId ?? null,
        blockId: existingBlockId
      })
      // F21 R18 J2-1：重复 start（块已在场）——孤儿缓冲仍按本帧身份归位（建块路径未触发
      // 的窄窗；匹配判据同消费函数注，settle 幂等）。
      consumeOrphanFinishesForStart(
        {
          ref,
          cherryId: normalizeOwnershipKey(event.childSessionId),
          kernelId: normalizeOwnershipKey(event.childKernelSessionId)
        },
        existingBlockId
      )
      // R1-2：早退只省建块，权威状态戳必须消费（修前裸 return 丢弃 ⇒ registry 停留 succeeded）。
      // R8 E4：携带块证据时刻（updatedAt ?? createdAt）供 restored running 时间门求值。
      if (event.restored === true) {
        consumeRestoredAuthorityStatus(
          event.childSessionId,
          event.status,
          'duplicate-in-message',
          childEvidenceMs(event.childSessionId),
          { resumable: readCanonicalResumable(event), freshRun: isResumed }
        )
      }
      return
    }
    // F19 R4a：restored 帧逐会话（topic）作用域占位检查——重开视图（新 assistant 消息）时
    // 防重复附着（见 hasRestoredBlockInTopic 注）。
    if (event.restored === true && typeof event.childSessionId === 'string' && event.childSessionId.trim() !== '') {
      if (hasRestoredBlockInTopic(event.childSessionId)) {
        logger.debug('subagent-start(restored) duplicate in topic, skip create', {
          ref,
          childSessionId: event.childSessionId,
          topicId
        })
        // R1-2：topic 级早退同样不得丢弃权威状态戳（与 message 级同语义）。
        // R8 E4：同 message 级携带块证据时刻（时间门）。
        consumeRestoredAuthorityStatus(
          event.childSessionId,
          event.status,
          'restored-duplicate-in-topic',
          childEvidenceMs(event.childSessionId),
          { resumable: readCanonicalResumable(event), freshRun: isResumed }
        )
        return
      }
    }

    // 四轴语义模型（E53）：身份经注册表查表派生；缺省/非法一律中性 unknown——
    // 不得冒充 Homura/governance（原 `?? { name:'Homura', kind:'governance' }` 已废除）。
    const identity = safeResolve({ name: event.subagent?.name, kind: event.subagent?.kind })
    // E51-c 二批 + F19 批次2 Task 2（E1，2026-10-05）：历史重放帧（restored=true）诞生即
    // **显式第三态**（MessageBlockStatus.UNKNOWN =「历史重放·未判定」）+ 显式 decision
    // ——E51-c 三要素保持：终态（不滞留 WRITING）、fail-loud（不冒充 DONE 成功）、
    // 决策明示；载体由 FAILED 升级为第三态（原 FAILED 载体 = 假失败病灶：历史重放与真
    // 失败/核态 succeeded 不可区分）。核态对账命中后第三态被真实终态覆盖（C4，见
    // reconcileRestoredTerminal）；updatedAt 一并落定（终态块字段形态一致性）；整块经
    // persistSubagentBlockCreated 落 Dexie 带终态 ⇒ 下次回灌取回同态不复发（C3）。
    // live 帧不传 overrides（零变化）。变更档：20261005_模块0_F19E1委派误显第三态.md
    // W2：resumed 正向帧不按 replay/restored 处理（即使上游误带 restored 标记）。
    const restored = event.restored === true && !isResumed
    // RG-08（2026-12-15）：restored 新建块时若存在对该 child 仍有效的旧终态 fact，块状态须与
    // registry ingest（fact 终态）一致（fail-closed，不得以 WRITING running 戳落 store 造成分叉）。
    const activeRestoredFact = restored && startChildId ? terminalFactOf(startChildId) : undefined
    // F20 批4 R-3（刀1① 消费面，主档 §五-2 帧契约）：帧载荷带权威状态戳（M 轨产：
    // busy mirror / 父 task part 缓存）时块初始状态取该值——'running' ⇒ WRITING 桶
    //（出生即运行而非 UNKNOWN，消「出生路径」栖息源）；'succeeded'/'failed' ⇒ 直接
    // 结算；缺省/词表外 ⇒ 现 UNKNOWN（fail-closed：M 轨未产 / 旧主进程兼容，不冒充）。
    const stamped: 'running' | 'succeeded' | 'failed' | null =
      restored && (event.status === 'running' || event.status === 'succeeded' || event.status === 'failed')
        ? event.status
        : null
    // C1（2026-12-17 人类裁决）：restored 帧 status='interrupted' 三态消费——true/null/缺失
    // 落非运行（第三态载体，不 WRITING），false 落取消终态；不按运行中呈现。
    const restoredInterrupted = restored && event.status === 'interrupted'
    const restoredResumable = restoredInterrupted ? readCanonicalResumable(event) : undefined
    const restoredInterruptedCancelled = restoredInterrupted && restoredResumable === false
    const restoredStatus: MessageBlockStatus = activeRestoredFact
      ? activeRestoredFact.state === 'cancelled'
        ? MessageBlockStatus.CANCELLED
        : MessageBlockStatus.FAILED
      : restoredInterruptedCancelled
        ? MessageBlockStatus.CANCELLED
        : !stamped
          ? MessageBlockStatus.UNKNOWN
          : stamped === 'running'
            ? MessageBlockStatus.WRITING
            : stamped === 'succeeded'
              ? MessageBlockStatus.DONE
              : MessageBlockStatus.FAILED
    const restoredOverrides: Partial<SubagentMessageBlock> | undefined = restored
      ? {
          status: restoredStatus,
          decision: activeRestoredFact
            ? terminalFactText(activeRestoredFact)
            : restoredInterruptedCancelled
              ? '权威状态戳：已中断·不可续（用户显式终止）'
              : restoredInterrupted
                ? restoredResumable === true
                  ? '权威状态戳：已中断·可续（非运行，等待续跑）'
                  : '权威状态戳：已中断·可续性不可判定（非运行）'
                : stamped === 'running'
                  ? '权威状态戳：历史重放仍在运行，已恢复运行态'
                  : stamped === 'succeeded'
                    ? '权威状态戳：历史会话已成功收口'
                    : stamped === 'failed'
                      ? '权威状态戳：历史会话已失败收口'
                      : '状态对账：历史会话重放（非本回合实时委派），已显式结算为未判定',
          updatedAt: new Date().toISOString(),
          // R8 叶 R：显式标记重放建块——其 createdAt 是「重放时刻」而非 run 起点，
          // 所有 run 有效性门据此拒绝把它当新 run 证据（防终止后 restored 帧复活）。
          metadata: { eurekaRestored: true }
        }
      : undefined
    const newBlock = createSubagentBlock(
      assistantMsgId,
      {
        subagent: {
          name: identity.meta.displayName,
          kind: legacyKindFor(identity.origin, identity.role, identity.authority)
        },
        ref,
        task: event.task ?? '',
        // 归属键（f8-T2）：显式归一化（创建块内 `toOwnershipKey` 再兜底空串 → null），
        // 保证「无归属时字段存在且为 null」（spec I4 / T3-T4 未归属占位判据）
        childSessionId: event.childSessionId ?? null,
        parentSessionId: event.parentSessionId ?? null
      },
      restoredOverrides
    )

    // R8 叶 R（防反向，修正 E4 首版）：restored 帧**新建**块的 `createdAt` 是重放建块时刻，
    // 不是被重放 run 的起点。若拿它当新 run 证据，终止后任何历史 restored running 帧都会在
    // reload/重开视图时复活旧 run（反事实：fact 10:00、reload 建块 11:00 ⇒ 误判新 run）。
    // 因此此处**不得** supersede 旧 fact；真实新 run 证据只来自 live start（restored!==true）
    // 或已存在的、非 replay 且非终态的新 run 块（见 childEvidenceMs / consumeRestoredAuthorityStatus）。
    // 新建的 replay 块经 metadata.eurekaRestored 标记，所有 run 门据此忽略其 createdAt。

    // F19 R2（e6c #1）：实际落库块 id 在**建块时点捕获**——不得在 smartBlockUpdate 转换
    // 占位之后再读 hasInitialPlaceholder（getter = _activeBlockInfo?.type===UNKNOWN，转换即
    // 翻转 ⇒ 旧实现取 newBlock.id 幽灵 id ⇒ C4 守卫 entities[幽灵]=undefined 静默跳过 ⇒
    // 每波首个占位转换块永不覆盖）。
    let restoredBlockId: string | null = null
    // F21 R18 J2：建块落库 promise——孤儿缓冲归位链在其后（见 persistSubagentBlockCreated 注）。
    let creationPersist: Promise<void> | null = null
    if (blockManager.hasInitialPlaceholder) {
      const placeholderId = blockManager.initialPlaceholderBlockId
      const changes: Partial<SubagentMessageBlock> = {
        type: MessageBlockType.SUBAGENT,
        // F20 批4 R-3：restored 状态源统一读 newBlock.status（restoredOverrides 已按
        // 帧戳三态化——running 戳 ⇒ WRITING、终态戳 ⇒ DONE/FAILED、缺省 ⇒ UNKNOWN）。
        status: restored ? newBlock.status : MessageBlockStatus.WRITING,
        ...(restored
          ? {
              decision: newBlock.decision,
              updatedAt: newBlock.updatedAt,
              metadata: newBlock.metadata
            }
          : {}),
        subagent: newBlock.subagent,
        ref: newBlock.ref,
        childSessionId: newBlock.childSessionId,
        parentSessionId: newBlock.parentSessionId,
        task: newBlock.task
      }
      // F19 R4b（20261006 §5.6-5）：确定性键优先——childSessionId 在场时 placeholder 原地
      // 重键到 newBlock.id（blk_subagent_<child>，create.ts:332），使 Dexie put 恒同键
      // upsert：reload 后重开视图的 restore 补产帧不再新增行（修复前落库 id = 占位 uuid
      // ⇒ 同 child 同 topic 两 uuid 行，live 实证 22b12b81…/8f726204…）。E4（create.ts:358-362）
      // 「childSessionId 在场 ⇒ 确定性键」意图在 placeholder 分支补齐；live / restored 两路
      // 统一 id 空间。无 childSessionId ⇒ 无确定性键可派生，保持占位 id 旧行为。
      blockManager.smartBlockUpdate(
        placeholderId!,
        changes,
        MessageBlockType.SUBAGENT,
        true,
        newBlock.childSessionId ? newBlock.id : undefined
      )
      // 重键后实际落库 id 经 BlockManager 别名解析（未重键/替身环境恒等回退 placeholderId）
      const finalId =
        typeof blockManager.resolveBlockId === 'function' ? blockManager.resolveBlockId(placeholderId!) : placeholderId
      restoredBlockId = finalId ?? null
      // 配对表存「实际落库」的 block id：placeholder 分支最终 id 可能是重键后的确定性键
      //（而非 placeholderId），否则 finish 按旧 id 找不到 block。
      if (newBlock.childSessionId) childToBlockIdMap.set(newBlock.childSessionId, finalId!)
      refToBlockIdMap.set(ref, finalId!)
      // F21 R18 J2-2：核 id 索引（finish 帧 childKernelSessionId 的配对腿；两分支同构）。
      const startKernelId = normalizeOwnershipKey(event.childKernelSessionId)
      if (startKernelId && finalId) childKernelToBlockIdMap.set(startKernelId, finalId)
      // 落库：placeholder 原地转换/重键为 SUBAGENT（store 已同步）
      const persistedBlock = finalId
        ? (getState().messageBlocks.entities[finalId] as SubagentMessageBlock | undefined)
        : undefined
      if (persistedBlock) {
        creationPersist = persistSubagentBlockCreated(persistedBlock)
      } else {
        logger.warn('SUBAGENT placeholder block missing from store after transition', { ref })
      }
    } else {
      restoredBlockId = newBlock.id
      if (newBlock.childSessionId) childToBlockIdMap.set(newBlock.childSessionId, newBlock.id)
      refToBlockIdMap.set(ref, newBlock.id)
      // F21 R18 J2-2：核 id 索引（与 placeholder 分支同构）。
      const startKernelId = normalizeOwnershipKey(event.childKernelSessionId)
      if (startKernelId) childKernelToBlockIdMap.set(startKernelId, newBlock.id)
      void blockManager.handleBlockTransition(newBlock, MessageBlockType.SUBAGENT)
      // F19 R2（e6c #2 污染入口）：restored 块诞生即终态——不得滞留为「活跃块」：
      // stream 收尾 findBlockIdForCompletion 命中 activeBlockInfo 时会以 legacy
      // 'success' finalize（store-only 写）⇒ 污染第三态 + 拦断 C4 覆盖守卫 ⇒
      // store↔Dexie 分叉。占位分支无需处理（smartBlockUpdate isComplete=true 已置空，
      // BlockManager.ts:497）；本手法与 compactCallbacks.ts:151 同款。
      if (restored) blockManager.activeBlockInfo = null
      creationPersist = persistSubagentBlockCreated(newBlock)
    }
    logger.info('SUBAGENT block created', { ref, childSessionId: newBlock.childSessionId })

    // f14 SB2b / E54 补强：建块 → 唯一状态机 ingest（生产写面）——子会话运行态入注册表，
    // 使「是否运行中」可在渲染层读其投影（消除 SB2「只写不读」的写侧缺口）。
    // E51-c 二批 + F19 E1：restored 块 ingest 其真实终态（第三态 UNKNOWN → 状态机
    // 'unknown'，V3.4 显式一等驱动）而非 WRITING——registry 投影 isRunning=false ⇒
    // delegatedRunning 不含该块（r2 锁链解除的渲染侧半边）。
    // F20 批4 R-3（2026-10-13）语义更新：带权威状态戳的 restored 帧（M 轨产）例外——
    // running 戳 ⇒ ingest 'writing'（投影 running）；终态戳 ⇒ done/failed；缺省 ⇒ 原
    // 第三态语义不变（上方 newBlock.status 已按帧戳三态化）。
    if (newBlock.childSessionId) {
      // F20 批4 R-3：restored ingest 状态源统一读 newBlock.status（帧戳三态化一致面——
      // running 戳 ⇒ 'writing'→running 投影、终态戳 ⇒ done/failed、缺省 ⇒ unknown）。
      // R8 叶 R（防反向）：restored 新建块 × 对该 run 仍有效的终止 fact ⇒ **不得**把 registry
      // 洗成 running（fail-closed）；按 fact 落终态，块级展示由 SubagentBlock/useSubagentRunning
      // 的 run 门同步。仅当旧 fact 已被真实新 run 证据作废（terminalFactOf=undefined）才按帧戳 ingest。
      const activeReplayFact = restored ? terminalFactOf(newBlock.childSessionId) : undefined
      const replayBlockStatus = activeReplayFact
        ? activeReplayFact.state === 'cancelled'
          ? 'cancelled'
          : 'failed'
        : restored
          ? newBlock.status
          : MessageBlockStatus.WRITING
      // R9 P0（2026-10-27）：restored 建块 ingest 同样隔离——旧 fact / 新块竞态时不得让建块路径抛错。
      try {
        if (restored && restoredInterrupted && !activeReplayFact) {
          // C1（2026-12-17）：restored interrupted 三态 → registry 非运行落点。
          if (restoredResumable === true) {
            ingestInterruptedWaiting(newBlock.childSessionId)
          } else if (restoredResumable === false) {
            subagentStateRegistry.ingestMadokaStatus(newBlock.childSessionId, 'interrupted', undefined, false)
          } else {
            subagentStateRegistry.ingestBlockStatus(newBlock.childSessionId, replayBlockStatus)
          }
        } else {
          subagentStateRegistry.ingestBlockStatus(newBlock.childSessionId, replayBlockStatus)
        }
      } catch (error) {
        // wave-2A（2026-12-10）：安全拒绝（旧 fact/新块竞态的无证据投影）属预期，降噪 warn→debug。
        logger.debug('R9 P0 safe ingest (restored start): registry rejected block projection', {
          childSessionId: newBlock.childSessionId,
          status: replayBlockStatus,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      // F19 E1 C4：核态对账覆盖（反查命中路径；actor = 归属父会话）。
      // R2：块 id = 建块时点捕获值（见上方 restoredBlockId 注释）。
      if (restored) {
        if (restoredBlockId) {
          reconcileRestoredTerminal(
            newBlock.childSessionId,
            newBlock.parentSessionId ?? undefined,
            restoredBlockId
          )
        }
      }
    }

    // F5（2026-09-05 委派区时序缺陷修复）：建块后广播 SUBAGENT_MANIFESTED，供
    // useChildSessions 订阅触发 reload——子会话此刻才经 registerChildSession 登记进
    // sessions 表，而委派区数据源（sessions 表 parent_session_id）只在 activeSessionId
    // 变化时重拉，不补此信号则委派区恒空。parentSessionId 供订阅方按当前主会话过滤。
    void EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: event.parentSessionId ?? null,
      childSessionId: event.childSessionId ?? null,
      ref
    })

    // F21 R18 J2-1：孤儿 finish 归位——配对表就位且**建块落库完成后**消费匹配项（链在
    // creationPersist 之后防同 tick 落库竞速：settle 的字段级 update 恒在 create-put 之后，
    // 见 persistSubagentBlockCreated 注；无落库（异常形态）⇒ 同步消费保持旧行为）。
    const consumeStart = {
      ref,
      cherryId: normalizeOwnershipKey(newBlock.childSessionId),
      kernelId: normalizeOwnershipKey(event.childKernelSessionId)
    }
    if (creationPersist) {
      void creationPersist.then(() => consumeOrphanFinishesForStart(consumeStart, restoredBlockId))
    } else {
      consumeOrphanFinishesForStart(consumeStart, restoredBlockId)
    }
  }

  /**
   * 处理 subagent-finish：按**三腿配对**（cherry 主键 → 核 id 索引 → ref 回退，
   * 见 findBlockIdForFinish 注）更新对应 block，状态 → done；未命中 ⇒ 孤儿缓冲（J2-1）
   * 待 start 建块后归位，不再丢弃（修复前：warn + 丢帧 ⇒ 15s 自愈兜底）。
   */
  const handleSubagentFinish = (event: SubagentFinishRawValue): void => {
    // RG-10（2026-12-15）：畸形 status（非字符串/NaN/对象等）fail-closed 零写入——
    // 不得把既有 WRITING 块改写为 UNKNOWN（词表外字符串仍按 UNKNOWN 既有语义）。
    if (event.status !== undefined && event.status !== null && typeof event.status !== 'string') {
      logger.warn('[subagent-finish] malformed status type rejected (fail-closed, no write)', {
        ref: event.ref,
        statusType: typeof event.status
      })
      return
    }
    const ref = event.ref || ''
    // GAP-4（store-first 前）：有 runId 不匹配 / 无 runId 处于 resumed grace 窗 ⇒ stale 丢弃，
    // 连孤儿缓冲也不入（避免旧 run 帧等新块建成后归位误杀）。
    const eventChildId = normalizeOwnershipKey(event.childSessionId)
    if (eventChildId && isStaleFinishFrameForChild(event, eventChildId)) {
      logger.info('[subagent-finish] stale frame ignored (run gate)', {
        ref,
        childSessionId: eventChildId,
        frameRunId: normalizeOwnershipKey(event.runId),
        activeRunId: currentRunIdOf(eventChildId)
      })
      return
    }
    const blockId = findBlockIdForFinish(event)
    if (!blockId) {
      enqueueOrphanFinish(event)
      logger.warn('[subagent-finish] no matching block yet — orphan finish buffered (deferred pairing)', {
        ref,
        childSessionId: normalizeOwnershipKey(event.childSessionId),
        childKernelSessionId: normalizeOwnershipKey(event.childKernelSessionId),
        buffered: orphanFinishes.length
      })
      return
    }
    const matchedBlock = getState().messageBlocks.entities[blockId] as SubagentMessageBlock | undefined
    const matchedChildId =
      normalizeOwnershipKey(matchedBlock?.childSessionId) ?? normalizeOwnershipKey(event.childSessionId)
    if (matchedChildId && isStaleFinishFrameForChild(event, matchedChildId)) {
      logger.info('[subagent-finish] stale frame ignored (matched run gate)', {
        ref,
        childSessionId: matchedChildId,
        frameRunId: normalizeOwnershipKey(event.runId),
        activeRunId: currentRunIdOf(matchedChildId),
        blockId
      })
      return
    }
    settleFinishOnBlock(blockId, event)
  }

  const onRawData = (content: unknown): void => {
    const rawValue = content as SubagentStartRawValue | SubagentFinishRawValue | null | undefined
    if (!rawValue || typeof rawValue.type !== 'string') return

    if (rawValue.type === 'subagent-start') {
      handleSubagentStart(rawValue)
    } else if (rawValue.type === 'subagent-finish') {
      handleSubagentFinish(rawValue)
    }
  }

  return {
    onRawData
  }
}
