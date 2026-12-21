/**
 * R0-2M（W1-β / G0-r2）· M13 共享终止记录（A）红基线 — 渲染层（真实 Chromium headless）。
 *
 * 契约真相源：test_reports/f27/v10_3_contract/m13/{contract.md,fixtures.json,dom_anchors.json}
 *   - CORE-C2 = TerminalRecord 15 字段冻结集（requestedAt 属冻结字段）
 *   - CORE-C3 = 同一 record 的投影；终止路径禁止 sendParentMessage / 裸 /prompt
 *   - H1=A：人类终止 = cancelled + human_terminated（不得 failed + human_aborted）
 *   - 载体统一 `record`（外层 `ClusterTerminateResult.record`）；旧并列载体已退役
 *   - reasonCode = 4 字面量（direction_drift / insufficient_evidence / human_withdrawal / human_note）+ null
 *   - evidence.kind = 3 种（action_receipt / idle_confirm / cancel_reason）；不得 task_result
 *
 * 纪律：
 * - 只操作 hook 面（单步 terminate）：C3-02/C3-03 不依赖 legacy `[data-cluster-message-input]`。
 * - RED = 契约期望 vs 当前实现（失败形态 = 真实 AssertionError）；
 *   GREEN = 同一断言函数跑本地契约合规夹具（证明判据可满足、非恒真）。
 * - 器械自检：每条 RED 先断言观测动作确实发生（IPC 命中次数 > 0）。
 */
import { cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { projectSubagentState, subagentStateRegistry } from '@renderer/services/subagent/subagentState'

import { useClusterTreeActions } from '../useClusterTreeActions'

const eventMocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: eventMocks.emit, on: eventMocks.on }
}))

const ipc = {
  clusterTerminateNode: vi.fn(),
  clusterSendParentMessage: vi.fn()
}

function installApi(withParentMessage = true): void {
  const agentSessionStream: Record<string, unknown> = {
    clusterTerminateNode: ipc.clusterTerminateNode
  }
  if (withParentMessage) agentSessionStream.clusterSendParentMessage = ipc.clusterSendParentMessage
  Object.defineProperty(window, 'api', {
    value: { ...(window as { api?: object }).api, agentSessionStream },
    configurable: true,
    writable: true
  })
}

beforeEach(() => {
  // R2-1 后主进程返回合规 record（15 字段）；hook 为 record 驱动，不得伪造。
  ipc.clusterTerminateNode.mockReset().mockResolvedValue(COMPLIANT_RESULT)
  ipc.clusterSendParentMessage.mockReset().mockResolvedValue({ delivered: true })
  installApi(true)
})

afterEach(() => {
  cleanup()
  eventMocks.emit.mockReset()
})

// ==================== M13 冻结契约常量（与 fixtures.json 对齐） ====================

