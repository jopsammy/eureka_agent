/**
 * F02 Round 8 / P1-b：终态帧收口 dispatch 的 flushSync 立即提交（红先证两跑制）。
 *
 * 目标：`handleSubagentTerminal` 的逐块 `dispatch(updateOneBlock(...))` 在提供
 * `deps.flushSync` 时必须经其同步提交，使终态在下一帧绘制前落 store（而非排队到
 * 批次末尾的 React commit）；未提供 / flushSync 抛错时回退普通 dispatch（向后兼容）。
 *
 * 本套件只验证「提交通道」，不改变终态语义/持久化/结算顺序；载荷由导出枚举生成。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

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

// 仅本处理器使用的 action creator（mock 导出面 = 下游真实链导入面）
vi.mock('@renderer/store/messageBlock', () => ({
  updateOneBlock: (payload: { id: string; changes: Record<string, unknown> }) => ({
    type: 'messageBlock/updateOneBlock',
    payload
  })
}))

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

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-fs-1',
  messageId: 'msg-fs-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-11-09T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'subagent-fs', kind: 'task' },
  ref: 'task-ref-fs',
  childSessionId: 'child-fs-1',
  task: 'flushSync 测试委派',
  ...overrides
})

/** 合法 cancelled 终态帧（无 reason；cancelled 非 failed 不附 reason 才通过校验）。 */
const buildCancelledFrame = (childSessionId: string): SubagentTerminalRawValue => ({
  type: SUBAGENT_TERMINAL_FRAME_TYPE,
  childSessionId,
  terminal: 'cancelled',
  cause: 'stop-confirmed',
  atMs: 1_700_000_000_000
})

type Ordering = 'flushSync:start' | 'dispatch' | 'flushSync:end'

function makeDeps(entities: Entities, options: { withFlushSync: boolean; flushSyncImpl?: (fn: () => void) => void }) {
  const events: Ordering[] = []
  const dispatch = vi.fn((action: unknown) => {
    events.push('dispatch')
    const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
    const current = entities[payload.id]
    if (current) {
      entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
    }
    return action
  })

  const flushSync = vi.fn((fn: () => void) => {
    events.push('flushSync:start')
    if (options.flushSyncImpl) options.flushSyncImpl(fn)
    else fn()
    events.push('flushSync:end')
  })

  const deps = {
    dispatch,
    getState: () => ({ messageBlocks: { entities } }),
    ...(options.withFlushSync ? { flushSync } : {})
  }
  return { deps, dispatch, flushSync, events }
}

beforeEach(() => {
  dbMocks.reset()
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
})
afterEach(() => {
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  vi.restoreAllMocks()
})

describe('P1-b 终态 dispatch 经 flushSync 立即提交', () => {
  it('提供 deps.flushSync ⇒ dispatch 在 flushSync 回调内同步发生（终态立即落 store）', async () => {
    const entities: Entities = { 'blk-fs-1': makeBlock({ id: 'blk-fs-1', childSessionId: 'child-fs-1' }) }
    const { deps, dispatch, flushSync, events } = makeDeps(entities, { withFlushSync: true })

    const result = await handleSubagentTerminal(buildCancelledFrame('child-fs-1'), deps)
    __flushDeferredTerminalFrameBlocksForTests()

    expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
    expect(flushSync).toHaveBeenCalledTimes(1)
    expect(dispatch).toHaveBeenCalledTimes(1)
    // 顺序证明 dispatch 确在 flushSync 回调内（start → dispatch → end），而非并行/事后。
    expect(events).toEqual(['flushSync:start', 'dispatch', 'flushSync:end'])
    expect((dispatch.mock.calls[0][0] as { payload: { changes: Record<string, unknown> } }).payload.changes).toMatchObject({
      status: MessageBlockStatus.CANCELLED
    })
    expect((entities['blk-fs-1'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
  })

  it('flushSync 抛错（未执行回调）⇒ 回退普通 dispatch（向后兼容，零丢失）', async () => {
    const entities: Entities = { 'blk-fs-2': makeBlock({ id: 'blk-fs-2', childSessionId: 'child-fs-2' }) }
    const { deps, dispatch } = makeDeps(entities, {
      withFlushSync: true,
      flushSyncImpl: () => {
        throw new Error('flushSync unavailable')
      }
    })

    const result = await handleSubagentTerminal(buildCancelledFrame('child-fs-2'), deps)
    __flushDeferredTerminalFrameBlocksForTests()

    expect(result).toMatchObject({ accepted: true, written: 1 })
    expect(dispatch).toHaveBeenCalledTimes(1)
    expect((entities['blk-fs-2'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
  })

  it('未提供 deps.flushSync ⇒ 普通 dispatch（旧调用方不变）', async () => {
    const entities: Entities = { 'blk-fs-3': makeBlock({ id: 'blk-fs-3', childSessionId: 'child-fs-3' }) }
    const { deps, dispatch } = makeDeps(entities, { withFlushSync: false })

    const result = await handleSubagentTerminal(buildCancelledFrame('child-fs-3'), deps)
    __flushDeferredTerminalFrameBlocksForTests()

    expect(result).toMatchObject({ accepted: true, written: 1 })
    expect(dispatch).toHaveBeenCalledTimes(1)
    expect((entities['blk-fs-3'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
  })
})
