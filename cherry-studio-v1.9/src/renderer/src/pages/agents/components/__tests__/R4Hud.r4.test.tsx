/**
 * W1-β / G4 / 叶 R4-6（HUD / 6 桶计数 / 筛选）机测（通道 A，真实 Chromium headless）。
 *
 * 契约真相源：
 * - G4 组级契约 `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §二（DOM 双命名）/§七（信息层）/§八（测试纪律）；
 * - 冻结样张 `test_reports/f27/redesign/v10.3-frozen/index.html`：514-524（纯文字计数/筛选 CSS）、
 *   1569-1600（applyFilter）、1951-1964（allCounts / branchStats）、1974-1999（6 桶计数与上下栏真实信息）；
 *   NOTES.md §1（删除图例）/ §6（筛选）；
 * - 契约 `test_reports/f27/v10_3_contract/m13/{contract.md §4 C9,fixtures.json}`：
 *   F-C9-COUNT-CONSERVATION-01 / F-C9-FILTER-01 / F-C9-COUNT-NONCONSERVATION-NEG-01；
 *   DOM 锚点 `DOM-STATUS-COUNT`（[data-status-count] 恰好 6 个）/ `P-DOM-STATS`。
 *
 * 判据（R4-6）：
 * - 既有 `[data-cluster-stats]` / `data-cluster-stat-*` 兼容属性保留（f27b1 / f27b6 不回归）；
 * - 恰 6 个 `[data-status-count]`，纯文字（无 svg / rect / glyph），中文名与值集合正确；
 * - 6 桶和 === vm.stats.total（`data-status-count-sum` / `data-status-total`）；不守恒显式暴露
 *   `data-status-count-mismatch="true"`；
 * - 点击 = 筛选（body[data-status-filter] + aria-pressed）；再点归零；六个桶各一条 opacity 规则；
 * - 上下栏真实信息：header 的 委派/深/宽 由 vm 计算；footer 显示总节点与全屏态；
 * - 无图例（`[data-cluster-stat="legend"]` = 0）；body[data-state-grammar="material"] 保留。
 *
 * 机测纪律（AGENTS.md §4.13 / §4.10 / G4 §八）：每案先断言目标锚点命中 > 0（器械自检）；
 * 至少两条反事实断言期望 `AssertionError`（红先证，判据非恒真）。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import ClusterTreePanel from '../ClusterTreePanel'
import { ClusterTreeStatsRow, ClusterTreeTopBar } from '../ClusterTreeHud'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

/** 9 态混合 VM：requested/spawning/running/blocked/settling/succeeded/failed/cancelled/unknown 全有。 */
const MIXED_STATES: Record<string, SubagentState> = {
  'n-requested': 'requested',
  'n-spawning': 'spawning',
  'n-running': 'running',
  'n-blocked': 'blocked',
  'n-settling': 'settling',
  'n-succeeded': 'succeeded',
  'n-failed': 'failed',
  'n-cancelled': 'cancelled',
  'n-unknown': 'unknown'
}

const BUCKETS = ['running', 'blocked', 'completed', 'terminated', 'requested', 'unknown'] as const
/** R5 第二批 #16：统一 2 字（运行 / 阻塞 / 完成 / 终止 / 请求 / 未知）。 */
const ZH: Record<(typeof BUCKETS)[number], string> = {
  running: '运行',
  blocked: '阻塞',
  completed: '完成',
  terminated: '终止',
  requested: '请求',
  unknown: '未知'
}

const makeMixedVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      ...Object.keys(MIXED_STATES).map((id) => ({ id, parentId: 'root', displayName: id }))
    ],
    stateOf: (id) => (id === 'root' ? 'running' : MIXED_STATES[id])
  })

const renderPanel = (vm: ClusterTreeVM = makeMixedVm()) => {
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} />)
  expect(
    document.querySelectorAll('[data-cluster-node]').length,
    '自检：树节点锚点命中 > 0（观测动作确实发生）'
  ).toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const q = <T extends Element = HTMLElement>(selector: string): T | null =>
  document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))
