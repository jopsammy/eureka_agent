/**
 * F20 W3-phase2（2026-10-09）—— `subagentTerminal` 受理串行化修复 · 红先证两跑 + 消融。
 *
 * 变更文档：.trae/documents/20261009_模块8_F20W3subagentTerminal串行化修复.md（issue_id 模块8-20261009-01）
 * 依据：W3-phase1 报告 §2.3/§2.4/§3.1（⑤ 产品段 ~0.548s = 块间 await persistFields ~0.386s + settle/clear 尾随 ~0.166s）
 *   + 协同 MD §13.1-4 / §13.2-3 / §14.1（刀口 = subagentTerminal.ts:161-204，F20 自有 C2 资产）。
 * 纪律：显式遵循 `.opencode/skills/popper-sword-coding`——观测层先于判定层 / 红先证两跑 / 消融证「串行」为因 /
 *   窗口与结构判据可复算（本条判据为**结构性**、无时间窗口常量 ⇒ 无拍脑袋常量）。
 *
 * 结构性判据（确定性，非 sleep 撞概率）：
 *   把 `db.message_blocks.update` 置为「未决（held）」——批量路径下两块 dispatch 与 settle/clear 发生于
 *   persist 决出**之前**（同一同步 tick）；串行路径下块2 被 `await persistFields(块1)` 阻断、settle/clear 排队其后。
 *   ⇒ 观测「persist 未决时 dispatch 次数 / intent 是否已清 / registry 是否已 settle」即可**结构性区分**两路径。
 *
 * 两跑：
 *   RED  （vs 改前代码，默认串行）= W3-BATCH 反事实断言按预期 AssertionError（块2 未 dispatch）；
 *   GREEN（vs 改后代码，默认批量）= W3-BATCH 通过 + 反事实红锚真实抛出；
 *   消融（__f20_term_serial=on）= 串行重现（证「串行」为因，非其他）。
 */
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const dbStat = vi.hoisted(() => {
  const state = {
    updateCalls: [] as Array<[string, Record<string, unknown>]>,
    hold: false,
    resolvers: [] as Array<() => void>,
    reset() {
      state.updateCalls.length = 0
      state.hold = false
      state.resolvers.length = 0
    },
    release() {
      const pending = state.resolvers
      state.resolvers = []
      state.hold = false
      for (const resolve of pending) resolve()
    }
  }
  return state
})

vi.mock('@renderer/databases', () => {
  const table = {
    update: (id: string, fields: Record<string, unknown>) => {
      dbStat.updateCalls.push([id, fields])
      if (dbStat.hold) {
        return new Promise<number>((resolve) => {
          dbStat.resolvers.push(() => resolve(1))
        })
      }
      return Promise.resolve(1)
    },
    put: async () => {},
    get: async () => undefined,
    bulkPut: async () => {}
  }
  return { default: { message_blocks: table }, db: { message_blocks: table } }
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

// ============ 器械 ============

type Entities = Record<string, MessageBlock | undefined>

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-09T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'subagent-x', kind: 'task' },
  ref: 'task-ref-1',
  childSessionId: 'child-1',
  task: '测试委派任务',
  ...overrides
})

function makeDeps(entities: Entities) {
  const dispatch = vi.fn((action: unknown) => {
    const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
    const current = entities[payload.id]
    if (current) {
      entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
    }
    return action
  })
  return { deps: { dispatch, getState: () => ({ messageBlocks: { entities } }) }, dispatch }
}

const buildFrame = (overrides: Partial<SubagentTerminalRawValue> = {}): SubagentTerminalRawValue => {
  const terminal = overrides.terminal ?? 'failed'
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

const changesOf = (dispatch: ReturnType<typeof vi.fn>): Record<string, unknown> =>
  (dispatch.mock.calls[0][0] as { payload: { changes: Record<string, unknown> } }).payload.changes

/** 反事实红锚工具（判据非恒真）：执行「故意断言错的期望」，返回捕获到的错误（须非空）。 */
const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}
const logRedAnchor = (label: string, error: unknown): void => {
  console.log(`[W3 红锚] ${label} 反事实 AssertionError:`, error instanceof Error ? error.message : String(error))
}

