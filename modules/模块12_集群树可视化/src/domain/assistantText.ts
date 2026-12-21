/**
 * r7（2026-11-03）：当前回合 assistant 文本是否**非空**（相位单源证据门控）。
 *
 * - 只看 `originInputId` 之后的消息（消息顺序权威）；
 * - 只认 assistant 角色的 `main_text` 块，且 `content` 去空白后非空；
 * - **不**把「assistant 消息壳存在」当作文本证据（空壳 ⇒ false）；
 * - 纯函数：零 I/O、同输入同输出、不改输入。
 *
 * 注意：本模块**不**进 `domain/index.ts` 的公开 barrel（domain parity 以 dist 为仲裁者）；
 * 宿主（`ClusterTreeTrigger`）按既有直连模块路径消费（与 `reportSourceModel` 同法）。
 */
import type { TurnBlockLookup, TurnMessageLike } from './turnTimeline'

const nonEmptyId = (value: unknown): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value : null

export const hasAssistantTextInCurrentTurn = (
  messages: readonly TurnMessageLike[] | null | undefined,
  originInputId: string,
  blockOf?: TurnBlockLookup
): boolean => {
  const list = Array.isArray(messages) ? messages : []
  const origin = nonEmptyId(originInputId)
  if (origin === null || !blockOf) return false
  let afterOrigin = false
  for (const message of list) {
    if (!message) continue
    if (!afterOrigin) {
      if (message.id === origin) afterOrigin = true
      continue
    }
    if (message.role !== 'assistant') continue
    for (const blockId of message.blocks ?? []) {
      const block = blockOf(blockId)
      if (!block || block.type !== 'main_text') continue
      if (typeof block.content === 'string' && block.content.trim() !== '') return true
    }
  }
  return false
}
