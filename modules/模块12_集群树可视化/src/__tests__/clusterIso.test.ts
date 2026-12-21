import { describe, expect, it } from 'vitest'

import { layoutClusterIso, ISO_LABEL_HEIGHT } from '../domain/clusterIso'
import { buildClusterTree } from '../domain/clusterTree'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'w1', parentId: 'root', displayName: '工作包甲' },
  { id: 'w1a', parentId: 'w1', displayName: '甲一' },
  { id: 'w1b', parentId: 'w1', displayName: '甲二' },
  { id: 'w1c', parentId: 'w1', displayName: '甲三' },
  { id: 'w2', parentId: 'root', displayName: '工作包乙' },
  { id: 'w2a', parentId: 'w2', displayName: '乙一' },
  { id: 'w2b', parentId: 'w2', displayName: '乙二' },
  { id: 'w3', parentId: 'root', displayName: '工作包丙' },
  { id: 'w3a', parentId: 'w3', displayName: '丙一' },
  { id: 'w3b', parentId: 'w3', displayName: '丙二' },
  { id: 'w4', parentId: 'root', displayName: '工作包丁' }
]

const vm = buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: () => 'running' })

const overlap = (
  a: { x: number; y: number; w: number; h: number },
  b: { x: number; y: number; w: number; h: number }
): boolean => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y

describe('f27 clusterIso：等轴测布局 + 标签碰撞求解', () => {
  it('12 节点：根在底部、层级向上、先序左右铺开、标签互不重叠且不越界（V10.3 口径）', () => {
    const iso = layoutClusterIso(vm)
    expect(iso.nodes.length).toBe(12)
    const root = iso.nodes.find((point) => point.id === 'root')
    const depth1 = iso.nodes.filter((point) => point.depth === 1)
    expect(root).toBeDefined()
    expect(depth1.length).toBe(4)
    // V10.3：y = -depth*gap（根 0，深度越大越靠上）。
    expect(root!.y).toBeGreaterThan(Math.max(...depth1.map((point) => point.y)))
    // 先序水平铺开：根位于兄弟中点；兄弟必须向左右两侧展开，而不是单列。
    expect(Math.min(...depth1.map((point) => point.x))).toBeLessThan(root!.x)
    expect(Math.max(...depth1.map((point) => point.x))).toBeGreaterThan(root!.x)
    expect(new Set(depth1.map((point) => Math.round(point.x))).size).toBe(depth1.length)

    // 世界边长（样张 `worldL`：根 1.28L / 深度 1 1.07L / 其余 1L）。
    expect(root!.worldL).toBeCloseTo(26 * 1.28, 5)
    expect(depth1[0].worldL).toBeCloseTo(26 * 1.07, 5)
    expect(iso.nodes.find((point) => point.depth === 2)!.worldL).toBeCloseTo(26, 5)

    const labelled = iso.nodes.filter((point) => point.labelWidth > 0)
    expect(labelled.length).toBe(11)
    for (let i = 0; i < labelled.length; i += 1) {
      const a = labelled[i]
      const boxA = { x: a.labelX, y: a.labelY, w: a.labelWidth, h: ISO_LABEL_HEIGHT }
      expect(boxA.x, `label ${a.id} left`).toBeGreaterThanOrEqual(iso.bounds.minX)
      expect(boxA.x + boxA.w, `label ${a.id} right`).toBeLessThanOrEqual(iso.bounds.maxX)
      expect(boxA.y, `label ${a.id} top`).toBeGreaterThanOrEqual(iso.bounds.minY)
      expect(boxA.y + boxA.h, `label ${a.id} bottom`).toBeLessThanOrEqual(iso.bounds.maxY)
      for (let j = i + 1; j < labelled.length; j += 1) {
        const b = labelled[j]
        const boxB = { x: b.labelX, y: b.labelY, w: b.labelWidth, h: ISO_LABEL_HEIGHT }
        expect(overlap(boxA, boxB), `label overlap ${a.id} / ${b.id}`).toBe(false)
      }
    }
  })

  it('纯函数：同输入同输出（可复算）', () => {
    const a = layoutClusterIso(vm)
    const b = layoutClusterIso(vm)
    expect(JSON.stringify(a)).toBe(JSON.stringify(b))
  })

  it('红先证：标签碰撞判据可红（反事实重叠 → AssertionError）', () => {
    const iso = layoutClusterIso(vm)
    const labelled = iso.nodes.filter((point) => point.labelWidth > 0)
    const a = labelled[0]
    const b = labelled[1]
    const boxA = { x: a.labelX, y: a.labelY, w: a.labelWidth, h: ISO_LABEL_HEIGHT }
    const boxB = { x: b.labelX, y: b.labelY, w: b.labelWidth, h: ISO_LABEL_HEIGHT }
    expect(overlap(boxA, boxB)).toBe(false)
    expect(() => expect(overlap(boxA, boxB)).toBe(true)).toThrow()
  })
})
