/**
 * f27 R5 第二批 2A / L3（2026-10-24）：环境底噪常驻 + `--alive` 连续量。
 *
 * 契约真相源：
 * - `test_reports/f27/r5/ux_fix/FIX_SPEC2.md` §A-13 / §C.6；
 * - `.trae/documents/20261024_模块0_f27R5第二批详情与交互修复.md` 第三章 L3。
 *
 * 判据：
 * 1. current 场景 + running ⇒ `[data-alive="1"]`、20 `[data-bg-particle]`、3 `[data-bg-line]`、
 *    `data-bg="live"`；
 * 2. 全 completed（语义静止）⇒ `[data-alive="0.25"]`，底噪仍 20 粒（不得因 0 running 消失）；
 * 3. 背景层 opacity 由 `var(--alive)` 驱动且 `transition` 含 900ms（> 0，平滑）；
 * 4. reduced-motion ⇒ 无粒子、`data-bg="idle"`、data-alive 0；
 * 5. 语义流粒子（flow dot）只在 running 时存在——stopped 不得伪造活动。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言锚点命中 > 0；附反事实断言。
 */
import { page } from '@vitest/browser/context'
import { cleanup, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const makeTree = (stateOf: (id: string) => SubagentState): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' },
      { id: 'w2', parentId: 'root', displayName: '工作包乙' }
    ],
    stateOf
  })

const runningTree = (): ClusterTreeVM =>
  makeTree((id) => (id === 'root' || id === 'w1' ? 'running' : 'succeeded'))

/** 全 completed：无 running ⇒ 语义动效静止，但环境底噪仍常驻。 */
const settledTree = (): ClusterTreeVM => makeTree(() => 'succeeded')

const renderPanel = (vm: ClusterTreeVM) => {
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} />)
  const stage = document.querySelector('[data-cluster-iso-stage="true"]')
  expect(stage, '自检：等轴测 stage 锚点命中 > 0').not.toBeNull()
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return { vm, layout, stage: stage as HTMLElement, ...view }
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

/** `prefers-reduced-motion` 注入（renderer-browser provider 下 emulateMedia 不保证可用）。 */
const reducedRestores: (() => void)[] = []
const injectReducedMotion = (): void => {
  const original = window.matchMedia
  window.matchMedia = ((query: string) =>
    ({
      matches: /prefers-reduced-motion:\s*reduce/.test(query),
      media: query,
      onchange: null,
      addListener: () => undefined,
      removeListener: () => undefined,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      dispatchEvent: () => false
    }) as unknown as MediaQueryList) as unknown as typeof window.matchMedia
  reducedRestores.push(() => {
    window.matchMedia = original
  })
}

const durationMsOf = (value: string): number => {
  const trimmed = value.trim()
  if (trimmed.endsWith('ms')) return Number.parseFloat(trimmed)
  if (trimmed.endsWith('s')) return Number.parseFloat(trimmed) * 1000
  return Number.parseFloat(trimmed)
}

const opacityTransitionMsOf = (element: Element): number => {
  const style = getComputedStyle(element)
  const properties = style.transitionProperty.split(',').map((item) => item.trim())
  const durations = style.transitionDuration.split(',').map((item) => durationMsOf(item))
  return properties.reduce((max, property, index) => {
    if (property !== 'opacity' && property !== 'all') return max
    return Math.max(max, durations[index] ?? durations[0] ?? 0)
  }, 0)
}

beforeEach(async () => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
  delete document.body.dataset.scene
  await page.viewport(1280, 900)
})

afterEach(async () => {
  cleanup()
  while (reducedRestores.length) reducedRestores.pop()?.()
  delete document.body.dataset.fs
  delete document.body.dataset.scene
  delete document.body.dataset.motionActive
  delete document.body.dataset.motionBreathing
  delete document.body.dataset.motionFlow
  delete document.body.dataset.motionFlowDots
  delete document.body.dataset.idleStatic
  delete document.body.dataset.bg
  delete document.body.dataset.motionBgParticles
  await page.viewport(1280, 900)
})

