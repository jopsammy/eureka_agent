/**
 * F701-a-IS · IS-2 增量 VM 测试 A：归一 / 分类 / 脏集合 / 批处理 / 预算（产品 `src/domain/isDelta.ts`）
 *
 * 两跑制：
 * - `IS_IMPL=good`（默认）→ 全绿。
 * - `IS_IMPL=bad` → 反事实实现（接受任意分类 / 不丢 stale / 终止不优先 / 跨步合并）→
 *   必须命中 RF-C1 / RF-C2 / RF-B2 / RF-B3。
 */
import { describe, expect, it } from 'vitest'

import * as product from '../domain/isDelta'
import type { IsDelta } from '../domain/isDelta'

const BAD = process.env.IS_IMPL === 'bad'

// ============ 反事实实现（仅测试内） ============

const badNormalize = (input: unknown): product.NormalizeResult => {
  const raw = (input ?? {}) as Record<string, unknown>
  return {
    ok: true,
    delta: {
      kind: (raw.kind as IsDelta['kind']) ?? 'state',
      nodeId: typeof raw.nodeId === 'string' ? raw.nodeId : undefined,
      fieldMask: Array.isArray(raw.fieldMask) ? (raw.fieldMask as string[]) : [],
      sourceSeq: typeof raw.sourceSeq === 'number' ? raw.sourceSeq : 0,
      confirmed: raw.confirmed === true
    },
    reason: null
  }
}

const badClassify = (delta: IsDelta): product.ClassifyResult => ({ ok: true, reason: null, dirtyCats: ['state'] })

const badReduce = (deltas: readonly IsDelta[]): product.ReduceResult => {
  const dirty = product.createDirtySet()
  const flushes: product.Flush[] = [{ priority: 'P3', kinds: [], ids: [] }]
  let accepted = 0
  for (const delta of deltas) {
    accepted += 1
    product.applyDeltaToDirty(dirty, delta)
    flushes[0].kinds.push(delta.kind)
    if (delta.nodeId) flushes[0].ids.push(delta.nodeId)
  }
  return { flushes, rejected: [], dirty, staleDropped: 0, accepted }
}

const normalize = BAD ? badNormalize : product.normalizeDelta
const classify = BAD ? badClassify : product.classifyDelta
const reduce = BAD ? badReduce : product.reduceDeltas

const deltaOf = (over: Partial<IsDelta> = {}): IsDelta => ({
  kind: 'state',
  nodeId: 'a',
  fieldMask: ['state'],
  sourceSeq: 1,
  ...over
})

