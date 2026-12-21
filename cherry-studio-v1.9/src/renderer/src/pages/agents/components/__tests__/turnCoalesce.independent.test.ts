// 独立验证叶 · 回合合并 turnId 分组故障注入（2026-12-10）。
//
// 独立于实现者（P2）用例；依据 INV-5（显式回合身份，禁止「相邻 assistant」启发式断回合）。
// 被测纯函数：turnCoalesce.build（经 coalesceTurnFragments）。
//
// 故障注入 I5：两条跨 turnId 的 assistant（中间 user 分隔符被 REPLACE 冲掉）⇒ 仍不合并；
//              对照：同 turnId 碎片合并。
import { describe, expect, it } from 'vitest'

import type { Message } from '@renderer/types/newMessage'

import { coalesceTurnFragments } from '../turnCoalesce'

const mk = (
  id: string,
  role: Message['role'],
  blocks: string[],
  extra: Partial<Message> & { turnId?: string } = {},
  createdAt = `2026-12-10T00:00:${(id.length % 60).toString().padStart(2, '0')}.000Z`
): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: 'agent-session:indep',
    createdAt,
    status: 'success',
    blocks,
    ...extra
  }) as unknown as Message

describe('独立验证: I5 turnId 分组断回合（INV-5）', () => {
  it('跨 turnId 相邻 assistant（user 分隔符被冲掉）⇒ 不合并', () => {
    const a1 = mk('a1', 'assistant', ['t1'], { turnId: 'u1' }, '2026-12-10T00:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['t2'], { turnId: 'u2' }, '2026-12-10T00:00:02.000Z')
    const out = coalesceTurnFragments([a1, a2])

    expect(out.map((m) => m.id), '跨 turnId 不得折叠').toEqual(['a1', 'a2'])
    expect(out[0].blocks).toEqual(['t1'])
    expect(out[1].blocks).toEqual(['t2'])
  })

  it('同 turnId 碎片 ⇒ 合并为一条（块保序）', () => {
    const u1 = mk('u1', 'user', ['ub'], { turnId: 'u1' }, '2026-12-10T00:00:00.500Z')
    const a1 = mk('a1', 'assistant', ['t1', 'k1'], { turnId: 'u1' }, '2026-12-10T00:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['k2', 't2'], { turnId: 'u1' }, '2026-12-10T00:00:02.000Z')
    const out = coalesceTurnFragments([u1, a1, a2])

    expect(out).toHaveLength(2)
    expect(out[1].id).toBe('a1')
    expect(out[1].blocks).toEqual(['t1', 'k1', 'k2', 't2'])
  })

  it('三回合连续 assistant（user 全被冲掉，仅剩 turnId）⇒ 三组不合并', () => {
    const a1 = mk('a1', 'assistant', ['x1'], { turnId: 'u1' }, '2026-12-10T00:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['x2'], { turnId: 'u2' }, '2026-12-10T00:00:02.000Z')
    const a3 = mk('a3', 'assistant', ['x3'], { turnId: 'u3' }, '2026-12-10T00:00:03.000Z')
    const out = coalesceTurnFragments([a1, a2, a3])
    expect(out.map((m) => m.id)).toEqual(['a1', 'a2', 'a3'])
  })

  it('混合：显式 turnId 与无 turnId ⇒ 显式优先分组，不跨 turnId 合并', () => {
    const a1 = mk('a1', 'assistant', ['x1'], { turnId: 'u1' }, '2026-12-10T00:00:01.000Z')
    const legacy = mk('aL', 'assistant', ['xL'], {}, '2026-12-10T00:00:02.000Z')
    const a2 = mk('a2', 'assistant', ['x2'], { turnId: 'u2' }, '2026-12-10T00:00:03.000Z')
    const out = coalesceTurnFragments([a1, legacy, a2])
    // a1(T1) | legacy(无) | a2(T2) 各成一组（显式 turnId 不得与 legacy 合并）
    expect(out.map((m) => m.id)).toEqual(['a1', 'aL', 'a2'])
  })

  it('红先证对照：无 turnId 时回退「相邻 assistant」启发式（证明加固前 RED 形态存在）', () => {
    // 无 turnId 的两条相邻 assistant：旧启发式会折叠（这是被 INV-5 取代的 RED 行为）
    const a1 = mk('a1', 'assistant', ['t1'], {}, '2026-12-10T00:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['t2'], {}, '2026-12-10T00:00:02.000Z')
    const out = coalesceTurnFragments([a1, a2])
    expect(out, '无 turnId 兼容回退相邻合并').toHaveLength(1)
  })
})
