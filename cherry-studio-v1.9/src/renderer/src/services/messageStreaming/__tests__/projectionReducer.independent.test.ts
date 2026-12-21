// 独立验证叶 · SR3 单一权威单调归约器（INV-1..INV-8）对抗/故障注入测试。
//
// 立场：与实现者隔离。用例、夹具、断言全部独立设计，不复用实现者 sr3 测试的断言。
// 被测真身直接 import（不 mock 归约逻辑）：
//   - ../projectionReducer（单一归约器 + 共享谓词）
//   - ../liveTurnStallMerge（planStallMerge 单一谓词第二源）
//   - @renderer/store/newMessage（messagesReceived 真消费路径）
//   - @renderer/pages/agents/components/turnCoalesce（turnId ?? askId 断回合）
//
// 每条故障注入都断言：迟到/重复/乱序/交错事件序列**收敛到与「按 seq 顺序一次到达」相同状态**。
// 红先证：用「盲 REPLACE / 覆盖式写」反事实参考实现证明同一收敛断言必红（判据非恒真）。
//
// 纯逻辑：jsdom renderer project 可跑，无 DOM 挂载、无浏览器。
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { coalesceTurnFragments } from '@renderer/pages/agents/components/turnCoalesce'
import messagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { describe, expect, it } from 'vitest'

import { planStallMerge } from '../liveTurnStallMerge'
import {
  type ProjectionPatch,
  type ProjectionState,
  computeOptimisticTail,
  mergeOrderedIds,
  reduceBlocksMonotonic,
  reduceProjectionPatch,
  shouldApplyBlock,
  shouldUpsertMessage
} from '../projectionReducer'

const TOPIC = 'agent-session:ses_independent'
const CREATED = '2026-12-10T00:00:00.000Z'

type MsgExtra = { seq?: number; turnId?: string; askId?: string; blocks?: string[] }

const msg = (id: string, role: Message['role'], status: Message['status'], extra: MsgExtra = {}): Message =>
  ({
    id,
    role,
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: CREATED,
    status,
    blocks: extra.blocks ?? [],
    ...(extra.seq !== undefined ? { seq: extra.seq } : {}),
    ...(extra.turnId !== undefined ? { turnId: extra.turnId } : {}),
    ...(extra.askId !== undefined ? { askId: extra.askId } : {})
  }) as unknown as Message

type BlkExtra = { seq?: number; updatedAt?: string; messageId?: string }

const blk = (
  id: string,
  content: string,
  status: MessageBlockStatus,
  extra: BlkExtra = {}
): MessageBlock =>
  ({
    id,
    messageId: extra.messageId ?? 'm1',
    type: MessageBlockType.MAIN_TEXT,
    content,
    status,
    createdAt: CREATED,
    ...(extra.seq !== undefined ? { seq: extra.seq } : {}),
    ...(extra.updatedAt !== undefined ? { updatedAt: extra.updatedAt } : {})
  }) as unknown as MessageBlock

const emptyState = (): ProjectionState => ({
  appliedSeq: undefined,
  messageIds: [],
  messagesById: {},
  blocksById: {}
})

/** 按给定顺序应用一组补丁。 */
const applyInOrder = (patches: ProjectionPatch[]): ProjectionState => {
  let state = emptyState()
  for (const p of patches) state = reduceProjectionPatch(state, p).state
  return state
}

/** 规范态 = 补丁按 projectionSeq 升序「一次到达」。 */
const canonicalState = (patches: ProjectionPatch[]): ProjectionState =>
  applyInOrder([...patches].sort((a, b) => (a.projectionSeq ?? 0) - (b.projectionSeq ?? 0)))

/** 可见投影（只取渲染相关：序 + 状态 + 块内容），用于跨到达序收敛比较。 */
const visible = (s: ProjectionState) => ({
  appliedSeq: s.appliedSeq,
  ids: [...s.messageIds],
  statuses: Object.fromEntries(s.messageIds.map((id) => [id, s.messagesById[id]?.status])),
  blocks: Object.fromEntries(
    Object.entries(s.blocksById)
      .filter(([, b]) => Boolean(b))
      .map(([id, b]) => [id, { content: (b as { content?: string }).content, status: (b as MessageBlock).status }])
  )
})

