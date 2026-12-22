import AddButton from '@renderer/components/AddButton'
import DraggableVirtualList, { type DraggableVirtualListRef } from '@renderer/components/DraggableList/virtual-list'
// F21 R14 E / 案6①（2026-10-11）：子会话运行标识——共享呼吸点（判定唯一源 = 状态机投影）
import RunningPulse from '@renderer/components/RunningPulse'
import { resolveWorkspaceListGating } from '@renderer/hooks/agents/agentWorkspace'
import {
  clearLastActiveSessionId,
  getLastActiveSessionId,
  isSessionNotFoundError
} from '@renderer/hooks/agents/lastActiveSession'
import { useAgent } from '@renderer/hooks/agents/useAgent'
import { useAgentClient } from '@renderer/hooks/agents/useAgentClient'
import { useCreateDefaultSession } from '@renderer/hooks/agents/useCreateDefaultSession'
import { setSessionWorkspaceKeyHint, useSession } from '@renderer/hooks/agents/useSession'
// F18 A3/E3（2026-10-05）：左栏委派数据源切统一视图（DB 直接子 ∪ block 面委派，
// childSessionId 去重键）——替换原 useChildSessions（仅 DB 直接子，深层/旁系结构性漏行）。
import { useDelegatedSessions, type DelegatedSessionItem as DelegatedSessionEntry } from '@renderer/hooks/agents/useDelegatedSessions'
// F21 R14 E / 案6①（2026-10-11）：左栏条目「运行中」集合（fail-closed 状态机投影 + 订阅）
import { useRunningDelegatedSessions } from '@renderer/hooks/agents/useRunningDelegatedSessions'
import { useSessions } from '@renderer/hooks/agents/useSessions'
import { normalizeWorkspaceKeyForCompare } from '@renderer/hooks/agents/sessionsListCache'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { resolveIdentity } from '@renderer/services/subagent/subagentSpec'
// f14 SB6 / E46：委派区消费 SB3 呈现数据源递归（buildLayeredDelegation）+ SB4 role 分节
// F18 A5 / E4（2026-10-05）：分节数据源平铺 sectionDelegations → 折叠收纳 collapseDelegationSections
// （A4 纯函数层出口；默认 role 单轴 + windowLimit=6，人类已裁 2026-10-05；prop 可注入 = J4c 通路）。
import {
  collapseDelegationSections,
  DEFAULT_DELEGATION_WINDOW_LIMIT,
  type DelegationBlockLike
} from '@renderer/services/subagent/subagentBatch'
import { buildLayeredDelegation } from '@renderer/services/subagent/subagentTree'
// F18 A3/E3：block-only 条目 role 派生与消息流/状态条同源（roleOfSubagent——DelegationGroup/AgentChat 同款）
// 2026-11-16（本档 §七）：左栏委派区治理族标签——仅按显式 governance_type 归一（禁止 name 推断）。
import {
  accentForRole,
  governanceFamilyLabelOf,
  type GovernanceFamilyLabel,
  iconForRole,
  isGovernanceVisual,
  roleOfSubagent
} from '@renderer/services/subagent/subagentVisual'
import { useAppDispatch } from '@renderer/store'
import { newMessagesActions } from '@renderer/store/newMessage'
import { runIntentStartedAt, useRunIntent } from '@renderer/store/runIntent'
import { setActiveSessionIdAction } from '@renderer/store/runtime'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { formatErrorMessage } from '@renderer/utils/error'
import { subscribeEurekaForkSessionCreated } from '@renderer/utils/eurekaForkSession'
import { Alert, Button, Spin } from 'antd'
import { motion } from 'framer-motion'
import { ChevronDown, ChevronRight } from 'lucide-react'
import { throttle } from 'lodash'
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import SessionItem from './SessionItem'

interface SessionsProps {
  agentId: string
  onSelectItem?: () => void
  /** F18 A5 / E4：委派折叠窗口阈值（默认 DEFAULT_DELEGATION_WINDOW_LIMIT=6；配置通路 = J4c） */
  delegationWindowLimit?: number
}

const LOAD_MORE_THRESHOLD = 100
const SCROLL_THROTTLE_DELAY = 150

