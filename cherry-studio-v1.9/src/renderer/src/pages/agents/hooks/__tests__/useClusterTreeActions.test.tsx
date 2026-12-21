/**
 * f27 WP-D → W1-β R2-1（2026-10-24）：集群树动作 hook（M13 单步原子终止）。
 *
 * 契约真相源：
 *   - test_reports/f27/v10_3_contract/m13/contract.md（CORE-C2/C3 + H1=A）
 *   - test_reports/f27/r2r3/g2/GROUP_CONTRACT.md §1/§4.1
 *
 * 旧口径（二步式 terminate + sendParentMessage、failed(human_aborted)）已退役；
 * 逐字引文保留在 test_reports/f27/r2r3/g2/wp-1/REPORT.md §反向锁。
 *
 * 机测纪律（§4.13）：器械自检（IPC 命中计数）+ 红先证（反事实断言期望 AssertionError）。
 * 浏览器模式（真实 Chromium）——§4.8。
 */
import { renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { projectSubagentState, subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { __resetTerminalEventQueueForTests } from '@renderer/services/subagent/terminalEventQueue'

import {
  applyTerminalRecordToRenderer,
  __resetTerminalBlockDeferForTests,
  useClusterTreeActions,
  type ClusterTerminateOptions,
  type TerminalRecord
} from '../useClusterTreeActions'
// P5 叶 H：record 路径 store-before-VM 观测面（真实 per-node store）。
import {
  __resetNodeFactsStoreForTests,
  getNodeFact,
  isUsableNodeFact,
  subscribeNodeFacts
} from '../../../../../../../../modules/模块12_集群树可视化/src/view/nodeFactsStore'

const mocks = {
  clusterTerminateNode: vi.fn(),
  clusterSendParentMessage: vi.fn()
}

// f39 2.0.0：run 级 record；target 有运行 run ⇒ target 进入 affected（A1），
// targetRunId 记录 target run，cascade 只覆盖后代 run。
const RECORD: TerminalRecord = {
  frameId: 'trm_hook_0001',
  idempotencyKey: 'term:child-1:req_hook',
  targetSessionId: 'child-1',
  parentSessionId: 'parent-1',
  scope: 'subtree',
  affected: ['child-1'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-24T02:00:00.000Z',
  confirmedAt: '2026-10-24T02:00:01.000Z',
  evidence: [
    { kind: 'action_receipt', id: 'act:trm_hook_0001', source: 'main', at: '2026-10-24T02:00:00.000Z' },
    { kind: 'idle_confirm', id: 'idle:ses_child_1:2026-10-24T02:00:01.000Z', source: 'kernel', at: '2026-10-24T02:00:01.000Z' }
  ],
  note: 'note',
  tags: ['t'],
  reasonCode: 'human_note',
  targetRunId: 'run:child-1:1',
  targetTurnId: null,
  targetTurnSource: 'unassigned',
  affectedRuns: [
    { sessionId: 'child-1', runId: 'run:child-1:1', state: 'cancelled', cause: 'human_terminated' }
  ],
  kernelOnlySessionIds: [],
  cascade: []
}

/** 按被终止 session 生成 f39 record（record 的 target 必须与调用目标一致）。 */
function f39Record(target: string, over: Partial<TerminalRecord> = {}): TerminalRecord {
  return {
    ...RECORD,
    targetSessionId: target,
    affected: [target],
    targetRunId: `run:${target}:1`,
    affectedRuns: [
      { sessionId: target, runId: `run:${target}:1`, state: 'cancelled', cause: 'human_terminated' }
    ],
    kernelOnlySessionIds: [],
    cascade: [],
    ...over
  }
}

const COMPLIANT_RESULT = { ok: true, state: 'cancelled', scope: 'subtree', record: RECORD }

/** window.api.agentSessionStream 桩（同 AgentChat.test 的 defineProperty 先例）。 */
function installApi(opts?: { withoutClusterActions?: boolean }): void {
  const streamApi: Record<string, unknown> = {}
  if (!opts?.withoutClusterActions) {
    streamApi.clusterTerminateNode = mocks.clusterTerminateNode
    streamApi.clusterSendParentMessage = mocks.clusterSendParentMessage
  }
  Object.defineProperty(window, 'api', {
    value: { ...(window as { api?: object }).api, agentSessionStream: streamApi },
    configurable: true,
    writable: true
  })
}

beforeEach(() => {
  mocks.clusterTerminateNode.mockReset().mockResolvedValue(COMPLIANT_RESULT)
  mocks.clusterSendParentMessage.mockReset().mockResolvedValue({ delivered: true })
  installApi()
})

describe('f27 R2-1：useClusterTreeActions（M13 单步）', () => {
  it('单步：terminateNode 固定 4 实参且同帧 options 透传（activity-scoped subtree）', async () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const options: ClusterTerminateOptions = { note: 'n', tags: ['t'], reasonCode: 'direction_drift', idempotencyKey: 'k1' }

    const terminated = await result.current.terminateNode('child-1', 'subtree', options)

    expect(mocks.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    expect(mocks.clusterTerminateNode).toHaveBeenCalledWith('child-1', 'subtree', 'session-main', options)
    expect(terminated).toMatchObject({ ok: true, state: 'cancelled', scope: 'subtree' })
    expect(mocks.clusterSendParentMessage, 'R-M13-01：终止动作零父留言 IPC').not.toHaveBeenCalled()
    // 红先证：故意断言 options 未随行 —— 必抛
    expect(() => expect(mocks.clusterTerminateNode.mock.calls[0][3]).toBeUndefined()).toThrow()
  })

  it('legacy node 输入被 coerce 为 subtree（f39 T1：产品路径无 node 执行分支）', async () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    await result.current.terminateNode('child-1', 'node')
    expect(mocks.clusterTerminateNode.mock.calls[0]).toEqual(['child-1', 'subtree', 'session-main', {}])
    // 红先证：node 不得作为执行分支下发 —— 必抛
    expect(() => expect(mocks.clusterTerminateNode.mock.calls[0]).toEqual(['child-1', 'node', 'session-main', {}])).toThrow()
  })

  it('record 驱动：A1 affected 含 target + cascade 后代均收敛 cancelled', async () => {
    const child = 'child-record'
    const grandchild = 'child-record-grandchild'
    for (const id of [child, grandchild]) {
      subagentStateRegistry.remove(id)
      subagentStateRegistry.ingestBlockStatus(id, 'writing')
    }
    mocks.clusterTerminateNode.mockResolvedValueOnce({
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      record: f39Record(child, {
        affected: [child, grandchild],
        affectedRuns: [
          { sessionId: child, runId: `run:${child}:1`, state: 'cancelled', cause: 'human_terminated' },
          { sessionId: grandchild, runId: `run:${grandchild}:1`, state: 'cancelled', cause: 'cascade' }
        ],
        cascade: [{ sessionId: grandchild, runId: `run:${grandchild}:1`, state: 'cancelled', cause: 'cascade' }]
      })
    })
    const { result } = renderHook(() => useClusterTreeActions('session-main'))

    await result.current.terminateNode(child, 'subtree')

    const projected = projectSubagentState(child) as { state: string; failureKind?: string }
    expect(projected.state).toBe('cancelled')
    expect(projected.failureKind).not.toBe('human_aborted')
    expect(projectSubagentState(grandchild).state, 'cascade 后代同步收敛').toBe('cancelled')
    expect(subagentStateRegistry.get(child).lastEvidence).toMatchObject({
      kind: 'action_receipt',
      source: 'main_process_action',
      id: RECORD.frameId
    })
  })

  it('targetRunId 可选：省略 targetRunId 仍按 affectedRuns/affected 收敛 target', async () => {
    const child = 'child-no-target-run'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const record = f39Record(child)
    delete record.targetRunId
    mocks.clusterTerminateNode.mockResolvedValueOnce({ ok: true, state: 'cancelled', scope: 'subtree', record })
    const { result } = renderHook(() => useClusterTreeActions('session-main'))

    await result.current.terminateNode(child, 'subtree')
    expect(projectSubagentState(child).state).toBe('cancelled')
  })

  it('record 缺失 + ok/cancelled：动作收据纠偏 cancelled（不伪造 record）', async () => {
    mocks.clusterTerminateNode.mockResolvedValueOnce({ ok: true, state: 'cancelled', scope: 'subtree' })
    const child = 'child-no-record'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('session-main'))

    const terminated = (await result.current.terminateNode(child, 'subtree')) as { record?: unknown }
    expect(terminated.record, 'R-M13-25：不伪造 record').toBeUndefined()
    expect(projectSubagentState(child).state).toBe('cancelled')
  })

  it('record 缺失 + unknown：不纠偏（unknown 不得读成已终止）', async () => {
    mocks.clusterTerminateNode.mockResolvedValueOnce({ ok: false, state: 'unknown', scope: 'subtree' })
    const child = 'child-unknown'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('session-main'))

    await result.current.terminateNode(child, 'subtree')
    expect(projectSubagentState(child).state).toBe('running')
    // 红先证：故意断言被纠偏 —— 必抛
    expect(() => expect(projectSubagentState(child).state).toBe('cancelled')).toThrow()
  })

  it('failed record：registry failed + failureKind=error（仅 failed 给 kind）', async () => {
    const child = 'child-failed-record'
    mocks.clusterTerminateNode.mockResolvedValueOnce({
      ok: true,
      state: 'failed',
      scope: 'subtree',
      record: f39Record(child, {
        actor: 'guard',
        state: 'failed',
        cause: 'timeout',
        affectedRuns: [{ sessionId: child, runId: `run:${child}:1`, state: 'failed', cause: 'timeout' }]
      })
    })
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useClusterTreeActions('session-main'))

    await result.current.terminateNode(child, 'subtree')
    expect(projectSubagentState(child)).toMatchObject({ state: 'failed', failureKind: 'error' })
  })

  it('越权 fail-loud：终止 IPC 拒绝原样上抛（不吞）', async () => {
    mocks.clusterTerminateNode.mockRejectedValueOnce(
      new Error("Error invoking remote method 'agent-session-stream:cluster-terminate': Error: 越权控制被拒 (FORBIDDEN)")
    )
    const { result } = renderHook(() => useClusterTreeActions('session-attacker'))
    await expect(result.current.terminateNode('victim-node', 'subtree')).rejects.toThrow('FORBIDDEN')
  })

  it('缺 actor：hook 入口 fail-loud（不发 IPC）', async () => {
    const { result } = renderHook(() => useClusterTreeActions(''))
    await expect(result.current.terminateNode('child-1', 'subtree')).rejects.toThrow('actorSessionId')
    expect(mocks.clusterTerminateNode).not.toHaveBeenCalled()
  })

  it('接口缺失：preload 面无 clusterTerminateNode ⇒ 显式抛错（不静默 no-op）', async () => {
    installApi({ withoutClusterActions: true })
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    await expect(result.current.terminateNode('child-1', 'subtree')).rejects.toThrow('cluster')
    expect(mocks.clusterSendParentMessage).not.toHaveBeenCalled()
  })

  it('动作面键只有 terminateNode（无 legacy 父留言键）', () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    expect(Object.keys(result.current)).toEqual(['terminateNode'])
  })
})

