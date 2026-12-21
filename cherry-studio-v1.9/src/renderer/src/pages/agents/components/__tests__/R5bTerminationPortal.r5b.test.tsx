/**
 * f27 R5 第二批 2A / L3（2026-10-24）：终止弹层 portal / 居中 / 不被裁剪。
 *
 * 契约真相源：
 * - `test_reports/f27/r5/ux_fix/FIX_SPEC2.md` §A-12 / §C.4；
 * - `.trae/documents/20261024_模块0_f27R5第二批详情与交互修复.md` 第三章 L3。
 *
 * 判据（几何可机判）：
 * 1. `[data-terminate-modal]` 必须经 `createPortal` 到 `document.body`：其最近
 *    `[data-termination-portal]` 祖先的 parentElement 恰为 document.body；
 * 2. 弹层本体 `position: relative`（非 absolute/fixed），wrapper `position: fixed`；
 * 3. 居中度：|modalCenterX - viewport/2| < 40、|modalCenterY - viewport/2| < 60；
 * 4. `max-height <= 80vh` 且 compact / fullscreen 两态都不被裁剪（top >= 0, bottom <= innerHeight）；
 * 5. 不属于 `[data-cluster-iso-stage]` / `[data-cluster-panel]` 子树（旧 absolute 实现必红）；
 * 6. 取消 / Esc 关弹层、卡片仍在（Esc 分层）。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言锚点命中 > 0；文末反事实断言期望 `AssertionError`。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'
import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded'
}

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' }
    ],
    stateOf: (id) => STATES[id] ?? 'succeeded'
  })

const renderPanel = () => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const actions = { terminateNode: vi.fn() } as unknown as ClusterTreeActions
  const view = render(<ClusterTreePanel vm={vm} layout={layout} actions={actions} />)
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return { vm, layout, actions, ...view }
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

/** 选中节点 → 卡片内终止入口 → 弹层。含器械自检（两类锚点命中 > 0）。 */
const openModal = async (id: string): Promise<HTMLElement> => {
  const node = q(`[data-cluster-node="${id}"]`)
  expect(node, `自检：节点 ${id} 锚点命中 > 0`).not.toBeNull()
  fireEvent.click(node as HTMLElement)
  const actionSelector = `[data-cluster-action="terminate"][data-cluster-action-target="${id}"]`
  await waitFor(() => expect(q(actionSelector), `自检：节点 ${id} 的终止入口命中 > 0`).not.toBeNull())
  fireEvent.click(q(actionSelector) as HTMLElement)
  await waitFor(() => expect(q('[data-terminate-modal]'), '自检：终止弹层锚点命中 > 0').not.toBeNull())
  return q('[data-terminate-modal]') as HTMLElement
}

/** 几何 + 层级判据（compact / fullscreen 共用）。 */
const expectPortalGeometry = (modal: HTMLElement): void => {
  const portal = modal.closest('[data-termination-portal]')
  expect(portal, '弹层必须包在 [data-termination-portal] 中').not.toBeNull()
  expect((portal as HTMLElement).parentElement, 'portal wrapper 必须是 document.body 的直接子节点').toBe(document.body)

  expect(modal.closest('[data-cluster-iso-stage]'), '弹层不得位于 stage 子树（会被 overflow:hidden 裁剪）').toBeNull()
  expect(modal.closest('[data-cluster-panel]'), '弹层不得位于 panel 子树').toBeNull()

  const modalStyle = getComputedStyle(modal)
  expect(['absolute', 'fixed'], '弹层本体不得 absolute/fixed（居中由 wrapper 承担）').not.toContain(modalStyle.position)
  expect(modalStyle.position, '弹层本体 position 必须是 relative').toBe('relative')
  expect(getComputedStyle(portal as HTMLElement).position, 'wrapper 必须 fixed').toBe('fixed')

  const modalRect = modal.getBoundingClientRect()
  expect(modalRect.width, '自检：弹层有实际布局宽度').toBeGreaterThan(0)
  expect(modalRect.height, '自检：弹层有实际布局高度').toBeGreaterThan(0)

  const centerDx = Math.abs(modalRect.left + modalRect.width / 2 - window.innerWidth / 2)
  const centerDy = Math.abs(modalRect.top + modalRect.height / 2 - window.innerHeight / 2)
  expect(centerDx, '水平居中偏差 < 40px').toBeLessThan(40)
  expect(centerDy, '垂直居中偏差 < 60px').toBeLessThan(60)

  const maxHeight = Number.parseFloat(modalStyle.maxHeight)
  expect(Number.isFinite(maxHeight), '自检：max-height 有可解析值').toBe(true)
  expect(maxHeight, 'max-height <= 80vh').toBeLessThanOrEqual(window.innerHeight * 0.8 + 1)

  expect(modalRect.top, '弹层不得被裁剪（top >= 0）').toBeGreaterThanOrEqual(0)
  expect(modalRect.bottom, '弹层不得被裁剪（bottom <= innerHeight）').toBeLessThanOrEqual(window.innerHeight)
}

