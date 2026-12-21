/**
 * R3-3（2026-10-24，W1-β / G3 叶）——委派子树 BFS 64 显式截断 + orphan fail-loud 可见。
 *
 * 契约来源：
 * - `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §2.1 R3-3（omitted/unassigned 计数、孤儿 fail-loud）；
 * - `test_reports/f27/v10_3_contract/m13/contract.md` C3 / w1b §2.2 R3-3（65+ 行显式截断、孤儿不静默挂根、计数守恒）。
 *
 * 红锚（修前生产现状，`useChildSessions.ts:35-51`）：BFS 到达 64 即静默 `break`——被丢弃行无
 * 任何计数；`parent_session_id` 空/错的行仍被 push 进 `childSessions`（静默挂根/挂错父）。
 * 本文件钉住：`collectChildSessionsBfs` 的 omitted / truncated / orphans / seen 四元契约 +
 * 守恒等式（seen === childSessions + omitted + orphans），并保留反事实 RED 用例（判据非恒真）。
 *
 * 器械自检：本文件为纯函数 + hook 层测试（无 DOM 锚点/无 reload 类观测），自检项 = 「注入的
 * fixture 行确实被 list 调用返回」——每条断言前均通过 list 调用记录/返回值可见性确认。
 */
import { renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { ChildSessionEntity } from '@renderer/types'
import {
  DEFAULT_SUBTREE_COLLECT_LIMIT,
  MAX_SUBTREE_NODES,
  collectChildSessionsBfs,
  resolveSubtreeCollectLimit,
  type ListChildSessionsFn,
  useChildSessions
} from '@renderer/hooks/agents/useChildSessions'

const mocks = vi.hoisted(() => {
  const listChildSessions = vi.fn()
  return { listChildSessions, client: { listChildSessions } }
})

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => mocks.client
}))

const makeRow = (
  id: string,
  parent: string | null | undefined,
  extra: Partial<ChildSessionEntity> = {}
): ChildSessionEntity => ({
  id,
  name: id,
  ...(parent === undefined ? {} : { parent_session_id: parent }),
  ...extra
})

/** 以 parent 为键构造 list 替身，同时记录每次查询（器械自检：确认 fixture 被真实查询）。 */
const makeList = (byParent: Record<string, ChildSessionEntity[]>) => {
  const calls: Array<[string, string]> = []
  const list: ListChildSessionsFn = async (agentId, parentSessionId) => {
    calls.push([agentId, parentSessionId])
    return { data: byParent[parentSessionId] ?? [] }
  }
  return { list, calls }
}

const conservation = (r: {
  childSessions: ChildSessionEntity[]
  omitted: number
  orphans: ChildSessionEntity[]
  seen: number
}) => r.childSessions.length + r.omitted + r.orphans.length

