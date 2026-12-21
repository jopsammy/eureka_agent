/**
 * W1-β / G4 / R4-4「节点卡 / 跳转」 —— browser 组件测试（真实 Chromium headless）。
 *
 * 契约真相源：
 * - `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §七（卡片 6 字段 / 两收纳 / 跳转 / 禁止编造）
 * - `test_reports/f27/redesign/v10.3-frozen/index.html`：2336-2438（mdRender / inputMarkdown /
 *   outputMarkdown / ioPanel / openNodeCard）、541-567（io-panel 样式）、NOTES.md §5 + §6.2
 * - `test_reports/f27/v10_3_contract/m13/`：contract.md §4 C6、fixtures.json
 *   F-C6-CARD-FIELDS-01 / F-C6-JUMP-REAL-SESSION-01 / F-C6-MAPPED-SESSION-NEG-01、
 *   dom_anchors.json DOM-PANEL-INPUT / DOM-PANEL-OUTPUT / DOM-OUTPUT-KIND / DOM-NAV-PATH
 *
 * 判据（R4-4 → R5-09/R5-10/R5-08/R5-24 收口）：
 * - 字段只留真实项：`上级` / `分支`（仅 depth>1）/ `创建`（真实 createdAt）/ `最后工具`（真实 lastTool）；
 *   `名称` 行删除（标题已给）；`耗时|工具量` 无源整行移除（不显示 `—`）；
 * - **单一 `详情` 入口**（R5-09）：不再有两条摘要条；任务+汇报全文在抽屉内分区（Markdown）；
 * - output kind 按 4 类映射；running/spawning 空态 = 「正在链接拟态神经网络集群…」（R5-24）；
 * - terminated 无理由 ⇒「人类终止（无理由）」+ `reason_code = null`；有理由 ⇒ 理由文本；
 * - 跳转 = `onNavigate(node.id)`（真实 eureka 子会话 id；禁止映射 / 造页）；根 / 无回调 / 只读 ⇒ disabled + title；
 * - 卡内终止入口 = `[data-cluster-action="terminate"]`（不在立方体上）；仅 actions + 非根 + 非只读时出现；
 *   点击只调 `onRequestTerminate(node.id)`；Esc 阶梯 = 先关终止确认（若存在）再关卡；
 * - `data-nav-path` = 祖先链，无链不渲染该属性；input markdown 先转义（XSS 不产生元素）。
 * - R5-08：compact = 288px 右下浮块；full = 360px 右侧详情列（不是同列缩放）；
 * - R5-20：卡片进场有短过渡（reduced 关闭）；同一时刻只渲染一张卡。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言目标锚点命中 > 0（器械自检）；至少两条反事实断言
 * 期望 `AssertionError`（红先证，判据非恒真）。
 */
import { page } from '@vitest/browser/context'
import { act, cleanup, fireEvent, render } from '@testing-library/react'
import { useState, type ComponentProps } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'
import { NodeDetailCard } from '../ClusterTreeCard'
import { setClusterFs } from '../ClusterTreeHudStore'
import ClusterTreePanel, { buildClusterNavChain } from '../ClusterTreePanel'
import { G4_TOKENS } from '../CubeNode'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded',
  w1a1: 'succeeded',
  w2: 'blocked',
  w3: 'failed',
  w4: 'unknown',
  w5: 'cancelled',
  w6: 'requested',
  w7: 'spawning',
  w8: 'settling'
}

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' },
      { id: 'w1a1', parentId: 'w1a', displayName: '孙任务甲一一' },
      { id: 'w2', parentId: 'root', displayName: '工作包乙' },
      { id: 'w3', parentId: 'root', displayName: '工作包丙' },
      { id: 'w4', parentId: 'root', displayName: '未登记子会话' },
      { id: 'w5', parentId: 'root', displayName: '已终止子任务' },
      { id: 'w6', parentId: 'root', displayName: '已请求子任务' },
      { id: 'w7', parentId: 'root', displayName: '正在生成子任务' },
      { id: 'w8', parentId: 'root', displayName: '正在收束子任务' }
    ],
    stateOf: (id) => STATES[id]
  })

type CardProps = ComponentProps<typeof NodeDetailCard>

const q = <T extends Element = HTMLElement>(selector: string): T | null =>
  document.querySelector(selector) as T | null

const card = (): HTMLElement | null => q<HTMLElement>('[data-cluster-card]')
const field = (name: string): HTMLElement | null =>
  q<HTMLElement>(`[data-card-field="${name}"]`)

const renderCard = (id: string, overrides: Partial<CardProps> = {}) => {
  const vm = makeVm()
  const node = vm.nodes[id]
  const view = render(
    <NodeDetailCard
      node={node}
      vm={vm}
      navChain={buildClusterNavChain(vm, id)}
      onClose={() => undefined}
      {...overrides}
    />
  )
  const root = card()
  expect(root, '自检：节点卡锚点命中 > 0（观测动作确实发生）').not.toBeNull()
  return { vm, node, root: root as HTMLElement, ...view }
}

/** 打开面板 → 点节点 → 卡片出现（C6 点击链）。 */
const renderPanelAndClick = (id: string, onNavigate?: (sid: string) => void) => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} onNavigate={onNavigate} />)
  expect(
    document.querySelectorAll('[data-cluster-node]').length,
    '自检：树节点确实渲染（观测动作发生）'
  ).toBeGreaterThan(0)
  const target = q<HTMLElement>(`[data-cluster-node="${id}"]`)
  expect(target, '自检：目标节点锚点命中 > 0').not.toBeNull()
  fireEvent.click(target as HTMLElement)
  return { vm, view }
}

afterEach(async () => {
  cleanup()
  await page.viewport(1280, 900)
})

