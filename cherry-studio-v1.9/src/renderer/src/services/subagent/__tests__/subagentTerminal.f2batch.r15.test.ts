/**
 * R15.5d I1 · F2（终态扇出合并为单批）—— subagentTerminal 批量路径同步收敛序红先证。
 *
 * 变更档：.trae/documents/20261118_模块12_F2终态扇出合并.md
 * 设计依据：test_reports/r15_5d/analysis/f2_fanout.md §4.1 / §4.6。
 *
 * 探头（结构性触发，非时间窗口）：
 *   把动态 import 的 `delegationAbort` 模块工厂挂成 deferred promise（可控模块 resolve），
 *   在**模块未 resolve** 时观察：批量路径下 bridge 事件与块 dispatch 已同步发生；
 *   旧实现（改前：先 `await import`）下 dispatch = 0 ⇒ 断言红。
 *
 * 红先证两跑：改前实现 ⇒ F2-BATCH-ORDER 的「dispatch 1 次」AssertionError（实测 0 次）；
 *   改后 GREEN。失败输出留存 test_reports/r15_5d/backup/red_subagentTerminal_batch.log。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const gate = vi.hoisted(() => ({
  released: false,
  release: null as null | (() => void),
  persistCalls: [] as Array<[string, Record<string, unknown>]>,
  hold: false,
  persistResolvers: [] as Array<() => void>,
  reset(): void {
    gate.persistCalls.length = 0
    gate.hold = false
    gate.persistResolvers.length = 0
  },
  releasePersist(): void {
    gate.hold = false
    const pending = gate.persistResolvers
    gate.persistResolvers = []
    for (const resolve of pending) resolve()
  }
}))

// 可控模块 resolve：dynamic import 在 gate.release() 之前一直 pending（仅本文件首个 import 生效）。
vi.mock('@renderer/services/delegationAbort', () => {
  const persistDelegationBlockFields = (id: string, changes: Record<string, unknown>) => {
    gate.persistCalls.push([id, changes])
    if (gate.hold) {
      return new Promise<void>((resolve) => {
        gate.persistResolvers.push(resolve)
      })
    }
    return Promise.resolve()
  }
  return new Promise<Record<string, unknown>>((resolve) => {
    gate.release = () => {
      gate.released = true
      resolve({ persistDelegationBlockFields })
    }
  })
})

vi.mock('@renderer/store/messageBlock', () => ({
  updateOneBlock: (payload: { id: string; changes: Record<string, unknown> }) => ({
    type: 'messageBlock/updateOneBlock',
    payload
  })
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  isSubagentStopIntentActive,
  markSubagentStopIntents,
  resetSubagentStopIntents
} from '@renderer/store/subagentStopIntent'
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
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-11-18T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'subagent-x', kind: 'task' },
  ref: 'task-ref-1',
  childSessionId: 'child-1',
  task: '测试委派任务',
  ...overrides
})

const buildFrame = (overrides: Partial<SubagentTerminalRawValue> = {}): SubagentTerminalRawValue => {
  const terminal = overrides.terminal ?? 'cancelled'
  const frame: SubagentTerminalRawValue = {
    type: SUBAGENT_TERMINAL_FRAME_TYPE,
    childSessionId: overrides.childSessionId ?? 'child-1',
    terminal,
    cause: 'stop-confirmed',
    atMs: 1_700_000_000_000,
    ...overrides
  } as SubagentTerminalRawValue
  if (terminal === 'failed' && !('reason' in overrides)) {
    frame.reason = 'human_aborted'
  }
  return frame
}

const setSerial = (on: boolean): void => {
  const g = globalThis as Record<string, unknown>
  if (on) {
    g.__f20_term_serial = true
  } else {
    delete g.__f20_term_serial
  }
}

const changesOf = (dispatch: ReturnType<typeof vi.fn>, index = 0): Record<string, unknown> =>
  (dispatch.mock.calls[index][0] as { payload: { changes: Record<string, unknown> } }).payload.changes

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

beforeEach(() => {
  gate.reset()
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  setSerial(false)
})
afterEach(() => {
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  setSerial(false)
  vi.restoreAllMocks()
})

describe('F2 批量路径：同步收敛段先于 persist 模块 resolve', () => {
  it('F2-BATCH-ORDER 模块未 resolve 时 bridge + 块 dispatch 已发生；persist 在其后且 changes 同一份', async () => {
    const entities: Entities = { 'blk-f2a': makeBlock({ id: 'blk-f2a', childSessionId: 'child-f2a' }) }
    const events: Array<Record<string, unknown>> = []
    const bridgeSeenAtDispatch: number[] = []
    const listener = (event: Event): void => {
      events.push((event as CustomEvent<Record<string, unknown>>).detail)
    }
    const dispatch = vi.fn((action: unknown) => {
      bridgeSeenAtDispatch.push(events.length)
      const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
      const current = entities[payload.id]
      if (current) entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
      return action
    })
    const deps = { dispatch, getState: () => ({ messageBlocks: { entities } }) }

    window.addEventListener('eureka:cluster-terminal', listener)
    // 2026-11-21 P5：帧路径默认改为 inline（A/B 后回退）；本用例钉「bridge 先于块 dispatch」的
    // 观察面，显式走 deferred 臂（记录路径/帧路径同臂），断言语义不变。
    ;(globalThis as Record<string, unknown>).__eureka_terminal_frame_block_mode = 'deferred'
    const pending = handleSubagentTerminal(
      buildFrame({
        childSessionId: 'child-f2a',
        terminal: 'cancelled',
        terminalProjection: { confirmedAt: '2026-11-18T00:00:10.000Z', frameId: 'trm_f2a', actor: 'human' }
      }),
      deps
    )
    try {
      // 等模块工厂挂起（仍**未 resolve**）后观察同步收敛段。
      await vi.waitFor(() => expect(gate.release).toBeTypeOf('function'), { timeout: 1000 })

      // 同步收敛（模块尚未 resolve）：改前实现此处 dispatch=0（先 await import）。
      expect(dispatch, '模块未 resolve 时块已 dispatch（批量同步段）').toHaveBeenCalledTimes(1)
      expect(events, 'bridge 已先于 dispatch 派发').toHaveLength(1)
      expect(bridgeSeenAtDispatch, 'dispatch 发生时 bridge 已发').toEqual([1])
      expect(gate.persistCalls, 'persist 不得先于收敛段').toHaveLength(0)

      // 反事实红锚：断言「模块未 resolve 时零 dispatch」（旧实现形态）⇒ 必须抛。
      const red = captureCounterfactualError(() => {
        expect(dispatch, '反事实：故意断言旧实现的零 dispatch').toHaveBeenCalledTimes(0)
      })
      expect(red).toBeInstanceOf(Error)

      gate.release?.()
      await expect(pending).resolves.toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })

      expect(gate.persistCalls).toHaveLength(1)
      expect(gate.persistCalls[0][0]).toBe('blk-f2a')
      expect(gate.persistCalls[0][1], 'persist 与 dispatch 用同一份 changes').toEqual(changesOf(dispatch))
    } finally {
      // 断言失败时工厂可能尚未挂起：有界等待后释放，避免留下悬挂模块 gate。
      if (!gate.released) {
        await vi
          .waitFor(() => expect(gate.release).toBeTypeOf('function'), { timeout: 1000 })
          .catch(() => undefined)
        gate.release?.()
      }
      await Promise.race([pending.catch(() => undefined), new Promise((resolve) => setTimeout(resolve, 500))])
      window.removeEventListener('eureka:cluster-terminal', listener)
      delete (globalThis as Record<string, unknown>).__eureka_terminal_frame_block_mode
    }
  })

  it('F2-SERIAL-ORDER 串行臂逐块 await persist（模块已 resolve；顺序/次数与旧行为一致）', async () => {
    // 上一案已释放模块工厂 ⇒ 此处 import 立即 resolve；用 persist hold 观察逐块串行。
    setSerial(true)
    gate.hold = true
    const entities: Entities = {
      'blk-f2s1': makeBlock({ id: 'blk-f2s1', childSessionId: 'child-f2s' }),
      'blk-f2s2': makeBlock({ id: 'blk-f2s2', childSessionId: 'child-f2s' })
    }
    const dispatch = vi.fn((action: unknown) => {
      const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
      const current = entities[payload.id]
      if (current) entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
      return action
    })
    const deps = { dispatch, getState: () => ({ messageBlocks: { entities } }) }
    markSubagentStopIntents(['child-f2s'])

    const pending = handleSubagentTerminal(buildFrame({ childSessionId: 'child-f2s', terminal: 'failed' }), deps)
    await vi.waitFor(() => expect(dispatch).toHaveBeenCalled(), { timeout: 3000 })

    expect(dispatch, '串行：块2 被 await persist(块1) 阻断').toHaveBeenCalledTimes(1)
    expect(gate.persistCalls.map((call) => call[0])).toEqual(['blk-f2s1'])
    expect(isSubagentStopIntentActive('child-f2s'), '串行：settle/clear 排队于全部 persist 之后').toBe(true)

    gate.releasePersist()
    await expect(pending).resolves.toMatchObject({ accepted: true, matched: 2, written: 2, skipped: 0 })
    __flushDeferredTerminalFrameBlocksForTests()
    expect(dispatch).toHaveBeenCalledTimes(2)
    expect(gate.persistCalls.map((call) => call[0])).toEqual(['blk-f2s1', 'blk-f2s2'])
    expect(isSubagentStopIntentActive('child-f2s')).toBe(false)
  })

  it('F2-REDLINE succeeded 帧不桥接 facts（terminalFacts 值域仅 cancelled/failed）', async () => {
    const entities: Entities = { 'blk-f2c': makeBlock({ id: 'blk-f2c', childSessionId: 'child-f2c' }) }
    const events: Array<Record<string, unknown>> = []
    const listener = (event: Event): void => {
      events.push((event as CustomEvent<Record<string, unknown>>).detail)
    }
    const dispatch = vi.fn((action: unknown) => {
      const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
      const current = entities[payload.id]
      if (current) entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
      return action
    })
    const deps = { dispatch, getState: () => ({ messageBlocks: { entities } }) }

    window.addEventListener('eureka:cluster-terminal', listener)
    try {
      await handleSubagentTerminal(
        buildFrame({
          childSessionId: 'child-f2c',
          terminal: 'succeeded',
          terminalProjection: { confirmedAt: '2026-11-18T00:00:10.000Z' }
        }),
        deps
      )
      __flushDeferredTerminalFrameBlocksForTests()
      expect(dispatch).toHaveBeenCalledTimes(1)
      expect(changesOf(dispatch).status).toBe(MessageBlockStatus.DONE)
      expect(events, 'succeeded ⇒ 不产 facts 事件').toHaveLength(0)
    } finally {
      window.removeEventListener('eureka:cluster-terminal', listener)
    }
  })
})
