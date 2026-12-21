import { randomUUID } from 'node:crypto'

import { IpcChannel } from '@shared/IpcChannel'
import type { GovernanceChildStatusResult } from '@shared/agents/types'
import { loggerService } from '@logger'
import { ipcMain } from 'electron'
import type { WebContents } from 'electron'

const logger = loggerService.withContext('SessionStreamIpc')

import { windowService } from '../../../WindowService'
import { channelMessageHandler } from './ChannelMessageHandler'
import { GLOBAL_STREAM_CHANNEL, sessionStreamBus, type SessionStreamChunk } from './SessionStreamBus'
import { createSessionStreamDelivery, type SessionStreamDelivery } from './sessionStreamDelivery'
import { getTransportHealthView, TransportHealthzError } from '../transportHealthz'
import {
  childSessionCoordinator,
  type ClusterTerminateOptions,
  type ClusterTerminateScope,
  type ComputeSubtreeActivityInput,
  computeSubtreeActivity,
  getGovernanceChildLifecycle,
  getGovernanceChildStatus,
  requestHumanGlobalStopWithRetry,
  getKernelActiveSessions,
  getKernelBusySessionIdsCoalesced,
  getKernelSessionState,
  getSessionRunningState,
  KernelSessionViewError,
  globalEventStream,
  isGovernanceStopConfirmedState,
  type KernelMirrorSessionInfo,
  listKernelSessionsFromKernel,
  onKernelMirrorRegistryUpdated,
  resolveGovernanceChildId,
  restoreDelegationBlocksForView,
  sendClusterParentMessage,
  sessionRelay,
  setStopMirrorWakeEnabled,
  isStopMirrorWakeEnabled,
  stopGovernanceChild,
  type SubtreeActivity,
  terminateClusterNode,
  terminalRecordStore,
  onTerminalRecordProduced
} from '../EurekaAgentService'

/**
 * 订阅引用计数（2026-12-10，GN-004 返回后 GUI 冻结残修 A）：
 * 原单句柄 `Map<string, () => void>` 在同 sessionId 多订阅者并存时，第二个被幂等吞掉、
 * 首个退订即删唯一 bus listener ⇒ 仍挂载视图永久收不到链 B 帧（H-C）。升级为计数记录：
 * Subscribe 已有则 count+1（不重复建 listener）；Unsubscribe 递减，归零才 unsub+delete。
 * 载荷/返回值不变；正常单视图（1 订阅 1 退订）语义逐字等价。
 */
interface ActiveSubscription {
  count: number
  unsubscribe: () => void
}

const activeSubscriptions = new Map<string, ActiveSubscription>()

/** D2-main（F20 Wave2 Track M）：busy 查询通道——就地表（packages/shared/IpcChannel.ts 不在本批写面；preload 侧同字符串）。 */
const AGENT_SESSION_STREAM_GET_KERNEL_RUNNING_STATE = 'agent-session-stream:get-kernel-running-state'

/**
 * f27 WP-D（2026-10-17，变更档 20261017_模块0_f27WP-D终止与上级留言.md）：集群树动作通道——
 * 就地表（同 get-kernel-running-state 先例：packages/shared/IpcChannel.ts 不在本批写面；
 * preload 侧同字符串，登记见变更档 §未确定项）。
 * 载荷：终止 `{sessionId, scope, actorSessionId}`（C3 冻结 `{sessionId, scope}` + §5.5 actor，
 * 偏差登记见变更档）；留言 `{parentSessionId, text, actorSessionId}`（C3 冻结逐字）。
 */
const AGENT_SESSION_STREAM_CLUSTER_TERMINATE = 'agent-session-stream:cluster-terminate'
const AGENT_SESSION_STREAM_CLUSTER_SEND_PARENT_MESSAGE = 'agent-session-stream:cluster-send-parent-message'

/**
 * f39 W3（2026-11-06）：子树活动聚合查询——renderer 只消费 cherry 聚合结果
 * （不自行 BFS；W0-C3 §1.1/§1.3）。请求 `{sessionId}`；响应 `SubtreeActivity`。
 * 通道常量就地表（同 get-kernel-running-state / cluster-terminate 先例）。
 */
const AGENT_SESSION_STREAM_CLUSTER_SUBTREE_ACTIVITY = 'agent-session-stream:cluster-subtree-activity'

/**
 * F701-a INT-W13 HOST（2026-11-16）：V2 `/state` + `/active` 消费通道。
 * 通道常量就地表（同 get-kernel-running-state / cluster-terminate 先例——
 * packages/shared/IpcChannel.ts 不在本批写面；preload 侧同字符串）。
 * 返回 `{ok:true,data}` / `{ok:false,error,code}`：失败关闭，不跨 IPC 抛裸异常。
 */
const AGENT_SESSION_STREAM_GET_KERNEL_SESSION_STATE = 'agent-session-stream:get-kernel-session-state'
const AGENT_SESSION_STREAM_GET_KERNEL_ACTIVE_SESSIONS = 'agent-session-stream:get-kernel-active-sessions'

