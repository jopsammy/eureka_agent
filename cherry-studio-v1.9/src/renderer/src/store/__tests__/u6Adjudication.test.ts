/**
 * U6 裁决中心 slice 测试（S4.5 T7，F-H 五条原则 slice 层逐条验证）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.3。
 *
 * 覆盖：
 * - ②不漏：question_card 信号全部入列 pending（含 deadline 挂起态）；
 *   非 question_card 信号不入列；同 question_id 重放幂等跳过（键级防重）；
 * - ③不留：markDecided / markExpired 后 selectPendingEntries 不再返回；
 * - ①双向同步：markDecided 为单一 action——两侧消费同源 entry 状态一致
 *   （slice 层验证状态迁移原子性；组件层双向同步见 renderer-browser 测试）；
 * - ④简洁结构：条目仅含 context_summary + optionLabels + signal_id（召回锚点），
 *   不含 impact/risk 详情字段；
 * - ⑤状态机 + 重启恢复：pending→decided/expired 终态不可逆；persistReducer +
 *   内存 storage 模拟重启——pending 条目恢复、decided 恢复收口态。
 */
import type { U6Signal, U6SignalType } from '@shared/agents/types'
import { combineReducers, createStore } from '@reduxjs/toolkit'
import { persistReducer, persistStore } from 'redux-persist'
import { describe, expect, it } from 'vitest'

import u6AdjudicationReducer, {
  entryFromSignal,
  selectEntryByQuestionId,
  selectPendingCount,
  selectPendingEntries,
  u6AdjudicationActions,
  type U6AdjudicationState
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

const buildQuestionSignal = (
  signalId: string,
  questionId: string,
  overrides: Partial<U6Signal> = {},
  questionOverrides: Record<string, unknown> = {}
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_t7',
  parent_session_id: null,
  created_at: '2026-09-01T23:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_t7',
      submission_id: `sub_${questionId}`,
      context_summary: `请示上下文 ${questionId}`,
      deadline_if_any: null,
      options: [
        { label: '批准', impact: '契约变更生效', risk: '影响面大' },
        { label: '拒绝', impact: '维持现状', risk: '无' }
      ],
      ...questionOverrides
    }
  },
  ...overrides
})

const buildSignal = (signalId: string, signalType: U6SignalType, payload: Record<string, unknown>): U6Signal => ({
  signal_id: signalId,
  signal_type: signalType,
  level: 'L2',
  session_id: 'ses_t7',
  parent_session_id: null,
  payload,
  created_at: '2026-09-01T23:00:00+08:00'
})

const rootReducer = combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
type TestRootState = ReturnType<typeof rootReducer>

const emptyState = (): U6AdjudicationState => u6AdjudicationReducer(undefined, { type: '@@INIT' })

