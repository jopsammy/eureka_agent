/**
 * P5 renderer 收口叶 C（R17）：帧路径 `'block-first'` 模式 + 默认回退 `'inline'`。
 *
 * 变更文档：.trae/documents/20261122_模块0_帧路径block-first与默认回退.md（issue_id 模块0-20261122-01）
 *
 * 目标（依据 afterfix n=21 冻结证据）：
 *   - `after-facts` 的 B_render p50 = 437ms > `inline` 242.9ms ⇒ 默认回退 `inline`（逐字旧行为）；
 *   - 新增 `'block-first'`：先让块**同步 commit**（deps.flushSync 优先，否则 react-dom flushSync），
 *     再立即 flush 终态事实事件 ⇒ 消除「块渲染与终态事件同一提交」的慢峰 race。
 *
 * 纪律（popper-sword-coding）：
 *   - 观测面 = ① `eureka:cluster-terminal` 监听器命中（事实事件）；② dispatch 调用与块 status（渲染投影）；
 *     ③ flushSync 调用序列（提交通道）。参照通道 = inline 臂（改前行为快照；事件只入队）。
 *   - 结构性触发（非 sleep 撞概率）：注入 `deps.flushSync` / 让 `flushSync` 抛错 / 显式模式开关。
 *   - 红先证：每条判据内联反事实红锚；另做**消融**——把 block-first 退化为普通 dispatch ⇒ 本套件红。
 */
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const dbMocks = vi.hoisted(() => {
  const state = {
    updateCalls: [] as Array<[string, Record<string, unknown>]>,
    reset() {
      state.updateCalls.length = 0
    }
  }
  return state
})

const reactDomStat = vi.hoisted(() => {
  const state = {
    flushCalls: 0,
    throwOnFlush: false,
    reset() {
      state.flushCalls = 0
      state.throwOnFlush = false
    }
  }
  return state
})

vi.mock('@renderer/databases', () => {
  const table = {
    update: async (id: string, fields: Record<string, unknown>) => {
      dbMocks.updateCalls.push([id, fields])
      return 1
    },
    put: async () => {},
    get: async () => undefined,
    bulkPut: async () => {}
  }
  return { default: { message_blocks: table }, db: { message_blocks: table } }
})

// 消费方契约（updateOneBlock action 形态）；与既有套件一致（mock 导出面 = 下游真实链导入面）。
vi.mock('@renderer/store/messageBlock', () => ({
  updateOneBlock: (payload: { id: string; changes: Record<string, unknown> }) => ({
    type: 'messageBlock/updateOneBlock',
    payload
  })
}))

// react-dom flushSync 替身：仅暴露 subagentTerminal 导入的命名导出（本文件其余模块不消费 react-dom）。
vi.mock('react-dom', () => ({
  flushSync: (fn: () => void) => {
    reactDomStat.flushCalls += 1
    if (reactDomStat.throwOnFlush) throw new Error('react-dom flushSync unavailable')
    fn()
  }
}))

import {
  __pendingTerminalEventCountForTests,
  __flushTerminalEventsForTests,
  __resetTerminalEventQueueForTests
} from '@renderer/services/subagent/terminalEventQueue'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import {
  MessageBlockStatus,
  MessageBlockType,
  type MessageBlock,
  type SubagentMessageBlock
} from '@renderer/types/newMessage'

import {
  SUBAGENT_TERMINAL_FRAME_TYPE,
  __resetTerminalFrameBlockDeferForTests,
  handleSubagentTerminal,
  type SubagentTerminalRawValue
} from '../subagentTerminal'

type Entities = Record<string, MessageBlock | undefined>
type Timeline = string[]

const MODE_FLAG = '__eureka_terminal_frame_block_mode'

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-bf-1',
  messageId: 'msg-bf-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-11-22T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'subagent-bf', kind: 'task' },
  ref: 'task-ref-bf',
  childSessionId: 'child-bf-1',
  task: 'block-first 测试委派',
  ...overrides
})

/** 合法 cancelled 终态帧 + terminalProjection.confirmedAt ⇒ 触发事实事件桥接（观测面①）。 */
const buildFrame = (childSessionId: string): SubagentTerminalRawValue => ({
  type: SUBAGENT_TERMINAL_FRAME_TYPE,
  childSessionId,
  terminal: 'cancelled',
  cause: 'stop-confirmed',
  atMs: 1_700_000_000_000,
  terminalProjection: { frameId: 'trm_bf', actor: 'human', confirmedAt: '2026-11-22T00:00:01.000Z' }
})

