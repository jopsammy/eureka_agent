import { renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { __resetTerminalEventQueueForTests } from '@renderer/services/subagent/terminalEventQueue'
import { MessageBlockType } from '@renderer/types/newMessage'

import {
  __flushDeferredTerminalBlocksForTests,
  __resetTerminalBlockDeferForTests,
  useClusterTreeActions
} from '../useClusterTreeActions'

const record = {
  frameId: 'trm_r7_sync',
  idempotencyKey: 'term:child-r7:1',
  targetSessionId: 'child-r7',
  parentSessionId: 'root-r7',
  scope: 'node' as const,
  affected: [],
  actor: 'human' as const,
  state: 'cancelled' as const,
  cause: 'human_terminated' as const,
  requestedAt: '2026-10-25T00:00:00.000Z',
  confirmedAt: '2026-10-25T00:00:01.000Z',
  evidence: [],
  note: '方向调整',
  tags: [],
  reasonCode: 'direction_drift' as const
}

const dispatch = vi.fn()
const block = {
  id: 'block-r7',
  messageId: 'm-r7',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-25T00:00:00.000Z',
  status: 'writing',
  subagent: { name: 'worker', kind: 'task' },
  ref: 'R7',
  childSessionId: 'child-r7',
  task: 'task'
}

describe('R7 终止同帧收敛父块', () => {
  beforeEach(() => {
    // P5 B_render（dev-77）：默认 deferred 臂——父块投影排入下一个宏任务，测试显式 flush。
    ;(globalThis as Record<string, unknown>).__eureka_terminal_block_mode = 'deferred'
    __resetTerminalBlockDeferForTests()
    __resetTerminalEventQueueForTests()
    dispatch.mockReset()
    Object.defineProperty(window, 'store', {
      configurable: true,
      value: {
        getState: () => ({ messageBlocks: { entities: { 'block-r7': block } } }),
        dispatch
      }
    })
    Object.defineProperty(window, 'api', {
      configurable: true,
      value: {
        agentSessionStream: {
          clusterTerminateNode: vi.fn().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node', record })
        }
      }
    })
  })

  afterEach(() => {
    __resetTerminalBlockDeferForTests()
    __resetTerminalEventQueueForTests()
    delete (globalThis as Record<string, unknown>).__eureka_terminal_block_mode
  })

  it('record 确认后同一 tick 把 WRITING 父块写成 cancelled + 人类可读 decision', async () => {
    const { result } = renderHook(() => useClusterTreeActions('root-r7'))
    await result.current.terminateNode('child-r7', 'node')
    // deferred 臂：父块投影延后到下一个宏任务；同宏任务内显式 flush（不引入 sleep）。
    __flushDeferredTerminalBlocksForTests()

    expect(dispatch, '自检：父块写动作确实发生').toHaveBeenCalledTimes(1)
    expect(dispatch.mock.calls[0][0]).toMatchObject({
      type: 'messageBlocks/updateOneBlock',
      payload: {
        id: 'block-r7',
        changes: { status: 'cancelled', decision: '人类终止 · 方向不对 · 方向调整' }
      }
    })
    expect(() => expect(dispatch).not.toHaveBeenCalled()).toThrow()
  })

  it('已有真实 decision 不被终止摘要覆盖；只收敛状态', async () => {
    const realBlock = { ...block, decision: '上级真实汇报内容' }
    Object.defineProperty(window, 'store', {
      configurable: true,
      value: {
        getState: () => ({ messageBlocks: { entities: { 'block-r7': realBlock } } }),
        dispatch
      }
    })
    const { result } = renderHook(() => useClusterTreeActions('root-r7'))
    await result.current.terminateNode('child-r7', 'node')
    __flushDeferredTerminalBlocksForTests()

    expect(dispatch).toHaveBeenCalledTimes(1)
    const changes = (dispatch.mock.calls[0][0] as { payload: { changes: Record<string, unknown> } }).payload.changes
    expect(changes.status).toBe('cancelled')
    expect(changes).not.toHaveProperty('decision')
    expect(() => expect(changes.decision).toBe('人类终止')).toThrow()
  })
})