const countButtons = (): HTMLElement[] => qa('[data-status-count]') as HTMLElement[]
const buttonOf = (bucket: string): HTMLElement | null =>
  q<HTMLElement>(`[data-status-count="${bucket}"]`)
const statsBox = (): HTMLElement | null => q<HTMLElement>('[data-cluster-stats]')
const nodeEl = (id: string): HTMLElement | null => q<HTMLElement>(`[data-cluster-node="${id}"]`)
const opacityOf = (el: Element | null): number => Number(getComputedStyle(el as Element).opacity)

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.statusFilter
  delete document.body.dataset.fs
})

afterEach(() => {
  cleanup()
  delete document.body.dataset.statusFilter
  delete document.body.dataset.fs
  document.body.removeAttribute('data-state-grammar')
})

describe('R4-6-01 6 桶纯文字计数（DOM-STATUS-COUNT）', () => {
  it('恰 6 个 [data-status-count]，值集合/中文名正确，按钮内无 svg / rect', () => {
    renderPanel()
    const buttons = countButtons()

    // 器械自检：目标锚点确实出现
    expect(buttons.length, '自检：计数按钮锚点命中 = 6').toBe(6)
    expect(buttons.map((el) => el.getAttribute('data-status-count')).sort()).toEqual([...BUCKETS].sort())

    for (const bucket of BUCKETS) {
      const button = buttonOf(bucket)
      expect(button, `自检：${bucket} 按钮存在`).not.toBeNull()
      expect(button?.tagName).toBe('BUTTON')
      expect(button?.querySelector('b')?.textContent, `${bucket} 计数由 <b> 承载`).toMatch(/^\d+$/)
      expect(button?.querySelector('span')?.textContent, `${bucket} 中文名由 <span> 承载`).toBe(ZH[bucket])
      // 纯文字：不得有色块 / glyph
      expect(button?.querySelectorAll('svg').length, `${bucket} 按钮内 svg = 0`).toBe(0)
      expect(button?.querySelectorAll('rect').length, `${bucket} 按钮内 rect = 0`).toBe(0)
      expect(button?.querySelectorAll('[data-iso-state]').length, `${bucket} 按钮内不得有状态 glyph`).toBe(0)
      // R5 第二批 #16 / #9：每个桶都有 title（hover 解释判据）+ 可点击光标（无死 hover）。
      expect((button?.getAttribute('title') ?? '').length, `${bucket} 必须有非空 title`).toBeGreaterThan(0)
      expect(getComputedStyle(button as Element).cursor, `${bucket} 必须可点击`).toBe('pointer')
    }
    // 红先证（反事实）：若 title 缺失，本断言必抛
    expect(() => expect(buttonOf('running')?.getAttribute('title')).toBe('')).toThrow()

    // 既有兼容属性仍在（f27b1 / f27b6 不回归）
    const stats = statsBox()
    expect(stats, '自检：统计行锚点命中 > 0').not.toBeNull()
    expect(stats?.getAttribute('data-cluster-stat-running')).toBe(String(makeMixedVm().stats.running))
    expect(stats?.getAttribute('data-cluster-stat-total')).toBe(String(makeMixedVm().stats.total))
    expect(stats?.textContent, '既有文案（运行 / 总计）保留').toContain('运行')
    expect(stats?.textContent).toContain('总计')

    // R5 UX（信息预算）：总数**只出现一次**（可见文本），并删掉自相矛盾的第二口径。
    const totals = qa('[data-cluster-footer-total]')
    expect(totals.length, '可见总数锚点唯一').toBe(1)
    expect(totals[0].textContent?.trim(), '总数文案 = 总计 N').toBe(`总计 ${makeMixedVm().stats.total}`)
    const counterChips = qa('[data-cluster-stat="total"]')
    expect(counterChips.length, '总计 chip 唯一（不再有第二处同名总计）').toBe(1)
    expect(document.body.textContent ?? '', '不得出现「总节点」第二口径').not.toContain('总节点')
    expect(() => expect(document.body.textContent ?? '').toContain('总节点')).toThrow()

    // 图例必须为 0（R4-1 不变量）；反事实断言（红先证）
    expect(qa('[data-cluster-stat="legend"]').length, 'P-DOM-LEGEND：图例必须删除').toBe(0)
    expect(() => expect(qa('[data-cluster-stat="legend"]').length).toBe(1)).toThrow()
  })
})

