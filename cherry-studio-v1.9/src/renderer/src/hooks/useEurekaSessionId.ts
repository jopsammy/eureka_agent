import { getKernelIdHintsVersion, resolveKernelIdHint, subscribeKernelIdHints } from '@renderer/store/kernelIdHints'
import { extractAgentSessionIdFromTopicId, isAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useMemo, useSyncExternalStore } from 'react'

/**
 * topicId → 核 `ses_*` 会话 id 归一（与 loading 守卫 / eureka 能力同源）。
 * agent-session topic 走核 id 提示缓存，普通 topic 直接以 topicId 作会话 id。
 */
export function resolveEurekaSessionId(topicId?: string): string {
  if (!topicId) return ''
  if (isAgentSessionTopicId(topicId)) {
    return resolveKernelIdHint(extractAgentSessionIdFromTopicId(topicId)) ?? ''
  }
  return topicId
}

/**
 * 渲染层 hook：稳定解析 topicId 对应的核会话 id（供压缩状态等桥接线复用）。
 *
 * 2026-12-10（压缩中状态跨会话感知修复）：**订阅核 id 提示缓存版本**——hint 常在后置写入
 * （mount 探针），只依赖 topicId 会让首渲染的 `''` 永久冻结（banner 不显示 / 切换后串态）。
 * 版本变化即重算；`topicId` 变化仍立即用新 topicId 解析，hint 未就绪返回 `''`（**不复用**旧
 * 会话 id）——切走即新 topicId 不显示旧状态，切回 hint 就绪 → 重算回原会话。
 */
export function useEurekaSessionId(topicId?: string): string {
  const hintVersion = useSyncExternalStore(
    subscribeKernelIdHints,
    getKernelIdHintsVersion,
    getKernelIdHintsVersion
  )
  // hintVersion 仅作订阅回填触发器（hint 到达后重算），不参与解析本身。
  return useMemo(() => resolveEurekaSessionId(topicId), [topicId, hintVersion])
}
