/**
 * F18 A5 / E4 —— 消息流委派组按类型归类收纳接线（J4a/J4b/J4c + I5 保留；变更档
 * .trae/documents/20261005_模块0_F18A5归类收纳UI接线.md）。
 *
 * 被测链：DelegationGroup 直接渲染（antd Collapse 真渲染；sections → collapseDelegationSections
 * A4 纯函数真实进测试；SubagentBlock mock 为轻桩 = 非被测叶子，f8/NxM 同口径）。
 *
 * 设计口径（变更档 §1.4，与 A2 钉定行为兼容）：
 * - 消息流侧「折叠」= 组级收起（既有 antd Collapse，I3/s2-b）+ **组头 omitted 徽标显式**
 *   （omittedTotal > 0 常驻组头，不静默）+ **组头点击展开直达全部条目**（含被省略条目——
 *   保 DelegationNxMAdversarial F18 A2/E1「点击组头 → 全部 8 条」永久回归资产）。
 * - I5 零改动：运行中不收起、收敛态可展开（allSettled 跃迁逻辑不碰）。
 *
 * 红先证（popper-sword-coding ⑤ / 手法 7）：修前跑 G1 ⇒ 红（Container 无 data-delegation-omitted
 * 属性、组头无「还有 X 条已收纳」徽标——反事实断言证明判据非恒真）。
 * R17 R2b（2026-10-12）：G1/G2/G4 双份红（got 16）根因 = 观测面重合（生产包装层 [data-block-id]
 *   × 轻桩同属性）——修 = 轻桩归还该属性（断言零修改；变更档 .trae/documents/20261011_模块8_R17_f19e5与f18a5修复.md）。
 * antd Collapse 展开经 CSSMotion：waitFor timeout 2000ms = motion ~300ms ×3 安全系数 + 轮询裕量
 * （标定依据照 DelegationNxMAdversarial E1B 同源先例）。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import zhCn from '@renderer/i18n/locales/zh-cn.json'
import DelegationGroup from '../DelegationGroup'

// 非被测叶子组件（保持被测链：DelegationGroup + antd Collapse + collapse 纯函数）；
// async 工厂内动态 import react（vi.mock 提升后顶层 import 绑定 TDZ 不可用）。
// R17 R2b：轻桩**不得**再携带 data-block-id——条目观测锚 = 生产包装层 GroupItem
// （DelegationGroup.tsx:228，每条目恰一命中）；桩同携该属性会与包装层重合 ⇒
// querySelectorAll 命中翻倍（16 = 8×2；2026-10-07 起长期红根因）。桩保留 id 文本便于调读。
vi.mock('../SubagentBlock', async () => {
  const { createElement } = await import('react')
  return {
    default: ({ block }: { block: SubagentMessageBlock }) => createElement('div', null, block.id)
  }
})

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

const GROUP_SELECTOR = '[data-gov-block="delegation-group"]'

/** 委派块工厂：kind governance ⇒ 单 role 节（同 NxM makeDel 口径），状态可注。 */
const makeDel = (id: string, status: MessageBlockStatus): SubagentMessageBlock => ({
  id,
  messageId: 'msg-a5',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-05T00:00:00.000Z',
  status,
  subagent: { name: `sub-${id}`, kind: 'governance' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: `child-${id}`,
  parentSessionId: 'ses-main'
})

const makeDels = (n: number, status: MessageBlockStatus): SubagentMessageBlock[] =>
  Array.from({ length: n }, (_, i) => makeDel(`A5-${i}`, status))

const blockIds = (container: HTMLElement): string[] =>
  // 观测面 = 生产包装层 GroupItem [data-block-id]（R17 R2b：轻桩已归还该属性——每条目恰一命中；
  // 真双渲染（同 id 双包装）仍以长度/成员断言被抓）
  Array.from(container.querySelectorAll('[data-block-id]')).map((el) => el.getAttribute('data-block-id') ?? '')

describe('F18 A5 / E4 消息流委派组归类收纳（J4a/J4b/J4c + I5）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('G1 J4a（RED 主锚）：8 条收敛默认阈值 6 ⇒ omitted 显式（组头徽标 + data 属性）+ 点组头展开全部 8 条', async () => {
    const { container } = renderWithI18n(
      <DelegationGroup delegations={makeDels(8, MessageBlockStatus.DONE)} parentDelegationId="ses-main" />
    )

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '器械自检：委派组在场（观测动作发生）').not.toBeNull()

    // J4a/J4b：omitted 显式——Container data 属性 + 组头徽标文案（修前均无 ⇒ RED）
    expect(group?.getAttribute('data-delegation-omitted'), 'J4a：组级 omitted 计数暴露').toBe('2')
    expect(screen.getByText(/还有 2 条已收纳/), 'J4b：omitted 徽标文案在 DOM').toBeInTheDocument()

    // 收敛态收起（既有 I3/s2-b，state 级锚）
    expect(container.querySelectorAll(`${GROUP_SELECTOR} .ant-collapse-item-active`)).toHaveLength(0)

    // 组头点击展开 ⇒ 直达全部 8 条（含被省略；A2/E1A 同语义）
    fireEvent.click(screen.getByText(/委派 \(/))
    await waitFor(
      () => {
        expect(container.querySelectorAll(`${GROUP_SELECTOR} .ant-collapse-item-active`), 'state 级展开').toHaveLength(1)
        expect(blockIds(container), 'J4a：组头点击展开全部条目').toHaveLength(8)
      },
      { timeout: 2000 }
    )
  })

  it('G2 J4b：展开后被省略条目（A5-6/A5-7）可见', async () => {
    const { container } = renderWithI18n(
      <DelegationGroup delegations={makeDels(8, MessageBlockStatus.DONE)} parentDelegationId="ses-main" />
    )
    fireEvent.click(screen.getByText(/委派 \(/))
    await waitFor(
      () => {
        const ids = blockIds(container)
        expect(ids, 'J4b：被省略条目展开后可见').toEqual(expect.arrayContaining(['A5-6', 'A5-7']))
        expect(ids).toHaveLength(8)
      },
      { timeout: 2000 }
    )
  })

  it('G3 J4c：windowLimit=3 注入 ⇒ omitted = 5；5 条（≤ 阈值）⇒ omitted = 0 无徽标', () => {
    const { container, unmount } = renderWithI18n(
      <DelegationGroup delegations={makeDels(8, MessageBlockStatus.DONE)} parentDelegationId="ses-main" windowLimit={3} />
    )
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group).not.toBeNull()
    // 配置通路：同数据 limit=3 ⇒ omitted = 8 − 3 = 5（可复算）
    expect(group?.getAttribute('data-delegation-omitted')).toBe('5')
    expect(screen.getByText(/还有 5 条已收纳/)).toBeInTheDocument()
    unmount()

    // 下界：5 条 ≤ 默认 6 ⇒ 不折叠（omitted=0、无徽标；unmount 后无跨 render 污染）
    const { container: c2 } = renderWithI18n(
      <DelegationGroup delegations={makeDels(5, MessageBlockStatus.DONE)} parentDelegationId="ses-main" />
    )
    const group2 = c2.querySelector(GROUP_SELECTOR)
    expect(group2?.getAttribute('data-delegation-omitted')).toBe('0')
    expect(screen.queryByText(/已收纳/)).not.toBeInTheDocument()
  })

  it('G4 I5 保留：8 条含 1 运行中 ⇒ 组默认展开且全部 8 条可见（运行可见不被收纳破坏）', async () => {
    const dels = makeDels(8, MessageBlockStatus.DONE)
    dels[7] = makeDel('A5-7', MessageBlockStatus.WRITING)
    const { container } = renderWithI18n(<DelegationGroup delegations={dels} parentDelegationId="ses-main" />)

    expect(container.querySelector(GROUP_SELECTOR)?.getAttribute('data-delegation-running')).toBe('1')
    // I5：运行中 ⇒ 默认展开（无需点击）+ 全部条目（含 omitted 面）可见
    await waitFor(
      () => {
        expect(container.querySelectorAll(`${GROUP_SELECTOR} .ant-collapse-item-active`), 'I5：运行态默认展开').toHaveLength(1)
        expect(blockIds(container), 'I5：运行态全部条目可见').toHaveLength(8)
      },
      { timeout: 2000 }
    )
  })
})
