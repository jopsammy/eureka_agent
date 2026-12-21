/**
 * 渲染侧子会话并列与聚合 —— 先红后绿用例（f14 SB4 / E56）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
 * 依据：plans/01 §5.1（并列语义 DelegationBatch）/§5.2（消灭单指针族）/§5.4（聚合层）；spec §五 IV1。
 *
 * 红主断言（修前红）：
 *  - R0：`subagentBatch` 模块不存在（结构性导入红）；
 *  - R1：现状委派数据源只按 ref 单指针承载 ⇒ 同 ref 多路并列无法分组（§5.2 单指针族）。
 *
 * 窗口常量：纯函数单测，无时间窗。
 */
import { describe, expect, it } from 'vitest'

import {
  aggregateDelegationBatches,
  batchKeyOf,
  collapseDelegationSections,
  DEFAULT_DELEGATION_WINDOW_LIMIT,
  groupDelegationsIntoBatches,
  sectionDelegations,
  type DelegationBlockLike
} from '../subagentBatch'

const block = (over: Partial<DelegationBlockLike>): DelegationBlockLike => ({
  id: 'blk-' + Math.random().toString(36).slice(2),
  childSessionId: null,
  parentSessionId: null,
  ref: '',
  status: 'writing',
  role: 'worker',
  ...over
})

describe('groupDelegationsIntoBatches（§5.1 并列语义 / §5.2 主键=childSessionId）', () => {
  it('同父 3 路并列 → 单批有序 children（按 childSessionId 主键）', () => {
    const batches = groupDelegationsIntoBatches([
      block({ childSessionId: 'c1', parentSessionId: 'p1', ref: 'S2:步1' }),
      block({ childSessionId: 'c2', parentSessionId: 'p1', ref: 'S2:步2' }),
      block({ childSessionId: 'c3', parentSessionId: 'p1', ref: 'S2:步3' })
    ])
    expect(batches).toHaveLength(1)
    expect(batches[0].parentId).toBe('p1')
    expect(batches[0].children).toEqual(['c1', 'c2', 'c3'])
  })

  it('同 ref 不同 childSessionId → 两路各自成项（ref 非主键；不静默丢块）', () => {
    const batches = groupDelegationsIntoBatches([
      block({ childSessionId: 'c1', parentSessionId: 'p1', ref: 'S2:步1' }),
      block({ childSessionId: 'c2', parentSessionId: 'p1', ref: 'S2:步1' })
    ])
    expect(batches[0].children).toEqual(['c1', 'c2'])
    expect(batchKeyOf({ childSessionId: 'c2', ref: 'S2:步1' })).toBe('c2')
  })

  it('不同父 → 多批', () => {
    const batches = groupDelegationsIntoBatches([
      block({ childSessionId: 'c1', parentSessionId: 'p1' }),
      block({ childSessionId: 'c2', parentSessionId: 'p2' })
    ])
    expect(batches.map((b) => b.parentId).sort()).toEqual(['p1', 'p2'])
  })

  it('未归属（无 childSessionId/parentSessionId）→ 独立未归属批次（显式，不静默）', () => {
    const batches = groupDelegationsIntoBatches([block({ childSessionId: null, parentSessionId: null, ref: 'r9' })])
    expect(batches).toHaveLength(1)
    expect(batches[0].parentId).toBeNull()
    expect(batches[0].children).toEqual(['ref:r9'])
  })

  it('重复 childSessionId → 去重（幂等键 = childSessionId 唯一）', () => {
    const batches = groupDelegationsIntoBatches([
      block({ childSessionId: 'c1', parentSessionId: 'p1' }),
      block({ childSessionId: 'c1', parentSessionId: 'p1' })
    ])
    expect(batches[0].children).toEqual(['c1'])
  })

  it('N=8 并列 → children 有序 8 条（E56 N 路）', () => {
    const blocks = Array.from({ length: 8 }, (_, i) =>
      block({ childSessionId: `c${i + 1}`, parentSessionId: 'p1', ref: 'S2:步' + (i + 1) })
    )
    const batches = groupDelegationsIntoBatches(blocks)
    expect(batches).toHaveLength(1)
    expect(batches[0].children).toEqual(['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8'])
  })
})

