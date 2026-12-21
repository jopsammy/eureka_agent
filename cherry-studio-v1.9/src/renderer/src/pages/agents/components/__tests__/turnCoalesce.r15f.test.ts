/**
 * F21 R15 Lane F（F 案链②）：`coalesceTurnFragments` 按**块 createdAt 归并**——红先证
 * （预修两跑制）。
 *
 * 变更档：.trae/documents/20261011_模块8_R15F_渲染层两链修复.md
 * 根因（m5 §二）：R13D 的 mergeRun 按片段到达序「追加拼接」——live 碎片块（时间上属
 * 回合中段）被拼到回合结论之后（探针样本：孤儿块 16:29:18-25 早于 round 尾块
 * 16:29:35/37 却渲染在其后）。
 * 修后语义：合并 run 内全块按「块 createdAt（含查询表）→ 缺失回退承载消息 createdAt
 * → 同键保片段内原序」稳定排序；无查询表时退化原拼接序（向后兼容）；
 * 「逻辑等值 ⇒ 输出引用复用」（下游 memo 链护栏）。
 *
 * 红先证：C5/C6 修前 FAIL（碎片块被追加到末尾）；C7/C8 为防过修/引用稳定性钉。
 */
import { describe, expect, it } from 'vitest'

import type { Message, MessageBlock } from '@renderer/types/newMessage'

import { coalesceTurnFragments } from '../turnCoalesce'

const mk = (id: string, role: Message['role'], blocks: string[], createdAt: string): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: 'agent-session:s1',
    createdAt,
    status: 'success',
    blocks
  }) as unknown as Message

const blk = (id: string, createdAt: string): MessageBlock =>
  ({ id, createdAt, type: 'main_text', status: 'success', content: id }) as unknown as MessageBlock

const lookupOf = (blocks: MessageBlock[]): Record<string, MessageBlock> =>
  Object.fromEntries(blocks.map((b) => [b.id, b]))

describe('F21 R15 块时间归并（红先证）', () => {
  it('C5【红侧】碎片块按 createdAt 归位：round[10:00:05,10:00:35] + 碎片[10:00:18,10:00:25] ⇒ 归并序 r1,o1,o2,r2（修前=追加拼接 r1,r2,o1,o2）', () => {
    const round = mk('round1', 'assistant', ['r1', 'r2'], '2026-10-11T10:00:00.000Z')
    const frag = mk('frag1', 'assistant', ['o1', 'o2'], '2026-10-11T10:02:00.000Z')
    const lookup = lookupOf([
      blk('r1', '2026-10-11T10:00:05.000Z'),
      blk('o1', '2026-10-11T10:00:18.000Z'),
      blk('o2', '2026-10-11T10:00:25.000Z'),
      blk('r2', '2026-10-11T10:00:35.000Z')
    ])
    const out = coalesceTurnFragments([mk('u1', 'user', ['ub1'], '2026-10-11T09:59:00.000Z'), round, frag], lookup)
    expect(out).toHaveLength(2)
    expect(out[1].blocks, '碎片块必须按块时间归并（不得挂到结论之后）').toEqual(['r1', 'o1', 'o2', 'r2'])
  })

  it('C6【红侧·同刻保序】同 createdAt 跨片段 ⇒ 保片段内原序（编号 → 片段序 → 片段内序）', () => {
    const a1 = mk('a1', 'assistant', ['x1', 'x2'], '2026-10-11T10:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['y1', 'y2'], '2026-10-11T10:00:02.000Z')
    const T = '2026-10-11T10:00:10.000Z'
    const lookup = lookupOf([blk('x1', T), blk('x2', T), blk('y1', T), blk('y2', T)])
    const out = coalesceTurnFragments([a1, a2], lookup)
    expect(out).toHaveLength(1)
    expect(out[0].blocks).toEqual(['x1', 'x2', 'y1', 'y2'])
  })

  it('C7【防过修】无查询表 ⇒ 退化原拼接序（承载消息时间序；R13D 既有断言恒等）', () => {
    const a1 = mk('a1', 'assistant', ['t1', 'k1'], '2026-10-11T10:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['k2', 't2'], '2026-10-11T10:00:02.000Z')
    const out = coalesceTurnFragments([a1, a2])
    expect(out[0].blocks).toEqual(['t1', 'k1', 'k2', 't2'])
  })

  it('C8【引用稳定性】块实体表换引用但逻辑组成不变 ⇒ 输出数组/合并体引用复用', () => {
    const a1 = mk('a1', 'assistant', ['r1'], '2026-10-11T10:00:01.000Z')
    const a2 = mk('a2', 'assistant', ['o1'], '2026-10-11T10:00:02.000Z')
    const mkLookup = () =>
      lookupOf([blk('r1', '2026-10-11T10:00:05.000Z'), blk('o1', '2026-10-11T10:00:18.000Z')])
    const input = [mk('u1', 'user', ['ub1'], '2026-10-11T09:59:00.000Z'), a1, a2]
    const out1 = coalesceTurnFragments(input, mkLookup())
    expect(out1[1].blocks).toEqual(['r1', 'o1'])
    const out2 = coalesceTurnFragments(input, mkLookup())
    expect(out2, '逻辑等值（同块序）⇒ 复用输出引用').toBe(out1)
    expect(out2[1]).toBe(out1[1])

    // 时间变化改变块序 ⇒ 必须重建（判据非恒真）
    const reordered = lookupOf([blk('r1', '2026-10-11T10:00:40.000Z'), blk('o1', '2026-10-11T10:00:18.000Z')])
    const out3 = coalesceTurnFragments(input, reordered)
    expect(out3[1].blocks).toEqual(['o1', 'r1'])
    expect(out3[1]).not.toBe(out1[1])
  })
})
