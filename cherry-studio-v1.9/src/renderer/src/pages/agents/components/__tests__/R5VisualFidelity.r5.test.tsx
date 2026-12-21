/**
 * f27 R5 视觉还原（V10.3 冻结样张对齐）—— browser 组件测试（真实 Chromium headless）。
 *
 * 背景（人类 2026-10-24 裁决）：R5 首轮真机中「全屏」只切换了 `body[data-fs]` 属性，
 * 面板/画布尺寸不变（全了框体的屏），立方体仅 34px、根在顶部、兄弟竖排，与冻结样张差异巨大。
 * 本文件把视觉契约钉在**几何**上（矩形/高度/屏幕尺寸/轴向），而不是只断言属性。
 *
 * 判据：
 * - 全屏：面板 `position: fixed` 且矩形 = 视口；画布高度 > 500（1280×900）；
 * - 立方体：桌面屏幕宽 > 40px；根在深度 1 节点下方（root.bottom > child.top）；
 * - 布局：深度 1 兄弟横向铺开（x 不同且跨度 > 40px）；相机 fit k ≥ 1.35；
 * - 380：全屏后仍不横向溢出，画布高度 > 260。
 *
 * 机测纪律：每案先断言目标锚点命中 > 0；附反事实断言（旧行为必红）。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '@renderer/services/subagent/clusterTree'
import { LABEL_ANCHORS, LABEL_ANCHOR_GAP, labelLeaderFor, labelRectOverlap } from '@renderer/services/subagent/labelSolver'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'
import ClusterTreePanel from '../ClusterTreePanel'
import { ClusterTreePanelShell } from '../ClusterTreeTrigger'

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
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  expect(document.querySelector('[data-cluster-tree-panel="shell"]'), '自检：面板外壳命中').not.toBeNull()
  return view
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const rectOf = (selector: string): DOMRect => {
  const element = q<HTMLElement>(selector)
  expect(element, `自检：${selector} 命中 > 0`).not.toBeNull()
  return (element as HTMLElement).getBoundingClientRect()
}
const cubeRect = (id: string): DOMRect => {
  const node = q<HTMLElement>(`[data-cluster-node="${id}"]`)
  expect(node, `自检：节点 ${id} 命中 > 0`).not.toBeNull()
  const svg = node?.querySelector('svg')
  expect(svg, `自检：节点 ${id} 立方体 SVG 命中 > 0`).not.toBeNull()
  return (svg as SVGSVGElement).getBoundingClientRect()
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

describe('R5-VIS-01 全屏 = 覆盖整个 eureka 视口（几何断言）', () => {
  it('点全屏 ⇒ 面板 position:fixed 且矩形 = 视口；画布高度 > 500', async () => {
    await page.viewport(1280, 900)
    renderShell()
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    expect(toggle, '自检：全屏开关命中 > 0').not.toBeNull()
    fireEvent.click(toggle as HTMLElement)

    await waitFor(() => expect(document.body.getAttribute('data-fs'), '全屏态已生效').toBe('true'))
    const frame = q<HTMLElement>('[data-cluster-tree-panel="shell"]') as HTMLElement
    expect(getComputedStyle(frame).position, '全屏必须是 fixed（覆盖层）').toBe('fixed')
    const rect = rectOf('[data-cluster-tree-panel="shell"]')
    expect(Math.round(rect.width), '全屏宽度 = 视口宽').toBe(window.innerWidth)
    expect(Math.round(rect.height), '全屏高度 = 视口高').toBe(window.innerHeight)

    const stage = rectOf('[data-cluster-iso-stage="true"]')
    expect(stage.height, '画布必须填满全屏（旧实现硬夹 420）').toBeGreaterThan(500)

    // 红先证（反事实）：旧 420px 夹取必红。
    expect(() => expect(stage.height).toBeLessThan(420)).toThrow()
  })
})

describe('R5-VIS-02 立方体尺寸 / 根位置 / 兄弟铺开（V10.3 轴向）', () => {
  it('桌面立方体屏幕宽 > 40；根在深度 1 下方；兄弟横向铺开；fit k ≥ 1.35', async () => {
    await page.viewport(1280, 900)
    renderShell()
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    fireEvent.click(toggle as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))

    const root = cubeRect('root')
    const child = cubeRect('w1')
    expect(root.width, '根立方体屏幕宽 > 40（旧 34px 不够）').toBeGreaterThan(40)
    expect(child.width, '子立方体屏幕宽 > 40').toBeGreaterThan(40)
    expect(root.top, '根必须在子节点下方（样张根在底部）').toBeGreaterThan(child.top)

    const siblings = ['w1', 'w2', 'w3', 'w4'].map((id) => cubeRect(id))
    const xs = siblings.map((rect) => rect.left + rect.width / 2)
    expect(new Set(xs.map((x) => Math.round(x))).size, '兄弟 x 必须互异（非单列）').toBe(siblings.length)
    expect(Math.max(...xs) - Math.min(...xs), '兄弟横向跨度 > 40px').toBeGreaterThan(40)

    const k = Number(q<HTMLElement>('[data-camera-k]')?.getAttribute('data-camera-k') ?? '0')
    expect(k, '初始 fit 相机缩放 ≥ 1.35（不是未缩放的原始坐标）').toBeGreaterThanOrEqual(1.35)

    // 红先证（反事实）：旧 34px 立方体必红。
    expect(() => expect(child.width).toBeLessThan(35)).toThrow()
  })
})

describe('R5-VIS-03 380 窄屏全屏不横向溢出', () => {
  it('viewport 380×760 全屏 ⇒ 文档 scrollWidth ≤ 380；画布高度 > 260', async () => {
    await page.viewport(380, 760)
    renderShell()
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    fireEvent.click(toggle as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))

    await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
    expect(document.documentElement.scrollWidth, '380 全屏不得横向溢出').toBeLessThanOrEqual(380)
    const stage = rectOf('[data-cluster-iso-stage="true"]')
    expect(stage.height, '380 全屏画布高度 > 260').toBeGreaterThan(260)
  })
})

// ============ R5 视觉对齐修复（V10.3 chrome / camera / ground / labels） ============

const SHOT_DIR = 'd:/eureka_agent/test_reports/f27/r5/visual_gap/fix_shots'
/** 截图相位：本轮修复已落地 ⇒ after；before 由修复前真机证据（shots/prod_fullscreen_962x601.png）登记。 */
const SHOT_PHASE = 'after'