describe('R4-6-02 6 桶守恒（F-C9-COUNT-CONSERVATION-01 / NEG）', () => {
  it('sum === vm.stats.total，且 data-status-count-sum / data-status-total 可机判', () => {
    const { vm } = renderPanel()
    const stats = statsBox()
    expect(stats, '自检：统计行锚点命中 > 0').not.toBeNull()

    const perBucket = BUCKETS.reduce((acc, bucket) => acc + Number(buttonOf(bucket)?.querySelector('b')?.textContent), 0)
    const sum = Number(stats?.getAttribute('data-status-count-sum'))
    const total = Number(stats?.getAttribute('data-status-total'))

    expect(perBucket, '按钮可见计数之和 = total').toBe(vm.stats.total)
    expect(sum, 'data-status-count-sum = total').toBe(vm.stats.total)
    expect(total, 'data-status-total = vm.stats.total').toBe(vm.stats.total)
    expect(stats?.hasAttribute('data-status-count-mismatch'), '守恒时不得报不守恒').toBe(false)
  })

  it('反例：某桶 +1 ⇒ 不守恒显式暴露（data-status-count-mismatch=true）+ 红先证可抛', () => {
    const vm = makeMixedVm()
    const bad: ClusterTreeVM = { ...vm, stats: { ...vm.stats, completed: vm.stats.completed + 1 } }
    render(<ClusterTreeStatsRow vm={bad} />)

    const stats = statsBox()
    expect(stats, '自检：统计行锚点命中 > 0').not.toBeNull()
    const sum = Number(stats?.getAttribute('data-status-count-sum'))
    const total = Number(stats?.getAttribute('data-status-total'))

    expect(sum, '反例：桶和已被人为 +1').not.toBe(total)
    expect(stats?.getAttribute('data-status-count-mismatch'), '不守恒必须显式暴露').toBe('true')
    expect(qa('[data-status-mismatch-note]').length, '不守恒必须有可见提示（不得静默）').toBe(1)

    // 红先证（反事实）：若判据恒真（无视不守恒），本断言必须抛错。
    expect(() => expect(sum).toBe(total)).toThrow()
  })
})

