/**
 * CP-V ③-05（2026-11-02 r3 实现批）· 红先证 + 回归。
 *
 * 覆盖：
 * 1. ③-05 真实节点入场：`REAL_FADE_IN_MS=120`、`0%` keyframe `opacity >= 0.6`
 *    （jsdom + styled-components CSSOM；**离线单元/DOM/CSSOM 层证据，非 live**）。
 *
 * r4 变更（2026-11-02 人类裁定 A）：本文件原 ③-01 入口 chip 呼吸断言已删除——
 * ③-01 实现面改为**根立方体**（见 `cpvRootBreathing.r4.test.tsx`）；
 * 入口 chip 呼吸恢复为唯一由 `clusterActivity` 驱动，不再有入口呼吸锚。
 *
 * 纪律：本文件为 RED→GREEN 判据；RED 侧先于实现运行并留存异常原文。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '../domain/clusterTree'
import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import { ClusterTreeCanvas } from '../view/ClusterTreeCanvas'

const NODES_BASE = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'session_child_1', parentId: 'root', displayName: '子会话一' }
]

const NODES_WITH_NEW = [...NODES_BASE, { id: 'session_child_2', parentId: 'root', displayName: '子会话二' }]

const buildScene = (nodes: typeof NODES_BASE): {
  vm: ReturnType<typeof buildClusterTree>
  layout: ReturnType<typeof layoutClusterTree>
  iso: ReturnType<typeof layoutClusterIso>
  points: Map<string, ClusterIsoPoint>
} => {
  const vm = buildClusterTree({ rootId: 'root', nodes, stateOf: () => 'running' })
  const iso = layoutClusterIso(vm, { baseL: 26 })
  const layout = layoutClusterTree(vm)
  return { vm, layout, iso, points: new Map(iso.nodes.map((point) => [point.id, point])) }
}

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

/** 汇总所有可读 styleSheet 的规则文本（styled-components 注入 <style>）。 */
const allRuleTexts = (): string[] => {
  const texts: string[] = []
  for (const sheet of Array.from(document.styleSheets)) {
    try {
      for (const rule of Array.from(sheet.cssRules)) texts.push(rule.cssText)
    } catch {
      // 跨源/不可读表跳过（jsdom 下不会出现）。
    }
  }
  return texts
}

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
})

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

const sceneElement = (nodes: typeof NODES_BASE): ReactElement => {
  const { vm, layout, iso, points } = buildScene(nodes)
  return (
    <ClusterTreeCanvas
      vm={vm}
      layout={layout}
      iso={iso}
      points={points}
      onActivate={() => undefined}
      confirmId={null}
      onRequestConfirm={() => undefined}
      onCloseConfirm={() => undefined}
    />
  )
}

describe('CP-V ③-05 真实节点淡入 120ms / 首帧 opacity ≥ 0.6', () => {
  it('新增节点 svg 的 computed animation = 120ms，且 keyframes 0% opacity ≥ 0.6', () => {
    // 首帧不标记（既有节点不整树一起动）：先渲染基线，再渲染新增节点。
    render(sceneElement(NODES_BASE))
    render(sceneElement(NODES_WITH_NEW))

    const node = container.querySelector('[data-cluster-node="session_child_2"]')
    expect(node).not.toBeNull()
    // 器械自检：目标锚点命中 + growth 标记存在（观测动作确实发生）。
    expect(container.querySelectorAll('[data-cluster-node]').length).toBe(3)
    expect(node?.getAttribute('data-cluster-growth')).toBe('1')

    const svg = node?.querySelector('svg')
    expect(svg).not.toBeNull()

    const animation = window.getComputedStyle(svg as SVGElement).animation
    // 判据：时长 120ms。
    expect(animation).toContain('120ms')
    expect(animation).not.toContain('700ms')
    // 反事实（红先在 GREEN 侧复验一次）：120ms 断言对 700ms 会失败。
    mustThrowAssertion(() => expect('sc-keyframes-x 700ms ease-out 1 both').toContain('120ms'))

    // 判据：keyframes 首帧 opacity ≥ 0.6（防 120ms 视觉空洞）。
    const name = animation.trim().split(/\s+/)[0]
    const keyframes = allRuleTexts().find((text) => text.startsWith(`@keyframes ${name}`))
    expect(keyframes).toBeTruthy()
    const first = keyframes?.match(/0%\s*\{\s*opacity:\s*([0-9.]+)/)
    expect(first).toBeTruthy()
    const firstOpacity = Number(first?.[1])
    expect(Number.isFinite(firstOpacity)).toBe(true)
    expect(firstOpacity).toBeGreaterThanOrEqual(0.6)
    mustThrowAssertion(() => expect(0).toBeGreaterThanOrEqual(0.6))

    // add-only 机判锚：canvas 根声明淡入时长（与 CSS 常量同源）。
    expect(container.querySelector('[data-cluster-fade-ms="120"]')).not.toBeNull()

    // 器械自检证据（观测动作确实发生）：DOM 命中数 + CSSOM 规则命中。
    console.log(
      '[R3-SELFCHECK]',
      JSON.stringify({
        nodeAnchors: container.querySelectorAll('[data-cluster-node]').length,
        targetNodeHit: container.querySelectorAll('[data-cluster-node="session_child_2"]').length,
        growthMarkHit: container.querySelectorAll('[data-cluster-node="session_child_2"][data-cluster-growth="1"]').length,
        fadeAnchorHit: container.querySelectorAll('[data-cluster-fade-ms="120"]').length,
        keyframesRuleHit: keyframes ? 1 : 0,
        styleSheetRuleCount: allRuleTexts().length,
        resolvedAnimation: animation,
        firstFrameOpacity: firstOpacity
      })
    )
  })
})
