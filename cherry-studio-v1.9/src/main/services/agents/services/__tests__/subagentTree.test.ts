// f14 SB3 / E55 层级递归：森林权威模块单测（I3.1~I3.4 注入 + §5.5 可见性 + §5.6 信封 + §4.2 契约升级）。
//
// 变更文档：.trae/documents/20261001_模块0_子会话层级递归.md
// 依据：plans/01 §4.1（森林不变量 I3.1~I3.4）/§4.2（契约升级）/§5.5（可见性控制力）/§5.6（信封自动注入）；
//       spec §五 IV3；冻结契约 public/schema/subagent/subagent_tree.schema.json（只读消费）。
//
// 红先证（I8）：本文件在 subagentTree.ts 存在前全部红（模块缺失）。实现后：
//   - I3.1 成环 → fail-loud 抛 SubagentTreeError；
//   - I3.2 深度不一致 → fail-loud；
//   - I3.3 可枚举 → 祖先链/子树穷举；
//   - I3.4 无父 → 标记 orphan + assertValid fail-loud（不静默挂根）；
//   - §5.5 越权 → fail-loud 拒绝 + 审计；
//   - §5.6 信封自动注入（宿主算）；
//   - §4.2 契约升级（depth/rootId/ancestors + 派生 kind）。

import { describe, expect, it } from 'vitest'

import {
  buildForestDoc,
  deriveEnvelope,
  InMemorySubagentForest,
  SubagentForest,
  SubagentTreeError
} from '../subagentTree'

describe('E55 IV3 森林不变量（I3.1~I3.4）', () => {
  it('I3.1 无环：成环登记被 fail-loud 拒绝（A→B→A）', () => {
    const f = new SubagentForest()
    f.register({ id: 'a', parentId: 'b' })
    // b 的父为 a 时，链 b→a→b 成环 ⇒ 必须 fail-loud
    expect(() => f.register({ id: 'b', parentId: 'a' })).toThrow(SubagentTreeError)
    // 自环亦拒绝
    expect(() => f.register({ id: 'z', parentId: 'z' })).toThrow(SubagentTreeError)
  })

  it('I3.2 深度一致：显式声明深度与父深度+1 不符 ⇒ fail-loud', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    // c1.depth = 1 ⇒ g1 必须为 2；声明为 5 = 不一致
    expect(() => f.register({ id: 'g1', parentId: 'c1', declaredDepth: 5 })).toThrow(SubagentTreeError)
    // 一致则不抛，且派生 depth 与声明相同
    const ok = f.register({ id: 'g1', parentId: 'c1', declaredDepth: 2 })
    expect(ok.depth).toBe(2)
    expect(f.validate().filter((x) => x.invariant === 'I3.2')).toHaveLength(0)
  })

  it('I3.3 可枚举：祖先链与子树可穷举', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    f.register({ id: 'c2', parentId: 'root' })
    f.register({ id: 'g1', parentId: 'c1' })
    expect(f.ancestorsOf('g1')).toEqual(['root', 'c1'])
    expect(f.childrenOf('root')).toEqual(['c1', 'c2'])
    expect(f.subtreeOf('root').sort()).toEqual(['c1', 'c2', 'g1'])
    expect(f.enumerateRoots()).toEqual(['root'])
    expect(f.rootOf('g1')).toBe('root')
    expect(f.depthOf('g1')).toBe(2)
  })

  it('I3.4 无孤儿：父不存在 ⇒ 标记 orphan 且 assertValid fail-loud（不静默挂根）', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'o1', parentId: 'ghost' })
    expect(f.orphans()).toContain('o1')
    // 不得静默挂根：orphan 不出现在根列表
    expect(f.enumerateRoots()).not.toContain('o1')
    const issues = f.validate()
    expect(issues.some((x) => x.invariant === 'I3.4' && x.nodeId === 'o1')).toBe(true)
    expect(() => f.assertValid()).toThrow(SubagentTreeError)
  })

  it('I3.4 愈合：父后到 ⇒ orphan 自动解除，不残留违反项', () => {
    const f = new SubagentForest()
    f.register({ id: 'o1', parentId: 'late_parent' })
    expect(f.orphans()).toContain('o1')
    f.register({ id: 'late_parent', parentId: null })
    expect(f.orphans()).not.toContain('o1')
    expect(f.depthOf('o1')).toBe(1)
    expect(() => f.assertValid()).not.toThrow()
  })
})

