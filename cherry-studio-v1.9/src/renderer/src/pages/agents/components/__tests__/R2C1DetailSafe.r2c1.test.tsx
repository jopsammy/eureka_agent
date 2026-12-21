/**
 * f27 R5 / R2 功能组 C1 —— 安全区 / 紧凑-全屏缩略 / 新节点生长 证据用例（通道 A，browser 真实 Chromium）。
 *
 * 覆盖：
 * - R5-03：全屏且卡片打开 ⇒ 右侧详情列 360px 安全区；fit/focus/标签都扣；
 *   compact 不扣；短边不裁节点（`resolveClusterSafeRight` 夹取）。
 * - R5-08：同一归档历史行在 compact / full 两态缩略尺寸不同（短预览 vs 长预览）。
 * - R5-23：运行中新增节点 ⇒ 700ms 内 `data-cluster-growth` / `data-fresh` + 连接轨
 *   `data-cluster-rail-fresh`；超时清除；布局常量 1.92 / 3.25 不变。
 *
 * 机测纪律（AGENTS §4.13）：每案先做器械自检（锚点命中 > 0），并附反事实断言（红先证）。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ISO_DEPTH_FACTOR, ISO_SLOT_FACTOR } from '@renderer/services/subagent/clusterIsoGeometry'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'
import type { TurnArchiveRecord } from '@renderer/services/subagent/turnArchive'

import ClusterTreePanel from '../ClusterTreePanel'
import { ClusterTreePanelShell } from '../ClusterTreeTrigger'
import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded',
  w2: 'blocked',
  w3: 'failed',
  w4: 'unknown'
}

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'w1', parentId: 'root', displayName: '工作包甲' },
  { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' },
  { id: 'w2', parentId: 'root', displayName: '工作包乙' },
  { id: 'w3', parentId: 'root', displayName: '工作包丙' },
  { id: 'w4', parentId: 'root', displayName: '未登记子会话' }
]

const makeVm = (extra: { id: string; parentId: string | null; displayName: string }[] = []): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    rootInputId: 'msg_cur',
    nodes: [...NODES, ...extra],
    stateOf: (id) => STATES[id] ?? (id === 'w5' ? 'running' : 'unknown')
  })

const makeHistory = (): TurnArchiveRecord[] => {
  const histVm = buildClusterTree({
    rootId: 'hroot',
    nodes: [
      { id: 'hroot', parentId: null, displayName: '历史主会话' },
      { id: 'hchild', parentId: 'hroot', displayName: '历史子任务' }
    ],
    stateOf: () => 'succeeded'
  })
  return [
    {
      originInputId: 'msg_old',
      rootInputSummary: '历史回合摘要',
      createdAt: '2026-10-24T10:00:00.000Z',
      nodeIds: [...histVm.order],
      snapshot: histVm
    }
  ]
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null

const renderShell = (archiveHistory?: readonly TurnArchiveRecord[]) => {
  const vm = makeVm()
  const view = render(
    <ClusterTreePanelShell
      vm={vm}
      layout={layoutClusterTree(vm)}
      actions={{} as ClusterTreeActions}
      onNavigate={() => undefined}
      onClose={() => undefined}
      panelComponent={ClusterTreePanel}
      {...(archiveHistory !== undefined ? { archiveHistory } : {})}
    />
  )
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  expect(q('[data-cluster-iso-stage="true"]'), '自检：画布 stage 命中 > 0').not.toBeNull()
  return view
}

const openFullscreen = async (): Promise<void> => {
  const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
  expect(toggle, '自检：全屏开关命中 > 0').not.toBeNull()
  fireEvent.click(toggle as HTMLElement)
  await waitFor(() => expect(document.body.getAttribute('data-fs'), '全屏态已生效').toBe('true'))
}

const rectOf = (selector: string): DOMRect => {
  const element = q<HTMLElement>(selector)
  expect(element, `自检：${selector} 命中 > 0`).not.toBeNull()
  return (element as HTMLElement).getBoundingClientRect()
}

/** 相机 320ms 过渡结束（测量屏幕坐标前必须等它落定，否则读到动画中间帧）。 */
const settleCamera = async (): Promise<void> => {
  await new Promise<void>((resolve) => setTimeout(resolve, 420))
  await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
}

const cubeCenterX = (id: string): number => {
  const node = q<HTMLElement>(`[data-cluster-node="${id}"]`)
  expect(node, `自检：节点 ${id} 命中 > 0`).not.toBeNull()
  const svg = node?.querySelector('svg')
  expect(svg, `自检：节点 ${id} 立方体 SVG 命中 > 0`).not.toBeNull()
  const rect = (svg as SVGSVGElement).getBoundingClientRect()
  return rect.left + rect.width / 2
}

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
})

