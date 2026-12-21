/**
 * P5 renderer 收口叶 E（R17）：帧路径 `'defer-block'` 模式。
 *
 * 变更文档：.trae/documents/20261122_模块0_帧路径defer-block模式.md（issue_id 模块0-20261122-02）
 *
 * 目标（依据上级冻结证据 n=23）：
 *   - flip 只依赖 registry（panel 状态）；聊天块 `updateOneBlock` 不必在 flip 前提交。
 *   - `deferred` 会把事件**提前 flush** 并与 registry 合并成大提交（`rend` 330+，劣化）；
 *     `inline` 不 flush 但块仍在 flip 前提交（`ev_gap` ~170）。
 *   - `defer-block`：**块延后一个宏任务、事件不提前 flush**（只 enqueue）⇒ registry 渲染先提交，
 *     事件与聊天块随后，二者都不进 flip 关键路径。
 *
 * 纪律（popper-sword-coding）：
 *   观测面 = ① `eureka:cluster-terminal` 监听器命中（事实事件）；② dispatch 调用与块 status
 *   （渲染投影）；③ 延后队列待执行（`dispatch` 计数）；④ `subagentStateRegistry.project`（flip 依据）。
 *   参照通道 = inline 臂（块立即提交／事件只入队）与 deferred 臂（事件提前命中）；改前行为快照。
 *   结构性触发（非 sleep 撞概率）：显式模式开关 + 测试 flush hook（先块后事件两段可控）。
 *   红先证：① 内联反事实红锚（判据非恒真）；② 消融——把 defer-block 临时退化为 inline（块立即写）
 *   ⇒「返回时块未写」必红，还原后绿。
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

// react-dom flushSync 替身（defer-block 不消费；仅为切断模块图副作用）。
vi.mock('react-dom', () => ({
  flushSync: (fn: () => void) => fn()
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
  __flushDeferredTerminalFrameBlocksForTests,
  __resetTerminalFrameBlockDeferForTests,
  handleSubagentTerminal,
  type SubagentTerminalRawValue
} from '../subagentTerminal'

type Entities = Record<string, MessageBlock | undefined>

const MODE_FLAG = '__eureka_terminal_frame_block_mode'
const CHILD_ID = 'child-db-1'
const BLOCK_ID = 'blk-db-1'

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: BLOCK_ID,
  messageId: 'msg-db-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-11-22T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'subagent-db', kind: 'task' },
  ref: 'task-ref-db',
  childSessionId: CHILD_ID,
  task: 'defer-block 测试委派',
  ...overrides
})

/** 合法 cancelled 终态帧 + terminalProjection.confirmedAt ⇒ 触发事实事件桥接（观测面①）。 */
const buildCancelledFrame = (): SubagentTerminalRawValue => ({
  type: SUBAGENT_TERMINAL_FRAME_TYPE,
  childSessionId: CHILD_ID,
  terminal: 'cancelled',
  cause: 'stop-confirmed',
  atMs: 1_700_000_000_000,
  terminalProjection: { frameId: 'trm_db', actor: 'human', confirmedAt: '2026-11-22T00:00:01.000Z' }
})

const buildFailedFrame = (): SubagentTerminalRawValue => ({
  type: SUBAGENT_TERMINAL_FRAME_TYPE,
  childSessionId: CHILD_ID,
  terminal: 'failed',
  reason: 'error',
  cause: 'stop-confirmed',
  atMs: 1_700_000_002_000,
  terminalProjection: { frameId: 'trm_db_2', actor: 'human', confirmedAt: '2026-11-22T00:00:03.000Z' }
})

interface Harness {
  entities: Entities
  events: Array<Record<string, unknown>>
  dispatch: ReturnType<typeof vi.fn>
  deps: {
    dispatch: ReturnType<typeof vi.fn>
    getState: () => { messageBlocks: { entities: Entities } }
  }
  off: () => void
}

