/**
 * F17 R7-B3-P2 等价护栏（红先证两跑制之单测侧）：`selectDelegatedSubagentBlocks` 与旧
 * 「整表 entities 订阅 + 遍历」输出**逐项相同**（同块/同序/同引用），且配合 `shallowEqual`
 * 后——**无关块更新 ⇒ 派生数组 shallow-equal（引用稳定 ⇒ 调用点不重渲）**；
 * **SUBAGENT 块更新/增删 ⇒ 不 shallow-equal（正常重渲）**。
 *
 * 变更档：.trae/documents/20261009_模块0_F17R7B3P2订阅窄化修复.md
 * 红锚：B3P2_78MS.md §6（`useDelegatedSubagentBlocks.ts:24` 整表订阅 → 调用点每次提交重渲 ~40ms）。
 * 说明：`shallowEqual` 正是传给 `useAppSelector` 的 equalityFn——故「shallow-equal=true」即
 * react-redux 返回上一引用（调用点不重渲）的充要条件（本文件以纯 selector 断言该条件，不渲染 React）。
 */
import { configureStore } from '@reduxjs/toolkit'
import type { RootState } from '@renderer/store'
import messageBlocksReducer, { updateOneBlock, upsertOneBlock } from '@renderer/store/messageBlock'
import { messageBlocksSelectors } from '@renderer/store/messageBlock'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { selectMessagesForTopic } from '@renderer/store/newMessage'
import type { Message, MessageBlock, SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { shallowEqual } from 'react-redux'
import { beforeEach, describe, expect, it, vi } from 'vitest'

// 切断 store/i18n/svg 资产等重依赖链（仅测纯 selector）——§4.8 mock 导出面完整。
vi.mock('@renderer/hooks/useRuntime', () => ({ useRuntime: () => ({ chat: { activeSessionIdMap: {} } }) }))
vi.mock('@renderer/store', () => ({ useAppSelector: () => [] }))
vi.mock('@renderer/utils/agentSession', () => ({ buildAgentSessionTopicId: (id: string) => `agent-session:${id}` }))

import { selectDelegatedSubagentBlocks } from '../useDelegatedSubagentBlocks'

const TOPIC = 'agent-session:S1'
const CREATED = '2026-10-09T00:00:00.000Z'

const makeStore = () =>
  configureStore({
    reducer: { messageBlocks: messageBlocksReducer, messages: newMessagesReducer }
  })

const mainText = (id: string): MessageBlock => ({
  id,
  messageId: 'm1',
  type: MessageBlockType.MAIN_TEXT,
  status: MessageBlockStatus.SUCCESS,
  content: `content-${id}`,
  createdAt: CREATED
})

const subagent = (id: string, ref = 'S1', task = 't'): SubagentMessageBlock => ({
  id,
  messageId: 'm1',
  type: MessageBlockType.SUBAGENT,
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'agent:' + ref, kind: 'task' },
  ref,
  task,
  childSessionId: null,
  parentSessionId: null,
  createdAt: CREATED
})

const assistantMsg = (blocks: string[]): Message =>
  ({
    id: 'm1',
    role: 'assistant',
    topicId: TOPIC,
    blocks,
    status: 'success',
    createdAt: CREATED
  }) as unknown as Message

/** 测试 store 仅为被测 selector 所需的子集（messages/messageBlocks）；按 RootState 结构投影。 */
const fullState = (store: ReturnType<typeof makeStore>): RootState => store.getState() as unknown as RootState

/** 旧实现口径（改前 `useDelegatedSubagentBlocks` 的 useMemo 体）：整表 entities 遍历。 —— 独立 oracle。 */
const legacyAlgorithm = (state: RootState): SubagentMessageBlock[] => {
  const messages = selectMessagesForTopic(state, TOPIC)
  const entities = messageBlocksSelectors.selectEntities(state)
  const out: SubagentMessageBlock[] = []
  for (const message of messages) {
    for (const blockId of message.blocks ?? []) {
      const block = entities[blockId]
      if (block && block.type === MessageBlockType.SUBAGENT) out.push(block)
    }
  }
  return out
}

describe('F17 R7-B3-P2: selectDelegatedSubagentBlocks 等价 + 引用稳定', () => {
  let store: ReturnType<typeof makeStore>
  beforeEach(() => {
    store = makeStore()
    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [assistantMsg(['b1', 'b2', 'b3'])] })
    )
    store.dispatch(upsertOneBlock(mainText('b1')))
    store.dispatch(upsertOneBlock(subagent('b2')))
    store.dispatch(upsertOneBlock(mainText('b3')))
  })

  it('与旧算法逐项相同（同块/同序/同引用）', () => {
    const state = fullState(store)
    const got = selectDelegatedSubagentBlocks(state, TOPIC)
    const oracle = legacyAlgorithm(state)
    expect(got.length).toBe(oracle.length)
    expect(got.every((b, i) => b === oracle[i])).toBe(true)
    expect(got.map((b) => b.id)).toEqual(['b2'])
  })

  it('无关块（MAIN_TEXT）更新 → 派生数组 shallow-equal（引用稳定 ⇒ 调用点不重渲）', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    store.dispatch(updateOneBlock({ id: 'b1', changes: { content: 'irrelevant-changed' } }))
    const after = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    // entities map 已换引用（旧订阅会在此重渲），但派生数组元素引用不变 ⇒ shallowEqual 为真
    expect(after).not.toBe(before) // selector 每次构建新数组
    expect(shallowEqual(before, after)).toBe(true)
    expect(before.every((b, i) => b === after[i])).toBe(true)
    // 提交确实发生（区分力正控：entities 引用确已变化）
    expect((store.getState().messageBlocks.entities.b1 as { content: string }).content).toBe('irrelevant-changed')
  })

  it('孤儿块 upsert → 派生数组 shallow-equal（与内容无关，引用稳定）', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    store.dispatch(upsertOneBlock(mainText('orphan-x')))
    const after = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    expect(shallowEqual(before, after)).toBe(true)
  })

  it('SUBAGENT 块更新 → 不 shallow-equal 且内容正确、顺序保持', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    store.dispatch(updateOneBlock({ id: 'b2', changes: { status: MessageBlockStatus.SUCCESS, decision: 'ok' } }))
    const after = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    expect(shallowEqual(before, after)).toBe(false)
    expect(after.length).toBe(1)
    expect(after[0].id).toBe('b2')
    expect(after[0].status).toBe(MessageBlockStatus.SUCCESS)
    expect(after[0]).toBe(store.getState().messageBlocks.entities.b2) // 指向更新后的实体对象
  })

  it('新增 SUBAGENT 块 → 不 shallow-equal，长度/顺序正确', () => {
    const before = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    store.dispatch(upsertOneBlock(subagent('b4', 'S2', 't2')))
    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [assistantMsg(['b1', 'b2', 'b3', 'b4'])] })
    )
    const after = selectDelegatedSubagentBlocks(fullState(store), TOPIC)
    expect(shallowEqual(before, after)).toBe(false)
    expect(after.map((b) => b.id)).toEqual(['b2', 'b4'])
  })

  it('topicId 为 null / 无匹配 → 恒为空数组（稳定引用）', () => {
    const a = selectDelegatedSubagentBlocks(fullState(store), null)
    const b = selectDelegatedSubagentBlocks(fullState(store), 'agent-session:NOPE')
    expect(a).toEqual([])
    expect(b).toEqual([])
  })
})