/**
 * 模块17 #8（2026-12-12）：传输健康读面——桥 `/healthz.comm` → 渲染层双态传输标签。
 * 通道常量就地表（同 get-kernel-session-state 先例；packages/shared/IpcChannel.ts 不在本批
 * 写面；preload 侧同字符串）。返回 `{ok:true,data}` / `{ok:false,error,code}`（失败关闭）。
 * 主进程不本地判死：只带回 comm 四态；映射在渲染层按单一确定性函数完成。
 */
const AGENT_SESSION_STREAM_GET_TRANSPORT_HEALTH = 'agent-session-stream:get-transport-health'

/**
 * f39 W7-3：main→renderer 终止 record 推送 + 查询通道。
 * - `terminal-record`：record 产生即推送（root human stop 无 IPC 返回路径，必须推送）；
 * - `terminal-record-get/list/by-frame`：run 级 store 查询（preload `terminalRecordStore`）。
 * 通道常量就地表（同 get-kernel-running-state / cluster-terminate 先例）。
 */
const AGENT_SESSION_STREAM_TERMINAL_RECORD = 'agent-session-stream:terminal-record'
const AGENT_SESSION_STREAM_TERMINAL_RECORD_GET = 'agent-session-stream:terminal-record-get'
const AGENT_SESSION_STREAM_TERMINAL_RECORD_LIST = 'agent-session-stream:terminal-record-list'
const AGENT_SESSION_STREAM_TERMINAL_RECORD_BY_FRAME = 'agent-session-stream:terminal-record-by-frame'

/**
 * F02-R9 H6：terminal 专用优先通道（主→renderer；内部 IPC，非 public/ 契约）。
 * - `terminal-frame`：终态帧独立通道（从普通 chunk 流队列剥离）；
 * - `terminal-frame-ready`：renderer 能力握手（页面加载后置位；reload/navigate 自动失效）。
 * 失败回退：未握手 / send 抛错 ⇒ delivery 回退普通 chunk 通道，帧不丢。
 */
const AGENT_SESSION_STREAM_TERMINAL_FRAME = 'agent-session-stream:terminal-frame'
const AGENT_SESSION_STREAM_TERMINAL_FRAME_READY = 'agent-session-stream:terminal-frame-ready'

/**
 * F02-R10 WP4：停止确认调优的**运行时 A/B 通道**（内部 IPC，非 public/ 契约）。
 * 载荷 `{ mirrorWake?: boolean }`（未知字段忽略；非 boolean 值忽略）；默认 ON。
 * OFF ⇒ 主进程不向 `StopOptions` 注入 `waitForChange` ⇒ 逐字回退旧固定 50ms 行为。
 */
const AGENT_SESSION_STREAM_SET_STOP_TUNING = 'agent-session-stream:set-stop-tuning'

/** 已握手 terminal 专用通道的 webContents id（按页面生命周期失效）。 */
const terminalFrameCapableSenders = new Set<number>()
const terminalFrameSenderHooked = new WeakSet<WebContents>()

function bindTerminalFrameCapabilityLifecycle(wc: WebContents): void {
  if (terminalFrameSenderHooked.has(wc)) return
  terminalFrameSenderHooked.add(wc)
  const reset = (): void => {
    terminalFrameCapableSenders.delete(wc.id)
  }
  // reload / 导航：renderer 侧全局监听随页面销毁 ⇒ 能力失效，回退 chunk 通道。
  wc.on('did-start-loading', reset)
  wc.on('render-process-gone', reset)
  wc.once('destroyed', reset)
}

