/**
 * F20 批4 Track R（R-2/B7）——组头聚合计数修正：UNKNOWN 卡不得被「已完成」文案冒充。
 *
 * 主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §六 B7（意外捕获：
 * 运行期实证「委派 (2 · 0 运行中) 2 个委派已完成」而核 busy 全含——UNKNOWN 卡计入
 * 完成观感，人类「看不出完成还是失败」的直接来源之一）。
 * 变更档：.trae/documents/20261013_模块8_F20批4渲染层修复批.md §2.3
 *
 * 证伪结构（popper-sword-coding，先红资产）：
 *   - 被证对象 = 真 DelegationGroup（真 i18n zh-cn 资源；SubagentBlock 轻桩 = f18a5 同口径）。
 *   - 证伪输入 = 2 张 UNKNOWN 卡（busy 期栖息形态——核侧真在跑、呈现侧 UNKNOWN）。
 *   - 反事实断言 = 「收敛摘要不得宣称已完成 + unknown 单列机判锚在场」——现状
 *     allSettled(running==0∧stopping==0)=true ∧ failed==0 ⇒ groupSummary「N 个委派已完成」
 *     ⇒ 预期红（摘要冒充完成 + data-delegation-unknown 锚缺失）。
 *   - **本文件是批4 修复（刀1② B7）的 RED 基线：修复后应翻绿。**
 *
 * 器械自检（红前必须成立）：组在场 + data-delegation-running=0 + data-delegation-status
 * ='unknown'（rollup 锚本就正确——证红仅来自「摘要文案 + unknown 锚缺失」而非整组失灵）。
 * harness 与 DelegationGroup.f18a5.test.tsx 同法。
 */
import { render, screen } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import DelegationGroup from '../DelegationGroup'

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

const makeDel = (id: string, status: MessageBlockStatus): SubagentMessageBlock => ({
  id,
  messageId: 'msg-b4',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-13T00:00:00.000Z',
  status,
  subagent: { name: `sub-${id}`, kind: 'governance' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: `child-${id}`,
  parentSessionId: 'ses-main'
})

describe('F20 批4 R-2（B7）：组头聚合——UNKNOWN 卡既不算运行也不算完成', () => {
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

  it('R2-1（RED 主锚）：2 张 UNKNOWN 卡（busy 期栖息）⇒ 摘要不得宣称已完成 + unknown 单列锚在场', () => {
    const { container } = renderWithI18n(
      <DelegationGroup
        delegations={[makeDel('B4-u1', MessageBlockStatus.UNKNOWN), makeDel('B4-u2', MessageBlockStatus.UNKNOWN)]}
        parentDelegationId="ses-main"
      />
    )

    const group = container.querySelector(GROUP_SELECTOR)
    // 器械自检：组在场 + rollup 锚本就正确（unknown）+ running=0——红仅来自摘要冒充
    expect(group, '自检：委派组在场（观测动作发生）').not.toBeNull()
    expect(group?.getAttribute('data-delegation-running'), '自检：running 计数 = 0').toBe('0')
    expect(group?.getAttribute('data-delegation-status'), '自检：组 rollup 锚 = unknown（本就正确）').toBe('unknown')

    // ── 反事实断言（B7 证伪记录本体）─────────────────────────────────────────
    // 现状：allSettled ∧ failed==0 ⇒ groupSummary「2 个委派已完成」——UNKNOWN 卡被
    // 完成文案冒充（核 busy 全含 = 观感分叉）。修复后：unknown 单列 ⇒ 中性「未判定」文案。
    expect(
      screen.queryByText(/个委派已完成/),
      'B7 反事实：收敛摘要不得对 UNKNOWN 卡宣称「已完成」'
    ).not.toBeInTheDocument()
    expect(screen.getByText(/未判定/), 'B7 反事实：unknown 单列中性文案在场').toBeInTheDocument()
    expect(group?.getAttribute('data-delegation-unknown'), 'B7 反事实：unknown 单列机判锚在场').toBe('2')
  })

  it('R2-2：1 done + 1 unknown ⇒ 摘要不得宣称「全部已完成」（done 不得吞并 unknown）', () => {
    const { container } = renderWithI18n(
      <DelegationGroup
        delegations={[makeDel('B4-d1', MessageBlockStatus.DONE), makeDel('B4-u1', MessageBlockStatus.UNKNOWN)]}
        parentDelegationId="ses-main"
      />
    )

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group?.getAttribute('data-delegation-done'), '自检：done 计数 = 1').toBe('1')
    expect(group?.getAttribute('data-delegation-unknown'), '自检：unknown 计数 = 1').toBe('1')

    expect(screen.queryByText(/个委派已完成/), '反事实：混合 done+unknown 不得宣称全部完成').not.toBeInTheDocument()
    expect(screen.getByText(/未判定/), '反事实：未判定计数在场').toBeInTheDocument()
  })

  it('R2-3（对照）：全 done 组保持既有「已完成」摘要 + unknown 锚 = 0（修后恒绿；锚属修复契约面）', () => {
    const { container } = renderWithI18n(
      <DelegationGroup
        delegations={[makeDel('B4-d1', MessageBlockStatus.DONE), makeDel('B4-d2', MessageBlockStatus.DONE)]}
        parentDelegationId="ses-main"
      />
    )
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group?.getAttribute('data-delegation-done')).toBe('2')
    expect(group?.getAttribute('data-delegation-unknown')).toBe('0')
    expect(group?.getAttribute('data-delegation-status')).toBe('succeeded')
    expect(screen.getByText(/2 个委派已完成/), '对照：全 done 组既有摘要保持').toBeInTheDocument()
  })
})
