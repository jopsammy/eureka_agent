// P2 投影鲁棒化 · 渲染层 reducer 红先证（2026-12-10，基线与根因档见 .trae/documents/20261210_*）。
//
// 变更档：.trae/documents/20261210_模块0_P2投影鲁棒化实现.md
// 依据：INV-1（单调归约）/ INV-2（快照带版本，低于现有版本即丢弃）/ INV-3（绝不盲 REPLACE）。
//
// 红先证（改前 RED → 改后 GREEN）：
//   ① 旧快照 projectionSeq < applied 晚到覆盖新内容（改前复现覆盖；改后丢弃）。
//   ③ confirmed-empty 旧版本清空新内容（改前复现清空；改后不清）。
// 另含：== applied 差集幂等（id 序引用稳定）、> applied 前移、保留本地无 seq 的乐观 user。
import { configureStore } from '@reduxjs/toolkit'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus } from '@renderer/types/newMessage'
import { describe, expect, it } from 'vitest'

import newMessagesReducer, { newMessagesActions } from '../newMessage'

const TOPIC = 'agent-session:ses_p2_proj'

type Extra = { seq?: number; turnId?: string }
const mk = (
  id: string,
  role: Message['role'],
  status: Message['status'],
  extra: Extra = {},
  blocks: string[] = []
): Message =>
  ({
    id,
    role,
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: '2026-12-10T00:00:00.000Z',
    status,
    blocks,
    ...extra
  }) as unknown as Message

type TestStore = ReturnType<typeof makeStore>
const makeStore = () => configureStore({ reducer: { messages: newMessagesReducer } })
const ids = (s: TestStore) => s.getState().messages.messageIdsByTopic[TOPIC]
const statusOf = (s: TestStore, id: string) => s.getState().messages.entities[id]?.status

const receive = (store: TestStore, messages: Message[], projectionSeq?: number, source = 'history-snapshot') =>
  store.dispatch(
    newMessagesActions.messagesReceived({
      topicId: TOPIC,
      messages,
      source,
      ...(projectionSeq !== undefined ? { projectionSeq } : {})
    } as never)
  )

describe('P2 INV-2/INV-3 messagesReceived 单调版本门 + 非盲 REPLACE', () => {
  it('① 旧快照 projectionSeq < applied 晚到 ⇒ 丢弃（不覆盖新内容/新 status）', () => {
    const store = makeStore()
    // 权威新快照：seq=10，m1 终态 success
    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)
    expect(statusOf(store, 'm1')).toBe(AssistantMessageStatus.SUCCESS)

    // 旧快照晚到：projectionSeq=5，m1 stale processing
    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 5 })], 5)

    // 修前 RED：盲 REPLACE ⇒ status 被洗回 processing；修后 GREEN：丢弃 ⇒ 维持 success
    expect(statusOf(store, 'm1'), '旧版本快照不得覆盖新内容').toBe(AssistantMessageStatus.SUCCESS)
    expect(ids(store)).toEqual(['m1'])
  })

  it('③ confirmed-empty 旧版本 ⇒ 不清空新内容', () => {
    const store = makeStore()
    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)

    // 旧的真空快照（projectionSeq=5 < applied=10）
    receive(store, [], 5)

    // 修前 RED：空数组 REPLACE ⇒ 清空为 []；修后 GREEN：版本门拒绝清空
    expect(ids(store), '旧 confirmed-empty 不得清空新内容').toEqual(['m1'])
    expect(statusOf(store, 'm1')).toBe(AssistantMessageStatus.SUCCESS)
  })

  it('confirmed-empty 版本 >= applied ⇒ 仍可清空（真删除会话可收敛，铁律不牺牲）', () => {
    const store = makeStore()
    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)

    receive(store, [], 10)
    expect(ids(store), '同/更高版本 confirmed-empty 必须可收敛为空').toEqual([])
  })

  it('== applied 差集幂等 ⇒ 同内容不再整体替换 id 序（引用稳定）', () => {
    const store = makeStore()
    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)
    const refBefore = ids(store)

    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)
    expect(ids(store), '同版本同内容 ⇒ 幂等空操作（id 数组引用不变）').toBe(refBefore)
  })

  it('> applied ⇒ 应用并前移水位', () => {
    const store = makeStore()
    receive(store, [mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)
    receive(
      store,
      [
        mk('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 }),
        mk('m2', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 20 })
      ],
      20
    )
    expect(ids(store)).toEqual(['m1', 'm2'])
  })

  it('INV-3 非盲 REPLACE ⇒ 保留本地无核 seq 的乐观 user（不因快照缺 id 丢用户消息）', () => {
    const store = makeStore()
    // 本地乐观 user（无核 seq，无版本）先入
    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [mk('uLocal', 'user', AssistantMessageStatus.SUCCESS)]
      } as never)
    )
    // 核快照尚不含该 user
    receive(store, [mk('a1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })], 10)

    expect(ids(store), '本地乐观 user 必须保留').toContain('uLocal')
    expect(ids(store)).toContain('a1')
  })
})