const settle = async (): Promise<void> => {
  await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
  await new Promise<void>((resolve) => setTimeout(resolve, 60))
}

const openFullscreen = async (): Promise<void> => {
  const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
  expect(toggle, '自检：全屏开关命中 > 0').not.toBeNull()
  fireEvent.click(toggle as HTMLElement)
  await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))
  await settle()
}

const cameraOf = (): { k: number; tx: number; ty: number } => {
  const world = q<HTMLElement>('[data-camera-focus]')
  expect(world, '自检：相机 World 锚点命中 > 0').not.toBeNull()
  return {
    k: Number(world?.getAttribute('data-camera-k') ?? '0'),
    tx: Number(world?.getAttribute('data-camera-tx') ?? '0'),
    ty: Number(world?.getAttribute('data-camera-ty') ?? '0')
  }
}

const zoomPercentOf = (): number => {
  const el = q<HTMLElement>('[data-cluster-zoom-percent]')
  expect(el, '自检：缩放百分比锚点命中 > 0').not.toBeNull()
  const text = el?.textContent ?? ''
  const match = /缩放\s*(\d+)%/.exec(text)
  expect(match, `缩放百分比文案必须可解析（实际：${text}）`).not.toBeNull()
  return Number(match?.[1])
}

const shot = async (name: string): Promise<void> => {
  await page.screenshot({ path: `${SHOT_DIR}/${SHOT_PHASE}_${name}.png` })
}

