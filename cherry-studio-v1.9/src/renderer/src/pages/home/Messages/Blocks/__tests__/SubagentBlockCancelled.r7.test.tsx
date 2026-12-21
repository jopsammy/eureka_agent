import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { clearTerminalFacts, rememberTerminalFact } from '@renderer/services/subagent/terminalFacts'
import { MessageBlockType, type MessageBlockStatus, type SubagentMessageBlock } from '@renderer/types/newMessage'

import SubagentBlock from '../SubagentBlock'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const block: SubagentMessageBlock = {
  id: 'blk-r7',
  messageId: 'msg-r7',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-25T00:00:00.000Z',
  status: 'cancelled' as MessageBlockStatus,
  subagent: { name: 'worker', kind: 'task' },
  ref: 'S2:R7',
  childSessionId: 'child-r7',
  task: '任务',
  decision: '人类终止 · 方向不对 · 方向调整，先停一下'
}

describe('R7 主会话子代理卡终止态', () => {
  it('cancelled 显示已终止，不显示运行中', () => {
    render(<SubagentBlock block={block} />)
    expect(screen.getByText('message.subagent.cancelled')).toBeInTheDocument()
    expect(screen.getByText('人类终止 · 方向不对 · 方向调整，先停一下')).toBeInTheDocument()
    expect(screen.queryByText('message.subagent.writing')).not.toBeInTheDocument()
    expect(() => expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()).toThrow()
  })
})

/** f27 R8 E4：块级 run 有效性门 + legacy 来源标注。 */
describe('R8 E4 主会话子代理卡 run 有效性门', () => {
  beforeEach(() => {
    clearTerminalFacts()
  })

  it('旧 run fact 早于块 createdAt ⇒ 显示运行中（不被旧终止压制）', () => {
    rememberTerminalFact('child-e4-newrun', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    const newRunBlock: SubagentMessageBlock = {
      ...block,
      id: 'blk-e4-newrun',
      childSessionId: 'child-e4-newrun',
      createdAt: '2026-10-25T10:05:00.000Z',
      status: 'writing' as MessageBlockStatus,
      decision: ''
    }
    render(<SubagentBlock block={newRunBlock} />)
    expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()
    expect(() => expect(screen.getByText('message.subagent.cancelled')).toBeInTheDocument()).toThrow()
  })

  it('legacy fact（无 run 起点）仍压制并显式标注历史记录', () => {
    rememberTerminalFact('child-e4-legacy', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    const legacyBlock: SubagentMessageBlock = {
      ...block,
      id: 'blk-e4-legacy',
      childSessionId: 'child-e4-legacy',
      createdAt: '2026-10-25T09:00:00.000Z',
      status: 'writing' as MessageBlockStatus
    }
    render(<SubagentBlock block={legacyBlock} />)
    expect(screen.getByText('message.subagent.cancelled')).toBeInTheDocument()
    expect(screen.getByText(/历史记录（无 run 起点）/)).toBeInTheDocument()
  })

  it('R8-R.5（防反向）：restored replay 块即使 createdAt 晚于 fact 也显示已终止', () => {
    rememberTerminalFact('child-e4-replay', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    const replayBlock: SubagentMessageBlock = {
      ...block,
      id: 'blk-e4-replay',
      childSessionId: 'child-e4-replay',
      // 重放建块时刻晚于 fact，但不是新 run 起点。
      createdAt: '2026-10-25T11:00:00.000Z',
      status: 'writing' as MessageBlockStatus,
      metadata: { eurekaRestored: true },
      decision: '权威状态戳：历史重放仍在运行，已恢复运行态'
    }
    render(<SubagentBlock block={replayBlock} />)
    expect(screen.getByText('message.subagent.cancelled')).toBeInTheDocument()
    expect(() => expect(screen.getByText('message.subagent.writing')).toBeInTheDocument()).toThrow()
  })
})
