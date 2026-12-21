/**
 * f27 R5 第二批（2A / L2）chrome + 全屏标签上限 —— browser 组件测试（真实 Chromium headless）。
 *
 * 契约真相源：
 * - `test_reports/f27/r5/ux_fix/FIX_SPEC2.md` §C.1（顶部品牌 / 全屏文案 / 开始·回合·工具）、
 *   §C.2（全屏仅分支根 / 异常 / 选中 / hover，目标 ≤8；紧凑 0 常驻）、
 *   §C.5（治理 chip 恒显示，0 muted，dock 三族 + unknown，空族「无成员」）；
 * - 人类第二批 16 条：#3 / #4 / #6 / #7 / #16。
 *
 * 机测纪律（AGENTS.md §4.13 / §4.16）：单次 ≤5min；每案先断言目标锚点命中 > 0（器械自检）；
 * 反事实断言期望 `AssertionError`（红先证，判据非恒真）。
 *
 * 红先证（两跑制）：本文件先于实现落盘 → `l2_red_r5b.log` → 实现后全绿 → `l2_green_r5b.log`。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import { clusterFsSnapshot, toggleClusterFs } from '../ClusterTreeCanvas'
import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const CHILDREN = ['k0', 'k1', 'k2', 'k3', 'k4', 'k5'] as const

const FLAT_STATES: Record<string, SubagentState> = {
  root: 'running',
  k0: 'succeeded',
  k1: 'blocked',
  k2: 'succeeded',
  k3: 'failed',
  k4: 'running',
  k5: 'succeeded'
}

/** 6 个 depth1 子（扁平树；分支根 = 每个 root 子，含异常）。 */
const flatTree = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      ...CHILDREN.map((id) => ({ id, parentId: 'root', displayName: `子 ${id}` }))
    ],
    stateOf: (id) => FLAT_STATES[id]
  })

const renderPanel = (vm: ClusterTreeVM = flatTree()) => {
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} />)
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点锚点命中 > 0').toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))
const fullscreen = (): void => {
  const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
  expect(toggle, '自检：尺寸开关锚点命中 > 0').not.toBeNull()
  fireEvent.click(toggle as HTMLElement)
}

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
})

afterEach(async () => {
  cleanup()
  if (clusterFsSnapshot()) toggleClusterFs()
  delete document.body.dataset.fs
  delete document.body.dataset.statusFilter
  delete document.body.dataset.labelBudget
  delete document.body.dataset.labelCount
  delete document.body.dataset.labelForced
  delete document.body.dataset.labelOverflow
  await page.viewport(1280, 900)
})

describe('R5b-01 品牌 / 尺寸按钮文案与翻转', () => {
  it('品牌 = Eukaryon Control；尺寸按钮 全屏 → 紧凑，title 随态', async () => {
    renderPanel()
    const top = q<HTMLElement>('[data-cluster-topbar]')
    expect(top, '自检：顶栏锚点命中 > 0').not.toBeNull()
    expect(top?.textContent, 'R5 #7：品牌必须为 Eukaryon Control').toContain('Eukaryon Control')
    expect(top?.textContent, '不得停留在旧品牌 Eukaryon 单字').not.toMatch(/Eukaryon(?! Control)/)

    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    expect(toggle?.textContent?.trim(), '默认紧凑态按钮文案 = 全屏').toBe('全屏')
    expect(toggle?.getAttribute('data-cluster-fs-label'), '机判锚 = 全屏').toBe('全屏')
    expect(toggle?.getAttribute('title'), '全屏 title').toBe('进入全屏')

    fullscreen()
    await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))
    await waitFor(() => expect(toggle?.textContent?.trim(), '全屏态按钮文案 = 紧凑').toBe('紧凑'))
    expect(toggle?.getAttribute('data-cluster-fs-label')).toBe('紧凑')
    expect(toggle?.getAttribute('title'), '紧凑 title').toBe('回到紧凑浮窗')

    // 红先证（反事实）：旧文案「最大化」不得再出现
    expect(() => expect(toggle?.textContent?.trim()).toBe('最大化')).toThrow()
  })
})

