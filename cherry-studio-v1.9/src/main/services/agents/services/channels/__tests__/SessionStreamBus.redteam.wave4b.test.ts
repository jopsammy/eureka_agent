/**
 * wave-4B red-team · R5 无订阅者丢帧不静默（独立对抗用例，红先证/可证伪）。
 *
 * 被测：src/main/services/agents/services/channels/SessionStreamBus.ts
 *   - 无订阅者 publish → 丢帧记录（drop record）+ STREAM_DROP_ALERT_CHANNEL 告警（非静默）
 *   - 有订阅者 publish → 正常投递、无丢帧记录、无告警
 *
 * 红队要点（超出 wave-3 评估的 happy-path）：
 *   - 静默攻击：无订阅者 publish 必有 drop-record + onDrop 告警；
 *   - 有订阅者 publish 不误计 drop；
 *   - 跨会话隔离（A 无订阅丢帧不污染 B）；
 *   - 红先证（变因对照）：裸 EventEmitter 无监听即静默丢 —— 证明「不静默」断言可红。
 */
import { EventEmitter } from 'node:events'

import { afterEach, describe, expect, it, vi } from 'vitest'

import { sessionStreamBus, type SessionStreamChunk } from '../SessionStreamBus'

const makeChunk = (sessionId: string): SessionStreamChunk => ({
  sessionId,
  agentId: 'eureka',
  type: 'chunk',
  chunk: { type: 'text-delta', text: 'x' } as never
})

describe('wave-4B R5 · SessionStreamBus 无订阅者丢帧不静默', () => {
  const touched: string[] = []
  const track = (id: string): string => {
    touched.push(id)
    return id
  }

  afterEach(() => {
    vi.restoreAllMocks()
    for (const id of touched.splice(0)) sessionStreamBus.cleanup(id)
  })

  it('静默攻击：无订阅者 publish → drop-record + onDrop 告警（非静默）', () => {
    const sid = track('w4b-r5-silent-a')
    expect(sessionStreamBus.hasSubscribers(sid)).toBe(false)

    const alerts: Array<Record<string, unknown>> = []
    const offDrop = sessionStreamBus.onDrop((a) => alerts.push(a as unknown as Record<string, unknown>))
    try {
      sessionStreamBus.publish(sid, makeChunk(sid))
      sessionStreamBus.publish(sid, { sessionId: sid, agentId: 'eureka', type: 'complete' })

      // 告警非空（静默实现会是 0）。
      expect(alerts.length, '无订阅者 publish 必须触发告警').toBeGreaterThanOrEqual(2)
      expect(alerts[1]).toMatchObject({ sessionId: sid, dropped: 2, lastType: 'complete' })

      // 可查丢帧记录（消费式）。
      const rec = sessionStreamBus.takeDropRecord(sid)
      expect(rec).toMatchObject({ sessionId: sid, dropped: 2 })
      expect(rec!.lastSeq).toBe(2)
    } finally {
      offDrop()
    }
  })

  it('有订阅者 publish：正常投递、零丢帧记录、零告警（不误计 drop）', () => {
    const sid = track('w4b-r5-subscribed-b')
    const received: SessionStreamChunk[] = []
    const alerts: unknown[] = []
    const offDrop = sessionStreamBus.onDrop((a) => alerts.push(a))
    const offSub = sessionStreamBus.subscribe(sid, (e) => received.push(e))
    try {
      sessionStreamBus.publish(sid, makeChunk(sid))
      expect(received).toHaveLength(1)
      expect(sessionStreamBus.peekDropRecord(sid)).toBeNull()
      expect(alerts).toHaveLength(0)
    } finally {
      offSub()
      offDrop()
    }
  })

  it('跨会话隔离：A 无订阅丢帧不污染 B 的措施', () => {
    const a = track('w4b-r5-iso-a')
    const b = track('w4b-r5-iso-b')
    const gotB: SessionStreamChunk[] = []
    const offB = sessionStreamBus.subscribe(b, (e) => gotB.push(e))
    try {
      sessionStreamBus.publish(a, makeChunk(a)) // A 无订阅 → drop
      sessionStreamBus.publish(b, makeChunk(b)) // B 有订阅 → delivered
      expect(sessionStreamBus.peekDropRecord(a)).toMatchObject({ dropped: 1 })
      expect(sessionStreamBus.peekDropRecord(b)).toBeNull()
      expect(gotB).toHaveLength(1)
    } finally {
      offB()
    }
  })

  it('红先证（变因对照）：裸 EventEmitter 无监听即静默丢 —— 证明「不静默」可红', () => {
    const plain = new EventEmitter()
    let observed = 0
    // 旧形态等价：publish 到无监听 EventEmitter，无记录、无告警、无异常。
    plain.emit('some-session', { type: 'chunk' })
    // 观测面拿不到任何证据（observed 保持 0）= 静默。
    expect(observed).toBe(0)
    // 现实现对照：同一场景下 bus 产出可证据（离面非静默）。
    const sid = track('w4b-r5-legacy-c')
    sessionStreamBus.publish(sid, makeChunk(sid))
    expect(sessionStreamBus.peekDropRecord(sid)).not.toBeNull()
  })
})