function makeHarness(): Harness {
  const entities: Entities = { [BLOCK_ID]: makeBlock() }
  const events: Array<Record<string, unknown>> = []
  const listener = (event: Event): void => {
    events.push((event as CustomEvent<Record<string, unknown>>).detail)
  }
  window.addEventListener('eureka:cluster-terminal', listener)

  const dispatch = vi.fn((action: unknown) => {
    const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
    const current = entities[payload.id]
    if (current) {
      entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
    }
    return action
  })

  return {
    entities,
    events,
    dispatch,
    deps: { dispatch, getState: () => ({ messageBlocks: { entities } }) },
    off: () => window.removeEventListener('eureka:cluster-terminal', listener)
  }
}

const setMode = (mode: string | undefined): void => {
  const g = globalThis as Record<string, unknown>
  if (mode === undefined) delete g[MODE_FLAG]
  else g[MODE_FLAG] = mode
}

const blockStatus = (h: Harness): MessageBlockStatus | undefined =>
  (h.entities[BLOCK_ID] as SubagentMessageBlock | undefined)?.status

/** 反事实红锚工具（判据非恒真）：执行「故意断言错的期望」，返回捕获到的错误（须非空）。 */
const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

// 预暖动态 import（delegationAbort）——消除首帧模块加载方差，使「返回时块未写」不受 import 时序干扰。
beforeAll(async () => {
  await import('@renderer/services/delegationAbort')
})