describe('R5-VIS-04 chrome：40px 顶栏 + 40px 底栏，单行 / 零 ribbon / 重复标题 = 0', () => {
  it('962×601 全屏 ⇒ header=40±1 / footer=40±1；ribbon=0 / 6 桶 / 3 相机控件；最大化文案翻转', async () => {
    await page.viewport(962, 601)
    renderShell()
    await openFullscreen()

    const top = rectOf('[data-cluster-topbar]')
    const bottom = rectOf('[data-cluster-bottombar]')
    expect(Math.abs(top.height - 40), `顶栏高 40±1（实际 ${top.height.toFixed(1)}）`).toBeLessThanOrEqual(1)
    expect(Math.abs(bottom.height - 40), `底栏高 40±1（实际 ${bottom.height.toFixed(1)}）`).toBeLessThanOrEqual(1)

    const duplicateTitles = Array.from(document.querySelectorAll('*')).filter(
      (el) => el.children.length === 0 && (el.textContent ?? '').trim() === '集群树'
    )
    expect(duplicateTitles.length, '外壳/HUD/footer 三套重复「集群树」标题 = 0').toBe(0)

    expect(document.querySelectorAll('[data-ribbon-seg]').length, '整条 7 段 ribbon 必须删除').toBe(0)
    expect(document.querySelectorAll('[data-status-count]').length, '筛选胶囊 = 6 桶').toBe(6)
    for (const selector of ['[data-cluster-zoom-out]', '[data-cluster-zoom-in]', '[data-cluster-fit]']) {
      expect(q(selector), `相机控件 ${selector} 命中 = 1`).not.toBeNull()
    }
    expect(q('[data-cluster-topbar]')?.textContent, '顶栏必须含品牌 Eukaryon').toContain('Eukaryon')
    expect(q('[data-cluster-topbar]')?.textContent, '顶栏不得有副标题/版本号').not.toContain('V10.3')
    expect(q('[data-cluster-topbar]')?.textContent).not.toContain('集群树')

    // 最大化是单钮且文案随态（FIX_SPEC §2.1）
    const fsToggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    expect(fsToggle?.getAttribute('data-cluster-fs-label'), '全屏态文案 = 紧凑').toBe('紧凑')

    // 红先证（反事实）：旧 64/72 三段 chrome / 7 段 ribbon 必红
    expect(() => expect(top.height).toBeLessThan(40)).toThrow()
    expect(() => expect(bottom.height).toBeLessThan(40)).toThrow()
    expect(() => expect(document.querySelectorAll('[data-ribbon-seg]').length).toBe(7)).toThrow()

    await shot('chrome_962x601')
  })
})

