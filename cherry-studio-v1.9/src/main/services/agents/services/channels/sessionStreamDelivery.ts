import type { SessionStreamChunk } from './SessionStreamBus'

export const DEFAULT_STREAM_DELTA_FLUSH_MS = 16
export const DEFAULT_MAX_PENDING_CHUNKS = 2000

const STREAM_DELTA_FLUSH_MS_ENV = 'EUREKA_STREAM_DELTA_FLUSH_MS'
const STREAM_TERMINAL_PRIORITY_ENV = 'EUREKA_STREAM_TERMINAL_PRIORITY'
const TERMINAL_FRAME_TYPE = 'subagent-terminal'
const TEXT_DELTA_ALLOWED_KEYS = new Set(['type', 'id', 'text'])

type TextDeltaPart = { type: 'text-delta'; id?: string; text: string }

export function isTextDeltaChunk(chunk: SessionStreamChunk): boolean {
  return chunk.type === 'chunk' && Boolean(chunk.chunk) && chunk.chunk?.type === 'text-delta'
}

export function isTerminalFrameChunk(chunk: SessionStreamChunk): boolean {
  if (chunk.type !== 'chunk' || !chunk.chunk) return false
  const rawValue = (chunk.chunk as { rawValue?: { type?: unknown } }).rawValue
  return rawValue?.type === TERMINAL_FRAME_TYPE
}

function asMergeableTextDelta(part: unknown): TextDeltaPart | null {
  if (!part || typeof part !== 'object') return null
  const record = part as Record<string, unknown>
  if (record.type !== 'text-delta' || typeof record.text !== 'string') return null
  for (const key of Object.keys(record)) {
    if (!TEXT_DELTA_ALLOWED_KEYS.has(key)) return null
  }
  return record as unknown as TextDeltaPart
}

function canMergeChunks(prev: SessionStreamChunk, next: SessionStreamChunk): boolean {
  if (prev.sessionId !== next.sessionId || prev.agentId !== next.agentId) return false
  const prevPart = asMergeableTextDelta(prev.chunk)
  const nextPart = asMergeableTextDelta(next.chunk)
  if (!prevPart || !nextPart) return false
  return prevPart.id === nextPart.id
}

export function mergeTextDeltaChunks(chunks: SessionStreamChunk[]): SessionStreamChunk[] {
  const merged: SessionStreamChunk[] = []
  for (const chunk of chunks) {
    const last = merged[merged.length - 1]
    if (last && canMergeChunks(last, chunk)) {
      const lastPart = last.chunk as unknown as TextDeltaPart
      const part = chunk.chunk as unknown as TextDeltaPart
      merged[merged.length - 1] = {
        ...last,
        chunk: { ...(last.chunk as object), text: lastPart.text + part.text } as SessionStreamChunk['chunk']
      }
    } else {
      merged.push(chunk)
    }
  }
  return merged
}

export interface SessionStreamDeliverySender {
  send: (chunk: SessionStreamChunk) => void
}

export interface SessionStreamDeliveryTimers {
  setTimeout: (callback: () => void, delayMs: number) => unknown
  clearTimeout: (handle: unknown) => void
}

export interface SessionStreamDeliveryOptions {
  flushMs?: number
  maxPendingChunks?: number
  terminalPriority?: boolean
  timers?: SessionStreamDeliveryTimers
  /**
   * F02-R9 H6：terminal 专用优先通道发送器（主→renderer 独立 IPC 通道）。
   * 返回 true = 已由专用通道送达；false/缺省 = 回退普通 chunk 通道（能力未握手 /
   * 发送失败 / 测试未注入）。terminal 帧仍只在真实终态产生（F6 语义不变）。
   */
  sendTerminal?: (chunk: SessionStreamChunk) => boolean
}

export interface SessionStreamDelivery {
  dispatch: (chunk: SessionStreamChunk) => void
  flush: (sessionId: string) => void
  flushAll: () => void
  pendingCount: (sessionId: string) => number
  dispose: () => void
}

const defaultTimers: SessionStreamDeliveryTimers = {
  setTimeout: (callback, delayMs) => setTimeout(callback, delayMs),
  clearTimeout: (handle) => clearTimeout(handle as ReturnType<typeof setTimeout>)
}

function readEnvNumber(name: string): number | null {
  const raw = process.env[name]
  if (raw === undefined || raw.trim() === '') return null
  const parsed = Number(raw)
  return Number.isFinite(parsed) ? parsed : null
}