describe('IS-2 增量 VM · 归一/分类/批处理（产品实现）', () => {
  it('RF-C1 归一与分类拒绝不一致输入（未知 kind / fieldMask 不匹配 / 终止未确认）', () => {
    expect(normalize({ kind: 'nope', nodeId: 'a', fieldMask: [], sourceSeq: 1 }).ok).toBe(false)
    expect(normalize({ kind: 'state', nodeId: 'a', fieldMask: 'state', sourceSeq: 1 }).ok).toBe(false)
    expect(normalize({ kind: 'state', nodeId: 'a', fieldMask: ['state'], sourceSeq: Number.NaN }).ok).toBe(false)
    expect(normalize({ kind: 'terminal', nodeId: 'a', fieldMask: [], sourceSeq: 1 }).ok).toBe(false)
    expect(normalize({ kind: 'state', fieldMask: ['state'], sourceSeq: 1 }).ok).toBe(false)
    expect(classify(deltaOf({ fieldMask: ['parentId'] })).ok).toBe(false)
    expect(classify(deltaOf({ kind: 'terminal', fieldMask: [], confirmed: false })).ok).toBe(false)
    expect(classify(deltaOf()).ok).toBe(true)
  })

  it('分类确定性：固定 delta → 固定脏面；终止携带全部脏面', () => {
    expect(classify(deltaOf()).dirtyCats).toEqual(['state', 'stats', 'labels', 'edges'])
    expect(classify(deltaOf({ kind: 'display', fieldMask: ['displayName'] })).dirtyCats).toEqual(['display', 'labels'])
    expect(classify(deltaOf({ kind: 'structural', fieldMask: ['parentId', 'depth'] })).dirtyCats).toEqual([
      'layout',
      'iso',
      'points',
      'edges',
      'labels',
      'camera-bounds'
    ])
    expect(classify(deltaOf({ kind: 'terminal', fieldMask: [], confirmed: true })).dirtyCats).toEqual([
      'terminal',
      'state',
      'stats',
      'labels',
      'edges',
      'animation'
    ])
    expect(classify(deltaOf({ kind: 'camera', nodeId: undefined, fieldMask: ['fit'] })).dirtyCats).toEqual(['camera'])
  })

  it('RF-C2 stale seq 丢弃；终止覆盖同 tick 的 state', () => {
    const result = reduce([
      deltaOf({ sourceSeq: 5 }),
      deltaOf({ sourceSeq: 4 }),
      deltaOf({ kind: 'terminal', fieldMask: [], confirmed: true, sourceSeq: 6 })
    ])
    expect(result.staleDropped).toBe(1)
    expect(result.accepted).toBe(2)
    expect(result.dirty.state.get('a')?.has('state')).toBe(true)
    expect(result.dirty.terminal.has('a')).toBe(true)
    expect(result.flushes[result.flushes.length - 1].priority).toBe('P0')
  })

  it('RF-B2 终止不等待：P0 flush 先于其后的非终止 flush', () => {
    const result = reduce([
      deltaOf({ kind: 'terminal', fieldMask: [], confirmed: true, sourceSeq: 1 }),
      deltaOf({ kind: 'structural', fieldMask: ['parentId'], sourceSeq: 2 })
    ])
    expect(result.flushes[0].priority).toBe('P0')
    expect(result.flushes[0].kinds).toEqual(['terminal'])
    expect(result.flushes.length).toBeGreaterThanOrEqual(2)
  })

  it('RF-B3 不跨可见步合并：终止段与结构段必须是不同 flush', () => {
    const result = reduce([
      deltaOf({ kind: 'terminal', fieldMask: [], confirmed: true, sourceSeq: 1 }),
      deltaOf({ kind: 'structural', fieldMask: ['parentId'], sourceSeq: 2 })
    ])
    const terminalFlush = result.flushes.find((flush) => flush.kinds.includes('terminal'))
    const structuralFlush = result.flushes.find((flush) => flush.kinds.includes('structural'))
    expect(terminalFlush).toBeDefined()
    expect(structuralFlush).toBeDefined()
    expect(terminalFlush).not.toBe(structuralFlush)
  })

  it('B-1 同 tick 的两个状态 delta 合并为一次 flush；ids 去重', () => {
    const result = reduce([
      deltaOf({ nodeId: 'a', sourceSeq: 1 }),
      deltaOf({ nodeId: 'b', sourceSeq: 1 }),
      deltaOf({ nodeId: 'a', fieldMask: ['terminated'], sourceSeq: 2 })
    ])
    expect(result.flushes).toHaveLength(1)
    expect(result.flushes[0].priority).toBe('P1')
    expect(result.flushes[0].ids.sort()).toEqual(['a', 'b'])
  })

  it('脏集合：state 同时标 edges/labels/stats；结构只标 structural；相机分档', () => {
    const dirty = product.createDirtySet()
    product.applyDeltaToDirty(dirty, deltaOf())
    expect([...dirty.state.get('a') ?? []]).toEqual(['state'])
    expect(dirty.edges.has('a')).toBe(true)
    expect(dirty.labels.has('a')).toBe(true)
    expect(dirty.stats).toBe(true)

    const structural = product.createDirtySet()
    product.applyDeltaToDirty(structural, deltaOf({ kind: 'structural', fieldMask: ['parentId'] }))
    expect(structural.structural.has('a')).toBe(true)
    expect(structural.state.size).toBe(0)

    const camera = product.createDirtySet()
    product.applyDeltaToDirty(camera, deltaOf({ kind: 'camera', nodeId: undefined, fieldMask: ['resize'] }))
    expect([...camera.camera]).toEqual(['resize'])
  })

  it('B-4 批处理不改变最终状态（凭脏集合与接受集可复算）', () => {
    const deltas = [
      deltaOf({ nodeId: 'a', sourceSeq: 1 }),
      deltaOf({ nodeId: 'a', sourceSeq: 2 }),
      deltaOf({ nodeId: 'b', fieldMask: ['terminated'], sourceSeq: 3 })
    ]
    const batched = reduce(deltas)
    const sequential = deltas.reduce((acc, delta) => {
      const single = reduce([delta])
      return {
        accepted: acc.accepted + single.accepted,
        state: new Map([...acc.state, ...single.dirty.state])
      }
    }, { accepted: 0, state: new Map<string, Set<string>>() })
    expect(batched.accepted).toBe(sequential.accepted)
    expect([...batched.dirty.state.keys()].sort()).toEqual(['a', 'b'])
    expect(batched.dirty.stats).toBe(true)
  })

  it('B-5 预算表冻结：P0 16 / P1 8（分片 64）/ P2 16 / P3 16（V4=A）', () => {
    expect(product.commitBudgetOf('P0')).toEqual({
      priority: 'P0',
      budgetMs: 16,
      sliceNodes: null,
      semantics: '目标不拆分；其余降 P2'
    })
    expect(product.commitBudgetOf('P1')).toEqual({
      priority: 'P1',
      budgetMs: 8,
      sliceNodes: 64,
      semantics: '按可见集分片（每片 ≤64 节点）'
    })
    expect(product.commitBudgetOf('P2').budgetMs).toBe(16)
    expect(product.commitBudgetOf('P3').budgetMs).toBe(16)
    expect(() => product.commitBudgetOf('P9' as never)).toThrow()
  })

  it('脏节点顺序：给定 order 时按 order，否则字典序', () => {
    const dirty = product.createDirtySet()
    product.applyDeltaToDirty(dirty, deltaOf({ nodeId: 'c' }))
    product.applyDeltaToDirty(dirty, deltaOf({ nodeId: 'a' }))
    expect(product.dirtyStateNodeIds(dirty)).toEqual(['a', 'c'])
    expect(product.dirtyStateNodeIds(dirty, ['r', 'a', 'c', 'b'])).toEqual(['a', 'c'])
  })
})
