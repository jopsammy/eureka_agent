import { useRuntime } from '@renderer/hooks/useRuntime'
import type { RootState } from '@renderer/store'
import { useAppSelector } from '@renderer/store'
import { messageBlocksSelectors } from '@renderer/store/messageBlock'
import { selectMessagesForTopic } from '@renderer/store/newMessage'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { shallowEqual } from 'react-redux'

const EMPTY_DELEGATED_BLOCKS: SubagentMessageBlock[] = []

/**
 * F17 R7-B3-P2：只派生「当前 topic 的 SUBAGENT 块数组」——与改前整表遍历的输出**逐项相同**
 * （同块、同序、同引用）。用作订阅选择器：无关块（含流式 main_text / 孤儿块）更新时，
 * 派生数组元素引用不变 ⇒ 配合 `shallowEqual` 使返回引用稳定 ⇒ 调用点不重渲。
 */
export const selectDelegatedSubagentBlocks = (
  state: RootState,
  topicId: string | null,
  activeSessionId?: string | null
): SubagentMessageBlock[] => {
  if (!topicId) return EMPTY_DELEGATED_BLOCKS
  const messages = selectMessagesForTopic(state, topicId)
  if (!messages || messages.length === 0) return EMPTY_DELEGATED_BLOCKS
  const blockEntities = messageBlocksSelectors.selectEntities(state)
  const result: SubagentMessageBlock[] = []
  for (const message of messages) {
    for (const blockId of message.blocks ?? []) {
      const block = blockEntities[blockId]
      if (!block || block.type !== MessageBlockType.SUBAGENT) continue
      // W4 显式直接子守卫（2026-12-15）：parentSessionId 非空且不等于当前 activeSessionId
      // 的块（孙辈/旁系）不得进入当前代委派面；未归属（空/null parent）保留旧行为。
      // 未提供 activeSessionId（既有两参 selector 调用面）保持旧语义不过滤。
      const parent = typeof block.parentSessionId === 'string' ? block.parentSessionId.trim() : ''
      if (parent && activeSessionId && parent !== activeSessionId) continue
      result.push(block)
    }
  }
  return result
}

/**
 * S2-b「委派显式展示」：从当前主会话（topic messages）中提取委派（SUBAGENT）block 列表。
 *
 * 数据地基（GN-004 F-1 修正）：委派分组不依赖 Cherry session 的 parentID，
 * 而是由当前 topic 的 message blocks 直接驱动——遍历当前 topic 的 messages →
 * filter `type === SUBAGENT`。**不按 ref 去重**（人类要求：该主对话对应的所有
 * subagent 委派都应可见，同一 ref 多次委派（如多轮 S2:步N）逐次展示）。
 * 委派分组因此天然跟随当前主会话切换。
 *
 * F17 R7-B3-P2 修复（2026-10-09）：订阅**只订阅派生结果** `selectDelegatedSubagentBlocks`
 * 并以 `shallowEqual` 比较——旧实现在此订阅**整张 `messageBlocks.entities` map**（引用相等），
 * 任何 `updateOneBlock`（含孤儿块）都会换 map 引用 → 调用点 `AgentChat:175` /
 * `AgentSessionInputbar:386`（未 memo）整体重渲 ~40ms（B3P2_78MS.md §6）。收窄后无关块更新
 * 返回引用不变 ⇒ 调用点不重渲；SUBAGENT 块变化/增删时正常重渲。
 */
export const useDelegatedSubagentBlocks = (agentId: string | null): SubagentMessageBlock[] => {
  const { chat } = useRuntime()
  const activeSessionId = agentId ? chat.activeSessionIdMap[agentId] : null
  const topicId = activeSessionId ? buildAgentSessionTopicId(activeSessionId) : null
  // F17 R7-B3-P2 红先证对照门控（默认关=新窄订阅；开=复现旧过宽订阅，仅测量用、可回退）：
  // window.__b3_ablate_delsub === 1 ⇒ equalityFn 退化为引用相等（每次 store 通知返回新数组
  // ⇒ 调用点重渲，复现旧宽订阅唤醒口径）；默认（undefined/0）用 shallowEqual（无关块更新不重渲）。
  const __b3AblateDelSub = (globalThis as { __b3_ablate_delsub?: number }).__b3_ablate_delsub === 1
  if (__b3AblateDelSub) {
    ;(globalThis as { __b3_abl_hit_delsub?: number }).__b3_abl_hit_delsub =
      ((globalThis as { __b3_abl_hit_delsub?: number }).__b3_abl_hit_delsub ?? 0) + 1
  }

  return useAppSelector(
    (state) => selectDelegatedSubagentBlocks(state, topicId, activeSessionId),
    __b3AblateDelSub ? undefined : shallowEqual
  )
}

// E53（f14 SB1）：委派视图投影（toDelegatedView）与 kind→颜色（getSubagentKindColor）统一迁出至
// 四轴语义模型（services/subagent/subagentSpec）——身份判定改查注册表，禁止就地硬编码 role 视觉；
// 缺省/非法 kind 一律中性 unknown（原 `kind || 'governance'` 冒充已废除）。此处 re-export 保持既有 import 面。
export type { DelegatedView } from '@renderer/services/subagent/subagentSpec'
export { getSubagentKindColor, toDelegatedView } from '@renderer/services/subagent/subagentSpec'
