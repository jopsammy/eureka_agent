import store, { useAppDispatch } from '@renderer/store'
import { newMessagesActions } from '@renderer/store/newMessage'
import { loadTopicMessagesThunk } from '@renderer/store/thunk/messageThunk'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useEffect } from 'react'

export function useSessionChanged(
  agentId: string | undefined,
  mutate: () => void,
  // 2026-12-10：会话活动（运行/更新）回调——在列表重拉前执行。
  // 用于「活跃会话上浮到最上并持久化」；先持久化再 mutate，避免重拉读到旧顺序闪回。
  onChanged?: (sessionId: string) => void | Promise<void>
) {
  const dispatch = useAppDispatch()

  useEffect(() => {
    if (!agentId) return
    const cleanup = window.api.agentSessionStream.onSessionChanged(async (data) => {
      if (data.agentId === agentId) {
        try {
          if (onChanged) await onChanged(data.sessionId)
        } finally {
          mutate()
        }
        const topicId = buildAgentSessionTopicId(data.sessionId)
        // Show fulfilled indicator (green dot) on the session item
        dispatch(
          newMessagesActions.setTopicFulfilled({
            topicId,
            fulfilled: true
          })
        )
        // Only force-reload from DB when the exchange was persisted headlessly
        // (i.e. the renderer was NOT streaming in real-time). When the renderer
        // was watching, it already has the rich data in Redux via BlockManager,
        // and force-reloading here would race with its fire-and-forget DB writes.
        if (data.headless) {
          const currentTopicId = store.getState().messages.currentTopicId
          if (currentTopicId === topicId) {
            void dispatch(loadTopicMessagesThunk(topicId, true))
          }
        }
      }
    })
    return cleanup
  }, [agentId, dispatch, mutate, onChanged])
}