describe('R4-4-01 点击节点 → 卡片出现；字段只留真实项（P0-9 → R5b 去重）', () => {
  it('上级在位；depth-1 同义时分支不渲染（去重）；更深的节点才显示分支；死行整行移除', () => {
    renderPanelAndClick('w1a')

    const root = card()
    expect(root, '自检：卡片锚点命中 > 0').not.toBeNull()

    expect(field('name'), '名称行与标题重复 ⇒ 必须删除').toBeNull()
    expect(field('parent')?.textContent, 'parent = 父节点 displayName').toBe('工作包甲')
    expect(
      field('branch'),
      'R5b：depth>1 但分支根名 === 上级名（同义）⇒ 分支行去重不渲染'
    ).toBeNull()

    for (const name of ['elapsed', 'tools', 'lastTool']) {
      expect(field(name), `${name} 无子会话详情 ⇒ 整行移除（不显示 —）`).toBeNull()
    }
    expect(
      document.querySelectorAll('[data-card-field="elapsed"], [data-card-field="tools"], [data-card-field="lastTool"]')
        .length,
      '死行不得以任何形态残留'
    ).toBe(0)

    // R5b：更深节点（w1a1 的父 = 子任务甲一，分支根 = 工作包甲）⇒ 分支与上级不同，才渲染。
    cleanup()
    renderCard('w1a1')
    expect(field('parent')?.textContent, 'w1a1 上级 = 子任务甲一').toBe('子任务甲一')
    expect(field('branch')?.textContent, 'w1a1 分支 = 根下第一层祖先 工作包甲').toBe('工作包甲')

    // 红先证（反事实）：若同义分支仍渲染（旧实现），本断言必抛
    expect(() => {
      cleanup()
      renderPanelAndClick('w1a')
      expect(field('branch')).not.toBeNull()
    }).toThrow()
    // 红先证（反事实）：若耗时/工具量/最后命令行仍在（旧实现），本断言必抛
    cleanup()
    renderCard('w1a')
    expect(() => expect(field('elapsed')).not.toBeNull()).toThrow()
    expect(() => expect(field('tools')).not.toBeNull()).toThrow()
  })

  it('depth-1 / 根节点：无分支行（不显示自己、不显示 —）', () => {
    renderPanelAndClick('w1')
    expect(field('parent')?.textContent, 'depth-1 上级 = 主会话').toBe('主会话')
    expect(field('branch'), 'depth-1 分支 = 自己 ⇒ 不渲染').toBeNull()

    cleanup()
    renderPanelAndClick('root')
    expect(field('parent')?.textContent, '根节点上级 = 人类（主会话）').toBe('人类（主会话）')
    expect(field('branch'), '根节点无第一层祖先 ⇒ 不渲染（不造 —）').toBeNull()

    // 红先证（反事实）：若 depth-1 仍渲染 branch（旧实现显示自身名 / —），本断言必抛
    expect(() => expect(field('branch')).not.toBeNull()).toThrow()
  })

  it('创建行 = detail.createdAt 真实值；缺省整行省略（不造 —）', () => {
    renderCard('w1a', { detail: { createdAt: '2026-10-24T16:08:00.000Z' } })
    expect(field('created')?.textContent, '创建 = 真实 createdAt（MM-DD HH:mm）').toBe('10-24 16:08')
    expect(field('created')?.getAttribute('data-field-state'), '创建是真值').toBe('wired')

    cleanup()
    renderCard('w1a', { detail: {} })
    expect(field('created'), '无 createdAt ⇒ 整行省略（不编造）').toBeNull()

    // 红先证（反事实）：若缺省时渲染 — 占位，本断言必抛
    expect(() => expect(field('created')?.textContent).toBe('—')).toThrow()
  })

  it('关闭按钮 / Esc 均关闭卡片', () => {
    renderPanelAndClick('w1')
    const close = q<HTMLElement>('[data-card-close]')
    expect(close, '自检：关闭锚点命中 > 0').not.toBeNull()
    fireEvent.click(close as HTMLElement)
    expect(card(), '点关闭后卡片消失').toBeNull()

    fireEvent.click(q<HTMLElement>('[data-cluster-node="w1"]') as HTMLElement)
    expect(card(), '再次开卡').not.toBeNull()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(card(), 'Esc 关闭卡片').toBeNull()
  })
})

// ============ f27 R5 P0-9/P0-11：卡内终止入口 + Esc 阶梯 ============

describe('R4-4-06 卡内终止入口（立方体无热区）与 Esc 阶梯', () => {
  const makeActions = () => ({ terminateNode: vi.fn() }) as unknown as ClusterTreeActions

  it('有 actions + 非根 + 非只读 + 可终止态 ⇒ 终止…出现；点击调 onRequestTerminate(node.id) 一次', () => {
    const onRequestTerminate = vi.fn()
    // R5-07：succeeded 不可终止 ⇒ 用 blocked（可终止态）验入口行为。
    renderCard('w2', { actions: makeActions(), onRequestTerminate })

    const button = q<HTMLButtonElement>('[data-cluster-action="terminate"]')
    expect(button, '自检：卡内终止入口命中 > 0').not.toBeNull()
    expect(button?.getAttribute('data-cluster-action-target'), '目标 = 节点 id').toBe('w2')
    expect(button?.textContent, '可见文案 = 终止…').toBe('终止…')

    const before = card()
    fireEvent.click(button as HTMLButtonElement)
    expect(onRequestTerminate, '点击只经宿主回调（弹层由 Panel/Canvas 承载）').toHaveBeenCalledTimes(1)
    expect(onRequestTerminate).toHaveBeenCalledWith('w2')
    expect(card(), '请求终止不关闭卡片（确认弹层由宿主拉起）').toBe(before)

    // 红先证（反事实）：若卡片内不存在终止入口（旧实现只在立方体上），本断言必抛
    expect(() => expect(q('[data-cluster-action="terminate"]')).toBeNull()).toThrow()
  })

  it('根节点 / 只读 / 无 actions ⇒ 无终止入口', () => {
    const onRequestTerminate = vi.fn()
    renderCard('root', { actions: makeActions(), onRequestTerminate })
    expect(q('[data-cluster-action="terminate"]'), '根节点 = 主会话自身，无终止').toBeNull()

    cleanup()
    renderCard('w1a', { actions: makeActions(), onRequestTerminate, readonly: true })
    expect(q('[data-cluster-action="terminate"]'), '只读（历史 / 回放）禁止终止').toBeNull()

    cleanup()
    renderCard('w1a', { onRequestTerminate })
    expect(q('[data-cluster-action="terminate"]'), '无 actions ⇒ 无动作入口（不造死控件）').toBeNull()

    // 红先证（反事实）：若根节点也渲染终止入口，本断言必抛
    expect(() => {
      cleanup()
      renderCard('root', { actions: makeActions(), onRequestTerminate })
      expect(q('[data-cluster-action="terminate"]')).not.toBeNull()
    }).toThrow()
  })

  it('Esc 阶梯：有终止确认 ⇒ 先点取消、卡片保留；无确认 ⇒ 关闭卡片', () => {
    // 受控宿主：`onClose` 真的卸载卡片（renderCard 的默认 onClose 是 no-op）。
    const vm = makeVm()
    const Harness = () => {
      const [open, setOpen] = useState(true)
      if (!open) return null
      return (
        <NodeDetailCard
          node={vm.nodes.w1a}
          vm={vm}
          navChain={buildClusterNavChain(vm, 'w1a')}
          onClose={() => setOpen(false)}
        />
      )
    }
    render(<Harness />)
    expect(card(), '自检：卡片锚点命中 > 0').not.toBeNull()

    const confirm = document.createElement('div')
    confirm.setAttribute('data-cluster-confirm', 'w1a')
    const cancel = document.createElement('button')
    cancel.setAttribute('data-terminate-cancel', 'true')
    const onCancel = vi.fn()
    cancel.addEventListener('click', () => {
      onCancel()
      // 真实弹层：取消即卸载（否则第二次 Esc 会再次命中旧确认节点）。
      confirm.remove()
    })
    confirm.appendChild(cancel)
    document.body.appendChild(confirm)

    fireEvent.keyDown(document, { key: 'Escape' })
    expect(onCancel, 'Esc 第一级 = 关闭终止确认').toHaveBeenCalledTimes(1)
    expect(card(), '确认关闭后卡片保留（阶梯不越级）').not.toBeNull()

    confirm.remove()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(card(), 'Esc 第二级 = 关闭卡片').toBeNull()

    // 红先证（反事实）：若无确认时 Esc 不关卡片，本断言必抛
    expect(() => expect(card()).not.toBeNull()).toThrow()
  })
})

