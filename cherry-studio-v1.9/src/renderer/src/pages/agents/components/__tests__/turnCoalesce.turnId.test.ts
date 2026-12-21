// P2 投影鲁棒化 · 回合身份红先证（2026-12-10）。
//
// 变更档：.trae/documents/20261210_模块0_P2投影鲁棒化实现.md
// 依据：INV-5（显式回合身份，禁止「相邻 assistant」启发式断回合）。
//
// ② 红先证：REPLACE 冲掉 user 分隔符后，上一回合与下一回合的 assistant 变「相邻」——
//  修前相邻启发式把它们折叠（跨回合合并）；修后按 turnId 分组不合并。
import { describe, expect, it } from 'vitest'

import type { Message } from '@renderer/types/newMessage'

import { coalesceTurnFragments } from '../turnCoalesce'

const mk = (
  id: string,
  role: Message['role'],
  blocks: string[],
  extra: Partial<Message> & { turnId?: string } = {}
): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: 'agent-session:s1',
    createdAt: `2026-12-10T00:00:${id.length.toString().padStart(2, '0')}.000Z`,
    status: 'success',
    blocks,
    ...extra
  }) as unknown as Message

describe('P2 INV-5 turnCoalesce 按 turnId 分组断回合', () => {
  it('② 跨 turnId 相邻 assistant（user 分隔符被冲掉）⇒ 不合并', () => {
    // 模拟 REPLACE 冲掉 user 分隔符后的 store 形态：上一回合 a1(T1) 与下一回合 a2(T2) 相邻
    const a1 = mk('a1', 'assistant', ['t1'], { turnId: 'uT1' })
    const a2 = mk('a2', 'assistant', ['t2'], { turnId: 'uT2' })
    const out = coalesceTurnFragments([a1, a2])

    // 修前 RED：相邻 assistant 启发式折叠为 1（跨回合合并）；修后 GREEN：按 turnId 分 2 组
    expect(out.map((m) => m.id), '跨 turnId 不得合并').toEqual(['a1', 'a2'])
  })

  it('同 turnId 碎片 ⇒ 合并为单条（保留块时间归并）', () => {
    const a1 = mk('a1', 'assistant', ['t1', 'k1'], { turnId: 'uT1' })
    const a2 = mk('a2', 'assistant', ['k2', 't2'], { turnId: 'uT1' })
    const out = coalesceTurnFragments([mk('u1', 'user', ['ub'], { turnId: 'uT1' }), a1, a2])

    expect(out).toHaveLength(2)
    expect(out[1].id).toBe('a1')
    expect(out[1].blocks).toEqual(['t1', 'k1', 'k2', 't2'])
  })

  it('无 turnId（旧桥/P1 未落地）⇒ 兼容回退「相邻 assistant」（不承重但保持向后兼容）', () => {
    const a1 = mk('a1', 'assistant', ['t1'])
    const a2 = mk('a2', 'assistant', ['t2'])
    const out = coalesceTurnFragments([a1, a2])
    expect(out, '无 turnId 时回退旧启发式').toHaveLength(1)
  })

  it('turnId 与 user 分隔并存 ⇒ 两回合各自完整', () => {
    const a1 = mk('a1', 'assistant', ['t1'], { turnId: 'u1' })
    const a2 = mk('a2', 'assistant', ['t2'], { turnId: 'u2' })
    const out = coalesceTurnFragments([
      mk('u1', 'user', ['ub1'], { turnId: 'u1' }),
      a1,
      mk('u2', 'user', ['ub2'], { turnId: 'u2' }),
      a2
    ])
    expect(out.map((m) => m.id)).toEqual(['u1', 'a1', 'u2', 'a2'])
  })
})