/** 让挂起的微任务/宏任务（动态 import + 同步批次）跑到稳定点；persist 未决时不会推进过 await。 */
const flush = async (): Promise<void> => {
  for (let i = 0; i < 25; i += 1) {
    await Promise.resolve()
    await new Promise((resolve) => setTimeout(resolve, 0))
  }
}

/**
 * 等待 handler 越过「动态 import + 首个 dispatch」——消除首帧模块加载/调度方差（大套件并行下
 * 单靠固定 flush 次数不稳：实测并行跑 `got 0 times`）。批量路径下首个 dispatch 后其余块在同一
 * 同步 tick 完成 ⇒ `waitFor(首次 dispatch) + flush` 即可判别批量(全) vs 串行(仅块1)。
 */
const waitForFirstDispatch = async (dispatch: ReturnType<typeof vi.fn>): Promise<void> => {
  await vi.waitFor(() => expect(dispatch).toHaveBeenCalled(), { timeout: 3000, interval: 5 })
  await flush()
}

/** 预暖动态 import（delegationAbort）——消除首帧模块加载方差。 */
beforeAll(async () => {
  await import('@renderer/services/delegationAbort')
})

const setSerial = (on: boolean): void => {
  const g = globalThis as Record<string, unknown>
  if (on) {
    g.__f20_term_serial = true
  } else {
    delete g.__f20_term_serial
  }
}