describe('aggregateDelegationBatches（§5.4 聚合层 totalCount/activeCount/omittedCount）', () => {
  it('activeCount 按运行态 + omittedCount 显式（窗口截断）', () => {
    const blocks = Array.from({ length: 6 }, (_, i) =>
      block({ childSessionId: `c${i + 1}`, parentSessionId: 'p1', status: i < 2 ? 'writing' : 'done', role: 'worker' })
    )
    const agg = aggregateDelegationBatches(blocks, { windowLimit: 4 })
    expect(agg.totalCount).toBe(6)
    expect(agg.activeCount).toBe(2)
    expect(agg.omittedCount).toBe(2)
    expect(agg.byRole.worker.total).toBe(6)
  })
})

describe('IV1 同一性（N 路各自 id 集合稳定）', () => {
  it('同一批两次快照：children 有序集合逐位一致（指纹稳定）', () => {
    const blocks = Array.from({ length: 8 }, (_, i) =>
      block({ childSessionId: `c${i + 1}`, parentSessionId: 'p1', ref: 'S2:步' + (i + 1), status: 'writing' })
    )
    const snapA = groupDelegationsIntoBatches(blocks)
    const snapB = groupDelegationsIntoBatches(blocks)
    expect(snapB).toEqual(snapA)
    // 逐位指纹一致（集合等价 + 块序稳定）
    expect(snapA[0].children.join('|')).toBe(snapB[0].children.join('|'))
    // 每路 id 唯一且稳定
    expect(new Set(snapA[0].children).size).toBe(8)
  })
})

describe('sectionDelegations（§5.2 组内按 role 分节）', () => {
  it('按 role 分节且保持首次出现序', () => {
    const sections = sectionDelegations([
      block({ childSessionId: 'c1', role: 'governor' }),
      block({ childSessionId: 'c2', role: 'worker' }),
      block({ childSessionId: 'c3', role: 'governor' })
    ])
    expect(sections.map((s) => s.key)).toEqual(['governor', 'worker'])
    expect(sections[0].blocks.map((b) => b.childSessionId)).toEqual(['c1', 'c3'])
  })
})

