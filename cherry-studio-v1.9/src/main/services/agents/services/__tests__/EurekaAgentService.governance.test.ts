import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest'

import { completeGovernanceQuestion, resolveGovernanceDecision } from '../governanceQuestion'

// S4.5 T8（2026-09-01）：u6 路由用例须 import EurekaAgentService 模块本体
// （extractU6DecisionPayload/resolveU6QuestionDecision 为其模块级导出）——重依赖链
// mock 与 EurekaAgentService.timing.test.ts 完全一致（SessionService 数据库绑定 /
// OpenCodeKernelManager 核进程管理 / apiServer utils）。
vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {}
}))

import {
  extractU6DecisionPayload,
  resolveU6QuestionDecision,
  type U6DecisionRoutingPayload
} from '../EurekaAgentService'

describe('resolveGovernanceDecision', () => {
  it('dispatches only the explicit approval option', () => {
    expect(resolveGovernanceDecision({ choice: '批准（交由 Geass（契约管理者）执行）' })).toEqual({
      decision: 'allow',
      rationale: ''
    })
  })

  it('uses the standard rationale for the explicit denial option', () => {
    expect(resolveGovernanceDecision({ choice: '拒绝并告知理由' })).toEqual({
      decision: 'deny',
      rationale: '人类裁决拒绝：上交内容未对齐意图'
    })
  })

  it('passes custom input through as a denial rationale', () => {
    expect(resolveGovernanceDecision({ choice: '目标范围太大，请拆分成最小变更后重新上交。' })).toEqual({
      decision: 'deny',
      rationale: '目标范围太大，请拆分成最小变更后重新上交。'
    })
  })

  it('does not treat custom text containing 批准 as approval', () => {
    expect(resolveGovernanceDecision({ choice: '不批准，先补齐影响分析。' })).toEqual({
      decision: 'deny',
      rationale: '不批准，先补齐影响分析。'
    })
  })

  it('returns after bridge persistence without appending a synthetic tool event', async () => {
    const replyImpl = vi.fn().mockResolvedValue(undefined)

    await completeGovernanceQuestion(
      { submissionId: 'case4-smoke', replyImpl },
      'case4-smoke',
      'deny',
      '影响范围不清晰'
    )

    expect(replyImpl).toHaveBeenCalledOnce()
    expect(replyImpl).toHaveBeenCalledWith('case4-smoke', 'deny', '影响范围不清晰')
  })
})

// ---- S4.5 T8：U6 决策回传路由（payload.source 分流，O-3 最终形态） ------------------
// 变更文档：.trae/documents/20260901_模块0_请示卡迁入U6与awaiting.md §2.4。

/** u6 载荷五键齐全的最小合法形态（渲染层 u6Decision.buildU6DecisionPayload 契约）。 */
const u6Payload = (overrides: Partial<U6DecisionRoutingPayload> = {}): U6DecisionRoutingPayload => ({
  question_id: 'q_u6_1',
  source: 'governance_submission',
  submission_id: 'sub_u6_1',
  request_id: null,
  session_id: 'ses_u6_1',
  decision: {
    decision: 'allow',
    selected_option: '批准（交由 Geass（契约管理者）执行）',
    comment: null
  },
  ...overrides
})

describe('extractU6DecisionPayload（五键 fail-closed 校验）', () => {
  it('五键齐 → 通过：载荷完整透出（寻址键 + 决策三字段规格化）', () => {
    const extracted = extractU6DecisionPayload({ u6: u6Payload() })
    expect(extracted).toEqual({
      question_id: 'q_u6_1',
      source: 'governance_submission',
      submission_id: 'sub_u6_1',
      request_id: null,
      session_id: 'ses_u6_1',
      decision: { decision: 'allow', selected_option: '批准（交由 Geass（契约管理者）执行）', comment: null }
    })
  })

  it('缺键/非法形态 → fail-closed null（渲染卡保持 pending 可重试）', () => {
    // updatedInput 无 u6 载荷（非 u6 提交形态——ipc.ts 兜底 {success:false, ec7:false}）
    expect(extractU6DecisionPayload(undefined)).toBeNull()
    expect(extractU6DecisionPayload({})).toBeNull()
    expect(extractU6DecisionPayload({ u6: 'not-an-object' })).toBeNull()
    // question_id 缺失 / source 非法 / session_id 缺失 / decision 对象缺失
    expect(extractU6DecisionPayload({ u6: u6Payload({ question_id: '' }) })).toBeNull()
    expect(extractU6DecisionPayload({ u6: u6Payload({ source: 'unknown_source' as never }) })).toBeNull()
    expect(extractU6DecisionPayload({ u6: u6Payload({ session_id: '' }) })).toBeNull()
    expect(extractU6DecisionPayload({ u6: u6Payload({ decision: undefined as never }) })).toBeNull()
  })
})

