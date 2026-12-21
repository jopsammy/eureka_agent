/**
 * E11 双向幂等同步 hook（f13 T9-F.1）：session.accessible_paths ↔ idePanelStore.roots。
 *
 * 单一真相源 = session.accessible_paths（落库持久）；idePanelStore.roots 为派生态。
 * 本 hook 补双向写回通道（变更档：.trae/documents/20260928_模块0_E11路径幂等同步.md）：
 *
 * - 方向②（IDE → session）：订阅 idePanelStore（仅用 dist 既有导出面
 *   subscribe/getState，兼容批5c dist 重建前后两个世界线），按 roots 差集
 *   经 computeAccessiblePathsWriteback 计算写回（added 追加 / removed 移除 /
 *   EC-7 上下文 roots 排除 / 归一化无差异不写）；
 * - 方向③（session → IDE）：会话切换 / accessible_paths 变化时经 `setRoots`
 *   整组重建 store roots（跟随当前活动会话重建/归一，不残留上一会话 roots）；
 * - 重建期间以 syncing 标志屏蔽订阅回调，避免重建本身触发错误写回。
 *
 * 断循环：方向②写回 → SWR mutate → 方向③ setRoots 与当前一致（无 emit）→ 收敛；反向同理。
 */
import { idePanelContextBus, idePanelStore } from '@ide-panel'
import { useUpdateSession } from '@renderer/hooks/agents/useUpdateSession'
import type { AgentSessionEntity } from '@renderer/types'
import { useEffect, useRef } from 'react'

import { computeAccessiblePathsWriteback, normalizeWorkspacePath } from './workspacePathsSync'

export function useAccessiblePathsIdeSync(
  agentId: string | null,
  session: AgentSessionEntity | null | undefined
): void {
  const { updateSession } = useUpdateSession(agentId)
  const sessionId = session?.id ?? null
  const accessiblePaths = session?.accessible_paths
  const accessiblePathsKey = (accessiblePaths ?? []).join('\u0000')

  /** 订阅回调内读最新 accessible_paths（避免闭包捕获过期值）。 */
  const pathsRef = useRef<string[]>([])
  pathsRef.current = accessiblePaths ?? []

  /** roots 差集基线（重建/会话切换时重置，防跨会话泄漏写）。 */
  const prevRootsRef = useRef<string[]>([])
  /** 重建 roots 期间屏蔽写回（重建本身不是用户增删 root）。 */
  const syncingRef = useRef(false)

  // 方向③：session.accessible_paths → store（整组重建，切会话不残留上一会话 roots）
  useEffect(() => {
    if (!sessionId) return
    const sessionRoots = (accessiblePaths ?? []).map(normalizeWorkspacePath).filter(Boolean)
    const ec7Roots = (idePanelContextBus.snapshot()?.workspaceRoots ?? [])
      .map(normalizeWorkspacePath)
      .filter(Boolean)
    const desired: string[] = []
    for (const root of [...sessionRoots, ...ec7Roots]) {
      if (root && !desired.includes(root)) desired.push(root)
    }
    syncingRef.current = true
    prevRootsRef.current = desired
    try {
      idePanelStore.setRoots(desired)
    } finally {
      syncingRef.current = false
    }
    // 依赖用可序列化 key，避免数组引用抖动导致重复重建
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, accessiblePathsKey])

  // 方向②：store roots 差集 → session.accessible_paths 写回
  useEffect(() => {
    if (!sessionId) return
    const unsubscribe = idePanelStore.subscribe(() => {
      if (syncingRef.current) return
      const nextRoots = [...idePanelStore.getState().roots]
      const prevRoots = prevRootsRef.current
      prevRootsRef.current = nextRoots
      const ec7Roots = idePanelContextBus.snapshot()?.workspaceRoots ?? []
      const next = computeAccessiblePathsWriteback(pathsRef.current, prevRoots, nextRoots, ec7Roots)
      if (!next) return
      void updateSession({ id: sessionId, accessible_paths: next }, { showSuccessToast: false })
    })
    return unsubscribe
  }, [sessionId, updateSession])
}
