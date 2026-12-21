// SR3 单一权威单调归约器 · 红先证与不变量对抗（2026-12-10，INV-1..INV-8）。
//
// 变更档：.trae/documents/20261210_模块0_SR3单一归约器与去创可贴.md
// 基线：.trae/documents/20261210_模块0_投影鲁棒性基线.md
//
// 手法：反事实基线（盲 REPLACE / 覆盖式块写）先证 RED，再以单调归约器证 GREEN。
// 覆盖：慢/迟到旧快照、重复、乱序、断连重连、并发交错（块+消息双面）、落盘滞后、映射漂移
//（unavailable）、乐观尾/乐观 user 保留、回合身份（turnId ?? askId）。
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { coalesceTurnFragments } from '@renderer/pages/agents/components/turnCoalesce'
import { describe, expect, it } from 'vitest'

import {
  type ProjectionState,
  computeOptimisticTail,
  mergeOrderedIds,
  reduceBlocksMonotonic,
  reduceProjectionPatch,
  shouldApplyBlock,
  shouldUpsertMessage
} from '../projectionReducer'

const TOPIC = 'agent-session:ses_sr3'

type Extra = { seq?: number; turnId?: string; askId?: string }
const mkMsg = (id: string, role: Message['role'], status: Message['status'], extra: Extra = {}): Message =>
  ({
    id,
    role,
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: '2026-12-10T00:00:00.000Z',
    status,
    blocks: [],
    ...extra
  }) as unknown as Message

const mkBlock = (
  id: string,
  content: string,
  status: MessageBlockStatus,
  extra: { seq?: number; updatedAt?: string } = {}
): MessageBlock =>
  ({
    id,
    messageId: 'm1',
    type: MessageBlockType.MAIN_TEXT,
    content,
    status,
    ...extra
  }) as unknown as MessageBlock

const emptyState = (): ProjectionState => ({
  appliedSeq: undefined,
  messageIds: [],
  messagesById: {},
  blocksById: {}
})

describe('INV-2/INV-6 旧快照（更低 projectionSeq）迟到 ⇒ 丢弃', () => {
  it('新快照 seq=10 后，旧快照 seq=5 不得回退内容/status/水位', () => {
    const s0 = emptyState()
    const r1 = reduceProjectionPatch(s0, {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [mkBlock('b1', 'final text', MessageBlockStatus.SUCCESS)]
    })
    expect(r1.decision).toBe('applied')
    expect(r1.state.appliedSeq).toBe(10)

    const r2 = reduceProjectionPatch(r1.state, {
      source: 'snapshot',
      projectionSeq: 5,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 5 })],
      blocks: [mkBlock('b1', 'old', MessageBlockStatus.PROCESSING)]
    })
    expect(r2.decision, '低版本快照必须丢弃').toBe('dropped-stale')
    expect(r2.state).toBe(r1.state)
    expect(r2.state.messagesById.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect((r2.state.blocksById.b1 as { content?: string }).content).toBe('final text')
  })

  it('重复应用同版本同内容 ⇒ 幂等（返回同引用 state）', () => {
    const patch = {
      source: 'snapshot' as const,
      projectionSeq: 10,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })],
      blocks: [mkBlock('b1', 'x', MessageBlockStatus.SUCCESS)]
    }
    const r1 = reduceProjectionPatch(emptyState(), patch)
    const r2 = reduceProjectionPatch(r1.state, patch)
    expect(r2.decision).toBe('idempotent')
    expect(r2.state).toBe(r1.state)
  })
})

