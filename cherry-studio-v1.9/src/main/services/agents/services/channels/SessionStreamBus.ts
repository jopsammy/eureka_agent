import { EventEmitter } from 'node:events'

import { loggerService } from '@logger'
import type { TextStreamPart } from 'ai'

const logger = loggerService.withContext('SessionStreamBus')

/**
 * F17 R5 / M1（2026-10-06）：全局连接态频道键（GES 断/回边沿的广播通道）。
 * 会话无关（一条 GES 连接服务所有会话）——帧经 sessionStreamIpc 透传渲染层
 * （恢复协调器触发源）；非 public 契约（cherry 内部总线）。
 */
export const GLOBAL_STREAM_CHANNEL = '$global'

/**
 * R15 C 案（2026-10-11，变更档 20261011_模块8_R15BC_主进程渲染链与扫描环修复.md）：
 * 无订阅者丢帧**告警频道**——publish 对无订阅者帧不再静默丢弃：记录丢帧范围并广播本
 * 频道（`onDrop` 为其类型化订阅口）。依据 m2：视图卸载 → 订阅者归零 → 15:49:43~49
 * 主会话 >1000 帧被静默丢弃（`stream chunk dropped: no subscriber`）→ 尾部永久缺席
 * store/DOM。消费面：in-process dirty 镜像（EurekaAgentService）与渲染层重挂载强拉。
 */
export const STREAM_DROP_ALERT_CHANNEL = '$stream-drop-alert'

export type SessionStreamChunk = {
  sessionId: string
  agentId: string
  type: 'user-message' | 'chunk' | 'complete' | 'error' | 'connection-state'
  chunk?: TextStreamPart<Record<string, any>>
  userMessage?: {
    chatId: string
    userId: string
    userName: string
    text: string
    images?: Array<{ data: string; media_type: string }>
  }
  error?: { message: string }
  /** F17 R5 / M1：type='connection-state' 载荷（GES 连接态边沿 {connected, atMs}）。 */
  connection?: { connected: boolean; atMs: number }
}

/**
 * R15 C 案：无订阅者丢帧的**会话级范围记录**（不静默——原实现仅 droppedChunks 计数 +
 * debug 日志，无任何可查信号/无 dirty 置位）。
 * 供渲染层重挂载时判定「离开期间丢过帧 ⇒ 强拉核快照」（takeDropRecord 消费式读取）。
 */
export interface SessionStreamDropRecord {
  sessionId: string
  /** 自上次 takeDropRecord 消费（或会话 cleanup）以来累计丢弃帧数。 */
  dropped: number
  firstDroppedAtMs: number
  lastDroppedAtMs: number
  /** 最后丢弃帧的会话内单调序号（publish 逐帧递增，含已送达帧——用于丢帧范围定位）。 */
  lastSeq: number
  lastType: SessionStreamChunk['type']
}

/** 丢帧告警载荷 = 丢帧记录快照（每帧新的不可变对象）。 */
export type SessionStreamDropAlert = SessionStreamDropRecord

class SessionStreamBus extends EventEmitter {
  private static instance: SessionStreamBus | null = null

  /** R15 C 案：每会话单调帧序号（publish 每次递增；cleanup 清理）——丢帧范围定位。 */
  private readonly seqBySession = new Map<string, number>()

  /** R15 C 案：无订阅者丢帧记录（原 F-F 计数 `droppedChunks` 升级为范围记录，不静默）。
   * 保留至被 takeDropRecord 消费或会话 cleanup；有界 = 会话数（cap 由会话生命周期决定）。 */
  private readonly dropRecords = new Map<string, SessionStreamDropRecord>()

  static getInstance(): SessionStreamBus {
    if (!SessionStreamBus.instance) {
      SessionStreamBus.instance = new SessionStreamBus()
    }
    return SessionStreamBus.instance
  }

  publish(sessionId: string, event: SessionStreamChunk): void {
    // #region debug-point u6-question-card-lost
    if (event.type === 'chunk' && (event.chunk as { type?: string } | undefined)?.type === 'eureka-u6-signal') {
      logger.info('[DBG-U6] bus publish u6 chunk', { sessionId, listeners: this.listenerCount(sessionId) })
    }
    // #endregion
    const seq = (this.seqBySession.get(sessionId) ?? 0) + 1
    this.seqBySession.set(sessionId, seq)
    if (this.listenerCount(sessionId) === 0) {
      // R15 C 案：丢帧不静默——记录范围（计数/首末时刻/最后序号/类型）+ warn + 广播告警
      // （原实现仅计数 + debug（1/200 节流），对渲染层零信号 ⇒ m2 尾部丢失主因）。
      const now = Date.now()
      const prev = this.dropRecords.get(sessionId)
      const record: SessionStreamDropRecord = prev
        ? { ...prev, dropped: prev.dropped + 1, lastDroppedAtMs: now, lastSeq: seq, lastType: event.type }
        : {
            sessionId,
            dropped: 1,
            firstDroppedAtMs: now,
            lastDroppedAtMs: now,
            lastSeq: seq,
            lastType: event.type
          }
      this.dropRecords.set(sessionId, record)
      if (record.dropped === 1 || record.dropped % 200 === 0) {
        logger.warn('stream chunk dropped: no subscriber', {
          sessionId,
          dropped: record.dropped,
          seq,
          type: event.type
        })
      }
      this.emit(STREAM_DROP_ALERT_CHANNEL, record)
      return
    }
    this.emit(sessionId, event)
  }

  subscribe(sessionId: string, listener: (event: SessionStreamChunk) => void): () => void {
    this.on(sessionId, listener)
    return () => this.removeListener(sessionId, listener)
  }

  /** R15 C 案：丢帧告警订阅（in-process；载荷 = SessionStreamDropRecord 快照）。
   * 返回退订句柄。EurekaAgentService 以此镜像 relay.dirty（跨层信号）。 */
  onDrop(listener: (alert: SessionStreamDropAlert) => void): () => void {
    this.on(STREAM_DROP_ALERT_CHANNEL, listener)
    return () => this.removeListener(STREAM_DROP_ALERT_CHANNEL, listener)
  }

  /** R15 C 案：丢帧记录**只读**查询（不清——诊断/观测；消费式读取用 takeDropRecord）。 */
  peekDropRecord(sessionId: string): SessionStreamDropRecord | null {
    return this.dropRecords.get(sessionId) ?? null
  }

  /** R15 C 案：丢帧记录**消费式**读取（读后清）——渲染层重挂载决定强拉核快照前调用；
   * 非 null = 离开期间发生过丢帧（载荷含 dropped/lastSeq/首末时刻）。 */
  takeDropRecord(sessionId: string): SessionStreamDropRecord | null {
    const record = this.dropRecords.get(sessionId) ?? null
    if (record) this.dropRecords.delete(sessionId)
    return record
  }

  hasSubscribers(sessionId: string): boolean {
    return this.listenerCount(sessionId) > 0
  }

  cleanup(sessionId: string): void {
    this.seqBySession.delete(sessionId)
    this.dropRecords.delete(sessionId)
    this.removeAllListeners(sessionId)
  }
}

export const sessionStreamBus = SessionStreamBus.getInstance()
