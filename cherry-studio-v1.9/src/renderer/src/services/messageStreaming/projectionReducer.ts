/**
 * SR3 单一权威单调归约器（2026-12-10，INV-6）。
 *
 * 变更档：.trae/documents/20261210_模块0_SR3单一归约器与去创可贴.md
 * 基线：.trae/documents/20261210_模块0_投影鲁棒性基线.md（INV-1..INV-8）。
 *
 * 目的：把分散的多路写（GetHistory 快照 / mount / FinalReplyReconciler / runStallMerge /
 * SessionStreamBus / live 流）收敛为**同一单调归约** + 共享 `projectionSeq` 水位：
 *   - 迟到旧快照（低于水位）丢弃（INV-1/INV-2）；
 *   - 同/新版本做差集归约、复用未变引用（INV-3）；
 *   - 绝不盲 REPLACE / 绝不删除（INV-3）；
 *   - 乱序 / 重复 / 迟到收敛到同一状态，重复应用幂等（INV-8）；
 *   - 失败永不清空本地（INV-7）。
 *
 * 纯函数、无 I/O、无 React（jsdom `renderer` project 可红先证）。
 * 本模块是唯一实现；`newMessage.ts` / `messageThunk.ts` / `liveTurnStallMerge.ts` 一律 import
 * 本模块，禁止在别处另行实现同义归约（单一真相源）。
 */
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

/** 消息 + 可选核投影字段（`seq` = per-aggregate 单调序；`turnId` = 回合开跑 user 的 message_id）。 */
export type ProjectionMessage = Message & { seq?: number; turnId?: string; modelId?: string; usage?: unknown }

/** 块 + 可选 per-part 单调序（P1 尚未对上桥透传；缺失 ⇒ 保守谓词）。 */
export type ProjectionBlock = MessageBlock & { seq?: number }

/** 顶层归约决策（供诊断与独立验证）。 */
export type ProjectionDecision = 'applied' | 'idempotent' | 'dropped-stale' | 'unavailable'

// ============================================================================
// 消息级单调归约（INV-1/2/3）
// ============================================================================

/** 消息逻辑等值（status/turnId/role/createdAt/blocks + usage/modelId）——未变则复用旧引用。 */
export function messageLogicEqual(a: Message, b: Message): boolean {
  if (a === b) return true
  if (a.status !== b.status) return false
  if (a.role !== b.role) return false
  if (a.createdAt !== b.createdAt) return false
  if ((a as ProjectionMessage).turnId !== (b as ProjectionMessage).turnId) return false
  // 2026-12-11 上下文小水杯：usage / modelId 属于消息可见状态——不比较会把
  // 「同 seq、仅补 usage」的历史快照当幂等丢弃（重启/历史回填后小水杯空杯/错数）。
  if ((a as ProjectionMessage).modelId !== (b as ProjectionMessage).modelId) return false
  if (stableValueKey((a as ProjectionMessage).usage) !== stableValueKey((b as ProjectionMessage).usage)) return false
  const ab = a.blocks ?? []
  const bb = b.blocks ?? []
  if (ab.length !== bb.length) return false
  for (let i = 0; i < ab.length; i++) if (ab[i] !== bb[i]) return false
  return true
}

/** 轻量稳定键（usage 等小对象）：键递归排序，避免键序差异造成无谓 upsert。 */
function stableValueKey(value: unknown): string {
  if (value === undefined) return ''
  if (value === null) return 'null'
  if (typeof value !== 'object') return JSON.stringify(value)
  if (Array.isArray(value)) return `[${value.map((item) => stableValueKey(item)).join(',')}]`
  const record = value as Record<string, unknown>
  const keys = Object.keys(record).sort()
  return `{${keys.map((key) => `${JSON.stringify(key)}:${stableValueKey(record[key])}`).join(',')}}`
}

