/**
 * f27 R5 第二批 2B —— 浮窗拖拽 / z 序 / 渲染崩溃兜底（通道 A · renderer-browser 真实 Chromium）。
 *
 * 规格：`test_reports/f27/r5/ux_fix/FIX_SPEC2.md`（2B）+ 组级 2B 叶规格（拖拽 / z / Guard）。
 * 判据：
 * - 拖拽只认顶栏空白区（`[data-cluster-drag-handle]`），按钮/tab 不起拖；位置经 32px
 *   视口夹取、写入内联 left/top（right:auto），模块级记忆跨挂载保持；
 * - 全屏（`body[data-fs='true']`）永不拖拽，退出全屏后位置恢复；
 * - z 序：浮窗 1250 > blackbox 1200；全屏 2000 > blackbox 1200（静态锚同值）；
 * - 崩溃兜底：tombstone（非全屏遮罩）+ 重试（重挂子树）+ 关闭（回宿主）。
 *
 * 机测纪律：每案断言前先自检锚点命中 > 0（观测动作确实发生）；每案附反事实（红先证）——
 * 判据必须能红，否则不得用于判绿。
 * mock 纪律（AGENTS §4.8）：`vi.mock` 一律 `@renderer/...` alias；导出面按下游真实链补齐。
 * viewport 说明（1280×1200）：紧凑浮窗 760 × min(86vh,900)=900，默认 top 52 / right 16。
 * 默认右锚距边 16px 落在 32px 夹取带内 ⇒ 从默认位向右拖必然被夹回；本文件用「向左 + 向下」
 * 的动作验证真实位移，另用极端拖拽验证四向夹取上/下界（见测试报告 residual）。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'
import ClusterTreePanel from '../ClusterTreePanel'
import {
  ClusterPanelErrorBoundary,
  ClusterTreePanelShell,
  resetClusterPanelPosition
} from '../ClusterTreeTrigger'
import { setClusterFs } from '../ClusterTreeHud'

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

const makeVm = () =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' },
      { id: 'w2', parentId: 'root', displayName: '工作包乙' },
      { id: 'w3', parentId: 'root', displayName: '工作包丙' },
      { id: 'w4', parentId: 'root', displayName: '未登记子会话' }
    ],
    stateOf: (id) => STATES[id]
  })

const renderShell = () => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const view = render(
    <ClusterTreePanelShell
      vm={vm}
      layout={layout}
      actions={{} as ClusterTreeActions}
      onNavigate={() => undefined}
      onClose={() => undefined}
      panelComponent={ClusterTreePanel}
    />
  )
  // 器械自检：外壳 + 树节点真的渲染了（否则后续几何断言无意义）
  expect(document.querySelector('[data-cluster-tree-panel="shell"]'), '自检：面板外壳命中').not.toBeNull()
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return view
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null

const frameEl = (): HTMLElement => {
  const frame = q<HTMLElement>('[data-cluster-tree-panel="shell"]')
  expect(frame, '自检：面板 frame 命中 > 0').not.toBeNull()
  return frame as HTMLElement
}

const rectOfFrame = (): DOMRect => frameEl().getBoundingClientRect()

/** 顶栏空白区 = 品牌文本 span（不是 button/tab；落在 `[data-cluster-drag-handle]` 内）。 */
const brandEl = (): HTMLElement => {
  const topbar = q<HTMLElement>('[data-cluster-topbar]')
  expect(topbar, '自检：顶栏命中 > 0').not.toBeNull()
  const brand = Array.from(topbar?.querySelectorAll<HTMLElement>('span') ?? []).find(
    (el) => el.textContent === 'Eukaryon Control'
  )
  expect(brand, '自检：品牌空白区命中 > 0').not.toBeNull()
  return brand as HTMLElement
}