describe('R3-3 / C3：采集界常量面（64 不再是产品语义硬上限）', () => {
  it('默认采集界 ≥160 且可配置；64 不再是产品上限', () => {
    // 人类 N 口径裁决（2026-11-15）：64 是 F19 R4b BFS 采集防御界，不是产品硬上限。
    expect(DEFAULT_SUBTREE_COLLECT_LIMIT).toBeGreaterThanOrEqual(160)
    expect(resolveSubtreeCollectLimit()).toBeGreaterThanOrEqual(160)
    expect(MAX_SUBTREE_NODES).not.toBe(64)
    // 红先证：旧「产品上限=64」判据必须失败。
    expect(() => expect(MAX_SUBTREE_NODES).toBe(64)).toThrow()

    const previous = (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
    try {
      ;(globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit = 100
      expect(resolveSubtreeCollectLimit()).toBe(100)
      ;(globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit = 320
      expect(resolveSubtreeCollectLimit()).toBe(320)
    } finally {
      if (previous === undefined) delete (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
      else (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit = previous
    }
  })
})

describe('R3-3 / C3-1：65 行同 parent ⇒ 显式截断（omitted=1）', () => {
  it('childSessions=64 / omitted=1 / truncated=true / seen=65，守恒成立', async () => {
    const rows = Array.from({ length: 65 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list, calls } = makeList({ 'p-1': rows })

    // 采集界 64（显式传入；默认界已 ≥160，不再代表产品上限）
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    // 器械自检：fixture 确实经 list 返回（首查即根 parent）
    expect(calls[0]).toEqual(['agent-a', 'p-1'])
    expect(r.childSessions).toHaveLength(64)
    expect(r.omitted).toBe(1)
    expect(r.truncated).toBe(true)
    expect(r.orphans).toHaveLength(0)
    expect(r.seen).toBe(65)
    expect(r.seen).toBe(conservation(r))
  })

  it('被丢弃行不进入 childSessions（第 65 行 id 缺席）', async () => {
    const rows = Array.from({ length: 65 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list } = makeList({ 'p-1': rows })

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    expect(r.childSessions.map((c) => c.id)).not.toContain('c-65')
    expect(r.childSessions.map((c) => c.id)).toContain('c-64')
  })
})

describe('R3-3 / C3-1：64 以内不截断', () => {
  it('63 行 ⇒ omitted=0 / truncated=false / seen=63', async () => {
    const rows = Array.from({ length: 63 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list } = makeList({ 'p-1': rows })

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions).toHaveLength(63)
    expect(r.omitted).toBe(0)
    expect(r.truncated).toBe(false)
    expect(r.seen).toBe(63)
    expect(r.seen).toBe(conservation(r))
  })

  it('恰好 64 行且队列空 ⇒ truncated=false / omitted=0（非恒真：65 行时为 true）', async () => {
    const rows = Array.from({ length: 64 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list } = makeList({ 'p-1': rows })

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    expect(r.childSessions).toHaveLength(64)
    expect(r.omitted).toBe(0)
    expect(r.truncated).toBe(false)
    expect(r.truncatedReason).toBeNull()
    expect(r.seen).toBe(64)
  })
})

describe('R3-3 / C3-2：空/畸形 parent ⇒ orphan fail-loud（不静默挂根）', () => {
  it("parent_session_id = '' / 空白 / null / undefined ⇒ 全进 orphans，不进 childSessions", async () => {
    const rows = [
      makeRow('empty-parent', ''),
      makeRow('blank-parent', '   '),
      makeRow('null-parent', null),
      makeRow('missing-parent', undefined),
      makeRow('ok-child', 'p-1')
    ]
    const { list } = makeList({ 'p-1': rows })

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions.map((c) => c.id)).toEqual(['ok-child'])
    expect(r.orphans.map((c) => c.id)).toEqual(['empty-parent', 'blank-parent', 'null-parent', 'missing-parent'])
    expect(r.omitted).toBe(0)
    expect(r.truncated).toBe(false)
    expect(r.seen).toBe(5)
    expect(r.seen).toBe(conservation(r))
  })

  it('orphan 不入队：只查询根 parent 一次（不把空父行当新父下探）', async () => {
    const rows = [makeRow('empty-parent', ''), makeRow('null-parent', null)]
    const { list, calls } = makeList({ 'p-1': rows })

    await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(calls).toEqual([['agent-a', 'p-1']])
  })
})

describe('R3-3 / C3-2：错 parent ⇒ orphan（不静默挂到当前查询父）', () => {
  it('parent_session_id 与当前查询 parent 不一致 ⇒ orphan，不挂根', async () => {
    const rows = [makeRow('wrong-parent', 'other-parent'), makeRow('ok-child', 'p-1')]
    const { list, calls } = makeList({ 'p-1': rows })

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions.map((c) => c.id)).toEqual(['ok-child'])
    expect(r.orphans.map((c) => c.id)).toEqual(['wrong-parent'])
    // 错父行不被当作新父下探：查询面无 'other-parent'（合法子 ok-child 下探属正常）
    expect(calls[0]).toEqual(['agent-a', 'p-1'])
    expect(calls.some(([, parent]) => parent === 'other-parent')).toBe(false)
    expect(r.seen).toBe(conservation(r))
  })
})

describe('R3-3 / C3-3：BFS 序 + visited 去重（父先于孙、环不死循环）', () => {
  it('两层嵌套返回序 = BFS（父先于孙）', async () => {
    const byParent: Record<string, ChildSessionEntity[]> = {
      'p-1': [makeRow('a', 'p-1'), makeRow('b', 'p-1')],
      a: [makeRow('a1', 'a')],
      b: [makeRow('b1', 'b')],
      a1: [],
      b1: []
    }
    const { list, calls } = makeList(byParent)

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions.map((c) => c.id)).toEqual(['a', 'b', 'a1', 'b1'])
    expect(calls.length).toBeLessThanOrEqual(5)
    expect(r.seen).toBe(4)
    expect(r.truncated).toBe(false)
  })

  it('环/自引用：visited 去重终止（a1 → a 重复行不计 seen、不重复入队）', async () => {
    const byParent: Record<string, ChildSessionEntity[]> = {
      'p-1': [makeRow('a', 'p-1')],
      a: [makeRow('a1', 'a')],
      // 环：a1 的「子」指回 a（已 visit）
      a1: [makeRow('a', 'a1')]
    }
    const { list, calls } = makeList(byParent)

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions.map((c) => c.id)).toEqual(['a', 'a1'])
    // 重复 id 不计 seen / 不计 omitted
    expect(r.seen).toBe(2)
    expect(r.omitted).toBe(0)
    expect(r.orphans).toHaveLength(0)
    expect(calls).toEqual([
      ['agent-a', 'p-1'],
      ['agent-a', 'a'],
      ['agent-a', 'a1']
    ])
  })
})

describe('R3-3 / C3-4：逐节点 fail-soft（单节点失败不阻塞已得层）', () => {
  it('下探 throw ⇒ 已得层保留，不抛到调用方', async () => {
    const byParent: Record<string, ChildSessionEntity[]> = {
      'p-1': [makeRow('a', 'p-1'), makeRow('b', 'p-1')],
      b: [makeRow('b1', 'b')]
    }
    const list: ListChildSessionsFn = async (_agentId, parentSessionId) => {
      if (parentSessionId === 'a') throw new Error('boom')
      return { data: byParent[parentSessionId] ?? [] }
    }

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions.map((c) => c.id)).toEqual(['a', 'b', 'b1'])
    expect(r.seen).toBe(3)
    expect(r.truncated).toBe(false)
    expect(r.seen).toBe(conservation(r))
  })

  it('list 返回 null/缺 data ⇒ 视作空层（不抛、不伪造行）', async () => {
    const list: ListChildSessionsFn = async () => null

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r).toMatchObject({ omitted: 0, truncated: false, seen: 0 })
    expect(r.childSessions).toHaveLength(0)
    expect(r.orphans).toHaveLength(0)
  })
})

describe('R3-3 / C3-5：多分支混合 fixture 计数守恒', () => {
  it('正常 + 错父孤儿 + 空父孤儿 + 超限丢弃 ⇒ 三桶守恒（分页后续采补齐）', async () => {
    const byParent: Record<string, ChildSessionEntity[]> = {
      'p-1': [makeRow('a', 'p-1'), makeRow('b', 'p-1'), makeRow('c', 'p-1')],
      a: [makeRow('empty-parent', ''), makeRow('d', 'a')],
      b: [makeRow('wrong-parent', 'zzz')]
    }
    const { list, calls } = makeList(byParent)

    // limit=2：只收集 a/b，c 显式 omitted；**不再继续展开**（有界），nextParents 供续采。
    const first = await collectChildSessionsBfs('agent-a', 'p-1', list, 2)
    expect(first.childSessions.map((c) => c.id)).toEqual(['a', 'b'])
    expect(first.omitted).toBe(1) // c
    expect(first.orphans).toHaveLength(0)
    expect(first.seen).toBe(3)
    expect(first.truncated).toBe(true)
    expect(first.truncatedReason).toBe('limit')
    expect(first.seen).toBe(first.childSessions.length + first.omitted + first.orphans.length)
    expect(first.nextParents).toContain('p-1')
    expect(calls[0]).toEqual(['agent-a', 'p-1'])

    // 续采（放大界）：c 收回，孤儿与 d 在下探中显式出现；合并不重复不丢。
    const second = await collectChildSessionsBfs('agent-a', 'p-1', list, 10, {
      resumeParents: first.nextParents,
      visited: new Set(first.visitedIds)
    })
    const merged = [...first.childSessions, ...second.childSessions].map((row) => row.id).sort()
    expect(merged).toEqual(['a', 'b', 'c', 'd'])
    expect(new Set(merged).size).toBe(merged.length)
    expect(second.orphans.map((c) => c.id).sort()).toEqual(['empty-parent', 'wrong-parent'])
    expect(second.seen).toBe(second.childSessions.length + second.omitted + second.orphans.length)
  })

  it('非法行（缺 id / 空白 id / null）不计 seen、不入任何桶', async () => {
    const rows = [
      { id: '', name: 'blank-id', parent_session_id: 'p-1' },
      { id: '   ', name: 'space-id', parent_session_id: 'p-1' },
      null,
      makeRow('ok-child', 'p-1')
    ] as unknown as ChildSessionEntity[]
    const { list } = makeList({ 'p-1': rows })

    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)

    expect(r.childSessions.map((c) => c.id)).toEqual(['ok-child'])
    expect(r.seen).toBe(1)
    expect(r.orphans).toHaveLength(0)
    expect(r.omitted).toBe(0)
  })
})

/**
 * 红先证（判据非恒真）：每条「绿」判据都在此配一条反事实断言，必须 throw。
 * 修复前（collectChildSessionsBfs 缺失）本文件整体 collect 期报红；修复后下列反事实仍必须 throw，
 * 证明判据有区分力而非恒真。
 */
describe('R3-3 判据红先证（反事实断言必须 throw ⇒ 判据非恒真）', () => {
  it('omitted 判据非恒真（limit=64 显式）', async () => {
    const rows = Array.from({ length: 65 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list } = makeList({ 'p-1': rows })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    expect(r.omitted).toBe(1)
    expect(() => expect(r.omitted).toBe(0)).toThrow()
  })

  it('truncated 判据非恒真（limit=64 显式）+ 截断原因显式', async () => {
    const rows = Array.from({ length: 65 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list } = makeList({ 'p-1': rows })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    expect(r.truncated).toBe(true)
    expect(r.truncatedReason).toBe('limit')
    expect(r.nextParents).toContain('p-1')
    // 红先证②：把「静默截断」写成 truncated=false 必须失败。
    expect(() => expect(r.truncated).toBe(false)).toThrow()
  })

  it('orphan 判据非恒真', async () => {
    const { list } = makeList({ 'p-1': [makeRow('empty-parent', ''), makeRow('ok-child', 'p-1')] })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    expect(r.orphans.map((c) => c.id)).toEqual(['empty-parent'])
    expect(() => expect(r.orphans).toHaveLength(0)).toThrow()
    // 反事实：孤儿未被静默挂进 childSessions
    expect(() => expect(r.childSessions.map((c) => c.id)).toContain('empty-parent')).toThrow()
  })

  it('守恒等式非恒真（人为破坏等式必须 throw）', async () => {
    const rows = Array.from({ length: 65 }, (_, i) => makeRow(`c-${i + 1}`, 'p-1'))
    const { list } = makeList({ 'p-1': rows })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 64)

    expect(r.seen).toBe(conservation(r))
    expect(() => expect(r.seen + 1).toBe(conservation(r))).toThrow()
  })
})

describe('R3-3 / N 口径：默认界可达 160、可配置、时间预算、续采（N=200 out_of_scope）', () => {
  const flat = (n: number) => Array.from({ length: n }, (_, i) => makeRow(`n-${i + 1}`, 'p-1'))

  it('默认界真实采集 160（不是 64）', async () => {
    const { list, calls } = makeList({ 'p-1': flat(160) })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list)
    expect(calls[0]).toEqual(['agent-a', 'p-1'])
    expect(r.childSessions).toHaveLength(160)
    expect(r.omitted).toBe(0)
    expect(r.truncated).toBe(false)
    expect(r.truncatedReason).toBeNull()
    expect(r.seen).toBe(160)
    // 红先证①：默认界=64 的旧断言必须失败（由 childSessions 长度反证）。
    expect(() => expect(r.childSessions).toHaveLength(64)).toThrow()
  })

  it('采集界可配置（100 / 256）：超限显式 + 守恒', async () => {
    const small = await collectChildSessionsBfs('agent-a', 'p-1', makeList({ 'p-1': flat(160) }).list, 100)
    expect(small.childSessions).toHaveLength(100)
    expect(small.omitted).toBe(60)
    expect(small.truncated).toBe(true)
    expect(small.truncatedReason).toBe('limit')
    expect(small.seen).toBe(conservation(small))

    const big = await collectChildSessionsBfs('agent-a', 'p-1', makeList({ 'p-1': flat(160) }).list, 256)
    expect(big.childSessions).toHaveLength(160)
    expect(big.omitted).toBe(0)
    expect(big.truncated).toBe(false)
  })

  it('时间预算：超时 ⇒ truncatedReason=time_budget（不无界循环）', async () => {
    let tick = 0
    const now = () => (tick += 5) // 每次读时钟前进 5ms
    const { list, calls } = makeList({ 'p-1': flat(40) })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 256, { timeBudgetMs: 12, now })
    expect(r.truncated).toBe(true)
    expect(r.truncatedReason).toBe('time_budget')
    expect(calls.length).toBeLessThanOrEqual(40)
    expect(r.seen).toBe(conservation(r))
  })

  it('续采（nextParents + visitedIds）：不重复、不丢（overflow 行可回收）', async () => {
    const rows = flat(160)
    const { list } = makeList({ 'p-1': rows })
    const first = await collectChildSessionsBfs('agent-a', 'p-1', list, 100)
    expect(first.childSessions).toHaveLength(100)
    expect(first.truncatedReason).toBe('limit')
    expect(first.nextParents.length).toBeGreaterThan(0)

    const second = await collectChildSessionsBfs('agent-a', 'p-1', list, 100, {
      resumeParents: first.nextParents,
      visited: new Set(first.visitedIds)
    })
    const merged = [...first.childSessions, ...second.childSessions]
    const ids = merged.map((row) => row.id)
    expect(ids).toHaveLength(160)
    expect(new Set(ids).size).toBe(160) // 不重复
    expect(new Set(ids).size).toBe(rows.length) // 不丢

    // 红先证③：若不传 visited 续采，会产生重复 ⇒ 「不重复」断言必须失败。
    const naive = await collectChildSessionsBfs('agent-a', 'p-1', list, 100, {
      resumeParents: first.nextParents
    })
    const naiveIds = [...first.childSessions, ...naive.childSessions].map((row) => row.id)
    expect(() => expect(new Set(naiveIds).size).toBe(naiveIds.length)).toThrow()
  })

  // N=200 不在本阶段范围（out_of_scope；人类 N 口径裁决 2026-11-15）。不测。
})

