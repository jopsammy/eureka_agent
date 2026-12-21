/**
 * F20 B6-2b / C1-T（2026-10-07）：半终止态 intent + 投影 + 组头计数统一——**先红后绿**资产。
 *
 * 依据：协同 MD `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`
 * §4.1（C1-1/1b/1c/1d）+ §10.2-4（组头计数统一状态机派生）+ spec §5.1 P1' v3
 * （机判锚 `[data-subagent-stopping]` / `[data-delegation-stopping]`；MB-2 双计数器）。
 *
 * 判据与红先证（§4.13 两跑制）：
 * - A 组（store 纯函数）：登记/TTL/清除——含**反事实红锚**（故意断言错期望、捕获 AssertionError，
 *   证明判据有区分力、非恒真；原始输出留痕 `test_reports/f20_live/b6/`）。
 * - B 组（SubagentBlock 投影）：有 intent ⇒「终止命令传递中」+ `data-subagent-stopping`；
 *   无 intent / 已终态 ⇒ 不投影（终态即清）。
 * - C 组（DelegationGroup 组头）：running/stopping 双计数器（状态机派生 + intent 叠加）；
 *   UNKNOWN 不再计运行中（口径统一）；半终止期间不收起。
 * - 被测目标实现前跑 ⇒ 组件/生产者用例应为红（AssertionError），实现后转绿。
 */
import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  clearSubagentStopIntent,
  deriveSubagentStopping,
  isSubagentStopIntentActive,
  markSubagentStopIntents,
  resetSubagentStopIntents,
  STOP_INTENT_TTL_MS
} from '@renderer/store/subagentStopIntent'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

import DelegationGroup from '../DelegationGroup'
import SubagentBlock from '../SubagentBlock'

// 非被测依赖：跳转事件桩（SubagentBlock 依赖 EventEmitter）
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn() }
}))

// i18n 恒等桩：断言落在 i18n 键上（文案归属 locale 文件，非组件职责）
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }))

const GROUP_SELECTOR = '[data-gov-block="delegation-group"]'

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-07T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'Homura', kind: 'governance' },
  ref: 'S2:步1',
  childSessionId: 'child-1',
  task: '写入治理锚点 S2:步1',
  ...overrides
})

const makeDel = (id: string, status: MessageBlockStatus): SubagentMessageBlock => ({
  id,
  messageId: 'msg-c1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-07T00:00:00.000Z',
  status,
  subagent: { name: `sub-${id}`, kind: 'governance' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: `child-${id}`,
  parentSessionId: 'ses-main'
})

/** 反事实红锚工具：执行「故意断言错的期望」，返回捕获到的 AssertionError（须非空）。 */
const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

const logRedAnchor = (label: string, error: unknown): void => {
  console.log(`[C1-T 红锚] ${label} 反事实 AssertionError:`, error instanceof Error ? error.message : String(error))
}

beforeEach(() => {
  resetSubagentStopIntents()
})

afterEach(() => {
  resetSubagentStopIntents()
})

// ============ A：半终止态 intent（store 纯函数 + 反事实红锚）============
describe('C1-1 半终止态 intent（呈现层上下文；不写状态机/块 status）', () => {
  it('A1 登记派生：无 intent 不派生（红锚真实 AssertionError）→ 登记 + 未终态 ⇒ 终止中；块终态 ⇒ 派生失效', () => {
    expect(deriveSubagentStopping('child-1', true), '未登记 ⇒ 不派生（负例）').toBe(false)

    // 红锚（反事实）：对「未登记」状态故意断言派生为 true —— 期望 AssertionError（判据有区分力）
    const red = captureCounterfactualError(() => {
      expect(deriveSubagentStopping('child-1', true)).toBe(true)
    })
    expect(red, '红锚：反事实断言必须抛出 AssertionError').toBeInstanceOf(Error)
    logRedAnchor('A1', red)

    markSubagentStopIntents(['child-1'])
    expect(deriveSubagentStopping('child-1', true), '登记 + 未终态 ⇒ 派生终止中').toBe(true)
    expect(deriveSubagentStopping('child-1', false), '块已终态 ⇒ 派生失效（终态即清）').toBe(false)
    expect(deriveSubagentStopping(null, true), '无 childSessionId ⇒ 不派生').toBe(false)
  })

  it('A2 TTL 30s：保鲜期内在场、越界失效（红锚：对过期状态断言在场 ⇒ AssertionError）', () => {
    const at = 1_000
    markSubagentStopIntents(['child-ttl'], at)
    expect(
      isSubagentStopIntentActive('child-ttl', at + STOP_INTENT_TTL_MS),
      '边界（=TTL）仍在场'
    ).toBe(true)

    // 红锚（反事实）：对「已过期」状态故意断言在场 —— 期望 AssertionError
    const red = captureCounterfactualError(() => {
      expect(isSubagentStopIntentActive('child-ttl', at + STOP_INTENT_TTL_MS + 1)).toBe(true)
    })
    expect(red, '红锚：TTL 越界反事实断言必须抛出 AssertionError').toBeInstanceOf(Error)
    logRedAnchor('A2', red)

    expect(isSubagentStopIntentActive('child-ttl', at + STOP_INTENT_TTL_MS + 1), '越界（>TTL）⇒ 失效').toBe(false)
  })

  it('A3 清除幂等：清除后不在场；重复清除不抛（确证收口路径）', () => {
    markSubagentStopIntents(['child-1', 'child-2'])
    expect(isSubagentStopIntentActive('child-1')).toBe(true)
    clearSubagentStopIntent('child-1')
    clearSubagentStopIntent('child-1')
    expect(isSubagentStopIntentActive('child-1')).toBe(false)
    expect(isSubagentStopIntentActive('child-2'), '清除按 id 隔离').toBe(true)
  })
})

// ============ B：SubagentBlock 投影（「终止命令传递中」+ data-subagent-stopping）============
describe('C1-1c SubagentBlock 半终止态投影', () => {
  it('B1 有 intent + WRITING ⇒ 文案「终止命令传递中」+ data-subagent-stopping（add-only 锚）', () => {
    markSubagentStopIntents(['child-1'])
    const { container } = render(<SubagentBlock block={makeBlock()} />)

    expect(screen.getByText('message.subagent.stopping')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
    expect(container.querySelector('[data-subagent-stopping="true"]')).not.toBeNull()
  })

  it('B2 无 intent + WRITING ⇒ 原「委派中」文案、无 stopping 锚（红锚：反事实断言捕获）', () => {
    const { container } = render(<SubagentBlock block={makeBlock()} />)

    expect(container.querySelector('[data-subagent-stopping]'), '无 intent ⇒ 锚缺席').toBeNull()
    expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()

    // 红锚（反事实）：无 intent 状态故意断言 stopping 锚在场 —— 期望 AssertionError
    const red = captureCounterfactualError(() => {
      expect(container.querySelector('[data-subagent-stopping]')).not.toBeNull()
    })
    expect(red, '红锚：stopping 锚判据必须能判无').toBeInstanceOf(Error)
    logRedAnchor('B2', red)
  })

  it('B3 有 intent 但块已终态（FAILED）⇒ 不投影（终态即清；失败面语义不被污染）', () => {
    markSubagentStopIntents(['child-1'])
    const { container } = render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.FAILED })} />)

    expect(container.querySelector('[data-subagent-stopping]')).toBeNull()
    expect(screen.getByText('message.subagent.failed')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.stopping')).not.toBeInTheDocument()
  })
})