const detailEntry = (): HTMLButtonElement | null => q<HTMLButtonElement>('[data-review-open="detail"]')

const openDetail = (): HTMLElement => {
  const entry = detailEntry()
  expect(entry, '自检：唯一「详情」入口命中 > 0').not.toBeNull()
  fireEvent.click(entry as HTMLButtonElement)
  const drawer = q<HTMLElement>('[data-review-drawer]')
  expect(drawer, '自检：详情抽屉已打开（观测动作发生）').not.toBeNull()
  return drawer as HTMLElement
}

const sectionText = (kind: 'task' | 'report'): string =>
  q<HTMLElement>(`[data-review-section="${kind}"]`)?.textContent ?? ''

describe('R5-09 单一「详情」入口（任务+汇报分区；无两条摘要条）', () => {
  it('恰一个详情按钮（文案=详情）；卡片无 data-panel/<details>；抽屉含任务/汇报两侧', () => {
    renderCard('w1', {
      childDetail: makeChildDetail({
        task: '## 任务标题\n- 条目A\n- 条目B',
        report: '## 汇报标题\n- 结论C'
      })
    })

    expect(document.querySelectorAll('[data-review-open]').length, '恰一个详情入口').toBe(1)
    expect(detailEntry()?.textContent?.trim(), 'R5-09：按钮文案只「详情」').toBe('详情')
    expect(document.querySelectorAll('[data-panel]').length, '不再有两条收纳摘要条').toBe(0)
    expect(document.querySelectorAll('details').length, '不再有两条 <details> 摘要条').toBe(0)

    const drawer = openDetail()
    const sections = sectionNodes()
    expect(
      sections.map((el) => el.getAttribute('data-review-section')),
      '抽屉内任务+汇报分区'
    ).toEqual(['task', 'report'])
    expect(drawer.textContent, '任务全文可见').toContain('条目A')
    expect(drawer.textContent, '汇报全文可见').toContain('结论C')
    expect(drawer.querySelectorAll('[data-review-md]').length, '两侧均渲染 Markdown 容器').toBe(2)

    // 红先证（反事实）：旧文案「审阅详情」若残留，本断言必抛
    expect(() => expect(detailEntry()?.textContent?.trim()).toBe('审阅详情')).toThrow()
    // 红先证（反事实）：若仍是两条入口，本断言必抛
    expect(() => expect(document.querySelectorAll('[data-review-open]').length).toBe(2)).toThrow()
  })

  it('XSS：任务原文只作为文本节点渲染，不产生 script/img 元素', () => {
    renderCard('w1', { inputMarkdown: '<script>alert(1)</script>\n<img src=x onerror="alert(2)">' })
    const drawer = openDetail()
    expect(drawer, '自检：抽屉命中 > 0').not.toBeNull()
    const md = drawer.querySelector('[data-review-section="task"] [data-review-md]') as HTMLElement
    expect(md, '自检：md 正文容器命中 > 0').not.toBeNull()
    expect(md.textContent, '原文必须作为文本出现').toContain('<script>alert(1)</script>')
    expect(md.querySelectorAll('script, img').length, 'XSS：不得产生 script/img 元素').toBe(0)

    // 红先证（反事实）：若原文被直接注入 DOM，script 元素必然存在 ⇒ 本断言必抛
    expect(() => expect(md.querySelector('script')).not.toBeNull()).toThrow()
  })
})

describe('R4-4-03 output kind 4 类映射（卡片级锚点 + 详情正文）', () => {
  const cases: Array<{ id: string; kind: string; text?: string }> = [
    { id: 'w1', kind: 'running', text: '正在链接拟态神经网络集群…' },
    { id: 'w7', kind: 'running', text: '正在链接拟态神经网络集群…' },
    // R8 E3：settling/requested/blocked/unknown 无来源 ⇒ 诚实「无汇报」（不再伪称数据未接入）。
    { id: 'w8', kind: 'running', text: '无汇报' },
    { id: 'w6', kind: 'running', text: '无汇报' },
    { id: 'w2', kind: 'running', text: '无汇报' },
    { id: 'w4', kind: 'running', text: '无汇报' },
    { id: 'w1a', kind: 'completed' },
    { id: 'w3', kind: 'failed', text: '执行失败，无最终汇报' },
    { id: 'w5', kind: 'terminated', text: '人类终止' }
  ]

  it('running/spawning/settling/requested/blocked/unknown → running；succeeded → completed；failed → failed；cancelled → terminated', () => {
    for (const testCase of cases) {
      renderCard(testCase.id)
      const root = card() as HTMLElement
      expect(root, `自检：${testCase.id} 卡片命中 > 0`).not.toBeNull()
      expect(root.getAttribute('data-output-kind'), `DOM-OUTPUT-KIND：${testCase.id} 的 kind 映射`).toBe(
        testCase.kind
      )
      if (testCase.text) {
        expect(openDetail().textContent, `${testCase.id} 的汇报占位文案`).toContain(testCase.text)
      }
      cleanup()
    }
    // 红先证（反事实）：unknown 若误判成 unknown kind（旧实现），本断言必抛
    renderCard('w4')
    expect(() => expect(card()?.getAttribute('data-output-kind')).toBe('unknown')).toThrow()
  })

  it('terminated：无理由 ⇒ 人类终止（无理由）+ reason_code = null；不出现 reason_text 旧字段', () => {
    renderCard('w5')
    expect(card()?.getAttribute('data-output-kind')).toBe('terminated')
    const drawer = openDetail()
    expect(drawer.textContent, '无理由终止文案').toContain('人类终止（无理由）')
    expect(drawer.textContent, 'reason_code 缺省 = null').toContain('reason_code = null')
    expect(drawer.textContent, '不得出现旧字段 reason_text').not.toContain('reason_text')
  })

  it('terminated：有理由 ⇒ 理由文本可见', () => {
    renderCard('w5', { termination: { reason: '方向不对了', reasonCode: 'direction' } })
    expect(card()?.getAttribute('data-output-kind')).toBe('terminated')
    const drawer = openDetail()
    expect(drawer.textContent, '有理由时显示理由').toContain('方向不对了')
    expect(drawer.textContent, '不得出现旧字段 reason_text').not.toContain('reason_text')
  })
})

