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
  /** 渲染期最新 sessionId（用于拦截切换窗口内旧订阅的回调写回）。 */
  const sessionIdRef = useRef<string | null>(sessionId)
  sessionIdRef.current = sessionId

  /** roots 差集基线（重建/会话切换时重置，防跨会话泄漏写）。 */
  const prevRootsRef = useRef<string[]>([])
  /** 当前基线所属会话（与 sessionIdRef 双重守卫，防旧基线跨会话写回）。 */
  const baselineSessionIdRef = useRef<string | null>(null)
  /** 当前会话期望 roots（重建 echo 识别：与 desired 归一化一致时不触发写回）。 */
  const desiredRootsRef = useRef<string[]>([])
  /** 重建 roots 期间屏蔽写回（重建本身不是用户增删 root）。 */
  const syncingRef = useRef(false)

  // 方向③：session.accessible_paths → store（整组重建，切会话不残留上一会话 roots）
  useEffect(() => {
    if (!sessionId) {
      // 2026-12-22：空会话态清理 IDE roots（不残留上一会话工作根）。
      baselineSessionIdRef.current = null
      desiredRootsRef.current = []
      prevRootsRef.current = []
      syncingRef.current = true
      try {
        idePanelStore.setRoots([])
      } finally {
        syncingRef.current = false
      }
      return
    }
    const sessionRoots = (accessiblePaths ?? []).map(normalizeWorkspacePath).filter(Boolean)
    const ec7Roots = (idePanelContextBus.snapshot()?.workspaceRoots ?? [])
      .map(normalizeWorkspacePath)
      .filter(Boolean)
    const desired: string[] = []
    for (const root of [...sessionRoots, ...ec7Roots]) {
      if (root && !desired.includes(root)) desired.push(root)
    }
    syncingRef.current = true
    baselineSessionIdRef.current = sessionId
    desiredRootsRef.current = desired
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
      // 2026-12-22：稳定 sessionId/基线守卫——旧订阅（切会话前的闭包）或基线未就绪时
      // 一律不写回，避免异步 emit 用旧基线 PATCH accessible_paths 导致跳仓。
      if (!sessionIdRef.current || sessionIdRef.current !== sessionId) return
      if (baselineSessionIdRef.current !== sessionId) return
      const nextRoots = [...idePanelStore.getState().roots]
      const normNext = nextRoots.map(normalizeWorkspacePath).filter(Boolean)
      const normDesired = desiredRootsRef.current.map(normalizeWorkspacePath).filter(Boolean)
      if (
        normNext.length === normDesired.length &&
        normNext.every((root, index) => root === normDesired[index])
      ) {
        // 重建 echo（含异步 emit）：仅同步基线，不视为用户增删 root
        prevRootsRef.current = nextRoots
        return
      }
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
