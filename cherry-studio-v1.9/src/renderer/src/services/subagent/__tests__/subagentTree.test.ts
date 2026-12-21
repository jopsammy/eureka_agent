// f14 SB3 / E55 层级递归：渲染侧森林 + 呈现数据源递归单测。
//
// 变更文档：.trae/documents/20261001_模块0_子会话层级递归.md
// 依据：plans/01 §4.1（I3.1~I3.4）/§4.2（契约升级）/§4.3（呈现数据源递归）/§5.5/§5.6；spec §五 IV3。
// 红先证（I8）：本文件在 subagentTree.ts（渲染侧）存在前全部红。

import { describe, expect, it } from 'vitest'

import {
  buildLayeredDelegation,
  SubagentForest,
  SubagentTreeError
} from '../subagentTree'

describe('E55 渲染侧森林不变量（I3.1~I3.4）', () => {
  it('I3.1 成环 fail-loud；I3.2 深度不一致 fail-loud；I3.4 孤儿标记 + assertValid 抛', () => {
    const f = new SubagentForest()
    f.register({ id: 'a', parentId: 'b' })
    expect(() => f.register({ id: 'b', parentId: 'a' })).toThrow(SubagentTreeError)

    const g = new SubagentForest()
    g.register({ id: 'root', parentId: null })
    g.register({ id: 'c1', parentId: 'root' })
    expect(() => g.register({ id: 'g1', parentId: 'c1', declaredDepth: 9 })).toThrow(SubagentTreeError)

    const o = new SubagentForest()
    o.register({ id: 'o1', parentId: 'ghost' })
    expect(o.orphans()).toContain('o1')
    expect(() => o.assertValid()).toThrow(SubagentTreeError)
  })

  it('I3.3 可枚举：祖先链 / 子树 / 根', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    f.register({ id: 'g1', parentId: 'c1' })
    expect(f.ancestorsOf('g1')).toEqual(['root', 'c1'])
    expect(f.subtreeOf('root')).toEqual(['c1', 'g1'])
    expect(f.enumerateRoots()).toEqual(['root'])
  })
})

describe('E55 §5.5 可见性（严格祖先，越权 fail-loud + 审计）', () => {
  it('depth=4 越权控制 depth=2 ⇒ 拒绝 + 审计', () => {
    const f = new SubagentForest()
    for (const [id, p] of [
      ['d0', null],
      ['d1', 'd0'],
      ['d2', 'd1'],
      ['d3', 'd2'],
      ['d4', 'd3']
    ] as Array<[string, string | null]>) {
      f.register({ id, parentId: p })
    }
    expect(f.canControl('d2', 'd4')).toBe(true)
    expect(f.canControl('d4', 'd2')).toBe(false)
    expect(() => f.assertCanControl('d4', 'd2')).toThrow(SubagentTreeError)
    expect(f.auditLog()[0]).toMatchObject({ actor: 'd4', target: 'd2', allowed: false })
  })
})

describe('E55 §5.6 + §4.2：信封自动注入 / 契约升级', () => {
  it('injectEnvelope / toSessionRingNode 派生 kind', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    expect(f.injectEnvelope('c1')).toEqual({
      id: 'c1',
      parentId: 'root',
      depth: 1,
      rootId: 'root',
      ancestors: ['root']
    })
    expect(f.toSessionRingNode('root').kind).toBe('main')
    expect(f.toSessionRingNode('c1').kind).toBe('child')
  })
})

describe('E55 §4.3 呈现数据源递归（一层块 → 按 depth 分层子树）', () => {
  it('buildLayeredDelegation：三层块列表 → byDepth 三层（第 2 层不再断链）', () => {
    const { doc, layered, orphans } = buildLayeredDelegation(
      [
        { childSessionId: 'D1', parentSessionId: 'main' },
        { childSessionId: 'D2', parentSessionId: 'main' },
        { childSessionId: 'E1', parentSessionId: 'D1' },
        { childSessionId: 'G1', parentSessionId: 'E1' }
      ],
      'main'
    )
    expect(orphans).toEqual([])
    expect(layered.totalCount).toBe(5) // 根 main + 4 个子会话
    expect(layered.byDepth[0].map((n) => n.id)).toEqual(['main'])
    expect(layered.byDepth[1].map((n) => n.id).sort()).toEqual(['D1', 'D2'])
    expect(layered.byDepth[2].map((n) => n.id)).toEqual(['E1'])
    expect(layered.byDepth[3].map((n) => n.id)).toEqual(['G1'])
    expect(doc.rootIds).toEqual(['main'])
  })
})