describe('u6Adjudication slice — F-H 五条原则', () => {
  it('②不漏：question_card 信号全部入列 pending（含 deadline 挂起态）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    store.dispatch(
      u6SignalActions.signalReceived(
        buildQuestionSignal('sig-2', 'q-2', {}, { deadline_if_any: '2099-01-01T00:00:00+08:00' })
      )
    )
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-3', 'q-3')))

    const pending = selectPendingEntries(store.getState() as TestRootState)
    expect(pending.map((e) => e.question_id)).toEqual(['q-1', 'q-2', 'q-3'])
    expect(pending.every((e) => e.status === 'pending')).toBe(true)
    // deadline 挂起态条目在列（deadline_if_any 保留）
    expect(pending[1].deadline_if_any).toBe('2099-01-01T00:00:00+08:00')
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(3)
  })

  it('②不漏防御：非 question_card 信号不入列；同 question_id 重放幂等跳过', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildSignal('sig-n1', 'notification', { content: 'x' })))
    store.dispatch(
      u6SignalActions.signalReceived(buildSignal('sig-g1', 'governance_status', { status: 'dispatching', detail: '' }))
    )
    expect(selectPendingEntries(store.getState() as TestRootState)).toHaveLength(0)

    // 重放（同 question_id 不同 signal_id——键级防重与 u6Signal signal_id 去重双保险）
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-q1', 'q-dup')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-q1-replay', 'q-dup')))
    const pending = selectPendingEntries(store.getState() as TestRootState)
    expect(pending).toHaveLength(1)
    // 首达为准：signal_id 保持首次到达值
    expect(pending[0].signal_id).toBe('sig-q1')
  })

  it('③去重回填戳：先到无戳、后到带戳 → 既有条目补写 channel_session_id（Stage0 按会话隔离修复）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-stamp')))
    // 先到者无戳（主路径映射缺失/旧持久化行）——此时条目落「未归属」桶
    expect(selectEntryByQuestionId(store.getState() as TestRootState, 'q-stamp')?.channel_session_id).toBeUndefined()

    // 同 question_id 后到者带戳（live 拦截/反查命中）——去重分支必须回填，不能永久留孤儿
    store.dispatch(
      u6SignalActions.signalReceived({
        ...buildQuestionSignal('sig-1-late', 'q-stamp'),
        channel_session_id: 'sess-a'
      } as U6Signal)
    )
    const entry = selectEntryByQuestionId(store.getState() as TestRootState, 'q-stamp')
    expect(entry?.channel_session_id).toBe('sess-a')
    // 幂等：首达为准不被覆盖
    expect(entry?.signal_id).toBe('sig-1')
  })

  it('③不留：markDecided / markExpired 后条目脱离 pending', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2')))

    store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    store.dispatch(u6AdjudicationActions.markExpired({ question_id: 'q-2' }))

    const state = store.getState() as TestRootState
    expect(selectPendingEntries(state)).toHaveLength(0)
    // 状态机迁移：decided / expired 终态保留在 byQuestionId（收口显示与召回）
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.selected_option).toBe('批准')
    expect(state.u6Adjudication.byQuestionId['q-2'].status).toBe('expired')
  })

  it('①双向同步：markDecided 单一 action 驱动状态（两侧消费同源 entry）', () => {
    let state = emptyState()
    state = u6AdjudicationReducer(state, u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    // 同一 entry 引用被两个视图消费（对话流内嵌卡 / 裁决中心）——dispatch 一次即两侧一致
    state = u6AdjudicationReducer(
      state,
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '拒绝', selected_option: '拒绝', comment: '说明' }
      })
    )
    const entry = selectEntryByQuestionId({ u6Adjudication: state }, 'q-1')
    expect(entry?.status).toBe('decided')
    expect(entry?.decision?.selected_option).toBe('拒绝')
    expect(entry?.decided_at).toBeTruthy()
  })

  it('①幂等防御：已 decided/expired 条目重复 markDecided 不翻转（防双击/两侧同提）', () => {
    let state = emptyState()
    state = u6AdjudicationReducer(state, u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    state = u6AdjudicationReducer(
      state,
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    // 双击第二次提交（选择不同）不得翻转
    state = u6AdjudicationReducer(
      state,
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '拒绝', selected_option: '拒绝', comment: null }
      })
    )
    expect(state.byQuestionId['q-1'].decision?.selected_option).toBe('批准')
  })

  it('④简洁结构：条目含 context_summary + optionLabels + signal_id，不含 impact/risk 详情', () => {
    const signal = buildQuestionSignal('sig-1', 'q-1')
    const entry = entryFromSignal(signal)
    expect(entry).not.toBeNull()
    expect(entry!.context_summary).toBe('请示上下文 q-1')
    expect(entry!.optionLabels).toEqual(['批准', '拒绝'])
    expect(entry!.signal_id).toBe('sig-1')
    // ④红线：不展开详情——条目无 impact/risk 字段（详情按 signal_id 在 u6Signal.bySignalId 召回）
    expect(entry).not.toHaveProperty('options')
    expect(JSON.stringify(entry)).not.toContain('影响面大')
  })

  it('⑤状态机：decided/expired 终态不可逆（再 markExpired 不迁移 decided）', () => {
    let state = emptyState()
    state = u6AdjudicationReducer(state, u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    state = u6AdjudicationReducer(
      state,
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    state = u6AdjudicationReducer(state, u6AdjudicationActions.markExpired({ question_id: 'q-1' }))
    expect(state.byQuestionId['q-1'].status).toBe('decided')
  })

  it('⑤重启恢复：persist 机制模拟——pending 条目与 decided 收口态跨 store 恢复', async () => {
    // 内存 storage（redux-persist 协议 getItem/setItem）——模拟持久化介质
    const memory = new Map<string, string>()
    const storage = {
      getItem: (key: string) => Promise.resolve(memory.get(key) ?? null),
      setItem: (key: string, value: string) => Promise.resolve(memory.set(key, value)),
      removeItem: (key: string) => Promise.resolve(memory.delete(key))
    }
    const persistConfig = { key: 'test-u6-adjudication', storage, version: 1 }

    // 「首次运行」：两条 pending + 一条已裁决 → flush 落盘。
    // 等待 bootstrapped 后再 dispatch——rehydrate 未完成时 persistReducer 的
    // 写入通道被 gate（dispatch 的状态不会触发持久化写入）
    const makeStore = async () => {
      const store = createStore(
        persistReducer(persistConfig, rootReducer) as unknown as typeof rootReducer
      )
      const persistor = persistStore(store)
      for (let i = 0; i < 100 && !persistor.getState().bootstrapped; i++) {
        await new Promise((resolve) => setTimeout(resolve, 10))
      }
      return { store, persistor }
    }
    const runA = await makeStore()
    runA.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    runA.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2')))
    runA.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-3', 'q-3')))
    runA.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-3',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    // flush 保证状态写入持久化介质
    await runA.persistor.flush()

    // 「重启」：同一 storage 新 store——等待 rehydrate 完成（bootstrapped）
    const runB = await makeStore()
    const stateB = runB.store.getState() as TestRootState
    const pending = selectPendingEntries(stateB)
    expect(pending.map((e) => e.question_id).sort()).toEqual(['q-1', 'q-2'])
    expect(stateB.u6Adjudication.byQuestionId['q-3'].status).toBe('decided')

    // 清理 persist 通道
    await Promise.all([runA.persistor.purge(), runB.persistor.purge()])
    expect(memory.size).toBe(0)
  })

  it('防膨胀：超上限淘汰最旧非 pending 条目，pending 永不淘汰（②不漏兜底）', () => {
    const store = createStore(rootReducer)
    // 制造 130 条：前 125 条 decided（最旧的被淘汰），末 5 条 pending（保留）
    for (let i = 0; i < 130; i++) {
      store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal(`sig-${i}`, `q-${i}`)))
      if (i < 125) {
        store.dispatch(
          u6AdjudicationActions.markDecided({
            question_id: `q-${i}`,
            decision: { decision: '批准', selected_option: '批准', comment: null }
          })
        )
      }
    }
    const state = store.getState() as TestRootState
    expect(state.u6Adjudication.order.length).toBeLessThanOrEqual(128)
    // 最旧 decided（q-0/q-1）被逐出；pending 全量保留（q-125..q-129）
    const pending = selectPendingEntries(state)
    expect(pending).toHaveLength(5)
    expect(pending.map((e) => e.question_id)).toEqual(['q-125', 'q-126', 'q-127', 'q-128', 'q-129'])
    expect(state.u6Adjudication.byQuestionId['q-0']).toBeUndefined()
  })

  it('契约外防御：载荷缺 question_id 的信号不入列', () => {
    const store = createStore(rootReducer)
    const broken = buildQuestionSignal('sig-broken', 'q-should-not-exist')
    const question = broken.payload.question as Record<string, unknown>
    delete question.question_id
    store.dispatch(u6SignalActions.signalReceived(broken))
    expect(selectPendingEntries(store.getState() as TestRootState)).toHaveLength(0)
  })
})