beforeEach(() => {
  dbStat.reset()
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

// ============ W3-BATCH：批量先行（判别性主判据）============
describe('W3 受理去串行（批量 dispatch 先行 + settle/clear 同 tick + persist 末尾并行）', () => {
  it('W3-BATCH persist 未决时两块均已 dispatch + settle/clear 已执行（批量路径判别）', async () => {
    const entities: Entities = {
      'blk-w3a': makeBlock({ id: 'blk-w3a', childSessionId: 'child-w3a' }),
      'blk-w3b': makeBlock({ id: 'blk-w3b', childSessionId: 'child-w3a' })
    }
    const { deps, dispatch } = makeDeps(entities)
    markSubagentStopIntents(['child-w3a'])
    dbStat.hold = true

    const frame = buildFrame({ childSessionId: 'child-w3a', terminal: 'failed', reason: 'human_aborted' })
    const pending = handleSubagentTerminal(frame, deps)
    await waitForFirstDispatch(dispatch)

    // —— 判别性主断言（RED 改前红：串行 ⇒ 仅块1 dispatch）——
    expect(dispatch, '批量：persist 未决时两块同 tick dispatch').toHaveBeenCalledTimes(2)
    expect(dbStat.updateCalls, '批量：两块 persist 均已发起（不成夹心）').toHaveLength(2)
    expect(
      subagentStateRegistry.project('child-w3a').state,
      'settle 未排队于 persist 之后（同 tick）'
    ).toBe('failed')
    expect(isSubagentStopIntentActive('child-w3a'), 'clear 未排队于 persist 之后（同 tick）').toBe(false)

    dbStat.release()
    await expect(pending).resolves.toMatchObject({ accepted: true, matched: 2, written: 2, skipped: 0 })
    expect((entities['blk-w3a'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.FAILED)
    expect((entities['blk-w3b'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.FAILED)

    // 反事实红锚（判据非恒真）：断言「仅块1 dispatch」（= 串行间隙存在）⇒ 批量态期望 AssertionError
    const red = captureCounterfactualError(() => {
      expect(dispatch, '反事实：故意断言串行间隙（仅块1 dispatch）').toHaveBeenCalledTimes(1)
    })
    expect(red).toBeInstanceOf(Error)
    logRedAnchor('W3-BATCH', red)
  })

  it('W3-ABLATE 消融：__f20_term_serial=on ⇒ 块间串行重现（证「串行」为因）', async () => {
    setSerial(true)
    const entities: Entities = {
      'blk-w3c': makeBlock({ id: 'blk-w3c', childSessionId: 'child-w3c' }),
      'blk-w3d': makeBlock({ id: 'blk-w3d', childSessionId: 'child-w3c' })
    }
    const { deps, dispatch } = makeDeps(entities)
    markSubagentStopIntents(['child-w3c'])
    dbStat.hold = true

    const frame = buildFrame({ childSessionId: 'child-w3c', terminal: 'failed', reason: 'human_aborted' })
    const pending = handleSubagentTerminal(frame, deps)
    await waitForFirstDispatch(dispatch)

    // 串行路径：块2 被 await persistFields(块1) 阻断；settle/clear 排队于全部 persist 之后
    expect(dispatch, '串行：仅块1 dispatch（块2 被 persist 等待阻断）').toHaveBeenCalledTimes(1)
    expect(dbStat.updateCalls, '串行：仅块1 persist 发起').toHaveLength(1)
    expect(isSubagentStopIntentActive('child-w3c'), '串行：clear 排队于 persist 后（intent 仍在）').toBe(true)
    expect(subagentStateRegistry.project('child-w3c').state).not.toBe('failed')

    dbStat.release()
    await expect(pending).resolves.toMatchObject({ accepted: true, matched: 2, written: 2, skipped: 0 })
  })

  it('W3-INVARIANTS 批量路径下不变量保持：分权跳过（禁降级）/ 字段写入 / 幂等', async () => {
    const entities: Entities = {
      'blk-i1': makeBlock({ id: 'blk-i1', childSessionId: 'child-i1' }),
      // 受保护（DONE）⇒ 禁降级跳过
      'blk-i2': makeBlock({ id: 'blk-i2', childSessionId: 'child-i1', status: MessageBlockStatus.DONE })
    }
    const { deps, dispatch } = makeDeps(entities)
    const frame = buildFrame({
      childSessionId: 'child-i1',
      terminal: 'failed',
      reason: 'human_aborted',
      decision: '停止确证：子会话已被人类中止'
    })

    const r1 = await handleSubagentTerminal(frame, deps)
    __flushDeferredTerminalFrameBlocksForTests()
    expect(r1).toMatchObject({ accepted: true, matched: 2, written: 1, skipped: 1 })
    expect(dispatch, '受保护块禁降级跳过').toHaveBeenCalledTimes(1)
    expect(changesOf(dispatch)).toMatchObject({
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted',
      decision: '停止确证：子会话已被人类中止'
    })
    expect(dbStat.updateCalls).toEqual([
      [
        'blk-i1',
        { status: MessageBlockStatus.FAILED, failureReason: 'human_aborted', decision: '停止确证：子会话已被人类中止' }
      ]
    ])
    expect((entities['blk-i2'] as SubagentMessageBlock).status, 'DONE 零回退').toBe(MessageBlockStatus.DONE)

    // 幂等：同值重复帧 ⇒ 零新增写
    const r2 = await handleSubagentTerminal(frame, deps)
    expect(r2).toMatchObject({ matched: 2, written: 0, skipped: 2 })
    expect(dispatch, '重复帧 = 一次写入').toHaveBeenCalledTimes(1)
    expect(dbStat.updateCalls).toHaveLength(1)
    expect(subagentStateRegistry.project('child-i1').state).toBe('failed')
  })

  it('W3-FAIL-CLOSED 域外载荷在批量改造后仍零写入（fail-closed 未被去串行破坏）', async () => {
    const entities: Entities = { 'blk-fc': makeBlock({ id: 'blk-fc', childSessionId: 'child-fc' }) }
    const { deps, dispatch } = makeDeps(entities)
    markSubagentStopIntents(['child-fc'])
    const invalid = { ...buildFrame({ childSessionId: 'child-fc' }), terminal: 'bogus' }
    const result = await handleSubagentTerminal(invalid, deps)
    expect(result.accepted).toBe(false)
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbStat.updateCalls).toHaveLength(0)
    expect(isSubagentStopIntentActive('child-fc'), '拒绝帧不清 intent').toBe(true)
  })
})
