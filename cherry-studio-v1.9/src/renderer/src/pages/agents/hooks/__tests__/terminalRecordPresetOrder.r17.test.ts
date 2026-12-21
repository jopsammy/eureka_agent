/**
 * P5 B_render（dev-77）：`applyTerminalRecordToRenderer` 三臂投影顺序回归。
 *
 * 冻结基线（只读分解证据 test_reports/f701a/p5_b_render/diag1..diag5-*）：
 *   delivery = t_evt − t_main = 146–216ms；根因是把「父块 dispatch（整聊天列表重渲染）」
 *   排在终态事件入队之前，事件处理被聊天渲染挤到后面。
 *
 * 本用例钉：
 *   a) `'inline'`：父块状态先变、事件后到（对照组；若实现把父块投影统一挪到事件后则此臂红）。
 *   b) `'after-facts'`：事件先于父块状态。
 *   c) `'deferred'`：单 id 事件同步派发、父块状态在显式 flush 前不变、flush 后变；
 *      多 id 不提前 flush（需要 >1 id / root 场景）。
 *   d) 幂等：同一 record apply 两次，第二次 current 已 terminal ⇒ 不重复 dispatch。
 *
 * 事件 batching 说明：`__eureka_terminal_event_batch=false` 是 terminalEventQueue 既有的
 * 回滚臂（R17-NOTIFY）。a/b 用它把「逻辑入队顺序」变成「同步可观测到达顺序」，从而确定性地
 * 断言先后，不依赖 sleep / 概率。
 */
import { configureStore } from '@reduxjs/toolkit'
import { __flushTerminalEventsForTests, __pendingTerminalEventCountForTests, __resetTerminalEventQueueForTests } from '@renderer/services/subagent/terminalEventQueue'
import messageBlocksReducer, { upsertOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  __flushDeferredTerminalBlocksForTests,
  __resetTerminalBlockDeferForTests,
  applyTerminalRecordToRenderer,
  type TerminalRecord
} from '../useClusterTreeActions'

type Timeline = string[]

const WRITING = MessageBlockStatus.WRITING
const CANCELLED = MessageBlockStatus.CANCELLED

const subagentBlock = (id: string, childSessionId: string): SubagentMessageBlock => ({
  id,
  messageId: `m-${id}`,
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-11-21T00:00:00.000Z',
  status: WRITING,
  subagent: { name: 'worker', kind: 'task' },
  ref: 'R17',
  childSessionId,
  task: 'task'
})

const baseRecord = (overrides: Partial<TerminalRecord> = {}): TerminalRecord => ({
  frameId: 'trm_r17_order',
  idempotencyKey: 'term:child-r17:1',
  targetSessionId: 'child-r17',
  parentSessionId: 'root-r17',
  scope: 'node',
  affected: [],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-11-21T00:00:00.000Z',
  confirmedAt: '2026-11-21T00:00:01.000Z',
  evidence: [],
  note: '方向调整',
  tags: [],
  reasonCode: 'direction_drift',
  ...overrides
})

/** 真 redux store（messageBlocks reducer）+ 记录 updateOneBlock 到共享 timeline。 */
function makeStore(blocks: SubagentMessageBlock[], timeline: Timeline) {
  const store = configureStore({
    reducer: { messageBlocks: messageBlocksReducer },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware({ serializableCheck: false }).concat(() => (next) => (action) => {
        const typed = action as { type?: string; payload?: { id?: string } }
        if (typed.type === 'messageBlocks/updateOneBlock' && typed.payload?.id) {
          timeline.push(`block:${typed.payload.id}`)
        }
        return next(action)
      })
  })
  for (const block of blocks) store.dispatch(upsertOneBlock(block))
  return store
}

const statusOf = (store: ReturnType<typeof makeStore>, blockId: string): string | undefined =>
  store.getState().messageBlocks.entities[blockId]?.status

const setMode = (mode: string): void => {
  ;(globalThis as Record<string, unknown>).__eureka_terminal_block_mode = mode
}

