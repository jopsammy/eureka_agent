/**
 * F02-R9 H6：terminal 专用优先通道（renderer 侧）。
 *
 * 主进程 `sessionStreamDelivery` 在真实终态帧到达时优先走独立 IPC 通道
 * `agent-session-stream:terminal-frame`（从普通 chunk 流队列剥离）；本模块：
 * - **全局单订阅**（页面生命周期内只注册一次 `onTerminalFrame`），按 `sessionId` 扇出；
 * - 能力握手：注册后 `setTerminalFrameChannel(true)`；`enabled=false` ⇒ 主进程回退 chunk 通道；
 * - **幂等**：以 `frameId || child|terminal|atMs` 去重（重复投递零重复处理）；
 * - **失败回退**：API 缺失 / 握手失败 ⇒ 不注册，主进程继续走既有 chunk 通道（帧不丢）。
 *
 * 只处理真实终态帧（`subagent-terminal`），不合成、不推测（F6 语义保留）。
 */
const FLAG_KEY = '__eureka_terminal_dedicated_channel'
const DEDUP_LIMIT = 512

export interface TerminalFrameEnvelope {
  sessionId: string
  agentId: string
  type: string
  chunk?: unknown
}

type TerminalHandler = (raw: unknown) => void

const handlersBySession = new Map<string, Set<TerminalHandler>>()
const seenFrameKeys = new Set<string>()
const seenFrameOrder: string[] = []
let initialized = false

function frameKeyOf(rawValue: unknown): string | null {
  if (!rawValue || typeof rawValue !== 'object') return null
  const record = rawValue as { frameId?: unknown; childSessionId?: unknown; terminal?: unknown; atMs?: unknown }
  if (typeof record.frameId === 'string' && record.frameId !== '') return `f:${record.frameId}`
  if (typeof record.childSessionId !== 'string' || record.childSessionId === '') return null
  return `k:${record.childSessionId}|${String(record.terminal)}|${String(record.atMs)}`
}

/** 已处理过 ⇒ true（幂等：同一终态帧只处理一次）。 */
export function shouldProcessTerminalFrame(rawValue: unknown): boolean {
  const key = frameKeyOf(rawValue)
  if (key === null) return true
  if (seenFrameKeys.has(key)) return false
  seenFrameKeys.add(key)
  seenFrameOrder.push(key)
  if (seenFrameOrder.length > DEDUP_LIMIT) {
    const evicted = seenFrameOrder.shift()
    if (evicted) seenFrameKeys.delete(evicted)
  }
  return true
}

export function isTerminalDedicatedChannelEnabled(): boolean {
  const g = globalThis as unknown as Record<string, unknown>
  if (g[FLAG_KEY] === false) return false
  if (g[FLAG_KEY] === true) return true
  // 默认 OFF（R9 A/B 定案：专用通道未取得统计显著收益；帧→renderer 的真实瓶颈是
  // renderer 主线程可用性，不是 chunk 队列）。保留 opt-in 作为重 backlog 应急杠杆。
  return false
}

export function setTerminalDedicatedChannelEnabled(enabled: boolean): void {
  const g = globalThis as unknown as Record<string, unknown>
  g[FLAG_KEY] = enabled
  try {
    void window.api?.agentSessionStream?.setTerminalFrameChannel?.(enabled)
  } catch {
    // 握手失败：主进程保持/回退 chunk 通道（帧不丢）。
  }
}

/**
 * 全局单订阅初始化（幂等）。返回 false = 专用通道不可用（旧 preload），
 * 调用方无需额外处理——主进程未获握手会走既有 chunk 通道。
 */
export function initTerminalFrameChannel(): boolean {
  if (initialized) return true
  const api = window.api?.agentSessionStream
  if (!api || typeof api.onTerminalFrame !== 'function') return false
  initialized = true
  api.onTerminalFrame((envelope) => {
    const sessionId = typeof envelope?.sessionId === 'string' ? envelope.sessionId : ''
    if (!sessionId) return
    const rawValue = (envelope.chunk as { rawValue?: unknown } | undefined)?.rawValue
    if (!shouldProcessTerminalFrame(rawValue)) return
    const handlers = handlersBySession.get(sessionId)
    if (!handlers) return
    for (const handler of handlers) {
      try {
        handler(rawValue)
      } catch {
        // 单个消费者异常不得中断其它会话/其它订阅者。
      }
    }
  })
  try {
    void api.setTerminalFrameChannel?.(isTerminalDedicatedChannelEnabled())
  } catch {
    // 握手失败 ⇒ 主进程不置位，帧走 chunk 通道。
  }
  return true
}

/** 订阅指定会话的终态帧（返回退订）。 */
export function subscribeTerminalFrame(sessionId: string, handler: TerminalHandler): () => void {
  initTerminalFrameChannel()
  const set = handlersBySession.get(sessionId) ?? new Set<TerminalHandler>()
  set.add(handler)
  handlersBySession.set(sessionId, set)
  return () => {
    set.delete(handler)
    if (set.size === 0) handlersBySession.delete(sessionId)
  }
}

/** 测试隔离：清空去重与订阅（不进产品路径）。 */
export function __resetTerminalFrameChannelForTest(): void {
  handlersBySession.clear()
  seenFrameKeys.clear()
  seenFrameOrder.length = 0
  initialized = false
}
