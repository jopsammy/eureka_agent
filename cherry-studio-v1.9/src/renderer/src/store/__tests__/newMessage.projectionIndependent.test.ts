// 独立验证叶 · GUI 投影鲁棒性故障注入（2026-12-10）。
//
// 本文件由「独立验证叶」编写，不复用实现者（P2）测试会话与用例；夹具与断言独立。
// 依据：.trae/documents/20261210_模块0_投影鲁棒性基线.md INV-1/2/3/6/7/8。
// 被测纯逻辑：newMessage.messagesReceived reducer（版本门 + 差集归约 + 非盲 REPLACE + 失败三值）。
//
// 故障注入覆盖：
//   I1 迟到旧快照（低 projectionSeq）不得覆盖内容/status
//   I2 重复 / 乱序投递 → 收敛到同一最终状态（INV-8 幂等 + 顺序无关）
//   I3 迟到旧空 confirmed-empty（低版本）不得清空新内容
//   I4 本地乐观 user（无核 seq）在快照缺该 id 时不被丢弃（INV-3）
//   I6 history-unavailable 永不 REPLACE（含低版本空载荷）
//   I7 per-entity 低 seq stale status 不得洗回旧 status（topic 门放行时仍拦）
import { configureStore } from '@reduxjs/toolkit'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus } from '@renderer/types/newMessage'
import { describe, expect, it } from 'vitest'

import newMessagesReducer, { newMessagesActions } from '../newMessage'

const TOPIC = 'agent-session:ses_indep_proj'

type Extra = { seq?: number; turnId?: string }

const msg = (
  id: string,
  role: Message['role'],
  status: Message['status'],
  blocks: string[] = [],
  extra: Extra = {}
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

const makeStore = () => configureStore({ reducer: { messages: newMessagesReducer } })
type Store = ReturnType<typeof makeStore>

const ids = (s: Store) => s.getState().messages.messageIdsByTopic[TOPIC]
const ent = (s: Store, id: string) => s.getState().messages.entities[id]
const applied = (s: Store) => s.getState().messages.appliedSeqByTopic[TOPIC]

const receive = (
  s: Store,
  messages: Message[],
  projectionSeq?: number,
  source: 'history-snapshot' | 'history-confirmed-empty' | 'history-unavailable' = 'history-snapshot'
) =>
  s.dispatch(
    newMessagesActions.messagesReceived({
      topicId: TOPIC,
      messages,
      source,
      ...(projectionSeq !== undefined ? { projectionSeq } : {})
    } as never)
  )

describe('独立验证: I1 迟到旧快照丢弃（INV-1/INV-2）', () => {
  it('低 projectionSeq 旧快照晚到 ⇒ 内容/status/水位均不被回退', () => {
    const s = makeStore()
    receive(s, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['blk_new'])], 10)
    const refNew = ent(s, 'm1')
    expect(refNew?.status).toBe(AssistantMessageStatus.SUCCESS)

    // 旧快照 seq=3，携带陈旧 processing + 旧块
    receive(s, [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, ['blk_old'])], 3)

    const after = ent(s, 'm1')
    expect(after?.status, '旧快照不得洗回 processing').toBe(AssistantMessageStatus.SUCCESS)
    expect(after?.blocks, '旧快照不得覆盖块').toEqual(['blk_new'])
    expect(after, '被丢弃快照不得触碰实体引用').toBe(refNew)
    expect(applied(s), '水位不得回退').toBe(10)
    expect(ids(s)).toEqual(['m1'])
  })
})

describe('独立验证: I3 迟到旧 confirmed-empty 不清空（INV-2/INV-7）', () => {
  it('低版本空快照在 applied 之后到达 ⇒ 本地内容保留', () => {
    const s = makeStore()
    receive(s, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['b1'])], 10)

    receive(s, [], 4, 'history-confirmed-empty')

    expect(ids(s), '旧真空不得清空新内容').toEqual(['m1'])
    expect(ent(s, 'm1')?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect(applied(s)).toBe(10)
  })

  it('对照：同版本 confirmed-empty ⇒ 真删除可收敛为空', () => {
    const s = makeStore()
    receive(s, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['b1'])], 10)
    receive(s, [], 10, 'history-confirmed-empty')
    expect(ids(s)).toEqual([])
  })
})

describe('独立验证: I4 本地乐观 user 保留（INV-3）', () => {
  it('快照缺本地无 seq 的 user id ⇒ 该乐观 user 不被丢弃', () => {
    const s = makeStore()
    // 本地乐观 user（无 seq、无版本）
    receive(s, [msg('uLocal', 'user', AssistantMessageStatus.SUCCESS, ['ub'])])
    // 核快照只含 assistant（尚无该 user 的核 id）
    receive(s, [msg('a1', 'assistant', AssistantMessageStatus.SUCCESS, ['ab'], { seq: 10 })], 10)

    expect(ids(s), '乐观 user 必须保留').toContain('uLocal')
    expect(ids(s), '核消息必须并入').toContain('a1')
  })

  it('对照：快照含该 user 核 id ⇒ 无重复（幂等并集）', () => {
    const s = makeStore()
    receive(s, [msg('uLocal', 'user', AssistantMessageStatus.SUCCESS, ['ub'])])
    receive(
      s,
      [
        msg('uLocal', 'user', AssistantMessageStatus.SUCCESS, ['ub'], { seq: 10 }),
        msg('a1', 'assistant', AssistantMessageStatus.SUCCESS, ['ab'], { seq: 10 })
      ],
      10
    )
    expect(ids(s).filter((x) => x === 'uLocal')).toHaveLength(1)
    expect(ids(s)).toEqual(['uLocal', 'a1'])
  })
})

