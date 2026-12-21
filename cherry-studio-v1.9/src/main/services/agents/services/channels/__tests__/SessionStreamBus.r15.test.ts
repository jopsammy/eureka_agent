// F21 R15 lane R15BC（2026-10-11）：SessionStreamBus 无订阅者丢帧**不得静默**——丢帧记录 /
// 告警频道 / 消费式 takeDropRecord（C 案主因侧红先证）。
//
// 变更档：.trae/documents/20261011_模块8_R15BC_主进程渲染链与扫描环修复.md
// 依据：test_reports/f21/r15/m2/REPORT.md §三 主因环——视图卸载 → bus 订阅者归零 →
//   publish 对「无订阅者」帧直接丢弃（无缓冲无回放无信号）；15:49:43~49 实测对主会话
//   累计丢弃 >1000 帧（`stream chunk dropped: no subscriber`）→ 尾部永久缺席 store/DOM。
//
// 红先证（改前形态）：takeDropRecord / peekDropRecord / onDrop 不存在（TypeError）；
//   丢帧后无任何可查信号、无告警。修复后：丢帧全量记录（dropped/首末时刻/最后序号/类型）
//   + 告警可订阅 + 消费式读取（供渲染层重挂载强拉核快照）。

import { afterEach, describe, expect, it, vi } from 'vitest'

import { STREAM_DROP_ALERT_CHANNEL, sessionStreamBus, type SessionStreamChunk } from '../SessionStreamBus'

const makeChunk = (sessionId: string): SessionStreamChunk => ({
  sessionId,
  agentId: 'eureka',
  type: 'chunk',
  chunk: { type: 'text-delta', text: 'x' } as never
})

describe('R15 C 案：bus 无订阅者丢帧不静默（丢帧记录 + 告警 + 消费式读取）', () => {
  const touched: string[] = []
  const track = (id: string): string => {
    touched.push(id)
    return id
  }

  afterEach(() => {
    vi.restoreAllMocks()
    for (const id of touched.splice(0)) sessionStreamBus.cleanup(id)
  })

  it('RED→GREEN 主断言：无订阅者 publish 产生可查丢帧记录（计数/序号/首末时刻/类型）', () => {
    const sid = track('r15-drop-a')
    expect(sessionStreamBus.hasSubscribers(sid)).toBe(false)

    sessionStreamBus.publish(sid, makeChunk(sid))
    sessionStreamBus.publish(sid, makeChunk(sid))
    sessionStreamBus.publish(sid, { sessionId: sid, agentId: 'eureka', type: 'complete' })

    const rec = sessionStreamBus.takeDropRecord(sid)
    expect(rec).toMatchObject({
      sessionId: sid,
      dropped: 3,
      lastSeq: 3,
      lastType: 'complete'
    })
    expect(rec!.firstDroppedAtMs).toBeGreaterThan(0)
    expect(rec!.lastDroppedAtMs).toBeGreaterThanOrEqual(rec!.firstDroppedAtMs)
  })

  it('peek 只读不清、take 读后清：清除后再丢帧序号继续单调递增', () => {
    const sid = track('r15-drop-b')
    sessionStreamBus.publish(sid, makeChunk(sid))
    sessionStreamBus.publish(sid, makeChunk(sid))

    expect(sessionStreamBus.peekDropRecord(sid)).toMatchObject({ sessionId: sid, dropped: 2, lastSeq: 2 })
    expect(sessionStreamBus.peekDropRecord(sid)).toMatchObject({ sessionId: sid, dropped: 2, lastSeq: 2 })

    const taken = sessionStreamBus.takeDropRecord(sid)
    expect(taken).toMatchObject({ dropped: 2, lastSeq: 2 })
    expect(sessionStreamBus.peekDropRecord(sid)).toBeNull()

    sessionStreamBus.publish(sid, makeChunk(sid))
    expect(sessionStreamBus.takeDropRecord(sid)).toMatchObject({ dropped: 1, lastSeq: 3 })
  })

  it('有订阅者：帧实达、零丢帧记录、零告警', () => {
    const sid = track('r15-drop-c')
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

  it('丢帧告警可订阅：载荷与最终记录一致（含最后序号），供渲染层实时消费', () => {
    const sid = track('r15-drop-d')
    const alerts: Array<Record<string, unknown>> = []
    const offDrop = sessionStreamBus.onDrop((a) => alerts.push(a as unknown as Record<string, unknown>))
    try {
      sessionStreamBus.publish(sid, makeChunk(sid))
      sessionStreamBus.publish(sid, makeChunk(sid))
      expect(alerts).toHaveLength(2)
      expect(alerts[1]).toMatchObject({ sessionId: sid, dropped: 2, lastSeq: 2, lastType: 'chunk' })
      // 频道常量导出（供 sessionStreamIpc / 渲染层一跳可达）
      expect(typeof STREAM_DROP_ALERT_CHANNEL).toBe('string')
    } finally {
      offDrop()
    }
  })

  it('cleanup 幂等清理：丢帧记录随会话清理，不跨会话串扰', () => {
    const sid = track('r15-drop-e')
    sessionStreamBus.publish(sid, makeChunk(sid))
    expect(sessionStreamBus.peekDropRecord(sid)).not.toBeNull()
    sessionStreamBus.cleanup(sid)
    expect(sessionStreamBus.peekDropRecord(sid)).toBeNull()
    // 另一会话的记录不受影响
    const other = track('r15-drop-f')
    sessionStreamBus.publish(other, makeChunk(other))
    expect(sessionStreamBus.peekDropRecord(other)).toMatchObject({ sessionId: other, dropped: 1 })
  })
})
