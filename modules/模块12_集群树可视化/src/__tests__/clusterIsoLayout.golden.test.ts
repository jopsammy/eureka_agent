// @vitest-environment node
/**
 * clusterIsoLayout 几何等价测试（PR #35 / #42 评审要求）。
 *
 * 背景：R9 扁平化后 `src/domain/clusterIsoLayout.ts` 原本委托给 `../../dist/index.js`
 * （R9 冻结基线，`.gitignore` 不入库）。Linux 移植时因仓库无 `dist/index.js`、`pnpm build`
 * 失败，把该委托改成纯 TS 实现（从 Windows 1.0.0-o 包内同一函数的冻结实现转写）。
 *
 * 本测试把「冻结实现」算出来的黄金值落到 `fixtures/clusterIsoLayout.golden.json`，断言
 * `src/domain/clusterIsoLayout.ts` 的 `layoutClusterIso(vm, options)` 与黄金值**逐点等价**：
 * 节点（id / depth / row / x / y / worldL）、标签（labelX / labelY / labelWidth）、
 * 全局 bounds / width / height / maxDepth / baseL / leafGap / depthGap。
 *
 * 黄金值来源：Windows 1.0.0-o 安装包 `resources/app.asar` 内
 * `out/renderer/assets/ClusterTreeTrigger-*.js` 的冻结 `layoutClusterIso`（minified）；
 * 5 组样例各跑一次落盘（2026-12-29）：默认 12 节点 / 深树（depth 3）/ baseL 22 + 选项覆盖 /
 * 60 节点链 `depthGap:1`（触发 24 次下移全失败 `chosen === null` 分支）/ 空 VM。
 * 不依赖 dist（dist 不入库）；测试纯函数、同输入同输出。
 */
import fs from 'node:fs'

import { describe, expect, it } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import { layoutClusterIso } from '../domain/clusterIsoLayout'

type GoldenNode = {
  id: string
  depth: number
  row: number
  x: number
  y: number
  worldL: number
  labelX: number
  labelY: number
  labelWidth: number
}
type GoldenLayout = {
  rootId: string
  maxDepth: number
  width: number
  height: number
  bounds: { minX: number; minY: number; maxX: number; maxY: number }
  baseL: number
  leafGap: number
  depthGap: number
  nodes: GoldenNode[]
}
type GoldenFile = Record<'default12' | 'deep' | 'baseL22_options' | 'fallback_null' | 'empty', GoldenLayout>

const GOLDEN = JSON.parse(
  fs.readFileSync(new URL('./fixtures/clusterIsoLayout.golden.json', import.meta.url), 'utf-8')
) as GoldenFile

const N12: Array<[string, string | null]> = [
  ['root', null],
  ['w1', 'root'],
  ['w1a', 'w1'],
  ['w1b', 'w1'],
  ['w1c', 'w1'],
  ['w2', 'root'],
  ['w2a', 'w2'],
  ['w2b', 'w2'],
  ['w3', 'root'],
  ['w3a', 'w3'],
  ['w3b', 'w3'],
  ['w4', 'root']
]
const DEEP: Array<[string, string | null]> = [
  ['root', null],
  ['a', 'root'],
  ['a1', 'a'],
  ['a1x', 'a1'],
  ['a1y', 'a1'],
  ['a2', 'a'],
  ['b', 'root'],
  ['b1', 'b'],
  ['b1x', 'b1'],
  ['b2', 'b']
]
const CHAIN: Array<[string, string | null]> = [['n0', null]]
for (let i = 1; i < 60; i += 1) CHAIN.push([`n${i}`, `n${i - 1}`])

const mk = (nodes: Array<[string, string | null]>) =>
  buildClusterTree({
    rootId: nodes[0][0],
    nodes: nodes.map(([id, parentId]) => ({ id, parentId, displayName: id })),
    stateOf: () => 'running'
  })