describe('N 修正 B/C（复核必改项）：查询超时抢占 + resumeParents 去重上限', () => {
  it('B：单个 await list() 悬挂 ⇒ 预算内返回（queryTimeouts≥1；不悬挂、守恒）', async () => {
    const hanging: ListChildSessionsFn = () => new Promise(() => undefined)
    const started = Date.now()
    const r = await collectChildSessionsBfs('agent-a', 'p-1', hanging, 256, { timeBudgetMs: 80 })
    const elapsed = Date.now() - started

    expect(elapsed).toBeLessThan(2000) // 未悬挂（预算抢占）
    expect(r.queryTimeouts).toBeGreaterThanOrEqual(1)
    expect(r.truncatedReason).toBe('time_budget')
    expect(r.seen).toBe(conservation(r)) // 超时不计 seen/omitted/orphans
    expect(r.nextParents).toContain('p-1') // 可续采

    // 红先证①：若 time_budget 不覆盖单次 await（悬挂不被抢占），queryTimeouts 必为 0；
    //          该反事实断言必须失败。
    expect(() => expect(r.queryTimeouts).toBe(0)).toThrow()
    expect(() => expect(r.truncatedReason).toBeNull()).toThrow()
  })

  it('C：resumeParents 去重 + 上限（≤limit+1）+ 稳定顺序', async () => {
    const { list, calls } = makeList({ 'p-1': [], a: [], b: [], zzz: [] })
    const r = await collectChildSessionsBfs('agent-a', 'p-1', list, 3, {
      resumeParents: ['p-1', 'p-1', 'a', 'a', 'b', 'zzz', 'yyy']
    })

    // 去重后保持输入序，上限 = limit+1 = 4（保证 nextParents 的 deferred 父不被丢）：p-1/a/b/zzz
    expect(calls).toEqual([
      ['agent-a', 'p-1'],
      ['agent-a', 'a'],
      ['agent-a', 'b'],
      ['agent-a', 'zzz']
    ])
    expect(new Set(calls.map(([, parent]) => parent)).size).toBe(calls.length)
    expect(r.seen).toBe(conservation(r))

    // 红先证②：若不去重/不设上限，调用数会 >4 或出现重复父；该反事实断言必须失败。
    expect(() => expect(calls.length).toBeGreaterThan(4)).toThrow()
    expect(() => expect(calls.map(([, p]) => p)).toContain('yyy')).toThrow()
  })

  it('C（复审）：limit 截断后多轮续采不丢真实父（root→{a,b,c} + 各一子）', async () => {
    const byParent: Record<string, ChildSessionEntity[]> = {
      'p-1': [makeRow('a', 'p-1'), makeRow('b', 'p-1'), makeRow('c', 'p-1')],
      a: [makeRow('a1', 'a')],
      b: [makeRow('b1', 'b')],
      c: [makeRow('c1', 'c')],
      a1: [],
      b1: [],
      c1: []
    }
    const { list } = makeList(byParent)

    const merged: ChildSessionEntity[] = []
    let visited = new Set<string>()
    let resume: string[] = []
    let rounds = 0
    let last: Awaited<ReturnType<typeof collectChildSessionsBfs>>
    do {
      last = await collectChildSessionsBfs('agent-a', 'p-1', list, 2, {
        ...(resume.length > 0 ? { resumeParents: resume } : {}),
        visited
      })
      merged.push(...last.childSessions)
      visited = new Set([...visited, ...last.visitedIds])
      resume = last.nextParents
      rounds += 1
    } while (last.truncated && rounds < 10)

    const ids = merged.map((row) => row.id).sort()
    expect(ids).toEqual(['a', 'a1', 'b', 'b1', 'c', 'c1']) // a1/b1/c1 全在
    expect(new Set(ids).size).toBe(ids.length) // 不重复
    expect(rounds).toBeLessThan(10)

    // 不变量：nextParents ≤ limit+1（一次续采即可覆盖，不再丢第 limit+1 个真实父）。
    const first = await collectChildSessionsBfs('agent-a', 'p-1', list, 2)
    expect(first.nextParents.length).toBeLessThanOrEqual(3)
    expect(first.nextParents).toContain('b')

    // 红先证：旧 cap=limit 会把 'b' 丢掉 ⇒ 一轮后 b1 缺席；「全在」断言必失败。
    const oldCap = first.nextParents.slice(0, 2)
    expect(oldCap).not.toContain('b')
    const faulty = await collectChildSessionsBfs('agent-a', 'p-1', list, 2, {
      resumeParents: oldCap,
      visited: new Set(first.visitedIds)
    })
    const partial = [...first.childSessions, ...faulty.childSessions].map((row) => row.id)
    expect(partial).not.toContain('b1')
    expect(() => expect(partial).toContain('b1')).toThrow()
  })
})

