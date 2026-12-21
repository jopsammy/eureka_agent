/**
 * R5-22：回合续接判定——`[治理回传]` user 消息与治理族 subagent 一律同回合续接，不产生新回合。
 *
 * 恢复来源（R9 REC/R-C）：从冻结 `dist/index.js`（SHA-256 b95bc139…）逐函数反拆，
 * 行为与 bundle 逐字等值；仅补类型，不新增/不修正语义。
 *
 * 纯函数：零 I/O、同输入同输出、不改输入。
 */
import { governanceFamilyOf } from './governanceGroup'

/** 治理回传消息前缀（push 通道注入父会话的 user 角色消息）。 */
export const GOVERNANCE_PUSH_PREFIX = '[治理回传]'

const MAIN_TEXT_BLOCK_TYPE = 'main_text'

export interface ContinuationMessageLike {
  role?: unknown
  blocks?: readonly unknown[]
}

export interface ContinuationBlockLike {
  type?: unknown
  content?: unknown
}

export type ContinuationBlockLookup = (blockId: unknown) => ContinuationBlockLike | null | undefined

/** 文本是否以 `[治理回传]` 开头（允许前导空白）。 */
export const isGovernancePushText = (value: unknown): boolean =>
  typeof value === 'string' && value.trimStart().startsWith(GOVERNANCE_PUSH_PREFIX)

/**
 * 消息的首个 `main_text` 块正文；无消息/无块查找器/无该块 → null。
 * 命中 `main_text` 但 content 非字符串 → null（不继续向后找，与 dist 一致）。
 */
export const firstMainTextContent = (
  message: ContinuationMessageLike | null | undefined,
  blockOf?: ContinuationBlockLookup | null
): string | null => {
  if (!message || !blockOf) return null
  for (const blockId of message.blocks ?? []) {
    const block = blockOf(blockId)
    if (block && block.type === MAIN_TEXT_BLOCK_TYPE) {
      return typeof block.content === 'string' ? block.content : null
    }
  }
  return null
}

/** user 角色的治理回传消息 ⇒ 续接消息（不构成回合边界）。 */
export const isGovernanceContinuationMessage = (
  message: ContinuationMessageLike | null | undefined,
  blockOf?: ContinuationBlockLookup | null
): boolean =>
  !message || message.role !== 'user'
    ? false
    : isGovernancePushText(firstMainTextContent(message, blockOf))

/** 治理族 subagent（Geass / Homura / GN-004 / unknown）⇒ 续接，不新开回合。 */
export const isGovernanceSubagentContinuation = (identity: unknown): boolean =>
  governanceFamilyOf(identity) !== null