/**
 * 消息实体是否需要 upsert（单调）：
 * - 双方均有 seq：incoming.seq < prev.seq ⇒ 陈旧（不覆盖）；== ⇒ 仅逻辑变更才覆盖；> ⇒ 覆盖；
 * - 缺 seq：按 freshness（updatedAt/createdAt）比较；无法比较时按逻辑等值。
 */
export function shouldUpsertMessage(prev: Message | undefined, next: Message): boolean {
  if (prev === undefined) return true
  const freshness = compareFreshness(prev, next)
  if (freshness === 'older') return false
  if (freshness === 'equal') return !messageLogicEqual(prev, next)
  return true
}

/** 消息更新时间（updatedAt 优先，回退 createdAt）；不可解析 → null。 */
function messageTimestamp(message: Message): number | null {
  const raw = message.updatedAt ?? message.createdAt
  if (typeof raw !== 'string') return null
  const parsed = Date.parse(raw)
  return Number.isFinite(parsed) ? parsed : null
}

/**
 * 新旧快照新鲜度：seq 优先（双方都有 seq）；否则 updatedAt/createdAt。
 * - `newer`：next 更新；`older`：next 更旧；`equal`：同刻；`unknown`：无法比较（legacy）。
 */
export function compareFreshness(prev: Message, next: Message): 'newer' | 'older' | 'equal' | 'unknown' {
  const prevSeq = (prev as ProjectionMessage).seq
  const nextSeq = (next as ProjectionMessage).seq
  if (typeof prevSeq === 'number' && typeof nextSeq === 'number') {
    if (nextSeq > prevSeq) return 'newer'
    if (nextSeq < prevSeq) return 'older'
    return 'equal'
  }
  const prevAt = messageTimestamp(prev)
  const nextAt = messageTimestamp(next)
  if (prevAt != null && nextAt != null) {
    if (nextAt > prevAt) return 'newer'
    if (nextAt < prevAt) return 'older'
    return 'equal'
  }
  return 'unknown'
}

/** 消息是否带「真上传输入」用量（prompt_tokens 或 input_tokens > 0）。 */
function hasInputUsage(message: Message): boolean {
  const usage = (message as ProjectionMessage).usage
  if (!usage || typeof usage !== 'object' || Array.isArray(usage)) return false
  const rec = usage as unknown as Record<string, unknown>
  const raw = rec.prompt_tokens ?? rec.promptTokens ?? rec.input_tokens ?? rec.inputTokens
  return typeof raw === 'number' && Number.isFinite(raw) && raw > 0
}

/**
 * usage 单调保护（2026-12-11，P0-2）：当 incoming 无 usage 而 prev 有 usage 时，**保留 prev 的
 * usage/modelId**——同一消息 id 的 usage 一旦落定即单调，绝不被更旧 / 无 usage 的快照覆盖
 * （重启后 usage-only 快照晚到、live 与 history 并发、乱序空快照等场景）。
 * 其它字段仍取 incoming（freshness 已由 `shouldUpsertMessage` 把关）。
 */
export function mergeUsagePreserving(prev: Message | undefined, next: Message): Message {
  if (!prev) return next
  if (hasInputUsage(prev) && !hasInputUsage(next)) {
    const carried: Record<string, unknown> = { ...(next as unknown as Record<string, unknown>) }
    carried.usage = (prev as ProjectionMessage).usage
    if (carried.modelId == null && (prev as ProjectionMessage).modelId != null) {
      carried.modelId = (prev as ProjectionMessage).modelId
    }
    return carried as unknown as Message
  }
  return next
}

// ============================================================================
// id 序归并 + 乐观尾保留（INV-3/INV-5）
// ============================================================================

export interface OptimisticTailResult {
  /** 是否需要保留乐观尾段（true ⇒ 调用方合并/保留，不得整体丢尾段）。 */
  preserve: boolean
  /** 需保留的本地位 id（按本地序；仅 preserve 时非空）。 */
  preservedIds: string[]
  /** 建议合并后 id 序（快照序 + 保留尾段）；preserve=false 时即快照序。 */
  mergedIds: string[]
}