describe('R4-4-04 跳转 = 真实 eureka 子会话 id（禁止映射 / 造页）', () => {
  it('点 [data-jump-session] ⇒ onNavigate(node.id)；非映射 id', () => {
    const onNavigate = vi.fn()
    renderPanelAndClick('w1a', onNavigate)

    const jump = q<HTMLButtonElement>('[data-jump-session]')
    expect(jump, '自检：跳转锚点命中 > 0').not.toBeNull()
    expect(jump?.disabled, '真实子会话节点跳转可用').toBe(false)

    fireEvent.click(jump as HTMLButtonElement)
    expect(onNavigate, '跳转必须调用宿主回调').toHaveBeenCalledTimes(1)
    expect(onNavigate.mock.calls[0][0], 'F-C6-JUMP-REAL-SESSION-01：入参 = VM 节点 id').toBe('w1a')

    // F-C6-MAPPED-SESSION-NEG-01：绝不用映射 / 伪造 id
    expect(onNavigate.mock.calls[0][0], '禁止映射会话').not.toBe('mapped_w1a')
    expect(onNavigate.mock.calls[0][0], '禁止造页 id').not.toBe('page_w1a')
  })

  it('根节点 / 无 onNavigate / 只读 ⇒ 跳转 disabled + title 说明', () => {
    const onNavigate = vi.fn()
    renderPanelAndClick('root', onNavigate)
    const rootJump = q<HTMLButtonElement>('[data-jump-session]')
    expect(rootJump, '自检：根节点跳转锚点命中 > 0').not.toBeNull()
    expect(rootJump?.disabled, '根节点 = 主会话自身，无需跳转').toBe(true)
    expect(rootJump?.getAttribute('title')?.length ?? 0, '禁用必须有 title 说明').toBeGreaterThan(0)

    cleanup()
    renderPanelAndClick('w1')
    const noCallback = q<HTMLButtonElement>('[data-jump-session]')
    expect(noCallback?.disabled, '无宿主回调 ⇒ 禁用（不得伪造跳转）').toBe(true)
    expect(noCallback?.getAttribute('title')?.length ?? 0, '无回调必须有 title 说明').toBeGreaterThan(0)

    cleanup()
    renderCard('w1', { readonly: true, onNavigate, navChain: ['root', 'w1'] })
    const readonlyJump = q<HTMLButtonElement>('[data-jump-session]')
    expect(readonlyJump, '自检：只读卡跳转锚点命中 > 0').not.toBeNull()
    expect(readonlyJump?.disabled, '只读（历史 / 回放）禁止跳转').toBe(true)
    expect(readonlyJump?.getAttribute('title')?.length ?? 0, '只读必须有 title 说明').toBeGreaterThan(0)

    // 红先证（反事实）：只读卡若可跳转，本断言必抛
    expect(() => expect(readonlyJump?.disabled).toBe(false)).toThrow()
  })

  it('data-nav-path = 祖先链；无链不渲染该属性（不伪造）', () => {
    renderCard('w1a')
    const root = card() as HTMLElement
    expect(root.getAttribute('data-nav-path'), 'DOM-NAV-PATH：root > w1 > w1a').toBe('root > w1 > w1a')

    cleanup()
    renderCard('w1a', { navChain: null })
    expect(
      (card() as HTMLElement).hasAttribute('data-nav-path'),
      '无合法链 ⇒ 不渲染 data-nav-path（不伪造）'
    ).toBe(false)
  })
})

describe('R4-4-05 卡片视觉（沙色 token / 可滚 / 380 无横向溢出）', () => {
  const rgbOf = (hex: string): string => {
    const value = hex.replace('#', '')
    const n = Number.parseInt(value, 16)
    return `rgb(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255})`
  }

  it('沙色浅底 + pointer-events:auto + 紧凑浮块（absolute 右下，非 fixed）', () => {
    const { root } = renderCard('w1a')
    expect(root, '自检：卡片锚点命中 > 0').not.toBeNull()
    const style = getComputedStyle(root)
    expect(style.pointerEvents, '卡片必须可交互').toBe('auto')
    expect(style.position, 'R5-08：卡片浮在面板内（absolute，非 fixed）').toBe('absolute')
    expect(style.width, 'R5-08：紧凑宽 288').toBe('288px')
    expect(style.right, 'R5-08：右下浮块').toBe('8px')
    expect(style.bottom, 'R5-08：底栏上方 48px').toBe('48px')
    expect(['auto', 'scroll'], '卡片可滚动').toContain(style.overflowY)
    expect(
      [rgbOf(G4_TOKENS.stage1), rgbOf(G4_TOKENS.stageSolid), rgbOf(G4_TOKENS.right)],
      '卡片底色必须复用 G4 沙色 token（不得退回深色旧 token）'
    ).toContain(style.backgroundColor)

    // 红先证（反事实）：深色旧 token #0b0b0c 若被使用，本断言必抛
    expect(() => expect(style.backgroundColor).toBe('rgb(11, 11, 12)')).toThrow()
    // 红先证（反事实）：旧实现 position:fixed / width:340，本断言必抛
    expect(() => expect(style.position).toBe('fixed')).toThrow()
    expect(() => expect(style.width).toBe('340px')).toThrow()
  })

  it('380 宽下开卡不产生横向文档溢出', async () => {
    await page.viewport(380, 760)
    renderPanelAndClick('w1a')
    expect(card(), '自检：卡片锚点命中 > 0').not.toBeNull()
    await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
    expect(
      document.documentElement.scrollWidth,
      '380：卡片不得造成横向文档溢出'
    ).toBeLessThanOrEqual(380)
  })
})

// ============ R4-8 残余收口 + R5 详情卡（真实数据源 / 最后工具 / 紧凑·全屏 / 密度） ============

/**
 * 数据纪律（R4-8-C → f27 R5 P0-9 / R5-25）：
 * - 真实字段（task / decision / anchorPath / createdAt / lastTool）有值即显示；
 * - 无源字段（耗时 / 工具量 / 最后工具）**整行移除**，不以 `—` 占位（不编造、不造死行）；
 * - 详情正文只经单一 `详情` 入口（抽屉）或全屏内联分区呈现。
 */

interface ChildDetailLike {
  status: 'ready'
  task: string | null
  report: string | null
  tools: number | null
  elapsedMs: number | null
  startedAt: string | null
  endedAt: string | null
  source: 'message' | null
  error: string | null
  lastTool?: string | null
}