describe('独立验证: I6 history-unavailable 永不 REPLACE（INV-7）', () => {
  it('取数失败空载荷（即便带低版本）⇒ 本地内容逐字节保留', () => {
    const s = makeStore()
    receive(s, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['b1'])], 10)
    const before = JSON.stringify(s.getState().messages.messageIdsByTopic[TOPIC])

    receive(s, [], 2, 'history-unavailable')
    receive(s, [msg('x', 'user', AssistantMessageStatus.SUCCESS, ['xb'])], 99, 'history-unavailable')

    expect(JSON.stringify(s.getState().messages.messageIdsByTopic[TOPIC])).toBe(before)
    expect(ent(s, 'm1')?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect(ent(s, 'x'), 'unavailable 载荷不得写入').toBeUndefined()
  })
})

describe('独立验证: I7 per-entity 低 seq 不得洗回旧 status（版本门放行时仍拦）', () => {
  it('topic 门放行（新 seq）但同 id 陈旧 status ⇒ 该实体不回退', () => {
    const s = makeStore()
    // 应用 m1 seq=10 终态 success
    receive(s, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['b10'], { seq: 10 })], 10)

    // 新快照整体 projectionSeq=20（>applied 放行 topic 门），但内含
    //   m1 仍是陈旧 seq=10 的 processing（脏/乱序），m2 为新 seq=20。
    // m1 seq == prev(10)：仅当逻辑变更才覆盖 → processing≠success 会覆盖？
    // 再叠加一档更低 seq=5 的 m1 以验证严格 per-entity 拒绝：
    receive(
      s,
      [
        msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, ['b5'], { seq: 5 }),
        msg('m2', 'assistant', AssistantMessageStatus.SUCCESS, ['b20'], { seq: 20 })
      ],
      20
    )

    expect(ent(s, 'm1')?.status, 'per-entity 低 seq 不得洗回 processing').toBe(
      AssistantMessageStatus.SUCCESS
    )
    expect(ent(s, 'm1')?.blocks).toEqual(['b10'])
    expect(ent(s, 'm2')?.status, '更高 seq 的新实体必须并入').toBe(AssistantMessageStatus.SUCCESS)
    expect(applied(s)).toBe(20)
  })
})

describe('独立验证: I2 重复/乱序收敛（INV-8 幂等 + 顺序无关）', () => {
  const snapshots: { seq: number; msgs: Message[] }[] = [
    { seq: 5, msgs: [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, ['b5'], { seq: 5 })] },
    {
      seq: 10,
      msgs: [
        msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['b10'], { seq: 5 }),
        msg('m2', 'assistant', AssistantMessageStatus.SUCCESS, ['b10_2'], { seq: 10 })
      ]
    },
    {
      seq: 15,
      msgs: [
        msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['b10'], { seq: 5 }),
        msg('m2', 'assistant', AssistantMessageStatus.SUCCESS, ['b10_2'], { seq: 10 }),
        msg('m3', 'assistant', AssistantMessageStatus.SUCCESS, ['b15'], { seq: 15 })
      ]
    }
  ]

  const projectState = (order: number[]) => {
    const s = makeStore()
    for (const i of order) receive(s, snapshots[i].msgs, snapshots[i].seq)
    return {
      ids: ids(s),
      m1: ent(s, 'm1')?.status,
      m2: ent(s, 'm2')?.status,
      m3: ent(s, 'm3')?.status,
      applied: applied(s)
    }
  }

  const expected = { ids: ['m1', 'm2', 'm3'], m1: 'success', m2: 'success', m3: 'success', applied: 15 }

  it('顺序 5→10→15', () => expect(projectState([0, 1, 2])).toEqual(expected))
  it('顺序 15→5→10（最高先到）', () => expect(projectState([2, 0, 1])).toEqual(expected))
  it('顺序 10→15→5（乱序）', () => expect(projectState([1, 2, 0])).toEqual(expected))
  it('顺序 5→15→10', () => expect(projectState([0, 2, 1])).toEqual(expected))

  it('重复投递同批次 ⇒ 幂等（最终状态不变、id 序引用稳定）', () => {
    const s = makeStore()
    receive(s, snapshots[1].msgs, 10)
    const refIds = ids(s)
    receive(s, snapshots[1].msgs, 10)
    receive(s, snapshots[1].msgs, 10)
    expect(ids(s), '重复同版本 ⇒ id 数组引用不变').toBe(refIds)
    expect(ent(s, 'm1')?.status).toBe('success')
  })
})

describe('独立验证: 红先证判据非恒真（反事实）', () => {
  it('无版本门等价逻辑（盲替换）下 I1 会 RED：证明本判据可失败', () => {
    // 反事实：模拟「无版本门」——直接以旧快照覆盖实体。
    const store = makeStore()
    receive(store, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['blk_new'])], 10)
    // 旧世界：无条件 upsert 旧快照
    const blindOverwrite = newMessagesReducer(
      {
        ...store.getState().messages,
        entities: { ...store.getState().messages.entities },
        messageIdsByTopic: { ...store.getState().messages.messageIdsByTopic },
        appliedSeqByTopic: {} as never
      } as never,
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, ['blk_old'])],
        source: 'history-snapshot'
        // 故意不带 projectionSeq ⇒ 版本门不阻断
      } as never)
    )
    // 无版本门 ⇒ 被洗回 processing（这就是 I1 守卫要防止的 RED 形态）
    expect(blindOverwrite.entities['m1']?.status).toBe(AssistantMessageStatus.PROCESSING)

    // 而真实门（带低版本）下保持 success（GREEN）
    const guarded = makeStore()
    receive(guarded, [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, ['blk_new'])], 10)
    receive(guarded, [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, ['blk_old'])], 3)
    expect(guarded.getState().messages.entities['m1']?.status).toBe(AssistantMessageStatus.SUCCESS)
  })
})