describe('INV-8 顺序无关：乱序/迟到/重复收敛到同一状态', () => {
  it('seq10 先到 vs seq5 先到，最终都收敛到 seq10 成功态', () => {
    const newPatch = {
      source: 'snapshot' as const,
      projectionSeq: 10,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }
    const oldPatch = {
      source: 'snapshot' as const,
      projectionSeq: 5,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 5 })]
    }
    const a = reduceProjectionPatch(reduceProjectionPatch(emptyState(), newPatch).state, oldPatch)
    const b = reduceProjectionPatch(reduceProjectionPatch(emptyState(), oldPatch).state, newPatch)
    expect(a.state.messagesById.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect(b.state.messagesById.m1?.status).toBe(AssistantMessageStatus.SUCCESS)
    expect(a.state.appliedSeq).toBe(10)
    expect(b.state.appliedSeq).toBe(10)
  })

  it('块面乱序：旧短文本不得截断新长文本', () => {
    const next = mkBlock('b1', 'hello world', MessageBlockStatus.SUCCESS)
    const stale = mkBlock('b1', 'hello', MessageBlockStatus.SUCCESS)
    const { changed } = reduceBlocksMonotonic({ b1: next }, [stale])
    expect(changed, '短旧文本不得覆盖长新文本').toHaveLength(0)
  })
})

describe('INV-1/INV-3/INV-8 块级单调归约（单源谓词）', () => {
  it('RED 反事实：盲 REPLACE 会用更短旧块截断新块（假基线必红）', () => {
    const live = mkBlock('b1', 'hello world', MessageBlockStatus.SUCCESS)
    const stale = mkBlock('b1', 'hello', MessageBlockStatus.SUCCESS)
    // 盲 REPLACE（旧实现）：
    const naive = { b1: stale }
    expect((naive.b1 as { content?: string }).content, '盲 REPLACE 会截断').toBe('hello')
    // GREEN：单归约器保留更长新块
    expect(shouldApplyBlock(live, stale)).toBe(false)
  })

  it('终态不得回退为在飞（INV-7 失败语义不回退）', () => {
    const terminal = mkBlock('b1', 'done', MessageBlockStatus.SUCCESS)
    const inflight = mkBlock('b1', 'done', MessageBlockStatus.STREAMING)
    expect(shouldApplyBlock(terminal, inflight)).toBe(false)
  })

  it('在飞→终态等长可落定（收敛）', () => {
    const inflight = mkBlock('b1', 'done', MessageBlockStatus.STREAMING)
    const terminal = mkBlock('b1', 'done', MessageBlockStatus.SUCCESS)
    expect(shouldApplyBlock(inflight, terminal)).toBe(true)
  })

  it('更长新文本覆盖（内容推进）', () => {
    const prev = mkBlock('b1', 'hi', MessageBlockStatus.SUCCESS)
    const next = mkBlock('b1', 'hi there', MessageBlockStatus.SUCCESS)
    expect(shouldApplyBlock(prev, next)).toBe(true)
  })

  it('未变块不返回（引用复用，零无谓写）', () => {
    const same = mkBlock('b1', 'stable', MessageBlockStatus.SUCCESS, { updatedAt: '2026-12-10T00:01:00.000Z' })
    const { changed } = reduceBlocksMonotonic({ b1: same }, [mkBlock('b1', 'stable', MessageBlockStatus.SUCCESS, { updatedAt: '2026-12-10T00:01:00.000Z' })])
    expect(changed).toHaveLength(0)
  })
})

