/**
 * f23 E5b-3（2026-10-17）：核原生 question 接通 4c——B1 路线主进程侧（先红后绿）。
 *
 * 变更文档：.trae/documents/20261017_模块0_U0契约回传载荷扩展.md
 * 设计正本：.trae/specs/f23-ac-paradigm-migration/ledger/e5b_4c_design.md §3.2 Step 2/3。
 *
 * 覆盖（设计 §3.3 通道 A 红先证点 3/4）：
 * 3. question.v2.asked → callID→{que_requestID, kernelSessionID} 登记；缺键与 miss fail-closed；
 * 4. 决策载荷 → 桥接 URL=/api/session/:sid/question/:rid/reply、body answers string[][]；
 *    拒绝 → /api/session/:sid/question/:rid/reject；解决即删（重复提交 fail-closed）。
 *
 * mock 链与 EurekaAgentService.governance.test.ts / timing.test.ts 一致（类本体 + 模块级
 * 导出均在 EurekaAgentService 模块，重依赖链 mock 最简面）。
 */
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest'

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

import EurekaAgentService from '../EurekaAgentService'
import {
  extractKernelQuestionPayload,
  kernelQuestionRelay,
  registerKernelQuestionFromControl,
  resolveKernelQuestionDecision,
  type EurekaControlRequest
} from '../EurekaAgentService'

/** question.v2.asked 控制事件（桥接映射形态：data.tool.callID + data.id→requestID）。 */
const control = (overrides: Partial<EurekaControlRequest> = {}): EurekaControlRequest => ({
  type: 'question.v2.asked',
  sessionID: 'ses_kq_1',
  requestID: 'que_1',
  data: {
    questions: [{ question: '选哪个', header: '测试', options: [{ label: 'A' }, { label: 'B' }] }],
    tool: { messageID: 'msg_1', callID: 'call_1' }
  },
  ...overrides
})

describe('extractKernelQuestionPayload（fail-closed 校验）', () => {
  it('完整 answers string[][] → 归一透出', () => {
    expect(extractKernelQuestionPayload({ kernelQuestion: { answers: [['A', 'B'], ['custom']] } })).toEqual({
      answers: [['A', 'B'], ['custom']]
    })
  })

  it('reject:true → 拒绝载荷（无需 answers）', () => {
    expect(extractKernelQuestionPayload({ kernelQuestion: { reject: true } })).toEqual({ reject: true })
  })

  it('缺键/非法形态 → fail-closed null', () => {
    expect(extractKernelQuestionPayload(undefined)).toBeNull()
    expect(extractKernelQuestionPayload({})).toBeNull()
    expect(extractKernelQuestionPayload({ kernelQuestion: 'x' as never })).toBeNull()
    expect(extractKernelQuestionPayload({ kernelQuestion: { answers: [] } })).toBeNull()
    expect(extractKernelQuestionPayload({ kernelQuestion: { answers: ['不是矩阵'] } })).toBeNull()
    expect(extractKernelQuestionPayload({ kernelQuestion: { answers: [[2]] } })).toBeNull()
  })
})

describe('question.v2.asked 登记（callID→que/sid 映射）', () => {
  beforeEach(() => kernelQuestionRelay.clear())

  it('控制事件（tool.callID 在场）→ 登记映射', () => {
    const callID = registerKernelQuestionFromControl(control(), 'ses_kq_1')
    expect(callID).toBe('call_1')
    expect(kernelQuestionRelay.get('call_1')).toEqual({ requestID: 'que_1', kernelSessionID: 'ses_kq_1' })
  })

  it('缺 tool.callID → 不登记（返回 null）', () => {
    const noTool = control({ data: { questions: [] } })
    expect(registerKernelQuestionFromControl(noTool, 'ses_kq_1')).toBeNull()
    expect(kernelQuestionRelay.size()).toBe(0)
  })

  it('类内接线：handleControlRequest（question 分支）触发登记（修前红：仅日志不登记）', () => {
    const svc = new EurekaAgentService({})
    ;(svc as unknown as { handleControlRequest: (r: EurekaControlRequest, s: string) => string }).handleControlRequest(
      control(),
      'ses_kq_1'
    )
    expect(kernelQuestionRelay.get('call_1')).toEqual({ requestID: 'que_1', kernelSessionID: 'ses_kq_1' })
  })
})

describe('resolveKernelQuestionDecision（reply/reject → 桥接）', () => {
  let fetchMock: MockInstance<typeof fetch>

  beforeEach(() => {
    kernelQuestionRelay.clear()
    fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ data: null }), { status: 200 })
    )
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  const callsTo = (path: string) => fetchMock.mock.calls.filter(([input]) => String(input).includes(path))

  it('answers string[][] → POST /api/session/:sid/question/:rid/reply，body 完整矩阵（修前红：映射未登记 miss 拒答）', async () => {
    registerKernelQuestionFromControl(control(), 'ses_kq_1')

    const handled = await resolveKernelQuestionDecision('call_1', { answers: [['A', 'B'], ['custom 填空']] })

    expect(handled).toBe(true)
    const calls = callsTo('/api/session/ses_kq_1/question/que_1/reply')
    expect(calls).toHaveLength(1)
    expect(calls[0][1]?.method).toBe('POST')
    const body = JSON.parse(String(calls[0][1]?.body)) as Record<string, unknown>
    expect(body).toEqual({ answers: [['A', 'B'], ['custom 填空']] })
  })

  it('reject → POST /api/session/:sid/question/:rid/reject（无 answers body）', async () => {
    registerKernelQuestionFromControl(control(), 'ses_kq_1')

    const handled = await resolveKernelQuestionDecision('call_1', { reject: true })

    expect(handled).toBe(true)
    const calls = callsTo('/api/session/ses_kq_1/question/que_1/reject')
    expect(calls).toHaveLength(1)
    expect(calls[0][1]?.method).toBe('POST')
  })

  it('解决即删：同一 callID 再次提交 → miss fail-closed（不重复投递）', async () => {
    registerKernelQuestionFromControl(control(), 'ses_kq_1')

    await resolveKernelQuestionDecision('call_1', { answers: [['A']] })
    const again = await resolveKernelQuestionDecision('call_1', { answers: [['A']] })

    expect(again).toBe(false)
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('未登记 callID → miss fail-closed false（不发请求）', async () => {
    const handled = await resolveKernelQuestionDecision('call_ghost', { answers: [['A']] })
    expect(handled).toBe(false)
    expect(fetchMock).not.toHaveBeenCalled()
  })
})