describe('R4-6-03 点击 = 筛选（F-C9-FILTER-01；再点归零）', () => {
  it('点击 running ⇒ body[data-status-filter=running] + 非 running 节点 opacity .22；再点复位', () => {
    renderPanel()
    const button = buttonOf('running')
    expect(button, '自检：running 计数按钮命中 > 0').not.toBeNull()

    expect(button?.getAttribute('aria-pressed')).toBe('false')
    fireEvent.click(button as HTMLElement)

    expect(document.body.getAttribute('data-status-filter'), 'body 筛选标记').toBe('running')
    expect(buttonOf('running')?.getAttribute('aria-pressed'), '选中按钮 aria-pressed').toBe('true')

    const runningNode = nodeEl('n-running')
    const blockedNode = nodeEl('n-blocked')
    const unknownNode = nodeEl('n-unknown')
    expect(runningNode, '自检：running 节点命中 > 0').not.toBeNull()
    expect(blockedNode, '自检：blocked 节点命中 > 0').not.toBeNull()

    expect(opacityOf(runningNode), 'running 节点保持原样').toBeCloseTo(1, 3)
    expect(opacityOf(blockedNode), '非 running 节点被压暗到 .22（0.08 等同消失，说谎）').toBeCloseTo(0.22, 3)
    expect(opacityOf(unknownNode), '另一个非 running 桶同样压暗').toBeCloseTo(0.22, 3)

    // 红先证（反事实）：被压暗节点若仍为不透明，本断言必抛。
    expect(() => expect(opacityOf(blockedNode)).toBe(1)).toThrow()
    // 反事实：旧 .08 值不得再出现（判据非恒真）
    expect(() => expect(opacityOf(blockedNode)).toBeCloseTo(0.08, 3)).toThrow()

    // 再点同按钮 ⇒ 清除筛选、透明度复位
    fireEvent.click(buttonOf('running') as HTMLElement)
    expect(document.body.hasAttribute('data-status-filter'), '再点必须清除 body 标记').toBe(false)
    expect(buttonOf('running')?.getAttribute('aria-pressed')).toBe('false')
    expect(opacityOf(blockedNode), '清除后透明度复位').toBeCloseTo(1, 3)
  })

  it('筛选同时压暗标签（P0-8）：非匹配 [data-label] opacity = .22，匹配标签保持 1', async () => {
    renderPanel()
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    expect(toggle, '自检：全屏按钮命中 > 0').not.toBeNull()
    fireEvent.click(toggle as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))
    await waitFor(() => expect(qa('[data-label]').length, '自检：全屏标签命中 > 0').toBeGreaterThan(0))

    const labels = qa('[data-label]')
    // L1 契约：标签必须带 data-cluster-bucket，筛选才能与立方体同源。
    expect(
      labels.every((el) => el.hasAttribute('data-cluster-bucket')),
      '标签带 data-cluster-bucket（筛选同源，非猜测）'
    ).toBe(true)

    const distinct = Array.from(new Set(labels.map((el) => el.getAttribute('data-cluster-bucket') as string)))
    // 选一个「至少有一个非匹配标签」的桶：多桶 ⇒ 取首桶；单桶 ⇒ 取另一桶（全不匹配）。
    const clickedBucket =
      distinct.length > 1 ? distinct[0] : (BUCKETS.find((bucket) => bucket !== distinct[0]) as string)
    fireEvent.click(buttonOf(clickedBucket) as HTMLElement)

    const nonMatching = labels.filter((el) => el.getAttribute('data-cluster-bucket') !== clickedBucket)
    expect(nonMatching.length, '自检：非匹配标签命中 > 0（判据有对象可断）').toBeGreaterThan(0)
    for (const el of nonMatching) {
      expect(opacityOf(el), `非匹配标签（${el.getAttribute('data-label')}）同步压暗到 .22`).toBeCloseTo(0.22, 3)
    }
    for (const el of labels.filter((label) => label.getAttribute('data-cluster-bucket') === clickedBucket)) {
      expect(opacityOf(el), `匹配标签（${el.getAttribute('data-label')}）不得被压暗`).toBeCloseTo(1, 3)
    }

    // 红先证（反事实）：若标签未接筛选，本断言必抛（P0-8 原缺陷）
    expect(() => expect(opacityOf(nonMatching[0])).toBe(1)).toThrow()
  })
})

