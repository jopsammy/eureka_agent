/**
 * f27 集群动作 IPC 契约投影锁定（通道 A · main project）。
 *
 * 目的（AGENTS.md §4.12 单一真相源纪律）：
 *   权威 = `public/schema/subagent/subagent_cluster_actions.schema.json`（1.0.0，只读）；
 *   投影 = 渲染层 `useClusterTreeActions.ts` 的请求/响应 TS 类型（编译期）；
 *   本测试 = 两侧同锁：TS 侧合法样例 → ajv 必须通过；非法样例 → ajv 拒绝 + TS
 *   `@ts-expect-error` 双拒绝（防双源漂移）。
 *
 * 口径：
 * - 顶层文档（namespace / invokeHandlers / errorCodes）与 `definitions.*` 子 schema 均校验；
 * - 沿用 `idePanelContract.test.ts` 的工程根 `public/schema` 路径解析与
 *   `vi.importActual('node:fs')` 先例（main.setup 对 fs 的 mock 边界）；
 * - schema 不可读即红（不静默跳过）。
 *
 * 变更档：`.trae/documents/20261021_模块0_f27技术收尾节点动作与基准.md`
 */
import { isAbsolute, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import Ajv, { type ValidateFunction } from 'ajv'
import { describe, expect, it, vi } from 'vitest'

const { readFileSync } = await vi.importActual<typeof import('node:fs')>('node:fs')

import type {
  ClusterParentMessageRequest,
  ClusterParentMessageResult,
  ClusterTerminateRequest,
  ClusterTerminateResult,
  TerminalEvidence,
  TerminalRecord,
  TerminalRecordLike
} from '../../../../../../renderer/src/pages/agents/hooks/useClusterTreeActions'

// ---- schema 目录解析（默认 = 工程根 public/schema/subagent（cherry 仓外 8 级）；env 留调试） ----
const SCHEMA_DIR = process.env.F27_CLUSTER_SCHEMA_DIR
  ? isAbsolute(process.env.F27_CLUSTER_SCHEMA_DIR)
    ? process.env.F27_CLUSTER_SCHEMA_DIR
    : join(process.cwd(), process.env.F27_CLUSTER_SCHEMA_DIR)
  : fileURLToPath(new URL('../../../../../../../../public/schema/subagent/', import.meta.url))

const SCHEMA_FILE = join(SCHEMA_DIR, 'subagent_cluster_actions.schema.json')
const ROOT_SCHEMA_FILE = join(SCHEMA_DIR, 'root_terminal_record.schema.json')
const schema = JSON.parse(readFileSync(SCHEMA_FILE, 'utf-8')) as Record<string, unknown> & { $id: string }
// f39 2.0.0：ClusterTerminateResult.record 的 oneOf 新增外部 `$ref root_terminal_record.schema.json`。
// Ajv 不做隐式文件加载——两端 $id 都必须先注册，引用才能解析（否则收集期
// `can't resolve reference root_terminal_record.schema.json`）。
const rootSchema = JSON.parse(readFileSync(ROOT_SCHEMA_FILE, 'utf-8')) as Record<string, unknown> & { $id: string }

const ajv = new Ajv({ allErrors: true, strict: false })
ajv.addSchema(schema)
ajv.addSchema(rootSchema)
const documentValidate = ajv.getSchema(schema.$id) as ValidateFunction
const terminateRequestValidate = ajv.compile({ $ref: `${schema.$id}#/definitions/ClusterTerminateRequest` })
const terminateResultValidate = ajv.compile({ $ref: `${schema.$id}#/definitions/ClusterTerminateResult` })
const parentMessageRequestValidate = ajv.compile({ $ref: `${schema.$id}#/definitions/ClusterParentMessageRequest` })
const parentMessageResultValidate = ajv.compile({ $ref: `${schema.$id}#/definitions/ClusterParentMessageResult` })

function expectValid(validate: ValidateFunction, payload: unknown): void {
  const ok = validate(payload)
  const errors = (validate.errors ?? []).map((error) => `${error.instancePath} ${error.message}`).join('; ')
  expect(ok, `expected VALID, ajv errors: ${errors}`).toBe(true)
}

function expectInvalid(validate: ValidateFunction, payload: unknown): void {
  const ok = validate(payload)
  expect(ok, `expected INVALID but passed: ${JSON.stringify(payload)}`).toBe(false)
}

// ---- 合法样例（TS 投影类型标注；satisfies 双保险） ----
const terminateRequest: ClusterTerminateRequest = {
  sessionId: 'ses-child-1',
  scope: 'subtree',
  actorSessionId: 'ses-root-1'
}
const terminateResult: ClusterTerminateResult = {
  ok: true,
  state: 'failed',
  reason: 'human_aborted',
  scope: 'subtree'
}
const parentMessageRequest: ClusterParentMessageRequest = {
  parentSessionId: 'ses-root-1',
  text: '下游节点已终止，供参考',
  actorSessionId: 'ses-root-1'
}
const parentMessageResult: ClusterParentMessageResult = {
  delivered: false,
  reason: 'unresolved'
}

describe('f27 cluster IPC 契约 1.0.0 —— 合法样例 ajv 必须通过（TS 投影同锁）', () => {
  it('顶层文档（namespace + 2 invokeHandlers + 3 错误码）', () => {
    expectValid(documentValidate, {
      namespace: 'agent-session-stream:',
      invokeHandlers: [
        {
          channel: 'agent-session-stream:cluster-terminate',
          request: terminateRequest,
          response: terminateResult,
          errors: ['MISSING_ACTOR', 'FORBIDDEN']
        },
        {
          channel: 'agent-session-stream:cluster-send-parent-message',
          request: parentMessageRequest,
          response: parentMessageResult,
          errors: ['FORBIDDEN', 'NO_FOREST']
        }
      ],
      errorCodes: ['MISSING_ACTOR', 'FORBIDDEN', 'NO_FOREST']
    })
  })

  it('终止请求/响应（node + subtree 两域；ok=false 非确证）', () => {
    expectValid(terminateRequestValidate, terminateRequest)
    expectValid(terminateRequestValidate, { sessionId: 'ses-child-1', scope: 'node' })
    expectValid(terminateResultValidate, terminateResult)
    expectValid(terminateResultValidate, { ok: false, state: 'unknown', scope: 'node' })
  })

  it('上级留言请求/响应（含空 text 与 empty 短路结果）', () => {
    expectValid(parentMessageRequestValidate, parentMessageRequest)
    expectValid(parentMessageRequestValidate, { parentSessionId: 'ses-root-1', text: '' })
    expectValid(parentMessageResultValidate, { delivered: true })
    expectValid(parentMessageResultValidate, { delivered: false, reason: 'empty' })
  })
})

describe('f27 cluster IPC 契约 1.0.0 —— 非法样例双拒绝（TS + ajv）', () => {
  it('scope 非法值：TS 投影拒绝（@ts-expect-error）+ ajv 拒绝', () => {
    const bad: ClusterTerminateRequest = {
      sessionId: 'ses-child-1',
      // @ts-expect-error TS 投影拒绝：scope 仅 node | subtree
      scope: 'all'
    }
    expectInvalid(terminateRequestValidate, bad)
  })

  it('sessionId 缺失：TS 投影拒绝 + ajv 拒绝', () => {
    // @ts-expect-error TS 投影拒绝：sessionId 必填
    const bad: ClusterTerminateRequest = { scope: 'node' }
    expectInvalid(terminateRequestValidate, bad)
  })

  it('终止响应 ok 非布尔 / 缺 state：TS 投影拒绝 + ajv 拒绝', () => {
    const badOk: ClusterTerminateResult = {
      // @ts-expect-error TS 投影拒绝：ok 仅 boolean
      ok: 'yes',
      state: 'failed',
      scope: 'node'
    }
    // @ts-expect-error TS 投影拒绝：state 必填
    const badState: ClusterTerminateResult = { ok: true, scope: 'node' }
    expectInvalid(terminateResultValidate, badOk)
    expectInvalid(terminateResultValidate, badState)
  })

  it('parentSessionId 空串（minLength 1）：ajv 拒绝', () => {
    expectInvalid(parentMessageRequestValidate, { parentSessionId: '', text: 'note' })
  })

  it('留言结果 reason 非法值：TS 投影拒绝 + ajv 拒绝', () => {
    const bad: ClusterParentMessageResult = {
      delivered: false,
      // @ts-expect-error TS 投影拒绝：reason 仅 empty | unresolved | bridge-error
      reason: 'timeout'
    }
    expectInvalid(parentMessageResultValidate, bad)
  })

  it('additionalProperties 越界（TS 投影 + ajv 双拒绝）', () => {
    const bad: ClusterTerminateRequest = {
      sessionId: 'ses-child-1',
      scope: 'node',
      // @ts-expect-error TS 投影拒绝：未知字段（schema additionalProperties=false）
      intent: 'terminate'
    }
    expectInvalid(terminateRequestValidate, bad)
  })

  it('顶层文档：channel 非法值 / 缺 errorCodes', () => {
    expectInvalid(documentValidate, {
      namespace: 'agent-session-stream:',
      invokeHandlers: [
        {
          channel: 'agent-session-stream:cluster-unknown',
          request: terminateRequest,
          response: terminateResult,
          errors: []
        },
        {
          channel: 'agent-session-stream:cluster-send-parent-message',
          request: parentMessageRequest,
          response: parentMessageResult,
          errors: []
        }
      ],
      errorCodes: ['MISSING_ACTOR', 'FORBIDDEN', 'NO_FOREST']
    })
    expectInvalid(documentValidate, {
      namespace: 'agent-session-stream:',
      invokeHandlers: [],
      errorCodes: ['MISSING_ACTOR', 'FORBIDDEN', 'NO_FOREST']
    })
    expectInvalid(documentValidate, {
      namespace: 'agent-session-stream:',
      invokeHandlers: []
    })
  })
})

describe('f27 cluster IPC 契约 1.0.0 —— 红先证（判据非恒真）', () => {
  it('合法样例侧可红：反事实断言「合法载荷被拒」必抛', () => {
    expectValid(terminateRequestValidate, terminateRequest)
    expect(() => expectInvalid(terminateRequestValidate, terminateRequest)).toThrow()
  })

  it('非法样例侧可红：反事实断言「非法 scope 通过」必抛', () => {
    const bad = { sessionId: 'ses-child-1', scope: 'all' }
    expectInvalid(terminateRequestValidate, bad)
    expect(() => expectValid(terminateRequestValidate, bad)).toThrow()
  })
})

// ============================================================================================
// R2-2（2026-10-24）：M13 `TerminalRecord` record/证据契约（主 project；ajv + TS 投影双锁）
//
// 契约真相源：`test_reports/f27/v10_3_contract/m13/contract.md` §2.2/§2.3/§3.2
//            + `test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1~§3
// 权威 schema：`public/schema/subagent/subagent_cluster_actions.schema.json`（1.1.0，只读）
// 纪律：schema 只表达 `evidence.minItems=2`；「≥2 个不同 source」「scope/affected 联动」
//       「record 缺失 ⇒ unknown」是运行期/测试断言（本文件在测试侧落纯函数 + 断言）。
// ============================================================================================

const terminalRecordValidate = ajv.compile({ $ref: `${schema.$id}#/definitions/TerminalRecord` })

type LooseRecord = Record<string, unknown>

const HUMAN_REQUESTED_AT = '2026-10-24T00:00:00.000Z'
const HUMAN_CONFIRMED_AT = '2026-10-24T00:00:01.000Z'

/** 契约 §3：人类确证路径固定两条异源证据（action_receipt@main + idle_confirm@kernel）。 */
const HUMAN_EVIDENCE: TerminalEvidence[] = [
  {
    kind: 'action_receipt',
    id: 'act:trm_ses-child-1-0001',
    source: 'main',
    at: HUMAN_REQUESTED_AT
  },
  {
    kind: 'idle_confirm',
    id: `idle:ses-child-1:${HUMAN_CONFIRMED_AT}`,
    source: 'kernel',
    at: HUMAN_CONFIRMED_AT
  }
]

/** 合法基线（f39 2.0.0 / run 级）：human / cancelled / human_terminated，21 顶层字段
 *  （16 required + note/tags/reasonCode/targetRunId/cascade）。targetRunId 可选；target 有运行 run 时
 *  必须存在且 target 进入 affected（A1 条件化）。 */
const humanTerminalRecord: TerminalRecord = {
  frameId: 'trm_ses-child-1-0001',
  idempotencyKey: 'term:ses-child-1:req-0001',
  targetSessionId: 'ses-child-1',
  parentSessionId: 'ses-root-1',
  scope: 'subtree',
  affected: ['ses-child-1', 'ses-grandchild-1'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: HUMAN_REQUESTED_AT,
  confirmedAt: HUMAN_CONFIRMED_AT,
  evidence: HUMAN_EVIDENCE,
  note: null,
  tags: [],
  reasonCode: null,
  targetRunId: 'run:ses-child-1:1',
  targetTurnId: null,
  targetTurnSource: 'unassigned',
  affectedRuns: [
    { sessionId: 'ses-child-1', runId: 'run:ses-child-1:1', state: 'cancelled', cause: 'human_terminated' },
    { sessionId: 'ses-grandchild-1', runId: 'run:ses-grandchild-1:1', state: 'cancelled', cause: 'cascade' }
  ],
  kernelOnlySessionIds: [],
  cascade: [
    { sessionId: 'ses-grandchild-1', runId: 'run:ses-grandchild-1:1', state: 'cancelled', cause: 'cascade' }
  ]
}

function recordWith(patch: LooseRecord): LooseRecord {
  return { ...humanTerminalRecord, ...patch }
}

function recordWithout(field: string): LooseRecord {
  const copy: LooseRecord = { ...humanTerminalRecord }
  delete copy[field]
  return copy
}

/** 正向断言：带契约标签（fixture id / reject_code 不进断言值，只进失败消息，便于复算归因）。 */
function expectValidWith(validate: ValidateFunction, payload: unknown, label: string): void {
  const ok = validate(payload)
  const errors = (validate.errors ?? []).map((error) => `${error.instancePath} ${error.message}`).join('; ')
  expect(ok, `label=${label}; expected VALID, ajv errors: ${errors}`).toBe(true)
}

/** 负向断言：失败消息带 reject_code（M13 §6 拒绝条件编号）。 */
function expectInvalidWith(validate: ValidateFunction, payload: unknown, rejectCode: string): void {
  const ok = validate(payload)
  const errors = (validate.errors ?? []).map((error) => `${error.instancePath} ${error.message}`).join('; ')
  expect(
    ok,
    `reject_code=${rejectCode}; expected INVALID but passed: ${JSON.stringify(payload)}; ajv=${errors}`
  ).toBe(false)
  expect(validate.errors, `reject_code=${rejectCode}; 拒绝必须有结构化错误`).toBeTruthy()
}

describe('M13 CORE-C2：TerminalRecord 合法形态（f39 2.0.0 / 21 顶层字段）', () => {
  it('human / cancelled / human_terminated：全字段 record 通过，且恰好 21 个顶层键', () => {
    expectValidWith(terminalRecordValidate, humanTerminalRecord, 'F-CORE-C2-FULL-RECORD-01')
    expect(Object.keys(humanTerminalRecord)).toHaveLength(21)
  })

  it('requestedAt 必填、public、属 15 字段集（G-D1）', () => {
    expect(Object.keys(humanTerminalRecord)).toContain('requestedAt')
    expectValidWith(terminalRecordValidate, humanTerminalRecord, 'F-CORE-C2-FULL-RECORD-01')
    expectInvalidWith(terminalRecordValidate, recordWithout('requestedAt'), 'R-M13-09')
  })

  it('note / tags / reasonCode 可 null / [] / null（键仍存在），也可带值', () => {
    expect(humanTerminalRecord.note).toBeNull()
    expect(humanTerminalRecord.tags).toEqual([])
    expect(humanTerminalRecord.reasonCode).toBeNull()
    expectValidWith(terminalRecordValidate, humanTerminalRecord, 'F-CORE-C2-MINIMAL-RECORD-01')
    expectValidWith(
      terminalRecordValidate,
      recordWith({ note: '方向不对了', tags: ['drift'], reasonCode: 'direction_drift' }),
      'F-CORE-C2-NOTE-TAGS-REASON-01'
    )
  })

  it('evidence ≥2 且来自 ≥2 个不同 source（运行期/测试断言，非 schema 深约束）', () => {
    expect(humanTerminalRecord.evidence.length).toBeGreaterThanOrEqual(2)
    const sources = new Set(humanTerminalRecord.evidence.map((item) => item.source))
    expect(sources.size, 'F-CORE-C2-EVIDENCE-DISTINCT-SOURCES-01：至少 2 个不同 source').toBeGreaterThanOrEqual(2)
  })
})

// ---- §2.2.2 actor / state / cause 联动矩阵 ----
const VALID_COMBINATIONS = [
  { name: 'guard + failed + timeout', patch: { actor: 'guard', state: 'failed', cause: 'timeout' } },
  { name: 'guard + failed + arbitrated', patch: { actor: 'guard', state: 'failed', cause: 'arbitrated' } },
  { name: 'system + failed + failed', patch: { actor: 'system', state: 'failed', cause: 'failed' } },
  { name: 'system + failed + timeout', patch: { actor: 'system', state: 'failed', cause: 'timeout' } },
  // 「system + subagent-cause」按 schema：subagent 的唯一 cause = arbitrated，system 允许该值。
  { name: 'system + failed + arbitrated', patch: { actor: 'system', state: 'failed', cause: 'arbitrated' } },
  { name: 'subagent + cancelled + arbitrated', patch: { actor: 'subagent', state: 'cancelled', cause: 'arbitrated' } }
]

const INVALID_COMBINATIONS = [
  { name: 'human + failed', patch: { actor: 'human', state: 'failed', cause: 'failed' }, rejectCode: 'R-M13-06' },
  {
    name: 'human + cause=timeout',
    patch: { actor: 'human', state: 'cancelled', cause: 'timeout' },
    rejectCode: 'R-M13-19'
  },
  { name: 'guard + cancelled', patch: { actor: 'guard', state: 'cancelled', cause: 'timeout' }, rejectCode: 'R-M13-19' },
  {
    name: 'guard + human_terminated',
    patch: { actor: 'guard', state: 'failed', cause: 'human_terminated' },
    rejectCode: 'R-M13-19'
  },
  {
    name: 'system + human_terminated',
    patch: { actor: 'system', state: 'failed', cause: 'human_terminated' },
    rejectCode: 'R-M13-19'
  },
  {
    name: 'subagent + failed',
    patch: { actor: 'subagent', state: 'failed', cause: 'arbitrated' },
    rejectCode: 'R-M13-19'
  },
  {
    name: 'subagent + human_terminated',
    patch: { actor: 'subagent', state: 'cancelled', cause: 'human_terminated' },
    rejectCode: 'R-M13-19'
  }
]

describe('M13 §2.2.2：actor / state / cause 联动（正例 + 负例）', () => {
  it.each(VALID_COMBINATIONS)('正例：$name ⇒ ajv 通过', ({ patch }) => {
    expectValidWith(terminalRecordValidate, recordWith(patch), 'F-CORE-C2-NON-HUMAN-BOUNDARY-01')
  })

  it.each(INVALID_COMBINATIONS)('负例：$name ⇒ ajv 拒绝（$rejectCode）', ({ patch, rejectCode }) => {
    expectInvalidWith(terminalRecordValidate, recordWith(patch), rejectCode)
  })
})

// ---- R-M13-09（f39 2.0.0）：16 个必填字段逐一缺失（逐字段断言，不合并） ----
const REQUIRED_RECORD_FIELDS = [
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
  'targetTurnId',
  'targetTurnSource',
  'affectedRuns',
  'kernelOnlySessionIds'
] as const

describe('M13 R-M13-09：必填字段缺失 ⇒ ajv 拒绝（逐字段）', () => {
  it.each(REQUIRED_RECORD_FIELDS)('缺 %s ⇒ 拒绝', (field) => {
    expectInvalidWith(terminalRecordValidate, recordWithout(field), 'R-M13-09')
  })
})

// ---- R-M13-10 / A12：evidence 形态与 reasonCode 值域 ----
describe('M13 R-M13-10 / A12：evidence 与 reasonCode 边界', () => {
  it('evidence.length < 2 ⇒ 拒绝', () => {
    expectInvalidWith(
      terminalRecordValidate,
      recordWith({ evidence: [HUMAN_EVIDENCE[0]] }),
      'R-M13-10'
    )
  })

  it.each(['kind', 'id', 'source', 'at'] as const)('evidence 元素缺 %s ⇒ 拒绝', (field) => {
    const partial: LooseRecord = { ...HUMAN_EVIDENCE[0] }
    delete partial[field]
    expectInvalidWith(
      terminalRecordValidate,
      recordWith({ evidence: [partial, HUMAN_EVIDENCE[1]] }),
      'R-M13-10'
    )
  })

  it('evidence.kind=task_result ⇒ 拒绝（task_result 只是 M3 注入标记）', () => {
    expectInvalidWith(
      terminalRecordValidate,
      recordWith({ evidence: [{ ...HUMAN_EVIDENCE[0], kind: 'task_result' }, HUMAN_EVIDENCE[1]] }),
      'R-M13-10'
    )
  })

  it('reasonCode 旧字面量（human_aborted）⇒ 拒绝', () => {
    expectInvalidWith(terminalRecordValidate, recordWith({ reasonCode: 'human_aborted' }), 'R-M13-16')
  })

  it('旧 reason_code 字段 ⇒ 拒绝（R-M13-16；唯一理由码字段 = reasonCode）', () => {
    expectInvalidWith(terminalRecordValidate, recordWith({ reason_code: 'human_withdrawal' }), 'R-M13-16')
  })
})

// ---- R-M13-05 / R-M13-17：record 字段集不扩张 ----
const RETIRED_RECORD_FIELDS = [
  'parentProjection',
  'user_messages_added',
  'parent_interrupted',
  'promptCalls',
  'parent_user_msg_diff',
  'parent_turn_state',
  'terminal_irreversible',
  'delivery',
  'transactionId',
  'receiptId',
  'atomic',
  'createdAt'
] as const

describe('M13 R-M13-17：record 字段集不扩张（additionalProperties=false）', () => {
  it.each(RETIRED_RECORD_FIELDS)('record 加 %s ⇒ ajv 拒绝', (field) => {
    expectInvalidWith(terminalRecordValidate, recordWith({ [field]: 'retired' }), 'R-M13-17')
  })
})

// ---- 请求 / 结果（ClusterTerminateRequest / ClusterTerminateResult） ----
describe('M13 请求/结果：1.1.0 可选键 + record 可选载体', () => {
  it('ClusterTerminateRequest 带可选 idempotencyKey/note/tags/reasonCode ⇒ 通过', () => {
    const request: ClusterTerminateRequest = {
      sessionId: 'ses-child-1',
      scope: 'node',
      actorSessionId: 'ses-root-1',
      idempotencyKey: 'term:ses-child-1:req-0001',
      note: '方向不对了',
      tags: ['drift'],
      reasonCode: 'direction_drift'
    }
    expectValidWith(terminateRequestValidate, request, 'F-C5-PRESETS-01')
  })

  it('ClusterTerminateRequest 非法 reasonCode ⇒ 拒绝', () => {
    expectInvalidWith(
      terminateRequestValidate,
      { sessionId: 'ses-child-1', scope: 'node', reasonCode: 'human_aborted' },
      'R-M13-16'
    )
  })

  it('ClusterTerminateResult.record 合规 ⇒ 通过；record 缺失仍合法（运行期语义见 MISSING → unknown 案）', () => {
    const withRecord: ClusterTerminateResult = {
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      record: humanTerminalRecord
    }
    expectValidWith(terminateResultValidate, withRecord, 'F-CORE-C3-M4-IPC-RESULT-01')
    expectValidWith(
      terminateResultValidate,
      { ok: false, state: 'unknown', scope: 'node' } satisfies ClusterTerminateResult,
      'F-CORE-C3-RECORD-ABSENT-UNKNOWN-01'
    )
  })

  it('ClusterTerminateResult.record 不合规（缺必填）⇒ 拒绝', () => {
    expectInvalidWith(
      terminateResultValidate,
      { ok: true, state: 'cancelled', scope: 'node', record: recordWithout('frameId') },
      'R-M13-09'
    )
  })
})

// ---- K1 / K5 / A10：同一 record 的投影（测试侧纯函数，不新增契约对象） ----
interface TerminalView {
  frameId: string
  [key: string]: unknown
}

/** V-M4：IPC 外层载体 `ClusterTerminateResult.record`（15 字段原样）。 */
function projectM4(result: ClusterTerminateResult): { record: TerminalRecordLike | null } {
  return { record: result.record ?? null }
}

/** V-M9：事件观察 7 字段子集。 */
function projectM9(record: TerminalRecord): TerminalView {
  return {
    frameId: record.frameId,
    targetSessionId: record.targetSessionId,
    parentSessionId: record.parentSessionId,
    actor: record.actor,
    state: record.state,
    cause: record.cause,
    confirmedAt: record.confirmedAt
  }
}

/** V-M10：状态观察子集（`frameId` 只作 correlation，不写入 subagent_state）。 */
function projectM10(record: TerminalRecord): TerminalView {
  return { targetSessionId: record.targetSessionId, state: record.state, frameId: record.frameId }
}

describe('M13 K1/K5/A10：所有投影同 frameId、无第二 frameId 键', () => {
  const result: ClusterTerminateResult = {
    ok: true,
    state: 'cancelled',
    scope: 'subtree',
    record: humanTerminalRecord
  }

  it('M4/M9/M10 视图的 frameId 与 record 同值', () => {
    const m4 = projectM4(result)
    const m9 = projectM9(m4.record as TerminalRecord)
    const m10 = projectM10(m4.record as TerminalRecord)
    expect(m4.record).toEqual(humanTerminalRecord)
    expect(new Set([humanTerminalRecord.frameId, m9.frameId, m10.frameId]).size).toBe(1)
    expect(result.state).toBe((result.record as TerminalRecord).state)
  })

  it('每个视图恰有一个 frameId 键（不得出现第二个 frameId）', () => {
    const record = humanTerminalRecord as unknown as Record<string, unknown>
    const views: LooseRecord[] = [
      record,
      projectM9(humanTerminalRecord) as LooseRecord,
      projectM10(humanTerminalRecord) as LooseRecord
    ]
    for (const view of views) {
      const frameIdKeys = Object.keys(view).filter((key) => key.toLowerCase() === 'frameid')
      expect(frameIdKeys).toHaveLength(1)
    }
  })

  it('禁止并列 receipt / frame / terminal 对象（旧 C2/C3 结构不得复活）', () => {
    const views: LooseRecord[] = [projectM9(humanTerminalRecord) as LooseRecord, projectM4(result) as LooseRecord]
    for (const view of views) {
      for (const legacyKey of ['receipt', 'frame', 'terminal']) {
        expect(Object.prototype.hasOwnProperty.call(view, legacyKey), `R-M13-07：禁止并列 ${legacyKey}`).toBe(false)
      }
    }
  })
})

// ---- A1 / A6（f39 2.0.0）：run 级 affected 投影（运行期断言，非 schema） ----
type AffectProjection = Pick<
  TerminalRecord,
  'scope' | 'targetSessionId' | 'affected' | 'targetRunId' | 'affectedRuns' | 'cascade'
>

/**
 * f39 A1/A6：`affected` = unique(affectedRuns[].sessionId)；target 仅当自身有运行 run
 * （targetRunId 非空）时进入 affected（activity-scoped）；后代 run 必须由 cascade 覆盖。
 * 旧口径「subtree 不得含 target」「node ⇒ affected=[]」已被 f39 A1 取代。
 */
function assertAffectProjection(record: AffectProjection): void {
  const { targetSessionId, affected } = record
  if (!Array.isArray(affected)) {
    throw new Error('R-F39-A1: affected 必须是数组')
  }
  if (new Set(affected).size !== affected.length) {
    throw new Error('R-F39-A1: affected 必须去重')
  }

  const runs = record.affectedRuns ?? []
  const runSessions = Array.from(new Set(runs.map((run) => run.sessionId))).sort()
  const projected = [...affected].sort()
  if (JSON.stringify(runSessions) !== JSON.stringify(projected)) {
    throw new Error('R-F39-A1: affected 必须等于 unique(affectedRuns[].sessionId)')
  }

  const targetHasRun = typeof record.targetRunId === 'string' && record.targetRunId !== ''
  if (targetHasRun !== affected.includes(targetSessionId)) {
    throw new Error('R-F39-A1: target 进入 affected 当且仅当 targetRunId 非空')
  }

  const cascade = record.cascade ?? []
  const cascadeKeys = new Set(cascade.map((entry) => `${entry.sessionId}::${entry.runId}`))
  for (const run of runs) {
    if (run.sessionId === targetSessionId) continue
    if (!cascadeKeys.has(`${run.sessionId}::${run.runId}`)) {
      throw new Error(`R-F39-A1: cascade 未覆盖后代 run ${run.sessionId}::${run.runId}`)
    }
  }
}

const validAffect: AffectProjection = {
  scope: 'subtree',
  targetSessionId: 'ses-child-1',
  affected: ['ses-child-1', 'ses-g1'],
  targetRunId: 'run:ses-child-1:1',
  affectedRuns: [
    { sessionId: 'ses-child-1', runId: 'run:ses-child-1:1', state: 'cancelled', cause: 'human_terminated' },
    { sessionId: 'ses-g1', runId: 'run:ses-g1:1', state: 'cancelled', cause: 'cascade' }
  ],
  cascade: [{ sessionId: 'ses-g1', runId: 'run:ses-g1:1', state: 'cancelled', cause: 'cascade' }]
}

const affectCase = (over: Partial<AffectProjection>): AffectProjection => ({ ...validAffect, ...over })

describe('f39 A1 / A6：run 级 affected 投影（测试侧运行期断言）', () => {
  it('target 有 run ⇒ affected 含 target；target 空闲 ⇒ affected 只含后代', () => {
    expect(() => assertAffectProjection(validAffect)).not.toThrow()
    expect(() => assertAffectProjection(humanTerminalRecord)).not.toThrow()
    expect(() =>
      assertAffectProjection({
        scope: 'subtree',
        targetSessionId: 'ses-idle',
        affected: ['ses-g1'],
        targetRunId: null,
        affectedRuns: [{ sessionId: 'ses-g1', runId: 'run:ses-g1:1', state: 'cancelled', cause: 'cascade' }],
        cascade: [{ sessionId: 'ses-g1', runId: 'run:ses-g1:1', state: 'cancelled', cause: 'cascade' }]
      })
    ).not.toThrow()
  })

  it.each([
    {
      name: 'affected 重复 id',
      input: affectCase({ affected: ['ses-child-1', 'ses-child-1', 'ses-g1'] })
    },
    {
      name: 'targetRunId 非空但 target 不在 affected',
      input: affectCase({
        affected: ['ses-g1'],
        affectedRuns: [{ sessionId: 'ses-g1', runId: 'run:ses-g1:1', state: 'cancelled', cause: 'cascade' }],
        cascade: [{ sessionId: 'ses-g1', runId: 'run:ses-g1:1', state: 'cancelled', cause: 'cascade' }]
      })
    },
    {
      name: 'target 空闲但 target 在 affected',
      input: affectCase({ targetRunId: null })
    },
    {
      name: 'affected 与 affectedRuns 投影不一致',
      input: affectCase({ affected: ['ses-g1'] })
    },
    {
      name: 'cascade 漏后代 run',
      input: affectCase({ cascade: [] })
    }
  ])('负例：$name ⇒ 必抛', ({ input }) => {
    expect(() => assertAffectProjection(input)).toThrow()
  })

  it('红先证：合法不抛；反事实断言「合法调用抛」必抛（判据非恒真）', () => {
    expect(() => assertAffectProjection(validAffect)).not.toThrow()
    expect(() => expect(() => assertAffectProjection(validAffect)).toThrow()).toThrow()
  })
})

// ---- f39 2.0.0：外部 `$ref root_terminal_record.schema.json` 可解析（Ajv 注册自检） ----
const rootRecordValidate = ajv.compile({ $ref: rootSchema.$id })

const rootTerminalRecord = {
  frameId: 'trm_root_0001',
  idempotencyKey: 'term:ses-root-1:req-0001',
  targetSessionId: 'ses-root-1',
  parentSessionId: null,
  scope: 'root',
  affected: [],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: HUMAN_REQUESTED_AT,
  confirmedAt: HUMAN_CONFIRMED_AT,
  evidence: HUMAN_EVIDENCE,
  note: null,
  tags: [],
  reasonCode: null,
  targetRunId: 'run:ses-root-1:1',
  targetTurnId: null,
  targetTurnSource: 'unassigned',
  affectedRuns: [],
  kernelOnlySessionIds: []
}

describe('f39 2.0.0：root_terminal_record 外部 $ref（不得改 public schema）', () => {
  it('RootTerminalRecord 合法样例通过；非法 parentSessionId/actor 被拒', () => {
    expectValidWith(rootRecordValidate, rootTerminalRecord, 'F-F39-ROOT-RECORD-01')
    expectInvalidWith(rootRecordValidate, { ...rootTerminalRecord, parentSessionId: 'ses-parent-1' }, 'R-F39-ROOT-PARENT')
    expectInvalidWith(rootRecordValidate, { ...rootTerminalRecord, actor: 'subagent' }, 'R-F39-ROOT-ACTOR')
    // 红先证：合法样例不得被拒（判据非恒真）
    expect(() => expectInvalidWith(rootRecordValidate, rootTerminalRecord, '红先证')).toThrow()
  })

  it('ClusterTerminateResult.record=RootTerminalRecord ⇒ oneOf 外部 $ref 可解析', () => {
    expectValidWith(
      terminateResultValidate,
      { ok: true, state: 'cancelled', scope: 'subtree', record: rootTerminalRecord },
      'F-F39-RESULT-ROOT-01'
    )
  })
})

// ---- K9 / R-M13-25：record 缺失 ⇒ UI unknown（测试侧投影契约；UI 落点由 R2-3 实现） ----
function projectTerminalUiState(result: ClusterTerminateResult): 'cancelled' | 'failed' | 'unknown' {
  const record = result.record ?? null
  if (!record) return 'unknown'
  return record.state
}

describe('M13 K9 / R-M13-25：record 缺失 ⇒ unknown（不伪造、不回退 human_aborted）', () => {
  it('record 缺失 ⇒ unknown；record 存在 ⇒ 按 record.state', () => {
    expect(projectTerminalUiState({ ok: false, state: 'unknown', scope: 'node' })).toBe('unknown')
    expect(projectTerminalUiState({ ok: true, state: 'cancelled', scope: 'node', record: null })).toBe('unknown')
    expect(
      projectTerminalUiState({ ok: true, state: 'cancelled', scope: 'subtree', record: humanTerminalRecord })
    ).toBe('cancelled')
    const guardFailed: TerminalRecord = {
      ...humanTerminalRecord,
      actor: 'guard',
      state: 'failed',
      cause: 'timeout'
    }
    expect(projectTerminalUiState({ ok: true, state: 'failed', scope: 'node', record: guardFailed })).toBe('failed')
  })

  it('旧 failed(human_aborted) 回退形态（无 record）⇒ 仍 unknown（不得读成已终止）', () => {
    const legacy = { ok: true, state: 'failed', reason: 'human_aborted', scope: 'node' } as ClusterTerminateResult
    expect(projectTerminalUiState(legacy)).toBe('unknown')
    expect(JSON.stringify(legacy)).not.toContain('record')
  })

  it('result 不含并列 receipt / frame / terminal 对象', () => {
    const absent = { ok: false, state: 'unknown', scope: 'node' } as ClusterTerminateResult
    for (const legacyKey of ['receipt', 'frame', 'terminal']) {
      expect(Object.prototype.hasOwnProperty.call(absent, legacyKey), `R-M13-25：禁止并列 ${legacyKey}`).toBe(false)
    }
  })
})

// ---- §2.3.3：parentProjection 常量只作断言（不得写入 schema/record） ----
const PARENT_PROJECTION = {
  delivery: 'tool_result',
  userMessagesAdded: 0,
  parentInterrupted: false,
  promptCalls: 0,
  parentUserMsgDiff: 0,
  parentTurnState: 'continued',
  legacyParentMessageCalls: 0,
  transactionCount: 1,
  recordCount: 1,
  frameIdConsistentAcrossViews: true
} as const

describe('M13 §2.3.3 / R-M13-05：parentProjection 常量只作断言', () => {
  it('常量值与契约 §2.3.3 一致', () => {
    expect(PARENT_PROJECTION).toEqual({
      delivery: 'tool_result',
      userMessagesAdded: 0,
      parentInterrupted: false,
      promptCalls: 0,
      parentUserMsgDiff: 0,
      parentTurnState: 'continued',
      legacyParentMessageCalls: 0,
      transactionCount: 1,
      recordCount: 1,
      frameIdConsistentAcrossViews: true
    })
  })

  it('record 与 schema 均不含任何 parentProjection 常量键', () => {
    const definitions = (schema as unknown as { definitions: Record<string, { properties?: LooseRecord }> }).definitions
    const recordProperties = definitions.TerminalRecord.properties ?? {}
    for (const key of Object.keys(PARENT_PROJECTION)) {
      expect(Object.prototype.hasOwnProperty.call(humanTerminalRecord, key), `record 不得含 ${key}`).toBe(false)
      expect(Object.prototype.hasOwnProperty.call(recordProperties, key), `schema 不得含 ${key}`).toBe(false)
    }
  })

  it('把 parentProjection 常量写进 record ⇒ ajv 拒绝（R-M13-05 负例）', () => {
    expectInvalidWith(terminalRecordValidate, recordWith({ delivery: 'tool_result' }), 'R-M13-05')
    expectInvalidWith(terminalRecordValidate, recordWith({ parentProjection: PARENT_PROJECTION }), 'R-M13-05')
  })
})

// ---- 红先证：新增判据非恒真（两跑制：反事实断言必抛 + 正向断言通过） ----
describe('M13 R2-2 红先证（新增判据非恒真）', () => {
  it('合法 record 侧可红：反事实断言「合法 record 被拒」必抛', () => {
    expectValidWith(terminalRecordValidate, humanTerminalRecord, 'F-CORE-C2-FULL-RECORD-01')
    expect(() => expectInvalidWith(terminalRecordValidate, humanTerminalRecord, '红先证')).toThrow()
  })

  it('非法联动侧可红：反事实断言「human+failed 通过」必抛', () => {
    const bad = recordWith({ actor: 'human', state: 'failed', cause: 'failed' })
    expectInvalidWith(terminalRecordValidate, bad, 'R-M13-06')
    expect(() => expectValidWith(terminalRecordValidate, bad, '红先证')).toThrow()
  })

  it('必填缺失侧可红：反事实断言「缺 requestedAt 通过」必抛', () => {
    const bad = recordWithout('requestedAt')
    expectInvalidWith(terminalRecordValidate, bad, 'R-M13-09')
    expect(() => expectValidWith(terminalRecordValidate, bad, '红先证')).toThrow()
  })

  it('assertAffectProjection 非恒真：合法不抛；反事实断言「合法调用抛」必抛', () => {
    expect(() => assertAffectProjection(humanTerminalRecord)).not.toThrow()
    expect(() => expect(() => assertAffectProjection(humanTerminalRecord)).toThrow()).toThrow()
  })

  it('projectTerminalUiState 非恒真：缺失 ⇒ unknown；反事实断言「缺失 ⇒ cancelled」必抛', () => {
    const absent: ClusterTerminateResult = { ok: false, state: 'unknown', scope: 'node' }
    expect(projectTerminalUiState(absent)).toBe('unknown')
    expect(() => expect(projectTerminalUiState(absent)).toBe('cancelled')).toThrow()
  })
})