const Sessions = ({ agentId, onSelectItem, delegationWindowLimit }: SessionsProps) => {
  const { t } = useTranslation()
  // WP-A（2026-12-14）：工程仓是会话级——侧栏 workspace 分组键优先取当前活动会话的
  // accessible_paths[0]；活动会话显式空数组 = 未选工程仓（不回退 agent 默认、不列旧仓会话）。
  const { chat } = useRuntime()
  const { activeSessionIdMap } = chat
  const activeSessionId = activeSessionIdMap[agentId]
  const { agent } = useAgent(agentId)
  // 2026-12-22：切到目录远端/跨实例会话时 activeSession 尚未到达，保留上一次有效 workspaceKey
  // 作为 getSession 查询 hint（服务端据此定位非默认仓目录行，避免 404→清空循环）；
  // 同时记录归属 agent，防切换 agent 时误用上一 agent 的仓 hint。
  const lastWorkspaceKeyRef = useRef<{ agentId: string; key: string } | null>(null)
  const workspaceKeyHint =
    lastWorkspaceKeyRef.current?.agentId === agentId ? lastWorkspaceKeyRef.current.key : undefined
  const { session: activeSession, error: sessionError } = useSession(
    agentId,
    activeSessionId ?? null,
    workspaceKeyHint
  )
  // 2026-12-17 R-2：统一 gating——活动会话加载中/失败不回退 agent 默认根；无明确 workspace 或
  // 显式空根时不以非空 agentId 发无过滤请求（否则服务端返回全仓会话）。
  // 2026-12-22：404 清空 active 后以 fallbackWorkspaceKey 保留当前仓，避免立刻回退 agent 默认仓。
  const gating = resolveWorkspaceListGating({
    activeSession,
    activeSessionId,
    agent,
    sessionError,
    persistedActiveSessionId: getLastActiveSessionId(agentId),
    fallbackWorkspaceKey: workspaceKeyHint
  })
  const workspaceKey = gating.workspaceKey
  if (gating.workspaceKey) {
    lastWorkspaceKeyRef.current = { agentId, key: gating.workspaceKey }
  } else if (gating.explicitEmpty) {
    lastWorkspaceKeyRef.current = null
  }
  useEffect(() => {
    if (gating.workspaceKey) {
      setSessionWorkspaceKeyHint(agentId, gating.workspaceKey)
    } else if (gating.explicitEmpty) {
      setSessionWorkspaceKeyHint(agentId, null)
    }
  }, [agentId, gating.workspaceKey, gating.explicitEmpty])
  const {
    sessions,
    total,
    isLoading,
    error,
    deleteSession,
    hasMore,
    loadMore,
    isLoadingMore,
    isValidating,
    reload,
    reorderSessions,
    promoteSessionToTop
  } = useSessions(gating.listReady ? agentId : null, undefined, workspaceKey)
  // 2026-12-22：当前工作仓防御过滤——accessible_paths 派生归属非当前仓的行不展示（防旧仓残留）。
  const visibleSessions = useMemo(() => {
    if (!workspaceKey) return sessions
    return sessions.filter((session) => {
      const paths = (session as unknown as { accessible_paths?: unknown }).accessible_paths
      if (!Array.isArray(paths)) return true
      const first = typeof paths[0] === 'string' ? paths[0].trim() : ''
      if (first === '') return true
      return normalizeWorkspaceKeyForCompare(first) === normalizeWorkspaceKeyForCompare(workspaceKey)
    })
  }, [sessions, workspaceKey])
  // 2026-12-22 P2-4：visibleSessions 与服务端 total/hasMore/footer 统一（正常服务端已 tombstone+
  // 过滤错仓行，hiddenCount=0；若客户端仍隐藏残余行，则按隐藏数校正 total/hasMore 避免进退两难）。
  const hiddenSessionCount = sessions.length - visibleSessions.length
  const effectiveTotal =
    hiddenSessionCount > 0 ? Math.max(visibleSessions.length, total - hiddenSessionCount) : total
  const effectiveHasMore =
    hiddenSessionCount > 0 ? visibleSessions.length < effectiveTotal : hasMore
  // 2026-12-22：404 失败会话 id 记忆——自动重选必须排除刚失败/不可打开行，防止 404→清空→重选循环。
  const failedSessionIdsRef = useRef<Set<string>>(new Set())
  // 2026-12-17 二次修复：GUI 交互式发送不触发 AgentSession_Changed；真实运行信号 = runIntent
  // （真实 send 置位 / authority/探针 recover 补种），用于活跃会话自动上浮。
  // 复核：以 runIntentStartedAt 作为每次 run 的稳定起始标识（边沿触发，同一 run 只 promote 一次）。
  const activeTopicId = activeSessionId ? buildAgentSessionTopicId(activeSessionId) : null
  const runIntentActive = useRunIntent(activeTopicId)
  const runIntentStart = runIntentActive && activeTopicId ? runIntentStartedAt(activeTopicId) : null
  const promotedRunRef = useRef<string | null>(null)
  const dispatch = useAppDispatch()
  const { createDefaultSession, creatingSession } = useCreateDefaultSession(agentId)
  const listRef = useRef<DraggableVirtualListRef>(null)
  const client = useAgentClient()

  // 2026-12-17 #3 + N1：仅明确「会话不存在」（404/not found）才清理坏 id 与持久化，
  // 回到同仓/默认选择流程；瞬时错误（网络/5xx/限流）保留 activeSessionId/persisted，不跨仓回退。
  useEffect(() => {
    if (!activeSessionId || activeSession || !sessionError) return
    if (!isSessionNotFoundError(sessionError)) return
    failedSessionIdsRef.current.add(activeSessionId)
    clearLastActiveSessionId(agentId)
    dispatch(setActiveSessionIdAction({ agentId, sessionId: null }))
  }, [activeSessionId, activeSession, sessionError, agentId, dispatch])

  // 2026-12-22：工作仓切换 / 成功恢复时清理失败记忆（防永久拉黑同一 sessionId）。
  // 仅在实际从一个已解析仓切到另一个仓时清理（mount / 首次解析不误清刚记录的 404 失败）。
  const prevWorkspaceKeyRef = useRef<string | undefined>(undefined)
  useEffect(() => {
    const prev = prevWorkspaceKeyRef.current
    prevWorkspaceKeyRef.current = workspaceKey
    if (prev !== undefined && prev !== workspaceKey) {
      failedSessionIdsRef.current.clear()
    }
  }, [workspaceKey])
  useEffect(() => {
    if (activeSessionId && activeSession) {
      failedSessionIdsRef.current.delete(activeSessionId)
    }
  }, [activeSessionId, activeSession])

  // Build sessionId → channelType map from channels table
  const [channelTypeMap, setChannelTypeMap] = useState<Record<string, string>>({})
  useEffect(() => {
    client
      .listChannels({ agent_id: agentId })
      .then(({ data }) => {
        const map: Record<string, string> = {}
        for (const ch of data) {
          if (ch.sessionId) {
            map[ch.sessionId] = ch.type
          }
        }
        setChannelTypeMap(map)
      })
      .catch(() => {})
  }, [client, agentId, sessions])

  // 2026-12-10：fork 成功后立即刷新左侧会话列表。
  // fork 走 U0 桥端点，不经 createSession 的 SWR 乐观插入，也不保证触发
  // onSessionsListChanged；故监听 useMessageOperations 派发的 fork 成功事件主动 reload。
  // 事件无 agentId 字段（bridge 层不区分本列表实例），一律刷新即可。
  useEffect(() => {
    return subscribeEurekaForkSessionCreated(() => {
      void reload()
    })
  }, [reload])

  // Use refs to always read the latest values inside the throttled handler,
  // avoiding stale closures caused by recreating the throttle on each render.
  const hasMoreRef = useRef(effectiveHasMore)
  const isLoadingMoreRef = useRef(isLoadingMore)
  const loadMoreRef = useRef(loadMore)
  hasMoreRef.current = effectiveHasMore
  isLoadingMoreRef.current = isLoadingMore
  loadMoreRef.current = loadMore

  // Create the throttle once — refs ensure it always sees fresh state.
  // 2026-11-16（变更档 20261116_模块0_会话列表翻页修复）：滚动事件改由 DraggableVirtualList 的
  // onScroll prop 发出（其自管滚动容器 = 真实 .virtual-scroller），不再依赖 mount 时对
  // listRef.scrollElement() 手工 addEventListener（该取值一旦落空/落错元素即永久失效，
  // 表现为「滚到底不请求 offset=20」）。scrollElement 参数由组件回传，缺失时回退 ref 取值。
  const handleScroll = useMemo(
    () =>
      throttle((scrollElement?: HTMLDivElement | null) => {
        const el = scrollElement ?? listRef.current?.scrollElement()
        if (!el) return

        const { scrollTop, scrollHeight, clientHeight } = el
        if (
          scrollHeight - scrollTop - clientHeight < LOAD_MORE_THRESHOLD &&
          hasMoreRef.current &&
          !isLoadingMoreRef.current
        ) {
          loadMoreRef.current()
        }
      }, SCROLL_THROTTLE_DELAY),
    []
  )

  // 卸载时取消节流尾部调用（避免 unmount 后仍触发 loadMore）
  useEffect(() => {
    return () => handleScroll.cancel()
  }, [handleScroll])

  // Auto-load more when the loaded page doesn't overflow the viewport.
  // Without this, scroll-based loadMore can never fire if content fits the container,
  // leaving older sessions unreachable (e.g. 21st session past a page size of 20).
  useEffect(() => {
    if (!effectiveHasMore || isLoadingMore) return
    const raf = requestAnimationFrame(() => {
      const scrollElement = listRef.current?.scrollElement()
      if (!scrollElement) return
      if (scrollElement.clientHeight === 0) return
      if (scrollElement.scrollHeight - scrollElement.clientHeight < LOAD_MORE_THRESHOLD) {
        loadMore()
      }
    })
    return () => cancelAnimationFrame(raf)
  }, [visibleSessions.length, effectiveHasMore, isLoadingMore, loadMore])

  const setActiveSessionId = useCallback(
    (agentId: string, sessionId: string | null) => {
      dispatch(setActiveSessionIdAction({ agentId, sessionId }))
    },
    [dispatch]
  )

  const handleDeleteSession = useCallback(
    async (id: string) => {
      if (visibleSessions.length === 1) {
        window.toast.error(t('agent.session.delete.error.last'))
        return
      }
      const success = await deleteSession(id)
      if (success) {
        const newSessionId = visibleSessions.find((s) => s.id !== id)?.id
        if (newSessionId) {
          dispatch(setActiveSessionIdAction({ agentId, sessionId: newSessionId }))
        } else {
          // may clear messages instead of forbidden deletion
        }
      }
    },
    [agentId, deleteSession, dispatch, visibleSessions, t]
  )

  // F18 A3/E3（2026-10-05）：左栏委派数据源 = 统一视图 useDelegatedSessions——
  // DB 直接子（useChildSessions，sessions 表 parent_session_id 严格等值）∪ block 面
  // 委派（当前主会话 topic 的 SUBAGENT 块），childSessionId 去重（缺失回退 ref: 键）。
  // 修前仅 DB 直接子 ⇒ 深层（孙辈）/旁系委派在左栏结构性缺失（消息流/状态条可见——三源不一致，
  // 人类 2026-10-04 症状「并行 subagent 消失（状态条却可点进）」）。
  const { delegatedSessions } = useDelegatedSessions(agentId)
  // F21 R14 E / 案6①（2026-10-11）：运行中集合（状态机投影；无记录 fail-closed=false）。
  // 修前左栏条目零运行标识（DOM 实证 10 条全静态）——此处为「最大缺口」的接线点。
  // F20 批3 D-4（2026-10-12）：传 actor = 当前根会话——hook 写面对 DB-only 非终态行
  // 发起权威反查（getGovernanceChildStatus），孙辈 spawn 窗内委派区即显示运行。
  const runningKeys = useRunningDelegatedSessions(delegatedSessions, activeSessionId)

  // f14 SB6 / E46：委派区（左栏）数据面统一——task 与治理两路径同一数据源，统一经：
  //  ① SB3 呈现数据源递归（buildLayeredDelegation）派生 depth（运行树分层）；
  //  ② SB4 role 分节（sectionDelegations）按 role 分组；
  //  ③ 注册表取色（subagentVisual.accentForRole）分色；
  // 归属键缺失（parent_session_id 空）显式标记（fail-loud 语义，**不静默丢**）。
  // F18 A3/E3：输入从 ChildSessionEntity[] 换 DelegatedSessionEntry[]（统一视图条目）——
  // block-only 条目无 DB 行：role 经 roleOfSubagent（与消息流/状态条同源）、展示名经 hook
  // displayName 兜底（不伪造 DB 数据）、depth 树以其 block.parentSessionId 入边（孙辈 ⇒ depth 2）；
  // 未归属（childSessionId 缺失）不进 depth 树（buildLayeredDelegation 显式跳过 ⇒ fallback 1）。
  // F18 A5/E4（2026-10-05）：分节经 collapseDelegationSections（A4）——全库总数 > delegationWindowLimit
  // （默认 6）时各节折叠为「前 N 条 visible + 其余 omitted（显式可取回，不静默丢）」；≤ 阈值不折叠
  // （visible=全量 ⇒ 渲染行为与修前平铺逐锚点一致，回归零变化）。
  const windowLimit = delegationWindowLimit ?? DEFAULT_DELEGATION_WINDOW_LIMIT
  const [expandedFoldKeys, setExpandedFoldKeys] = useState<ReadonlySet<string>>(() => new Set())
  // F19 R4b（2026-10-06）：树逐层展开状态（默认空 = 孙辈（depth≥2）默认折叠，防臃肿基准 =
  // 默认视口只见 depth-1，与现状视觉一致）。键 = 条目 key（childSessionId）。
  const [expandedTreeKeys, setExpandedTreeKeys] = useState<ReadonlySet<string>>(() => new Set())
  const toggleTreeKey = useCallback((key: string) => {
    setExpandedTreeKeys((prev) => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }, [])
  const delegationSections = useMemo(() => {
    if (delegatedSessions.length === 0) {
      return [] as Array<{
        role: string
        visibleItems: Array<{
          entry: DelegatedSessionEntry
          depth: number
          unattributed: boolean
          parentKey: string | null
          hasChildren: boolean
          role: string
        }>
        omittedItems: Array<{
          entry: DelegatedSessionEntry
          depth: number
          unattributed: boolean
          parentKey: string | null
          hasChildren: boolean
          role: string
        }>
        omittedCount: number
        totalCount: number
      }>
    }
    const parentOf = (entry: DelegatedSessionEntry): string | null =>
      entry.child ? (entry.child.parent_session_id ?? null) : (entry.block?.parentSessionId ?? null)
    const roleOf = (entry: DelegatedSessionEntry): string =>
      entry.child
        ? resolveIdentity({
            name: entry.child.name,
            governance_type: entry.child.governance_type,
            source: entry.child.source
          }).role
        : roleOfSubagent(entry.block?.subagent)
    const likes: DelegationBlockLike[] = delegatedSessions.map((entry) => ({
      id: entry.key,
      childSessionId: entry.childSessionId,
      parentSessionId: parentOf(entry),
      ref: entry.child ? entry.child.name : (entry.block?.ref ?? ''),
      status: entry.block?.status ?? '',
      role: roleOf(entry)
    }))
    const { doc } = buildLayeredDelegation(
      delegatedSessions.map((entry) => ({ childSessionId: entry.childSessionId, parentSessionId: parentOf(entry) })),
      activeSessionId ?? undefined
    )
    const depthById = new Map(doc.nodes.map((node) => [node.id, node.depth]))
    const byKey = new Map(delegatedSessions.map((entry) => [entry.key, entry]))
    // F19 R4b：有子条目的父键集（判 chevron 是否渲染——只对有下钻面的行挂展开开关）
    const parentKeys = new Set<string>()
    for (const entry of delegatedSessions) {
      const p = parentOf(entry)
      if (p && p.trim() !== '') parentKeys.add(p)
    }
    const toItem = (like: DelegationBlockLike) => {
      const entry = byKey.get(like.id)
      // 未归属双口径合并（fail-loud 同义）：hook 口径（childSessionId 缺失）|| E46 口径（父归属缺失）
      const parentKey = entry ? parentOf(entry) : null
      return entry
        ? {
            entry,
            depth: depthById.get(like.id) ?? 1,
            unattributed: entry.unattributed || !(parentOf(entry) ?? '').trim(),
            parentKey: parentKey && parentKey.trim() !== '' ? parentKey : null,
            hasChildren: parentKeys.has(entry.key),
            // F21 R10 / W6：条目自源 role（跨节内联时保持自源图标/配色，不再取宿主节 role）
            role: like.role ?? 'unknown'
          }
        : null
    }
    const mapItems = (sectionLikes: DelegationBlockLike[]) =>
      sectionLikes
        .map(toItem)
        .filter(
          (
            x
          ): x is {
            entry: DelegatedSessionEntry
            depth: number
            unattributed: boolean
            parentKey: string | null
            hasChildren: boolean
            role: string
          } => x !== null
        )
    return collapseDelegationSections(likes, { windowLimit }).map((section) => ({
      role: section.key,
      visibleItems: mapItems(section.visibleBlocks),
      omittedItems: mapItems(section.omittedBlocks),
      omittedCount: section.omittedCount,
      totalCount: section.totalCount
    }))
  }, [delegatedSessions, activeSessionId, windowLimit])

  // F19 R4b：树可见性——depth≤1 恒可见；depth≥2 须祖先链逐级展开（parentKey 逐层走查；
  // 轴条目缺失/环 ⇒ fail-open 可见，不静默吞行）。基于全节条目查表（跨 role 节链仍成立）。
  const treeLookup = useMemo(() => {
    const m = new Map<string, { parentKey: string | null; depth: number }>()
    for (const section of delegationSections) {
      for (const item of [...section.visibleItems, ...section.omittedItems]) {
        m.set(item.entry.key, { parentKey: item.parentKey, depth: item.depth })
      }
    }
    return m
  }, [delegationSections])
  const isTreeVisible = useCallback(
    (key: string): boolean => {
      let current = key
      const guard = new Set<string>()
      for (let i = 0; i < 64; i++) {
        const node = treeLookup.get(current)
        if (!node || node.depth <= 1) return true
        if (!node.parentKey) return true
        if (guard.has(current)) return true
        guard.add(current)
        if (!expandedTreeKeys.has(node.parentKey)) return false
        current = node.parentKey
      }
      return true
    },
    [treeLookup, expandedTreeKeys]
  )

  // F21 R10 / W6 #6（2026-10-08）：委派区渲染序 = 树内联 DFS——子条目紧邻其父条目之后渲染
  // （弃「坠底」：BFS 平铺序下深层条目落于列表尾部）。数据面/折叠窗口语义不变，仅重排渲染。
  // 规则：展示父 = 最近可渲染祖先；仅展开条目下钻其可渲染子链（与 isTreeVisible 同源）；
  // 展示节 = 锚条目（沿 parentKey 上溯的最顶条目）所属节（跨 role 子链内联进父节——条目
  // 自身 role 经 data-delegation-role 保持自源）；环/异常残余条目 fail-open 追加（不吞行）。
  const renderPlan = useMemo(() => {
    type PlanItem = (typeof delegationSections)[number]['visibleItems'][number]
    const itemByKey = new Map<string, PlanItem>()
    for (const section of delegationSections) {
      for (const item of [...section.visibleItems, ...section.omittedItems]) {
        itemByKey.set(item.entry.key, item)
      }
    }
    const renderable = new Set<string>()
    for (const section of delegationSections) {
      const expanded = expandedFoldKeys.has(section.role)
      const list = expanded ? [...section.visibleItems, ...section.omittedItems] : section.visibleItems
      for (const item of list) {
        if (isTreeVisible(item.entry.key)) renderable.add(item.entry.key)
      }
    }
    const childrenMap = new Map<string, string[]>()
    const roots: string[] = []
    for (const section of delegationSections) {
      for (const item of [...section.visibleItems, ...section.omittedItems]) {
        const key = item.entry.key
        if (!renderable.has(key)) continue
        let parentKey = item.parentKey
        let displayParent: string | null = null
        const guard = new Set<string>()
        while (parentKey && !guard.has(parentKey)) {
          guard.add(parentKey)
          if (renderable.has(parentKey)) {
            displayParent = parentKey
            break
          }
          const parentItem = itemByKey.get(parentKey)
          if (!parentItem) break
          parentKey = parentItem.parentKey
        }
        if (displayParent) {
          const arr = childrenMap.get(displayParent) ?? []
          arr.push(key)
          childrenMap.set(displayParent, arr)
        } else {
          roots.push(key)
        }
      }
    }
    const seq: string[] = []
    const visited = new Set<string>()
    const walk = (key: string): void => {
      if (visited.has(key)) return
      visited.add(key)
      seq.push(key)
      if (!expandedTreeKeys.has(key)) return
      for (const child of childrenMap.get(key) ?? []) walk(child)
    }
    for (const rootKey of roots) walk(rootKey)
    for (const key of renderable) {
      if (!visited.has(key)) seq.push(key)
    }
    const sectionOfKey = new Map<string, string>()
    for (const section of delegationSections) {
      for (const item of [...section.visibleItems, ...section.omittedItems]) {
        sectionOfKey.set(item.entry.key, section.role)
      }
    }
    const anchorOf = (key: string): string => {
      let current = key
      let node = itemByKey.get(current)
      const guard = new Set<string>([key])
      while (node?.parentKey) {
        const parent = itemByKey.get(node.parentKey)
        if (!parent || guard.has(parent.entry.key)) break
        guard.add(parent.entry.key)
        current = parent.entry.key
        node = parent
      }
      return current
    }
    const bySection = new Map<string, string[]>()
    for (const key of seq) {
      const anchor = anchorOf(key)
      const sectionRole = sectionOfKey.get(anchor) ?? ''
      const arr = bySection.get(sectionRole) ?? []
      arr.push(key)
      bySection.set(sectionRole, arr)
    }
    return { itemByKey, bySection }
  }, [delegationSections, expandedFoldKeys, expandedTreeKeys, isTreeVisible])

  // 委派条目点击与 SubagentBlock「在委派区查看」按钮统一走 NAVIGATE_SUBAGENT 事件，
  // 由 AgentChat 统一消费：定位条目 → 展开侧栏 → 进入子会话只读视图。
  // F18 A3/E3：entry 适配——childSessionId 缺失（未归属）不 emit（无可导航目标，不冒充可点击）；
  // ref 取 DB 行 name / block ref / displayName 兜底（与既有 F5 断言语义一致）。
  // F21 R10 / W6 #7（2026-10-08）：构造完整祖先链（根 → … → 目标）随 payload 携带（navChain）——
  // 消费侧（AgentChat）据此重定位 navPath：子视图内点击旁系/跨子树/深层条目均可跳转
  // （原 tryPushNavPath 仅允许逐层下钻 ⇒ 其余 fail-soft 静默拒绝，即人类「点了不跳」）。
  // 任一环节断链/未归属/成环 ⇒ 返回 null（payload 保持旧形态，消费侧回落旧通路）。
  const buildNavChain = useCallback(
    (targetKey: string): string[] | null => {
      const idByKey = new Map(delegatedSessions.map((entry) => [entry.key, entry.childSessionId]))
      const chainKeys: string[] = []
      let currentKey: string | null = targetKey
      const guard = new Set<string>()
      for (let i = 0; i < 64 && currentKey; i++) {
        if (guard.has(currentKey)) return null
        guard.add(currentKey)
        const node = treeLookup.get(currentKey)
        if (!node) return null
        chainKeys.unshift(currentKey)
        const parentKey = node.parentKey
        if (!parentKey) return null
        if (parentKey === activeSessionId) {
          const chain: string[] = [activeSessionId]
          for (const key of chainKeys) {
            const childSessionId = idByKey.get(key)
            if (!childSessionId) return null
            chain.push(childSessionId)
          }
          return chain
        }
        if (!treeLookup.has(parentKey)) return null
        currentKey = parentKey
      }
      return null
    },
    [delegatedSessions, treeLookup, activeSessionId]
  )
  const handleOpenDelegated = useCallback(
    (entry: DelegatedSessionEntry) => {
      if (!entry.childSessionId) return
      const navChain = buildNavChain(entry.key)
      void EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
        childSessionId: entry.childSessionId,
        ref: entry.child ? entry.child.name : (entry.block?.ref ?? entry.displayName),
        ...(navChain ? { navChain } : {})
      })
    },
    [buildNavChain]
  )

  useEffect(() => {
    // WP-A：存在持久化的「上次活动会话」时，等初始化器恢复它，不用当前（可能回跳旧仓的）
    // 列表首项抢占 active（避免重启被侧栏自动选择拉回 D:\eureka_agent）。
    // 2026-12-17 N1：错误态（sessionError）不得自动重选 sessions[0]（避免 SWR 同 key 错误缓存
    // 形成「清理 → 重选 → 再失败」循环）；恢复挂起态（gating.pending）也不抢占。
    // 2026-12-22：排除刚 404 的失败 id 与 archived 行，防止 404→清空→重选循环。
    if (
      !isLoading &&
      !sessionError &&
      !gating.pending &&
      visibleSessions.length > 0 &&
      !activeSessionId &&
      !getLastActiveSessionId(agentId)
    ) {
      const candidate = visibleSessions.find(
        (session) => session.content_state !== 'archived' && !failedSessionIdsRef.current.has(session.id)
      )
      if (candidate) setActiveSessionId(agentId, candidate.id)
    }
  }, [
    isLoading,
    sessionError,
    gating.pending,
    visibleSessions,
    activeSessionId,
    agentId,
    setActiveSessionId
  ])

  useEffect(() => {
    if (activeSessionId) {
      dispatch(
        newMessagesActions.setTopicFulfilled({
          topicId: buildAgentSessionTopicId(activeSessionId),
          fulfilled: false
        })
      )
    }
  }, [activeSessionId, dispatch])

  // 2026-12-17 二次修复 + 复核：runIntent 进入运行态时把当前活动会话顶到最前并持久化（走同一
  // reorderSessions → 当前 workspaceKey 目录）。**边沿触发**：以 activeSessionId + runIntent
  // 起始时刻为 key，同一 run 只 promote 一次——运行中拖动不再被覆盖，PUT 失败回滚重拉也不会
  // 循环重试；新 run（startedAt 变化）或 active 切换且 running 时才允许再次 promote。
  // 列表未加载时不触发（不置 ref），就绪后补一次；active 不在已加载页时由 promoteSessionToTop
  // 以 [sessionId, ...已加载 ids] 持久化并重拉（gating.listReady 已确认 active 属于当前 workspace）。
  useEffect(() => {
    if (!activeSessionId || !gating.listReady || !runIntentActive || runIntentStart == null) return
    if (sessions.length === 0) return
    const runKey = `${activeSessionId}:${runIntentStart}`
    if (promotedRunRef.current === runKey) return
    promotedRunRef.current = runKey
    void promoteSessionToTop(activeSessionId, { allowMissing: true }).catch(() => undefined)
  }, [activeSessionId, gating.listReady, runIntentActive, runIntentStart, sessions.length, promoteSessionToTop])

  if (isLoading) {
    return (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="flex h-full items-center justify-center">
        <Spin />
      </motion.div>
    )
  }

  if (error) {
    return (
      <Alert
        type="error"
        message={t('agent.session.get.error.failed')}
        description={formatErrorMessage(error)}
        showIcon
        style={{ margin: 10 }}
        action={
          <Button size="small" onClick={() => void reload()} disabled={isValidating}>
            {t('common.retry')}
          </Button>
        }
      />
    )
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex min-h-0 flex-1 flex-col">
        <DraggableVirtualList
          ref={listRef}
          className="sessions-tab flex min-h-0 flex-1 flex-col"
          itemStyle={{ marginBottom: 8 }}
          list={visibleSessions}
          estimateSize={() => 9 * 4}
          scrollerStyle={{ overflowX: 'hidden', padding: '12px 10px' }}
          onUpdate={reorderSessions}
          onScroll={handleScroll}
          itemKey={(index) => visibleSessions[index]?.id ?? index}
          header={
            <div className="-mt-0.5 mb-1.5">
              <AddButton onClick={createDefaultSession} disabled={creatingSession}>
                {t('agent.session.add.title')}
              </AddButton>
            </div>
          }
          footer={
            // 2026-11-16（变更档 20261116_模块0_会话列表翻页修复）：显式翻页入口——
            // 渲染在滚动容器内（虚拟列表之后），随内容滚到底可见、真实可点；
            // 不再只靠「用户猜要滚到底」触发分页（滚动通道见 onScroll prop）。
            <SessionsListFooter data-testid="sessions-load-more-footer">
              {effectiveHasMore ? (
                <Button
                  size="small"
                  type="text"
                  data-testid="sessions-load-more"
                  aria-busy={isLoadingMore}
                  disabled={isLoadingMore}
                  loading={isLoadingMore}
                  onClick={() => loadMore()}>
                  {isLoadingMore ? '加载中…' : `加载更多（已显示 ${visibleSessions.length} / 共 ${effectiveTotal}）`}
                </Button>
              ) : (
                <span data-testid="sessions-load-more-exhausted">已全部加载</span>
              )}
            </SessionsListFooter>
          }>
          {(session) => (
            <SessionItem
              key={session.id}
              session={session}
              agentId={agentId}
              channelType={channelTypeMap[session.id]}
              onDelete={() => handleDeleteSession(session.id)}
              onPress={() => {
                // 2026-11-16 内容面：archived 行（历史 DB 丢失 / 无 kernel id，仅存摘要）不可打开——
                // 点击若走 setActiveSessionId 会触发 getSession，落入静默 404（dev-58 实证 1397 行）。
                // 改为显式提示，不切换 active session（右栏保持原会话，不留空白态）。
                if (session.content_state === 'archived') {
                  window.toast.info('该历史会话仅保留摘要，原始内容/内核映射已丢失')
                  return
                }
                setActiveSessionId(agentId, session.id)
                onSelectItem?.()
              }}
            />
          )}
        </DraggableVirtualList>
        {isLoadingMore && (
          <div className="flex justify-center py-2">
            <Spin size="small" />
          </div>
        )}
      </div>
      {/* F5 委派收纳区。E19 修复②-3（T9-J.3，2026-09-29）：标题常驻 + 空态/条目
          解耦——原 `childSessions.length > 0 &&` 同生共死使零子行会话激活时整组
          消失（J.1 probe7 证 B DOM 直证，「白栏」感知来源之一）。空态文案 = 主线程
          裁决②内联兜底（不修改 locales 文件）；loading 态不做（useChildSessions
          无加载中信号，不扩 hook 契约）。
          F20 批3 D-6（2026-10-12）：data-delegation-area-running = 当前判定运行中的
          委派数（状态机投影计数，MDLT 机判锚——0 亦常驻在场，枚举稳定）。 */}
      <DelegatedSection data-testid="delegated-section" data-delegation-area-running={runningKeys.size}>
        <SectionTitle>{t('agent.session.delegated.title')}</SectionTitle>
        <DelegatedList>
          {delegationSections.length > 0 ? (
            // f14 SB6 / E46：按 role 分节（SB4 sectionDelegations）+ 分层 depth（SB3 buildLayeredDelegation）
            // F18 A5/E4：分节经 collapseDelegationSections 折叠收纳——超阈值节渲染前 N 可见条目 +
            // 「还有 X 条已收纳」提示行（点击展开该节全部，omitted 显式不静默）；≤ 阈值零变化。
            delegationSections.map((section) => {
              const SectionIcon = iconForRole(section.role)
              const sectionAccent = accentForRole(section.role)
              const expanded = expandedFoldKeys.has(section.role)
              // F21 R10 / W6 #6：渲染序经 renderPlan（树内联 DFS）——子条目紧邻父条目之后；
              // 展示节 = 锚条目所属节（跨 role 子链内联进父节；空节壳无条目且无折叠提示时省略）。
              const sectionKeys = renderPlan.bySection.get(section.role) ?? []
              const showFoldToggle = section.omittedCount > 0 && !expanded
              if (sectionKeys.length === 0 && !showFoldToggle) return null
              return (
                <DelegatedRoleSection key={section.role} data-delegation-section={section.role}>
                  {delegationSections.length > 1 && (
                    <DelegatedRoleHeader data-delegation-section-header={section.role}>
                      <SectionIcon size={11} strokeWidth={2} color={sectionAccent} />
                      <span>{section.role}</span>
                    </DelegatedRoleHeader>
                  )}
                  {sectionKeys.map((key) => {
                    const item = renderPlan.itemByKey.get(key)
                    if (!item) return null
                    return (
                      <DelegatedSessionItem
                        key={key}
                        entry={item.entry}
                        role={item.role}
                        depth={item.depth}
                        unattributed={item.unattributed}
                        hasChildren={item.hasChildren}
                        expanded={expandedTreeKeys.has(key)}
                        running={runningKeys.has(item.entry.key)}
                        onToggleExpand={toggleTreeKey}
                        onOpen={handleOpenDelegated}
                      />
                    )
                  })}
                  {showFoldToggle && (
                    <DelegatedFoldToggle
                      data-delegation-fold-key={section.role}
                      data-delegation-omitted={section.omittedCount}
                      data-testid="delegated-fold-toggle"
                      onClick={() =>
                        setExpandedFoldKeys((prev) => {
                          const next = new Set(prev)
                          next.add(section.role)
                          return next
                        })
                      }>
                      {t('agent.session.delegated.omittedHint', { count: section.omittedCount })}
                      <DelegatedFoldToggleAction>
                        {t('agent.session.delegated.expandAll')}
                      </DelegatedFoldToggleAction>
                    </DelegatedFoldToggle>
                  )}
                </DelegatedRoleSection>
              )
            })
          ) : (
            <DelegatedEmpty data-testid="delegated-empty">暂无委派</DelegatedEmpty>
          )}
        </DelegatedList>
      </DelegatedSection>
    </div>
  )
}

