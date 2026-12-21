/**
 * IDE 面板 cherry 侧薄挂点（S4.5 T14.5 · 模块8_IDE协同面 资产收敛）。
 *
 * 变更文档：.trae/documents/20260903_模块8_IDE协同面资产收敛.md。
 *
 * 职责（仅此两处，不承担面板逻辑）：
 * 1. 宿主依赖注入——携带 cherry 单例上下文（React/Redux/i18n/主题）的依赖
 *    不可随模块8 打包（React 双实例事故前科），由本挂点在装配期注入；
 * 2. Dock 出口——AgentChat 经本文件取得 IdePanelDock（vite alias '@ide-panel'
 *    指向模块8 dist，见 electron.vite.config.ts renderer.resolve.alias）。
 */
import { initIdePanelHost, IdePanelDock, idePanelStore, type ChatRefJump, type IdePanelHostDeps } from '@ide-panel'
import type { U6Signal } from '@shared/agents/types'

import { useTheme } from '@renderer/context/ThemeProvider'
import { useChildSessions } from '@renderer/hooks/agents/useChildSessions'
import { useSession } from '@renderer/hooks/agents/useSession'
import MarkdownPreview from '@renderer/pages/agents/components/idepanel/MarkdownPreview'
import { foldAwaitingEntries } from '@renderer/pages/agents/components/u6/U6SignalPresenter'
import { useAppSelector } from '@renderer/store'
import { loggerService } from '@logger'

const logger = loggerService.withContext('IdePanelHost')
const idePanelLogger = loggerService.withContext('IdePanel')

let initialized = false

/** 依赖注入（幂等——模块顶层调用一次；重复调用跳过）。 */
export function ensureIdePanelHost(): void {
  if (initialized) return
  initialized = true
  const hostLogger = {
    warn: (message: string, meta?: unknown) => {
      if (meta === undefined) idePanelLogger.warn(message)
      else idePanelLogger.warn(message, meta as Error | object)
    }
  }
  const deps: IdePanelHostDeps = {
    useSession,
    useTheme,
    // F21 R10 W3（2026-10-08）：终端归属分区「本会话链」数据源——委派区同款全子树 BFS hook
    // （sessions.parent_session_id 链；含 agent_session_id/name/source）。
    useChildSessions,
    useU6SignalBuckets: () => ({
      bySignalId: useAppSelector((state) => state.u6Signal.bySignalId),
      governanceStatus: useAppSelector((state) => state.u6Signal.governanceStatus),
      awaitingHuman: useAppSelector((state) => state.u6Signal.awaitingHuman)
    }),
    // U6Signal 权威类型留 cherry（V7 锁死范畴）；模块8 侧为最小结构面，此处单点收窄
    foldAwaitingEntries: (awaitingHuman, bySignalId) =>
      foldAwaitingEntries(awaitingHuman, bySignalId as Record<string, U6Signal>),
    // 类型适配（G.4 OB-22 清零）：模块8 IdePanelHostLogger.warn 契约为
    // (message, meta?: unknown)，宽于 LoggerService.warn 的 LogContextData 首参
    // （Error | object | null）。warn 运行时将 data 原样转发 console/文件
    // （LoggerService.ts:201），对 meta 值类型无运行时约束——此处仅收窄类型面，
    // meta 原样透传不改运行时行为。
    logger: hostLogger,
    // F21-E1：markdown 预览薄封装（react-markdown + remark-gfm + MermaidPreview 复用）
    MarkdownPreview
  }
  initIdePanelHost(deps)
  // f42 P1.8（2026-11-26，人类 [V3]）：TUI→IDE 深链 reveal——复用既有 eurekaagent:// 协议
  // + renderer 的 protocol-data 通道，把载荷派发到模块8 唯一 reveal 入口 idePanelStore.requestJump。
  // 不新增 scheme / 不建第二通道；订阅一次性、幂等（installProtocolReveal 持有单一句柄）。
  installProtocolReveal({
    subscribe: (cb) => {
      const api = typeof window !== 'undefined' ? (window as { api?: { protocol?: { onReceiveData?: (c: (d: ProtocolDataPayload) => void) => () => void } } }).api : undefined
      const onReceiveData = api?.protocol?.onReceiveData
      if (typeof onReceiveData !== 'function') return () => {}
      return onReceiveData(cb)
    },
    requestJump: (ref) => idePanelStore.requestJump(ref),
    logger: hostLogger
  })
  logger.info('ide-panel host deps injected（模块8 @eureka/ide-panel 装配完成）')
}

