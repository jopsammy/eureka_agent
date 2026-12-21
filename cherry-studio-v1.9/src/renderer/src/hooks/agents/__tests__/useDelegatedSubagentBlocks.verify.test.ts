/**
 * F17 R7-B3-P2 独立验证（通道 A 补充）——由独立验证会话新增，不修改产品码。
 *
 * 与实施者 `useDelegatedSubagentBlocks.equiv.test.ts` 的差异：
 *   1) 显式红先证两跑：对「无关块更新不改引用」判据，先以**旧整表订阅体**为被测主体，
 *      证明其**能红**（反事实断言 shallowEqual(before,after)===true 必抛 AssertionError）；
 *      再以**新窄订阅体**证明其**能绿**（同断言成立）。判据非恒真。
 *   2) 补边界：topic 切换、空 topic、同 ref 多次委派顺序、混入非 SUBAGENT 块、跨消息顺序。
 *   3) 独立 oracle（不复用产品实现）逐项比对。
 *
 * 纯 selector 断言（不渲染 React），规避 §4.8 jsdom 双实例问题。
 */
import { configureStore } from '@reduxjs/toolkit'
import type { RootState } from '@renderer/store'
import messageBlocksReducer, { messageBlocksSelectors, updateOneBlock, upsertOneBlock } from '@renderer/store/messageBlock'
import newMessagesReducer, { newMessagesActions, selectMessagesForTopic } from '@renderer/store/newMessage'
import type { Message, MessageBlock, SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { shallowEqual } from 'react-redux'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/hooks/useRuntime', () => ({ useRuntime: () => ({ chat: { activeSessionIdMap: {} } }) }))
vi.mock('@renderer/store', () => ({ useAppSelector: () => [] }))
vi.mock('@renderer/utils/agentSession', () => ({ buildAgentSessionTopicId: (id: string) => `agent-session:${id}` }))

import { selectDelegatedSubagentBlocks } from '../useDelegatedSubagentBlocks'

const TA = 'agent-session:TA'
const TB = 'agent-session:TB'
const CREATED = '2026-10-09T00:00:00.000Z'

const makeStore = () => configureStore({ reducer: { messageBlocks: messageBlocksReducer, messages: newMessagesReducer } })
const fullState = (store: ReturnType<typeof makeStore>): RootState => store.getState() as unknown as RootState

const mainText = (id: string, messageId: string): MessageBlock => ({
  id,
  messageId,
  type: MessageBlockType.MAIN_TEXT,
  status: MessageBlockStatus.SUCCESS,
  content: `content-${id}`,
  createdAt: CREATED
})

const subagent = (id: string, messageId: string, ref = 'S1', task = 't'): SubagentMessageBlock => ({
  id,
  messageId,
  type: MessageBlockType.SUBAGENT,
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'agent:' + ref, kind: 'task' },
  ref,
  task,
  childSessionId: null,
  parentSessionId: null,
  createdAt: CREATED
})

const assistantMsg = (id: string, topicId: string, blocks: string[]): Message =>
  ({ id, role: 'assistant', topicId, blocks, status: 'success', createdAt: CREATED }) as unknown as Message

/** 独立 oracle：直接用 selectMessagesForTopic + entities，逐项筛选 SUBAGENT（不引用产品派生函数）。 */
const oracle = (state: RootState, topicId: string): SubagentMessageBlock[] => {
  const messages = selectMessagesForTopic(state, topicId)
  const entities = messageBlocksSelectors.selectEntities(state)
  const out: SubagentMessageBlock[] = []
  for (const m of messages) for (const bid of m.blocks ?? []) {
    const b = entities[bid]
    if (b && b.type === MessageBlockType.SUBAGENT) out.push(b)
  }
  return out
}

