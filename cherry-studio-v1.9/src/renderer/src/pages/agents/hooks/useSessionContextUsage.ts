/**
 * 上下文用量「小水杯」薄 hook（Phase C GUI，2026-12-09 人类「GUI 做成小水杯」）。
 *
 * 纯派生（口径 / 分子 / 百分比 / 阈值 / 降级 / 压缩纪元 / 清空边界 / 模型归属 / 状态机）见
 * `./contextUsageModel`；本文件只负责「读当前会话消息 + 经主进程只读 IPC 取分母 + 组合视图」，
 * 并回导纯函数以便调用方按需使用。分母不可用一律降级（不阻塞渲染、不伪造）。
 *
 * 2026-12-11（人类反馈：机制不够健壮、长尾未覆盖）：分母改用「产生 usage 的消息模型」；
 * 压缩纪元取 history 信封（持久、跨重启）+ 实时 `useCompactionStatus`（operation.upto_seq）；
 * 「已加载」判定排除加载失败残留，允许重试；
 * 2026-12-11 边界感知重构：清空/新上下文边界、显式状态机、limits 新鲜度（IPC 广播 + focus/topic
 * 刷新 + 有界重试）。
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

import { useAppDispatch, useAppSelector } from '@renderer/store'
import { selectMessagesForTopic } from '@renderer/store/newMessage'
import { loadTopicMessagesThunk, resolveKernelIdHint } from '@renderer/store/thunk/messageThunk'
import { useCompactionStatus } from '@renderer/services/CompactionStatusService'
import {
  extractAgentSessionIdFromTopicId,
  isAgentSessionTopicId
} from '@renderer/utils/agentSession'

import {
  computeContextUsage,
  findLastClearIndex,
  resolveContextTopicId,
  deriveStateHint,
  mergeContextEpoch,
  type ContextUsageMessage,
  type ContextUsageState,
  type ContextUsageView,
  type ProviderLimitsMap
} from './contextUsageModel'

export * from './contextUsageModel'

export interface UseSessionContextUsageParams {
  /** agent 会话 id（可选；与 `topicId` 二者给其一即可）。 */
  sessionId?: string
  /** 直接指定 topic id（首页 home topic 用；优先于 `sessionId`）。 */
  topicId?: string
  /** 当前选中模型 ref（仅当消息自身无模型时回退分母 / 展示回退）。 */
  modelRef?: string | null
  provider?: string | null
  modelName?: string | null
}

export interface UseSessionContextUsageResult {
  view: ContextUsageView
  refresh: () => void
}

/** 有界重试：get 失败时最多重试次数与退避基准（防止请求风暴）。 */
const LIMITS_RETRY_MAX = 3
const LIMITS_RETRY_BASE_MS = 400

/**
 * 解析消息视图所属 topic id（纯函数，无 React 依赖）：
 * - `topicId` 非空 → 原样返回（首页 home topic 直传）；
 * - 否则 `sessionId` 非空 → `buildAgentSessionTopicId(sessionId)`（agent 会话兼容旧路径）；
 * - 都空 → 空串（调用方据此优雅降级为无消息视图）。
 *
 * 定义见 `./contextUsageModel`（纯函数，供逻辑测试零重依赖导入）；此处 re-export 保持既有导入面。
 */

/** 按 topic 解析核会话 id（agent topic 走提示缓存；普通 topic 返回空——不做压缩纪元查询）。 */
export function resolveContextKernelSessionId(topicId: string): string {
  if (!topicId || !isAgentSessionTopicId(topicId)) return ''
  const cherryId = extractAgentSessionIdFromTopicId(topicId)
  if (!cherryId) return ''
  return resolveKernelIdHint(cherryId) ?? ''
}

/**
 * 读当前会话「边界之后最后一条带 token 的 assistant」+ 该消息模型的分母 + 压缩/清空边界，
 * 组合为视图。`window.api.eurekaProviderLimits.get()` 失败/缺失 → 降级（percent=null，只显输入 tokens）。
 */
