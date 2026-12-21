// DK-2（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）：
// u6 信号呈现链对「提交时无订阅会话」的结构性缺失修复——方案甲：
//   主进程侧挂 u6_signal.v2.published tap（复用 D1 登记 tap 模式）→
//   question_card 落 awaiting 持久化真相（主进程侧）→ 落账后主动推送渲染层
//   （零触点事件源延伸）；awaiting_human state=clear / UI 决策回传成功 →
//   核销持久化行。渲染层启动/激活时对账拉取见 useU6AwaitingPull（渲染层测试族）。
// 红先证（I8）：实现前全部应红（startU6AwaitingPersistence 不存在 / 无 tap 消费），
// 证据落 evidence/B8/dk12_fix/red_dk2_*.txt。
//
// 模块加载纪律：同 EurekaAgentService.kernelMirror.test.ts——VITEST 守卫跳过
// 生产自动接线，本测试手动调 startU6AwaitingPersistence 注入 deps（spies）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { U6Signal } from '@shared/agents/types'

const hoisted = vi.hoisted(() => ({
  persistQuestionCard: vi.fn(),
  resolveBySubmissionId: vi.fn(),
  markResolvedByQuestionId: vi.fn(),
  publish: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerKernelMirrorSession: vi.fn()
  }
}))

type KernelEvent = Record<string, unknown>
type MirrorModule = typeof import('../EurekaAgentService')

/** 轮询等待条件成立（tap 处理器为异步 fire-and-forget，窗口化判据防悬挂）。 */
async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadModule(): Promise<MirrorModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

function dispatchEvent(mod: MirrorModule, event: KernelEvent): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
}

/** governance 型 question_card 信号（U6_human_signal_gateway.pyi 2.0.0 payload 分形）。 */
const questionCardSignal = (overrides: { questionId?: string; submissionId?: string | null; sessionId?: string } = {}): U6Signal =>
  ({
    signal_id: 'sig_q1',
    signal_type: 'question_card',
    level: 'L3',
    session_id: overrides.sessionId ?? 'ses_ob9',
    parent_session_id: null,
    created_at: '2026-09-26T03:00:00+08:00',
    payload: {
      source: 'governance_submission',
      question: {
        question_id: overrides.questionId ?? 'q_ob9_1',
        session_id: overrides.sessionId ?? 'ses_ob9',
        submission_id: overrides.submissionId === undefined ? 'sub_ob9_1' : overrides.submissionId,
        context_summary: 'OB-9 治理请示',
        deadline_if_any: null,
        options: [
          { label: '批准', impact: '执行', risk: '低' },
          { label: '拒绝', impact: '维持现状', risk: '无' }
        ]
      }
    }
  }) as U6Signal

function startPersistence(mod: MirrorModule): void {
  mod.startU6AwaitingPersistence({
    persistQuestionCard: hoisted.persistQuestionCard,
    resolveBySubmissionId: hoisted.resolveBySubmissionId,
    markResolvedByQuestionId: hoisted.markResolvedByQuestionId,
    publish: hoisted.publish
  })
}