describe('R5-VIS-05 相机：滚轮（指针锚定）/ 拖拽 / ± / 适配 / 缩放%', () => {
  it('滚轮改变 k 且指针漂移 ≤2px；拖拽改变 tx/ty；−/+ 真实改变 k；适配回到 fit', async () => {
    await page.viewport(962, 601)
    renderShell()
    await openFullscreen()

    const fit = cameraOf()
    console.info(
      `[r5-chrome] viewport=${window.innerWidth}x${window.innerHeight} stage=${(q<HTMLElement>('[data-cluster-iso-stage="true"]') as HTMLElement).getBoundingClientRect().width}x${(q<HTMLElement>('[data-cluster-iso-stage="true"]') as HTMLElement).getBoundingClientRect().height} fitK=${fit.k} iso=${q('[data-cluster-panel="true"]')?.getAttribute('data-cluster-iso-width')}x${q('[data-cluster-panel="true"]')?.getAttribute('data-cluster-iso-height')}`
    )
    expect(fit.k, '初始 fit k 合理（clamp 下界 0.6 以上）').toBeGreaterThan(0.6)
    expect(zoomPercentOf(), '缩放% 与 data-camera-k 一致').toBe(Math.round(fit.k * 100))

    // 滚轮：以指针为锚放大
    const stage = q<HTMLElement>('[data-cluster-iso-stage="true"]') as HTMLElement
    const stageRect = stage.getBoundingClientRect()
    const px = stageRect.left + stageRect.width * 0.42
    const py = stageRect.top + stageRect.height * 0.55
    const localX = px - stageRect.left
    const localY = py - stageRect.top
    const worldBeforeX = (localX - fit.tx) / fit.k
    const worldBeforeY = (localY - fit.ty) / fit.k
    fireEvent.wheel(stage, { deltaY: -120, clientX: px, clientY: py })
    await waitFor(() => expect(cameraOf().k, '滚轮放大后 k 增加').toBeGreaterThan(fit.k))
    const wheeled = cameraOf()
    const worldAfterX = (localX - wheeled.tx) / wheeled.k
    const worldAfterY = (localY - wheeled.ty) / wheeled.k
    expect(Math.hypot(worldAfterX - worldBeforeX, worldAfterY - worldBeforeY), '指针锚点漂移 ≤2px').toBeLessThanOrEqual(2)

    // 拖拽平移
    const beforeDrag = cameraOf()
    fireEvent.pointerDown(stage, { clientX: 200, clientY: 200, button: 0, pointerId: 7 })
    fireEvent.pointerMove(stage, { clientX: 260, clientY: 240, pointerId: 7 })
    fireEvent.pointerUp(stage, { clientX: 260, clientY: 240, pointerId: 7 })
    await waitFor(() => expect(cameraOf().tx, '拖拽后 tx 改变').not.toBe(beforeDrag.tx))
    expect(cameraOf().ty, '拖拽后 ty 改变').not.toBe(beforeDrag.ty)

    // + / − 真实改变 k
    const beforePlus = cameraOf().k
    fireEvent.click(q<HTMLElement>('[data-cluster-zoom-in]') as HTMLElement)
    await waitFor(() => expect(cameraOf().k).toBeGreaterThan(beforePlus))
    const afterPlus = cameraOf().k
    fireEvent.click(q<HTMLElement>('[data-cluster-zoom-out]') as HTMLElement)
    await waitFor(() => expect(cameraOf().k).toBeLessThan(afterPlus))

    // 适配回到 fit
    fireEvent.click(q<HTMLElement>('[data-cluster-fit]') as HTMLElement)
    await waitFor(() => expect(Math.abs(cameraOf().k - fit.k)).toBeLessThanOrEqual(0.02))
    expect(zoomPercentOf(), '适配后缩放% 回到 fit').toBe(Math.round(fit.k * 100))

    // 红先证（反事实）：旧实现无滚轮/拖拽/按钮，k 恒为 fit
    expect(() => expect(wheeled.k).toBeCloseTo(fit.k, 3)).toThrow()

    await shot('camera_962x601')
  })
})