export function useSessionContextUsage({
  sessionId,
  topicId: topicIdProp,
  modelRef,
  provider,
  modelName
}: UseSessionContextUsageParams): UseSessionContextUsageResult {
  const topicId = useMemo(
    () => resolveContextTopicId({ sessionId, topicId: topicIdProp }),
    [sessionId, topicIdProp]
  )
  const messages = useAppSelector((state) =>
    topicId ? selectMessagesForTopic(state, topicId) : undefined
  )
  // 「打开即有历史」：topic 从未初始化 / 不在加载中时，兜底拉一次历史（chatbox 与 agents 同源：
  // 均经 loadTopicMessagesThunk → newMessage slice）。加载完成后 selector 自动响应，无需发新消息。
  const topicHistoryUnavailable = useAppSelector((state) =>
    topicId ? Boolean(state.messages?.historyStateByTopic?.[topicId]) : false
  )
  const topicLoaded = useAppSelector(
    (state) =>
      topicId
        ? Boolean(state.messages?.messageIdsByTopic?.[topicId]) &&
          !state.messages?.historyStateByTopic?.[topicId]
        : false
  )
  const topicLoading = useAppSelector((state) => (topicId ? Boolean(state.messages?.loadingByTopic?.[topicId]) : false))
  const dispatch = useAppDispatch()
  const attemptedTopicRef = useRef<string | null>(null)

  useEffect(() => {
    attemptedTopicRef.current = null
  }, [topicId])

  useEffect(() => {
    if (!topicId || topicLoaded || topicLoading) return
    if (attemptedTopicRef.current === topicId) return
    // 每个 topic 仅兜底一次，防失败重试成环（资源护栏）；失败残留（historyStateByTopic）
    // 不再被当作「已加载」，下次挂载/切回会重新尝试。
    attemptedTopicRef.current = topicId
    void dispatch(loadTopicMessagesThunk(topicId))
  }, [dispatch, topicId, topicLoaded, topicLoading, topicHistoryUnavailable])

  const [limits, setLimits] = useState<ProviderLimitsMap | undefined>(undefined)
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const retryCountRef = useRef(0)

  const clearRetry = useCallback(() => {
    if (retryTimerRef.current != null) {
      clearTimeout(retryTimerRef.current)
      retryTimerRef.current = null
    }
  }, [])

  const refresh = useCallback(() => {
    clearRetry()
    void (async () => {
      try {
        const result = await window.api?.eurekaProviderLimits?.get?.()
        if (result) {
          setLimits(result)
          retryCountRef.current = 0
          return
        }
        throw new Error('limits-unavailable')
      } catch {
        // 降级：分母不可用 → 只显输入 tokens；有界退避重试（不风暴）。
        retryCountRef.current += 1
        if (retryCountRef.current <= LIMITS_RETRY_MAX) {
          const delay = LIMITS_RETRY_BASE_MS * retryCountRef.current
          retryTimerRef.current = setTimeout(() => {
            retryTimerRef.current = null
            refresh()
          }, delay)
        }
      }
    })()
  }, [clearRetry])

  useEffect(() => {
    refresh()
    return clearRetry
  }, [refresh, clearRetry])

  // limits 新鲜度：主进程 sync 后广播 → 订阅刷新；窗口聚焦 / topic 切换亦刷新。
  useEffect(() => {
    const off = window.api?.eurekaProviderLimits?.onChanged?.(() => refresh())
    const onFocus = () => refresh()
    window.addEventListener('focus', onFocus)
    return () => {
      if (typeof off === 'function') off()
      window.removeEventListener('focus', onFocus)
    }
  }, [refresh])

  useEffect(() => {
    // topic 切换：分母可能不同（不同模型设置），刷新一次。
    refresh()
  }, [topicId, refresh])

  // 压缩纪元：信封持久值（history 拉取时写入 store，跨重启）+ 实时压缩状态（已成功 operation）。
  const envelopeCompaction = useAppSelector((state) =>
    topicId ? state.messages?.compactionByTopic?.[topicId] : undefined
  )
  const storeKernelSessionId = useAppSelector((state) =>
    topicId ? state.messages?.kernelSessionIdByTopic?.[topicId] : undefined
  )
  const kernelSessionId = useMemo(
    () => storeKernelSessionId || resolveContextKernelSessionId(topicId),
    [storeKernelSessionId, topicId]
  )
  const liveCompaction = useCompactionStatus(kernelSessionId || undefined)
  const epoch = useMemo(() => {
    const operation = liveCompaction?.operation
    const succeeded = operation?.state === 'succeeded'
    return mergeContextEpoch(envelopeCompaction, {
      uptoSeq: operation?.upto_seq,
      updatedAtMs: operation?.updated_at_ms,
      hasAppliedCompaction: liveCompaction?.has_applied_compaction,
      succeeded
    })
  }, [envelopeCompaction, liveCompaction])

  // 清空/新上下文边界：最后一条 type:'clear' 消息位置（agent 无 clear → -1）。
  const clearIndex = useMemo(
    () => findLastClearIndex(messages as readonly ContextUsageMessage[] | undefined),
    [messages]
  )

  const stateHint = useMemo(
    () =>
      deriveStateHint({
        hasTopic: Boolean(topicId),
        loaded: topicLoaded,
        loading: topicLoading,
        unavailable: topicHistoryUnavailable,
        hasMessages: (messages?.length ?? 0) > 0
      }),
    [topicId, topicLoaded, topicLoading, topicHistoryUnavailable, messages]
  )

  const view = useMemo(
    () =>
      computeContextUsage(messages as readonly ContextUsageMessage[] | undefined, limits, {
        selectedModelRef: modelRef,
        epoch,
        clearIndex,
        provider,
        modelName,
        stateHint
      }),
    [messages, limits, modelRef, epoch, clearIndex, provider, modelName, stateHint]
  )

  return { view, refresh }
}

/** 供组件/测试消费的状态类型别名。 */
export type { ContextUsageState }