afterEach(async () => {
  cleanup()
  delete document.body.dataset.fs
  await page.viewport(1280, 900)
})

describe('R2C1-01 R5-03 全屏开卡 ⇒ 安全区 360：focus 聚点落在扣宽后的中心', () => {
  it('1280×900 全屏点击 w4 ⇒ detail-mode=full / safe-right=360 / 节点居中于安全区', async () => {
    await page.viewport(1280, 900)
    renderShell()
    await openFullscreen()

    fireEvent.click(q<HTMLElement>('[data-cluster-node="w4"]') as HTMLElement)

    await waitFor(() =>
      expect(q('[data-cluster-panel-root="true"]')?.getAttribute('data-detail-mode'), '详情形态 = full').toBe('full')
    )
    expect(q('[data-cluster-panel-root="true"]')?.getAttribute('data-cluster-card-open'), '卡片已打开').toBe('true')
    expect(q('[data-cluster-panel-root="true"]')?.getAttribute('data-cluster-safe-right'), '面板安全区右 = 360').toBe('360')

    await settleCamera()
    const stageEl = q<HTMLElement>('[data-cluster-iso-stage="true"]')
    expect(stageEl, '自检：stage 命中 > 0').not.toBeNull()
    const stage = rectOf('[data-cluster-iso-stage="true"]')
    expect(stageEl?.getAttribute('data-cluster-safe-right'), '画布生效安全区右 = 360').toBe('360')
    expect(q('[data-label-safe-region]')?.getAttribute('data-label-safe-region'), '标签层收到同一安全区').toBe('360')

    const rel = cubeCenterX('w4') - stage.left
    const camera = q<HTMLElement>('[data-camera-focus]')
    console.info(
      `[r2c1-safe] stage=${stage.width.toFixed(1)}x${stage.height.toFixed(1)} effectiveRight=${stageEl?.getAttribute('data-cluster-safe-right')} safeCenter=${((stage.width - 360) / 2).toFixed(1)} nodeCenter=${rel.toFixed(1)} camera=${camera?.getAttribute('data-camera-focus')} k=${camera?.getAttribute('data-camera-k')}`
    )
    expect(rel, '聚焦聚点 = 安全区中心 (width-360)/2').toBeGreaterThanOrEqual((stage.width - 360) / 2 - 26)
    expect(rel, '聚焦聚点 = 安全区中心 (width-360)/2').toBeLessThanOrEqual((stage.width - 360) / 2 + 26)

    // 红先证（反事实）：若未扣安全区，节点会落在整幅宽度中心（差 180px），本断言必抛
    expect(() => expect(Math.abs(rel - stage.width / 2)).toBeLessThanOrEqual(26)).toThrow()
  })

  it('compact（非全屏）点击 ⇒ safe-right=0 / detail-mode=compact，不扣宽', () => {
    renderShell()
    fireEvent.click(q<HTMLElement>('[data-cluster-node="w4"]') as HTMLElement)

    expect(q('[data-cluster-panel-root="true"]')?.getAttribute('data-detail-mode'), '紧凑形态').toBe('compact')
    expect(q('[data-cluster-panel-root="true"]')?.getAttribute('data-cluster-safe-right'), 'compact 不扣').toBe('0')
    expect(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-safe-right'), '画布不扣').toBe('0')

    // 红先证（反事实）：compact 若误扣 360，本断言必抛
    expect(() => expect(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-safe-right')).toBe('360')).toThrow()
  })

  it('短边不裁节点：380×760 全屏开卡 ⇒ 安全区被夹到 ≤160，节点仍在画布内', async () => {
    await page.viewport(380, 760)
    renderShell()
    await openFullscreen()
    fireEvent.click(q<HTMLElement>('[data-cluster-node="w4"]') as HTMLElement)

    await waitFor(() =>
      expect(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-safe-requested-right')).toBe('360')
    )
    await settleCamera()
    const stage = rectOf('[data-cluster-iso-stage="true"]')
    const effective = Number(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-safe-right') ?? '-1')
    expect(effective, '短边夹取：安全区右 < 请求的 360').toBeGreaterThanOrEqual(0)
    expect(effective, '短边夹取：至少保留 220px 可视宽').toBeLessThanOrEqual(Math.max(0, Math.round(stage.width) - 220))

    const center = cubeCenterX('w4')
    expect(center - stage.left, '节点仍在安全区内（未被裁到画布外）').toBeGreaterThan(0)
    expect(center - stage.left, '节点仍在画布内').toBeLessThan(stage.width)

    // 红先证（反事实）：若仍硬扣 360，380 宽下来(380-360)=20px 安全区，本断言必抛
    expect(() => expect(effective).toBe(360)).toThrow()
  })
})

describe('R2C1-02 R5-08 compact / full 两档缩略（同一历史行呈现不同）', () => {
  it('compact ⇒ M0 148×46 / M1 176×62；全屏 ⇒ M0 196×66 / M1 240×104', async () => {
    await page.viewport(1280, 900)
    renderShell(makeHistory())

    const tab = q<HTMLElement>('[data-scene-btn="archive"]')
    expect(tab, '自检：归档 tab 命中 > 0').not.toBeNull()
    fireEvent.click(tab as HTMLElement)

    const archive = q<HTMLElement>('[data-cluster-archive]')
    expect(archive, '自检：归档根命中 > 0').not.toBeNull()
    expect(archive?.getAttribute('data-detail-mode'), 'compact 归档').toBe('compact')

    const m0 = q<HTMLElement>('[data-thumb="M0"]')
    const m1 = q<HTMLElement>('[data-thumb="M1"]')
    expect(m0, '自检：M0 缩略图命中 > 0').not.toBeNull()
    expect(m1, '自检：M1 缩略图命中 > 0').not.toBeNull()
    expect(m0?.getAttribute('data-thumb-tier'), 'M0 档位 = compact').toBe('compact')
    expect(m0?.getAttribute('viewBox'), 'compact M0 短预览').toBe('0 0 148 46')
    expect(m1?.getAttribute('viewBox'), 'compact M1 短预览').toBe('0 0 176 62')

    await openFullscreen()

    await waitFor(() =>
      expect(q('[data-cluster-archive]')?.getAttribute('data-detail-mode'), '全屏归档 = full').toBe('full')
    )
    const m0Full = q<HTMLElement>('[data-thumb="M0"]')
    const m1Full = q<HTMLElement>('[data-thumb="M1"]')
    expect(m0Full?.getAttribute('viewBox'), 'full M0 长预览').toBe('0 0 196 66')
    expect(m1Full?.getAttribute('viewBox'), 'full M1 长预览').toBe('0 0 240 104')
    expect(q('[data-archive-m2] [data-thumb="M2"]'), 'full 保留完整 M2').not.toBeNull()

    // 红先证（反事实）：同一历史行两态若相同（compact 也用 240×104），本断言必抛
    expect(() => expect(m1Full?.getAttribute('viewBox')).toBe('0 0 176 62')).toThrow()
  })
})

describe('R2C1-03 R5-23 新增 delegated 节点「长出来」（700ms，不改布局/状态）', () => {
  it('rerender 新增 w5 ⇒ growth/fresh + 新轨 fresh；700ms 后清除；布局常量不变', async () => {
    expect(ISO_SLOT_FACTOR, '布局常量 1.92 未改').toBe(1.92)
    expect(ISO_DEPTH_FACTOR, '布局常量 3.25 未改').toBe(3.25)

    const vmBefore = makeVm()
    const vmAfter = makeVm([{ id: 'w5', parentId: 'root', displayName: '新委派子任务' }])
    const view = render(<ClusterTreePanel vm={vmBefore} layout={layoutClusterTree(vmBefore)} />)
    expect(q('[data-cluster-node="w5"]'), '自检：新增前 w5 不存在').toBeNull()
    expect(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-fresh-count'), '首帧不整树生长').toBe('0')

    view.rerender(<ClusterTreePanel vm={vmAfter} layout={layoutClusterTree(vmAfter)} />)
    await waitFor(() => expect(q('[data-cluster-node="w5"]'), '新增节点已渲染').not.toBeNull())

    const node = q<HTMLElement>('[data-cluster-node="w5"]')
    expect(node?.getAttribute('data-cluster-growth'), '新节点带生长标记').toBe('1')
    expect(node?.getAttribute('data-fresh'), '新节点 data-fresh=1').toBe('1')
    expect(node?.getAttribute('data-cluster-state'), '状态语义不变（running）').toBe('running')
    expect(q('[data-cluster-rail="w5"]')?.getAttribute('data-cluster-rail-fresh'), '新入边描边生长').toBe('1')
    expect(
      q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-growth-ms'),
      '动画时长 700ms'
    ).toBe('700')

    // 红先证（反事实）：新增后若计数仍为 0（生长未触发），本断言必抛
    expect(() => expect(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-fresh-count')).toBe('0')).toThrow()
    expect(q('[data-cluster-iso-stage="true"]')?.getAttribute('data-cluster-fresh-count'), 'fresh 计数 = 1').toBe('1')

    await waitFor(
      () => expect(q('[data-cluster-node="w5"]')?.getAttribute('data-cluster-growth'), '700ms 后标记清除').toBeNull(),
      { timeout: 4000, interval: 120 }
    )
    expect(q('[data-cluster-rail="w5"]')?.getAttribute('data-cluster-rail-fresh'), '连接轨标记同步清除').toBeNull()
    expect(q('[data-cluster-node="w5"]'), '节点仍在（只是动画结束）').not.toBeNull()
  })
})