const makeChildDetail = (overrides: Partial<ChildDetailLike> = {}): ChildDetailLike => ({
  status: 'ready',
  task: '子会话第一条原始任务',
  report: '子会话最终汇报',
  tools: 7,
  elapsedMs: 65_000,
  startedAt: '2026-10-24T10:00:00.000',
  endedAt: '2026-10-24T10:01:05.000',
  source: 'message',
  error: null,
  ...overrides
})

const sectionNodes = (): HTMLElement[] => {
  const drawer = q<HTMLElement>('[data-review-drawer]')
  if (!drawer) return []
  return Array.from(drawer.querySelectorAll<HTMLElement>('[data-review-section]'))
}

describe('R4-8-C 卡片真实数据源（禁止编造）', () => {
  it('C1：detail 含 task/decision/anchorPath/createdAt ⇒ 原文与创建行可见；无死行', () => {
    const detail = {
      task: '## 原始任务\n- 实现节点详情',
      decision: '## 最终汇报\n- 已完成',
      anchorPath: '.anchors/R4-8-C1.json',
      createdAt: '2026-10-24T00:00:00.000Z'
    }
    renderCard('w1a', { detail })

    expect(field('parent')?.textContent, '自检：上级行命中 > 0').toBe('工作包甲')
    expect(field('created')?.textContent, '创建行 = 真实 createdAt').toBe('10-24 00:00')

    const drawer = openDetail()
    expect(drawer, '自检：详情抽屉命中 > 0').not.toBeNull()
    expect(sectionText('task'), '任务正文 = detail.task').toContain('实现节点详情')
    expect(sectionText('report'), '汇报正文 = detail.decision').toContain('已完成')

    const anchor = q<HTMLElement>('[data-card-anchor]')
    expect(anchor, '自检：证据锚点行命中 > 0').not.toBeNull()
    expect(anchor?.textContent, '证据锚点原文').toContain('.anchors/R4-8-C1.json')

    for (const name of ['elapsed', 'tools', 'lastTool']) {
      expect(field(name), `${name} 无数据源 ⇒ 整行移除（不占位 —）`).toBeNull()
    }
    expect(
      document.querySelectorAll('[data-card-field]').length,
      '证据行不得冒充 data-card-field；真实行 = 上级/创建 = 2'
    ).toBe(2)

    // 红先证（反事实）：无源字段若仍渲染为 —（旧实现），本断言必抛
    expect(() => expect(field('elapsed')).not.toBeNull()).toThrow()
    // 红先证（反事实）：无 tools 若编造成 0，本断言必抛
    expect(() => expect(field('tools')?.textContent).toBe('0')).toThrow()
  })

  it('C2：detail 有 createdAt ⇒ 创建行真实；detail 已接线但空值 ⇒ 不渲染创建行', () => {
    renderCard('w1', { detail: { createdAt: '2020-01-01T00:00:00.000Z' } })
    expect(field('created')?.textContent, '创建行 = 真实值').toBe('01-01 00:00')
    expect(field('elapsed'), '不再有耗时行').toBeNull()

    cleanup()
    renderCard('w1a', { detail: {} })
    expect(field('created'), '空 detail ⇒ 无创建行（不显示 —）').toBeNull()
    expect(detailEntry(), 'R5-09：单一详情入口常驻').not.toBeNull()

    // 红先证（反事实）：空 createdAt 若造出 — 占位，本断言必抛
    expect(() => expect(field('created')?.textContent).toBe('—')).toThrow()
  })

  it('C3：无 detail ⇒ 无创建行；上级/分支仍真实（同义去重）；单一详情入口常驻', () => {
    renderCard('w1a')
    expect(field('created'), '无 detail ⇒ 无创建行').toBeNull()
    expect(field('parent')?.textContent, '上级仍真实').toBe('工作包甲')
    expect(field('branch'), 'R5b：同义分支（=== 上级）⇒ 去重').toBeNull()
    expect(detailEntry(), 'R5-09：单一详情入口常驻').not.toBeNull()

    cleanup()
    renderCard('w1a1')
    expect(field('branch')?.textContent, 'R5b：更深的节点分支真实（工作包甲）').toBe('工作包甲')

    // 红先证（反事实）：无数据若被编造成时间/数字，本断言必抛
    expect(() => expect(field('created')?.textContent).toBe('2026-01-01 00:00')).toThrow()
  })
})

describe('R5-10 最后工具（单行 ellipsis；running 动态 / 非运行静态 / 无工具不伪造）', () => {
  it('有 lastTool ⇒ 单行 + ellipsis；running 带动态锚点；非运行静态；无工具整行省略', () => {
    renderCard('w1', {
      childDetail: makeChildDetail({ lastTool: 'bash · git status --short', tools: null, elapsedMs: null })
    })
    const row = field('lastTool')
    expect(row, '自检：最后工具行命中 > 0').not.toBeNull()
    expect(row?.textContent, '标签 = 最后工具').toContain('最后工具')
    expect(row?.textContent, '值 = 真实最后工具').toContain('bash · git status --short')
    const value = row?.querySelector('b') as HTMLElement
    const style = getComputedStyle(value)
    expect(style.whiteSpace, '恒单行').toBe('nowrap')
    expect(style.textOverflow, '单行截断必须带省略号').toBe('ellipsis')
    expect(style.overflow, '截断需 overflow hidden').toBe('hidden')
    expect(row?.getAttribute('data-last-tool-live'), 'running ⇒ 动态').toBe('true')

    cleanup()
    renderCard('w1a', { childDetail: makeChildDetail({ lastTool: 'read · a.ts' }) })
    expect(field('lastTool')?.textContent, '非运行也有真实值').toContain('read · a.ts')
    expect(field('lastTool')?.getAttribute('data-last-tool-live'), '非运行 ⇒ 静态（无动态锚）').toBeNull()

    cleanup()
    renderCard('w1', { childDetail: makeChildDetail({ lastTool: null }) })
    expect(field('lastTool'), '无工具 ⇒ 整行省略（不伪造）').toBeNull()

    // 红先证（反事实）：无工具若被编造成占位文本，本断言必抛
    expect(() => expect(field('lastTool')?.textContent).toContain('无')).toThrow()
    // 红先证（反事实）：长串若不截断（nowrap 缺失），本断言必抛
    expect(() => expect(style.whiteSpace).toBe('pre-line')).toThrow()
  })
})