// F18 E4（2026-10-05 人类裁决：默认归类轴 = role 单轴、windowLimit 默认 = 6，均可配）。
// 窗口常量：纯函数单测，无时间窗；阈值 6/3 为裁决定格值与对照值，非时序标定常量。
describe('collapseDelegationSections（F18 E4：按类型归类收纳 · omitted 显式可取回 · 阈值/轴可配）', () => {
  it('默认阈值 = 6（人类 2026-10-05 裁决定格）', () => {
    expect(DEFAULT_DELEGATION_WINDOW_LIMIT).toBe(6)
  })

  it('总数 = 6（≤ 默认阈值）→ 不折叠：全部可见、omitted=0', () => {
    const blocks = Array.from({ length: 6 }, (_, i) => block({ childSessionId: `c${i + 1}`, role: 'worker' }))
    const sections = collapseDelegationSections(blocks)
    expect(sections).toHaveLength(1)
    expect(sections[0].key).toBe('worker')
    expect(sections[0].totalCount).toBe(6)
    expect(sections[0].visibleBlocks.map((b) => b.childSessionId)).toEqual(['c1', 'c2', 'c3', 'c4', 'c5', 'c6'])
    expect(sections[0].omittedBlocks).toEqual([])
    expect(sections[0].omittedCount).toBe(0)
  })

  it('总数 = 8（> 6）→ 单节折叠：前 6 可见 + 末 2 进 omitted（显式且原对象可取回）', () => {
    const blocks = Array.from({ length: 8 }, (_, i) => block({ childSessionId: `c${i + 1}`, role: 'worker' }))
    const sections = collapseDelegationSections(blocks)
    expect(sections).toHaveLength(1)
    const s = sections[0]
    expect(s.totalCount).toBe(8)
    expect(s.visibleBlocks.map((b) => b.childSessionId)).toEqual(['c1', 'c2', 'c3', 'c4', 'c5', 'c6'])
    expect(s.omittedCount).toBe(2)
    // omitted 显式不静默丢：原块对象可取回（引用同一对象、序保持）
    expect(s.omittedBlocks).toHaveLength(2)
    expect(s.omittedBlocks[0]).toBe(blocks[6])
    expect(s.omittedBlocks[1]).toBe(blocks[7])
    expect([...s.visibleBlocks, ...s.omittedBlocks]).toEqual(blocks)
  })

  it('多节：全库 9 条（worker 7 + governor 2）> 6 → 仅超窗口节折叠，未超节全可见', () => {
    const blocks = [
      ...Array.from({ length: 7 }, (_, i) => block({ childSessionId: `w${i + 1}`, role: 'worker' })),
      ...Array.from({ length: 2 }, (_, i) => block({ childSessionId: `g${i + 1}`, role: 'governor' }))
    ]
    const sections = collapseDelegationSections(blocks)
    expect(sections.map((s) => s.key)).toEqual(['worker', 'governor'])
    expect(sections[0].totalCount).toBe(7)
    expect(sections[0].visibleBlocks).toHaveLength(6)
    expect(sections[0].omittedCount).toBe(1)
    expect(sections[0].omittedBlocks.map((b) => b.childSessionId)).toEqual(['w7'])
    expect(sections[1].totalCount).toBe(2)
    expect(sections[1].visibleBlocks).toHaveLength(2)
    expect(sections[1].omittedCount).toBe(0)
  })

  it('J4c 阈值可配：同 4 条——windowLimit=6 不折叠，windowLimit=3 折叠（触发点随阈值变化）', () => {
    const blocks = Array.from({ length: 4 }, (_, i) => block({ childSessionId: `c${i + 1}`, role: 'worker' }))
    const at6 = collapseDelegationSections(blocks, { windowLimit: 6 })
    expect(at6[0].visibleBlocks).toHaveLength(4)
    expect(at6[0].omittedCount).toBe(0)
    const at3 = collapseDelegationSections(blocks, { windowLimit: 3 })
    expect(at3[0].visibleBlocks).toHaveLength(3)
    expect(at3[0].omittedCount).toBe(1)
    expect(at3[0].omittedBlocks.map((b) => b.childSessionId)).toEqual(['c4'])
  })

  it('J4c 归类轴可配：classify 注入（按 parentSessionId）⇒ 分节键随注入轴变化', () => {
    const blocks = [
      block({ childSessionId: 'c1', parentSessionId: 'p1', role: 'worker' }),
      block({ childSessionId: 'c2', parentSessionId: 'p2', role: 'worker' }),
      block({ childSessionId: 'c3', parentSessionId: 'p1', role: 'governor' })
    ]
    const sections = collapseDelegationSections(blocks, { classify: (b) => b.parentSessionId ?? 'none' })
    expect(sections.map((s) => s.key)).toEqual(['p1', 'p2'])
    expect(sections[0].visibleBlocks.map((b) => b.childSessionId)).toEqual(['c1', 'c3'])
    expect(sections[1].visibleBlocks.map((b) => b.childSessionId)).toEqual(['c2'])
  })

  it('默认 classify（role 单轴）：role 缺失条目归 unknown 节', () => {
    const blocks = [block({ childSessionId: 'c1', role: 'worker' }), block({ childSessionId: 'c2', role: undefined })]
    const sections = collapseDelegationSections(blocks)
    expect(sections.map((s) => s.key)).toEqual(['worker', 'unknown'])
    expect(sections[1].visibleBlocks.map((b) => b.childSessionId)).toEqual(['c2'])
  })

  it('空输入 → 空节数组（边界）', () => {
    expect(collapseDelegationSections([])).toEqual([])
  })
})