describe('DK-2 主进程 u6_signal tap：question_card 落持久化真相 + 零触点推送', () => {
  beforeEach(() => {
    hoisted.persistQuestionCard.mockReset()
    hoisted.resolveBySubmissionId.mockReset()
    hoisted.markResolvedByQuestionId.mockReset()
    hoisted.publish.mockReset()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('question_card 到达（无频道订阅者）→ persist 落账 + publish 推送渲染层（signal 原样）', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    const signal = questionCardSignal()
    dispatchEvent(mod, { type: 'u6_signal.v2.published', data: signal, sessionID: 'ses_ob9' })

    expect(await waitFor(() => hoisted.persistQuestionCard.mock.calls.length > 0)).toBe(true)
    expect(hoisted.persistQuestionCard).toHaveBeenCalledWith(signal)
    expect(hoisted.publish).toHaveBeenCalledWith(signal)
    mod.stopU6AwaitingPersistence()
  })

  it('主路径打戳：kernel→cherry 反查命中 → persist/publish 均带 channel_session_id（Stage0 按会话隔离）', async () => {
    const mod = await loadModule()
    mod.startU6AwaitingPersistence({
      persistQuestionCard: hoisted.persistQuestionCard,
      resolveBySubmissionId: hoisted.resolveBySubmissionId,
      markResolvedByQuestionId: hoisted.markResolvedByQuestionId,
      publish: hoisted.publish,
      resolveChannelSessionId: async (kernelId: string) => (kernelId === 'ses_ob9' ? 'sess_cherry_ob9' : null)
    })

    dispatchEvent(mod, { type: 'u6_signal.v2.published', data: questionCardSignal(), sessionID: 'ses_ob9' })

    expect(await waitFor(() => hoisted.persistQuestionCard.mock.calls.length > 0)).toBe(true)
    const persisted = hoisted.persistQuestionCard.mock.calls[0][0] as U6Signal & { channel_session_id?: string }
    expect(persisted.channel_session_id).toBe('sess_cherry_ob9')
    const published = hoisted.publish.mock.calls[0][0] as U6Signal & { channel_session_id?: string }
    expect(published.channel_session_id).toBe('sess_cherry_ob9')
    mod.stopU6AwaitingPersistence()
  })

  it('question_card 缺 question_id → fail-closed 零落账零推送（不入持久化真相的残帧）', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    const signal = questionCardSignal()
    ;(signal.payload as { question: Record<string, unknown> }).question.question_id = ''
    dispatchEvent(mod, { type: 'u6_signal.v2.published', data: signal, sessionID: 'ses_ob9' })

    await new Promise((r) => setTimeout(r, 150))
    expect(hoisted.persistQuestionCard).not.toHaveBeenCalled()
    expect(hoisted.publish).not.toHaveBeenCalled()
    mod.stopU6AwaitingPersistence()
  })

  it('缺 signal_id/session_id 的残帧 → fail-closed 零副作用（buildU6SignalPart 同款防线）', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    dispatchEvent(mod, {
      type: 'u6_signal.v2.published',
      data: { signal_type: 'question_card', payload: { source: 'governance_submission', question: { question_id: 'q_x' } } },
      sessionID: 'ses_ob9'
    })

    await new Promise((r) => setTimeout(r, 150))
    expect(hoisted.persistQuestionCard).not.toHaveBeenCalled()
    expect(hoisted.publish).not.toHaveBeenCalled()
    mod.stopU6AwaitingPersistence()
  })

  it('awaiting_human state=clear + submission_id → 按 submission_id 核销持久化行', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    dispatchEvent(mod, {
      type: 'u6_signal.v2.published',
      data: {
        signal_id: 'sig_clear1',
        signal_type: 'awaiting_human',
        level: 'L2',
        session_id: 'ses_ob9',
        parent_session_id: null,
        created_at: '2026-09-26T03:01:00+08:00',
        payload: { state: 'clear', submission_id: 'sub_ob9_1', reason: '人类已裁决' }
      },
      sessionID: 'ses_ob9'
    })

    expect(await waitFor(() => hoisted.resolveBySubmissionId.mock.calls.length > 0)).toBe(true)
    expect(hoisted.resolveBySubmissionId).toHaveBeenCalledWith('sub_ob9_1')
    mod.stopU6AwaitingPersistence()
  })

  it('awaiting_human state=enter / notification → 不核销不落账（仅 question_card 入真相）', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    dispatchEvent(mod, {
      type: 'u6_signal.v2.published',
      data: {
        signal_id: 'sig_enter1',
        signal_type: 'awaiting_human',
        level: 'L2',
        session_id: 'ses_ob9',
        parent_session_id: null,
        created_at: '2026-09-26T03:01:00+08:00',
        payload: { state: 'enter', submission_id: 'sub_ob9_1', reason: '等待人类' }
      },
      sessionID: 'ses_ob9'
    })
    dispatchEvent(mod, {
      type: 'u6_signal.v2.published',
      data: {
        signal_id: 'sig_note1',
        signal_type: 'notification',
        level: 'L1',
        session_id: 'ses_ob9',
        parent_session_id: null,
        created_at: '2026-09-26T03:01:01+08:00',
        payload: { content: 'hi' }
      },
      sessionID: 'ses_ob9'
    })

    await new Promise((r) => setTimeout(r, 150))
    expect(hoisted.persistQuestionCard).not.toHaveBeenCalled()
    expect(hoisted.resolveBySubmissionId).not.toHaveBeenCalled()
    mod.stopU6AwaitingPersistence()
  })
})

describe('DK-2 UI 决策回传核销钩子（resolveU6QuestionDecision 成功 → 核销持久化行）', () => {
  const fetchMock = vi.fn()

  beforeEach(() => {
    hoisted.persistQuestionCard.mockReset()
    hoisted.resolveBySubmissionId.mockReset()
    hoisted.markResolvedByQuestionId.mockReset()
    hoisted.publish.mockReset()
    fetchMock.mockReset()
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ data: { ok: true } }), { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('governance 决策回传成功 → markResolvedByQuestionId(question_id, submission_id)', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    const result = await mod.resolveU6QuestionDecision({
      question_id: 'q_ob9_1',
      source: 'governance_submission',
      submission_id: 'sub_ob9_1',
      request_id: null,
      session_id: 'ses_ob9',
      decision: { decision: 'allow', selected_option: '批准（交由 Geass（契约管理者）执行）', comment: null }
    })

    expect(result.handled).toBe(true)
    expect(hoisted.markResolvedByQuestionId).toHaveBeenCalledWith('q_ob9_1', 'sub_ob9_1')
    mod.stopU6AwaitingPersistence()
  })

  it('回传未受理（缺 submission_id fail-closed）→ 不核销', async () => {
    const mod = await loadModule()
    startPersistence(mod)

    const result = await mod.resolveU6QuestionDecision({
      question_id: 'q_ob9_2',
      source: 'governance_submission',
      submission_id: null,
      request_id: null,
      session_id: 'ses_ob9',
      decision: { decision: 'allow', selected_option: '批准（交由 Geass（契约管理者）执行）', comment: null }
    })

    expect(result.handled).toBe(false)
    expect(hoisted.markResolvedByQuestionId).not.toHaveBeenCalled()
    expect(fetchMock).not.toHaveBeenCalled()
    mod.stopU6AwaitingPersistence()
  })
})