describe('R17 终态投影预设顺序（P5 B_render）', () => {
  let timeline: Timeline
  let store: ReturnType<typeof makeStore>
  const onClusterTerminal = (event: Event): void => {
    const custom = event as CustomEvent<{ id?: string }>
    timeline.push(`event:${custom.detail?.id}`)
  }

  beforeEach(() => {
    timeline = []
    __resetTerminalEventQueueForTests()
    __resetTerminalBlockDeferForTests()
    delete (globalThis as Record<string, unknown>).__eureka_terminal_event_batch
    window.addEventListener('eureka:cluster-terminal', onClusterTerminal)
  })

  afterEach(() => {
    window.removeEventListener('eureka:cluster-terminal', onClusterTerminal)
    __resetTerminalEventQueueForTests()
    __resetTerminalBlockDeferForTests()
    delete (globalThis as Record<string, unknown>).__eureka_terminal_block_mode
    delete (globalThis as Record<string, unknown>).__eureka_terminal_event_batch
  })

  it("a) 'inline'：父块状态先变、事件后到（对照臂）", () => {
    setMode('inline')
    ;(globalThis as Record<string, unknown>).__eureka_terminal_event_batch = false
    store = makeStore([subagentBlock('block-inline', 'child-inline')], timeline)
    Object.defineProperty(window, 'store', { configurable: true, value: store })

    applyTerminalRecordToRenderer(baseRecord({ targetSessionId: 'child-inline' }))

    expect(statusOf(store, 'block-inline')).toBe(CANCELLED)
    // 红先证：若实现把父块投影统一挪到事件之后，这里会是 ['event:child-inline','block:block-inline']。
    expect(timeline).toEqual(['block:block-inline', 'event:child-inline'])
  })

  it("b) 'after-facts'：事件先于父块状态", () => {
    setMode('after-facts')
    ;(globalThis as Record<string, unknown>).__eureka_terminal_event_batch = false
    store = makeStore([subagentBlock('block-after', 'child-after')], timeline)
    Object.defineProperty(window, 'store', { configurable: true, value: store })

    applyTerminalRecordToRenderer(baseRecord({ targetSessionId: 'child-after' }))

    expect(timeline).toEqual(['event:child-after', 'block:block-after'])
    expect(statusOf(store, 'block-after')).toBe(CANCELLED)
  })

  it("c1) 'deferred' 单 id：事件同步派发，父块状态 flush 前不变、flush 后变", () => {
    setMode('deferred')
    store = makeStore([subagentBlock('block-deferred', 'child-deferred')], timeline)
    Object.defineProperty(window, 'store', { configurable: true, value: store })

    applyTerminalRecordToRenderer(baseRecord({ targetSessionId: 'child-deferred' }))

    // 单目标 child-stop：同步 flush ⇒ 监听器立即命中（不额外等一个宏任务）。
    expect(timeline).toEqual(['event:child-deferred'])
    expect(statusOf(store, 'block-deferred')).toBe(WRITING)
    expect(__pendingTerminalEventCountForTests()).toBe(0)

    __flushDeferredTerminalBlocksForTests()

    expect(statusOf(store, 'block-deferred')).toBe(CANCELLED)
    expect(timeline).toEqual(['event:child-deferred', 'block:block-deferred'])
  })

  it("c2) 'deferred' 多 id：不提前 flush，事件与父块状态都等到显式 flush", () => {
    setMode('deferred')
    store = makeStore(
      [subagentBlock('block-a', 'child-a'), subagentBlock('block-b', 'child-b')],
      timeline
    )
    Object.defineProperty(window, 'store', { configurable: true, value: store })

    applyTerminalRecordToRenderer(
      baseRecord({
        targetSessionId: 'child-a',
        scope: 'subtree',
        affected: ['child-a', 'child-b']
      })
    )

    expect(timeline).toEqual([])
    expect(statusOf(store, 'block-a')).toBe(WRITING)
    expect(statusOf(store, 'block-b')).toBe(WRITING)
    expect(__pendingTerminalEventCountForTests()).toBeGreaterThan(0)

    __flushTerminalEventsForTests()
    expect(timeline).toEqual(['event:child-a', 'event:child-b'])

    __flushDeferredTerminalBlocksForTests()
    expect(statusOf(store, 'block-a')).toBe(CANCELLED)
    expect(statusOf(store, 'block-b')).toBe(CANCELLED)
  })

  it('d) 幂等：同一 record apply 两次只 dispatch 一次父块更新', () => {
    setMode('inline')
    store = makeStore([subagentBlock('block-idem', 'child-idem')], timeline)
    Object.defineProperty(window, 'store', { configurable: true, value: store })

    const record = baseRecord({ targetSessionId: 'child-idem' })
    applyTerminalRecordToRenderer(record)
    applyTerminalRecordToRenderer(record)

    const blockWrites = timeline.filter((entry) => entry.startsWith('block:'))
    expect(blockWrites).toEqual(['block:block-idem'])
    expect(statusOf(store, 'block-idem')).toBe(CANCELLED)
  })
})