describe('R4-6-04 上下栏真实信息（深/宽/委派 + 唯一总数 + 全屏/紧凑文案）', () => {
  it('header 的 委派/深/宽 由 vm 计算（隐藏数据锚，不上可见 chrome）', () => {
    const { vm } = renderPanel()
    const meta = q('[data-cluster-header-meta]')
    expect(meta, '自检：header 元信息锚点命中 > 0').not.toBeNull()

    const delegates = vm.order.length - 1
    const maxDepth = Math.max(...vm.order.map((id) => vm.nodes[id]?.depth ?? 0))
    const leaves = vm.order.filter((id) => (vm.nodes[id]?.children.length ?? 0) === 0).length

    expect(meta?.getAttribute('data-cluster-delegates')).toBe(String(delegates))
    expect(meta?.getAttribute('data-cluster-max-depth')).toBe(String(maxDepth))
    expect(meta?.getAttribute('data-cluster-leaf-width')).toBe(String(leaves))
    // 信息预算：深/宽/委派不上可见 chrome（HUMANIZATION §3.2 #11）。
    expect(meta?.hasAttribute('hidden'), '元信息不得可见（只保留数据锚）').toBe(true)
    expect((meta as HTMLElement).offsetParent, '隐藏元素不占布局').toBeNull()

    // 反事实（红先证）：委派数不得写成另一固定值。
    expect(() => expect(meta?.getAttribute('data-cluster-delegates')).toBe(String(delegates + 1))).toThrow()
  })

  it('R5 顶部：turn 缺省时四项整项省略；提供时渲染开始/耗时/工时/工具（不写 —）', () => {
    const vm = makeMixedVm()
    const view = render(<ClusterTreeTopBar vm={vm} mode="iso" scene="current" onSceneChange={() => undefined} />)
    const brand = q('[data-cluster-topbar]')
    expect(brand, '自检：顶栏锚点命中 > 0').not.toBeNull()
    expect(brand?.textContent, 'R5 #7：品牌 = Eukaryon Control').toContain('Eukaryon Control')
    expect(qa('[data-cluster-turn-start]').length, '无 turn 数据 ⇒ 开始项整项省略').toBe(0)
    expect(qa('[data-cluster-turn-duration]').length, '无 turn 数据 ⇒ 耗时项整项省略').toBe(0)
    expect(qa('[data-cluster-turn-work]').length, '无 turn 数据 ⇒ 工时项整项省略').toBe(0)
    expect(qa('[data-cluster-turn-tools]').length, '无 turn 数据 ⇒ 工具项整项省略').toBe(0)
    expect(brand?.textContent, '不得写 — 占位').not.toContain('—')

    view.rerender(
      <ClusterTreeTopBar
        vm={vm}
        mode="iso"
        scene="current"
        onSceneChange={() => undefined}
        turn={{ start: '10:00:00', duration: '01:23', work: '02:03', tools: 4, unassigned: 2 }}
      />
    )
    const start = q<HTMLElement>('[data-cluster-turn-start]')
    const duration = q<HTMLElement>('[data-cluster-turn-duration]')
    const work = q<HTMLElement>('[data-cluster-turn-work]')
    const tools = q<HTMLElement>('[data-cluster-turn-tools]')
    expect(start?.textContent, '开始项').toBe('开始 10:00:00')
    expect(duration?.textContent, 'R5-16：耗时项（不再叫回合）').toBe('耗时 01:23')
    expect(work?.textContent, 'R5-17：工时项').toBe('工时 02:03')
    expect(tools?.textContent, '工具项').toBe('工具 4')
    expect(
      q('[data-cluster-unassigned-count]')?.getAttribute('data-cluster-unassigned-count'),
      'R5-01：无源/无法落回合子会话显式计数（不进树，不伪造）'
    ).toBe('2')
    expect(start?.getAttribute('title'), '开始 title 说明口径').toBe('最后一条用户消息时间')
    expect(duration?.getAttribute('title'), '耗时 title 说明口径').toBe('当前回合耗时（运行中走时）')
    expect(work?.getAttribute('title'), '工时 title 说明口径').toBe('工时：根回合耗时 + 当前回合全部子代理耗时')
    expect(tools?.getAttribute('title'), '工具 title 说明口径').toBe('本回合工具调用数')
    // 顺序：四项在尺寸按钮之前（右侧信息区）
    const row = q<HTMLElement>('[data-cluster-topbar]')
    const html = row?.innerHTML ?? ''
    expect(html.indexOf('data-cluster-turn-tools')).toBeGreaterThan(-1)
    expect(html.indexOf('data-cluster-turn-work')).toBeLessThan(html.indexOf('data-cluster-turn-tools'))
    expect(html.indexOf('data-cluster-turn-tools')).toBeLessThan(html.indexOf('data-cluster-fs-toggle'))

    // R5-26：左上 logo = 真实 sliced-E mark 的纯黑白版本（currentColor，无彩色）。
    const logo = q<SVGSVGElement>('[data-cluster-brand-mark="mono-ember"]')
    expect(logo, '自检：logo 锚点命中 > 0').not.toBeNull()
    expect(logo?.tagName.toLowerCase(), 'logo 为矢量 SVG').toBe('svg')
    expect(logo?.getAttribute('fill'), 'logo 使用 currentColor，无硬编码彩色').toBe('currentColor')

    // 部分缺失：null 项整项省略，其余照常
    view.rerender(
      <ClusterTreeTopBar
        vm={vm}
        mode="iso"
        scene="current"
        onSceneChange={() => undefined}
        turn={{ start: null, duration: '00:30', work: null, tools: null }}
      />
    )
    expect(qa('[data-cluster-turn-start]').length, 'null 开始项不得渲染').toBe(0)
    expect(q('[data-cluster-turn-duration]')?.textContent).toBe('耗时 00:30')
    expect(qa('[data-cluster-turn-work]').length, 'null 工时项不得渲染').toBe(0)
    expect(qa('[data-cluster-turn-tools]').length, 'null 工具项不得渲染').toBe(0)

    // 红先证（反事实）：若缺省仍渲染空占位，本断言必抛
    expect(() => expect(q('[data-cluster-turn-start]')).not.toBeNull()).toThrow()
  })

  it('footer 唯一总数 + 全屏/紧凑文案翻转；删除 dismiss/回执/标签预算/求解器/全屏开', async () => {
    const { vm } = renderPanel()
    expect(vm.stats.total, '自检：VM 有子会话').toBeGreaterThan(0)

    const footer = qa('[data-cluster-footer-total]')
    expect(footer.length, '可见总数锚点唯一且命中 > 0').toBe(1)
    expect(footer[0].getAttribute('data-cluster-footer-total')).toBe(String(vm.stats.total))
    expect(footer[0].textContent?.trim(), '文案 = 总计 N（不含根）').toBe(`总计 ${vm.stats.total}`)

    // 删除项：死控件 / 重复口径 / 收起。
    for (const selector of [
      '[data-cluster-iso-dismiss]',
      '[data-cluster-receipt-chip]',
      '[data-cluster-label-info]',
      '[data-cluster-iso-solver]',
      '[data-ribbon-seg]'
    ]) {
      expect(qa(selector).length, `${selector} 必须删除`).toBe(0)
    }
    const visibleText = document.body.textContent ?? ''
    for (const gone of ['总节点', '求解器', '回执', '收起', '展开', '全屏 开', '非集群', '大宽度', '重置']) {
      expect(visibleText, `「${gone}」不得再出现在 chrome`).not.toContain(gone)
    }

    const toggles = qa('[data-cluster-fs-toggle]')
    expect(toggles.length, '尺寸开关必须存在且唯一（不新增第二个开关）').toBe(1)
    expect(toggles[0].textContent?.trim(), '初始文案 = 全屏').toBe('全屏')
    expect(toggles[0].getAttribute('data-cluster-fs-label'), '机判锚 = 全屏').toBe('全屏')
    expect(toggles[0].getAttribute('title'), '全屏按钮 title 说明进入全屏').toBe('进入全屏')
    expect(getComputedStyle(toggles[0] as Element).cursor, '全屏按钮可点击（无死 hover）').toBe('pointer')

    fireEvent.click(toggles[0] as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs'), '全屏已生效').toBe('true'))
    await waitFor(() => expect(toggles[0].getAttribute('data-cluster-fs-label'), '文案随态翻转为紧凑').toBe('紧凑'))
    expect(toggles[0].textContent?.trim()).toBe('紧凑')
    expect(toggles[0].getAttribute('title'), '紧凑按钮 title 说明回到紧凑浮窗').toBe('回到紧凑浮窗')

    fireEvent.click(toggles[0] as HTMLElement)
    await waitFor(() => expect(toggles[0].getAttribute('data-cluster-fs-label'), '退出后文案复位').toBe('全屏'))
    expect(() => expect(toggles[0].textContent?.trim()).toBe('最大化')).toThrow()
  })

  it('治理 chip 恒显示（0 muted），点击打开 dock：三族 + unknown 且空族「无成员」', () => {
    renderPanel()
    const chips = qa('[data-cluster-gov-chip]')
    expect(chips.length, 'R5 第二批 #6：治理 0 时 chip 仍必须出现（入口不消失）').toBe(1)
    expect(chips[0].textContent?.trim(), '0 文案 = 治理 0').toBe('治理 0')
    expect(chips[0].getAttribute('data-gov-dock-toggle'), 'chip 即 dock 开关').toBe('true')
    expect(chips[0].getAttribute('data-zero'), '0 时 data-zero=1').toBe('1')
    expect(chips[0].getAttribute('title'), 'chip title 说明成员口径与动作').toBe(
      '治理成员 0（Geass / Homura / GN-004 / 未知）；点击展开/收起 dock'
    )
    expect(Number(getComputedStyle(chips[0] as Element).opacity), '0 时 chip 必须 muted').toBeLessThan(1)
    expect(getComputedStyle(chips[0] as Element).cursor, 'chip 可点击（无死 hover）').toBe('pointer')
    expect(qa('[data-gov-dock-toggle]').length, '治理 toggle 恰好一个').toBe(1)
    expect(q('[data-gov-dock="true"]'), '默认折叠').toBeNull()

    fireEvent.click(chips[0] as HTMLElement)
    expect(q('[data-gov-dock="true"]'), '点击 chip 展开 dock').not.toBeNull()
    expect(qa('[data-gov-family]').length, 'dock 三族 + unknown 共 4 列').toBe(4)
    for (const family of ['geass', 'homura', 'gn004', 'unknown']) {
      const column = q<HTMLElement>(`[data-gov-family="${family}"]`)
      expect(column, `族列 ${family} 必须存在（0 也可见）`).not.toBeNull()
      expect(column?.getAttribute('data-gov-family-count'), `${family} 计数诚实 = 0`).toBe('0')
      expect(column?.querySelector(`[data-gov-empty="${family}"]`), `${family} 空态行可机判`).not.toBeNull()
      expect(column?.textContent, `${family} 空态文案 = 无成员`).toContain('无成员')
      expect(column?.textContent, `${family} 不得写死「无」冒充成员`).not.toBe('无')
    }
    expect(qa('[data-gov-empty]').length, '4 个空族行').toBe(4)
    expect(qa('[data-gov-member]').length, '0 治理成员：不伪造成员').toBe(0)

    fireEvent.click(q('[data-gov-dock-toggle]') as HTMLElement)
    expect(q('[data-gov-dock="true"]'), '再点收起 dock').toBeNull()

    // 红先证（反事实）：若 0 时入口消失（旧实现），本断言必抛
    expect(() => expect(qa('[data-cluster-gov-chip]').length).toBe(0)).toThrow()
  })

  it('治理 N>0：chip 文案/计数真实，点击驱动 dock（无重复治理文字 / 无第二个可见 toggle）', () => {
    cleanup()
    const govVm = buildClusterTree({
      rootId: 'root',
      nodes: [
        { id: 'root', parentId: null, displayName: '主会话' },
        { id: 'g1', parentId: 'root', displayName: 'Geass', identity: { governance_type: 'geass' } },
        { id: 'b1', parentId: 'root', displayName: '业务一' }
      ],
      stateOf: () => 'succeeded'
    })
    render(
      <ClusterTreePanel
        vm={govVm}
        layout={layoutClusterTree(govVm)}
        identityOf={(id) => (id === 'g1' ? { governance_type: 'geass' } : undefined)}
      />
    )
    const chips = qa('[data-cluster-gov-chip]')
    expect(chips.length, '自检：治理 chip 命中 > 0').toBe(1)
    expect(chips[0].textContent?.trim(), '治理 N 文案').toContain('治理 1')
    expect(qa('[data-gov-member]').length, '默认折叠：无成员行').toBe(0)

    fireEvent.click(chips[0] as HTMLElement)
    expect(qa('[data-gov-member]').length, '自检：chip 展开 dock 后成员行命中 > 0').toBeGreaterThan(0)

    expect(() => expect(qa('[data-cluster-gov-chip]').length).toBe(2)).toThrow()
  })

  it('R4-1 不变量：body[data-state-grammar="material"] 保留、图例 = 0', () => {
    renderPanel()
    expect(document.body.getAttribute('data-state-grammar'), 'DOM-CUBE-GRAMMAR 不得被 R4-6 删除').toBe('material')
    expect(qa('[data-cluster-stat="legend"]').length).toBe(0)

    // 红先证（反事实）：若语法标记缺失，本断言应抛错（正向已证明存在）。
    expect(() => expect(document.body.getAttribute('data-state-grammar')).toBe('lexicon')).toThrow()
  })
})