interface Harness {
  entities: Entities
  timeline: Timeline
  events: Array<Record<string, unknown>>
  dispatch: ReturnType<typeof vi.fn>
  flushSync: ReturnType<typeof vi.fn>
  deps: {
    dispatch: ReturnType<typeof vi.fn>
    getState: () => { messageBlocks: { entities: Entities } }
    flushSync?: (fn: () => void) => void
  }
  off: () => void
}

function makeHarness(options: {
  withFlushSync: boolean
  flushSyncImpl?: (fn: () => void) => void
}): Harness {
  const entities: Entities = { 'blk-bf-1': makeBlock() }
  const timeline: Timeline = []
  const events: Array<Record<string, unknown>> = []
  const listener = (event: Event): void => {
    timeline.push('event')
    events.push((event as CustomEvent<Record<string, unknown>>).detail)
  }
  window.addEventListener('eureka:cluster-terminal', listener)

  const dispatch = vi.fn((action: unknown) => {
    timeline.push('dispatch')
    const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
    const current = entities[payload.id]
    if (current) {
      entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
    }
    return action
  })

  const flushSync = vi.fn((fn: () => void) => {
    timeline.push('flushSync:start')
    if (options.flushSyncImpl) options.flushSyncImpl(fn)
    else fn()
    timeline.push('flushSync:end')
  })

  const deps = {
    dispatch,
    getState: () => ({ messageBlocks: { entities } }),
    ...(options.withFlushSync ? { flushSync } : {})
  }

  return {
    entities,
    timeline,
    events,
    dispatch,
    flushSync,
    deps,
    off: () => window.removeEventListener('eureka:cluster-terminal', listener)
  }
}

const setMode = (mode: string | undefined): void => {
  const g = globalThis as Record<string, unknown>
  if (mode === undefined) delete g[MODE_FLAG]
  else g[MODE_FLAG] = mode
}

/** 反事实红锚工具（判据非恒真）：执行「故意断言错的期望」，返回捕获到的错误（须非空）。 */
const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

// 预暖动态 import（delegationAbort）——消除首帧模块加载方差，使 inline 臂的「返回前不命中」稳定。
beforeAll(async () => {
  await import('@renderer/services/delegationAbort')
})

beforeEach(() => {
  dbMocks.reset()
  reactDomStat.reset()
  __resetTerminalEventQueueForTests()
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  setMode(undefined)
  // P5 叶 H：本套件钉「块提交时机」契约（含默认 inline 臂）；store-first（默认 ON）会改变默认
  // 块模式 ⇒ 显式关闭以保留本套件的旧语义臂（断言不变）。
  ;(globalThis as Record<string, unknown>).__eureka_p5_store_first = false
})

afterEach(() => {
  __resetTerminalEventQueueForTests()
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  setMode(undefined)
  delete (globalThis as Record<string, unknown>).__eureka_p5_store_first
  vi.restoreAllMocks()
})