describe('E55 §5.5 层级可见性与控制力（下向·单向·限子树）', () => {
  const build = (): SubagentForest => {
    const f = new SubagentForest()
    f.register({ id: 'd0', parentId: null })
    f.register({ id: 'd1', parentId: 'd0' })
    f.register({ id: 'd2', parentId: 'd1' })
    f.register({ id: 'd3', parentId: 'd2' })
    f.register({ id: 'd4', parentId: 'd3' })
    f.register({ id: 'sib', parentId: 'd0' })
    return f
  }

  it('严格祖先（不含自身）：canControl := canObserve := isAncestorOf', () => {
    const f = build()
    expect(f.isAncestorOf('d0', 'd4')).toBe(true)
    expect(f.isAncestorOf('d0', 'd0')).toBe(false) // 不含自身
    expect(f.canControl('d2', 'd4')).toBe(true)
    expect(f.canObserve('d2', 'd4')).toBe(true)
    // 上向不可
    expect(f.canControl('d4', 'd2')).toBe(false)
    // 旁系不可
    expect(f.canControl('d1', 'sib')).toBe(false)
    expect(f.canControl('sib', 'd1')).toBe(false)
  })

  it('越权尝试（depth=4 控制/查阅 depth=2）⇒ fail-loud 拒绝 + 审计留痕', () => {
    const f = build()
    expect(() => f.assertCanControl('d4', 'd2')).toThrow(SubagentTreeError)
    expect(() => f.assertCanObserve('d4', 'd2')).toThrow(SubagentTreeError)
    const audit = f.auditLog()
    expect(audit).toHaveLength(2)
    expect(audit[0]).toMatchObject({ actor: 'd4', target: 'd2', allowed: false, action: 'control' })
    expect(audit[1]).toMatchObject({ actor: 'd4', target: 'd2', allowed: false, action: 'observe' })
  })

  it('合法控制（祖先→后代）不产生拒绝审计（allowed=true 留痕）', () => {
    const f = build()
    expect(() => f.assertCanControl('d0', 'd3')).not.toThrow()
    const audit = f.auditLog()
    expect(audit).toHaveLength(1)
    expect(audit[0]).toMatchObject({ actor: 'd0', target: 'd3', allowed: true })
  })
})

describe('E55 §5.6 信封自动注入（宿主算，agent 零填写）', () => {
  it('injectEnvelope 由 parentId 链派生 depth/rootId/ancestors', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    f.register({ id: 'g1', parentId: 'c1' })
    expect(f.injectEnvelope('g1')).toEqual({
      id: 'g1',
      parentId: 'c1',
      depth: 2,
      rootId: 'root',
      ancestors: ['root', 'c1']
    })
    // 纯函数入口（批次登记：一次给全量边）
    expect(deriveEnvelope({ id: 'g1', parentId: 'c1' }, f.toDoc())).toEqual({
      id: 'g1',
      parentId: 'c1',
      depth: 2,
      rootId: 'root',
      ancestors: ['root', 'c1']
    })
  })
})

describe('E55 §4.2 契约升级（depth/rootId/ancestors + 派生 kind）', () => {
  it('toSessionRingNode：kind 为 depth==0 ? main : child 的派生便捷字段', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    expect(f.toSessionRingNode('root')).toMatchObject({ depth: 0, rootId: 'root', ancestors: [], kind: 'main' })
    expect(f.toSessionRingNode('c1')).toMatchObject({ depth: 1, rootId: 'root', ancestors: ['root'], kind: 'child' })
  })

  it('toDelegationLayered：按 depth 分层的子树（不再只一层）', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    f.register({ id: 'c2', parentId: 'root' })
    f.register({ id: 'g1', parentId: 'c1' })
    const layered = f.toDelegationLayered('root')
    expect(layered.byDepth[0].map((n) => n.id)).toEqual(['root'])
    expect(layered.byDepth[1].map((n) => n.id)).toEqual(['c1', 'c2'])
    expect(layered.byDepth[2].map((n) => n.id)).toEqual(['g1'])
    expect(layered.totalCount).toBe(4)
  })
})

describe('E55 冻结契约形状（toDoc 只读消费 subagent_tree.schema.json）', () => {
  it('toDoc 满足必填字段 nodes/visibility；节点含派生字段；visibility 常量', () => {
    const f = new SubagentForest()
    f.register({ id: 'root', parentId: null })
    f.register({ id: 'c1', parentId: 'root' })
    const doc = f.toDoc()
    expect(doc.visibility).toEqual({ downward: true, upward: false, sibling: false })
    expect(doc.rootIds).toEqual(['root'])
    for (const n of doc.nodes) {
      expect(typeof n.id).toBe('string')
      expect(typeof n.depth).toBe('number')
      expect(typeof n.rootId).toBe('string')
      expect(Array.isArray(n.ancestors)).toBe(true)
      expect(Array.isArray(n.children)).toBe(true)
    }
    // buildForestDoc 纯函数入口（批次登记）
    const doc2 = buildForestDoc([
      { id: 'root', parentId: null },
      { id: 'c1', parentId: 'root' }
    ])
    expect(doc2.rootIds).toEqual(['root'])
    expect(doc2.nodes.find((n) => n.id === 'c1')?.depth).toBe(1)
  })

  it('InMemorySubagentForest 别名等价（消费侧统一入口）', () => {
    const f = new InMemorySubagentForest()
    f.register({ id: 'root', parentId: null })
    expect(f.enumerateRoots()).toEqual(['root'])
  })
})
