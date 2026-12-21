/**
 * R0-2（W1-β / G0）红基线 → R2-1（W1-β / G2）M13 重基：
 * H1=A + H2=E（CORE-C2 `TerminalRecord` / CORE-C3 同 record 投影）。
 *
 * 契约真相源（M13 修订版）：test_reports/f27/v10_3_contract/m13/contract.md
 *   §2.2（15 字段 / 理由字段 camelCase / 退役字段）、§2.3（同一 record 投影）、§4（§5/§6）
 *   + G2 GROUP_CONTRACT §1/§4.1。
 *
 * 旧期望口径已退役（逐字引文保留于 wp-1/REPORT.md §反向锁）：
 *   - 旧 `reason_code` / `reason_text` / `atomic` / `transactionId` / `frameId` 同帧载荷；
 *   - 旧并列 `receipt` 对象（`receiptId` / `delivery` / `user_messages_added` / …）；
 *   - 旧 `failed(human_aborted)` 终态口径。
 *
 * 纪律：只消费生产 hook（`useClusterTreeActions`）与状态机（`subagentStateRegistry`）；
 * 以 window.api mock 捕获 IPC；RED→GREEN 共用断言组。
 */
import { renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { projectSubagentState, subagentStateRegistry } from '@renderer/services/subagent/subagentState'

import { useClusterTreeActions, type ClusterTerminateOptions } from '../useClusterTreeActions'

const mocks = {
  clusterTerminateNode: vi.fn(),
  clusterSendParentMessage: vi.fn()
}

function installApi(): void {
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        clusterTerminateNode: mocks.clusterTerminateNode,
        clusterSendParentMessage: mocks.clusterSendParentMessage
      }
    },
    configurable: true,
    writable: true
  })
}

// ============ M13 冻结常量（与 fixtures 对齐） ============

const RECORD_FIELDS: readonly string[] = [
  'frameId',
  'idempotencyKey',
  'targetSessionId',
  'parentSessionId',
  'scope',
  'affected',
  'actor',
  'state',
  'cause',
  'requestedAt',
  'confirmedAt',
  'evidence',
  'note',
  'tags',
  'reasonCode'
]

/** R-M13-05 / §2.2.3：退役字段与投影常量不得出现在 record 上。 */
const FORBIDDEN_RECORD_KEYS: readonly string[] = [
  'transactionId',
  'receiptId',
  'atomic',
  'createdAt',
  'terminal',
  'parentProjection',
  'delivery',
  'user_messages_added',
  'userMessagesAdded',
  'parent_interrupted',
  'parentInterrupted',
  'promptCalls',
  'parent_user_msg_diff',
  'parentUserMsgDiff',
  'parent_turn_state',
  'parentTurnState',
  'terminal_irreversible',
  'idempotency_key',
  'reason',
  'reason_code',
  'reason_text',
  'frame',
  'receipt'
]

const TERMINATION_OPTIONS: ClusterTerminateOptions = {
  note: '方向不对了',
  tags: ['direction_drift', 'human_stop'],
  reasonCode: 'direction_drift',
  idempotencyKey: 'term:ses_child_b:req_002'
}