/**
 * 反事实参考实现：盲 REPLACE / 覆盖式写——
 * 无版本门、无单调、无差集；消息 id 表被 incoming 整体替换，块被逐条覆盖。
 * 用途 = 证明「收敛断言」不是恒真（在同一输入上该实现必偏）。
 */
const blindApply = (patches: ProjectionPatch[]): ProjectionState => {
  let s = emptyState()
  for (const p of patches) {
    if (p.source === 'unavailable') continue
    const messagesById = { ...s.messagesById }
    for (const m of p.messages) messagesById[m.id] = m
    const blocksById = { ...s.blocksById }
    for (const b of p.blocks ?? []) blocksById[b.id] = b
    const messageIds = p.messages.length > 0 ? p.messages.map((m) => m.id) : s.messageIds
    s = {
      appliedSeq: p.projectionSeq ?? s.appliedSeq,
      messageIds,
      messagesById,
      blocksById
    }
  }
  return s
}

// ============================================================================
describe('INV-1 权威源 = 单调 seq，投影只前进不后退', () => {
  it('水位前移后，携带更低 seq 的补丁被整体丢弃（不回退内容/水位）', () => {
    const head = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 30,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 30 })],
      blocks: [blk('b1', 'authoritative', MessageBlockStatus.SUCCESS)]
    })
    expect(head.decision).toBe('applied')
    expect(head.state.appliedSeq).toBe(30)

    const late = reduceProjectionPatch(head.state, {
      source: 'snapshot',
      projectionSeq: 20,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 20 })],
      blocks: [blk('b1', 'stale', MessageBlockStatus.PROCESSING)]
    })
    expect(late.decision).toBe('dropped-stale')
    expect(late.state).toBe(head.state)
    expect(late.state.messagesById.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect((late.state.blocksById.b1 as { content?: string }).content).toBe('authoritative')
  })

  it('消息实体级：seq 回退不覆盖，seq 前进才覆盖', () => {
    const hi = msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 30 })
    const lo = msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 20 })
    expect(shouldUpsertMessage(hi, lo)).toBe(false)
    expect(shouldUpsertMessage(lo, hi)).toBe(true)
  })
})

// ============================================================================
describe('INV-2 快照带版本：< 丢弃 / == 差集 / > 应用前移', () => {
  it('低版本丢弃、同版本差集（复用未变引用）、高版本应用前移', () => {
    const base = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [
        msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 }),
        msg('m2', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })
      ],
      blocks: [blk('b1', 'x', MessageBlockStatus.SUCCESS)]
    })
    expect(base.state.appliedSeq).toBe(10)

    // ==：同版本，m1 换新对象但逻辑等值 ⇒ 不 upsert（复用旧引用）；m3 新增。
    const sameVer = reduceProjectionPatch(base.state, {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [
        msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 }),
        msg('m3', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })
      ]
    })
    expect(sameVer.state.appliedSeq).toBe(10)
    expect(sameVer.state.messagesById.m1).toBe(base.state.messagesById.m1)
    expect(sameVer.state.messagesById.m3).toBeDefined()

    // >：前移水位。
    const newer = reduceProjectionPatch(sameVer.state, {
      source: 'snapshot',
      projectionSeq: 20,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 20 })]
    })
    expect(newer.state.appliedSeq).toBe(20)
  })

  it('旧真空（低版本 confirmed-empty）不清空新内容', () => {
    const base = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }).state
    const staleEmpty = reduceProjectionPatch(base, {
      source: 'snapshot',
      projectionSeq: 5,
      messages: [],
      allowEmptyClear: true
    })
    expect(staleEmpty.decision).toBe('dropped-stale')
    expect(staleEmpty.state.messageIds).toEqual(['m1'])
  })
})