describe('P5 R17 帧路径 block-first（先块同步 commit、后终态事实）', () => {
  it('a) block-first + deps.flushSync：dispatch 在 flushSync 内，事件在 flushSync 之后命中且恰一次', async () => {
    setMode('block-first')
    const h = makeHarness({ withFlushSync: true })
    try {
      const result = await handleSubagentTerminal(buildFrame('child-bf-1'), h.deps)

      expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
      expect(h.flushSync, '块经注入的 flushSync 同步提交').toHaveBeenCalledTimes(1)
      expect(h.dispatch, '块 dispatch 恰一次').toHaveBeenCalledTimes(1)
      // 顺序：flushSync 开后 → dispatch（flush 内）→ flushSync 闭后 → 事实事件。
      expect(h.timeline).toEqual(['flushSync:start', 'dispatch', 'flushSync:end', 'event'])
      expect(h.events, '终态事实恰一次').toHaveLength(1)
      expect(h.events[0]).toMatchObject({ id: 'child-bf-1', state: 'cancelled' })
      expect(__pendingTerminalEventCountForTests(), '同步 flush 已清空事件队列').toBe(0)
      expect((h.entities['blk-bf-1'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)

      // 反事实红锚：若 block-first 退化为「普通 dispatch（不 flushSync / 不 flush）」，则返回前事件
      // 只在合帧队列里（events=0），本条必抛 ⇒ 判据非恒真。
      const red = captureCounterfactualError(() => expect(h.events).toHaveLength(0))
      expect(red).toBeInstanceOf(Error)
    } finally {
      h.off()
    }
  })

  it('b) block-first 无 deps.flushSync：回退 react-dom flushSync，dispatch + 事件各一次', async () => {
    setMode('block-first')
    const h = makeHarness({ withFlushSync: false })
    try {
      const result = await handleSubagentTerminal(buildFrame('child-bf-1'), h.deps)

      expect(result).toMatchObject({ accepted: true, written: 1 })
      expect(reactDomStat.flushCalls, '回退到 react-dom flushSync').toBe(1)
      expect(h.dispatch, 'dispatch 发生且不重复').toHaveBeenCalledTimes(1)
      expect(h.events, '事件送达且不重复').toHaveLength(1)
      expect(h.timeline).toEqual(['dispatch', 'event'])
      expect((h.entities['blk-bf-1'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
    } finally {
      h.off()
    }
  })

  it('c) deps.flushSync 抛错（未执行回调）：普通 dispatch 兜底、事件仍送达且不重复', async () => {
    setMode('block-first')
    const h = makeHarness({
      withFlushSync: true,
      flushSyncImpl: () => {
        throw new Error('flushSync unavailable')
      }
    })
    try {
      const result = await handleSubagentTerminal(buildFrame('child-bf-1'), h.deps)

      expect(result).toMatchObject({ accepted: true, written: 1 })
      expect(h.dispatch, '抛错后普通 dispatch 兜底（一次）').toHaveBeenCalledTimes(1)
      expect(h.events, '事件仍送达（一次）').toHaveLength(1)
      expect(reactDomStat.flushCalls, '不越级改用 react-dom（deps.flushSync 已提供）').toBe(0)
      expect((h.entities['blk-bf-1'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)

      // 再冲一次批次：不得产生重复事件（flush 幂等）。
      __flushTerminalEventsForTests()
      expect(h.events).toHaveLength(1)
    } finally {
      h.off()
    }
  })

  it('c2) react-dom flushSync 抛错：普通 dispatch 兜底、事件仍送达', async () => {
    setMode('block-first')
    reactDomStat.throwOnFlush = true
    const h = makeHarness({ withFlushSync: false })
    try {
      const result = await handleSubagentTerminal(buildFrame('child-bf-1'), h.deps)

      expect(result).toMatchObject({ accepted: true, written: 1 })
      expect(h.dispatch).toHaveBeenCalledTimes(1)
      expect(h.events).toHaveLength(1)
      expect((h.entities['blk-bf-1'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
    } finally {
      h.off()
    }
  })

  it('d) inline 对照臂：事件仅入队（返回前不命中），证明模式有区分力', async () => {
    setMode('inline')
    const h = makeHarness({ withFlushSync: false })
    try {
      await handleSubagentTerminal(buildFrame('child-bf-1'), h.deps)

      expect(h.dispatch, 'inline：块立即提交').toHaveBeenCalledTimes(1)
      expect(reactDomStat.flushCalls, 'inline：不走同步提交通道').toBe(0)
      expect(h.events, 'inline：事件仍在合帧队列（返回前不命中）').toHaveLength(0)
      expect(__pendingTerminalEventCountForTests()).toBeGreaterThan(0)

      // 跨臂反事实：block-first 判据（事件返回前命中）在 inline 臂上必须不成立。
      const red = captureCounterfactualError(() => expect(h.events).toHaveLength(1))
      expect(red).toBeInstanceOf(Error)

      __flushTerminalEventsForTests()
      expect(h.events, '批次冲掉后事件最终仍达（不丢）').toHaveLength(1)
    } finally {
      h.off()
    }
  })

  it('e) 默认回退：未设置开关 ⇒ inline（after-facts 已被 afterfix 分布证伪）', async () => {
    setMode(undefined)
    const h = makeHarness({ withFlushSync: false })
    try {
      await handleSubagentTerminal(buildFrame('child-bf-1'), h.deps)

      expect(h.dispatch).toHaveBeenCalledTimes(1)
      expect(reactDomStat.flushCalls, '默认 inline：不触发同步提交通道').toBe(0)
      expect(h.events, '默认 inline：事件只入队').toHaveLength(0)
      expect(__pendingTerminalEventCountForTests()).toBeGreaterThan(0)

      __flushTerminalEventsForTests()
      expect(h.events).toHaveLength(1)
    } finally {
      h.off()
    }
  })
})