const emptyVm = { rootId: '', order: [], nodes: {} } as unknown as ReturnType<typeof mk>

const SAMPLES: Array<[keyof GoldenFile, ReturnType<typeof mk>, Record<string, unknown>]> = [
  ['default12', mk(N12), {}],
  ['deep', mk(DEEP), {}],
  ['baseL22_options', mk(N12), { baseL: 22, leafGap: 40, depthGap: 70, top: 10, left: -5 }],
  ['fallback_null', mk(CHAIN), { depthGap: 1 }],
  ['empty', emptyVm, {}]
]

describe('clusterIsoLayout 几何等价（冻结实现的黄金值 · 5 组样例）', () => {
  it.each(SAMPLES.map(([name]) => name))('%s：全局字段等价（rootId / maxDepth / width / height / bounds / baseL / leafGap / depthGap）', (name) => {
    const [, vm, opts] = SAMPLES.find(([n]) => n === name)!
    const iso = layoutClusterIso(vm, opts)
    const g = GOLDEN[name]
    expect(iso.rootId).toBe(g.rootId)
    expect(iso.maxDepth).toBe(g.maxDepth)
    expect(iso.width).toBeCloseTo(g.width, 6)
    expect(iso.height).toBeCloseTo(g.height, 6)
    expect(iso.bounds.minX).toBeCloseTo(g.bounds.minX, 6)
    expect(iso.bounds.minY).toBeCloseTo(g.bounds.minY, 6)
    expect(iso.bounds.maxX).toBeCloseTo(g.bounds.maxX, 6)
    expect(iso.bounds.maxY).toBeCloseTo(g.bounds.maxY, 6)
    expect(iso.baseL).toBeCloseTo(g.baseL, 6)
    expect(iso.leafGap).toBeCloseTo(g.leafGap, 6)
    expect(iso.depthGap).toBeCloseTo(g.depthGap, 6)
  })

  it.each(SAMPLES.map(([name]) => name))('%s：节点顺序与数量一致', (name) => {
    const [, vm, opts] = SAMPLES.find(([n]) => n === name)!
    const iso = layoutClusterIso(vm, opts)
    const g = GOLDEN[name]
    expect(iso.nodes.length).toBe(g.nodes.length)
    expect(iso.nodes.map((n) => n.id)).toEqual(g.nodes.map((n) => n.id))
  })

  it.each(SAMPLES.map(([name]) => name))('%s：每个节点几何值逐点等价（节点 + 标签 + worldL）', (name) => {
    const [, vm, opts] = SAMPLES.find(([n]) => n === name)!
    const iso = layoutClusterIso(vm, opts)
    const g = GOLDEN[name]
    for (let i = 0; i < g.nodes.length; i += 1) {
      const want = g.nodes[i]
      const got = iso.nodes[i]
      expect(got.id, `id@${i}`).toBe(want.id)
      expect(got.depth, `depth ${want.id}`).toBe(want.depth)
      expect(got.row, `row ${want.id}`).toBe(want.row)
      expect(got.x, `x ${want.id}`).toBeCloseTo(want.x, 6)
      expect(got.y, `y ${want.id}`).toBeCloseTo(want.y, 6)
      expect(got.worldL, `worldL ${want.id}`).toBeCloseTo(want.worldL, 6)
      expect(got.labelX, `labelX ${want.id}`).toBeCloseTo(want.labelX, 6)
      expect(got.labelY, `labelY ${want.id}`).toBeCloseTo(want.labelY, 6)
      expect(got.labelWidth, `labelWidth ${want.id}`).toBeCloseTo(want.labelWidth, 6)
    }
  })

  it('纯函数：同输入两次调用逐字段相同（无随机 / 时间源）', () => {
    const vm = mk(N12)
    const a = layoutClusterIso(vm)
    const b = layoutClusterIso(vm)
    expect(JSON.stringify(b)).toBe(JSON.stringify(a))
  })
})