// ============================================================================
describe('INV-3 绝不盲 REPLACE：失败不清、块不删、乐观 user 不丢', () => {
  it('unavailable 永不清空本地（reducer 级）+ 状态引用不变', () => {
    const seeded = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [blk('b1', 'kept', MessageBlockStatus.SUCCESS)]
    }).state
    const r = reduceProjectionPatch(seeded, { source: 'unavailable', messages: [] })
    expect(r.decision).toBe('unavailable')
    expect(r.state).toBe(seeded)
    expect(r.state.messageIds).toEqual(['m1'])
    expect((r.state.blocksById.b1 as { content?: string }).content).toBe('kept')
  })

  it('块归约集合并：incoming 只带 b1 ⇒ 未出现的 b2 不被删除', () => {
    const seeded = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [blk('b1', 'one', MessageBlockStatus.SUCCESS), blk('b2', 'two', MessageBlockStatus.SUCCESS)]
    }).state
    const prevB2 = seeded.blocksById.b2
    const r = reduceProjectionPatch(seeded, {
      source: 'live',
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [blk('b1', 'one extended', MessageBlockStatus.SUCCESS)]
    })
    expect(r.state.blocksById.b2).toBe(prevB2)
    expect((r.state.blocksById.b1 as { content?: string }).content).toBe('one extended')
  })

  it('快照缺 id 时本地乐观 user（无 seq）不被丢', () => {
    const res = mergeOrderedIds({
      incomingIds: ['a1'],
      prevIds: ['uLocal', 'a1'],
      roleOf: (id) => (id === 'uLocal' ? 'user' : 'assistant'),
      seqOf: () => undefined
    })
    expect(res.ids).toContain('uLocal')
    expect(res.ids).toContain('a1')
  })

  it('回合进行中 ⇒ 快照外的乐观尾段（user + assistant）保留', () => {
    const tail = computeOptimisticTail(
      ['uOld', 'aOld'],
      ['uOld', 'aOld', 'uNew', 'aNew'],
      (id) => (id.startsWith('u') ? 'user' : 'assistant'),
      true
    )
    expect(tail.preserve).toBe(true)
    expect(tail.preservedIds).toEqual(['uNew', 'aNew'])
    expect(tail.mergedIds).toEqual(['uOld', 'aOld', 'uNew', 'aNew'])
  })
})

// ============================================================================
describe('INV-4 稳定身份可去重（message_id / part_id）', () => {
  it('整段重复回放不产生重复 id', () => {
    const patch: ProjectionPatch = {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [blk('b1', 'x', MessageBlockStatus.SUCCESS)]
    }
    const once = reduceProjectionPatch(emptyState(), patch).state
    const twice = reduceProjectionPatch(once, patch).state
    expect(twice.messageIds).toEqual(['m1'])
    expect(twice.messageIds.filter((id) => id === 'm1')).toHaveLength(1)
  })

  it('同块重复到达：第二次无需变更（按 part id 去重）', () => {
    const b = blk('b1', 'stable', MessageBlockStatus.SUCCESS)
    const first = reduceBlocksMonotonic({}, [b])
    expect(first.changed).toHaveLength(1)
    const second = reduceBlocksMonotonic({ b1: b }, [blk('b1', 'stable', MessageBlockStatus.SUCCESS)])
    expect(second.changed).toHaveLength(0)
  })
})

// ============================================================================
describe('INV-5 显式回合身份（turnId 主 / askId 次）断回合，相邻非唯一判据', () => {
  const frag = (id: string, extra: { turnId?: string; askId?: string }): Message =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: TOPIC,
      createdAt: CREATED,
      status: 'success',
      blocks: [`${id}_blk`],
      ...extra
    }) as unknown as Message

  it('同 turnId 的相邻 assistant 碎片 ⇒ 合并为一条', () => {
    const out = coalesceTurnFragments([frag('f1', { turnId: 't-same' }), frag('f2', { turnId: 't-same' })])
    expect(out).toHaveLength(1)
  })

  it('不同 turnId 的相邻 assistant（无 user 分隔）⇒ 不折叠', () => {
    const out = coalesceTurnFragments([frag('f1', { turnId: 't1' }), frag('f2', { turnId: 't2' })])
    expect(out.map((m) => m.id)).toEqual(['f1', 'f2'])
  })

  it('无 turnId 时 askId 次级断回合：不同 askId 不折叠', () => {
    const out = coalesceTurnFragments([frag('f1', { askId: 'u1' }), frag('f2', { askId: 'u2' })])
    expect(out.map((m) => m.id)).toEqual(['f1', 'f2'])
  })

  it('无 turnId 时 askId 次级断回合：同 askId 合并', () => {
    const out = coalesceTurnFragments([frag('f1', { askId: 'uX' }), frag('f2', { askId: 'uX' })])
    expect(out).toHaveLength(1)
  })

  it('turnId 优先于 askId：同 askId 但不同 turnId ⇒ 不折叠', () => {
    const out = coalesceTurnFragments([
      frag('f1', { turnId: 't1', askId: 'uX' }),
      frag('f2', { turnId: 't2', askId: 'uX' })
    ])
    expect(out.map((m) => m.id)).toEqual(['f1', 'f2'])
  })
})

