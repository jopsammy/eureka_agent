import { useAppSelector } from '@renderer/store'
import { selectRootInputIdFromState } from '@renderer/services/subagent/rootInput'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useMemo } from 'react'

/**
 * R3-1 接线（W1-β / G3）：读取当前 agent 会话的根用户输入消息 id（H3=D 因果原点）。
 *
 * - 数据源 = 既有消息 store（`state.messages.messageIdsByTopic` + `entities`），不新增状态源；
 * - 取不到 / 无 user 消息 / id 畸形 ⇒ `null`（上游必落 `unassigned`，**禁止伪造**）；
 * - 只读派生，不写 store、不持久化、不跨进程。
 */
export const useRootInputId = (sessionId: string | null): string | null => {
  const topicId = useMemo(() => (sessionId ? buildAgentSessionTopicId(sessionId) : ''), [sessionId])
  // R5-22：把块实体表一并交给纯函数——`[治理回传]` user 消息按共享判据跳过，不产生新 origin。
  return useAppSelector((state) =>
    selectRootInputIdFromState(state.messages, topicId, state.messageBlocks?.entities)
  )
}