describe('R3-3 / hook 返回面：childSessions + reload + omitted/truncated/orphans（加性）', () => {
  beforeEach(() => {
    mocks.listChildSessions.mockReset()
  })

  it('hook 透出 omitted/truncated/truncatedReason/nextParents/orphans（采集界可配置）', async () => {
    const previous = (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
    ;(globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit = 64
    try {
      const rows = [
        ...Array.from({ length: 65 }, (_, i) => makeRow(`c-${i + 1}`, 'parent-1')),
        makeRow('orphan-empty', '')
      ]
      mocks.listChildSessions.mockImplementation(async (_agentId: string, parent: string) => ({
        data: parent === 'parent-1' ? rows : []
      }))

      const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))

      await waitFor(() => expect(result.current.childSessions).toHaveLength(64))
      expect(result.current.omitted).toBe(1)
      expect(result.current.truncated).toBe(true)
      expect(result.current.truncatedReason).toBe('limit')
      expect(result.current.nextParents).toContain('parent-1')
      expect(typeof result.current.queryTimeouts).toBe('number')
      expect(result.current.orphans.map((o) => o.id)).toEqual(['orphan-empty'])
      expect(typeof result.current.reload).toBe('function')
    } finally {
      if (previous === undefined) delete (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
      else (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit = previous
    }
  })

  it('无 parent 时清空四元状态（不残留旧截断/孤儿）', async () => {
    mocks.listChildSessions.mockResolvedValue({ data: [] })

    const { result } = renderHook(() => useChildSessions('agent-a', null))

    await waitFor(() => expect(result.current.childSessions).toHaveLength(0))
    expect(result.current.omitted).toBe(0)
    expect(result.current.truncated).toBe(false)
    expect(result.current.truncatedReason).toBeNull()
    expect(result.current.nextParents).toHaveLength(0)
    expect(result.current.orphans).toHaveLength(0)
    expect(mocks.listChildSessions).not.toHaveBeenCalled()
  })
})