// ============================================================================
describe('INV-6 单一仲裁 + 共享 seq：块+消息双面并发交错收敛', () => {
  const pStreaming: ProjectionPatch = {
    source: 'snapshot',
    projectionSeq: 10,
    messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
    blocks: [blk('b1', 'hel', MessageBlockStatus.STREAMING)]
  }
  const pFinal: ProjectionPatch = {
    source: 'snapshot',
    projectionSeq: 10,
    messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
    blocks: [blk('b1', 'hello', MessageBlockStatus.SUCCESS)]
  }

  it('两种到达序（streaming→final / final→streaming）收敛到同一终态', () => {
    const forward = applyInOrder([pStreaming, pFinal])
    const reverse = applyInOrder([pFinal, pStreaming])
    const canon = canonicalState([pStreaming, pFinal])
    expect(visible(forward)).toEqual(visible(canon))
    expect(visible(reverse)).toEqual(visible(canon))
    expect((forward.blocksById.b1 as { content?: string }).content).toBe('hello')
    expect((forward.blocksById.b1 as MessageBlock).status).toBe(MessageBlockStatus.SUCCESS)
  })

  it('版本驱动幂等：同补丁重复应用 ⇒ idempotent 且同引用', () => {
    const s1 = reduceProjectionPatch(emptyState(), pFinal)
    const s2 = reduceProjectionPatch(s1.state, pFinal)
    expect(s2.decision).toBe('idempotent')
    expect(s2.state).toBe(s1.state)
  })

  it('低速第二源（stall add-only）经共享谓词：在飞块不被覆盖、缺失后继块追加', () => {
    const liveMessage = { ...msg('aLive', 'assistant', AssistantMessageStatus.PROCESSING), blocks: ['b1'] } as unknown as Message
    const liveBlocks = [blk('b1', 'partial', MessageBlockStatus.STREAMING, { messageId: 'aLive' })]
    const snapshotMessages = [
      { ...msg('aSnap', 'assistant', AssistantMessageStatus.SUCCESS), blocks: ['b1', 'b2'] } as unknown as Message
    ]
    const snapshotBlocks = [
      blk('b1', 'partial plus more text', MessageBlockStatus.SUCCESS, { messageId: 'aSnap' }),
      blk('b2', 'second block', MessageBlockStatus.SUCCESS, { messageId: 'aSnap' })
    ]
    const plan = planStallMerge(snapshotMessages, snapshotBlocks, liveMessage, liveBlocks)
    expect(plan.targetMessageId).toBe('aSnap')
    // b1 在飞 ⇒ 绝不 update；b2 缺失 ⇒ append（add-only）。
    expect(plan.actions.some((a) => a.kind === 'update' && a.blockId === 'b1')).toBe(false)
    expect(plan.actions).toContainEqual(expect.objectContaining({ kind: 'append', blockId: 'b2', position: 1 }))
    expect(plan.appended).toBe(1)
  })

  it('stall 终态块被更长快照内容 update（绝不删块）', () => {
    const liveMessage = { ...msg('a2', 'assistant', AssistantMessageStatus.SUCCESS), blocks: ['b1'] } as unknown as Message
    const liveBlocks = [blk('b1', 'short', MessageBlockStatus.SUCCESS, { messageId: 'a2' })]
    const snapshotMessages = [{ ...msg('a2s', 'assistant', AssistantMessageStatus.SUCCESS), blocks: ['b1'] } as unknown as Message]
    const snapshotBlocks = [blk('b1', 'a much longer final answer', MessageBlockStatus.SUCCESS, { messageId: 'a2s' })]
    const plan = planStallMerge(snapshotMessages, snapshotBlocks, liveMessage, liveBlocks)
    expect(plan.actions).toHaveLength(1)
    expect(plan.actions[0].kind).toBe('update')
    expect(plan.actions[0].changes?.content).toBe('a much longer final answer')
    expect(plan.updated).toBe(1)
  })
})