describe('R5b-BG-01 running：alive=1 + 20 粒 + 3 线', () => {
  it('running ⇒ data-alive="1"、20 背景微立方、3 等高线、平滑 900ms', async () => {
    const { stage } = renderPanel(runningTree())

    await waitFor(() => expect(stage.getAttribute('data-alive'), 'running ⇒ alive=1').toBe('1'))
    expect(stage.getAttribute('data-bg'), 'current + 非 reduced ⇒ live').toBe('live')
    expect(qa('[data-bg-particle]').length, '背景 = 20 个微立方').toBe(20)
    expect(qa('[data-bg-line]').length, '背景 = 3 条等高线').toBe(3)
    expect(document.body.getAttribute('data-motion-active'), 'running 语义动效开启').toBe('1')

    const layer = q('[data-bg-layer]')
    expect(layer, '自检：背景层锚点命中 > 0').not.toBeNull()
    expect(getComputedStyle(layer as Element).opacity, 'running 时背景不透明度 = --alive = 1').toBe('1')
    const transitionMs = opacityTransitionMsOf(layer as Element)
    expect(transitionMs, '背景 opacity 过渡必须平滑（900ms / duration > 0）').toBeGreaterThan(0)
    expect(transitionMs, '背景 opacity 过渡 ≈ 900ms').toBeGreaterThanOrEqual(900)

    // 反事实：running 不得只剩 0.25 的弱底噪，也不得缺粒子。
    expect(() => expect(stage.getAttribute('data-alive')).toBe('0.25')).toThrow()
    expect(() => expect(qa('[data-bg-particle]').length).toBe(0)).toThrow()
  })
})

describe('R5b-BG-02 stopped：alive=0.25 且底噪仍在', () => {
  it('全 completed ⇒ data-alive="0.25"、20 粒仍在、flow-dot=0、motion-active=0', async () => {
    const { stage } = renderPanel(settledTree())

    await waitFor(() => expect(document.body.getAttribute('data-motion-active')).toBe('0'))
    expect(stage.getAttribute('data-alive'), '停止 ⇒ alive=0.25').toBe('0.25')
    expect(stage.getAttribute('data-bg'), '语义静止不影响环境底噪').toBe('live')
    expect(qa('[data-bg-particle]').length, 'stopped 仍保留 20 粒环境底噪').toBe(20)
    expect(qa('[data-bg-line]').length, 'stopped 仍保留 3 条等高线').toBe(3)
    expect(qa('[data-flow-dot]').length, 'F-C8-IDLE-STATIC-01：静止无语义流粒子').toBe(0)
    expect(document.body.getAttribute('data-motion-flow-dots'), 'body 侧 flow-dot 计数 = 0').toBe('0')
    expect(document.body.getAttribute('data-idle-static'), '语义动效静止').toBe('true')

    const layer = q('[data-bg-layer]')
    expect(layer, '自检：背景层锚点命中 > 0').not.toBeNull()
    expect(getComputedStyle(layer as Element).opacity, 'stopped 背景不透明度 = --alive = 0.25').toBe('0.25')

    // 反事实：stopped 若仍 alive=1（假活动）或把底噪清零，必抛。
    expect(() => expect(stage.getAttribute('data-alive')).toBe('1')).toThrow()
    expect(() => expect(qa('[data-bg-particle]').length).toBe(0)).toThrow()
    expect(() => expect(qa('[data-flow-dot]').length).toBeGreaterThan(0)).toThrow()
  })
})

describe('R5b-BG-03 reduced-motion：全关', () => {
  it('prefers-reduced-motion ⇒ data-bg="idle"、无粒子、无语义流、alive=0', async () => {
    injectReducedMotion()
    const { stage } = renderPanel(runningTree())

    await waitFor(() => expect(stage.getAttribute('data-bg'), 'reduced ⇒ idle').toBe('idle'))
    expect(stage.getAttribute('data-alive'), 'reduced ⇒ 无 alive 强度').toBe('0')
    expect(qa('[data-bg-particle]').length, 'F-C8-REDUCED-MOTION-01：reduced 不生成背景').toBe(0)
    expect(qa('[data-bg-line]').length, 'reduced 不生成等高线').toBe(0)
    expect(qa('[data-flow-dot]').length, 'reduced 不生成语义流粒子').toBe(0)
    expect(document.body.getAttribute('data-motion-bg-particles'), 'reduced 背景粒子计数 = 0').toBe('0')

    // 反事实：reduced 下若仍挂 BackgroundFx（粒子 > 0）必抛。
    expect(() => expect(qa('[data-bg-particle]').length).toBeGreaterThan(0)).toThrow()
    expect(() => expect(stage.getAttribute('data-bg')).toBe('live')).toThrow()
  })
})