/** §2.2.1：15 个顶层字段（不得增删；`requestedAt` 属冻结字段）。 */
const M13_RECORD_FIELDS: readonly string[] = [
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

/** §2.2.1：12 个必填字段（note/tags/reasonCode 可选，但按组级口径仍以 15 字段断言）。 */
const M13_REQUIRED_FIELDS: readonly string[] = M13_RECORD_FIELDS.slice(0, 12)

const REASON_CODES: readonly string[] = [
  'direction_drift',
  'insufficient_evidence',
  'human_withdrawal',
  'human_note'
]

const EVIDENCE_KINDS: readonly string[] = ['action_receipt', 'idle_confirm', 'cancel_reason']

/** F-CORE-C2-NOTE-TAGS-REASON-01 的请求同帧字段（单次 terminate 携带）。 */
const TERMINATE_OPTIONS: Record<string, unknown> = {
  note: '方向偏离，先停',
  tags: ['drift'],
  reasonCode: 'direction_drift',
  idempotencyKey: 'term:ses_child_a:req_0001'
}

/** F-CORE-C2-FULL-RECORD-01：契约合规 record（GREEN 对照用；15 字段齐备）。 */
const COMPLIANT_RECORD: Record<string, unknown> = {
  frameId: 'trm_0001',
  idempotencyKey: 'term:ses_child_a:req_0001',
  targetSessionId: 'ses_child_a',
  parentSessionId: 'ses_root',
  scope: 'subtree',
  affected: ['ses_child_b', 'ses_child_c'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-23T09:00:00Z',
  confirmedAt: '2026-10-23T09:00:02Z',
  evidence: [
    { kind: 'action_receipt', id: 'act_0001', source: 'main', at: '2026-10-23T09:00:01Z' },
    { kind: 'idle_confirm', id: 'idle_0001', source: 'kernel', at: '2026-10-23T09:00:02Z' }
  ],
  note: '方向偏离，先停',
  tags: ['drift'],
  reasonCode: 'direction_drift'
}

/** F-CORE-C3-M4-IPC-RESULT-01：外层载体 = `record`（唯一载体）。 */
const COMPLIANT_RESULT: Record<string, unknown> = {
  ok: true,
  state: 'cancelled',
  scope: 'subtree',
  record: COMPLIANT_RECORD
}

/** F-CORE-C2-NON-HUMAN-BOUNDARY-01：guard 终止允许 failed + timeout。 */
const COMPLIANT_GUARD_FAILED: Record<string, unknown> = {
  ...COMPLIANT_RECORD,
  frameId: 'trm_0002',
  actor: 'guard',
  state: 'failed',
  cause: 'timeout',
  note: null,
  tags: [],
  reasonCode: null
}

/** F-CORE-C2-SUBAGENT-FAILED-NEG-01：subagent 不得 failed。 */
const SUBAGENT_FAILED_RECORD: Record<string, unknown> = {
  ...COMPLIANT_RECORD,
  actor: 'subagent',
  state: 'failed',
  cause: 'arbitrated'
}

/** 契约合规的同帧 IPC 调用参数（单步 terminate）。 */
const COMPLIANT_CALL_ARGS: unknown[] = ['ses_child_a', 'subtree', 'ses_root', TERMINATE_OPTIONS]

// ==================== 断言组（RED × GREEN 共用） ====================

/** 从 IPC 调用中取出结构化载荷对象实参（同帧字段载体）。 */
function payloadOf(callArgs: unknown[]): Record<string, unknown> {
  const payload = [...callArgs]
    .reverse()
    .find((arg) => arg !== null && typeof arg === 'object' && !Array.isArray(arg)) as
    | Record<string, unknown>
    | undefined
  expect(payload, 'F-CORE-C2-NOTE-TAGS-REASON-01：terminate IPC 必须携带结构化对象载荷').toBeDefined()
  return payload as Record<string, unknown>
}

/** A2 / §2.2.1：note/tags/reasonCode/idempotencyKey 必须由同一 terminate 调用携带。 */
function assertSingleTerminatePayload(callArgs: unknown[]): void {
  const payload = payloadOf(callArgs)
  expect(payload.note, 'note 必须与终态同帧（不得第二步投递）').toBe('方向偏离，先停')
  expect(payload.tags, 'tags 必须与终态同帧').toEqual(['drift'])
  expect(payload.reasonCode, 'reasonCode 必须与终态同帧（唯一理由码字段）').toBe('direction_drift')
  expect(REASON_CODES, 'reasonCode 值域 = 4 字面量').toContain(payload.reasonCode)
  expect(typeof payload.idempotencyKey, 'idempotencyKey 必填（跨层幂等契约）').toBe('string')
}

/** R-M13-10 / A12：evidence 至少 2 条、至少 2 个不同 source、kind 仅 3 种。 */
function assertEvidenceDistinctSources(record: Record<string, unknown>): void {
  const evidence = record.evidence
  expect(Array.isArray(evidence), 'evidence 必须是数组').toBe(true)
  const items = evidence as Array<Record<string, unknown>>
  expect(items.length, 'R-M13-10：evidence 至少 2 条').toBeGreaterThanOrEqual(2)

  for (const item of items) {
    expect(EVIDENCE_KINDS, 'A12：evidence.kind 仅 3 种（不得 task_result）').toContain(item.kind)
    expect(typeof item.id, 'evidence.id 必填').toBe('string')
    expect(typeof item.source, 'evidence.source 必填').toBe('string')
    expect(typeof item.at, 'evidence.at 必填').toBe('string')
  }

  const distinct = new Set(items.map((item) => item.source))
  expect(distinct.size, 'R-M13-10：至少 2 个不同 source（禁止自证单一来源）').toBeGreaterThanOrEqual(2)
}

/** §2.2.2 / R-M13-19：actor / state / cause 联动边界。 */
function assertActorStateCause(record: Record<string, unknown>): void {
  const actor = record.actor
  const state = record.state
  const cause = record.cause

  if (state === 'failed') {
    expect(['guard', 'system'], 'R-M13-19：state=failed 只允许 guard/system').toContain(actor)
  }
  if (actor === 'subagent') {
    expect(state, 'R-M13-19：subagent 不得 failed（只允许 cancelled）').toBe('cancelled')
    expect(cause, 'R-M13-19：subagent cause 只能 arbitrated').toBe('arbitrated')
  }
  if (actor === 'human') {
    expect(state, 'H1=A：人类终止 state 必须 cancelled').toBe('cancelled')
    expect(cause, 'H1=A：人类终止 cause 必须 human_terminated').toBe('human_terminated')
  }
  if (record.reasonCode !== null && record.reasonCode !== undefined) {
    expect(REASON_CODES, 'R-M13-16/A12：reasonCode 值域 = 4 字面量 + null').toContain(record.reasonCode)
  }
}

/** §2.2.1 / A1：TerminalRecord 15 字段齐备、不扩张、frameId 单一。 */
function assertTerminalRecord(record: Record<string, unknown>): void {
  expect(record !== null && typeof record === 'object', 'TerminalRecord 必须是对 象').toBe(true)

  const missing = M13_REQUIRED_FIELDS.filter((field) => !(field in record))
  expect(missing, 'R-M13-09：TerminalRecord 缺少必填字段（含 requestedAt）').toEqual([])

  const extras = Object.keys(record).filter((key) => !M13_RECORD_FIELDS.includes(key))
  expect(extras, 'R-M13-17：record 字段集不得扩张（15 个顶层字段）').toEqual([])
  expect(Object.keys(record).length, '组级口径：按 15 字段断言（含 requestedAt）').toBe(15)

  const frameKeys = Object.keys(record).filter((key) => /^frameid$/i.test(key))
  expect(frameKeys, 'A10：record 的 frameId 必须单一').toEqual(['frameId'])
  expect(typeof record.frameId, 'frameId 非空').toBe('string')

  expect(record.actor, 'H1=A：人类路径 actor=human').toBe('human')
  expect(record.state, 'H1=A：人类终止 state=cancelled').toBe('cancelled')
  expect(record.cause, 'H1=A：人类终止 cause=human_terminated').toBe('human_terminated')
  expect(typeof record.requestedAt, 'requestedAt 属冻结字段，必须存在').toBe('string')
  expect(typeof record.confirmedAt, 'confirmedAt 必填').toBe('string')

  assertEvidenceDistinctSources(record)
}

/** V-M4 / K5：终止结果必须严格承载 `record`；不得并列 frame/receipt；不得回退旧载体。 */
function assertTerminalResult(result: Record<string, unknown>): void {
  const record = result.record as Record<string, unknown> | undefined
  expect(record, 'CORE-C2 / V-M4：ClusterTerminateResult 必须携带 record').toBeDefined()

  expect('terminal' in result, 'R-M13-07：不得并列 terminal 旧对象').toBe(false)
  expect('frame' in result, 'R-M13-07：不得复活并列 frame 对象').toBe(false)
  expect('receipt' in result, 'R-M13-07：不得复活并列 receipt 对象').toBe(false)

  assertTerminalRecord(record as Record<string, unknown>)
  assertActorStateCause(record as Record<string, unknown>)
}

/** R-M13-01：动作面不得暴露 sendParentMessage（旧两步父留言通道）。 */
function assertNoLegacyParentAction(keys: string[]): void {
  expect(keys, '自检：动作面暴露 terminateNode').toContain('terminateNode')
  expect(keys, 'R-M13-01：动作面不得有 sendParentMessage').not.toContain('sendParentMessage')
  expect(keys, 'R-M13-01：动作面不得有 clusterSendParentMessage').not.toContain('clusterSendParentMessage')
  expect(keys.filter((key) => /parent_?message/i.test(key)), 'R-M13-01：不得有任何父留言键位').toEqual([])
}

/** R-M13-01/02/03：终止链父投递调用必须为 0（父会话零 user message / 零 /prompt）。 */
function assertZeroParentDeliveryCalls(parentDeliveryCalls: unknown[][]): void {
  expect(parentDeliveryCalls.length, 'R-M13-01/02/03：终止链不得调用 sendParentMessage（父消息 = 0 /prompt）').toBe(0)
}

type TerminateWithOptions = (
  id: string,
  scope: 'node' | 'subtree',
  options: Record<string, unknown>
) => Promise<unknown>

type ProbeResult = { attempted: boolean; value?: unknown; error?: unknown }

/**
 * 两跑制探针：RED（当前 hook）与 GREEN（合规单步参考实现）共用同一判据。
 * `attempted` 只证「观测动作已发生」，不与主判据互斥。
 */
async function probeSingleStep(run: () => Promise<unknown>): Promise<ProbeResult> {
  try {
    const value = await run()
    return { attempted: true, value }
  } catch (error) {
    return { attempted: true, error }
  }
}

/** 合规单步参考实现：仅需 clusterTerminateNode，一次携带 options（未来可绿的判据形态）。 */
async function runCompliantSingleStep(
  api: {
    clusterTerminateNode: (
      id: string,
      scope: 'node' | 'subtree',
      actor: string,
      options: Record<string, unknown>
    ) => Promise<unknown>
  },
  id: string,
  scope: 'node' | 'subtree',
  options: Record<string, unknown>
): Promise<unknown> {
  return api.clusterTerminateNode(id, scope, 'ses_root', options)
}

// ==================== RED：契约期望 × 当前实现 ====================

describe('R0-2M 红基线：M13 TerminalRecord（当前实现必红）', () => {
  it('R0M13RED-C2-01 F-CORE-C2-NOTE-TAGS-REASON-01：单步 terminate 必须同帧携带 note/tags/reasonCode/idempotencyKey', async () => {
    const { result } = renderHook(() => useClusterTreeActions('ses_root'))
    const terminate = result.current.terminateNode as unknown as TerminateWithOptions

    await terminate('ses_child_a', 'subtree', TERMINATE_OPTIONS)

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    assertSingleTerminatePayload(ipc.clusterTerminateNode.mock.calls[0] as unknown[])
  })

  it('R0M13RED-C2-02 F-CORE-C2-FULL-RECORD-01：终止结果必须含严格 record（15 字段含 requestedAt）', async () => {
    const { result } = renderHook(() => useClusterTreeActions('ses_root'))

    const terminated = (await result.current.terminateNode('ses_child_a', 'subtree')) as unknown as Record<string, unknown>

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    assertTerminalResult(terminated)
  })

  it('R0M13RED-C3-01 F-CORE-C2-SENDPARENT-NEG-01：动作面不得暴露 sendParentMessage', () => {
    const { result } = renderHook(() => useClusterTreeActions('ses_root'))
    assertNoLegacyParentAction(Object.keys(result.current))
  })

  it('R0M13RED-C3-02 F-CORE-C2-NOTE-SECOND-TXN-NEG-01：单步 terminate 同帧携带字段且不触发父留言第二步', async () => {
    const { result } = renderHook(() => useClusterTreeActions('ses_root'))
    const terminate = result.current.terminateNode as unknown as TerminateWithOptions

    await terminate('ses_child_a', 'subtree', TERMINATE_OPTIONS)

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    assertSingleTerminatePayload(ipc.clusterTerminateNode.mock.calls[0] as unknown[])
    assertZeroParentDeliveryCalls(ipc.clusterSendParentMessage.mock.calls as unknown[][])
  })

  it('R0M13RED-C3-03 F-CORE-C3-ZERO-PARENT-MSG-01：仅提供 clusterTerminateNode 时 terminateNode 仍须成功', async () => {
    installApi(false)

    const { result } = renderHook(() => useClusterTreeActions('ses_root'))
    const terminate = result.current.terminateNode as unknown as TerminateWithOptions
    const probe = await probeSingleStep(() => terminate('ses_child_a', 'subtree', TERMINATE_OPTIONS))
    const diagnostic =
      probe.error === undefined
        ? 'no error'
        : `${(probe.error as Error).name}: ${(probe.error as Error).message}`

    // 独立 diagnostics：只证观测动作发生，不与主判据互斥。
    expect(probe.attempted, '自检：terminate 观测动作已发生').toBe(true)
    // 主判据：当前 RED（resolveStreamApi 强制 legacy）；合规单步实现 GREEN（GREEN-C3-03 同一 helper）。
    expect(
      probe.error,
      `R-M13-01：terminate 不得依赖 legacy clusterSendParentMessage（当前 resolveStreamApi 强制要求）；[diagnostic=${diagnostic}]`
    ).toBeUndefined()
  })

  it('R0M13RED-H1-01 F-CORE-C2-HUMAN-CANCELLED-01：人类终止投影必须 cancelled（不得 failed + human_aborted）', async () => {
    const child = 'r0m13-h1-human-cancelled'
    subagentStateRegistry.remove(child)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    // f39 activity-scoped（spec §2.0.2 / §2.1 A1，2026-11-06 人类终裁）：target 自身在运行
    // ⇒ 必进 affectedRuns/affected；旧 fixture 的 affected 不含 target 属过时口径（f39 spec
    // §5.3 消费者审计明列「旧 fixture 期望 affected 不含 target → 更新 fixture」）。
    ipc.clusterTerminateNode.mockResolvedValueOnce({
      ...COMPLIANT_RESULT,
      record: { ...COMPLIANT_RECORD, targetSessionId: child, affected: [child] }
    })

    const { result } = renderHook(() => useClusterTreeActions('ses_root'))
    await result.current.terminateNode(child, 'subtree')

    expect(ipc.clusterTerminateNode, '自检：终止 IPC 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    const projected = projectSubagentState(child) as { state: string; failureKind?: string }
    expect(projected.state, 'H1=A：人类终止 state 必须 cancelled（当前 reconcile 仍写 failed）').toBe('cancelled')
    expect(projected.failureKind, 'R-M13-06：不得再写 human_aborted').not.toBe('human_aborted')
  })
})

// ==================== GREEN：同一断言组 + 契约合规夹具 ====================

describe('GREEN 对照：同一断言组 + 契约合规夹具（判据可满足、非恒真）', () => {
  it('R0M13GREEN-C2-01 同帧 note/tags/reasonCode 判据可满足', () => {
    assertSingleTerminatePayload(COMPLIANT_CALL_ARGS)
  })

  it('R0M13GREEN-C2-02 严格 record 15 字段（含 requestedAt）判据可满足', () => {
    assertTerminalResult(COMPLIANT_RESULT)
  })

  it('R0M13GREEN-C2-03 evidence 双来源判据可满足且同源负例被拒', () => {
    assertEvidenceDistinctSources(COMPLIANT_RECORD)

    const sameSource: Record<string, unknown> = {
      ...COMPLIANT_RECORD,
      evidence: [
        { kind: 'action_receipt', id: 'act_0001', source: 'main', at: '2026-10-23T09:00:01Z' },
        { kind: 'idle_confirm', id: 'idle_0001', source: 'main', at: '2026-10-23T09:00:02Z' }
      ]
    }
    expect(() => assertEvidenceDistinctSources(sameSource), 'R-M13-10：同源 2 条必须被拒').toThrow()
  })

  it('R0M13GREEN-C2-04 state=failed 仅 guard/system；subagent failed 被拒', () => {
    expect(() => assertActorStateCause(COMPLIANT_GUARD_FAILED), 'guard + failed 合规').not.toThrow()
    expect(() => assertActorStateCause(SUBAGENT_FAILED_RECORD), 'R-M13-19：subagent failed 必须被拒').toThrow()
  })

  it('R0M13GREEN-C2-05 reasonCode 4 字面量 / evidence 3 kind 判据可满足', () => {
    for (const reasonCode of REASON_CODES) {
      expect(
        () => assertActorStateCause({ ...COMPLIANT_RECORD, reasonCode }),
        `reasonCode=${reasonCode} 应被接受`
      ).not.toThrow()
    }

    const allKinds: Record<string, unknown> = {
      ...COMPLIANT_RECORD,
      evidence: EVIDENCE_KINDS.map((kind, index) => ({
        kind,
        id: `ev_${index}`,
        source: `src_${index}`,
        at: '2026-10-23T09:00:01Z'
      }))
    }
    expect(() => assertEvidenceDistinctSources(allKinds), '3 种 evidence.kind 均应被接受').not.toThrow()
  })

  it('R0M13GREEN-C3-01 无父留言动作面判据可满足', () => {
    assertNoLegacyParentAction(['terminateNode'])
  })

  it('R0M13GREEN-C3-02 零父投递判据可满足', () => {
    assertZeroParentDeliveryCalls([])
  })

  it('R0M13GREEN-C3-03 合规单步实现（仅 clusterTerminateNode）满足同一判据', async () => {
    const api = { clusterTerminateNode: vi.fn(async () => COMPLIANT_RESULT) }
    const probe = await probeSingleStep(() =>
      runCompliantSingleStep(api, 'ses_child_a', 'subtree', TERMINATE_OPTIONS)
    )

    expect(probe.attempted, '自检：合规单步观测动作已发生').toBe(true)
    expect(probe.error, '合规单步实现不得依赖 legacy clusterSendParentMessage（未来可绿判据）').toBeUndefined()
    expect(api.clusterTerminateNode, '单次 terminate 恰一次').toHaveBeenCalledTimes(1)
    expect(api.clusterTerminateNode, '单次调用携带同帧 options').toHaveBeenCalledWith(
      'ses_child_a',
      'subtree',
      'ses_root',
      TERMINATE_OPTIONS
    )
  })
})
