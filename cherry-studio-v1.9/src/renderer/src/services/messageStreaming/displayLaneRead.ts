/**
 * F17 R6-B2-P2（2026-10-07）：显示道「读取前 flush」读取面（II 类消费者接线核心件）。
 *
 * 背景（P0 03 号件）：分轨后显示道可领先 store ≤ 交付链节奏（~150ms+）；复制/导出族等
 * **读 store 内容**的消费者存在读到滞后状态的窗口。处置 = 读取前把显示道本块最新内容
 * 一次性刷入 store（只写 content、只对 MAIN_TEXT、且仅当显示道领先——恒等安全面），
 * 随后按既有读取面读全文。
 *
 * fail-soft：flush 任何异常吞没退回 store 现值（读取动作绝不因显示道故障而失败）。
 * 消融：fastLane off ⇒ latest 恒为空 ⇒ 全部读取恒等现状。
 */
import store from '@renderer/store'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { type Message,MessageBlockType } from '@renderer/types/newMessage'
import { getMainTextContent } from '@renderer/utils/messageUtils/find'

import { fastLane } from './fastLane'

/**
 * 把块的显示道最新内容刷入 store（读取前 flush）。
 * 返回是否实际写入（false = 无显示道条目 / 非 MAIN_TEXT / 显示道未领先——均恒等不动作）。
 */
export const flushFastLaneBlock = (blockId: string): boolean => {
  const laneText = fastLane.latest(blockId)
  if (laneText === undefined) return false
  const state = store.getState()
  const block = state.messageBlocks.entities[blockId] as { type?: MessageBlockType; content?: string } | undefined
  if (!block || block.type !== MessageBlockType.MAIN_TEXT) return false
  const cur = typeof block.content === 'string' ? block.content : ''
  if (laneText.length <= cur.length) return false // 显示道未领先：不动作（防降级/误覆盖）
  store.dispatch(updateOneBlock({ id: blockId, changes: { content: laneText } }))
  return true
}

/**
 * 读取消息主文本（先对消息全部块 flush 显示道，再走既有读取面）。
 * 供复制/导出族等 II 类消费者替换 `getMainTextContent(message)` 直接使用。
 */
export const getMainTextContentFlushed = (message: Message): string => {
  for (const blockId of message.blocks ?? []) {
    try {
      flushFastLaneBlock(blockId)
    } catch {
      // fail-soft：读取面不因 flush 故障失败（退回 store 现值）
    }
  }
  return getMainTextContent(message)
}