beforeEach(async () => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
  delete document.body.dataset.scene
  await page.viewport(1280, 900)
})

afterEach(async () => {
  cleanup()
  delete document.body.dataset.fs
  delete document.body.dataset.scene
  await page.viewport(1280, 900)
})

describe('R5b-TERM-01 终止弹层 portal 居中（compact）', () => {
  it('弹层挂在 body 下、fixed 居中、80vh 可滚、不在 stage/panel 内', async () => {
    renderPanel()
    const modal = await openModal('w1')

    expect(qa('[data-cluster-confirm]').length, '自检：只应有一个终止确认层').toBe(1)
    expectPortalGeometry(modal)

    // 反事实：旧实现（absolute 在 World 内）必然落在 stage 子树 → 本判据必抛。
    expect(() => expect(modal.closest('[data-cluster-iso-stage]')).not.toBeNull()).toThrow()
    // 反事实：弹层本体不得是 absolute（旧样式）。
    expect(() => expect(getComputedStyle(modal).position).toBe('absolute')).toThrow()
    // 反事实：portal wrapper 若被塞进渲染容器（非 body 直子）必抛。
    expect(() => expect((modal.closest('[data-termination-portal]') as HTMLElement).parentElement).not.toBe(document.body)).toThrow()
  })
})

describe('R5b-TERM-02 终止弹层 portal 居中（fullscreen）', () => {
  it('全屏态同样 fixed 居中不裁剪', async () => {
    renderPanel()
    const toggle = q('[data-cluster-fs-toggle]')
    expect(toggle, '自检：全屏开关锚点命中 > 0').not.toBeNull()
    fireEvent.click(toggle as HTMLElement)
    expect(document.body.getAttribute('data-fs'), '全屏态已生效').toBe('true')

    const modal = await openModal('w1')
    expectPortalGeometry(modal)

    // 反事实：fullscreen 若仍把弹层留在 stage 内必抛。
    expect(() => expect(modal.closest('[data-cluster-iso-stage]')).not.toBeNull()).toThrow()
  })
})

describe('R5b-TERM-03 取消 / Esc 分层', () => {
  it('取消 ⇒ 弹层消失、卡片保留', async () => {
    renderPanel()
    await openModal('w1')

    const cancel = q('[data-terminate-cancel]')
    expect(cancel, '自检：取消按钮命中 > 0').not.toBeNull()
    fireEvent.click(cancel as HTMLElement)

    await waitFor(() => expect(q('[data-terminate-modal]')).toBeNull())
    expect(q('[data-cluster-card="w1"]'), '取消后卡片仍在').not.toBeNull()
    expect(qa('[data-termination-portal]').length, '关闭后 portal 一并卸载').toBe(0)

    // 反事实：取消不得连带关卡片。
    expect(() => expect(q('[data-cluster-card="w1"]')).toBeNull()).toThrow()
  })

  it('真实指针序列：pointerdown/up/click 取消后卡片保留（portal 事件不得冒泡回 Stage）', async () => {
    renderPanel()
    await openModal('w1')
    const cancel = q('[data-terminate-cancel]')
    expect(cancel, '自检：取消按钮命中 > 0').not.toBeNull()

    const windowDown = vi.fn()
    window.addEventListener('pointerdown', windowDown)
    fireEvent.pointerDown(cancel as HTMLElement)
    fireEvent.pointerUp(cancel as HTMLElement)
    fireEvent.click(cancel as HTMLElement)
    window.removeEventListener('pointerdown', windowDown)

    await waitFor(() => expect(q('[data-terminate-modal]')).toBeNull())
    expect(windowDown, '弹层 pointerdown 必须被截断（不得冒泡回 Stage/window）').not.toHaveBeenCalled()
    expect(q('[data-cluster-card="w1"]'), '真实指针取消后卡片仍在').not.toBeNull()
    expect(() => expect(q('[data-cluster-card="w1"]')).toBeNull()).toThrow()
  })

  it('Esc ⇒ 先关弹层、卡片保留（Esc 分层）', async () => {
    renderPanel()
    const modal = await openModal('w1')
    expect(modal.isConnected, '自检：弹层已挂载').toBe(true)

    fireEvent.keyDown(document, { key: 'Escape' })

    await waitFor(() => expect(q('[data-terminate-modal]')).toBeNull())
    expect(q('[data-cluster-card="w1"]'), 'Esc 只关弹层，卡片保留').not.toBeNull()

    // 反事实：Esc 若一次把关到卡片（旧行为）必抛。
    expect(() => expect(q('[data-cluster-card="w1"]')).toBeNull()).toThrow()
  })
})
