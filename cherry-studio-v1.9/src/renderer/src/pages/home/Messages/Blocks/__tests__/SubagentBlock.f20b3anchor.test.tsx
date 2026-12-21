/**
 * F20 批3 Track R（2026-10-12）——D-6 委派卡/委派组 DOM 状态锚（MDLT 判据依赖）。
 *
 * 变更档：.trae/documents/20261012_模块8_F20子会话委派态修复批.md
 * 主档（根因）：.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md §四 通道B盲区③。
 *
 * 红先证（popper-sword-coding ⑤）：修前 SubagentBlock/DelegationGroup 根节点均无
 * data-delegation-status 属性 ⇒ 锚断言红（null ≠ 枚举值）。
 * 锚契约：取**状态机九态枚举**（coerceLegacyState(block.status)），与文案（i18n）解耦；
 * Wave-3 机判换算：主档预告口径 ∉{done,failed} ⇔ 本锚 ∉{succeeded,failed,cancelled}。
 * 组级 rollup：running>0∨stopping>0→running；failed>0→failed；全 done→succeeded；否则 unknown。
 *
 * DelegationGroup 内渲染真实 SubagentBlock（非被测叶子不断链——组锚与卡锚同屏互证）。
 */
import { render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import DelegationGroup from '../DelegationGroup'
import SubagentBlock from '../SubagentBlock'

const mocks = vi.hoisted(() => ({
  emit: vi.fn()
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: mocks.emit }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-f20b3-1',
  messageId: 'msg-f20b3',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'general', kind: 'task' },
  ref: 'T3:步1',
  childSessionId: 'child-f20b3-1',
  task: '写第一章',
  ...overrides
})

describe('F20 批3 D-6：委派卡 data-delegation-status（状态机枚举，与文案解耦）', () => {
  beforeEach(() => {
    mocks.emit.mockClear()
  })

  it('RED-3 四态枚举：writing→running / done→succeeded / failed→failed / unknown→unknown', () => {
    const cases: Array<[MessageBlockStatus, string]> = [
      [MessageBlockStatus.WRITING, 'running'],
      [MessageBlockStatus.DONE, 'succeeded'],
      [MessageBlockStatus.FAILED, 'failed'],
      [MessageBlockStatus.UNKNOWN, 'unknown']
    ]
    for (const [status, expected] of cases) {
      const { container } = render(<SubagentBlock block={makeBlock({ status })} />)
      const card = container.querySelector('[data-gov-block="delegated-block"]')
      expect(card, `器械自检：委派卡在场（status=${status}）`).not.toBeNull()
      expect(card?.getAttribute('data-delegation-status'), `status=${status} ⇒ 锚=${expected}`).toBe(expected)
    }
  })

  it('附加枚举钉定：paused→blocked / pending→requested / processing→spawning', () => {
    const cases: Array<[MessageBlockStatus, string]> = [
      [MessageBlockStatus.PAUSED, 'blocked'],
      [MessageBlockStatus.PENDING, 'requested'],
      [MessageBlockStatus.PROCESSING, 'spawning']
    ]
    for (const [status, expected] of cases) {
      const { container } = render(<SubagentBlock block={makeBlock({ status })} />)
      expect(
        container.querySelector('[data-gov-block="delegated-block"]')?.getAttribute('data-delegation-status'),
        `status=${status} ⇒ 锚=${expected}`
      ).toBe(expected)
    }
  })

  it('反事实红锚：done 块断言 running 必炸（判据非恒真）', () => {
    const { container } = render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.DONE })} />)
    const value = container.querySelector('[data-gov-block="delegated-block"]')?.getAttribute('data-delegation-status')
    let red: unknown
    try {
      expect(value).toBe('running')
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
    console.log('[F20B3 红锚] done≠running 反事实:', red instanceof Error ? red.message : String(red))
  })
})

describe('F20 批3 D-6：委派组 data-delegation-status（rollup 枚举）', () => {
  const makeDel = (id: string, status: MessageBlockStatus): SubagentMessageBlock =>
    makeBlock({ id, status, childSessionId: `child-${id}`, ref: `ref-${id}` })

  const groupAnchor = (container: HTMLElement): string | null =>
    container.querySelector('[data-gov-block="delegation-group"]')?.getAttribute('data-delegation-status') ?? null

  it('RED-3 组级：含运行块 ⇒ running；全 done ⇒ succeeded；done+failed ⇒ failed', () => {
    // 含运行块（1 running + 1 done）⇒ running
    const mixed = render(
      <DelegationGroup
        delegations={[makeDel('g-run', MessageBlockStatus.WRITING), makeDel('g-done', MessageBlockStatus.DONE)]}
        parentDelegationId="ses-main"
      />
    )
    expect(groupAnchor(mixed.container), 'running>0 ⇒ 组锚=running').toBe('running')

    // 全 done ⇒ succeeded
    const allDone = render(
      <DelegationGroup
        delegations={[makeDel('g-d1', MessageBlockStatus.DONE), makeDel('g-d2', MessageBlockStatus.DONE)]}
        parentDelegationId="ses-main"
      />
    )
    expect(groupAnchor(allDone.container), '全 done ⇒ 组锚=succeeded').toBe('succeeded')

    // done + failed（无运行）⇒ failed（失败不得静默入 succeeded）
    const withFailed = render(
      <DelegationGroup
        delegations={[makeDel('g-d3', MessageBlockStatus.DONE), makeDel('g-f1', MessageBlockStatus.FAILED)]}
        parentDelegationId="ses-main"
      />
    )
    expect(groupAnchor(withFailed.container), '含失败且无运行 ⇒ 组锚=failed').toBe('failed')
  })

  it('反事实红锚：全 done 组断言 running 必炸（判据非恒真）', () => {
    const { container } = render(
      <DelegationGroup
        delegations={[makeDel('g-cf', MessageBlockStatus.DONE)]}
        parentDelegationId="ses-main"
      />
    )
    const value = groupAnchor(container)
    let red: unknown
    try {
      expect(value).toBe('running')
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
    console.log('[F20B3 红锚] 全done组≠running 反事实:', red instanceof Error ? red.message : String(red))
  })
})
