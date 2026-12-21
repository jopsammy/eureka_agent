// F19 E4 / SubTask 4.2【红】messagesReceived REPLACE 引用稳定——同 id 集合逐位相等时
// 保留旧数组引用（消除 messageIdsByTopic 订阅者全量重渲染 =「重放两遍」体感的直接抑制）。
//
// 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md。
// 手法库：#7（变因对照——同集合/异集合两形态）。窗口常量：无时间窗（同步 reducer）。
// 红形态：修前无条件 `state.messageIdsByTopic[topicId] = messages.map(...)` ⇒ 新数组
//   ⇒ 同集合 REPLACE 引用必变（T1 红）。

import { configureStore } from '@reduxjs/toolkit'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus } from '@renderer/types/newMessage'
import { describe, expect, it } from 'vitest'

import newMessagesReducer, { newMessagesActions } from '../newMessage'

const TOPIC = 'agent-session:ses_f19e4_red'
const mk = (id: string): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: '2026-10-05T10:00:00.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: []
  }) as Message

type TestStore = ReturnType<typeof makeStore>
const makeStore = () => configureStore({ reducer: { messages: newMessagesReducer } })
const ids = (s: TestStore) => s.getState().messages.messageIdsByTopic[TOPIC]

describe('F19 E4 / 4.2 messagesReceived 引用稳定（V4.4 幂等）', () => {
  it('T1【红侧】同 id 集合（含块序同签名）REPLACE ⇒ messageIdsByTopic 引用不变', () => {
    const store = makeStore()
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [mk('m1'), mk('m2')] }))
    const refBefore = ids(store)

    // 实体对象为全新构造（upsertMany 照常执行），仅 id 集合逐位相等
    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [mk('m1'), mk('m2')], source: 'history-snapshot' } as never)
    )

    expect(ids(store)).toBe(refBefore)
  })

  it('T2【防过修】异集合 REPLACE ⇒ 引用更换 + 内容正确收敛', () => {
    const store = makeStore()
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [mk('m1'), mk('m2')] }))
    const refBefore = ids(store)

    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [mk('m1'), mk('m2'), mk('m3')], source: 'history-snapshot' } as never)
    )

    expect(ids(store)).not.toBe(refBefore)
    expect(ids(store)).toEqual(['m1', 'm2', 'm3'])
  })

  it('T3【顺序变化】同元素异序 ⇒ 引用更换（顺序是签名一部分，不得误稳定）', () => {
    const store = makeStore()
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [mk('m1'), mk('m2')] }))
    const refBefore = ids(store)

    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [mk('m2'), mk('m1')], source: 'history-snapshot' } as never)
    )

    expect(ids(store)).not.toBe(refBefore)
    expect(ids(store)).toEqual(['m2', 'm1'])
  })
})