/**
 * 乐观尾段判定：取「当前 topic 序中最后一个仍在快照内的 id」之后的尾段；仅当
 * `turnActive ∧ 尾段非空 ∧ 尾段首元素为 user` 时保留。此时快照尚不含本回合（send 启动窗 /
 * 首个 REPLACE 在途），整体替换会丢乐观回合 ⇒ 合并保留。其余一律不保护。
 *
 * 由 `newMessage.ts` 调用（下沉自 `optimisticTurnProtect` 应用层启发式，INV-3 单一实现）。
 */
export function computeOptimisticTail(
  snapshotIds: ReadonlyArray<string>,
  currentIds: ReadonlyArray<string>,
  roleOf: (id: string) => Message['role'] | undefined,
  turnActive: boolean
): OptimisticTailResult {
  const snapSet = new Set(snapshotIds)
  let lastSnapIndex = -1
  for (let i = 0; i < currentIds.length; i++) if (snapSet.has(currentIds[i])) lastSnapIndex = i
  const tail = lastSnapIndex + 1 < currentIds.length ? currentIds.slice(lastSnapIndex + 1) : []
  const preserve = turnActive && tail.length > 0 && roleOf(tail[0]) === 'user'
  if (!preserve) return { preserve: false, preservedIds: [], mergedIds: [...snapshotIds] }
  const preservedIds = tail.filter((id) => !snapSet.has(id))
  return { preserve: true, preservedIds, mergedIds: [...snapshotIds, ...preservedIds] }
}

export interface OrderedIdsInput {
  /** 权威快照序（incoming）。 */
  incomingIds: string[]
  /** 本 topic 当前 id 序。 */
  prevIds: string[] | undefined
  roleOf: (id: string) => Message['role'] | undefined
  seqOf: (id: string) => number | undefined
  /** 是否启用乐观尾保留（= 回合进行中）。 */
  preserveOptimisticTail?: boolean
  /** 回合是否进行中（与 preserveOptimisticTail 配对）。 */
  turnActive?: boolean
}

export interface OrderedIdsResult {
  ids: string[]
  preservedOptimistic: boolean
}

/**
 * 权威 id 序归并（单点实现）：
 * 1. 若 `turnActive`：用 `computeOptimisticTail` 保留本回合乐观尾段（user + assistant 碎片）；
 * 2. 否则：保留本地「无核 seq 的乐观 user」（INV-3，不因快照缺 id 丢用户消息）；
 * 3. 新旧 id 序逐位相等 ⇒ **复用旧数组引用**（F19 E4 引用稳定契约，消订阅者全量重渲染）。
 */
export function mergeOrderedIds(input: OrderedIdsInput): OrderedIdsResult {
  const { incomingIds, prevIds } = input
  const incomingSet = new Set(incomingIds)
  let preserved: string[] = []
  let preservedOptimistic = false

  if (prevIds && prevIds.length > 0) {
    if (input.preserveOptimisticTail && input.turnActive) {
      const tail = computeOptimisticTail(incomingIds, prevIds, input.roleOf, true)
      if (tail.preserve) {
        preserved = tail.preservedIds
        preservedOptimistic = preserved.length > 0
      }
    }
    if (preserved.length === 0) {
      // INV-3：保留本地无核 seq 的乐观 user（快照缺 id 也不丢用户消息）。
      for (const id of prevIds) {
        if (incomingSet.has(id)) continue
        if (input.roleOf(id) === 'user' && typeof input.seqOf(id) !== 'number') preserved.push(id)
      }
    }
  }

  const merged = preserved.length > 0 ? [...incomingIds, ...preserved] : incomingIds
  const same =
    prevIds !== undefined && prevIds.length === merged.length && prevIds.every((id, i) => id === merged[i])
  return { ids: same ? prevIds! : merged, preservedOptimistic }
}