// ============================================================================
describe('INV-7 失败三值分离：unavailable / confirmed-empty / ok 不压扁', () => {
  it('unavailable 只标记不修改（决策值独立可辨）', () => {
    const seeded = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }).state
    const un = reduceProjectionPatch(seeded, { source: 'unavailable', messages: [] })
    expect(un.decision).toBe('unavailable')
    expect(un.state).toBe(seeded)
  })

  it('带版本且允许清空的 confirmed-empty 才清；旧版本不清', () => {
    const seeded = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }).state
    const validEmpty = reduceProjectionPatch(seeded, {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [],
      allowEmptyClear: true
    })
    expect(validEmpty.state.messageIds).toEqual([])
    // 旧真空（低版本）已在 INV-2 覆盖：这里再验等效 gate。
    const staleEmpty = reduceProjectionPatch(seeded, {
      source: 'snapshot',
      projectionSeq: 9,
      messages: [],
      allowEmptyClear: true
    })
    expect(staleEmpty.decision).toBe('dropped-stale')
  })

  it('CAVEAT 记录：无版本的 allowEmptyClear 空补丁仍会清空（legacy 退化路径）', () => {
    const seeded = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }).state
    const legacyEmpty = reduceProjectionPatch(seeded, {
      source: 'snapshot',
      messages: [],
      allowEmptyClear: true
    })
    // 这是「无版本信息时无法区分旧真空/新真空」的退化行为（非本测试断言目标，仅记录）。
    expect(legacyEmpty.state.messageIds).toEqual([])
  })
})

// ============================================================================
describe('INV-7 落盘滞后 / 断连重连不清空本地（store 真消费路径）', () => {
  const init = () => messagesReducer(undefined, { type: '@@init' } as never)
  const seed10 = () =>
    messagesReducer(
      init(),
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
        source: 'history-snapshot',
        projectionSeq: 10
      })
    )

  it('history-unavailable（映射缺/落盘滞后）不清空既有消息/水位', () => {
    const seeded = seed10()
    expect(seeded.messageIdsByTopic[TOPIC]).toEqual(['m1'])
    expect(seeded.appliedSeqByTopic[TOPIC]).toBe(10)
    const unavailable = messagesReducer(
      seeded,
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [], source: 'history-unavailable' })
    )
    expect(unavailable.messageIdsByTopic[TOPIC]).toEqual(['m1'])
    expect(unavailable.entities.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect(unavailable.appliedSeqByTopic[TOPIC]).toBe(10)
  })

  it('旧快照 seq=5 迟到 ⇒ 丢弃；旧真空 seq=5 ⇒ 不清空', () => {
    const seeded = seed10()
    const stale = messagesReducer(
      seeded,
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 5 })],
        source: 'history-snapshot',
        projectionSeq: 5
      })
    )
    expect(stale.messageIdsByTopic[TOPIC]).toEqual(['m1'])
    expect(stale.entities.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect(stale.appliedSeqByTopic[TOPIC]).toBe(10)

    const staleEmpty = messagesReducer(
      seeded,
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [],
        source: 'history-confirmed-empty',
        projectionSeq: 5
      })
    )
    expect(staleEmpty.messageIdsByTopic[TOPIC]).toEqual(['m1'])
  })

  it('有效同版本 confirmed-empty 才清空', () => {
    const seeded = seed10()
    const cleared = messagesReducer(
      seeded,
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [],
        source: 'history-confirmed-empty',
        projectionSeq: 10
      })
    )
    expect(cleared.messageIdsByTopic[TOPIC]).toEqual([])
  })
})

