/**
 * C3（2026-12-09）chatbox PlaceholderBlock 真实运行条红绿锚。
 *
 * 变更档：.trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md §二 C3。
 *
 * 契约：
 *   - 文本已可见、模型进入 tool_call 生成相位时，PlaceholderBlock 在三点之外渲染真实
 *     运行条 `模型正在生成工具调用：write（已 Ns）`（机判锚 data-agent-phase / data-agent-working-phase）；
 *   - 无相位 ⇒ 维持 BeatLoader 三点（既有行为不回归）。
 *
 * 红先证：修前 PlaceholderBlock 只渲染 BeatLoader，不读相位 store ⇒ `data-agent-phase` 缺席 ⇒ 首案红。
 */
import { act, render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({ agentSessionId: undefined as string | undefined }))

vi.mock('@renderer/store', () => ({
  useAppSelector: (selector: (state: unknown) => unknown) =>
    selector({
      messages: {
        entities: {
          'msg-1': { id: 'msg-1', role: 'assistant', agentSessionId: hoisted.agentSessionId }
        }
      }
    })
}))

import PlaceholderBlock from '../PlaceholderBlock'
import { __resetAgentRuntimePhaseForTests, clearAgentRuntimePhase, setAgentRuntimePhase } from '@renderer/services/subagent/agentRuntimePhase'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

const block = {
  id: 'loading-msg-1',
  messageId: 'msg-1',
  type: MessageBlockType.UNKNOWN,
  status: MessageBlockStatus.PROCESSING,
  createdAt: '2026-12-09T00:00:00.000Z'
}

describe('C3 PlaceholderBlock 真实运行条（chatbox）', () => {
  beforeEach(() => {
    __resetAgentRuntimePhaseForTests()
    hoisted.agentSessionId = 'ses-chat-c3'
  })

  it('有相位 ⇒ 渲染「模型正在生成工具调用：write（已 Ns）」', () => {
    setAgentRuntimePhase('ses-chat-c3', { phase: 'tool_call', tools: ['write'], atMs: Date.now() - 2000 })
    const { container } = render(<PlaceholderBlock block={block as never} />)

    const root = container.querySelector('[data-agent-phase="tool_call"]')
    expect(root, '器械自检：data-agent-phase 命中 > 0').not.toBeNull()
    expect(root?.getAttribute('role')).toBe('status')
    expect(root?.getAttribute('aria-live')).toBe('polite')
    const text = container.querySelector('[data-agent-working-phase]')?.getAttribute('data-agent-working-phase') ?? ''
    expect(text).toContain('模型正在生成工具调用')
    expect(text).toContain('write')
  })

  it('相位清除 ⇒ 回退三点 BeatLoader（data-agent-phase 消失）', () => {
    setAgentRuntimePhase('ses-chat-c3', { phase: 'tool_call', tools: ['write'], atMs: Date.now() })
    const { container } = render(<PlaceholderBlock block={block as never} />)
    expect(container.querySelector('[data-agent-phase]')).not.toBeNull()

    act(() => {
      clearAgentRuntimePhase('ses-chat-c3')
    })
    expect(container.querySelector('[data-agent-phase]'), '相位清除后运行条消失').toBeNull()
  })

  it('无相位 ⇒ 仅 BeatLoader（不出现 data-agent-phase）', () => {
    const { container } = render(<PlaceholderBlock block={block as never} />)
    expect(container.querySelector('[data-agent-phase]')).toBeNull()
    expect(container.querySelector('[data-agent-working-phase]')).toBeNull()
  })
})
