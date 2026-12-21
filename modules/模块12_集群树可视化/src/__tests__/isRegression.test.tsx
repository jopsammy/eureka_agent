/**
 * F701-a-IS · IS-7 回归（真实实现）：master OFF 逐字旧 DOM vs master ON 增量路径的结构 parity。
 *
 * 判据：
 * - **RF-G0**：master ON 时必须出现 `data-is-incremental="on"` 锚点（开关真的生效）；BAD（OFF）⇒ 缺失 ⇒ 红。
 * - **G1 parity**：同一场景下 OFF 与 ON 的 **结构性 DOM 锚点**（节点/边/标签/相机/aria）完全一致。
 *   反事实（GREEN 侧自检）：把其中一帧换成不同状态后快照必须不同 ⇒ 比较不是恒真。
 *
 * 边界：只比结构锚点，不比 style/computed 视觉；截图基线不在本测试（无浏览器）。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isProbeReset } from '../domain/structureState'
import { ClusterTreeCanvas } from '../view/ClusterTreeCanvas'

const BAD = process.env.IS_IMPL === 'bad'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' }
]

const vmWith = (states: Record<string, string>): ClusterTreeVM =>
  buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: (id) => (states[id] ?? 'running') as never })

const sceneOf = (vm: ClusterTreeVM) => {
  const iso = layoutClusterIso(vm, { baseL: 26 })
  return { iso, points: new Map(iso.nodes.map((point) => [point.id, point])), layout: layoutClusterTree(vm) }
}

const canvasOf = (vm: ClusterTreeVM, scene: ReturnType<typeof sceneOf>): ReactElement => (
  <ClusterTreeCanvas
    vm={vm}
    layout={scene.layout}
    iso={scene.iso}
    points={scene.points}
    onActivate={() => undefined}
    confirmId={null}
    onRequestConfirm={() => undefined}
    onCloseConfirm={() => undefined}
  />
)

interface DomSnapshot {
  nodes: Record<string, string>
  rails: Record<string, string>
  labels: string[]
  camera: string
  aria: string[]
}

const snapshotOf = (host: HTMLElement): DomSnapshot => {
  const nodes: Record<string, string> = {}
  for (const el of Array.from(host.querySelectorAll('[data-cluster-node]'))) {
    const id = el.getAttribute('data-cluster-node') ?? ''
    nodes[id] = [
      el.getAttribute('data-cluster-state'),
      el.getAttribute('data-cluster-bucket'),
      el.getAttribute('data-cluster-terminated'),
      el.getAttribute('data-cluster-depth'),
      el.getAttribute('data-cluster-role')
    ].join('|')
  }
  const rails: Record<string, string> = {}
  for (const el of Array.from(host.querySelectorAll('[data-cluster-rail]'))) {
    const id = el.getAttribute('data-cluster-rail') ?? ''
    rails[id] = [el.getAttribute('d'), el.getAttribute('data-cluster-rail-state')].join('|')
  }
  const labels = Array.from(host.querySelectorAll('[data-label]'))
    .map((el) => el.getAttribute('data-label') ?? '')
    .sort()
  const cam = host.querySelector('[data-cluster-iso-stage="true"]')
  const camera = [
    cam?.getAttribute('data-camera-k'),
    cam?.getAttribute('data-camera-tx'),
    cam?.getAttribute('data-camera-ty'),
    cam?.getAttribute('data-camera-focus')
  ].join('|')
  const aria = Array.from(host.querySelectorAll('[role],[aria-label]'))
    .map((el) => `${el.getAttribute('role') ?? ''}:${el.getAttribute('aria-label') ?? ''}`)
    .sort()
  return { nodes, rails, labels, camera, aria }
}

let host: HTMLDivElement
let root: Root

const setFlags = (incremental: boolean): void => {
  const g = globalThis as unknown as Record<string, unknown>
  g.__eureka_is_incremental = incremental
  g.__eureka_is_probe = incremental
  g.__eureka_r13_nplus = false
}

const mountFresh = (element: ReactElement): HTMLElement => {
  act(() => root.unmount())
  host.remove()
  host = document.createElement('div')
  document.body.appendChild(host)
  root = createRoot(host)
  act(() => root.render(element))
  return host
}

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  isProbeReset()
  host = document.createElement('div')
  document.body.appendChild(host)
  root = createRoot(host)
})

afterEach(() => {
  act(() => root.unmount())
  host.remove()
  document.body.innerHTML = ''
  isProbeReset()
})

describe('IS-7 回归：master OFF / ON parity', () => {
  it('RF-G0 master 开关生效锚点：ON 时 data-is-incremental=on（OFF 不得出现）', () => {
    const vm = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm)

    setFlags(false)
    const offHost = mountFresh(canvasOf(vm, scene))
    expect(offHost.querySelector('[data-cluster-iso-stage="true"]')?.getAttribute('data-is-incremental')).toBeNull()

    setFlags(!BAD)
    const onHost = mountFresh(canvasOf(vm, scene))
    expect(onHost.querySelector('[data-cluster-iso-stage="true"]')?.getAttribute('data-is-incremental')).toBe('on')
  })

  it('G1 parity：同场景 OFF vs ON 的结构锚点完全一致（含反事实区分力自检）', () => {
    const vm = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm)

    setFlags(false)
    const offSnapshot = snapshotOf(mountFresh(canvasOf(vm, scene)))

    setFlags(true)
    const onSnapshot = snapshotOf(mountFresh(canvasOf(vm, scene)))

    expect(Object.keys(offSnapshot.nodes).length).toBe(3)
    expect(Object.keys(offSnapshot.rails).length).toBe(2)
    expect(onSnapshot).toEqual(offSnapshot)

    // 反事实（证明比较有区分力，不是恒真）：换一个状态后快照必须不同。
    const vmChanged = vmWith({ root: 'running', child_a: 'failed', child_b: 'running' })
    const changed = snapshotOf(mountFresh(canvasOf(vmChanged, scene)))
    expect(changed).not.toEqual(offSnapshot)
  })
})