// ============================================================================
describe('INV-8 顺序无关 + 幂等（收敛性主判据）', () => {
  const p1: ProjectionPatch = {
    source: 'snapshot',
    projectionSeq: 5,
    messages: [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 5 })],
    blocks: [blk('b1', 'a', MessageBlockStatus.STREAMING)]
  }
  const p2: ProjectionPatch = {
    source: 'snapshot',
    projectionSeq: 10,
    messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
    blocks: [blk('b1', 'ab', MessageBlockStatus.SUCCESS)]
  }
  const p3: ProjectionPatch = {
    source: 'snapshot',
    projectionSeq: 15,
    messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 15 })],
    blocks: [blk('b1', 'abc', MessageBlockStatus.SUCCESS)]
  }
  const canon = canonicalState([p1, p2, p3])

  it('所有乱序排列收敛到「按 seq 一次到达」同一状态', () => {
    const perms: ProjectionPatch[][] = [
      [p1, p3, p2],
      [p2, p3, p1],
      [p3, p1, p2],
      [p3, p2, p1],
      [p2, p1, p3]
    ]
    for (const order of perms) {
      expect(visible(applyInOrder(order)), `order=${order.map((p) => p.projectionSeq).join(',')}`).toEqual(visible(canon))
    }
    expect((canon.blocksById.b1 as { content?: string }).content).toBe('abc')
    expect(canon.appliedSeq).toBe(15)
  })

  it('断连后重连：重复回放整段 ⇒ 收敛一致 + 同轮内引用幂等', () => {
    // 跨轮（两次独立回放）收敛一致。
    const afterFirst = applyInOrder([p1, p2, p3])
    const afterReplay = applyInOrder([p1, p2, p3, p1, p2, p3])
    expect(visible(afterReplay)).toEqual(visible(afterFirst))
    // 同轮内：首轮到 p3 后的 state 引用，在继续回放 p1..p3 后保持不变（幂等同引用）。
    let s = emptyState()
    for (const p of [p1, p2, p3]) s = reduceProjectionPatch(s, p).state
    const beforeReplay = s
    for (const p of [p1, p2, p3]) s = reduceProjectionPatch(s, p).state
    expect(s).toBe(beforeReplay)
  })

  it('同输入重复应用结果引用不变（幂等）', () => {
    const once = reduceProjectionPatch(emptyState(), p2).state
    const twice = reduceProjectionPatch(once, p2).state
    expect(twice).toBe(once)
  })
})

// ============================================================================
describe('红先证（反事实）：同一收敛断言在「盲 REPLACE」实现上必红', () => {
  it('盲覆盖实现最终停在旧内容；真实单调归约器收敛到权威内容', () => {
    // 到达序：新（seq10 成功）先到，旧（seq5 处理中）迟到——关键故障注入。
    const fresh: ProjectionPatch = {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [blk('b1', 'final answer', MessageBlockStatus.SUCCESS)]
    }
    const stale: ProjectionPatch = {
      source: 'snapshot',
      projectionSeq: 5,
      messages: [msg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 5 })],
      blocks: [blk('b1', 'old', MessageBlockStatus.PROCESSING)]
    }
    const patches = [fresh, stale]

    const assertConverged = (state: ProjectionState) => {
      expect(state.messagesById.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
      expect((state.blocksById.b1 as { content?: string }).content).toBe('final answer')
      expect(state.appliedSeq).toBe(10)
    }

    // RED：盲覆盖实现把旧内容盖在上面 ⇒ 断言必须失败（证明判据非恒真）。
    const blind = blindApply(patches)
    expect(blind.messagesById.m1?.status).toBe(AssistantMessageStatus.PROCESSING)
    expect(() => assertConverged(blind)).toThrow()

    // GREEN：真实单调归约器丢弃旧快照 ⇒ 收敛。
    const real = applyInOrder(patches)
    expect(() => assertConverged(real)).not.toThrow()
  })
})