// ============ C：DelegationGroup 组头（双计数器 + 口径统一）============
describe('C1-1d DelegationGroup 组头半终止态与计数统一', () => {
  it('C1 无 intent：3×WRITING ⇒ running=3、无 stopping 锚（红锚：反事实断言捕获）', () => {
    const dels = [makeDel('A', MessageBlockStatus.WRITING), makeDel('B', MessageBlockStatus.WRITING), makeDel('C', MessageBlockStatus.WRITING)]
    const { container } = render(<DelegationGroup delegations={dels} parentDelegationId="ses-main" />)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '器械自检：委派组在场').not.toBeNull()
    expect(group?.getAttribute('data-delegation-running')).toBe('3')
    expect(container.querySelector('[data-delegation-stopping]')).toBeNull()

    // 红锚（反事实）：无 intent 状态故意断言 stopping 锚在场 —— 期望 AssertionError
    const red = captureCounterfactualError(() => {
      expect(container.querySelector('[data-delegation-stopping]')).not.toBeNull()
    })
    expect(red, '红锚：组头 stopping 锚判据必须能判无').toBeInstanceOf(Error)
    logRedAnchor('C1', red)
  })

  it('C2 登记 intent：running=0 ∧ stopping=3（锚值 = 计数）∧ 半终止期间不收起（MB-2 双计数器）', () => {
    const dels = [makeDel('A', MessageBlockStatus.WRITING), makeDel('B', MessageBlockStatus.WRITING), makeDel('C', MessageBlockStatus.WRITING)]
    markSubagentStopIntents(['child-A', 'child-B', 'child-C'])
    const { container } = render(<DelegationGroup delegations={dels} parentDelegationId="ses-main" />)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group?.getAttribute('data-delegation-running'), '点击瞬间「N 运行中」归零').toBe('0')
    const badge = container.querySelector('[data-delegation-stopping]')
    expect(badge, '半终止锚在场（MB-1 命中 >0）').not.toBeNull()
    expect(badge?.getAttribute('data-delegation-stopping'), 'stopping 计数可判读').toBe('3')
    expect(screen.getByText('message.subagent.groupStopping')).toBeInTheDocument()
    // 半终止期间不得收起（allSettled = running==0 ∧ stopping==0）
    expect(container.querySelectorAll(`${GROUP_SELECTOR} .ant-collapse-item-active`), '半终止仍展开').toHaveLength(1)
  })

  it('C3 UNKNOWN 块不再计运行中（口径统一状态机派生；旧口径计 1 ⇒ 红锚）', () => {
    const dels = [makeDel('U', MessageBlockStatus.UNKNOWN), makeDel('D', MessageBlockStatus.DONE)]
    const { container } = render(<DelegationGroup delegations={dels} parentDelegationId="ses-main" />)

    const group = container.querySelector(GROUP_SELECTOR)
    // 唯一状态机：unknown 为终态（非运行）；旧「非 DONE/FAILED 即运行中」口径会计 1
    expect(group?.getAttribute('data-delegation-running'), 'UNKNOWN 不计运行').toBe('0')
    expect(group?.getAttribute('data-delegation-done'), 'DONE 计数不受影响').toBe('1')
    expect(group?.getAttribute('data-delegation-failed')).toBe('0')
  })
})