beforeEach(() => {
  dbMocks.reset()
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

describe('P5 R17 帧路径 defer-block（块延后、事件不提前 flush）', () => {
  it('a) defer-block：返回时块未写 / 事件未命中；flush 块后块写；flush 事件后事件命中；终态 CANCELLED', async () => {
    setMode('defer-block')
    const h = makeHarness()
    try {
      const result = await handleSubagentTerminal(buildCancelledFrame(), h.deps)

      // —— P1（driver 读回）：返回的瞬间，registry 已结算（flip 依据就位），但块未提交、事件未派发。
      expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
      expect(subagentStateRegistry.project(CHILD_ID).state, 'flip 依据：registry 已先结算').toBe('cancelled')
      expect(h.dispatch, '块未提交（延后一个宏任务）').toHaveBeenCalledTimes(0)
      expect(blockStatus(h), '内存块仍为旧状态').toBe(MessageBlockStatus.WRITING)
      expect(h.events, '事件未提前 flush').toHaveLength(0)
      expect(__pendingTerminalEventCountForTests(), '事件只在合帧队列（未丢）').toBeGreaterThan(0)
      // persist 时机不变：字段级落库在返回前已完成（只写自有字段，不读 store 内存态）。
      expect(dbMocks.updateCalls, 'persist 已在返回前完成且只写一次').toHaveLength(1)

      // 反事实红锚（判据非恒真）：此刻若断言「块已终态」必抛。
      const redBlock = captureCounterfactualError(() =>
        expect(blockStatus(h)).toBe(MessageBlockStatus.CANCELLED)
      )
      expect(redBlock).toBeInstanceOf(Error)
      // 反事实红锚：此刻若断言「事件已命中」必抛。
      const redEvent = captureCounterfactualError(() => expect(h.events).toHaveLength(1))
      expect(redEvent).toBeInstanceOf(Error)

      // —— P2（块段）：flush 延后队列 ⇒ 块提交；事件仍未派发（defer-block 不在 commit 后 flush）。
      __flushDeferredTerminalFrameBlocksForTests()
      expect(h.dispatch, 'flush 块后 dispatch 恰一次').toHaveBeenCalledTimes(1)
      expect(blockStatus(h), '块最终写为 CANCELLED').toBe(MessageBlockStatus.CANCELLED)
      expect(h.events, '块提交不带动事件 flush').toHaveLength(0)

      // —— P3（事件段）：flush 事件队列 ⇒ 事实事件命中恰一次。
      __flushTerminalEventsForTests()
      expect(h.events, '事件最终派发（不丢）').toHaveLength(1)
      expect(h.events[0]).toMatchObject({ id: CHILD_ID, state: 'cancelled' })
      expect(__pendingTerminalEventCountForTests(), '队列已清空').toBe(0)

      // 最终一致：不重复提交、不重复派发。
      __flushDeferredTerminalFrameBlocksForTests()
      __flushTerminalEventsForTests()
      expect(h.dispatch).toHaveBeenCalledTimes(1)
      expect(h.events).toHaveLength(1)
      expect(blockStatus(h)).toBe(MessageBlockStatus.CANCELLED)
    } finally {
      h.off()
    }
  })

  it('b) 跨臂判别：deferred 会在返回前提前 flush 事件（defer-block 的「事件未命中」判据非恒真）', async () => {
    setMode('deferred')
    const h = makeHarness()
    try {
      await handleSubagentTerminal(buildCancelledFrame(), h.deps)

      expect(h.dispatch, 'deferred：块同样延后').toHaveBeenCalledTimes(0)
      expect(h.events, 'deferred：事件在返回前已提前 flush').toHaveLength(1)
      expect(__pendingTerminalEventCountForTests()).toBe(0)

      // 跨臂反事实：defer-block 的核心判据（事件未提前 flush）在 deferred 臂上必须不成立。
      const red = captureCounterfactualError(() => expect(h.events).toHaveLength(0))
      expect(red).toBeInstanceOf(Error)
    } finally {
      h.off()
    }
  })

  it('c) 跨臂判别：inline 返回时块已写（defer-block 的「块未写」判据非恒真）', async () => {
    setMode('inline')
    const h = makeHarness()
    try {
      await handleSubagentTerminal(buildCancelledFrame(), h.deps)

      expect(h.dispatch, 'inline：块立即提交').toHaveBeenCalledTimes(1)
      expect(blockStatus(h)).toBe(MessageBlockStatus.CANCELLED)
      expect(h.events, 'inline：事件只入队').toHaveLength(0)

      // 跨臂反事实：defer-block 的「返回时块未写」在 inline 臂上必须不成立。
      const red = captureCounterfactualError(() => expect(h.dispatch).toHaveBeenCalledTimes(0))
      expect(red).toBeInstanceOf(Error)

      __flushTerminalEventsForTests()
      expect(h.events).toHaveLength(1)
    } finally {
      h.off()
    }
  })

  it('d) 默认回退不受影响：未设开关 ⇒ inline（块立即提交、事件只入队）', async () => {
    setMode(undefined)
    const h = makeHarness()
    try {
      await handleSubagentTerminal(buildCancelledFrame(), h.deps)

      expect(h.dispatch, '默认 inline：块立即提交').toHaveBeenCalledTimes(1)
      expect(blockStatus(h)).toBe(MessageBlockStatus.CANCELLED)
      expect(h.events).toHaveLength(0)
      expect(__pendingTerminalEventCountForTests()).toBeGreaterThan(0)

      __flushTerminalEventsForTests()
      expect(h.events).toHaveLength(1)
    } finally {
      h.off()
    }
  })

  it('e) defer-block 禁降级（第二参照）：块未提交窗口内的第二帧不得覆写已排队终态', async () => {
    setMode('defer-block')
    const h = makeHarness()
    try {
      const first = await handleSubagentTerminal(buildCancelledFrame(), h.deps)
      expect(first).toMatchObject({ accepted: true, written: 1, skipped: 0 })
      expect(h.dispatch).toHaveBeenCalledTimes(0)

      // 第一帧块仍在延后队列（pending=CANCELLED）⇒ 晚到 failed 帧必须跳过（不得降级）。
      const second = await handleSubagentTerminal(buildFailedFrame(), h.deps)
      expect(second).toMatchObject({ accepted: true, matched: 1, written: 0, skipped: 1 })
      expect(h.dispatch, '跳过不产生新提交').toHaveBeenCalledTimes(0)

      __flushDeferredTerminalFrameBlocksForTests()
      expect(h.dispatch, '仅第一帧的提交落地').toHaveBeenCalledTimes(1)
      expect(blockStatus(h), 'UI 终态不被晚到 failed 降级').toBe(MessageBlockStatus.CANCELLED)
    } finally {
      h.off()
    }
  })
})
