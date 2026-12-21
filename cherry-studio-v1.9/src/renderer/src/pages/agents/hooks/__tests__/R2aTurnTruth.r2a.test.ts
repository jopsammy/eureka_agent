/**
 * R5-10 / R5-22（2026-10-25，功能组 A）：数据面定向单测。
 *
 * - R5-10：`ChildSessionDetail.lastTool` = 最后一条 TOOL 的 `toolName · command/首个参数`
 *   （单行；无工具 → null；不伪造）。
 * - R5-22：`[治理回传]` user 消息不产生新 origin（共享判据；与 useRootTurnMeta/timeline 同源）。
 */
import { describe, expect, it } from 'vitest'

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { parseChildSessionDetail, toolLineOf } from '../useClusterChildDetail'
import { resolveRootInputIdFromMessages, selectRootInputIdFromState } from '../../../../services/subagent/rootInput'

const T0 = '2026-10-25T09:00:00.000Z'

const message = (id: string, role: 'user' | 'assistant', blocks: string[], createdAt = T0): Message =>
  ({
    id,
    role,
    assistantId: 'assistant',
    topicId: 'agent-session:s1',
    createdAt,
    status: 'success',
    blocks
  }) as Message

const toolBlock = (
  id: string,
  messageId: string,
  toolName: string,
  args?: Record<string, unknown>
): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.TOOL,
    createdAt: T0,
    status: MessageBlockStatus.SUCCESS,
    toolName,
    ...(args !== undefined ? { arguments: args } : {})
  }) as MessageBlock

const textBlock = (id: string, messageId: string, content: string): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.MAIN_TEXT,
    createdAt: T0,
    status: MessageBlockStatus.SUCCESS,
    content
  }) as MessageBlock

describe('R5-10 最后工具（数据侧；单行、不伪造）', () => {
  it('取最后一条 TOOL：toolName · command；无工具 → null', () => {
    const messages = [
      message('u1', 'user', ['t0']),
      message('a1', 'assistant', ['t1', 't2']),
      message('a2', 'assistant', ['t3'])
    ]
    const blocks = [
      toolBlock('t0', 'u1', 'read', { path: 'a.ts' }),
      toolBlock('t1', 'a1', 'bash', { command: 'npm test' }),
      toolBlock('t2', 'a1', 'write', { file_path: 'b.ts', content: 'x' }),
      toolBlock('t3', 'a2', 'bash', { command: 'git status\n--short' })
    ]

    const parsed = parseChildSessionDetail(messages, blocks)
    expect(parsed.tools, 'TOOL 计数 = 4').toBe(4)
    expect(parsed.lastTool, '最后一条 TOOL 单行摘要（换行压平）').toBe('bash · git status --short')

    const none = parseChildSessionDetail([message('u2', 'user', ['x'])], [textBlock('x', 'u2', 'hi')])
    expect(none.lastTool, '无 TOOL ⇒ null（不伪造）').toBeNull()

    // 红先证（反事实）：若取首条 TOOL 或不压平换行，本断言必抛
    expect(() => expect(parsed.lastTool).toBe('read · a.ts')).toThrow()
    expect(() => expect(parsed.lastTool).toContain('\n')).toThrow()
  })

  it('toolLineOf：command 优先于其它参数；无参数只显示 toolName', () => {
    expect(
      toolLineOf(toolBlock('t', 'm', 'bash', { command: 'ls', path: '/tmp' }) as MessageBlock),
      'command 优先'
    ).toBe('bash · ls')
    expect(toolLineOf(toolBlock('t', 'm', 'mkdir', {}) as MessageBlock), '无参数只显示工具名').toBe('mkdir')
    expect(toolLineOf(textBlock('x', 'm', 'not a tool')), '非 TOOL 块 → null').toBeNull()
  })
})

describe('R5-22 治理回传不产生 origin（共享判据）', () => {
  const blockEntities = {
    b1: { type: 'main_text', content: '真实提问' },
    b2: { type: 'main_text', content: '[治理回传] GN-004 已完成' }
  }

  it('resolveRootInputIdFromMessages：跳过最后一条治理回传，取真实 user', () => {
    const messages = [
      { id: 'u1', role: 'user', blocks: ['b1'] },
      { id: 'a1', role: 'assistant', blocks: [] },
      { id: 'gov', role: 'user', blocks: ['b2'] }
    ]
    expect(
      resolveRootInputIdFromMessages(messages, (blockId) =>
        typeof blockId === 'string' ? blockEntities[blockId as keyof typeof blockEntities] : undefined
      )
    ).toBe('u1')

    // 反事实：若回传被当 origin，本断言必抛
    expect(() =>
      expect(
        resolveRootInputIdFromMessages(messages, (blockId) =>
          typeof blockId === 'string' ? blockEntities[blockId as keyof typeof blockEntities] : undefined
        )
      ).toBe('gov')
    ).toThrow()
  })

  it('selectRootInputIdFromState：块实体表传入后同样跳过回传', () => {
    const state = {
      messageIdsByTopic: { 'agent-session:s1': ['u1', 'a1', 'gov'] },
      entities: {
        u1: { id: 'u1', role: 'user', blocks: ['b1'] },
        a1: { id: 'a1', role: 'assistant', blocks: [] },
        gov: { id: 'gov', role: 'user', blocks: ['b2'] }
      }
    }
    expect(selectRootInputIdFromState(state, 'agent-session:s1', blockEntities)).toBe('u1')
  })
})