/** 2026-11-16（变更档 20261116_模块0_会话列表翻页修复）：会话列表翻页 footer。
 *  渲染位置 = DraggableVirtualList 的滚动容器内、虚拟列表之后（随内容滚到底可见）；
 *  承担「滚动自动加载」之外的第二条显式通道——按钮真实可点，不让用户猜要滚。 */
const SessionsListFooter = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 10px 12px;
  font-size: 12px;
  color: var(--color-text-3);
`

// ============ S2-b 委派收纳区（Delegated Section） ============
// 视觉约定与 SubagentBlock（Task 3）保持一致：governance → 琥珀金盾牌。
// E53（f14 SB1）：治理族判定改**查注册表**（governance_type → role → 族），
// 废除原 name 三族集合判类 `new Set(['GN-004','Geass','Homura'])`——name 仅作 displayName，
// 绝不参与 role 判定。取色由注册表 visualMark 派生（禁止就地硬编码 role 视觉）。
// 2026-11-16（本档 §七）：族徽标/机判 slug 仅由 label 映射（label 源 = 显式 governance_type）。

const GOVERNANCE_FAMILY_SLUGS: Record<GovernanceFamilyLabel, string> = {
  Geass: 'geass',
  Homura: 'homura',
  'GN-004': 'gn004'
}

const DelegatedSessionItem = memo(
  ({
    entry,
    role,
    depth,
    unattributed,
    hasChildren,
    expanded,
    running,
    onToggleExpand,
    onOpen
  }: {
    /** F18 A3/E3：统一视图条目（DB 行优先；block-only 用 block 载荷兜底，不伪造 DB 数据） */
    entry: DelegatedSessionEntry
    /** f14 SB6 / E46：role（经注册表派生/分节键）——图标与配色一律由它查表。 */
    role: string
    /** f14 SB6 / E46：depth（SB3 呈现数据源递归派生）——运行树分层缩进。 */
    depth: number
    /** f14 SB6 / E46 + F18 A3：归属键缺失——显式标记（fail-loud，不静默丢；双口径合并见上）。 */
    unattributed: boolean
    /** F19 R4b：有子条目（渲染逐层展开 chevron；无下钻面不挂）。 */
    hasChildren: boolean
    /** F19 R4b：本条目子链当前是否展开（data-delegation-expanded 可查）。 */
    expanded: boolean
    /** F21 R14 E / 案6①：运行中（状态机投影；机判锚 data-subagent-running 随呼吸点落此条目内）。 */
    running: boolean
    onToggleExpand: (key: string) => void
    onOpen: (entry: DelegatedSessionEntry) => void
  }) => {
    const { t } = useTranslation()
    // E45/E46：视觉标记/配色由 role 查表（禁止就地硬编码 role 视觉）。
    const isGovernance = isGovernanceVisual(role)
    const accent = accentForRole(role)
    const RoleIcon = iconForRole(role)
    // 展示名：DB 行保留原兜底链（name → governance_type → 注册表 displayName）；
    // block-only 用 hook displayName（subagent.name → ref → '未知子会话'，不冒充 DB 名）。
    const identity = entry.child
      ? resolveIdentity({ name: entry.child.name, governance_type: entry.child.governance_type, source: entry.child.source })
      : null
    const name = entry.child
      ? entry.child.name || entry.child.governance_type || identity?.meta.displayName || entry.displayName
      : entry.displayName
    // 2026-11-16（本档 §七）：族标签唯一判据 = 显式 governance_type（缺省/未知 → null，不推断）。
    const familyLabel = governanceFamilyLabelOf(entry.child?.governance_type)
    const familySlug = familyLabel ? GOVERNANCE_FAMILY_SLUGS[familyLabel] : undefined

    return (
      <DelegatedListItem
        onClick={() => onOpen(entry)}
        title={familyLabel ? `${familyLabel} · ${name}` : isGovernance ? name : `task · ${name}`}
        data-delegation-role={role}
        data-delegation-depth={depth}
        data-delegation-family={familySlug}
        data-delegation-key={entry.key}>
        <DelegatedRoleIndent $depth={depth} aria-hidden="true" />
        <DelegatedIconWrap>
          <RoleIcon size={14} strokeWidth={2} color={accent} />
        </DelegatedIconWrap>
        <DelegatedTextWrap>
          <DelegatedNameRow>
            {familyLabel && (
              <DelegatedFamilyBadge data-delegation-family-badge={familySlug}>{familyLabel}</DelegatedFamilyBadge>
            )}
            <DelegatedName>{name}</DelegatedName>
          </DelegatedNameRow>
        </DelegatedTextWrap>
        {/* F21 R14 E / 案6①（2026-10-11）：运行中呼吸点（名后、窄语境只点不字）。
            判定唯一源 = 状态机投影（running prop 已在调用侧派生；此组件不做判定）。 */}
        {running && (
          <DelegatedRunningDot>
            <RunningPulse />
          </DelegatedRunningDot>
        )}
        {unattributed && (
          <DelegatedUnattributed
            data-testid="delegated-unattributed"
            title={t('message.subagent.unattributed')}>
            {t('message.subagent.unattributed')}
          </DelegatedUnattributed>
        )}
        {hasChildren && (
          <DelegatedExpandToggle
            role="button"
            data-delegation-expand={entry.key}
            data-delegation-expanded={expanded ? 'true' : 'false'}
            aria-expanded={expanded}
            title={expanded ? t('agent.session.delegated.collapseChildren', '收起子委派') : t('agent.session.delegated.expandChildren', '展开子委派')}
            onClick={(e) => {
              // F19 R4b：展开开关不夺行导航（stopPropagation）
              e.stopPropagation()
              onToggleExpand(entry.key)
            }}>
            {expanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          </DelegatedExpandToggle>
        )}
      </DelegatedListItem>
    )
  }
)

/** f14 SB6 / E46：按 role 分节的容器（data-delegation-section = role 键）。 */
const DelegatedRoleSection = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
`