describe('INV-3 绝不盲 REPLACE：乐观尾/乐观 user 保留', () => {
  it('回合进行中 ⇒ 快照未含的本回合尾段（user+assistant）保留', () => {
    const tail = computeOptimisticTail(
      ['uPrev', 'aPrev'],
      ['uPrev', 'aPrev', 'uNew', 'aNew'],
      (id) => (id.startsWith('u') ? 'user' : 'assistant'),
      true
    )
    expect(tail.preserve).toBe(true)
    expect(tail.preservedIds).toEqual(['uNew', 'aNew'])
    expect(tail.mergedIds).toEqual(['uPrev', 'aPrev', 'uNew', 'aNew'])
  })

  it('本地无核 seq 的乐观 user 永不因快照缺 id 丢失', () => {
    const res = mergeOrderedIds({
      incomingIds: ['a1'],
      prevIds: ['uLocal'],
      roleOf: (id) => (id === 'uLocal' ? 'user' : 'assistant'),
      seqOf: () => undefined
    })
    expect(res.ids).toContain('uLocal')
    expect(res.ids).toContain('a1')
  })

  it('id 序逐位相同 ⇒ 复用旧数组引用（引用稳定）', () => {
    const prevIds = ['a1', 'a2']
    const res = mergeOrderedIds({
      incomingIds: ['a1', 'a2'],
      prevIds,
      roleOf: () => 'assistant',
      seqOf: () => 1
    })
    expect(res.ids).toBe(prevIds)
  })
})

describe('INV-1 消息级单调 + INV-7 失败不清空', () => {
  it('消息级 seq 回退不覆盖（同 topic 水位的实体级补充）', () => {
    expect(shouldUpsertMessage(mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 }), mkMsg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 9 }))).toBe(false)
    expect(shouldUpsertMessage(mkMsg('m1', 'assistant', AssistantMessageStatus.PROCESSING, { seq: 9 }), mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 }))).toBe(true)
  })

  it('unavailable 快照永远不改本地（落盘滞后/映射漂移不清空）', () => {
    const seeded = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }).state
    const r = reduceProjectionPatch(seeded, { source: 'unavailable', messages: [] })
    expect(r.decision).toBe('unavailable')
    expect(r.state).toBe(seeded)
    expect(r.state.messageIds).toEqual(['m1'])
  })

  it('旧 confirmed-empty（低版本）不清空新内容；同/高版本可清空', () => {
    const s10 = reduceProjectionPatch(emptyState(), {
      source: 'snapshot',
      projectionSeq: 10,
      messages: [mkMsg('m1', 'assistant', AssistantMessageStatus.SUCCESS, { seq: 10 })]
    }).state
    const staleEmpty = reduceProjectionPatch(s10, { source: 'snapshot', projectionSeq: 5, messages: [], allowEmptyClear: true })
    expect(staleEmpty.decision).toBe('dropped-stale')
    expect(staleEmpty.state.messageIds).toEqual(['m1'])
    const okEmpty = reduceProjectionPatch(s10, { source: 'snapshot', projectionSeq: 10, messages: [], allowEmptyClear: true })
    expect(okEmpty.state.messageIds).toEqual([])
  })
})

describe('INV-5 回合身份：turnId ?? askId 断回合（相邻不再唯一判据）', () => {
  const mkCoalesce = (id: string, extra: Extra): Message =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: TOPIC,
      createdAt: `2026-12-10T00:00:00.${id.length}Z`,
      status: 'success',
      blocks: [id],
      ...extra
    }) as unknown as Message

  it('跨 askId（无 turnId）相邻 assistant ⇒ 不折叠（live 回合身份）', () => {
    const a1 = mkCoalesce('a1', { askId: 'u1' })
    const a2 = mkCoalesce('a2', { askId: 'u2' })
    expect(coalesceTurnFragments([a1, a2]).map((m) => m.id)).toEqual(['a1', 'a2'])
  })

  it('同 askId 碎片 ⇒ 合并（同一 live 回合）', () => {
    const a1 = mkCoalesce('a1', { askId: 'uX' })
    const a2 = mkCoalesce('a2', { askId: 'uX' })
    expect(coalesceTurnFragments([a1, a2])).toHaveLength(1)
  })

  it('跨 turnId 优先（历史回合）⇒ 不折叠', () => {
    const a1 = mkCoalesce('a1', { turnId: 't1', askId: 'u1' })
    const a2 = mkCoalesce('a2', { turnId: 't2', askId: 'u2' })
    expect(coalesceTurnFragments([a1, a2]).map((m) => m.id)).toEqual(['a1', 'a2'])
  })
})
