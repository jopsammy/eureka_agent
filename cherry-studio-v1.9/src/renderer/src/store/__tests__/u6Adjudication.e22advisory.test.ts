/**
 * E22 裁决路由字段（D12）slice 层红先证：advisory 载荷提取（判据⑥ 呈现面数据源）。
 *
 * 变更文档：.trae/documents/20260929_模块0_E22裁决路由字段.md。
 *
 * D12（ledger/33 §九.2，人类 2026-09-28 裁决）：advisory 上交经
 * question_card（source=governance_submission）投递，SubmissionQuestion 超集字段
 * submission_type / bind_agent 由 Madoka 组装（悬空 bind_agent=""；绑定=单值治理族名）。
 * 裁决中心三类呈现（advisory 悬空 / advisory 绑定 / 普通）依赖 entry 提取这两字段。
 *
 * 红形态（对旧实现 FAIL 预期，先红后绿——本文件写于实现前）：
 * - 旧 entryFromSignal 不提取 submission_type/bind_agent → entry 字段 undefined（红）。
 */
import type { U6Signal } from '@shared/agents/types'
import { combineReducers, createStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import u6AdjudicationReducer, {
  entryFromSignal,
  selectEntryByQuestionId,
  type U6AdjudicationState
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

const buildQuestionSignal = (
  signalId: string,
  questionId: string,
  questionOverrides: Record<string, unknown> = {}
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_e22',
  parent_session_id: null,
  created_at: '2026-09-29T07:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_e22',
      submission_id: `sub_${questionId}`,
      context_summary: `E22 请示 ${questionId}`,
      deadline_if_any: null,
      options: [
        { label: '批准', impact: '执行', risk: '低' },
        { label: '拒绝', impact: '维持现状', risk: '无' }
      ],
      ...questionOverrides
    }
  }
})

const rootReducer = combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
type TestRootState = ReturnType<typeof rootReducer>

const emptyState = (): U6AdjudicationState => u6AdjudicationReducer(undefined, { type: '@@INIT' })

describe('u6Adjudication slice — E22 advisory 载荷提取（D12 判据⑥）', () => {
  it('悬空 advisory：entry 提取 submission_type=advisory 且 bind_agent 为空串', () => {
    const signal = buildQuestionSignal('sig-adv1', 'q-adv1', { submission_type: 'advisory', bind_agent: '' })
    const entry = entryFromSignal(signal)
    expect(entry).not.toBeNull()
    expect(entry!.submission_type).toBe('advisory')
    expect(entry!.bind_agent ?? '').toBe('')
  })

  it('绑定 advisory：entry 提取单值治理族 bind_agent', () => {
    const signal = buildQuestionSignal('sig-adv2', 'q-adv2', { submission_type: 'advisory', bind_agent: 'GN-004' })
    const entry = entryFromSignal(signal)
    expect(entry).not.toBeNull()
    expect(entry!.submission_type).toBe('advisory')
    expect(entry!.bind_agent).toBe('GN-004')
  })

  it('普通治理上交：submission_type 透传（contract/anchor/GN-004）', () => {
    for (const t of ['contract', 'anchor', 'GN-004']) {
      const signal = buildQuestionSignal(`sig-${t}`, `q-${t}`, { submission_type: t })
      const entry = entryFromSignal(signal)!
      expect(entry.submission_type).toBe(t)
    }
  })

  it('旧信号兼容：无 submission_type/bind_agent 字段的信号 → undefined（不猜键）', () => {
    const signal = buildQuestionSignal('sig-old', 'q-old')
    const entry = entryFromSignal(signal)
    expect(entry).not.toBeNull()
    expect(entry!.submission_type).toBeUndefined()
    expect(entry!.bind_agent).toBeUndefined()
  })

  it('经 signalReceived 入列后 entry 保留 advisory 字段（extraReducers 链路）', () => {
    const store = createStore(rootReducer)
    store.dispatch(
      u6SignalActions.signalReceived(
        buildQuestionSignal('sig-adv3', 'q-adv3', { submission_type: 'advisory', bind_agent: 'Homura' })
      )
    )
    const state = store.getState() as TestRootState
    const entry = selectEntryByQuestionId(state, 'q-adv3')
    expect(entry?.submission_type).toBe('advisory')
    expect(entry?.bind_agent).toBe('Homura')
    // 兼容锚：空态 shape 无新字段不炸（旧持久化态迁移缺省）
    expect(emptyState().byQuestionId).toEqual({})
  })
})