/** F18 A5 / E4（J4b）：折叠收纳提示行——「还有 X 条已收纳 · 展开全部」（omitted 显式不静默）。 */
const DelegatedFoldToggle = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 26px;
  padding: 3px 8px;
  margin: 0 8px;
  font-size: 11px;
  color: var(--color-text-3);
  background: transparent;
  border: 0.5px dashed var(--color-border);
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;

  &:hover {
    color: var(--color-text-2);
    background-color: var(--color-list-item-hover);
  }
`

/** F18 A5 / E4：提示行内的「展开全部」动作强调。 */
const DelegatedFoldToggleAction = styled.span`
  font-weight: 500;
  color: var(--color-text-2);
`

/** f14 SB6 / E46：分节标题（图标 + role 名；单节时不渲染）。 */
const DelegatedRoleHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px 2px;
  font-size: 11px;
  font-weight: 500;
  color: var(--color-text-3);
`

/** f14 SB6 / E46：depth 缩进（运行树分层；depth 越大越缩进）。 */
const DelegatedRoleIndent = styled.div<{ $depth: number }>`
  flex-shrink: 0;
  width: ${(p) => `${Math.max(0, Math.min(p.$depth, 6)) * 8}px`};
`

/** f14 SB6 / E46：归属键缺失显式标记（fail-loud 语义——不静默丢）。 */
const DelegatedUnattributed = styled.span`
  flex-shrink: 0;
  padding: 1px 6px;
  font-size: 11px;
  line-height: 15px;
  color: var(--color-text-3);
  background: transparent;
  border: 0.5px dashed var(--color-border);
  border-radius: 6px;
  white-space: nowrap;
`

