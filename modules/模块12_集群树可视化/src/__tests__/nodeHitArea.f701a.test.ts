/**
 * F701-a W2：集群树节点 hit-area（NodeWrap 0×0）修复的纯函数几何测试。
 *
 * 背景：`[data-cluster-node]`（`NodeWrap`）改造前 width/height = 0 ⇒ `getBoundingClientRect()` 0×0，
 * 真实指针只能命中绝对定位子 SVG 的已绘制面。修复给 NodeWrap 一个覆盖已绘制立方体 + padding
 * 的透明 hit box；本文件钉住 `nodeHitBoxOf` 的几何契约（可审查复算）。
 *
 * 真实指针 / ownRect 现场取证由 lead 统一做（CDP）；jsdom 无布局，不做 DOM rect 断言。
 */
import { describe, expect, it } from 'vitest'

import { CUBE_DRAW_SCALE } from '../view/CubeNode'
import { nodeHitBoxOf } from '../view/ClusterTreeCanvas'

describe('F701-a W2 nodeHitBoxOf：透明 hit box 覆盖已绘制立方体且锚点可复算', () => {
  const X = 137
  const Y = 411
  const WORLD_L = 22
  const L = WORLD_L * CUBE_DRAW_SCALE
  const box = nodeHitBoxOf({ x: X, y: Y, worldL: WORLD_L })

  it('尺寸为正（修复点：NodeWrap 不再是 0×0）', () => {
    expect(box.width).toBeGreaterThan(0)
    expect(box.height).toBeGreaterThan(0)
  })

  it('底边 = y + 0.53L（接地底 + 0.03L），水平中心 = x，锚点偏移可复算', () => {
    const bottom = box.top + box.height
    expect(bottom).toBeCloseTo(Y + (0.5 + 0.03) * L, 6)
    expect(box.left + box.width / 2).toBeCloseTo(X, 6)
    expect(box.anchorLeft).toBeCloseTo(box.width / 2, 6)
    expect(box.anchorTop).toBeCloseTo(Y - box.top, 6)
  })

  it('box 完整覆盖已绘制极值 x ± 0.866L / y ∈ [-1.5L, +0.5L]（跟随绘制范围，不上下偏）', () => {
    expect(box.left).toBeLessThanOrEqual(X - 0.866 * L)
    expect(box.left + box.width).toBeGreaterThanOrEqual(X + 0.866 * L)
    expect(box.top).toBeLessThanOrEqual(Y - 1.5 * L)
    expect(box.top + box.height).toBeGreaterThanOrEqual(Y + 0.5 * L)
    // 箱体中心必须落在立方体可见中心（y - 0.5L），不能相对可见立方体上偏/下偏。
    expect(box.top + box.height / 2).toBeCloseTo(Y - 0.5 * L, 6)
  })

  it('随 worldL 单调增', () => {
    const small = nodeHitBoxOf({ x: X, y: Y, worldL: 10 })
    const large = nodeHitBoxOf({ x: X, y: Y, worldL: 30 })
    expect(large.width).toBeGreaterThan(small.width)
    expect(large.height).toBeGreaterThan(small.height)
  })

  it('反事实：修复前 NodeWrap width=0/height=0 ⇒ 同一「>0」判据为红', () => {
    // 修复前 NodeWrap 样式为 width:0; height:0（R17 实测 ownRect 0×0）。
    // 用与当前实现同构的「width>0 && height>0」判据回放旧状态 ⇒ 必为 false（判据可红）。
    const brokenWidth = 0
    const brokenHeight = 0
    expect(brokenWidth > 0 && brokenHeight > 0).toBe(false)
    // 当前实现必须越过该判据（若 nodeHitBoxOf 退回 0，此断言即失败）。
    expect(box.width > 0 && box.height > 0).toBe(true)
  })
})