describe('R5-08 紧凑 / 全屏两种布局（288 浮块 vs 360 右侧列）', () => {
  it('compact = 288px 右下浮块；full = 360px 右侧详情列；full 内联全文，compact 走详情抽屉', () => {
    const { root: compact } = renderCard('w1', { detailMode: 'compact', childDetail: makeChildDetail() })
    const cs = getComputedStyle(compact)
    expect(compact.getAttribute('data-detail-mode')).toBe('compact')
    expect(cs.width, 'compact 宽 288').toBe('288px')
    expect(cs.right, 'compact 右下').toBe('8px')
    expect(cs.bottom, 'compact 底栏上方').toBe('48px')
    expect(cs.borderRadius, 'compact 浮块圆角').toBe('10px')
    expect(detailEntry(), 'compact 有详情入口').not.toBeNull()
    expect(q('[data-card-detail="inline"]'), 'compact 不内联全文').toBeNull()

    cleanup()
    const { root: full } = renderCard('w1', {
      detailMode: 'full',
      childDetail: makeChildDetail({ task: '## 任务\n- A', report: '## 汇报\n- B' })
    })
    const fs = getComputedStyle(full)
    expect(full.getAttribute('data-detail-mode')).toBe('full')
    expect(fs.width, 'full 宽 360').toBe('360px')
    expect(fs.top, 'full 顶对齐 chrome').toBe('40px')
    // R5-25：详情列按内容高度收口，不拉满到底部制造大留白；超长才滚动。
    // 绝对定位 + top/bottom:auto 的 computed bottom 是 used value（不是 'auto'）。
    expect(fs.bottom, 'full 不再贴底 40px').not.toBe('40px')
    expect(fs.maxHeight, 'full 超长可滚动').toContain('calc')
    expect(fs.right, 'full 贴右').toBe('0px')
    expect(fs.borderRadius, 'full 是详情列，不是浮块').toBe('0px')
    expect(q('[data-card-detail="inline"]'), 'full 内联详情').not.toBeNull()
    expect(q('[data-card-section="task"]')?.textContent, 'full 任务全文').toContain('A')
    expect(q('[data-card-section="report"]')?.textContent, 'full 汇报全文').toContain('B')
    expect(detailEntry(), 'full 列即详情，不重复入口').toBeNull()

    // 红先证（反事实）：两种形态若只是同列缩放，宽度断言必抛
    expect(() => expect(cs.width).toBe('360px')).toThrow()
    expect(() => expect(fs.width).toBe('288px')).toThrow()
  })

  it('未显式传 detailMode ⇒ 跟随全屏商店（compact ↔ full；同一张卡）', () => {
    renderCard('w1')
    expect(card()?.getAttribute('data-detail-mode')).toBe('compact')
    try {
      act(() => setClusterFs(true))
      expect(card()?.getAttribute('data-detail-mode'), '全屏商店 ⇒ full').toBe('full')
      expect(q('[data-card-detail="inline"]'), 'full 内联详情').not.toBeNull()
    } finally {
      act(() => setClusterFs(false))
    }
    expect(card()?.getAttribute('data-detail-mode')).toBe('compact')

    // 红先证（反事实）：若模式不跟随全屏商店，本断言必抛
    expect(() => expect(card()?.getAttribute('data-detail-mode')).toBe('full')).toThrow()
  })
})

describe('R5b 时间 / 工具（真实子会话详情；无源整行省略）', () => {
  it('childDetail.elapsedMs / tools 有值 ⇒ 时间/工具行可见且格式正确', () => {
    renderCard('w1', { childDetail: makeChildDetail() })

    expect(field('elapsed'), '自检：时间行命中 > 0').not.toBeNull()
    expect(field('elapsed')?.textContent, '时间 = formatDuration(elapsedMs) = 01:05').toBe('01:05')
    expect(field('tools'), '自检：工具行命中 > 0').not.toBeNull()
    expect(field('tools')?.textContent, '工具 = 真实计数 7').toBe('7')

    const rows = Array.from(document.querySelectorAll('[data-card-field]')).map((el) =>
      el.getAttribute('data-card-field')
    )
    expect(rows, '字段顺序 = 上级 → 时间 → 工具（无创建/分支/最后工具源）').toEqual(['parent', 'elapsed', 'tools'])

    // 红先证（反事实）：若时间/工具被写死为 0 / —，本断言必抛
    expect(() => expect(field('elapsed')?.textContent).toBe('—')).toThrow()
    expect(() => expect(field('tools')?.textContent).toBe('0')).toThrow()
  })

  it('无 childDetail ⇒ 时间/工具整行省略（不显示 —）', () => {
    renderCard('w1')
    expect(field('elapsed'), '无 elapsedMs ⇒ 无时间行').toBeNull()
    expect(field('tools'), '无 tools ⇒ 无工具行').toBeNull()
    expect(document.querySelectorAll('[data-card-field="elapsed"], [data-card-field="tools"]').length).toBe(0)
  })
})

describe('R5b 任务/汇报来源合并（子会话消息优先；委派块兜底标注）', () => {
  it('task：childDetail.task 优先于 detail.task；无 block 标注', () => {
    renderCard('w1', {
      childDetail: makeChildDetail({ task: '子会话任务正文' }),
      detail: { task: '委派块任务正文' }
    })
    openDetail()
    const task = sectionText('task')
    expect(task, '优先子会话真实任务').toContain('子会话任务正文')
    expect(task, '不得回落到委派块（已有更高优先源）').not.toContain('委派块任务正文')
    expect(
      q('[data-review-section="task"]')?.getAttribute('data-detail-source'),
      '子会话来源 ⇒ 标 message（不是 block 兜底）'
    ).toBe('message')

    // 红先证（反事实）：若委派块覆盖子会话任务，本断言必抛
    expect(() => expect(task).toContain('委派块任务正文')).toThrow()
  })

  it('task：无 childDetail 时回落到 detail.task，并标注 block 来源', () => {
    renderCard('w1', { detail: { task: '仅委派块任务' } })
    openDetail()
    expect(sectionText('task'), 'block 兜底可读').toContain('仅委派块任务')
    const cardTask = q('[data-card-detail="inline"], [data-review-section="task"]')
    expect(cardTask?.getAttribute('data-detail-source'), '兜底必须诚实标注 block').toBe('block')
  })

  it('report：childDetail.report（子会话真实汇报）优先于 detail.decision；无子会话汇报时用委派块', () => {
    renderCard('w1a', {
      childDetail: makeChildDetail({ report: '子会话汇报正文' }),
      detail: { decision: '委派块汇报正文' }
    })
    openDetail()
    const report = sectionText('report')
    // R8 E3（GROUP_CONTRACT §3）：子会话消息 > 块 decision，旧「块投递优先」口径已废止。
    expect(report, '汇报优先子会话真实汇报').toContain('子会话汇报正文')
    expect(report, '不得混入块 decision').not.toContain('委派块汇报正文')
    expect(
      q('[data-review-section="report"]')?.getAttribute('data-detail-source'),
      '真实来源 = message'
    ).toBe('message')

    cleanup()
    renderCard('w1a', { detail: { decision: '委派块汇报正文', decisionSource: 'block' } })
    openDetail()
    expect(sectionText('report'), '无子会话汇报 ⇒ 用真实块投递').toContain('委派块汇报正文')
    expect(q('[data-review-section="report"]')?.getAttribute('data-detail-source'), '块来源标注').toBe('block')

    // 红先证（反事实）：若块投递压过子会话真实汇报，本断言必抛
    expect(() => expect(report).toContain('委派块汇报正文')).toThrow()
  })
})

