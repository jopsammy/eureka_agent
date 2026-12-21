/**
 * E50-a（f14 / OB-55 缺口①）：委派观测面双口径采样单测（delegationSampling.ts）。
 *
 * 运行期红（I8）= SA0 导出包实物 `blackbox_20260930_124505`：delegation.children=[] +
 * reason=no_active_parent（旧实现 activeTurns 瞬时集与导出空闲窗时序错配——本模块
 * 即修复体）；消费侧行为红 = export.e50.test.ts（README 口径行）。
 */
import { describe, expect, it } from 'vitest'

import { buildDelegationSample, RECENT_PARENT_FALLBACK_MAX } from '../delegationSampling'
import type { DelegationSamplingDeps, GateSessionRow } from '../delegationSampling'

const T0 = 1_789_760_000_000

function makeDeps(script: {
  activeIds?: string[]
  gateRows: GateSessionRow[]
  childrenByParent?: Record<string, Array<{ id: string; agentSessionId: string | null; parentSessionId: string | null; source: string | null; governanceType: string | null }>>
}): DelegationSamplingDeps {
  return {
    activeKernelSessionIds: () => script.activeIds ?? [],
    gateRows: async () => script.gateRows,
    fetchChildren: async (pid) => script.childrenByParent?.[pid] ?? [],
    childStatusOf: () => 'succeeded'
  }
}

describe('E50-a：buildDelegationSample 双口径采样', () => {
  const gateRows = (n: number): GateSessionRow[] => [
    { id: 'row_main_a', agentSessionId: 'ses_main_a', parentSessionId: null, updatedAtMs: T0 - 1_000 },
    { id: 'row_main_b', agentSessionId: 'ses_main_b', parentSessionId: null, updatedAtMs: T0 - 100_000 },
    ...Array.from({ length: n }, (_, i) => ({
      id: `row_child_${i}`,
      agentSessionId: `ses_child_${i}`,
      parentSessionId: 'row_main_a',
      updatedAtMs: T0 - 2_000
    }))
  ]
  const kids = (pid: string, n: number) =>
    Array.from({ length: n }, (_, i) => ({
      id: `row_child_${i}`,
      agentSessionId: `ses_child_${i}`,
      parentSessionId: pid,
      source: 'delegation',
      governanceType: null
    }))

  it('口径1（active 非空）：active 并集 + sampledFrom=active_turns（1.3.0 原口径保持）', async () => {
    const deps = makeDeps({ activeIds: ['ses_main_a'], gateRows: gateRows(0), childrenByParent: { row_main_a: kids('row_main_a', 2) } })
    const r = await buildDelegationSample(deps)
    expect(r).not.toBeNull()
    expect(r!.sampledFrom).toBe('active_turns')
    expect(r!.children).toHaveLength(2)
    expect(r!.children[0].sessionId).toBe('ses_child_0')
    expect(r!.children[0].rowSessionId).toBe('row_child_0')
  })

  it('口径2（active 空 + DB 有子会话）：回退最近主会话 + sampledFrom=recent_main_fallback（SA0 红的本体）', async () => {
    const deps = makeDeps({ activeIds: [], gateRows: gateRows(2), childrenByParent: { row_main_a: kids('row_main_a', 2) } })
    const r = await buildDelegationSample(deps)
    expect(r).not.toBeNull() // 旧实现此处恒 null → delegation.children 恒空（SA0 实证）
    expect(r!.sampledFrom).toBe('recent_main_fallback')
    expect(r!.children).toHaveLength(2)
  })

  it('回退父上限：只取最近 N=RECENT_PARENT_FALLBACK_MAX 个有子会话的主会话（updatedAtMs 倒序）', async () => {
    const rows: GateSessionRow[] = Array.from({ length: 8 }, (_, i) => ({
      id: `row_p${i}`,
      agentSessionId: `ses_p${i}`,
      parentSessionId: null,
      updatedAtMs: T0 - (i + 1) * 10_000
    }))
    // 每个父各 1 子（父行 parentSessionId 非空触发分组）
    for (let i = 0; i < 8; i++) rows.push({ id: `row_k${i}`, agentSessionId: `ses_k${i}`, parentSessionId: `row_p${i}`, updatedAtMs: T0 })
    const childrenByParent: Record<string, Array<{ id: string; agentSessionId: string | null; parentSessionId: string | null; source: string | null; governanceType: string | null }>> = {}
    for (let i = 0; i < 8; i++) childrenByParent[`row_p${i}`] = [{ id: `row_k${i}`, agentSessionId: `ses_k${i}`, parentSessionId: `row_p${i}`, source: 'delegation', governanceType: null }]
    const deps = makeDeps({ activeIds: [], gateRows: rows, childrenByParent })
    const r = await buildDelegationSample(deps)
    expect(r!.children).toHaveLength(RECENT_PARENT_FALLBACK_MAX)
    // 最近者优先：p0（最新）在采样内
    expect(r!.children.map((c) => c.parentSessionId)).toContain('row_p0')
  })

  it('真空：active 空且无任何子会话 → null（编排层落 no_active_parent + sampledFrom null 三值互证）', async () => {
    const deps = makeDeps({ activeIds: [], gateRows: [{ id: 'row_x', agentSessionId: 'ses_x', parentSessionId: null, updatedAtMs: T0 }] })
    const r = await buildDelegationSample(deps)
    expect(r).toBeNull()
  })

  it('active 核 id 无行映射（孤儿核）→ 落入回退口径（宁采不空，sessionRing 另承载孤儿）', async () => {
    const deps = makeDeps({ activeIds: ['ses_ghost'], gateRows: gateRows(1), childrenByParent: { row_main_a: kids('row_main_a', 1) } })
    const r = await buildDelegationSample(deps)
    expect(r!.sampledFrom).toBe('recent_main_fallback')
    expect(r!.children).toHaveLength(1)
  })

  it('空 agentSessionId 子行如实投影为 null（历史遗留空 ID 行——契约 sessionId 语义）', async () => {
    const deps = makeDeps({
      activeIds: [],
      gateRows: [
        { id: 'row_m', agentSessionId: 'ses_m', parentSessionId: null, updatedAtMs: T0 },
        { id: 'row_c_empty', agentSessionId: '', parentSessionId: 'row_m', updatedAtMs: T0 }
      ],
      childrenByParent: { row_m: [{ id: 'row_c_empty', agentSessionId: '', parentSessionId: 'row_m', source: null, governanceType: null }] }
    })
    const r = await buildDelegationSample(deps)
    expect(r!.children[0].sessionId).toBeNull()
    expect(r!.children[0].rowSessionId).toBe('row_c_empty')
  })
})
