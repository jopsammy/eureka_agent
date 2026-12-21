/**
 * R17-NOTIFY：终态窗口事件同帧合并派发回归（红先证两跑制）。
 *
 * 钉：
 * ① 入队不立即派发（同一宏任务内多事件合并）；
 * ② flush 后按 FIFO 原序到达（不丢、不重排）；
 * ③ `eureka:cluster-terminal` 与 `eureka:session-terminal` 同批派发；
 * ④ `__eureka_terminal_event_batch=false` ⇒ 逐字同步派发（回滚臂）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  __flushTerminalEventsForTests,
  __pendingTerminalEventCountForTests,
  __resetTerminalEventQueueForTests,
  enqueueTerminalEvent,
  flushTerminalEvents
} from '../terminalEventQueue'

const received: Array<{ name: string; detail: unknown }> = []

const record = (event: Event): void => {
  const custom = event as CustomEvent<{ id?: string }>
  received.push({ name: event.type, detail: custom.detail })
}

beforeEach(() => {
  __resetTerminalEventQueueForTests()
  delete (globalThis as Record<string, unknown>).__eureka_terminal_event_batch
  received.length = 0
  window.addEventListener('eureka:cluster-terminal', record)
  window.addEventListener('eureka:session-terminal', record)
})

afterEach(() => {
  window.removeEventListener('eureka:cluster-terminal', record)
  window.removeEventListener('eureka:session-terminal', record)
  __resetTerminalEventQueueForTests()
  delete (globalThis as Record<string, unknown>).__eureka_terminal_event_batch
  vi.restoreAllMocks()
})

describe('R17 终态事件合帧派发', () => {
  it('同批多事件在 flush 前不派发，flush 后按 FIFO 原序到达', () => {
    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'b' })
    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'a' })
    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'root' })

    // 红先证锚点：若实现退回同步派发，此处会是 3（AssertionError）。
    expect(received).toHaveLength(0)
    expect(__pendingTerminalEventCountForTests()).toBe(3)

    __flushTerminalEventsForTests()

    expect(received.map((item) => (item.detail as { id?: string }).id)).toEqual(['b', 'a', 'root'])
    expect(__pendingTerminalEventCountForTests()).toBe(0)
  })

  it('cluster-terminal 与 session-terminal 同批派发（同一 flush）', () => {
    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'root' })
    enqueueTerminalEvent('eureka:session-terminal', { id: 'root' })

    expect(received).toHaveLength(0)
    __flushTerminalEventsForTests()

    expect(received.map((item) => item.name)).toEqual(['eureka:cluster-terminal', 'eureka:session-terminal'])
  })

  it('root 记录到达时同步 flush：已排队 sibling 与 root 同批、按入队序到达', () => {
    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'sibling-1' })
    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'root' })
    // 生产路径：root record 投影后立即 flush（不等宏任务）。
    flushTerminalEvents()

    expect(received.map((item) => (item.detail as { id?: string }).id)).toEqual(['sibling-1', 'root'])
    expect(__pendingTerminalEventCountForTests()).toBe(0)
  })

  it('__eureka_terminal_event_batch=false ⇒ 同步派发（回滚臂逐字旧行为）', () => {
    ;(globalThis as Record<string, unknown>).__eureka_terminal_event_batch = false

    enqueueTerminalEvent('eureka:cluster-terminal', { id: 'sync' })

    expect(received).toHaveLength(1)
    expect((received[0].detail as { id?: string }).id).toBe('sync')
    expect(__pendingTerminalEventCountForTests()).toBe(0)
  })
})