/**
 * E26 收纳态键控（2026-09-29，变更档 20260929_模块0_E26裁决卡盯会话与最小化.md）：
 * setCenterLevel add-only 契约——按会话写入/覆盖、空 session_id 防御跳过、
 * 不触碰既有条目状态机字段（byQuestionId/order 不动）。
 */
describe('u6Adjudication slice — E26 收纳态按会话键控（setCenterLevel）', () => {
  it('按 session_id 写入 level；同会话覆盖、异会话隔离', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6AdjudicationActions.setCenterLevel({ session_id: 'sess-a', level: 'hidden' }))
    store.dispatch(u6AdjudicationActions.setCenterLevel({ session_id: 'sess-b', level: 'panel' }))
    let map = (store.getState() as TestRootState).u6Adjudication.centerLevelBySessionId
    expect(map).toEqual({ 'sess-a': 'hidden', 'sess-b': 'panel' })

    // 同会话覆盖（会话内最新形态胜出）；他会话不受影响（隔离）
    store.dispatch(u6AdjudicationActions.setCenterLevel({ session_id: 'sess-a', level: 'dot' }))
    map = (store.getState() as TestRootState).u6Adjudication.centerLevelBySessionId
    expect(map).toEqual({ 'sess-a': 'dot', 'sess-b': 'panel' })
  })

  it('空 session_id 防御跳过；不触碰条目状态机字段（add-only 边界）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-e26', 'q-e26')))
    store.dispatch(u6AdjudicationActions.setCenterLevel({ session_id: '', level: 'hidden' }))
    const state = store.getState() as TestRootState
    // 空 id 不写入（不猜键）
    expect(state.u6Adjudication.centerLevelBySessionId).toBeUndefined()
    // 条目状态机字段不受收纳态写入影响
    expect(state.u6Adjudication.order).toEqual(['q-e26'])
    expect(state.u6Adjudication.byQuestionId['q-e26'].status).toBe('pending')
  })
})