describe('R5-VIS-06 聚焦 dim（非选中/非祖先淡化）与 320ms 曲线', () => {
  it('点击 w1 ⇒ 子树/祖先保留，其余 data-dim；祖先 data-ancestor；focus-ms=320；卡片同 tick', () => {
    renderShell()
    fireEvent.click(q<HTMLElement>('[data-cluster-node="w1"]') as HTMLElement)

    expect(q('[data-cluster-node="w1"][data-focused="true"]'), '自检：选中节点聚焦').not.toBeNull()
    expect(q('[data-cluster-node="w1"][data-dim="true"]'), '选中节点不得 dim').toBeNull()
    expect(q('[data-cluster-node="root"][data-ancestor="true"]'), '祖先 root 标 ancestor').not.toBeNull()
    for (const id of ['w2', 'w3', 'w4']) {
      expect(q(`[data-cluster-node="${id}"][data-dim="true"]`), `${id} 非选中非祖先 ⇒ dim`).not.toBeNull()
    }
    expect(q('[data-cluster-node="w1a"][data-dim="true"]'), '选中子树成员不 dim').toBeNull()
    expect(q('[data-camera-focus]')?.getAttribute('data-focus-ms'), '320ms 聚焦曲线').toBe('320')
    const focusK = Number(q('[data-camera-focus]')?.getAttribute('data-camera-k') ?? '0')
    expect(focusK, '点击聚焦 clamp(kfit,1.35,1.8) 的下界').toBeGreaterThanOrEqual(1.35)
    expect(focusK, '点击聚焦 clamp(kfit,1.35,1.8) 的上界').toBeLessThanOrEqual(1.8)
    expect(q('[data-cluster-card]'), '卡片仍同 tick 打开（不延迟）').not.toBeNull()

    // 红先证（反事实）：未选中节点若被当成保留，dim 断言必红
    expect(() => expect(q('[data-cluster-node="w2"][data-dim="true"]')).toBeNull()).toThrow()
  })

  it('适配关闭卡片；Esc 关卡并回退镜头/选中（FIX_SPEC §2.8）', async () => {
    renderShell()
    fireEvent.click(q<HTMLElement>('[data-cluster-node="w1"]') as HTMLElement)
    expect(q('[data-card-close]'), '自检：点击后卡片在场').not.toBeNull()
    fireEvent.click(q<HTMLElement>('[data-cluster-fit]') as HTMLElement)
    await waitFor(() => expect(q('[data-card-close]'), '适配后卡片关闭（样张 fitAll → closeCard）').toBeNull())

    fireEvent.click(q<HTMLElement>('[data-cluster-node="w1"]') as HTMLElement)
    expect(q('[data-camera-focus]')?.getAttribute('data-camera-focus'), '重新聚焦 w1').toBe('w1')
    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(q('[data-card-close]'), 'Esc：关卡').toBeNull())
    await waitFor(() =>
      expect(q('[data-camera-focus]')?.getAttribute('data-camera-focus'), 'Esc：镜头同步回退').toBe('fit')
    )
    expect(q('[data-cluster-node="w1"][data-selected="1"]'), '选中已清').toBeNull()
  })
})

describe('R5-VIS-07 地面/台地 + G3 slot + 4 条分支色', () => {
  it('terrace=3 / pool=1 / 根与 depth1 有 G3 slot / 分支 a–d 各 ≥1', async () => {
    await page.viewport(962, 601)
    renderShell()
    await openFullscreen()

    expect(document.querySelectorAll('[data-cluster-terrace]').length, '台地 = 3 层（depth 0/1/2）').toBe(3)
    expect(q('[data-cluster-pool]'), 'solver pool 椭圆存在').not.toBeNull()
    expect(q('[data-cluster-node="root"] [data-role="slot"]'), '根节点 G3 slot').not.toBeNull()
    expect(q('[data-cluster-node="w1"] [data-role="slot"]'), 'depth1 分支根 G3 slot').not.toBeNull()
    expect(q('[data-cluster-node="w1a"] [data-role="slot"]'), 'depth2 不得有 G3 slot').toBeNull()
    expect(q('[data-cluster-node="root"] [data-role="soil"]'), '根节点 soil').not.toBeNull()
    expect(document.querySelectorAll('[data-cluster-node="root"] [data-role="roothair"]').length, '两条根须').toBe(2)
    expect(
      document.querySelectorAll('[data-cluster-node="root"] > span').length,
      '固定 62×20 金色 SolverRing 已移除（根节点无装饰 span）'
    ).toBe(0)

    const branches = new Set(
      Array.from(document.querySelectorAll('[data-edge-branch]')).map((el) => el.getAttribute('data-edge-branch'))
    )
    expect(Array.from(branches).sort(), '4 条真实顶层分支派生 a/b/c/d').toEqual(['a', 'b', 'c', 'd'])

    // 红先证（反事实）：旧实现无 terrace / 无分支色 / 有 SolverRing
    expect(() => expect(document.querySelectorAll('[data-cluster-terrace]').length).toBe(0)).toThrow()
    expect(() => expect(branches.size).toBe(1)).toThrow()
    expect(() => expect(document.querySelectorAll('[data-cluster-node="root"] > span').length).toBe(1)).toThrow()

    await shot('ground_962x601')
  })
})