// ---- f42 P1.8：TUI→IDE 深链 reveal（cherry 侧订阅 + 模块8 requestJump 派发） ----------------

/** protocol-data 载荷最小面（preload protocol.onReceiveData 回调形）。 */
export interface ProtocolDataPayload {
  url?: unknown
  params?: unknown
}

function parsePositiveLine(raw: string | null): number | undefined {
  if (raw === null || raw === '') return undefined
  const n = Number(raw)
  return Number.isInteger(n) && n > 0 ? n : undefined
}

/**
 * 解析深链载荷（纯函数，可独立单测）：`eurekaagent://reveal?path=<abs>&line=<n>&lineEnd=<n>&source=chat_ref`。
 * 合法 → ChatRefJump；非法 / 非 reveal / 缺 path → null（静默丢弃，不崩）。
 */
export function parseRevealProtocolData(data: unknown): ChatRefJump | null {
  if (!data || typeof data !== 'object') return null
  const url = (data as ProtocolDataPayload).url
  if (typeof url !== 'string' || url.length === 0) return null
  let parsed: URL
  try {
    parsed = new URL(url)
  } catch {
    return null
  }
  // 复用既有 eurekaagent scheme；hostname = reveal（eurekaagent://reveal?...）
  if (parsed.protocol !== 'eurekaagent:' || parsed.hostname !== 'reveal') return null
  const path = parsed.searchParams.get('path')
  if (!path) return null
  const line = parsePositiveLine(parsed.searchParams.get('line'))
  const lineEnd = parsePositiveLine(parsed.searchParams.get('lineEnd'))
  const source: ChatRefJump['source'] = parsed.searchParams.get('source') === 'anchor_doc' ? 'anchor_doc' : 'chat_ref'
  const ref: ChatRefJump = { path, source }
  if (line !== undefined) ref.line = line
  if (lineEnd !== undefined) ref.lineEnd = lineEnd
  return ref
}

export interface RevealProtocolHost {
  /** 订阅 protocol-data（返回卸载器）。 */
  subscribe: (cb: (data: ProtocolDataPayload) => void) => () => void
  /** 模块8 唯一 reveal 入口。 */
  requestJump: (ref: ChatRefJump) => void
  logger?: { warn: (message: string, meta?: unknown) => void }
}

let revealUnsubscribe: (() => void) | null = null
let droppedRevealCount = 0

/** 丢弃计数（器械自检/观测用）。 */
export function getDroppedRevealCount(): number {
  return droppedRevealCount
}

/** 测试隔离（生产不调用）。 */
export function resetProtocolRevealForTest(): void {
  revealUnsubscribe?.()
  revealUnsubscribe = null
  droppedRevealCount = 0
}

/**
 * 一次性安装 reveal 深链订阅（幂等：已安装则复用、不重复订阅；返回幂等卸载器）。
 * 合法载荷 → requestJump；非法/缺 path → 丢弃并计数（不崩）。
 */
export function installProtocolReveal(host: RevealProtocolHost): () => void {
  if (revealUnsubscribe) return revealUnsubscribe
  const off = host.subscribe((data) => {
    const ref = parseRevealProtocolData(data)
    if (!ref) {
      droppedRevealCount += 1
      return
    }
    host.requestJump(ref)
  })
  const dispose = (): void => {
    off()
    if (revealUnsubscribe === dispose) revealUnsubscribe = null
  }
  revealUnsubscribe = dispose
  return dispose
}

ensureIdePanelHost()

export { IdePanelDock }