/** F19 R4b：逐层展开开关（有子条目才渲染；点击不夺行导航——stopPropagation）。 */
const DelegatedExpandToggle = styled.span`
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  color: var(--color-text-3);
  border-radius: 4px;
  cursor: pointer;

  &:hover {
    color: var(--color-text-1);
    background-color: var(--color-list-item-hover);
  }
`

const DelegatedSection = styled.div`
  display: flex;
  flex-direction: column;
  /* F18 A2/E1（2026-10-05，变更档 20261005_模块0_F18A2委派区吞行修复）：flex-shrink 0→1 + min-height:0。
     原 0 在「分节自然高 > 根容器高」区间（短侧栏/多分节含标题）使分节溢出根列、被祖先
     overflow-hidden 裁剪——DelegatedList 自身滚动无法把末行带进未裁剪区（实证 RED：
     壳200 N=8 置底后末条 bottom 301 > 壳底 202）。改 1 后正常几何取自然高（flex-basis auto，
     与 0 视觉零差异），紧张几何分节收缩、配合 DelegatedList min-height:0 保持内部滚动，
     末行恒可滚动到达（实证 GREEN）。 */
  flex-shrink: 1;
  min-height: 0;
  border-top: 0.5px solid var(--color-border);
  background: var(--color-background);
`

