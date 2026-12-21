// E18-A4【T9-I.2】P2/R3-2：双 stub 后到 rekey 覆盖丢 blocks——缺陷形态确定性取证
//（通道A 红先证用例；R3-2 本批不改码，跑红取证后转 it.fails 入库）
//
// 变更档：.trae/documents/20260929_模块0_E18投影层同物归并.md（第三章 A4 / R3-2 处置）。
// 取证卷：evidence/T9I/i1_recon.md §三 S7（newMessage.ts:292-294 后到覆盖语义）+
//   §四 R3-2（「需活测核验后定改否」——本批登记通道B靶点）。
//
// 手法库：#7（变因对照/消融取证——纯 reducer 层确定性复现双 stub 合流语义；
//   生产触发时序（同核消息两次 live 实体化）在 kmm 落账面已坐实 8 组，
//   i1_recon §三.2，本用例钉 reducer 对该形态的处置结果）。
// 观测面：真 Redux store 终态（messages.entities 键集 / messageIdsByTopic 重复性 /
//   messageBlocks.entities 块的可达性——孤儿块 = 消息 blocks 数组不可达）。
// 基线：期望终态 = E18 判据①（同物不重复 + 无孤儿块）；旧码 = newId 已在场时
//   removeOne(newId) 后以 stub 覆盖（newMessage.ts:292-294）→ 先到实体 blocks 丢失。
// 窗口常量：无时间窗（同步 dispatch 链，注释声明）。
//
// 红先证（I8）：旧码 FAIL 形态 = 断言 blocks 并集 {blkA1, blkA2, blkB1} 不可达
//   （实体 B 覆盖 A → A 的 blkA1/blkA2 成孤儿——消息 blocks 数组仅 [blkB1]）。
//
// ⚠️ 入库形态：R3-2 修复（newMessage.ts reducer 合并语义，E19 域）落地前，本用例
//   以 it.fails 标记（预期红 = 已知缺陷锚）；修复后翻转为常规 it 断言。

import { configureStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import messageBlocksReducer from '@renderer/store/messageBlock'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { upsertOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockType } from '@renderer/types/newMessage'

const TOPIC = 'agent-session:ses_e18a4fixtures'
const ROUND_ID = 'round_msg_e18a4kernel'

function makeStore() {
  return configureStore({
    reducer: {
      messages: newMessagesReducer,
      messageBlocks: messageBlocksReducer
    } as any
  })
}

const mkBlock = (id: string, messageId: string) =>
  ({
    id,
    messageId,
    type: MessageBlockType.MAIN_TEXT,
    content: `content-${id}`,
    createdAt: '2026-09-29T04:00:00.000Z'
  }) as any

describe('E18-A4 P2/R3-2：双 stub 先后 rekey 同 round_* → 单实体 + blocks 并集无孤儿', () => {
  // 入库形态 = it.fails（已知缺陷锚）：红取证档 f13_t9i2_red_final.txt FAIL[7/7]
  // （round_* 双引用 + blkA1/blkA2 孤儿，newMessage.ts:292-294 后到覆盖语义）。
  // R3-2 修复（E19 域 reducer 合并语义，通道B活测核验后定改否）落地后翻转回
  // 常规 it——若意外提前转绿本用例会 FAIL 提醒翻转。
  it.fails('后到 stub rekey 到在场 newId 时，先到实体 blocks 不得丢失（并集保序）', () => {
    const store = makeStore()
    const dispatch = store.dispatch

    // 双 live stub（同核消息两次实体化形态——kmm 8 组双 uuid stub 同 round 落账同构）
    dispatch(
      newMessagesActions.addMessage({
        topicId: TOPIC,
        message: {
          id: 'uuid-stub-a',
          role: 'assistant',
          assistantId: 'agent-eureka',
          topicId: TOPIC,
          createdAt: '2026-09-29T04:00:00.000Z',
          status: 'success',
          blocks: ['blkA1', 'blkA2']
        } as any
      })
    )
    dispatch(
      newMessagesActions.addMessage({
        topicId: TOPIC,
        message: {
          id: 'uuid-stub-b',
          role: 'assistant',
          assistantId: 'agent-eureka',
          topicId: TOPIC,
          createdAt: '2026-09-29T04:00:01.000Z',
          status: 'success',
          blocks: ['blkB1']
        } as any
      })
    )
    for (const b of [mkBlock('blkA1', 'uuid-stub-a'), mkBlock('blkA2', 'uuid-stub-a'), mkBlock('blkB1', 'uuid-stub-b')]) {
      dispatch(upsertOneBlock(b))
    }

    // 先后 rekey 到同一 round_*（newMessage.ts:284-308 rekeyMessage）
    dispatch(newMessagesActions.rekeyMessage({ topicId: TOPIC, oldId: 'uuid-stub-a', newId: ROUND_ID }))
    dispatch(newMessagesActions.rekeyMessage({ topicId: TOPIC, oldId: 'uuid-stub-b', newId: ROUND_ID }))

    const state = store.getState()
    // 单实体（同物不重复）
    expect(state.messages.entities[ROUND_ID]).toBeDefined()
    expect(state.messages.entities['uuid-stub-a']).toBeUndefined()
    expect(state.messages.entities['uuid-stub-b']).toBeUndefined()
    const ids = state.messages.messageIdsByTopic[TOPIC]
    expect(ids.filter((id) => id === ROUND_ID)).toHaveLength(1)

    // 主断言（判据①无孤儿）：先到实体 blocks 并入——旧码 FAIL（覆盖丢 blkA1/blkA2，
    // 指向 newMessage.ts:292-294 removeOne(newId) 后以 stub 覆盖）
    const finalBlocks = state.messages.entities[ROUND_ID]?.blocks ?? []
    expect(new Set(finalBlocks)).toEqual(new Set(['blkA1', 'blkA2', 'blkB1']))
  })
})
