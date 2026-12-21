// F02 round 8 P1-a：会话帧投递顺序——terminal 帧优先 + text-delta 合并（16ms 合帧）。
// 判据（按 F02 R8 P1-a）：
//   - terminal 帧先于此前已排队的 text-delta 送达；
//   - 普通非 delta（complete/error/user-message/raw 非 terminal）先冲刷 pending delta 再发送；
//   - 安全连续的 text-delta 合并（同会话/agent + 同 id（undefined 相等）+ 无额外键）；
//   - 回滚：EUREKA_STREAM_DELTA_FLUSH_MS=0 关闭队列；EUREKA_STREAM_TERMINAL_PRIORITY=off 关闭优先；
//   - 队列上限触顶立即冲刷（有界，不无界增长）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { SessionStreamChunk } from '../SessionStreamBus'
import {
  createSessionStreamDelivery,
  isTerminalFrameChunk,
  isTextDeltaChunk,
  mergeTextDeltaChunks
} from '../sessionStreamDelivery'

type RawChunk = { type: string; [key: string]: unknown }

const textDelta = (
  sessionId: string,
  text: string,
  id?: string,
  extra: Record<string, unknown> = {}
): SessionStreamChunk =>
  ({
    sessionId,
    agentId: 'eureka',
    type: 'chunk',
    chunk: { type: 'text-delta', ...(id === undefined ? {} : { id }), text, ...extra }
  }) as unknown as SessionStreamChunk

const terminal = (sessionId: string): SessionStreamChunk =>
  ({
    sessionId,
    agentId: 'eureka',
    type: 'chunk',
    chunk: { type: 'raw', rawValue: { type: 'subagent-terminal', childSessionId: 'c1' } }
  }) as unknown as SessionStreamChunk

const complete = (sessionId: string): SessionStreamChunk => ({ sessionId, agentId: 'eureka', type: 'complete' })

const tag = (chunk: SessionStreamChunk): string => {
  if (isTerminalFrameChunk(chunk)) return 'terminal'
  if (isTextDeltaChunk(chunk)) return `delta:${(chunk.chunk as unknown as RawChunk).text as string}`
  return chunk.type
}

const sentTags = (sent: SessionStreamChunk[]): string[] => sent.map(tag)