describe('R5b-02 筛选标签 2 字 + title + 治理 chip 恒显示', () => {
  it('6 桶文案恰为 2 字集合，每桶/治理 chip 均有非空 title', () => {
    renderPanel()
    const buttons = qa('[data-status-count]') as HTMLElement[]
    expect(buttons.length, '自检：6 桶锚点命中 = 6').toBe(6)
    const labels = buttons.map((el) => el.querySelector('span')?.textContent ?? '')
    expect(labels, 'R5 #16：统一 2 字').toEqual(['运行', '阻塞', '完成', '终止', '请求', '未知'])
    for (const button of buttons) {
      expect(Array.from(button.querySelector('span')?.textContent ?? '').length, '每桶文案 = 2 字').toBe(2)
      expect((button.getAttribute('title') ?? '').length, '每桶 title 解释判据').toBeGreaterThan(0)
      expect(getComputedStyle(button).cursor, '每桶可点击（无死 hover）').toBe('pointer')
    }

    const chip = q<HTMLElement>('[data-cluster-gov-chip]')
    expect(chip, 'R5 #6：治理 0 也必须显示 chip').not.toBeNull()
    expect(chip?.textContent?.trim()).toBe('治理 0')
    expect(chip?.getAttribute('data-zero')).toBe('1')
    expect((chip?.getAttribute('title') ?? '').length, 'chip title 非空').toBeGreaterThan(0)
    expect(Number(getComputedStyle(chip as Element).opacity), '0 时 muted').toBeLessThan(1)

    // 红先证（反事实）：若标签仍是 3 字（旧实现），本断言必抛
    expect(() => expect(labels[0]).toBe('运行中')).toThrow()
    // 红先证（反事实）：若 0 时 chip 消失，本断言必抛
    expect(() => expect(chip).toBeNull()).toThrow()
  })
})

describe('R5b-03 全屏标签上限：6 个 depth1 子 ⇒ ≤8（本树 ≤6）且仅分支根/异常', () => {
  it('1600×980 全屏：标签 ≤6 且 ⊆ 分支根/异常；6 个分支根全部常驻', async () => {
    await page.viewport(1600, 980)
    renderPanel()
    expect(qa('[data-cluster-node]').length, '自检：7 节点已渲染').toBe(7)

    fullscreen()
    await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))
    await waitFor(() => expect(qa('[data-label]').length, '自检：全屏标签层确实渲染').toBeGreaterThan(0))

    const labels = qa('[data-label]')
    // 6 个 depth1 子 = 分支根；blocked/failed 也在其中（去重后仍 ≤6）。
    expect(labels.length, 'R5 #4：全屏标签 ≤8').toBeLessThanOrEqual(8)
    expect(labels.length, '6-child 扁平树：去重后 ≤6').toBeLessThanOrEqual(6)
    expect(Number(document.body.getAttribute('data-label-forced')), 'forced ≤8').toBeLessThanOrEqual(8)
    expect(Number(document.body.getAttribute('data-label-count')), 'data-label-count 真实').toBe(labels.length)

    const ids = labels.map((el) => el.getAttribute('data-label') as string)
    expect(ids.every((id) => (CHILDREN as readonly string[]).includes(id)), `仅分支根/异常：${ids.join(',')}`).toBe(
      true
    )
    for (const id of ids) {
      expect(qa(`[data-label="${id}"]`).length, `${id} 标签唯一`).toBe(1)
      const node = q<HTMLElement>(`[data-cluster-node="${id}"]`)
      const state = node?.getAttribute('data-state') ?? ''
      // 分支根 = depth1；异常 = blocked/failed/cancelled。本树所有节点均为 depth1。
      expect(labels.length, 'label 数不超过分支根数').toBeLessThanOrEqual(6)
      expect(state.length, '每个标签背后都有真实节点').toBeGreaterThan(0)
    }
    for (const id of CHILDREN) {
      expect(q(`[data-label="${id}"]`), `分支根 ${id} 必须常驻`).not.toBeNull()
    }

    // 红先证（反事实）：不得 20+ 铺满；不得出现非分支根节点（本树无 depth2）
    expect(() => expect(labels.length).toBe(20)).toThrow()
    expect(() => expect(qa('[data-label="ghost"]').length).toBe(1)).toThrow()
  })

  it('紧凑态：0 常驻标签（即便存在异常）', () => {
    renderPanel()
    expect(qa('[data-label]').length, 'F-C7-PERSISTENT-LABELS-NEG-01：紧凑 0 常驻').toBe(0)
    expect(document.body.getAttribute('data-fs'), '未进入全屏').not.toBe('true')

    // 红先证（反事实）：若紧凑态常驻标签，本断言必抛
    expect(() => expect(qa('[data-label]').length).toBeGreaterThan(0)).toThrow()
  })
})