describe('F17 R7-B3-P2 独立验证（通道 A）', () => {
  let store: ReturnType<typeof makeStore>
  beforeEach(() => {
    store = makeStore()
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TA, messages: [assistantMsg('mA', TA, ['a1', 'a2', 'a3'])] }))
    store.dispatch(upsertOneBlock(mainText('a1', 'mA')))
    store.dispatch(upsertOneBlock(subagent('a2', 'mA', 'S1', 'task-A')))
    store.dispatch(upsertOneBlock(mainText('a3', 'mA')))
  })

  it('[V1] 独立 oracle：同一 topic 下派生结果与逐项遍历逐项同引用/同序', () => {
    const got = selectDelegatedSubagentBlocks(fullState(store), TA)
    const ref = oracle(fullState(store), TA)
    expect(got.map((b) => b.id)).toEqual(ref.map((b) => b.id))
    expect(got.every((b, i) => b === ref[i])).toBe(true)
  })

  // ---- 红先证两跑制：判据 =「无关块更新不改派生数组引用」 ----
  it('[V2-RED] 红先证·能红：旧整表订阅体（entities map）对无关 MAIN_TEXT 更新 → shallowEqual=false（引用必变）', () => {
    const before = messageBlocksSelectors.selectEntities(fullState(store))
    store.dispatch(updateOneBlock({ id: 'a1', changes: { content: 'irrelevant' } }))
    const after = messageBlocksSelectors.selectEntities(fullState(store))
    // 旧订阅值确换引用（这就是旧调用点每次提交重渲的根因）
    expect(before).not.toBe(after)
    // 反事实断言「旧订阅值引用稳定」——判据有区分力 ⇒ 必抛 AssertionError
    let threw = false
    try {
      expect(shallowEqual(before, after)).toBe(true)
    } catch {
      threw = true
    }
    expect(threw).toBe(true)
  })

  it('[V3-GREEN] 红先证·能绿：新窄订阅派生数组对同一无关更新 → shallowEqual=true（引用稳定 ⇒ 调用点不重渲）', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TA)
    store.dispatch(updateOneBlock({ id: 'a1', changes: { content: 'irrelevant' } }))
    const after = selectDelegatedSubagentBlocks(fullState(store), TA)
    expect(after).not.toBe(before) // selector 每次构建新数组（与 entities 订阅体同形）
    expect(shallowEqual(before, after)).toBe(true) // 但元素引用不变 ⇒ react-redux 返回上一引用
    expect(before.every((b, i) => b === after[i])).toBe(true)
    // 正控：更新确实生效（区分力——不是「什么都没发生」的假绿）
    expect((fullState(store).messageBlocks.entities.a1 as { content: string }).content).toBe('irrelevant')
  })

  it('[V4] 无关块 upsert（孤儿）→ 派生数组 shallowEqual=true', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TA)
    store.dispatch(upsertOneBlock(mainText('orphan-z', 'mNONE')))
    const after = selectDelegatedSubagentBlocks(fullState(store), TA)
    expect(shallowEqual(before, after)).toBe(true)
  })

  it('[V5] SUBAGENT 块更新 → shallowEqual=false，内容/状态正确且指向更新后实体', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TA)
    store.dispatch(updateOneBlock({ id: 'a2', changes: { status: MessageBlockStatus.DONE, decision: 'ok' } }))
    const after = selectDelegatedSubagentBlocks(fullState(store), TA)
    expect(shallowEqual(before, after)).toBe(false)
    expect(after.length).toBe(1)
    expect(after[0].status).toBe(MessageBlockStatus.DONE)
    expect(after[0]).toBe(fullState(store).messageBlocks.entities.a2)
  })

  it('[V6] topic 切换：两支线各自派生互不泄漏', () => {
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TB, messages: [assistantMsg('mB', TB, ['b1', 'b2'])] }))
    store.dispatch(upsertOneBlock(subagent('b1', 'mB', 'S9', 'task-B')))
    store.dispatch(upsertOneBlock(mainText('b2', 'mB')))
    expect(selectDelegatedSubagentBlocks(fullState(store), TA).map((b) => b.id)).toEqual(['a2'])
    expect(selectDelegatedSubagentBlocks(fullState(store), TB).map((b) => b.id)).toEqual(['b1'])
    // TB 更新不影响 TA 派生引用
    const taBefore = selectDelegatedSubagentBlocks(fullState(store), TA)
    store.dispatch(updateOneBlock({ id: 'b2', changes: { content: 'x' } }))
    const taAfter = selectDelegatedSubagentBlocks(fullState(store), TA)
    expect(shallowEqual(taBefore, taAfter)).toBe(true)
  })

  it('[V7] 空 topic / null / 未知名 → 恒为空数组且稳定引用', () => {
    const empty = 'agent-session:EMPTY'
    store.dispatch(newMessagesActions.messagesReceived({ topicId: empty, messages: [] }))
    const e1 = selectDelegatedSubagentBlocks(fullState(store), empty)
    const e2 = selectDelegatedSubagentBlocks(fullState(store), empty)
    expect(e1).toEqual([])
    expect(shallowEqual(e1, e2)).toBe(true)
    expect(selectDelegatedSubagentBlocks(fullState(store), null)).toEqual([])
    expect(selectDelegatedSubagentBlocks(fullState(store), 'agent-session:NOPE')).toEqual([])
  })

  it('[V8] 同 ref 多次委派（多轮）→ 不去重、逐次展示、顺序保持', () => {
    store.dispatch(upsertOneBlock(subagent('a4', 'mA', 'S1', 'round-2')))
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TA, messages: [assistantMsg('mA', TA, ['a1', 'a2', 'a3', 'a4'])] }))
    const got = selectDelegatedSubagentBlocks(fullState(store), TA)
    expect(got.map((b) => b.id)).toEqual(['a2', 'a4'])
    expect(got.map((b) => b.ref)).toEqual(['S1', 'S1'])
    expect(got.map((b) => b.task)).toEqual(['task-A', 'round-2'])
  })

  it('[V10] W4 直接子守卫：parentSessionId 非空且不等于当前 activeSessionId 的块被排除（未归属保留）', () => {
    store.dispatch(
      upsertOneBlock({
        ...subagent('a5', 'mA', 'S2', 'grandchild'),
        parentSessionId: 'child-of-TA'
      })
    )
    store.dispatch(
      upsertOneBlock({
        ...subagent('a6', 'mA', 'S3', 'direct-child'),
        parentSessionId: 'TA'
      })
    )
    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TA,
        messages: [assistantMsg('mA', TA, ['a1', 'a2', 'a3', 'a5', 'a6'])]
      })
    )

    // 显式当前 activeSessionId = TA ⇒ 过滤 parentSessionId 非空且不等 TA 的 a5（孙辈）。
    const guarded = selectDelegatedSubagentBlocks(fullState(store), TA, 'TA')
    expect(guarded.map((b) => b.id)).toEqual(['a2', 'a6'])
    // 反事实红锚：若未过滤，结果会含 a5。
    expect(() => expect(guarded.map((b) => b.id)).toEqual(['a2', 'a5', 'a6'])).toThrow()

    // 兼容：未提供 activeSessionId（既有两参调用面）保持旧行为（不过滤）。
    expect(selectDelegatedSubagentBlocks(fullState(store), TA).map((b) => b.id)).toEqual(['a2', 'a5', 'a6'])
  })

  it('[V9] 混入非 SUBAGENT 块 + 跨消息 → 仅取 SUBAGENT，保序', () => {
    store.dispatch(newMessagesActions.messagesReceived({
      topicId: TA,
      messages: [assistantMsg('mA', TA, ['a1', 'a2', 'a3']), assistantMsg('mX', TA, ['x1', 'x2'])]
    }))
    store.dispatch(upsertOneBlock(subagent('x1', 'mX', 'S3', 'task-C')))
    store.dispatch(upsertOneBlock(mainText('x2', 'mX')))
    const got = selectDelegatedSubagentBlocks(fullState(store), TA)
    expect(got.map((b) => b.id)).toEqual(['a2', 'x1'])
  })
})