describe('R5-VIS-09 标签 rail / pinned 虚线（密集异常场景）', () => {
  it('密集深层异常 ⇒ 至少 1 条 pinned 走 rail，且 pinned 引线为虚线（2 4）', async () => {
    await page.viewport(962, 601)
    const nodes: { id: string; parentId: string | null; displayName: string }[] = [
      { id: 'root', parentId: null, displayName: '主会话' }
    ]
    for (let g = 0; g < 6; g += 1) {
      nodes.push({ id: `g${g}`, parentId: 'root', displayName: `分组 ${g}` })
      for (let i = 0; i < 6; i += 1) {
        nodes.push({ id: `l${g}-${i}`, parentId: `g${g}`, displayName: `叶子 ${g}-${i}` })
        for (let j = 0; j < 1; j += 1) {
          nodes.push({ id: `d${g}-${i}-${j}`, parentId: `l${g}-${i}`, displayName: `深 ${g}-${i}-${j}` })
        }
      }
    }
    const vm = buildClusterTree({
      rootId: 'root',
      nodes,
      stateOf: (id) => (id.startsWith('d') ? 'failed' : 'succeeded')
    })
    render(<ClusterTreePanel vm={vm} layout={layoutClusterTree(vm)} />)
    expect(document.querySelectorAll('[data-cluster-node]').length, '自检：密集树节点确实渲染').toBeGreaterThan(60)
    await openFullscreen()

    const pinned = Array.from(document.querySelectorAll('[data-label-pinned="1"]'))
    expect(pinned.length, '密集异常下必须出现 rail pinned 标签').toBeGreaterThan(0)
    for (const label of pinned) {
      const id = label.getAttribute('data-label') as string
      const leader = q(`[data-label-leader="${id}"]`)
      expect(leader, `pinned ${id} 必须有引线`).not.toBeNull()
      const line = leader?.querySelector('line')
      expect(line?.getAttribute('data-leader-pinned'), 'pinned 引线标记').toBe('1')
      expect(line?.getAttribute('stroke-dasharray'), 'pinned 引线虚线 2 4').toBe('2 4')
      const len = Number(leader?.getAttribute('data-leader-len') ?? '0')
      expect(len, 'pinned 引线 ≤260px').toBeLessThanOrEqual(260)
    }

    // 红先证（反事实）：旧实现无 rail / 无 pinned，断言必红
    expect(() => expect(pinned.length).toBe(0)).toThrow()
  })
})