/** 从品牌空白区起拖（真实 pointerdown→move→up 序列，全部经 frame 捕获路径）。 */
const dragBy = (dx: number, dy: number, pointerId = 1): void => {
  const handle = brandEl()
  const handleRect = handle.getBoundingClientRect()
  const x = handleRect.left + handleRect.width / 2
  const y = handleRect.top + handleRect.height / 2
  const frame = frameEl()
  fireEvent.pointerDown(handle, { button: 0, pointerId, clientX: x, clientY: y })
  fireEvent.pointerMove(frame, { pointerId, clientX: x + dx, clientY: y + dy })
  fireEvent.pointerUp(frame, { pointerId, clientX: x + dx, clientY: y + dy })
}

const openFullscreen = async (): Promise<void> => {
  const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
  expect(toggle, '自检：全屏开关命中 > 0').not.toBeNull()
  fireEvent.click(toggle as HTMLElement)
  await waitFor(() => expect(document.body.getAttribute('data-fs'), '全屏态已生效').toBe('true'))
}

beforeEach(() => {
  mocks.emit.mockReset()
  // fs 商店是模块级状态：仅删 body 属性不够，必须复位商店（否则串染下一案）。
  setClusterFs(false)
  resetClusterPanelPosition()
})

afterEach(async () => {
  cleanup()
  setClusterFs(false)
  resetClusterPanelPosition()
  await page.viewport(1280, 900)
})