/** terminal 专用通道发送；返回 false ⇒ 调用方回退普通 chunk 通道。 */
function sendTerminalFrameNow(chunk: SessionStreamChunk): boolean {
  const mainWindow = windowService.getMainWindow()
  if (!mainWindow || mainWindow.isDestroyed()) return false
  const wc = mainWindow.webContents
  if (!wc || wc.isDestroyed() || !terminalFrameCapableSenders.has(wc.id)) return false
  try {
    wc.send(AGENT_SESSION_STREAM_TERMINAL_FRAME, chunk)
    logger.info('F02R9 B route', {
      sessionId: chunk.sessionId,
      type: chunk.type,
      dedicated: true,
      atMs: Date.now()
    })
    return true
  } catch (error) {
    logger.warn('F02R9 terminal dedicated channel send failed (fallback to chunk channel)', {
      sessionId: chunk.sessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

// f39 W7-3：record 产生 → 主窗口推送（失败隔离；renderer 缺失时仅审计，不影响取消 UI）。
onTerminalRecordProduced((record) => {
  try {
    const mainWindow = windowService.getMainWindow()
    if (mainWindow && !mainWindow.isDestroyed()) {
      // R17-ROOT-PRIORITY：只读时间锚——分离「主进程 build/send 延迟」与「渲染器主线程忙」
      // （confirmedAt→send 为 build 段；send→渲染器 recvAt 为投递/渲染器忙段）。不改投递语义。
      logger.info('R17P root record send', {
        frameId: record.frameId,
        scope: record.scope,
        confirmedAt: record.confirmedAt,
        atMs: Date.now()
      })
      mainWindow.webContents.send(AGENT_SESSION_STREAM_TERMINAL_RECORD, record)
    }
  } catch (error) {
    logger.warn('f39 terminal record push failed (cancel UI unaffected)', {
      frameId: record.frameId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
})

// ---- B6（f27 追加批，2026-10-22）：F34 `subagent.arbitration` 主进程广播 ----------------

export type ArbitrationStatus = 'suspected' | 'arbitrating' | 'terminated'

export interface ArbitrationEventPayload {
  sessionId: string
  rootSessionId: string
  parentSessionId?: string | null
  status: ArbitrationStatus
  revision: number
  atMs: number
  silenceMs?: number
  lastActivityAt?: string
  termination?: unknown
  [key: string]: unknown
}

export interface ArbitrationBroadcastPayload extends ArbitrationEventPayload {
  /** 主进程映射后的 cherry id（= 渲染层 registry 主键）。 */
  cherrySessionId: string
  /** 原始核 id（add-only；映射失败时与 sessionId/rootSessionId 相同，fail-visible）。 */
  kernelSessionId: string
  kernelRootSessionId: string
  kernelParentSessionId?: string
}

type ParentRelayResolver = (kernelSessionId: string) => { cherryId: string } | null

/**
 * kernel → cherry 映射（纯函数；测试注入 resolver）。
 * 映射失败 / resolver 抛错 → **保留 kernel id**（fail-visible：不隐藏、不丢事件）。
 */
export function mapArbitrationEvent(
  payload: ArbitrationEventPayload,
  resolveParentRelay: ParentRelayResolver
): ArbitrationBroadcastPayload {
  const mapId = (kernelId: string): string => {
    try {
      const relay = resolveParentRelay(kernelId)
      return relay?.cherryId && relay.cherryId.trim() !== '' ? relay.cherryId : kernelId
    } catch {
      return kernelId
    }
  }

  const sessionId = mapId(payload.sessionId)
  const rootSessionId = mapId(payload.rootSessionId)
  const parentSessionId =
    typeof payload.parentSessionId === 'string' && payload.parentSessionId.trim() !== ''
      ? mapId(payload.parentSessionId)
      : payload.parentSessionId

  return {
    ...payload,
    sessionId,
    rootSessionId,
    parentSessionId,
    cherrySessionId: sessionId,
    kernelSessionId: payload.sessionId,
    kernelRootSessionId: payload.rootSessionId,
    ...(typeof payload.parentSessionId === 'string'
      ? { kernelParentSessionId: payload.parentSessionId }
      : {})
  }
}

/** 广播仲裁事件到主窗口（add-only 通道；不影响既有会话帧）。返回映射后载荷供测试/诊断。 */
export function broadcastArbitrationEvent(payload: ArbitrationEventPayload): ArbitrationBroadcastPayload {
  const mapped = mapArbitrationEvent(payload, (kernelId) => sessionRelay.resolveParentRelay(kernelId))
  const mainWindow = windowService.getMainWindow()
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send(IpcChannel.AgentSessionStream_Arbitration, mapped)
  }
  return mapped
}

/** F17 R5 / M1（2026-10-06）：主窗口转发（连接态帧与会话帧共用通道）。 */
function sendChunkNow(chunk: SessionStreamChunk): void {
  const mainWindow = windowService.getMainWindow()
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send(IpcChannel.AgentSessionStream_Chunk, chunk)
  }
}

let sessionStreamDelivery: SessionStreamDelivery | null = null

function getSessionStreamDelivery(): SessionStreamDelivery {
  if (!sessionStreamDelivery) {
    sessionStreamDelivery = createSessionStreamDelivery(
      { send: sendChunkNow },
      { sendTerminal: sendTerminalFrameNow }
    )
  }
  return sessionStreamDelivery
}

/** F02 R8 P1-a：会话帧经投递调度器（terminal 优先 / text-delta 合帧）。 */
function sendToMainWindow(chunk: SessionStreamChunk): void {
  getSessionStreamDelivery().dispatch(chunk)
}

// ---- f39 W3（2026-11-06）：subtreeActivity 聚合 -------------------------------------
// renderer 只消费；本层负责「核 busy + /children 树腿 + cherry registry」快照拼装，
// 纯计算交给 EurekaAgentService.computeSubtreeActivity（AUTH-CH 既有 f39-only 区段）。
// 失败语义 fail-closed：任一路不可达/映射失败 ⇒ activityUnknown=true（不得判静默）。

/** BFS/映射总预算；< W0-C3 的 5000ms，满足 §4.16 单次 ≤5min 与「无界循环」禁令。 */
const SUBTREE_ACTIVITY_DEADLINE_MS = 4000
/** 核全量会话列表短 TTL（同一次面板打开会对 N 个节点并发查 subtree；避免 N 次全量分页）。 */
const KERNEL_SESSION_LIST_TTL_MS = 2000

let kernelSessionListCache: { at: number; promise: Promise<KernelMirrorSessionInfo[]> } | null = null

/** 测试隔离：清空核会话列表短 TTL 缓存（不进产品路径）。 */
export function __resetSubtreeActivityCachesForTest(): void {
  kernelSessionListCache = null
}

function listKernelSessionsCached(): Promise<KernelMirrorSessionInfo[]> {
  const now = Date.now()
  if (kernelSessionListCache && now - kernelSessionListCache.at <= KERNEL_SESSION_LIST_TTL_MS) {
    return kernelSessionListCache.promise
  }
  const promise = listKernelSessionsFromKernel().catch((error) => {
    if (kernelSessionListCache?.promise === promise) kernelSessionListCache = null
    throw error
  })
  kernelSessionListCache = { at: now, promise }
  return promise
}

export interface SubtreeActivityDeps {
  resolveKernelId: (cherrySessionId: string) => Promise<string>
  getBusyKernelIds: () => Promise<string[]>
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>
  getRegistryState: (kernelSessionId: string) => string
  compute: (input: ComputeSubtreeActivityInput) => SubtreeActivity
}

const defaultSubtreeActivityDeps: SubtreeActivityDeps = {
  resolveKernelId: (cherrySessionId) => resolveGovernanceChildId(cherrySessionId),
  getBusyKernelIds: () => getKernelBusySessionIdsCoalesced(),
  listKernelSessions: () => listKernelSessionsCached(),
  getRegistryState: (kernelSessionId) => childSessionCoordinator.getState(kernelSessionId),
  // f39 W8/T10：活动 run 绑定主进程 runIncarnations（runId 随投影下发；
  // renderer `data-run-id` 与主进程 runId 逐字一致，不再由 renderer 合成）。
  compute: (input) => computeSubtreeActivity({ ...input, bindRunIds: true })
}

/**
 * 拼装单会话的子树活动快照（纯 I/O 聚合；可注入 deps 以便主进程单测）。
 *
 * 数据面：
 * - 起始 cherry → 核根（映射失败 ⇒ kernelRoot=null ⇒ activityUnknown）；
 * - 已登记后代来自 cherry 森林（`sessionRelay.layeredDelegation`）逐子映射到核 id；
 * - kernel-only 后代来自核全量 parentID 树（与 `kernelTreeDescendants` 同源）；
 * - registry 状态（blocked/requested/settling）按 cherry id 合并，供 computeSubtreeActivity 计入活动。
 *
 * fail-closed：busy 不可达 / 核树不可达 / 任一映射不可解析 ⇒ activityUnknown=true（不判静默）。
 */
export async function buildSubtreeActivityForSession(
  sessionId: string,
  overrides: Partial<SubtreeActivityDeps> = {}
): Promise<SubtreeActivity> {
  const deps: SubtreeActivityDeps = { ...defaultSubtreeActivityDeps, ...overrides }
  const deadline = Date.now() + SUBTREE_ACTIVITY_DEADLINE_MS

  let kernelRootSessionId: string | null = null
  try {
    const resolved = await deps.resolveKernelId(sessionId)
    kernelRootSessionId = typeof resolved === 'string' && resolved.startsWith('ses_') ? resolved : null
  } catch {
    kernelRootSessionId = null
  }

  let busyKernelIds: Set<string> | null = null
  try {
    busyKernelIds = new Set(await deps.getBusyKernelIds())
  } catch {
    busyKernelIds = null
  }

  let sessions: KernelMirrorSessionInfo[] | null = null
  try {
    sessions = await deps.listKernelSessions()
  } catch {
    sessions = null
  }

  let mappingUnknown = false
  let descendantCherryIds: string[] = []
  try {
    const layered = sessionRelay.layeredDelegation(sessionId)
    descendantCherryIds = Array.from(
      new Set(
        layered.byDepth
          .slice(1)
          .flat()
          .map((node) => node.id)
          .filter((id) => id !== sessionId)
      )
    )
  } catch {
    mappingUnknown = true
  }

  const registeredDescendants: Array<{ cherryId: string; kernelSessionId: string }> = []
  for (const cherryId of descendantCherryIds) {
    if (Date.now() > deadline) {
      mappingUnknown = true
      break
    }
    try {
      const kernelId = await deps.resolveKernelId(cherryId)
      if (typeof kernelId === 'string' && kernelId.startsWith('ses_')) {
        registeredDescendants.push({ cherryId, kernelSessionId: kernelId })
      } else {
        // 已登记但无核映射：无法判定其 run 活动（保守 unknown；不伪造 idle）。
        mappingUnknown = true
      }
    } catch {
      mappingUnknown = true
    }
  }

  const registryStates: Record<string, string> = {}
  const readRegistryState = (cherryId: string, kernelSessionId: string): void => {
    try {
      registryStates[cherryId] = deps.getRegistryState(kernelSessionId)
    } catch {
      /* registry 读取失败：computeSubtreeActivity 按未知/保守处理 */
    }
  }
  if (kernelRootSessionId) readRegistryState(sessionId, kernelRootSessionId)
  for (const pair of registeredDescendants) readRegistryState(pair.cherryId, pair.kernelSessionId)

  const kernelOnlyKernelIds: string[] = []
  if (kernelRootSessionId && sessions) {
    const childrenOf = new Map<string, string[]>()
    for (const info of sessions) {
      if (!info.parentKernelSessionId) continue
      const list = childrenOf.get(info.parentKernelSessionId) ?? []
      list.push(info.kernelSessionId)
      childrenOf.set(info.parentKernelSessionId, list)
    }
    const registeredKernel = new Set(registeredDescendants.map((pair) => pair.kernelSessionId))
    const visited = new Set<string>([kernelRootSessionId])
    const queue: string[] = [kernelRootSessionId]
    while (queue.length > 0) {
      if (Date.now() > deadline) {
        mappingUnknown = true
        break
      }
      const current = queue.shift() as string
      for (const childId of childrenOf.get(current) ?? []) {
        if (visited.has(childId)) continue // 环保护
        visited.add(childId)
        queue.push(childId)
        if (!registeredKernel.has(childId)) kernelOnlyKernelIds.push(childId)
      }
    }
  } else if (kernelRootSessionId && !sessions) {
    // 核树不可达：kernel-only 腿无法枚举 ⇒ 不可判静默（fail-closed）。
    mappingUnknown = true
  }

  // 任一路不可解析 ⇒ 放弃 busy 明细，交 computeSubtreeActivity 输出 activityUnknown=true。
  if (mappingUnknown) busyKernelIds = null

  return deps.compute({
    sessionId,
    kernelRootSessionId,
    busyKernelIds,
    registeredDescendants,
    kernelOnlyKernelIds,
    registryStates
  })
}

/** INT-W13：V2 视图读取的 IPC 失败包（typed error 语义化，禁止裸异常跨 IPC）。 */
function kernelViewFailure(error: unknown): { ok: false; error: string; code: string } {
  if (error instanceof KernelSessionViewError) {
    return { ok: false, error: error.message, code: error.code }
  }
  return {
    ok: false,
    error: error instanceof Error ? error.message : String(error),
    code: 'unknown'
  }
}

export function registerSessionStreamIpc(): void {
  // F02-R9 H6：terminal 专用通道能力握手（renderer 全局监听注册后置位；页面卸载自动失效）。
  ipcMain.handle(
    AGENT_SESSION_STREAM_TERMINAL_FRAME_READY,
    (event, payload: { enabled?: boolean } = {}) => {
      const enabled = payload?.enabled !== false
      const wc = event.sender
      bindTerminalFrameCapabilityLifecycle(wc)
      if (enabled) terminalFrameCapableSenders.add(wc.id)
      else terminalFrameCapableSenders.delete(wc.id)
      return { ok: true, enabled, senderId: wc.id }
    }
  )

  // F02-R10 WP4：停止确认调优 A/B（内部通道；payload 形状校验，未知字段忽略，失败不影响主链）。
  ipcMain.handle(AGENT_SESSION_STREAM_SET_STOP_TUNING, (_event, payload: unknown) => {
    try {
      const tuning: { mirrorWake?: boolean } = {}
      if (payload && typeof payload === 'object' && !Array.isArray(payload)) {
        const candidate = (payload as { mirrorWake?: unknown }).mirrorWake
        if (typeof candidate === 'boolean') tuning.mirrorWake = candidate
      }
      if (typeof tuning.mirrorWake === 'boolean') setStopMirrorWakeEnabled(tuning.mirrorWake)
      return { ok: true, mirrorWake: isStopMirrorWakeEnabled() }
    } catch (error) {
      logger.warn('F02R10 set-stop-tuning failed (stop chain unaffected)', {
        error: error instanceof Error ? error.message : String(error)
      })
      return { ok: false, mirrorWake: isStopMirrorWakeEnabled() }
    }
  })

  // F17 R5 / M1（2026-10-06）：全局连接态频道转发（GES 断/回边沿，一条通道服务所有
  // 会话）→ 主窗口；渲染层按 type='connection-state' 分派（恢复协调器触发源）。
  // 订阅生命周期 = 进程生命周期（与下方 ipcMain.handle 注册同；无卸载点）。
  sessionStreamBus.subscribe(GLOBAL_STREAM_CHANNEL, (chunk: SessionStreamChunk) => {
    sendToMainWindow(chunk)
  })

  // F21 R17 D5 / K3 消费（2026-10-11）：核镜像「登记面已更新」信号（K 口自带禁洪泛——
  // 仅实际新增 created>0 触发；reconcile 回填与 heal 自愈两源统一）→ 列表变更广播
  //（渲染层 useSessions 重拉；批量刷新，不逐会话 AgentSession_Changed 洪泛）。
  // 订阅生命周期 = 进程（与上方频道转发同，无卸载点）。零触碰 K lane 主文件。
  onKernelMirrorRegistryUpdated(() => {
    broadcastSessionsListChanged()
  })

  ipcMain.handle(IpcChannel.AgentSessionStream_Subscribe, (_event, { sessionId }: { sessionId: string }) => {
    // #region debug-point u6-question-card-lost
    logger.info('[DBG-U6] ipc subscribe', { sessionId, already: activeSubscriptions.has(sessionId) })
    // #endregion
    // 引用计数：已有订阅者 ⇒ count+1（不重复建 bus listener、不重复回放，保持幂等语义）。
    const existing = activeSubscriptions.get(sessionId)
    if (existing) {
      existing.count += 1
      return { success: true }
    }

    const unsubscribe = sessionStreamBus.subscribe(sessionId, (chunk: SessionStreamChunk) => {
      sendToMainWindow(chunk)
    })

    activeSubscriptions.set(sessionId, { count: 1, unsubscribe })
    // F17 R5 / M1（2026-10-06）：订阅即回放「断」态——视图挂载于死窗（GES 断连中）
    // 时立即可见信号（连接态未断时不打扰：协调器只在见过 down 后才响应 up 边沿）。
    if (!globalEventStream.isConnected) {
      sendToMainWindow({
        sessionId,
        agentId: '',
        type: 'connection-state',
        connection: { connected: false, atMs: Date.now() }
      })
    }
    // F19 R4a（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md）：订阅即补产——
    // 向本会话频道重发**该层直接子** restored 帧（每层视图呈现自己发起的直接子委派块；
    // 渲染层逐会话作用域幂等吸收重复；帧丢失的观看缝由此闭合）。fire-and-forget fail-soft。
    void restoreDelegationBlocksForView(sessionId).catch((error) => {
      logger.warn('F19 R4a: subscribe-time delegation restore failed (fail-soft)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    })
    return { success: true }
  })

  ipcMain.handle(IpcChannel.AgentSessionStream_Unsubscribe, (_event, { sessionId }: { sessionId: string }) => {
    // 引用计数退订：递减至 0 才真正移除 bus listener；缺失/已归零 ⇒ 幂等返回。
    const entry = activeSubscriptions.get(sessionId)
    if (entry) {
      entry.count -= 1
      if (entry.count <= 0) {
        entry.unsubscribe()
        activeSubscriptions.delete(sessionId)
      }
    }
    return { success: true }
  })

  ipcMain.handle(IpcChannel.AgentSessionStream_Abort, async (_event, { sessionId }: { sessionId: string }) => {
    // f39 W7-3：busy 快照必须在 abort **之前**采集。abort 触发核原生级联后，
    // 已停止的后代不再出现在 busy 中；晚采会漏计 affectedRuns（S5 残影）。
    let preBusy: Set<string> | null = null
    try {
      preBusy = new Set(await getKernelBusySessionIdsCoalesced())
    } catch {
      preBusy = null
    }
    const aborted = channelMessageHandler.abortSession(sessionId)
    // F20 E1 主 idle 补停（2026-10-06）：GUI 会话无 channel controller（aborted=false）
    // 时停止请求仍须级联子会话。f39 W2：统一走 human 全局停止终局——
    // activity-scoped 快照 + 后代 cancelled/cascade + （根会话）root human record；
    // 取消 UI 不等待（fire-and-forget）。F20 空闲级联的旧 human_aborted 残余由
    // finalize 内同一 cascade 路径吸收（有 root record 的路径不再是 R-F20-1）。
    const requestedAt = new Date().toISOString()
    void requestHumanGlobalStopWithRetry({
      sessionId,
      kernelSessionId: null,
      preBusyKernelIds: preBusy,
      requestedAt,
      frameId: `trm_${randomUUID()}`,
      idempotencyKey: `global-stop:${sessionId}:${requestedAt}`
    }).catch((error) => {
      logger.warn('F20-E1 cascade stop (session abort IPC) failed', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    })
    return { success: aborted }
  })

  // ---- f39 W8-R / W7-3：run 级 terminalRecordStore 查询（只读；不触发任何治理动作）----
  ipcMain.handle(
    AGENT_SESSION_STREAM_TERMINAL_RECORD_GET,
    (_event, { sessionId, runId }: { sessionId?: string; runId?: string }) => {
      if (typeof sessionId !== 'string' || typeof runId !== 'string') return null
      return terminalRecordStore.get({ sessionId, runId })
    }
  )
  ipcMain.handle(AGENT_SESSION_STREAM_TERMINAL_RECORD_LIST, (_event, { sessionId }: { sessionId?: string }) => {
    if (typeof sessionId !== 'string') return []
    return terminalRecordStore.list(sessionId)
  })
  ipcMain.handle(
    AGENT_SESSION_STREAM_TERMINAL_RECORD_BY_FRAME,
    (_event, { frameId }: { frameId?: string }) => {
      if (typeof frameId !== 'string') return null
      return terminalRecordStore.getByFrameId(frameId)
    }
  )

  /**
   * S3b 回传修复（2026-08-21）：按治理子会话 id 反查 Madoka 事务状态。
   * 渲染层委派块自愈收口用——subagent-finish 帧可能因 SSE 订阅关闭丢失，
   * WRITING 委派块经本接口反查终态后自愈为 DONE 并展示结论。
   */
  ipcMain.handle(
    IpcChannel.AgentSessionStream_GetGovernanceChildStatus,
    async (
      _event,
      { sessionId, actorSessionId }: { sessionId: string; actorSessionId?: string }
    ): Promise<GovernanceChildStatusResult> => {
      // f14 SB4 / E56（§5.5 执行侧闸门）：查阅（observe）求值在服务层执行（共用 SB3 森林，单一真相源）。
      return getGovernanceChildStatus(sessionId, actorSessionId)
    }
  )

  /**
   * 停止全停（2026-08-24 人类裁决）：点停止即中断治理子会话执行（gn004/homura/geass
   * 通用），事务由桥接侧按事实结算 execution_failed（人类中止）+ U1 镜像。
   * 委派块收口走既有轮询自愈（≤4s 置 FAILED），本通道不重复驱动。
   */
  ipcMain.handle(
    IpcChannel.AgentSessionStream_InterruptGovernanceChild,
    async (_event, { sessionId, actorSessionId }: { sessionId: string; actorSessionId?: string }): Promise<{ ok: boolean }> => {
      // P1 插桩（2026-08-28 停止链路立项）：渲染层日志不落盘，主进程落盘是唯一观测面
      logger.info('P1 governance child interrupt IPC requested', { sessionId, actorSessionId })
      // 停止确认闭环（2026-08-25 方案C）：HTTP 200 不是证据——interrupt 受理后
      // 轮询核端 busy，确认 idle 才 failed(human_aborted)；轮询期间保持 stopping。
      // f14 SB4 / E56（§5.5 中止=control）：越权求值在服务层执行（共用 SB3 森林）。
      const status = await stopGovernanceChild(sessionId, actorSessionId)
      // F20 E2-②（2026-10-06）：ok 判定 =「已确证终态（不再运行）」——failed（含
      // human_aborted 到达形态）与 succeeded（自然完成竞态）均确认；修前
      // `state === 'failed'` 对 succeeded 误报停止失败。
      const ok = isGovernanceStopConfirmedState(status.state)
      logger.info('P1 governance child interrupt IPC completed', { sessionId, ok, state: status.state })
      return { ok }
    }
  )

  // 子会话生命周期状态查询（渲染层显示用）：只读协调器，不猜状态。
  ipcMain.handle(
    IpcChannel.AgentSessionStream_GetGovernanceChildLifecycle,
    (_event, { sessionId, actorSessionId }: { sessionId: string; actorSessionId?: string }) =>
      getGovernanceChildLifecycle(sessionId, actorSessionId)
  )

  // F-L/F-M Batch 1（2026-08-30）：会话 dirty 标记查询/清除——relay 在事件到达且
  // bus 无订阅者（无人观看）时置位；渲染层打开视图时查询决定是否先快照重拉，
  // 快照注入后清除。
  ipcMain.handle(IpcChannel.AgentSessionStream_IsSessionDirty, (_event, { sessionId }: { sessionId: string }) => {
    const dirty = sessionRelay.isDirty(sessionId)
    return { dirty }
  })
  ipcMain.handle(IpcChannel.AgentSessionStream_ClearSessionDirty, (_event, { sessionId }: { sessionId: string }) => {
    sessionRelay.clearDirty(sessionId)
    return { success: true }
  })

  // D2-main（F20 Wave2 Track M，2026-10-12）：按 cherry 会话 id 查核运行态——渲染层视图
  // 挂载时问「这个会话还在跑吗」。薄委托 service.getSessionRunningState；异常兜底
  // {running:false, source:'unknown'}（不假 busy）。通道常量就地定义（packages/shared/
  // IpcChannel.ts 不在本批写面——与 preload 侧同字符串，登记见变更档 §残余）。
  ipcMain.handle(AGENT_SESSION_STREAM_GET_KERNEL_RUNNING_STATE, (_event, { sessionId }: { sessionId: string }) =>
    getSessionRunningState(sessionId).catch((error) => {
      logger.warn('AgentSessionStream getKernelRunningState failed (fallback unknown)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
      return { running: false, source: 'unknown' as const }
    })
  )

  // ---- F701-a INT-W13 HOST（2026-11-16）：V2 `/state` + `/active` 读取 -----------------
  // 薄委托 service；失败一律 `{ok:false,error,code}`（不伪造空 data / 空集合）。
  ipcMain.handle(
    AGENT_SESSION_STREAM_GET_KERNEL_SESSION_STATE,
    async (_event, { sessionId }: { sessionId?: string }) => {
      if (typeof sessionId !== 'string' || sessionId.trim() === '') {
        return { ok: false, error: 'sessionId 必须为非空字符串', code: 'shape' } as const
      }
      try {
        return { ok: true, data: await getKernelSessionState(sessionId) } as const
      } catch (error) {
        return kernelViewFailure(error)
      }
    }
  )
  ipcMain.handle(AGENT_SESSION_STREAM_GET_KERNEL_ACTIVE_SESSIONS, async () => {
    try {
      return { ok: true, data: await getKernelActiveSessions() } as const
    } catch (error) {
      return kernelViewFailure(error)
    }
  })

  // ---- 模块17 #8（2026-12-12）：传输健康读面（桥 /healthz.comm）----------------------
  // 失败一律 `{ok:false,...}`（失败关闭：缺 comm / 超时不得当空视图/确认断开）。
  ipcMain.handle(AGENT_SESSION_STREAM_GET_TRANSPORT_HEALTH, async () => {
    try {
      return { ok: true, data: await getTransportHealthView() } as const
    } catch (error) {
      // 失败关闭：typed code 透传；其余归类 unknown（渲染层保留上一帧，绝不当确认断开）。
      return {
        ok: false,
        error: error instanceof Error ? error.message : String(error),
        code: error instanceof TransportHealthzError ? error.code : 'unknown'
      } as const
    }
  })

  // ---- f39 W3（2026-11-06）：子树活动聚合查询 -----------------------------------------
  // renderer 终止入口 / nodeActivity 的唯一活动源；查询失败/超时 = fail-closed unknown，
  // 不伪造静默（不得把查询失败当 completed/inactive）。
  ipcMain.handle(
    AGENT_SESSION_STREAM_CLUSTER_SUBTREE_ACTIVITY,
    (_event, { sessionId }: { sessionId?: string }) => {
      if (typeof sessionId !== 'string' || sessionId.trim() === '') {
        // 非法入参：显式 unknown（fail-closed），不发起任何核/桥探测。
        return {
          sessionId: typeof sessionId === 'string' ? sessionId : '',
          active: true,
          runningRuns: [],
          runningSessionIds: [],
          activityUnknown: true,
          source: 'unknown' as const,
          observedAt: new Date().toISOString()
        } satisfies SubtreeActivity
      }
      return buildSubtreeActivityForSession(sessionId).catch((error) => {
        logger.warn('AgentSessionStream clusterSubtreeActivity failed (fallback unknown)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
        return {
          sessionId,
          active: true,
          runningRuns: [],
          runningSessionIds: [],
          activityUnknown: true,
          source: 'unknown' as const,
          observedAt: new Date().toISOString()
        } satisfies SubtreeActivity
      })
    }
  )

  // ---- f27 WP-D（2026-10-17，变更档 20261017_模块0_f27WP-D终止与上级留言.md）---------------
  // 集群树终止 + 上级留言——薄委托（载荷逐字段透传 → 动作段；返回值原样回传）。
  // **不做 catch 兜底**：越权（FORBIDDEN/MISSING_ACTOR）等拒绝必须经 IPC rejection
  // fail-loud 上抛至渲染层（hook 不吞；红线 = 拒绝反馈可行动且不静默）。
  ipcMain.handle(
    AGENT_SESSION_STREAM_CLUSTER_TERMINATE,
    async (
      _event,
      {
        sessionId,
        scope,
        actorSessionId,
        idempotencyKey,
        note,
        tags,
        reasonCode
      }: {
        sessionId: string
        scope: ClusterTerminateScope
        actorSessionId?: string
        idempotencyKey?: string
        note?: string | null
        tags?: string[]
        reasonCode?: string | null
      }
    ) => {
      // F702 面-E F2（add-only）：main 逐跳观测——recv/forward/done 的 epoch 戳与
      // 进程内区间时长；不改变控制流。own_ms = handler 入口→委托 bridge 前。
      const __f2Recv = Date.now()
      // R2-1：单步 terminate 的同帧可选键透传；无可选键时仍按旧 3 实参委托（向后兼容）。
      const hasOptions =
        idempotencyKey !== undefined || note !== undefined || tags !== undefined || reasonCode !== undefined
      const __f2Fwd = Date.now()
      const result = hasOptions
        ? await terminateClusterNode(sessionId, scope, actorSessionId, {
            ...(idempotencyKey !== undefined ? { idempotencyKey } : {}),
            ...(note !== undefined ? { note } : {}),
            ...(tags !== undefined ? { tags } : {}),
            ...(reasonCode !== undefined ? { reasonCode: reasonCode as ClusterTerminateOptions['reasonCode'] } : {})
          })
        : await terminateClusterNode(sessionId, scope, actorSessionId)
      const __f2Done = Date.now()
      try {
        logger.info('[eureka-timing] hop=main', {
          sessionId,
          recvEpochMs: __f2Recv,
          fwdEpochMs: __f2Fwd,
          ownMs: __f2Fwd - __f2Recv,
          totalMs: __f2Done - __f2Recv
        })
      } catch {
        /* 观测面异常不影响终止链路 */
      }
      // ???????????????????????useSessionChanged ??????
      // ??UI ? running??? idle?????????R5 ???????? #2??
      if (result.ok) {
        // ?????????????? SessionRelay ??????????? eureka ???
        let agentId = 'eureka'
        try {
          const relay =
            typeof sessionRelay.findByCherryId === 'function' ? sessionRelay.findByCherryId(sessionId) : null
          if (relay?.agentId) agentId = relay.agentId
        } catch {
          /* relay ???/????????? eureka ????????? */
        }
        broadcastSessionChanged(agentId, sessionId, true)
      }
      return result
    }
  )
  ipcMain.handle(
    AGENT_SESSION_STREAM_CLUSTER_SEND_PARENT_MESSAGE,
    (
      _event,
      { parentSessionId, text, actorSessionId }: { parentSessionId: string; text: string; actorSessionId?: string }
    ) => sendClusterParentMessage(parentSessionId, text, actorSessionId)
  )
}

export function broadcastSessionChanged(agentId: string, sessionId: string, headless?: boolean): void {
  const mainWindow = windowService.getMainWindow()
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send(IpcChannel.AgentSession_Changed, { agentId, sessionId, headless: !!headless })
  }
}

/**
 * F21 R17 D5（2026-10-11）：会话列表变更广播（列表刷新联动；轻量、无 fulfilled/headless
 * 副作用——与会话活动语义的 AgentSession_Changed 分离）。agentId 缺省/null = 全量刷新；
 * 定向（建行点）传 agentId = 仅该 agent 的列表实例重拉。
 */
export function broadcastSessionsListChanged(agentId?: string | null): void {
  const mainWindow = windowService.getMainWindow()
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send(IpcChannel.AgentSession_ListChanged, { agentId: agentId ?? null })
  }
}