// ============================================================================
// 块级单调归约（INV-1/3/7；保守谓词——per-part seq 未上桥）
// ============================================================================

/** live 块是否仍处于在飞态（streaming/processing/pending）——命中则不得被更旧内容覆盖。 */
export function isInFlightBlockStatus(status?: MessageBlockStatus | string | null): boolean {
  return (
    status === MessageBlockStatus.STREAMING ||
    status === MessageBlockStatus.PROCESSING ||
    status === MessageBlockStatus.PENDING
  )
}

/** 仅对携带可比较文本的块参与「更长优先」更新（正文/思考/翻译/代码/压缩）。 */
export function usesTextContent(block: MessageBlock | undefined): boolean {
  if (!block) return false
  switch (block.type) {
    case MessageBlockType.MAIN_TEXT:
    case MessageBlockType.THINKING:
    case MessageBlockType.TRANSLATION:
    case MessageBlockType.CODE:
    case MessageBlockType.COMPACT:
      return true
    default:
      return false
  }
}

/** 块文本长度（字符串直接取长；对象 content 退化为 JSON 长度；其余 0）。 */
export function blockTextLength(block: MessageBlock | undefined): number {
  if (!block) return 0
  const content = (block as { content?: unknown }).content
  if (typeof content === 'string') return content.length
  if (content && typeof content === 'object') {
    try {
      return JSON.stringify(content).length
    } catch {
      return 0
    }
  }
  return 0
}

/**
 * tool 块的调用身份（= callID）。`deriveBlockId` 对 tool 用 `blk_tool_<callID>`；历史构造器写
 * `toolId=part.id`（callID）。旧核/身份缺失路径下 live tool 块可能落 uuid id（`toolId` 仍为
 * callID）——以 `toolId`（回退 `metadata.rawMcpToolResponse.toolCallId/id`）作等价身份。
 */
export function toolCallIdentity(block: MessageBlock | undefined): string | null {
  if (!block || block.type !== MessageBlockType.TOOL) return null
  const direct = (block as { toolId?: unknown }).toolId
  if (typeof direct === 'string' && direct) return direct
  const meta = (block as { metadata?: { rawMcpToolResponse?: { id?: unknown; toolCallId?: unknown } } }).metadata
  const fallback = meta?.rawMcpToolResponse?.toolCallId ?? meta?.rawMcpToolResponse?.id
  return typeof fallback === 'string' && fallback ? fallback : null
}

/** 块逻辑等值（type/status/content/updatedAt）——未变复用旧引用。 */
function blockLogicEqual(a: MessageBlock, b: MessageBlock): boolean {
  if (a === b) return true
  if (a.type !== b.type) return false
  if (a.status !== b.status) return false
  const ac = (a as { content?: unknown }).content
  const bc = (b as { content?: unknown }).content
  if (ac !== bc) return false
  const au = (a as { updatedAt?: unknown }).updatedAt
  const bu = (b as { updatedAt?: unknown }).updatedAt
  if (au !== bu) return false
  return true
}

/**
 * 块是否应被 incoming 覆盖（保守单调，避免旧快照截断新内容 / 终态回退）：
 * - 双 seq：< 丢弃；== 仅逻辑变更；> 覆盖；
 * - 缺 seq 保守：① 终态不得回退为在飞（INV-7）；② 文本不得被更短内容截断（防迟到旧快照）；
 *   ③ 相等长度下在飞→终态可落定（收敛）；否则按 updatedAt 新者优先 / 逻辑等值复用。
 */