describe('R5-09 详情抽屉（全文 Markdown；Esc 先关抽屉）', () => {
  it('点「详情」⇒ 抽屉含任务/汇报两侧，任务在顶；关闭按钮只关抽屉', () => {
    renderCard('w1', {
      childDetail: makeChildDetail({
        task: '## 任务标题\n- 条目A\n- 条目B',
        report: '## 汇报标题\n- 结论C'
      })
    })

    const drawer = openDetail()
    const sections = sectionNodes()
    expect(sections.length, '抽屉含 任务 + 汇报 两侧').toBe(2)
    expect(sections[0].getAttribute('data-review-section'), '单一入口 ⇒ 任务在顶').toBe('task')
    expect(sections[1].getAttribute('data-review-section')).toBe('report')
    const mdNodes = drawer.querySelectorAll('[data-review-md]')
    expect(mdNodes.length, '两侧均渲染 Markdown 容器').toBe(2)
    expect(drawer.textContent, '任务全文可见').toContain('条目A')
    expect(drawer.textContent, '汇报全文可见').toContain('结论C')
    expect(drawer.querySelectorAll('li').length, 'Markdown 列表结构').toBeGreaterThanOrEqual(2)

    const close = q<HTMLElement>('[data-review-close]')
    expect(close, '自检：关闭按钮命中 > 0').not.toBeNull()
    fireEvent.click(close as HTMLElement)
    expect(q('[data-review-drawer]'), '关闭按钮只关抽屉').toBeNull()
    expect(card(), '关闭抽屉后卡片保留').not.toBeNull()

    // 红先证（反事实）：若抽屉不渲染 Markdown 结构（纯文本），本断言必抛
    expect(() => expect(drawer.querySelectorAll('li').length).toBe(0)).toThrow()
  })

  it('Esc：抽屉开 ⇒ 只关抽屉（卡片保留）；再按 Esc 才走卡片关闭', () => {
    const vm = makeVm()
    const Harness = () => {
      const [open, setOpen] = useState(true)
      if (!open) return null
      return (
        <NodeDetailCard
          node={vm.nodes.w1a}
          vm={vm}
          navChain={buildClusterNavChain(vm, 'w1a')}
          childDetail={makeChildDetail({ report: '汇报正文' })}
          onClose={() => setOpen(false)}
        />
      )
    }
    render(<Harness />)
    expect(detailEntry(), '自检：详情入口命中 > 0').not.toBeNull()
    fireEvent.click(detailEntry() as HTMLButtonElement)
    expect(q('[data-review-drawer]'), '自检：抽屉已打开').not.toBeNull()
    expect(sectionNodes()[0].getAttribute('data-review-section'), '单一入口 ⇒ 任务在顶').toBe('task')

    fireEvent.keyDown(document, { key: 'Escape' })
    expect(q('[data-review-drawer]'), 'Esc 第一级 = 关抽屉').toBeNull()
    expect(card(), 'Esc 第一级不得关卡片').not.toBeNull()

    fireEvent.keyDown(document, { key: 'Escape' })
    expect(card(), 'Esc 第二级 = 关卡片').toBeNull()

    // 红先证（反事实）：若 Esc 越级直接关卡片，本断言必抛
    expect(() => expect(card()).not.toBeNull()).toThrow()
  })
})

describe('R5-24 运行中空态文案（正在链接拟态神经网络集群…）', () => {
  it('running / spawning：空态 = 正在链接拟态神经网络集群…（抽屉与全屏内联一致）', () => {
    renderCard('w1')
    const live = openDetail()
    expect(live.textContent, 'running 占位文案').toContain('正在链接拟态神经网络集群…')
    expect(live.textContent, 'running 不得显示未接入类描述').not.toContain('数据未接入')

    cleanup()
    renderCard('w7')
    expect(openDetail().textContent, 'spawning 占位文案').toContain('正在链接拟态神经网络集群…')

    cleanup()
    renderCard('w1', { detailMode: 'full' })
    expect(q('[data-card-section="task"]')?.textContent, 'full 任务空态').toContain(
      '正在链接拟态神经网络集群…'
    )
    expect(q('[data-card-section="report"]')?.textContent, 'full 汇报空态').toContain(
      '正在链接拟态神经网络集群…'
    )

    // 红先证（反事实）：运行中若仍显示「数据未接入」，本断言必抛
    expect(() => expect(live.textContent).toContain('数据未接入')).toThrow()
  })

  it('非运行：诚实空态（真无汇报 / 执行失败），不显示链接文案', () => {
    renderCard('w1a')
    const done = openDetail()
    // R8 E3：确证无来源 ⇒ 「无汇报」；`数据未接入` 只留给读取失败（GROUP_CONTRACT §3）。
    expect(done.textContent, 'completed 无产物 ⇒ 无汇报').toContain('无汇报')
    expect(done.textContent, '无读取失败不得显示数据未接入').not.toContain('数据未接入')
    expect(done.textContent, '非运行不得显示链接文案').not.toContain('正在链接拟态神经网络集群…')

    cleanup()
    renderCard('w3')
    expect(openDetail().textContent, 'failed 诚实空态').toContain('执行失败，无最终汇报')

    // 红先证（反事实）：非运行若也用链接文案，本断言必抛
    expect(() => expect(done.textContent).toContain('正在链接拟态神经网络集群…')).toThrow()
  })
})

describe('R5-25 字号 / 间距 / 分区（紧凑与全屏分别调整；无大块留白）', () => {
  it('紧凑 9.5px（行距 3px）；全屏 10.5px（内边距 ≤12；正文 ≤1.6 行距）', () => {
    const { root: compact } = renderCard('w1', { detailMode: 'compact' })
    expect(getComputedStyle(compact).fontSize, '紧凑字号 9.5').toBe('9.5px')
    const rows = q<HTMLElement>('[data-card-rows]') as HTMLElement
    expect(parseFloat(getComputedStyle(rows).rowGap), '紧凑行距 3px').toBe(3)

    cleanup()
    const { root: full } = renderCard('w1', {
      detailMode: 'full',
      childDetail: makeChildDetail({ task: '任务', report: '汇报' })
    })
    const fs = getComputedStyle(full)
    expect(fs.fontSize, '全屏字号 10.5').toBe('10.5px')
    expect(parseFloat(fs.paddingTop), '全屏内边距不空（≤12）').toBeLessThanOrEqual(12)
    const body = full.querySelector('[data-card-md]') as HTMLElement
    expect(body, '自检：全屏正文命中 > 0').not.toBeNull()
    expect(parseFloat(getComputedStyle(body).fontSize), '正文 ≥10px').toBeGreaterThanOrEqual(10)
    expect(parseFloat(getComputedStyle(body).lineHeight), '正文行距 ≤1.6×').toBeLessThanOrEqual(16)

    // 红先证（反事实）：紧凑若与全屏同字号（同列缩放），本断言必抛
    expect(() => expect(getComputedStyle(compact).fontSize).toBe('10.5px')).toThrow()
  })
})