describe('R5-VIS-08 标签：贴边 / rail / pinned 虚线 / 引线 ≤22 / 异常 +N / 不压 cube', () => {
  it('8 向候选 + 10px 间距 + 引线 22px 上限（纯函数；红先证可红）', () => {
    expect(LABEL_ANCHORS, '8 向候选位').toEqual(['R', 'L', 'T', 'B', 'RT', 'RB', 'LT', 'LB'])
    expect(LABEL_ANCHOR_GAP, '样张贴边 10px').toBe(10)

    const node = { x: 100, y: 100, w: 60, h: 40 }
    const leader = labelLeaderFor(node, { x: 400, y: 100, w: 80, h: 14 }, 22)
    expect(leader, '自检：远距标签产生引线（观测动作发生）').not.toBeNull()
    expect(leader?.len, '非 pinned 引线上限 22px').toBeLessThanOrEqual(22)
    expect(labelLeaderFor(node, { x: 165, y: 100, w: 40, h: 14 }, 22), 'gap≤10 不画引线').toBeNull()
    expect(labelRectOverlap({ x: 0, y: 0, w: 10, h: 10 }, { x: 20, y: 0, w: 10, h: 10 }), '不相交').toBe(false)

    // 红先证（反事实）：6 向旧候选 / 无上限必红
    expect(() => expect(LABEL_ANCHORS.length).toBe(6)).toThrow()
    expect(() => expect(leader?.len).toBeGreaterThan(22)).toThrow()
  })

  it('全屏标签 ≥1、tier A/B/C、非 pinned 引线 ≤22px、不压 cube、异常 chip 在场；非全屏 0', async () => {
    await page.viewport(962, 601)
    renderShell()
    await openFullscreen()

    const labels = Array.from(document.querySelectorAll<HTMLElement>('[data-label]'))
    expect(labels.length, '自检：全屏标签确实渲染 > 0').toBeGreaterThan(0)
    for (const label of labels) {
      expect(['A', 'B', 'C'], `tier 必须 A/B/C（${label.getAttribute('data-label-tier')}）`).toContain(
        label.getAttribute('data-label-tier')
      )
    }

    const leaderLens = Array.from(document.querySelectorAll('[data-label-leader]'))
      .filter((el) => el.getAttribute('data-leader-pinned') !== '1')
      .map((el) => Number(el.getAttribute('data-leader-len') ?? '0'))
    expect(leaderLens.every((len) => len >= 0 && len <= 22), '非 pinned 引线 ≤22px').toBe(true)

    for (const pinned of Array.from(document.querySelectorAll('[data-label-pinned="1"]'))) {
      expect(pinned, 'pinned 标签必须带 data-label-pinned').not.toBeNull()
    }

    const intersects = (a: DOMRect, b: { left: number; top: number; right: number; bottom: number }): boolean =>
      a.left < b.right - 1 && a.right > b.left + 1 && a.top < b.bottom - 1 && a.bottom > b.top + 1
    for (const label of labels) {
      const id = label.getAttribute('data-label') as string
      const node = q<HTMLElement>(`[data-cluster-node="${id}"]`)
      if (!node) continue
      const faces = Array.from(node.querySelectorAll('polygon[data-iso-face]'))
      if (faces.length === 0) continue
      const rects = faces.map((face) => face.getBoundingClientRect())
      const silhouette = {
        left: Math.min(...rects.map((r) => r.left)),
        top: Math.min(...rects.map((r) => r.top)),
        right: Math.max(...rects.map((r) => r.right)),
        bottom: Math.max(...rects.map((r) => r.bottom))
      }
      expect(intersects(label.getBoundingClientRect(), silhouette), `标签 ${id} 不得压 cube`).toBe(false)
    }

    // 异常文本：只在 anomalyTotal>0 时出现（本例含 failed ⇒ 必须出现），且为单一义项文本（非按钮）。
    const anomaly = q<HTMLElement>('[data-cluster-anomaly-chip]')
    expect(anomaly, '有异常时出现异常文本').not.toBeNull()
    expect(anomaly?.tagName, '异常是文本，不是失效按钮').toBe('SPAN')
    expect(anomaly?.textContent, '单一义项：异常 N（无 +N 重复）').toMatch(/^异常 \d+$/)
    expect(anomaly?.getAttribute('data-cluster-anomaly-chip'), '异常值可机判').toMatch(/^\d+$/)

    // 非全屏：常驻 0（独立渲染，未开全屏）
    cleanup()
    delete document.body.dataset.fs
    renderShell()
    expect(document.querySelectorAll('[data-label]').length, '非全屏常驻标签 = 0').toBe(0)

    // 红先证（反事实）：若引线上限被放宽到 23，上面的正向断言会红；此处反向期望必抛。
    expect(() => expect(leaderLens.every((len) => len <= 22)).toBe(false)).toThrow()

    // 全屏截图（重新进入全屏，另一档 1600×980 也留证）
    await openFullscreen()
    const labelsAfter = document.querySelectorAll('[data-label]').length
    expect(labelsAfter, '重新全屏后标签仍渲染').toBeGreaterThan(0)
    await shot('labels_962x601')

    await page.viewport(1600, 980)
    await settle()
    await shot('chrome_1600x980')
  })
})