// ============ P5 叶 H：store-before-VM（record 路径：store 写入先于 driveTo）============
// 观测面：① per-node store 订阅（真实 store）；② registry `driveTo`（收敛的突变点）。
// 参照通道：OFF 臂（`__eureka_p5_store_first === false` = 改前顺序）。
describe('P5-H store-before-VM（record 路径）', () => {
  const g = globalThis as unknown as Record<string, unknown>
  const capture = (fn: () => void): unknown => {
    try {
      fn()
      return undefined
    } catch (error) {
      return error
    }
  }

  const seedWriting = (child: string): void => {
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
  }

  const recordDriveTo = (order: string[]): { restore: () => void } => {
    const original = subagentStateRegistry.driveTo.bind(subagentStateRegistry)
    const spy = vi.spyOn(subagentStateRegistry, 'driveTo').mockImplementation(((...args: unknown[]) => {
      order.push('driveTo')
      return (original as (...a: unknown[]) => unknown)(...args)
    }) as never)
    return { restore: () => spy.mockRestore() }
  }

  beforeEach(() => {
    __resetNodeFactsStoreForTests()
    delete g.__eureka_p5_store_first
  })

  afterEach(() => {
    __resetNodeFactsStoreForTests()
    delete g.__eureka_p5_store_first
    __resetTerminalBlockDeferForTests()
    __resetTerminalEventQueueForTests()
    subagentStateRegistry.clear()
    vi.restoreAllMocks()
  })

  it('ON：store 写入（fact）先于 driveTo；目标是可用终态事实', () => {
    const child = 'child-store-first-record'
    seedWriting(child)
    const order: string[] = []
    const unsub = subscribeNodeFacts(child, () => order.push('fact'))
    const { restore } = recordDriveTo(order)
    try {
      applyTerminalRecordToRenderer(f39Record(child))

      expect(order, 'store 写入先于 driveTo（flip 依据先就位）').toEqual(['fact', 'driveTo'])
      const fact = getNodeFact(child)
      expect(isUsableNodeFact(fact), 'store 事实可用于终态显示').toBe(true)
      expect(fact?.terminalState).toBe('cancelled')

      // 反事实红锚：若 store-first 未写 store，则「fact 先于 driveTo」必不成立（判据非恒真）。
      const red = capture(() => expect(order).not.toContain('fact'))
      expect(red).toBeInstanceOf(Error)
    } finally {
      restore()
      unsub()
    }
  })

  it('OFF（对照臂红）：不提前写 store ⇒ 无 fact，driveTo 照旧收敛', () => {
    g.__eureka_p5_store_first = false
    const child = 'child-store-first-record-off'
    seedWriting(child)
    const order: string[] = []
    const unsub = subscribeNodeFacts(child, () => order.push('fact'))
    const { restore } = recordDriveTo(order)
    try {
      applyTerminalRecordToRenderer(f39Record(child))

      expect(getNodeFact(child), 'OFF：不提前写 store').toBeUndefined()
      expect(order, 'OFF：没有 store 写入（仅 driveTo）').toEqual(['driveTo'])
      expect(projectSubagentState(child).state, 'OFF：driveTo 照旧收敛').toBe('cancelled')

      // 对照臂红：ON 判据（fact 先于 driveTo）在 OFF 臂上必须不成立。
      const red = capture(() => expect(order).toEqual(['fact', 'driveTo']))
      expect(red).toBeInstanceOf(Error)
    } finally {
      restore()
      unsub()
    }
  })
})