function resolveFlushMs(override?: number): number {
  if (override !== undefined) return override > 0 ? override : 0
  const fromEnv = readEnvNumber(STREAM_DELTA_FLUSH_MS_ENV)
  if (fromEnv === null) return DEFAULT_STREAM_DELTA_FLUSH_MS
  return fromEnv > 0 ? fromEnv : 0
}

function resolveTerminalPriority(override?: boolean): boolean {
  if (override !== undefined) return override
  return process.env[STREAM_TERMINAL_PRIORITY_ENV] !== 'off'
}

/** 专用通道发送器的异常隔离：抛错等同未送达 ⇒ 调用方回退普通通道。 */
function safeSendTerminal(
  sendTerminal: (chunk: SessionStreamChunk) => boolean,
  chunk: SessionStreamChunk
): boolean {
  try {
    return sendTerminal(chunk) === true
  } catch {
    return false
  }
}

export function createSessionStreamDelivery(
  sender: SessionStreamDeliverySender,
  options: SessionStreamDeliveryOptions = {}
): SessionStreamDelivery {
  const flushMs = resolveFlushMs(options.flushMs)
  const maxPendingChunks = Math.max(1, options.maxPendingChunks ?? DEFAULT_MAX_PENDING_CHUNKS)
  const terminalPriority = resolveTerminalPriority(options.terminalPriority)
  const sendTerminal = options.sendTerminal
  const timers = options.timers ?? defaultTimers

  const pendingBySession = new Map<string, SessionStreamChunk[]>()
  const timerBySession = new Map<string, unknown>()
  let disposed = false

  const clearSessionTimer = (sessionId: string): void => {
    const handle = timerBySession.get(sessionId)
    if (handle === undefined) return
    timerBySession.delete(sessionId)
    timers.clearTimeout(handle)
  }

  const flush = (sessionId: string): void => {
    clearSessionTimer(sessionId)
    const pending = pendingBySession.get(sessionId)
    if (!pending || pending.length === 0) {
      pendingBySession.delete(sessionId)
      return
    }
    pendingBySession.delete(sessionId)
    for (const chunk of mergeTextDeltaChunks(pending)) sender.send(chunk)
  }

  const scheduleFlush = (sessionId: string): void => {
    if (timerBySession.has(sessionId)) return
    const handle = timers.setTimeout(() => {
      timerBySession.delete(sessionId)
      flush(sessionId)
    }, flushMs)
    timerBySession.set(sessionId, handle)
  }

  const enqueueDelta = (sessionId: string, chunk: SessionStreamChunk): void => {
    const pending = pendingBySession.get(sessionId) ?? []
    pending.push(chunk)
    pendingBySession.set(sessionId, pending)
    if (pending.length >= maxPendingChunks) {
      flush(sessionId)
      return
    }
    scheduleFlush(sessionId)
  }

  const dispatch = (chunk: SessionStreamChunk): void => {
    if (disposed) return
    const sessionId = chunk.sessionId

    if (isTerminalFrameChunk(chunk)) {
      if (terminalPriority) {
        // F02-R9 H6：优先走 terminal 专用通道（若已握手），否则回退普通 chunk 通道。
        // F6 真实终态优先语义不变：只有真实终态帧走此分支，且先于该会话 pending delta 发送。
        const handled = sendTerminal ? safeSendTerminal(sendTerminal, chunk) : false
        if (!handled) sender.send(chunk)
        flush(sessionId)
      } else {
        flush(sessionId)
        sender.send(chunk)
      }
      return
    }

    if (isTextDeltaChunk(chunk) && flushMs > 0) {
      enqueueDelta(sessionId, chunk)
      return
    }

    flush(sessionId)
    sender.send(chunk)
  }

  const flushAll = (): void => {
    const sessionIds = new Set<string>([...pendingBySession.keys(), ...timerBySession.keys()])
    for (const sessionId of sessionIds) flush(sessionId)
  }

  const dispose = (): void => {
    for (const handle of timerBySession.values()) timers.clearTimeout(handle)
    timerBySession.clear()
    pendingBySession.clear()
    disposed = true
  }

  return {
    dispatch,
    flush,
    flushAll,
    pendingCount: (sessionId) => pendingBySession.get(sessionId)?.length ?? 0,
    dispose
  }
}
