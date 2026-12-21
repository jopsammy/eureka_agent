/**
 * f27 R9-1（2026-10-27）：根回合真实活跃源（H 单写）。
 *
 * 根因（R9 V2a 复盘）：`runtime.generating` 只在 paintings 流程置 true，
 * agents/eureka 会话从不置 true ⇒ `deriveRootPhase` 永远先落 idle，`preparing` 不可能出现。
 *
 * 真实活跃源（与输入栏停止钮 / `AgentWorkingIndicator` 同源）：
 *   topicId = buildAgentSessionTopicId(rootSessionId)
 *   loading = messages.loadingByTopic[topicId]
 *   rootTurnActive = isTopicRunning(loading)
 *
 * 纪律：只读 store（不依赖 Redux Provider，与 `useRootTurnMeta` 同口径）；
 * 不改状态机、不新增判定源。
 */
import store from '@renderer/store'
import { isTopicRunning } from '@renderer/services/subagent/subagentState'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useMemo, useSyncExternalStore } from 'react'

const EMPTY_LOADING: Record<string, boolean> = {}

const getLoadingSnapshot = (): Record<string, boolean> =>
  store.getState().messages?.loadingByTopic ?? EMPTY_LOADING

/** 纯读：某 topic 是否 loading（导出供单测复算）。 */
export const topicLoadingOf = (
  loadingByTopic: Record<string, boolean> | undefined,
  topicId: string
): boolean => (topicId !== '' ? Boolean(loadingByTopic?.[topicId]) : false)

/** 根回合是否真实在跑（唯一源）。 */
export const useClusterRootTurnActive = (rootSessionId: string | null): boolean => {
  const topicId = useMemo(
    () => (rootSessionId ? buildAgentSessionTopicId(rootSessionId) : ''),
    [rootSessionId]
  )
  const loadingByTopic = useSyncExternalStore(store.subscribe, getLoadingSnapshot, getLoadingSnapshot)
  return useMemo(() => isTopicRunning(topicLoadingOf(loadingByTopic, topicId)), [loadingByTopic, topicId])
}
