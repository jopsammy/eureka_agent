/**
 * F34-R13 叶 D 最小单测：宿主/面板的 N++ 稳定化判据（`__eureka_r13_nplus`）。
 *
 * 覆盖（红先证：先证明「朴素做法 / 只比结构键」会产生错误结论，再证明本判据成立）：
 * 1) `reuseEqualClusterNodes` 复用后 `structuralKey` 不变（状态-only 不破布局键）；
 *    RED：整值签名（JSON）在状态变化时不同 ⇒ structuralKey 的相等不是恒真。
 * 2) `stateKeyOf` 对节点状态变化敏感；
 *    RED：只比 structuralKey 的比较器会把状态变化误判为「无变化」。
 * 3) `r13PanelPropsEqual`：值相等但对象不同 ⇒ true（跳过不必要 re-render）；
 *    RED：朴素引用比较器（`prev.vm === next.vm`）在同样输入上返回 false。
 * 4) 语义安全：只变 `arbitration`（不在 structuralKey/stateKey 覆盖面）⇒ 必须判「变化」。
 * 5) 其它 props（layout / actions / onSelectedChange）引用变化 ⇒ 判「变化」。
 */
import { describe, expect, it } from 'vitest'

import type { ArbitrationOverlay } from '../domain/arbitration'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { reuseEqualClusterNodes, stateKeyOf, structuralKeyOf } from '../domain/structureState'
import type { ClusterTreePanelProps } from '../view/ClusterTreePanel'
import { cachedStateKeyOf, cachedStructuralKeyOf, clusterTreeValueEqual, r13PanelPropsEqual } from '../view/r13PanelMemo'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' },
  { id: 'child_a_1', parentId: 'child_a', displayName: '孙会话 A1' }
]

const DEFAULTS: Record<string, string> = {
  root: 'running',
  child_a: 'running',
  child_b: 'succeeded',
  child_a_1: 'running'
}

const vmOf = (
  overrides: Record<string, string> = {},
  arbitrationOf?: (id: string) => ArbitrationOverlay | undefined | null
): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: NODES,
    stateOf: (id) => (overrides[id] ?? DEFAULTS[id] ?? 'unknown') as never,
    arbitrationOf
  })

/** Panel props 最小合法面（layout 显式传入，便于比较引用）。 */
const propsOf = (vm: ClusterTreeVM, layout = layoutClusterTree(vm)): ClusterTreePanelProps => ({ vm, layout })

describe('R13 叶 D：vm 复用与结构键', () => {
  it('reuseEqualClusterNodes 后 structuralKey 不变、未变节点对象引用复用', () => {
    const base = vmOf()
    const stateOnly = vmOf({ child_a: 'succeeded' })

    // 前置：只有状态变化 ⇒ 结构键相等。
    expect(structuralKeyOf(base)).toBe(structuralKeyOf(stateOnly))
    // RED：整值签名随状态变化而不同 ⇒ 结构键相等不是「输入没变」的恒真结论。
    expect(JSON.stringify(base)).not.toBe(JSON.stringify(stateOnly))

    const reused = reuseEqualClusterNodes(base, stateOnly)
    // GREEN：复用不破坏结构键；状态键如实跟随新值。
    expect(structuralKeyOf(reused)).toBe(structuralKeyOf(stateOnly))
    expect(stateKeyOf(reused)).toBe(stateKeyOf(stateOnly))
    // 未变化节点保持旧引用（状态-only 复用）。
    expect(reused.nodes.child_b).toBe(base.nodes.child_b)
    expect(reused.nodes.root).toBe(base.nodes.root)
    // 变化节点换新对象（语义不丢）。
    expect(reused.nodes.child_a).not.toBe(base.nodes.child_a)
    expect(reused.nodes.child_a.state).toBe('succeeded')
  })

  it('cachedStructuralKeyOf / cachedStateKeyOf 与直接计算一致（缓存不改变口径）', () => {
    const vm = vmOf()
    expect(cachedStructuralKeyOf(vm)).toBe(structuralKeyOf(vm))
    expect(cachedStructuralKeyOf(vm)).toBe(structuralKeyOf(vm))
    expect(cachedStateKeyOf(vm)).toBe(stateKeyOf(vm))
  })
})

describe('R13 叶 D：r13PanelPropsEqual 判据', () => {
  it('状态变化 ⇒ 判「变化」（stateKey 有区分力）', () => {
    const before = vmOf()
    const after = vmOf({ child_a: 'succeeded' })
    // RED：只比结构键会把这次状态变化误判为「无变化」。
    expect(cachedStructuralKeyOf(before)).toBe(cachedStructuralKeyOf(after))
    // GREEN：stateKey 变化 ⇒ 必须重渲染。
    expect(cachedStateKeyOf(before)).not.toBe(cachedStateKeyOf(after))

    const layout = layoutClusterTree(before)
    expect(r13PanelPropsEqual(propsOf(before, layout), propsOf(after, layout))).toBe(false)
  })

  it('值相等但对象不同 ⇒ 判「相同」（跳过不必要 re-render）', () => {
    const first = vmOf()
    const rebuilt = vmOf()
    expect(rebuilt).not.toBe(first)
    expect(clusterTreeValueEqual(first, rebuilt)).toBe(true)

    const layout = layoutClusterTree(first)
    // RED：朴素引用比较器对「同值不同对象」返回 false（判为变化）。
    const naiveEqual = (p: ClusterTreePanelProps, n: ClusterTreePanelProps): boolean =>
      p.vm === n.vm && p.layout === n.layout
    expect(naiveEqual(propsOf(first, layout), propsOf(rebuilt, layout))).toBe(false)
    // GREEN：值判据返回 true。
    expect(r13PanelPropsEqual(propsOf(first, layout), propsOf(rebuilt, layout))).toBe(true)
  })

  it('arbitration-only 变化 ⇒ 判「变化」（结构键/状态键未覆盖的面不得被跳过）', () => {
    const without = vmOf()
    const withArbitration = vmOf({}, (id) =>
      id === 'child_b' ? { status: 'arbitrating', updatedAtMs: 1_700_000_000_000 } : null
    )
    // 前置：结构键/状态键都看不出来（这正是必须做全字段值比较的原因）。
    expect(structuralKeyOf(without)).toBe(structuralKeyOf(withArbitration))
    expect(stateKeyOf(without)).toBe(stateKeyOf(withArbitration))

    const layout = layoutClusterTree(without)
    expect(r13PanelPropsEqual(propsOf(without, layout), propsOf(withArbitration, layout))).toBe(false)
  })

  it('layout / actions / onSelectedChange 引用变化 ⇒ 判「变化」', () => {
    const vm = vmOf()
    const layoutA = layoutClusterTree(vm)
    const layoutB = layoutClusterTree(vm)
    expect(r13PanelPropsEqual(propsOf(vm, layoutA), propsOf(vm, layoutB))).toBe(false)

    const noop = (): void => undefined
    const base = propsOf(vm, layoutA)
    const otherActions = {
      terminateNode: () => Promise.resolve({ ok: true })
    } as unknown as NonNullable<ClusterTreePanelProps['actions']>
    expect(r13PanelPropsEqual(base, { ...base, actions: otherActions })).toBe(false)
    expect(r13PanelPropsEqual(base, { ...base, onSelectedChange: noop })).toBe(false)
  })

  it('同值同引用 ⇒ 判「相同」', () => {
    const vm = vmOf()
    const props = propsOf(vm)
    expect(r13PanelPropsEqual(props, props)).toBe(true)
    expect(r13PanelPropsEqual(props, { ...props })).toBe(true)
  })
})