describe('R5-20 点击立方体开卡过渡（短动效；不双开）', () => {
  it('卡片进场有 ≤0.3s 动效；同一时刻只有一张卡', () => {
    renderCard('w1')
    const style = getComputedStyle(card() as HTMLElement)
    expect(style.animationName, '必须有进场动画').not.toBe('none')
    expect(parseFloat(style.animationDuration), '短过渡（≤0.3s）').toBeLessThanOrEqual(0.3)
    expect(document.querySelectorAll('[data-cluster-card]').length, '不双开').toBe(1)

    // 红先证（反事实）：若同一点击渲染两张卡，本断言必抛
    expect(() => expect(document.querySelectorAll('[data-cluster-card]').length).toBe(2)).toThrow()

    // 切换节点：仍是单卡（原位替换，不叠加）。
    cleanup()
    renderPanelAndClick('w1')
    expect(card()?.getAttribute('data-cluster-card')).toBe('w1')
    fireEvent.click(q('[data-cluster-node="w2"]') as HTMLElement)
    expect(document.querySelectorAll('[data-cluster-card]').length, '切换节点仍只有一张卡').toBe(1)
    expect(card()?.getAttribute('data-cluster-card'), '卡片切到新节点').toBe('w2')
  })
})

// ============ R5 详情一致性（2026-10-25）：抽屉 meta/footer + 「耗时」标签 ============

const rowLabelsOf = (root: ParentNode): string[] =>
  Array.from(root.querySelectorAll('span')).map((el) => el.textContent?.trim() ?? '')

describe('R5 详情一致性：compact 详情抽屉补齐 meta/footer；标签统一「耗时」', () => {
  it('抽屉含上级/创建/耗时/工具/最后工具，跳转与终止可点；无「时间」行标签', () => {
    const onNavigate = vi.fn()
    const onRequestTerminate = vi.fn()
    const actions = { terminateNode: vi.fn() } as unknown as ClusterTreeActions

    renderCard('w1', {
      childDetail: makeChildDetail({ lastTool: 'bash · git status --short' }),
      detail: { createdAt: '2026-10-24T00:00:00.000Z' },
      actions,
      onNavigate,
      onRequestTerminate
    })

    const cardLabel = field('elapsed')?.parentElement?.querySelector('span')?.textContent
    expect(cardLabel, '卡片行标签 = 耗时').toBe('耗时')
    const cardLabels = rowLabelsOf(q<HTMLElement>('[data-card-rows]') as HTMLElement)
    expect(cardLabels, '卡片行标签含耗时').toContain('耗时')
    expect(cardLabels, '详情行不得再出现「时间」').not.toContain('时间')

    const drawer = openDetail()
    const meta = drawer.querySelector('[data-review-meta]') as HTMLElement | null
    expect(meta, '自检：抽屉 meta 区命中 > 0').not.toBeNull()
    expect(meta?.querySelector('[data-review-field="parent"]')?.textContent, '上级').toBe('主会话')
    expect(meta?.querySelector('[data-review-field="created"]')?.textContent, '创建').toBe('10-24 00:00')
    const drawerElapsed = meta?.querySelector('[data-review-field="elapsed"]') as HTMLElement | null
    expect(drawerElapsed?.textContent, '耗时 = 01:05').toBe('01:05')
    expect(
      drawerElapsed?.parentElement?.querySelector('span')?.textContent,
      '抽屉行标签 = 耗时'
    ).toBe('耗时')
    expect(meta?.querySelector('[data-review-field="tools"]')?.textContent, '工具 = 7').toBe('7')
    expect(
      meta?.querySelector('[data-review-field="lastTool"]')?.textContent,
      '最后工具真实值'
    ).toContain('bash · git status --short')
    expect(rowLabelsOf(meta as HTMLElement), '抽屉 meta 不得出现「时间」标签').not.toContain('时间')

    const footer = drawer.querySelector('[data-review-footer]') as HTMLElement | null
    expect(footer, '自检：抽屉 footer 命中 > 0').not.toBeNull()
    const jump = footer?.querySelector('[data-jump-session]') as HTMLButtonElement | null
    expect(jump, '抽屉跳转按钮存在').not.toBeNull()
    expect(jump?.disabled, '抽屉跳转可用').toBe(false)
    fireEvent.click(jump as HTMLButtonElement)
    expect(onNavigate, '抽屉跳转调用宿主回调').toHaveBeenCalledWith('w1')

    const terminate = footer?.querySelector('[data-cluster-action="terminate"]') as HTMLButtonElement | null
    expect(terminate, '抽屉终止按钮存在').not.toBeNull()
    expect(terminate?.disabled, 'running 节点抽屉终止可用').toBe(false)
    fireEvent.click(terminate as HTMLButtonElement)
    expect(onRequestTerminate, '抽屉终止调用宿主回调').toHaveBeenCalledWith('w1')

    // 红先证（反事实）：若仍是旧「时间」标签 / 抽屉缺工具行，本断言必抛
    expect(() =>
      expect(drawerElapsed?.parentElement?.querySelector('span')?.textContent).toBe('时间')
    ).toThrow()
    expect(() => expect(meta?.querySelector('[data-review-field="tools"]')).toBeNull()).toThrow()
  })

  it('depth>1 的抽屉保留分支行；只读默认禁跳，allowJump 显式放行', () => {
    const onNavigate = vi.fn()
    renderCard('w1a1', { childDetail: makeChildDetail() })
    const drawer = openDetail()
    expect(
      drawer.querySelector('[data-review-field="branch"]')?.textContent,
      '抽屉分支 = 根下第一层祖先'
    ).toBe('工作包甲')

    cleanup()
    renderCard('w1a', { readonly: true, onNavigate })
    expect(
      (q<HTMLButtonElement>('[data-jump-session]') as HTMLButtonElement).disabled,
      '只读默认仍禁跳（既有语义）'
    ).toBe(true)

    cleanup()
    renderCard('w1a', { readonly: true, allowJump: true, onNavigate })
    const jump = q<HTMLButtonElement>('[data-jump-session]') as HTMLButtonElement
    expect(jump.disabled, 'allowJump 显式放行只读跳转').toBe(false)
    expect(jump.getAttribute('title')?.length ?? 0, '可跳转时仍带 title').toBeGreaterThan(0)

    // 红先证（反事实）：allowJump 若仍被 readonly 吞掉，本断言必抛
    expect(() => expect(jump.disabled).toBe(true)).toThrow()
  })
})