describe('F02 R8 P1-a sessionStreamDelivery', () => {
  const originalFlushMs = process.env.EUREKA_STREAM_DELTA_FLUSH_MS
  const originalPriority = process.env.EUREKA_STREAM_TERMINAL_PRIORITY

  beforeEach(() => {
    vi.useFakeTimers()
    delete process.env.EUREKA_STREAM_DELTA_FLUSH_MS
    delete process.env.EUREKA_STREAM_TERMINAL_PRIORITY
  })

  afterEach(() => {
    vi.useRealTimers()
    if (originalFlushMs === undefined) delete process.env.EUREKA_STREAM_DELTA_FLUSH_MS
    else process.env.EUREKA_STREAM_DELTA_FLUSH_MS = originalFlushMs
    if (originalPriority === undefined) delete process.env.EUREKA_STREAM_TERMINAL_PRIORITY
    else process.env.EUREKA_STREAM_TERMINAL_PRIORITY = originalPriority
  })

  it('terminal 帧先于此前已排队的 text-delta 送达', () => {
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) }, { flushMs: 16 })

    delivery.dispatch(textDelta('s1', 'hello'))
    expect(sent).toHaveLength(0)

    delivery.dispatch(terminal('s1'))
    expect(sentTags(sent)).toEqual(['terminal', 'delta:hello'])
    delivery.dispose()
  })

  it('普通非 delta 先冲刷 pending delta 再发送（顺序保持）', () => {
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) }, { flushMs: 16 })

    delivery.dispatch(textDelta('s1', 'a'))
    delivery.dispatch(complete('s1'))
    expect(sentTags(sent)).toEqual(['delta:a', 'complete'])
    delivery.dispose()
  })

  it('安全连续的 text-delta 合并，减少 send 次数', () => {
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) }, { flushMs: 16 })

    delivery.dispatch(textDelta('s1', 'a'))
    delivery.dispatch(textDelta('s1', 'b'))
    delivery.dispatch(textDelta('s1', 'c'))
    delivery.flush('s1')

    expect(sent).toHaveLength(1)
    expect(sentTags(sent)).toEqual(['delta:abc'])
    delivery.dispose()
  })

  it('合并不越过安全边界：额外键 / 不同 id / 不同会话 / 非 delta 一律分开', () => {
    const extraKey = mergeTextDeltaChunks([
      textDelta('s1', 'a'),
      textDelta('s1', 'b', undefined, { providerMetadata: { x: 1 } })
    ])
    expect(extraKey).toHaveLength(2)

    const differentId = mergeTextDeltaChunks([textDelta('s1', 'a', 'x'), textDelta('s1', 'b', 'y')])
    expect(differentId).toHaveLength(2)

    const sameUndefinedId = mergeTextDeltaChunks([textDelta('s1', 'a'), textDelta('s1', 'b')])
    expect(sameUndefinedId).toHaveLength(1)

    const sameId = mergeTextDeltaChunks([textDelta('s1', 'a', 'x'), textDelta('s1', 'b', 'x')])
    expect(sameId).toHaveLength(1)

    const differentSession = mergeTextDeltaChunks([textDelta('s1', 'a'), textDelta('s2', 'b')])
    expect(differentSession).toHaveLength(2)

    const nonDelta = mergeTextDeltaChunks([textDelta('s1', 'a'), complete('s1')])
    expect(nonDelta).toHaveLength(2)
  })

  it('EUREKA_STREAM_DELTA_FLUSH_MS=0 关闭队列：delta 立即送达', () => {
    process.env.EUREKA_STREAM_DELTA_FLUSH_MS = '0'
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) })

    delivery.dispatch(textDelta('s1', 'a'))
    delivery.dispatch(textDelta('s1', 'b'))
    expect(sentTags(sent)).toEqual(['delta:a', 'delta:b'])
    delivery.dispose()
  })

  it('EUREKA_STREAM_TERMINAL_PRIORITY=off：回退普通顺序（先冲刷 delta 再送 terminal）', () => {
    process.env.EUREKA_STREAM_TERMINAL_PRIORITY = 'off'
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) }, { flushMs: 16 })

    delivery.dispatch(textDelta('s1', 'a'))
    delivery.dispatch(terminal('s1'))
    expect(sentTags(sent)).toEqual(['delta:a', 'terminal'])
    delivery.dispose()
  })

  it('队列上限触顶立即冲刷（有界，不无界增长）', () => {
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery(
      { send: (chunk) => sent.push(chunk) },
      { flushMs: 16, maxPendingChunks: 3 }
    )

    delivery.dispatch(textDelta('s1', 'a'))
    delivery.dispatch(textDelta('s1', 'b'))
    expect(sent).toHaveLength(0)
    delivery.dispatch(textDelta('s1', 'c'))
    expect(sentTags(sent)).toEqual(['delta:abc'])
    delivery.dispose()
  })

  it('定时器到期自动冲刷 pending delta', () => {
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) }, { flushMs: 16 })

    delivery.dispatch(textDelta('s1', 'a'))
    vi.advanceTimersByTime(16)
    expect(sentTags(sent)).toEqual(['delta:a'])
    delivery.dispose()
  })

  it('flushAll 冲刷所有会话，dispose 后不再投递', () => {
    const sent: SessionStreamChunk[] = []
    const delivery = createSessionStreamDelivery({ send: (chunk) => sent.push(chunk) }, { flushMs: 16 })

    delivery.dispatch(textDelta('s1', 'a'))
    delivery.dispatch(textDelta('s2', 'b'))
    delivery.flushAll()
    expect(sentTags(sent)).toEqual(['delta:a', 'delta:b'])

    delivery.dispose()
    delivery.dispatch(textDelta('s1', 'z'))
    expect(sentTags(sent)).toEqual(['delta:a', 'delta:b'])
  })
})