const SectionTitle = styled.div`
  flex-shrink: 0;
  padding: 8px 12px 4px;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-3);
  letter-spacing: 0.02em;
`

const DelegatedList = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-height: 30vh;
  /* F18 A2/E1：flex 子项 min-height 默认 auto 不可缩至内容高以下——分节收缩时列表必须
     可缩（配合 overflow-y:auto 内部滚动），否则分节收缩失效、末行仍被祖先裁剪 */
  min-height: 0;
  overflow-y: auto;
  padding: 2px 8px 8px;
`

/** E19 修复②-3：委派区空态（零子行时替代「整组消失」的显式呈现） */
const DelegatedEmpty = styled.div`
  padding: 4px 8px 8px;
  font-size: 12px;
  color: var(--color-text-3);
`

const DelegatedListItem = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 34px;
  padding: 5px 8px;
  border-radius: var(--list-item-border-radius);
  cursor: pointer;

  &:hover {
    background-color: var(--color-list-item-hover);
  }
`

const DelegatedIconWrap = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  flex-shrink: 0;
`

const DelegatedTextWrap = styled.div`
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
`

/** 2026-11-16（本档 §七）：名称行——族徽标 + 名称（名称仍可省略号截断）。 */
const DelegatedNameRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
`

/** 2026-11-16（本档 §七）：治理族徽标（只由显式 governance_type 命中时渲染；无 emoji）。 */
const DelegatedFamilyBadge = styled.span`
  flex-shrink: 0;
  max-width: 64px;
  padding: 0 4px;
  font-size: 10px;
  line-height: 14px;
  color: var(--color-text-3);
  border: 0.5px solid var(--color-border);
  border-radius: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const DelegatedName = styled.div`
  flex: 1;
  min-width: 0;
  font-size: 13px;
  font-weight: 500;
  line-height: 16px;
  color: var(--color-text-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

/** F21 R14 E / 案6①：条目运行点（名后窄槽；占位不夺行宽） */
const DelegatedRunningDot = styled.span`
  display: inline-flex;
  align-items: center;
  margin-left: 6px;
  flex-shrink: 0;
`

export default memo(Sessions)
