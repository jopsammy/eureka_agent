/**
 * 宿主依赖注入面（S4.5 T14.5 模块8 解耦裁决——props/context 注入式解耦）。
 *
 * 背景：idepanel 组件原直接 import cherry 内部模块（@renderer/hooks、
 * @renderer/context/ThemeProvider、@renderer/store、u6 foldAwaitingEntries、
 * @logger）。这些依赖携带宿主 React 上下文/Redux store 单例，**不可**随
 * 模块8 打包（双实例事故面），故裁定为「cherry 侧经挂点注入」：
 * cherry 薄挂点（src/renderer/src/pages/agents/idePanelHost.ts）在 Dock
 * 首次渲染前调用 initIdePanelHost 注入实现；模块8 组件经 getIdePanelHostDeps
 * 读取。未注入即渲染属挂点装配错误——fail-fast 显式抛错，不静默降级。
 */

import type { ComponentType } from 'react'

/** U6 信号最小结构面（模块8 侧只读 payload/session_id；权威类型 U6Signal 留 cherry）。 */
export interface U6SignalLike {
  session_id: string
  payload: Record<string, unknown>
}

/** IdeStatusBar 消费的 u6Signal 三桶（bySignalId / governanceStatus / awaitingHuman）。 */
export interface U6SignalBuckets {
  bySignalId: Record<string, U6SignalLike>
  governanceStatus: string[]
  awaitingHuman: string[]
}

/** awaiting_human 折叠条目（cherry U6SignalPresenter.foldAwaitingEntries 的返回形）。 */
export interface AwaitingEntry {
  submissionId: string
  sessionId: string
  reason: string
}

export interface IdePanelHostLogger {
  warn(message: string, meta?: unknown): void
}

/**
 * F21-E1：markdown 预览渲染组件注入契约（cherry 薄封装 MarkdownPreview({content})）。
 * 可选注入——未注入（旧挂点/旧 dist）时编辑器保持 Monaco 源码态（向后兼容）。
 * F21 R15A（2026-10-11）：`filePath` 可选新增——预览侧据此区分「换文件（回落新文件
 * 原文中间态）」与「同文件流式刷新（保旧解析快照）」；旧注入组件忽略该 prop 亦兼容。
 */
export type IdePanelMarkdownPreviewComponent = ComponentType<{ content: string; filePath?: string }>

/**
 * F21 R10 W3（2026-10-08）：子会话链 hook 注入契约（cherry `useChildSessions` 透传）——
 * 终端归属分区「本会话链」判定数据源（sessions.parent_session_id 全子树 BFS，
 * 含 agent_session_id/name/source）。可选注入——未注入时降级为无归属信息（scope=null），
 * 终端区保持 B1 平铺行为（向后兼容）。
 */
export type IdePanelUseChildSessions = (
  agentId: string | null,
  parentSessionId: string | null
) => {
  childSessions: Array<{
    id: string
    name: string
    agent_session_id?: string | null
    parent_session_id?: string | null
    source?: string | null
  }>
}

/** 未注入时的稳定空实现（hooks 规则：调用方必须以恒同引用调用——不得就地新建函数）。 */
export const emptyUseChildSessions: IdePanelUseChildSessions = () => ({ childSessions: [] })

export interface IdePanelHostDeps {
  /** cherry useSession（面板 roots 初始化读 session.accessible_paths；W3 归因读 agent_session_id/name）。 */
  useSession: (
    agentId: string,
    sessionId: string
  ) => {
    session:
      | { accessible_paths?: unknown; agent_session_id?: unknown; name?: unknown }
      | null
      | undefined
  }
  /** cherry useTheme（Monaco 主题跟随宿主明暗）。 */
  useTheme: () => { theme: string }
  /** cherry 侧以 useAppSelector 实现的 u6Signal 三桶订阅 hook。 */
  useU6SignalBuckets: () => U6SignalBuckets
  /** O-3 单一折叠源——cherry U6SignalPresenter.foldAwaitingEntries 透传。 */
  foldAwaitingEntries: (awaitingHuman: string[], bySignalId: Record<string, U6SignalLike>) => AwaitingEntry[]
  /** 日志（缺省 console.warn 兜底）。 */
  logger?: IdePanelHostLogger
  /** F21-E1：markdown 预览薄封装组件（可选——cherry idePanelHost 挂点注入）。 */
  MarkdownPreview?: IdePanelMarkdownPreviewComponent
  /** F21 R10 W3：子会话链 hook（可选——cherry idePanelHost 挂点注入；缺省降级平铺）。 */
  useChildSessions?: IdePanelUseChildSessions
}

let hostDeps: IdePanelHostDeps | null = null

/** cherry 薄挂点调用（幂等——重复调用以后者覆盖，测试隔离用）。 */
export function initIdePanelHost(deps: IdePanelHostDeps): void {
  hostDeps = deps
}

export function getIdePanelHostDeps(): IdePanelHostDeps {
  if (!hostDeps) {
    throw new Error('[ide-panel] 宿主依赖未注入——cherry 侧挂点须先调用 initIdePanelHost')
  }
  return hostDeps
}

export function getHostLogger(): IdePanelHostLogger {
  return hostDeps?.logger ?? { warn: (message, meta) => console.warn(message, meta) }
}

/**
 * F21-E1：markdown 预览组件安全读取（组件面消费专用）——未注入/未初始化返 null，
 * 不抛错（区别于 getIdePanelHostDeps 的 fail-fast：预览为增强面，缺省降级为
 * Monaco 源码态而非阻断渲染）。
 */
export function getIdePanelMarkdownPreview(): IdePanelMarkdownPreviewComponent | null {
  return hostDeps?.MarkdownPreview ?? null
}

/** 测试隔离（生产不调用）。 */
export function resetIdePanelHostForTest(): void {
  hostDeps = null
}
