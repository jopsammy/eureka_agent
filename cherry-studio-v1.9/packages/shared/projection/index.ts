/**
 * UPC L1 契约层——统一投影构造器（Unified Projection Constructor）的共享纯函数定义。
 *
 * 方案锚：.trae/documents/f13-infra-sweep/evidence/T9B/scheme_B.md §2.2
 *   （L1 = 主/渲染双端共享纯函数；双端经 @shared/projection import，
 *    @shared alias 先例 = packages/shared/IpcChannel.ts）。
 * 测试锚：.trae/documents/f13-infra-sweep/evidence/T9B/test_design.md §一 A-2。
 * 断点锚：forensics_report §3.3 B-8（live uuid vs 历史 round_* 双键空间）、
 *   B-12（历史 tool id=callID vs 实时 part.id 双源）、§4.4-6（user 回声按 role 过滤）。
 *
 * 本模块职责（单点定义，消费端不再拥有身份/顺序决策权）：
 *   1. 身份键派生：deriveTurnMessageId / deriveBlockId；
 *   2. 块顺序语义：compareBlockOrder / deriveBlockOrderAnchor（核 part 时间序）；
 *   3. role 过滤谓词：shouldOpenAssistantBlock（user 回声不产 assistant 块）；
 *   4. turn 粒度定义：isSameTurnAfterStep（step 合并规则）。
 *
 * 纪律：纯函数、零依赖；非法输入（schema 违反：缺 messageID / 前缀不符 / field
 * 越界）一律 ProjectionContractError（typed error）拒绝，禁静默兜底。
 */

/** 契约错误码（消费方按 code 分流，不得靠 message 匹配）。 */
export type ProjectionErrorCode =
  | 'MISSING_MESSAGE_ID'
  | 'MISSING_PART_ID'
  | 'MISSING_CALL_ID'
  | 'BAD_ID_PREFIX'
  | 'NON_BLOCK_PART_KIND'
  | 'PART_NOT_FOUND'
  | 'FIELD_OUT_OF_RANGE'
  | 'UNKNOWN_ROLE'

/** UPC 契约层 typed error：非法输入显式拒绝的唯一出口。 */
export class ProjectionContractError extends Error {
  readonly code: ProjectionErrorCode

  constructor(code: ProjectionErrorCode, message: string) {
    super(message)
    this.name = 'ProjectionContractError'
    this.code = code
  }
}

/** 核 part 类别（openapi.json TextPart/ReasoningPart/ToolPart/StepStartPart/StepFinishPart）。 */
export type KernelPartKind = 'text' | 'reasoning' | 'tool' | 'step-start' | 'step-finish'

/**
 * 核 part 身份引用（L1 键派生的最小输入面）。
 * id（^prt）与 messageID（^msg）为 schema required（openapi.json:16439 TextPart /
 * :16878 ToolPart / :16531 ReasoningPart）；callID 仅 tool part 持有（:16878）。
 */
export interface KernelPartRef {
  id: string
  messageID: string
  type: KernelPartKind
  callID?: string
  time?: { start?: number; end?: number }
}

/** 块顺序锚：块锚定的核 part 在消息 part 序列中的下标（step part 同样占位）。 */
export interface BlockOrderAnchor {
  partIndex: number
}

// ---- 身份字段校验（schema 前缀锚：openapi.json ^prt /^msg） ---------------------

function assertPartId(id: unknown): asserts id is string {
  if (typeof id !== 'string' || !id) {
    throw new ProjectionContractError('MISSING_PART_ID', `part.id 缺失或非字符串: ${String(id)}`)
  }
  if (!id.startsWith('prt')) {
    throw new ProjectionContractError('BAD_ID_PREFIX', `part.id 前缀不符 ^prt: ${id}`)
  }
}

function assertMessageId(id: unknown): asserts id is string {
  if (typeof id !== 'string' || !id) {
    throw new ProjectionContractError('MISSING_MESSAGE_ID', `messageID 缺失或非字符串: ${String(id)}`)
  }
  if (!id.startsWith('msg')) {
    throw new ProjectionContractError('BAD_ID_PREFIX', `messageID 前缀不符 ^msg: ${id}`)
  }
}

// ---- 1. 身份键派生 --------------------------------------------------------------

/**
 * 消息级键（B-8 单点口径）：assistant 回合消息 id = `round_<首条 assistant record.id>`。
 * 与历史构造器 kernelMessagesToPersisted（EurekaAgentService.ts:2097）同一公式——
 * 实时侧 rekey-on-bind 与历史侧批量构造经本函数共用单点定义（双端对拍的前提）。
 */
export function deriveTurnMessageId(firstAssistantRecordId: string): string {
  assertMessageId(firstAssistantRecordId)
  return `round_${firstAssistantRecordId}`
}

