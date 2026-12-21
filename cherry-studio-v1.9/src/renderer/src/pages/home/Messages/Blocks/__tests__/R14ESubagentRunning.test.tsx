/**
 * F21 R14 E（案6）——子会话运行标识（消息流面）红绿锚：
 * ① SubagentBlock writing 分支机判锚 `data-subagent-running`（add-only，视觉不动）；
 * ② DelegationGroup 组头呼吸点（running > 0 ⇒ 锚在场；全终态 ⇒ 缺席）；
 * ③ 共享 RunningPulse 组件（含 reduced-motion 降级）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14E_工作态演出与运行标识.md
 * 依据：test_reports/f21/r14/l4/DESIGN_DETAIL.md §2.2（判定唯一源 + 测试判据）。
 *
 * 红先证：判据带反事实侧（缺席翻转为在场断言 ⇒ AssertionError）。
 * 器械自检：每案先断言观测锚命中 > 0 或目标元素在场。
 */
import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import RunningPulse from '@renderer/components/RunningPulse'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

import DelegationGroup from '../DelegationGroup'
import SubagentBlock from '../SubagentBlock'

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn() }
}))
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }))

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

const RUNNING_SELECTOR = '[data-subagent-running="true"]'
const GROUP_SELECTOR = '[data-gov-block="delegation-group"]'

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-r14e',
  messageId: 'msg-r14e',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-11T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'Explorer', kind: 'worker' },
  ref: 'R14E:步1',
  childSessionId: 'child-r14e',
  task: 'R14E 运行标识',
  ...overrides
})

const makeDel = (id: string, status: MessageBlockStatus): SubagentMessageBlock => ({
  id: `blk-${id}`,
  messageId: 'msg-r14e-group',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-11T00:00:00.000Z',
  status,
  subagent: { name: `sub-${id}`, kind: 'worker' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: `child-${id}`,
  parentSessionId: 'ses-main'
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('R14E 案6 — SubagentBlock 运行锚（writing 分支）', () => {
  it('B1 writing ⇒ data-subagent-running 锚在场；done ⇒ 缺席（反事实红锚）', () => {
    const { container, unmount } = render(<SubagentBlock block={makeBlock()} />)
    expect(container.querySelector('[data-subagent-running="true"]'), 'writing ⇒ 锚在场').not.toBeNull()
    expect(screen.getByText('message.subagent.writing'), '器械自检：writing 文案在场').toBeInTheDocument()
    unmount()

    const done = render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.DONE })} />)
    expect(done.container.querySelector(RUNNING_SELECTOR), 'done ⇒ 锚缺席').toBeNull()

    // 反事实红锚：终态缺席态翻转为「断言在场」必须炸
    const red = captureCounterfactualError(() => {
      expect(done.container.querySelector(RUNNING_SELECTOR)).not.toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R14E 红锚] B1 反事实:', red instanceof Error ? red.message : String(red))
  })
})

describe('R14E 案6 — DelegationGroup 组头呼吸点', () => {
  it('C1 running=2 ⇒ 组头锚在场（配合 N·M 计数）；全终态 ⇒ 缺席', () => {
    const dels = [makeDel('A', MessageBlockStatus.WRITING), makeDel('B', MessageBlockStatus.WRITING)]
    const { container, unmount } = render(<DelegationGroup delegations={dels} parentDelegationId="ses-main" />)
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '器械自检：委派组在场').not.toBeNull()
    expect(group?.getAttribute('data-delegation-running')).toBe('2')
    expect(group?.querySelector(RUNNING_SELECTOR), 'running>0 ⇒ 呼吸点在场').not.toBeNull()
    unmount()

    const settled = render(
      <DelegationGroup
        delegations={[makeDel('C', MessageBlockStatus.DONE), makeDel('D', MessageBlockStatus.FAILED)]}
        parentDelegationId="ses-main"
      />
    )
    const settledGroup = settled.container.querySelector(GROUP_SELECTOR)
    expect(settledGroup?.getAttribute('data-delegation-running')).toBe('0')
    expect(settledGroup?.querySelector(RUNNING_SELECTOR), '全终态 ⇒ 呼吸点缺席').toBeNull()

    // 反事实红锚
    const red = captureCounterfactualError(() => {
      expect(settledGroup?.querySelector(RUNNING_SELECTOR)).not.toBeNull()
    })
    expect(red).toBeInstanceOf(Error)
    console.log('[R14E 红锚] C1 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('C2 状态机对账：UNKNOWN（终态）不计运行 ⇒ 无呼吸点（防旧口径回退）', () => {
    const { container } = render(
      <DelegationGroup
        delegations={[makeDel('U', MessageBlockStatus.UNKNOWN), makeDel('E', MessageBlockStatus.DONE)]}
        parentDelegationId="ses-main"
      />
    )
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group?.getAttribute('data-delegation-running'), 'UNKNOWN 不计运行').toBe('0')
    expect(group?.querySelector(RUNNING_SELECTOR), '无运行 ⇒ 锚缺席').toBeNull()
  })
})

describe('R14E 案6 — RunningPulse 组件（呼吸 + 降级）', () => {
  const mockMatchMedia = (reduced: boolean) => {
    vi.spyOn(window, 'matchMedia').mockImplementation(
      (query: string) =>
        ({
          matches: reduced && query.includes('prefers-reduced-motion'),
          media: query,
          onchange: null,
          addListener: vi.fn(),
          removeListener: vi.fn(),
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
          dispatchEvent: vi.fn(() => false)
        }) as unknown as MediaQueryList
    )
  }

  it('D1 常态：锚在场 + 动画在场', () => {
    mockMatchMedia(false)
    const { container } = render(<RunningPulse />)
    const dot = container.querySelector(RUNNING_SELECTOR) as HTMLElement
    expect(dot, '器械自检：锚命中 > 0').not.toBeNull()
    expect(getComputedStyle(dot).animationName).not.toBe('none')
  })

  it('D2 reduced-motion：动画停 + 「运行中」静态文字在场', () => {
    mockMatchMedia(true)
    const { container } = render(<RunningPulse />)
    const dot = container.querySelector(RUNNING_SELECTOR) as HTMLElement
    expect(dot).not.toBeNull()
    expect(getComputedStyle(dot).animationName, '降级动画关闭').toBe('none')
    expect(screen.getByText('运行中'), '降级静态文字在场').toBeInTheDocument()
  })
})