describe('R5-2B-DRAG 浮窗拖拽（顶栏空白区 / 32px 夹取 / 记忆 / 全屏禁用）', () => {
  it('拖拽：空白区 pointerdown → 面板跟随指针；frame 为 fixed 且写入 left/top 内联几何', async () => {
    await page.viewport(1280, 1200)
    renderShell()

    const frame = frameEl()
    // 器械自检：拖拽热区存在（观测动作的前提）
    expect(document.querySelector('[data-cluster-drag-handle]'), '自检：顶栏拖拽热区命中 > 0').not.toBeNull()
    expect(
      q('[data-cluster-topbar]'),
      '自检：热区 = 顶栏本身（不是其子节点）'
    ).toBe(document.querySelector('[data-cluster-drag-handle]'))
    expect(getComputedStyle(frame).position, '紧凑浮窗 = fixed').toBe('fixed')
    expect(frame.getAttribute('data-cluster-drag-state'), '初始 = idle').toBe('idle')

    const before = rectOfFrame()
    dragBy(-120, 80)

    const after = rectOfFrame()
    expect(Math.abs(after.left - (before.left - 120)), `left 位移 ≈ -120（before ${before.left} → after ${after.left}）`).toBeLessThanOrEqual(3)
    expect(Math.abs(after.top - (before.top + 80)), `top 位移 ≈ +80（before ${before.top} → after ${after.top}）`).toBeLessThanOrEqual(3)
    expect(frame.getAttribute('data-cluster-drag-state'), 'pointerup 后回 idle').toBe('idle')
    expect(frame.style.left, '位置必须落地为内联 left').toBe(`${Math.round(after.left)}px`)
    expect(frame.style.right, '内联 right:auto 覆盖 CSS 右锚').toBe('auto')
    expect(frame.getAttribute('data-cluster-panel-pos'), '机判位置锚 = "x,y"').toBe(
      `${Math.round(after.left)},${Math.round(after.top)}`
    )

    // 红先证（反事实）：若拖拽无效（位移为 0），下面的「位移 = 0」断言反而成立 ⇒ 本行必红
    expect(() => expect(Math.abs(after.left - before.left)).toBe(0)).toThrow()
  })

  it('夹取：四向极端拖拽 ⇒ left/top 恒在 [32, 视口 - 尺寸 - 32]', async () => {
    await page.viewport(1280, 1200)
    renderShell()

    dragBy(-5000, -5000)
    const atMin = rectOfFrame()
    expect(Math.round(atMin.left), '左边界夹到 32').toBe(32)
    expect(Math.round(atMin.top), '上边界夹到 32').toBe(32)

    dragBy(5000, 5000)
    const atMax = rectOfFrame()
    const maxLeft = window.innerWidth - atMax.width - 32
    const maxTop = window.innerHeight - atMax.height - 32
    expect(atMax.left, `右下界：left ≤ 视口 - 宽 - 32（max ${maxLeft}，实际 ${atMax.left}）`).toBeLessThanOrEqual(maxLeft + 1)
    expect(atMax.top, `右下界：top ≤ 视口 - 高 - 32（max ${maxTop}，实际 ${atMax.top}）`).toBeLessThanOrEqual(maxTop + 1)
    expect(Math.abs(atMax.left - maxLeft), '右下界必须贴到夹取上界（不是任意值）').toBeLessThanOrEqual(3)
    expect(Math.abs(atMax.top - maxTop), '右下界必须贴到夹取上界（不是任意值）').toBeLessThanOrEqual(3)

    // 红先证（反事实）：若 min 夹取被放宽到 0，32 断言必抛
    expect(() => expect(atMin.left).toBe(0)).toThrow()
  })

  it('交互控件不起拖：pointerdown 落在 全屏 按钮 + move ⇒ 面板不动；click 仍切全屏', async () => {
    await page.viewport(1280, 1200)
    renderShell()
    const frame = frameEl()
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    expect(toggle, '自检：全屏开关命中 > 0').not.toBeNull()
    const before = rectOfFrame()
    const toggleRect = (toggle as HTMLElement).getBoundingClientRect()

    fireEvent.pointerDown(toggle as HTMLElement, {
      button: 0,
      pointerId: 5,
      clientX: toggleRect.left + toggleRect.width / 2,
      clientY: toggleRect.top + toggleRect.height / 2
    })
    expect(frame.getAttribute('data-cluster-drag-state'), '按钮上不得进入拖拽态').toBe('idle')
    fireEvent.pointerMove(frame, { pointerId: 5, clientX: toggleRect.left + 300, clientY: toggleRect.top + 200 })
    fireEvent.pointerUp(frame, { pointerId: 5, clientX: toggleRect.left + 300, clientY: toggleRect.top + 200 })

    const after = rectOfFrame()
    expect(Math.round(after.left), '按钮起拖 ⇒ 位置不变（left）').toBe(Math.round(before.left))
    expect(Math.round(after.top), '按钮起拖 ⇒ 位置不变（top）').toBe(Math.round(before.top))
    expect(frame.style.left, '未起拖不得写内联位置').toBe('')
    expect(document.body.getAttribute('data-fs'), '未起拖不得顺带全屏').not.toBe('true')

    // 同一排除口径覆盖真 tab（`[role=tab]`）：pointerdown + move 不得起拖
    const archiveTab = q<HTMLElement>('[data-scene-btn="archive"]')
    expect(archiveTab, '自检：归档 tab 命中 > 0').not.toBeNull()
    const tabRect = (archiveTab as HTMLElement).getBoundingClientRect()
    fireEvent.pointerDown(archiveTab as HTMLElement, {
      button: 0,
      pointerId: 6,
      clientX: tabRect.left + tabRect.width / 2,
      clientY: tabRect.top + tabRect.height / 2
    })
    expect(frame.getAttribute('data-cluster-drag-state'), 'tab 上不得进入拖拽态').toBe('idle')
    fireEvent.pointerMove(frame, { pointerId: 6, clientX: tabRect.left + 260, clientY: tabRect.top + 180 })
    fireEvent.pointerUp(frame, { pointerId: 6, clientX: tabRect.left + 260, clientY: tabRect.top + 180 })
    const afterTab = rectOfFrame()
    expect(Math.round(afterTab.left), 'tab 起拖 ⇒ 位置不变').toBe(Math.round(before.left))

    // 点击照常生效：按钮功能没被拖拽逻辑吞掉
    fireEvent.click(toggle as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs'), 'click 仍然切全屏').toBe('true'))
    fireEvent.click(archiveTab as HTMLElement)
    await waitFor(
      () => expect(archiveTab?.getAttribute('aria-selected'), 'tab click 仍然切场景').toBe('true')
    )

    // 红先证（反事实）：若按钮被当成热区，位置必变；下面的反断言必抛
    expect(() => expect(Math.round(after.left)).not.toBe(Math.round(before.left))).toThrow()
  })

  it('全屏永不拖拽：fs 态下同一拖拽动作无效；退回紧凑仍是 fixed 且几何完好', async () => {
    await page.viewport(1280, 900)
    renderShell()
    await openFullscreen()

    const fsRect = rectOfFrame()
    expect(Math.round(fsRect.left), '全屏原点 x=0').toBe(0)
    expect(Math.round(fsRect.top), '全屏原点 y=0').toBe(0)
    expect(Math.round(fsRect.width), '全屏宽 = 视口').toBe(window.innerWidth)
    expect(frameEl().getAttribute('data-cluster-drag-state'), '全屏初始 idle').toBe('idle')

    dragBy(200, 150)
    const afterDrag = rectOfFrame()
    expect(Math.round(afterDrag.left), '全屏拖拽后原点不变').toBe(0)
    expect(Math.round(afterDrag.top), '全屏拖拽后原点不变').toBe(0)
    expect(Math.round(afterDrag.width), '全屏拖拽后宽不变').toBe(window.innerWidth)
    expect(frameEl().getAttribute('data-cluster-drag-state'), '全屏不得进入拖拽态').toBe('idle')

    // 退出全屏：位置从记忆恢复（本案从未拖过 ⇒ 默认紧凑几何，fixed 且宽度回到 760）
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    fireEvent.click(toggle as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs'), '退出全屏').toBe('false'))
    const compact = rectOfFrame()
    expect(getComputedStyle(frameEl()).position, '紧凑仍是 fixed').toBe('fixed')
    // 盒模型：宽 760 + 1px 边框 ×2（content-box）⇒ 用实测宽推导默认右锚位置（right:16）。
    expect(compact.width, '紧凑宽度恢复（≈760 + 边框）').toBeGreaterThan(700)
    expect(compact.width, '紧凑宽度未被全屏几何污染').toBeLessThan(window.innerWidth)
    expect(
      Math.round(compact.left),
      `默认右锚位置恢复（innerWidth - width - 16 = ${Math.round(window.innerWidth - compact.width - 16)}）`
    ).toBe(Math.round(window.innerWidth - compact.width - 16))
    expect(Math.round(compact.top), '默认顶锚位置恢复（top:52）').toBe(52)

    // 红先证（反事实）：若全屏可拖，原点断言必抛
    expect(() => expect(Math.round(afterDrag.left)).toBe(200)).toThrow()
  })
})

describe('R5-2B-Z 弹层 z 序（浮窗 1250 / 全屏 2000 > blackbox 1200）', () => {
  it('blackbox 1200 stub + 浮窗 ⇒ computed 1250；全屏 ⇒ 2000；静态锚同值', async () => {
    await page.viewport(1280, 900)
    render(
      <>
        <div data-blackbox="panel" style={{ position: 'fixed', left: 100, top: 50, width: 400, height: 300, zIndex: 1200 }} />
        <ClusterTreePanelShell
          vm={makeVm()}
          layout={layoutClusterTree(makeVm())}
          actions={{} as ClusterTreeActions}
          onNavigate={() => undefined}
          panelComponent={ClusterTreePanel}
        />
      </>
    )

    const blackbox = q<HTMLElement>('[data-blackbox="panel"]')
    expect(blackbox, '自检：blackbox 面板 stub 命中 > 0').not.toBeNull()
    expect(getComputedStyle(blackbox as HTMLElement).zIndex, 'stub 层级 = 1200（参照物）').toBe('1200')

    const frame = frameEl()
    expect(Number(getComputedStyle(frame).zIndex), '浮窗 computed z = 1250').toBe(1250)
    expect(Number(getComputedStyle(frame).zIndex), '浮窗必须高于 blackbox').toBeGreaterThan(1200)
    expect(frame.getAttribute('data-cluster-z'), '静态锚 data-cluster-z').toBe('1250')
    expect(frame.getAttribute('data-cluster-z-full'), '静态锚 data-cluster-z-full').toBe('2000')

    await openFullscreen()
    expect(Number(getComputedStyle(frame).zIndex), '全屏 computed z = 2000').toBe(2000)
    expect(Number(getComputedStyle(frame).zIndex), '全屏必须高于 blackbox').toBeGreaterThan(1200)

    // 红先证（反事实）：若全屏仍 1250，断言必抛
    expect(() => expect(Number(getComputedStyle(frame).zIndex)).toBe(1250)).toThrow()
  })
})

describe('R5-2B-GUARD 渲染崩溃兜底（tombstone / 重试 / 关闭）', () => {
  it('子树抛错 ⇒ 紧凑墓碑（非空白层）+ 重试重挂子树 + 关闭回宿主', async () => {
    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    try {
      let shouldThrow = true
      const Bomb = () => {
        if (shouldThrow) throw new Error('boom: render failed')
        return <div data-cluster-guard-child="ok">集群树内容</div>
      }
      const onClose = vi.fn()
      render(
        <ClusterPanelErrorBoundary onClose={onClose}>
          <Bomb />
        </ClusterPanelErrorBoundary>
      )

      const tombstone = q<HTMLElement>('[data-cluster-guard="tombstone"]')
      expect(tombstone, '自检：tombstone 命中 > 0').not.toBeNull()
      const guardRect = (tombstone as HTMLElement).getBoundingClientRect()
      expect(guardRect.width, '墓碑非空白（宽 > 0）').toBeGreaterThan(0)
      expect(guardRect.height, '墓碑非空白（高 > 0）').toBeGreaterThan(0)
      expect(guardRect.width, '墓碑是紧凑卡（< 视口宽），不是全屏遮罩').toBeLessThan(window.innerWidth)
      expect(tombstone?.textContent, '主文案').toContain('集群树面板异常')
      expect(tombstone?.textContent, '带 error.message（单行省略由 CSS 负责）').toContain('boom: render failed')
      expect(q('[data-cluster-guard-retry="true"]'), '重试按钮在场').not.toBeNull()
      expect(q('[data-cluster-guard-close="true"]'), '关闭按钮在场').not.toBeNull()
      expect(q('[data-cluster-guard-child="ok"]'), '崩溃时不得渲染子内容').toBeNull()

      // 重试：翻掉抛错开关后重挂子树 ⇒ 墓碑消失、真实内容出现
      shouldThrow = false
      fireEvent.click(q<HTMLElement>('[data-cluster-guard-retry="true"]') as HTMLElement)
      await waitFor(() => expect(q('[data-cluster-guard="tombstone"]'), '重试后墓碑消失').toBeNull())
      expect(q('[data-cluster-guard-child="ok"]'), '重试后子树重新挂载').not.toBeNull()
      expect(tombstone?.isConnected, '旧墓碑节点已卸载').toBe(false)
      // 红先证（反事实）：恢复后 tombstone 已不存在 ⇒ 「墓碑仍在」断言必抛（判据非恒真）
      expect(() => expect(q('[data-cluster-guard="tombstone"]')).not.toBeNull()).toThrow()

      // 关闭：新的崩溃实例上点关闭 ⇒ 调用宿主 onClose（不自行吞掉）
      cleanup()
      shouldThrow = true
      render(
        <ClusterPanelErrorBoundary onClose={onClose}>
          <Bomb />
        </ClusterPanelErrorBoundary>
      )
      expect(q('[data-cluster-guard="tombstone"]'), '自检：关闭案墓碑在场').not.toBeNull()
      fireEvent.click(q<HTMLElement>('[data-cluster-guard-close="true"]') as HTMLElement)
      expect(onClose, '关闭必须回宿主').toHaveBeenCalledTimes(1)
    } finally {
      errorSpy.mockRestore()
    }
  })
})