describe('resolveU6QuestionDecision（governance_submission → 桥接 submission reply）', () => {
  // T9-M（OB-24）：ReturnType<typeof vi.spyOn> 取到 unknown 泛型兜底重载 → 与具体 fetch
  // spy 类型不兼容（TS2322）；按具体签名标注后 mock.calls 元素带 RequestInfo/RequestInit
  // 形参类型，:140/:142/:166 的 init?.method/body 访问连带合法化。
  let fetchMock: MockInstance<typeof fetch>

  beforeEach(() => {
    fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ data: { ok: true } }), { status: 200 })
    )
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  const callsTo = (path: string) =>
    fetchMock.mock.calls.filter(([input]) => String(input).includes(path))

  it('allow → POST 桥接 /api/governance/submission/:sid/reply，body 携 question_id', async () => {
    const result = await resolveU6QuestionDecision(u6Payload())

    expect(result).toEqual({ handled: true, decision: 'allow' })
    const calls = callsTo('/api/governance/submission/sub_u6_1/reply')
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0]
    expect(String(url)).toContain('/api/governance/submission/sub_u6_1/reply')
    expect(init?.method).toBe('POST')
    // body：决策语义（label→allow/deny+rationale）+ question_id（渲染卡与回传同键）
    const body = JSON.parse(String(init?.body)) as Record<string, unknown>
    expect(body['decision']).toBe('allow')
    expect(body['question_id']).toBe('q_u6_1')
  })

  it('缺 submission_id → fail-closed 拒答（不发 POST，{handled:false}）', async () => {
    const result = await resolveU6QuestionDecision(u6Payload({ submission_id: null }))
    expect(result).toEqual({ handled: false })
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('permission_ask 三值映射：允许一次 → POST /api/session/:sid/permission/:rid/reply（reply=once + question_id）', async () => {
    const result = await resolveU6QuestionDecision(
      u6Payload({
        source: 'permission_ask',
        submission_id: null,
        request_id: 'per_u6_1',
        decision: { decision: 'allow', selected_option: '允许一次（仅本次）', comment: null }
      })
    )

    expect(result).toEqual({ handled: true, reply: 'once' })
    const calls = callsTo('/api/session/ses_u6_1/permission/per_u6_1/reply')
    expect(calls).toHaveLength(1)
    const body = JSON.parse(String(calls[0][1]?.body)) as Record<string, unknown>
    expect(body['reply']).toBe('once')
    expect(body['question_id']).toBe('q_u6_1')
  })

  it('permission_ask 挂起选项 → 不 reply（{handled:true}，核请求保持挂起不放行）', async () => {
    const result = await resolveU6QuestionDecision(
      u6Payload({
        source: 'permission_ask',
        submission_id: null,
        request_id: 'per_u6_1',
        decision: { decision: 'hold', selected_option: '挂起稍后决定', comment: null }
      })
    )

    expect(result).toEqual({ handled: true })
    expect(fetchMock).not.toHaveBeenCalled()
  })

  // ---- f23 E5b-1（2026-10-17）：comment（填空/补充）穿透核查锁定 -------------------
  // 变更档：.trae/documents/20261017_模块6_U6填空通道修复.md。修前红：
  // governance_submission 分支 body 无 comment 字段（红先证 = 本用例先于修复跑出
  // body.comment undefined）；permission_ask 分支既有 message 通道为核查锁定（未断）。

  it('governance_submission comment 原样透传桥接 body（f23 E5b-1 修点为 add-only 字段）', async () => {
    const result = await resolveU6QuestionDecision(
      u6Payload({
        decision: {
          decision: '拒绝并告知理由',
          selected_option: '拒绝并告知理由',
          comment: '范围太大，请拆分成最小变更后重新上交'
        }
      })
    )

    expect(result).toEqual({ handled: true, decision: 'deny' })
    const calls = callsTo('/api/governance/submission/sub_u6_1/reply')
    expect(calls).toHaveLength(1)
    const body = JSON.parse(String(calls[0][1]?.body)) as Record<string, unknown>
    expect(body['comment']).toBe('范围太大，请拆分成最小变更后重新上交')
  })

  it('governance_submission 无 comment → body.comment = null（行为不变量，与旧行为等价）', async () => {
    const result = await resolveU6QuestionDecision(u6Payload())

    expect(result).toEqual({ handled: true, decision: 'allow' })
    const calls = callsTo('/api/governance/submission/sub_u6_1/reply')
    expect(calls).toHaveLength(1)
    const body = JSON.parse(String(calls[0][1]?.body)) as Record<string, unknown>
    expect(body['comment']).toBeNull()
  })

  it('permission_ask 拒绝类 label → comment 作 message 达桥接 body（既有通道核查锁定）', async () => {
    const result = await resolveU6QuestionDecision(
      u6Payload({
        source: 'permission_ask',
        submission_id: null,
        request_id: 'per_u6_1',
        decision: { decision: '拒绝并告知理由', selected_option: '拒绝并告知理由', comment: '自定义拒绝理由：先补齐测试' }
      })
    )

    expect(result).toEqual({ handled: true, reply: 'reject' })
    const calls = callsTo('/api/session/ses_u6_1/permission/per_u6_1/reply')
    expect(calls).toHaveLength(1)
    const body = JSON.parse(String(calls[0][1]?.body)) as Record<string, unknown>
    expect(body['reply']).toBe('reject')
    expect(body['message']).toBe('自定义拒绝理由：先补齐测试')
  })
})
