import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import SubagentBlock from '../SubagentBlock'

const mocks = vi.hoisted(() => ({
  emit: vi.fn()
}))

// 跳转事件断言用：捕获 emit 调用（NAVIGATE_SUBAGENT payload）
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: mocks.emit }
}))

// i18n 恒等桩：断言落在 i18n 键上（文案归属 locale 文件，非组件职责）
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-08-26T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'Homura', kind: 'governance' },
  ref: 'S2:步1',
  childSessionId: 'child-1',
  task: '写入治理锚点 S2:步1',
  ...overrides
})

// 方案C §7.4 五场景的块层落点（2026-08-26）：
// - 场景 3「呼吸动效」= WRITING 态盾牌脉冲 + shimmer 流动文案（此处断言 WRITING 渲染分支在场）
// - 场景 5「unknown」语义消亡：走同一管道后渲染态只剩事件驱动三态，
//   组件约定「非 DONE/FAILED 一律按委派中（writing）渲染」——断言未知中间态不会渲染成无法识别的死态
describe('SubagentBlock 三态渲染（§7.4 场景 3/5 块层映射）', () => {
  beforeEach(() => {
    mocks.emit.mockClear()
  })

  it('WRITING：渲染委派中分支（脉冲盾牌 + 流动文案），无完成/失败出口', () => {
    render(<SubagentBlock block={makeBlock()} />)

    expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.done')).not.toBeInTheDocument()
    expect(screen.queryByText('message.subagent.failed')).not.toBeInTheDocument()
  })

  it('场景5 映射：未知中间态（非 DONE/FAILED）一律按委派中渲染，不产生死态', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.PROCESSING })} />)

    expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.failed')).not.toBeInTheDocument()
  })

  it('DONE：渲染完成分支，「在委派区查看」按钮发出 NAVIGATE_SUBAGENT 跳转事件', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.DONE })} />)

    expect(screen.getByText('message.subagent.done')).toBeInTheDocument()

    const navigateButton = screen.getByText('message.subagent.viewInDelegation').closest('button')
    expect(navigateButton).not.toBeNull()
    expect(navigateButton).toBeEnabled()

    fireEvent.click(navigateButton as HTMLButtonElement)
    expect(mocks.emit).toHaveBeenCalledTimes(1)
    expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', { childSessionId: 'child-1', ref: 'S2:步1' })
  })

  it('DONE 但缺 childSessionId：跳转按钮禁用且不发事件', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.DONE, childSessionId: undefined })} />)

    const navigateButton = screen.getByText('message.subagent.viewInDelegation').closest('button')
    expect(navigateButton).toBeDisabled()

    fireEvent.click(navigateButton as HTMLButtonElement)
    // 组件本身不拦点击（disabled 由浏览器生效），此处只断言禁用态在场
  })

  it('FAILED：渲染失败分支并展示结论/错误摘要（停止全停收口的人类中止落点）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.FAILED, decision: '人类中止' })} />)

    expect(screen.getByText('message.subagent.failed')).toBeInTheDocument()
    expect(screen.getByText('人类中止')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
  })

  // F19 批次2 Task 2（E1）：第三态（历史重放·未判定）——restored 重放块的显式未判定态，
  // 区别于 FAILED（真失败）/ DONE（成功）/ WRITING（委派中）。变更档 20261005_模块0_F19E1委派误显第三态.md。
  it('UNKNOWN 第三态：渲染「历史重放·未判定」分支（非委派中/非失败/非完成）+ decision 摘要', () => {
    render(
      <SubagentBlock
        block={makeBlock({
          status: MessageBlockStatus.UNKNOWN,
          decision: '状态对账：历史会话重放（非本回合实时委派），已显式结算为未判定'
        })}
      />
    )

    expect(screen.getByText('message.subagent.restoredUnknown')).toBeInTheDocument()
    // 三态互斥：第三态 ≠ 委派中（V1.2 上屏词表区分）/ ≠ 失败（V1.1）/ ≠ 完成（C2 fail-loud）
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
    expect(screen.queryByText('message.subagent.failed')).not.toBeInTheDocument()
    expect(screen.queryByText('message.subagent.done')).not.toBeInTheDocument()
    // decision 摘要可见（人类可辨认「为何未判定」）
    expect(screen.getByText(/历史会话重放/)).toBeInTheDocument()
  })

  it('UNKNOWN 第三态守护：其余未知中间态（PROCESSING 等）仍按委派中渲染（场景5 语义不回退）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.PROCESSING })} />)

    expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.restoredUnknown')).not.toBeInTheDocument()
  })
})

// ============ F19 E2 / 3.4（V2.4，2026-10-05）：状态机四桶分类（渲染判定健壮）============
// 依据：f19 spec §四 E2.1 子因④——布尔级联「非 done/failed 即委派中」把 legacy
// 'success'/'error' token 与一切未识别值淹没进「委派中」= 滞留在呈现层的投影。
// 修前红（e2_r1_renderer_red.log）：三类 token 均渲染「委派中」（级联无第四桶）。
// 变更档：20261005_模块0_F19E2滞留正在委派收敛.md
describe('F19 E2 / 3.4（V2.4）：状态机四桶分类（渲染判定健壮）', () => {
  beforeEach(() => {
    mocks.emit.mockClear()
  })

  it('legacy SUCCESS token ⇒ 完成分支（不再淹没进委派中——V2.4 修前红锚）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.SUCCESS })} />)

    expect(screen.getByText('message.subagent.done')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
    expect(screen.queryByText('message.subagent.restoredUnknown')).not.toBeInTheDocument()
  })

  it('legacy ERROR token ⇒ 失败分支（不再淹没进委派中）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.ERROR, decision: '遗留错误结论' })} />)

    expect(screen.getByText('message.subagent.failed')).toBeInTheDocument()
    expect(screen.getByText('遗留错误结论')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
  })

  it('未识别遗留 token ⇒ 未判定分支（第三态载体——不冒充成功、不滞留委派中）', () => {
    render(<SubagentBlock block={makeBlock({ status: 'weird-legacy-token' as MessageBlockStatus })} />)

    expect(screen.getByText('message.subagent.restoredUnknown')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
    expect(screen.queryByText('message.subagent.done')).not.toBeInTheDocument()
    expect(screen.queryByText('message.subagent.failed')).not.toBeInTheDocument()
  })

  it('PAUSED（blocked=等待人类）⇒ 仍按委派中渲染（活跃族保留——反例守护）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.PAUSED })} />)

    expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.restoredUnknown')).not.toBeInTheDocument()
  })
})