/**
 * 块级键（B-12 单点口径）：
 *   text      → `blk_text_<part.id>`
 *   reasoning → `blk_thinking_<part.id>`
 *   tool      → `blk_tool_<callID>`（callID 缺失显式拒绝——不降级 part.id，消除
 *               历史 id=callID 优先与实时 part.id 的双源；双通道同一 tool part
 *               在归一化键上恒等）
 *   step-*    → 不产块（NON_BLOCK_PART_KIND，调用方误用显式拒绝）
 */
export function deriveBlockId(part: KernelPartRef): string {
  if (part === null || typeof part !== 'object') {
    throw new ProjectionContractError('MISSING_PART_ID', `part 非对象: ${String(part)}`)
  }
  assertPartId(part.id)
  assertMessageId(part.messageID)
  switch (part.type) {
    case 'text':
      return `blk_text_${part.id}`
    case 'reasoning':
      return `blk_thinking_${part.id}`
    case 'tool': {
      if (typeof part.callID !== 'string' || !part.callID) {
        throw new ProjectionContractError(
          'MISSING_CALL_ID',
          `tool part 缺 callID（显式拒绝，不降级 part.id）: part.id=${part.id}`
        )
      }
      return `blk_tool_${part.callID}`
    }
    case 'step-start':
    case 'step-finish':
      throw new ProjectionContractError(
        'NON_BLOCK_PART_KIND',
        `${part.type} 不产块（step 边界语义由顺序锚承载，非块实体）: part.id=${part.id}`
      )
    default:
      throw new ProjectionContractError(
        'NON_BLOCK_PART_KIND',
        `未知 part 类别: ${String((part as KernelPartRef).type)}`
      )
  }
}

// ---- 2. 块顺序语义（核 part 时间序，step 边界由下标天然承载） ---------------------

function assertPartIndex(index: number): void {
  if (typeof index !== 'number' || !Number.isInteger(index) || index < 0) {
    throw new ProjectionContractError('FIELD_OUT_OF_RANGE', `partIndex 越界（须为非负整数）: ${String(index)}`)
  }
}

/**
 * 块顺序比较器：同一消息内块序 = 锚定 part 在核 part 序列中的下标升序。
 * step-start/step-finish 在序列中占位，故「step 边界前的块恒先于边界后的块」
 * 由同一比较规则天然覆盖，无需特判。
 */
export function compareBlockOrder(a: BlockOrderAnchor, b: BlockOrderAnchor): number {
  assertPartIndex(a?.partIndex)
  assertPartIndex(b?.partIndex)
  return a.partIndex - b.partIndex
}

/** 由消息 part 序列派生某 part 的顺序锚；序列缺席该 part → PART_NOT_FOUND（禁静默兜底）。 */
export function deriveBlockOrderAnchor(parts: KernelPartRef[], partId: string): BlockOrderAnchor {
  assertPartId(partId)
  const index = Array.isArray(parts) ? parts.findIndex((p) => p?.id === partId) : -1
  if (index < 0) {
    throw new ProjectionContractError('PART_NOT_FOUND', `part 序列中找不到 ${partId}`)
  }
  return { partIndex: index }
}

// ---- 3. role 过滤谓词（user 回声不产 assistant 块） --------------------------------

/**
 * 开块判定（forensics §4.2 附带发现 / §4.4-6）：mapped 流中 text.started 可能归属
 * user 消息（实帧 prt_0dedd9fa7001 → messageID=user 消息），开 assistant 块前必须
 * 以「messageID 归属的 message.updated info.role」过滤。
 * role 缺失/未知 → UNKNOWN_ROLE 显式拒绝（过滤不得静默放行，也不得静默吞掉）。
 */
export function shouldOpenAssistantBlock(role: string | null | undefined): boolean {
  if (role === 'assistant') return true
  if (role === 'user') return false
  throw new ProjectionContractError('UNKNOWN_ROLE', `message role 缺失或未知: ${String(role)}`)
}

// ---- 4. turn 粒度定义（step 合并规则） ----------------------------------------------

/**
 * step 合并规则单点：step-finish reason = 'tool-calls' 时回合并续（工具调用后
 * 模型继续输出仍属同一回合），其余 reason（stop/error/abort/cancel）回合收口。
 * 对齐 isTurnComplete（EurekaAgentService.ts:1685 finish!=='tool-calls' → 完成）
 * 与历史合并（kernelMessagesToPersisted :2095 同一回合=两条 user 消息之间）。
 */
export const STEP_MERGE_FINISH_REASON = 'tool-calls'

export function isSameTurnAfterStep(finishReason: string | null | undefined): boolean {
  return finishReason === STEP_MERGE_FINISH_REASON
}
