import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT', SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn(), off: vi.fn() }
}))

vi.mock('@renderer/databases', () => ({
  default: {
    message_blocks: { put: vi.fn().mockResolvedValue(undefined), bulkPut: vi.fn(), update: vi.fn().mockResolvedValue(1) }
  }
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { clearTerminalFacts } from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-restored-running'
const TOPIC_ID = 'topic-restored-running'

const completedBlock = (childSessionId: string, id = 'blk-completed'): SubagentMessageBlock =>
  ({
    id,
    messageId: MESSAGE_ID,
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-12-17T10:00:00.000Z',
    updatedAt: '2026-12-17T10:00:00.000Z',
    status: MessageBlockStatus.DONE,
    subagent: { name: 'eureka', kind: 'task' },
    ref: `task_${childSessionId}`,
    task: '已完成任务',
    childSessionId,
    parentSessionId: 'session_parent_no_reopen'
  }) as SubagentMessageBlock

const restoredRunning = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  restored: true,
  status: 'running',
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'session_parent_no_reopen',
  task: '已完成任务'
})

describe('C1 问题5：restored running 无 terminal fact 不得重开 replay/终态块', () => {
  afterEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
    vi.restoreAllMocks()
    delete (window as unknown as { api?: unknown }).api
  })

  it('已完成子会话（DONE 块 + succeeded registry）× restored running 无 fact ⇒ 保持 DONE/succeeded、不 WRITING/running', () => {
    const child = 'child_restored_running_completed'
    clearTerminalFacts()
    subagentStateRegistry.clear()
    subagentStateRegistry.ingestMadokaStatus(child, 'succeeded')

    const entities: Record<string, SubagentMessageBlock> = {
      'blk-completed': completedBlock(child)
    }
    const handleBlockTransition = vi.fn(async (block: SubagentMessageBlock) => {
      entities[block.id] = { ...block }
    })
    const smartBlockUpdate = vi.fn((id: string, changes: Partial<SubagentMessageBlock>) => {
      entities[id] = { ...(entities[id] ?? ({} as SubagentMessageBlock)), ...changes, id }
    })
    const callbacks = createSubagentCallbacks({
      blockManager: {
        hasInitialPlaceholder: false,
        initialPlaceholderBlockId: null,
        handleBlockTransition,
        smartBlockUpdate
      } as never,
      assistantMsgId: MESSAGE_ID,
      topicId: TOPIC_ID,
      getState: () => ({ messageBlocks: { entities } }) as never
    })

    callbacks.onRawData(restoredRunning(child))

    // 既有终态块保持原终态，不得被 restored running 重开为 WRITING（红先证：修前变 writing）。
    expect(entities['blk-completed'].status).toBe(MessageBlockStatus.DONE)
    expect(entities['blk-completed'].status).not.toBe(MessageBlockStatus.WRITING)
    // registry 不得被重开回 running（不进入运行集合）。
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
    expect(handleBlockTransition).not.toHaveBeenCalled()
  })
})