const COMPLIANT_RECORD = {
  frameId: 'trm_004',
  idempotencyKey: 'term:ses_child_b:req_002',
  targetSessionId: 'ses_child_b',
  parentSessionId: 'ses_parent',
  scope: 'subtree',
  affected: ['ses_child_c'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-23T00:00:00.000Z',
  confirmedAt: '2026-10-23T00:00:01.000Z',
  evidence: [
    { kind: 'action_receipt', id: 'act:trm_004', source: 'main', at: '2026-10-23T00:00:00.000Z' },
    { kind: 'idle_confirm', id: 'idle:ses_child_b:2026-10-23T00:00:01.000Z', source: 'kernel', at: '2026-10-23T00:00:01.000Z' }
  ],
  note: '方向不对了',
  tags: ['direction_drift', 'human_stop'],
  reasonCode: 'direction_drift'
}

const COMPLIANT_RESULT = { ok: true, state: 'cancelled', scope: 'subtree', record: COMPLIANT_RECORD }

beforeEach(() => {
  mocks.clusterTerminateNode.mockReset().mockResolvedValue(COMPLIANT_RESULT)
  mocks.clusterSendParentMessage.mockReset().mockResolvedValue({ delivered: true })
  installApi()
})

// ============ 断言组（RED 与 GREEN 共用） ============

/** A2 / §2.2.1：note/tags/reasonCode/idempotencyKey 与终态同一 IPC 同帧（camelCase）。 */
function assertSameFramePayload(callArgs: unknown[]): void {
  const payload = callArgs.find((arg) => arg !== null && typeof arg === 'object') as
    | Record<string, unknown>
    | undefined
  expect(payload, 'F-CORE-C2-NOTE-TAGS-REASON-01：终止 IPC 必须携带结构化同帧载荷').toBeDefined()
  expect(payload).toMatchObject({
    note: '方向不对了',
    tags: ['direction_drift', 'human_stop'],
    reasonCode: 'direction_drift'
  })
  expect(typeof payload?.idempotencyKey, '幂等键必填（camelCase）').toBe('string')
  // §2.2.3 / R-M13-16：旧理由字段与旧事务字段退役
  expect(payload, 'R-M13-16：不得出现 reason_code/reason_text/reason').not.toHaveProperty('reason_code')
  expect(payload, 'R-M13-16：不得出现 reason_text').not.toHaveProperty('reason_text')
  expect(payload, 'R-M13-16：不得出现 reason').not.toHaveProperty('reason')
  expect(payload, 'R-M13-07：不得出现 atomic 标志').not.toHaveProperty('atomic')
  expect(payload, 'R-M13-07：不得出现 transactionId').not.toHaveProperty('transactionId')
}

/** §2.2.1 / A1：record 15 字段齐备、不扩张、frameId 单一。 */
function assertTerminalRecord(record: Record<string, unknown> | undefined): void {
  expect(record, 'CORE-C2 / V-M4：终止结果必须携带 record').toBeDefined()
  expect(Object.keys(record as object).length, 'record 恰好 15 个顶层字段').toBe(15)
  expect(Object.keys(record as object).sort(), '字段集 = M13 冻结集（含 requestedAt/note/tags/reasonCode）').toEqual(
    [...RECORD_FIELDS].sort()
  )
  expect(typeof record?.frameId, 'frameId 非空').toBe('string')
  expect(typeof record?.idempotencyKey, 'idempotencyKey 必填').toBe('string')
  expect(typeof record?.requestedAt, 'requestedAt 属 15 public 字段').toBe('string')
  expect(typeof record?.confirmedAt, 'confirmedAt 必填').toBe('string')
  expect(record?.scope, 'scope 回显').toBe('subtree')

  const evidence = (record?.evidence ?? []) as Array<Record<string, unknown>>
  expect(Array.isArray(evidence) && evidence.length, 'R-M13-10：evidence ≥2').toBeGreaterThanOrEqual(2)
  const sources = new Set(evidence.map((item) => item.source))
  expect(sources.size, 'R-M13-10：至少 2 个不同 source（禁自证）').toBeGreaterThanOrEqual(2)
}

/** R-M13-05 / §2.3.3：投影常量不得成为 record 字段 + 父投递 IPC 0 次。 */
function assertNoProjectionConstants(record: Record<string, unknown>, parentCalls: unknown[][]): void {
  const present = FORBIDDEN_RECORD_KEYS.filter((key) => key in record)
  expect(present, 'R-M13-05：投影常量/退役字段不得写入 record').toEqual([])
  expect(parentCalls.length, 'R-M13-01：父留言 IPC = 0（终止单步）').toBe(0)
}

/** H1=A：人类终止 = cancelled + cause=human_terminated。 */
function assertHumanTerminal(record: Record<string, unknown> | undefined): void {
  expect(record?.actor, '人类路径 actor=human').toBe('human')
  expect(record?.state, 'H1=A：人类终止 state 必须是 cancelled').toBe('cancelled')
  expect(record?.cause, 'H1=A：cause 必须是 human_terminated').toBe('human_terminated')
}

describe('R2-1 / M13 重基：H2=E 单步原子终止帧 / H1=A 人类终止', () => {
  it('C2-01 F-CORE-C2-SENDPARENT-NEG-01：动作面不得暴露 sendParentMessage', () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const keys = Object.keys(result.current)
    expect(keys, '自检：动作面确实暴露键位').toContain('terminateNode')
    expect(keys, 'R-M13-01：动作面不得含 sendParentMessage').not.toContain('sendParentMessage')
    expect(keys, 'R-M13-01：动作面不得含 clusterSendParentMessage').not.toContain('clusterSendParentMessage')
    expect(keys.filter((key) => /parent_?message/i.test(key))).toEqual([])
  })

  it('C2-02 F-CORE-C2-NOTE-TAGS-REASON-01：camelCase 同帧载荷（含 idempotencyKey）', async () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    await result.current.terminateNode('ses_child_b', 'subtree', TERMINATION_OPTIONS)

    expect(mocks.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    assertSameFramePayload(mocks.clusterTerminateNode.mock.calls[0] as unknown[])
    // 红先证：故意断言旧 snake 字段存在 —— 必抛（退役判据非恒真）
    const payload = mocks.clusterTerminateNode.mock.calls[0][3] as unknown as Record<string, unknown>
    expect(() => expect(payload).toHaveProperty('reason_code')).toThrow()
  })

  it('C3-01 F-CORE-C2-FULL-RECORD-01：终止结果承载严格 record（15 字段）', async () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const terminated = (await result.current.terminateNode('ses_child_b', 'subtree')) as unknown as Record<string, unknown>
    assertTerminalRecord(terminated.record as unknown as Record<string, unknown> | undefined)
  })

  it('C3-02 F-CORE-C3-CONST-AS-FIELD-NEG-01：record 不含投影常量 + 父投递 IPC 0 次', async () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const terminated = (await result.current.terminateNode('ses_child_b', 'subtree')) as unknown as Record<string, unknown>
    assertNoProjectionConstants(
      terminated.record as unknown as Record<string, unknown>,
      mocks.clusterSendParentMessage.mock.calls as unknown[][]
    )
  })

  it('C3-03 F-CORE-C3-ACTOR-CAUSE-01：record.actor=human / cause=human_terminated', async () => {
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const terminated = (await result.current.terminateNode('ses_child_b', 'subtree')) as unknown as Record<string, unknown>
    assertHumanTerminal(terminated.record as unknown as Record<string, unknown> | undefined)
  })

  it('C2-03 F-CORE-C2-HUMAN-CANCELLED-01：人类终止 registry 状态必须是 cancelled', async () => {
    const child = 'r0red-human-state'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    // f39 activity-scoped（spec §2.0.2 / §2.1 A1）：运行中的 target 必在 affected；
    // 旧 fixture 缺 target 属过时口径（f39 spec §5.3 消费者审计：更新 fixture）。
    mocks.clusterTerminateNode.mockResolvedValueOnce({
      ...COMPLIANT_RESULT,
      record: { ...COMPLIANT_RECORD, targetSessionId: child, affected: [child] }
    })
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    await result.current.terminateNode(child, 'subtree')
    const record = projectSubagentState(child) as unknown as unknown as Record<string, unknown>
    expect(record.state, 'H1=A 人类终止 = cancelled（record driven）').toBe('cancelled')
    // 红先证：故意断言 failed —— 必抛
    expect(() => expect(record.state).toBe('failed')).toThrow()
  })

  it('C2-04 F-CORE-C2-HUMAN-CANCELLED-01：record.cause=human_terminated ∧ registry failureKind≠human_aborted', async () => {
    const child = 'r0red-human-cause'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    // f39 activity-scoped：运行中的 target 必在 affected（同 C2-03）。
    mocks.clusterTerminateNode.mockResolvedValueOnce({
      ...COMPLIANT_RESULT,
      record: { ...COMPLIANT_RECORD, targetSessionId: child, affected: [child] }
    })
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const terminated = (await result.current.terminateNode(child, 'subtree')) as unknown as Record<string, unknown>
    const record = terminated.record as unknown as Record<string, unknown>
    expect(record.cause, 'result.record.cause = human_terminated').toBe('human_terminated')
    const projected = projectSubagentState(child) as { state: string; failureKind?: string }
    expect(projected.state, 'registry = cancelled').toBe('cancelled')
    expect(projected.failureKind, 'R-M13-06：registry 不写 human_aborted（M10 不承载 cause）').not.toBe('human_aborted')
    // 红先证：故意断言 registry 承载 cause —— 必抛（M10 不投影 cause）
    expect(() => expect((projected as unknown as Record<string, unknown>).cause).toBe('human_terminated')).toThrow()
  })
})

describe('GREEN 对照：同一断言组 + M13 合规夹具（判据可满足）', () => {
  it('GREEN-C2-01 无父留言面断言可满足', () => {
    const actions = { terminateNode: () => Promise.resolve() }
    const keys = Object.keys(actions)
    expect(keys).toContain('terminateNode')
    expect(keys).not.toContain('sendParentMessage')
    expect(keys.filter((key) => /parent_?message/i.test(key))).toEqual([])
  })

  it('GREEN-C2-02 同帧 camelCase 载荷断言可满足', () => {
    assertSameFramePayload(['ses_child_b', 'subtree', 'ses_parent', TERMINATION_OPTIONS])
  })

  it('GREEN-C3-01 严格 record 断言可满足', () => {
    assertTerminalRecord(COMPLIANT_RECORD)
  })

  it('GREEN-C3-02 投影常量负例断言可满足', () => {
    assertNoProjectionConstants(COMPLIANT_RECORD, [])
  })

  it('GREEN-C3-03 actor/cause 断言可满足', () => {
    assertHumanTerminal(COMPLIANT_RECORD)
  })
})