export function shouldApplyBlock(prev: MessageBlock | undefined, next: MessageBlock): boolean {
  if (prev === undefined) return true
  const prevSeq = (prev as ProjectionBlock).seq
  const nextSeq = (next as ProjectionBlock).seq
  if (typeof prevSeq === 'number' && typeof nextSeq === 'number') {
    if (nextSeq < prevSeq) return false
    if (nextSeq === prevSeq) return !blockLogicEqual(prev, next)
    return true
  }
  const prevInFlight = isInFlightBlockStatus(prev.status)
  const nextInFlight = isInFlightBlockStatus(next.status)
  // ① 终态绝不回退为在飞（失败语义不回退，INV-7）
  if (!prevInFlight && nextInFlight) return false
  // ② 文本块：绝不用更短内容截断（迟到旧快照）
  if (usesTextContent(prev) && usesTextContent(next)) {
    const lp = blockTextLength(prev)
    const ln = blockTextLength(next)
    if (ln < lp) return false
    if (ln === lp) {
      // ③ 等长：在飞→终态允许落定（收敛）；否则按 updatedAt 新者优先
      if (prevInFlight && !nextInFlight) return true
      const pu = (prev as { updatedAt?: unknown }).updatedAt
      const nu = (next as { updatedAt?: unknown }).updatedAt
      if (typeof pu === 'string' && typeof nu === 'string' && pu !== nu) {
        return Date.parse(nu) >= Date.parse(pu)
      }
      return !blockLogicEqual(prev, next)
    }
    return true
  }
  // 非文本块：终态不回退已在上面挡住；按 updatedAt 新者优先 / 逻辑等值复用
  const pu = (prev as { updatedAt?: unknown }).updatedAt
  const nu = (next as { updatedAt?: unknown }).updatedAt
  if (typeof pu === 'string' && typeof nu === 'string' && pu !== nu) {
    return Date.parse(nu) >= Date.parse(pu)
  }
  return !blockLogicEqual(prev, next)
}

export interface BlockMergeResult {
  /** 需 dispatch 的变更块（未变块不返回 ⇒ 引用复用、零无谓写）。 */
  changed: MessageBlock[]
}

/**
 * 块级单调归约（单点实现，替代 `messageThunk` 的盲 `upsertManyBlocks`）：
 * 仅返回**确需变更**的块；绝不删除任何块（INV-3 集合并）。
 */
export function reduceBlocksMonotonic(
  prevById: Record<string, MessageBlock | undefined>,
  incoming: ReadonlyArray<MessageBlock>
): BlockMergeResult {
  const changed: MessageBlock[] = []
  for (const block of incoming) {
    if (!block || !block.id) continue
    if (shouldApplyBlock(prevById[block.id], block)) changed.push(block)
  }
  return { changed }
}

// ============================================================================
// 顶层编排（INV-1..8，供独立验证与单测直测）
// ============================================================================

export interface ProjectionState {
  appliedSeq: number | undefined
  messageIds: string[]
  messagesById: Record<string, Message | undefined>
  blocksById: Record<string, MessageBlock | undefined>
}

export interface ProjectionPatch {
  source: 'snapshot' | 'stall' | 'live' | 'unavailable'
  /** 快照权威版本（核 per-aggregate seq）；undefined = legacy 不阻断。 */
  projectionSeq?: number
  messages: ReadonlyArray<Message>
  blocks?: ReadonlyArray<MessageBlock>
  /** 回合进行中（乐观尾保留）。 */
  turnActive?: boolean
  /** 是否允许权威真空清空（confirmed-empty / ok 空快照）。 */
  allowEmptyClear?: boolean
}

export interface ProjectionResult {
  decision: ProjectionDecision
  state: ProjectionState
}

/**
 * 单一单调归约入口：
 * - `unavailable`：只标记不改（INV-7 失败永不清空本地）；
 * - 版本门：incoming.projectionSeq < appliedSeq ⇒ 丢弃（INV-2）；
 * - 真空：仅 allowEmptyClear ∧ 版本门内清空（INV-2 旧真空不清新内容）；
 * - 非空：消息差集 + id 序归并（含乐观尾） + 块保守归约 + 水位前移（INV-3/INV-6）；
 * - 无任何变更 ⇒ `idempotent` 且返回同引用 state（INV-8 幂等）。
 */
export function reduceProjectionPatch(prev: ProjectionState, patch: ProjectionPatch): ProjectionResult {
  if (patch.source === 'unavailable') {
    return { decision: 'unavailable', state: prev }
  }
  const applied = prev.appliedSeq
  if (
    typeof patch.projectionSeq === 'number' &&
    typeof applied === 'number' &&
    patch.projectionSeq < applied
  ) {
    return { decision: 'dropped-stale', state: prev }
  }

  const advanceSeq = (): number | undefined => {
    if (typeof patch.projectionSeq !== 'number') return applied
    return typeof applied === 'number' ? Math.max(applied, patch.projectionSeq) : patch.projectionSeq
  }

  // 真空：只有权威且允许清空时才清（旧真空不清新内容）。
  if (patch.messages.length === 0) {
    if (!patch.allowEmptyClear) {
      // 非权威空 / 不允许清空：幂等不改（仍可推进水位——真空也带版本）。
      const nextSeq = advanceSeq()
      if (nextSeq === applied) return { decision: 'idempotent', state: prev }
      return { decision: 'applied', state: { ...prev, appliedSeq: nextSeq } }
    }
    const nextSeq = advanceSeq()
    const alreadyEmpty = prev.messageIds.length === 0
    if (alreadyEmpty && nextSeq === applied) return { decision: 'idempotent', state: prev }
    return { decision: 'applied', state: { ...prev, appliedSeq: nextSeq, messageIds: [] } }
  }

  // 非空：消息差集归约。
  let messagesChanged = false
  const nextMessagesById: Record<string, Message | undefined> = { ...prev.messagesById }
  for (const m of patch.messages) {
    if (!m || !m.id) continue
    const prevMessage = prev.messagesById[m.id]
    // P0-2：无 usage 的 incoming 不得覆盖已有 usage（同 id 单调）。
    const merged = mergeUsagePreserving(prevMessage, m)
    if (shouldUpsertMessage(prevMessage, merged)) {
      nextMessagesById[m.id] = merged
      messagesChanged = true
    }
  }

  // id 序归并（乐观尾 / 乐观 user 保留 + 引用稳定）。
  const incomingIds = patch.messages.map((m) => m.id)
  const ordered = mergeOrderedIds({
    incomingIds,
    prevIds: prev.messageIds,
    roleOf: (id) => nextMessagesById[id]?.role,
    seqOf: (id) => (nextMessagesById[id] as ProjectionMessage | undefined)?.seq,
    preserveOptimisticTail: patch.turnActive === true,
    turnActive: patch.turnActive === true
  })
  const idsChanged =
    ordered.ids.length !== prev.messageIds.length ||
    ordered.ids.some((id, i) => id !== prev.messageIds[i])
  const nextIds = idsChanged ? ordered.ids : prev.messageIds

  // 块保守归约。
  let blocksChanged = false
  const nextBlocksById: Record<string, MessageBlock | undefined> = { ...prev.blocksById }
  if (patch.blocks && patch.blocks.length > 0) {
    const { changed } = reduceBlocksMonotonic(prev.blocksById, patch.blocks)
    for (const b of changed) {
      nextBlocksById[b.id] = b
      blocksChanged = true
    }
  }

  const nextSeq = advanceSeq()
  const seqChanged = nextSeq !== applied

  if (!messagesChanged && !idsChanged && !blocksChanged && !seqChanged) {
    return { decision: 'idempotent', state: prev }
  }
  return {
    decision: 'applied',
    state: {
      appliedSeq: nextSeq,
      messageIds: nextIds,
      messagesById: messagesChanged ? nextMessagesById : prev.messagesById,
      blocksById: blocksChanged ? nextBlocksById : prev.blocksById
    }
  }
}
