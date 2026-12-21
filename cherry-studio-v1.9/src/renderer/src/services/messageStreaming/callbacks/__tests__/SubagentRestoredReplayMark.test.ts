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
  default: { message_blocks: { put: vi.fn().mockResolvedValue(undefined), bulkPut: vi.fn(), update: vi.fn().mockResolvedValue(1) } }
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { clearTerminalFacts } from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { createSubagentCallbacks } from '../subagentCallbacks'

const restoredStart = (childSessionId: string, extra: Record<string, unknown> = {}) => ({
  type: 'subagent-start' as const,
  restored: true,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'ses_parent_rm',
  task: '任务 (@eureka subagent)',
  ...extra
})

describe('2026-12-17 restored 权威状态消费保留 eurekaRestored 标记', () => {
  afterEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
    vi.restoreAllMocks()
    delete (window as unknown as { api?: unknown }).api
  })

  it('重复 restored 帧带 status=running 时块 metadata.eurekaRestored 仍为 true', () => {
    const entities: Record<string, Record<string, unknown>> = {}
    const callbacks = createSubagentCallbacks({
      blockManager: {
        hasInitialPlaceholder: false,
        initialPlaceholderBlockId: null,
        handleBlockTransition: vi.fn(async (block: Record<string, unknown>) => {
          entities[String(block.id)] = { ...block }
        }),
        smartBlockUpdate: vi.fn((id: string, changes: Record<string, unknown>) => {
          entities[id] = { ...(entities[id] ?? {}), ...changes, id }
        })
      } as never,
      assistantMsgId: 'msg-rm',
      topicId: 'topic-rm',
      getState: () => ({ messageBlocks: { entities } }) as never
    })
    callbacks.onRawData(restoredStart('ses_rm_1', { status: 'running' }))
    expect(Object.keys(entities).length).toBe(1)
    // 第二次 restored（同 child，命中 duplicate-in-message → consumeRestoredAuthorityStatus）
    callbacks.onRawData(restoredStart('ses_rm_1', { status: 'running' }))
    const block = Object.values(entities).find((b) => b.childSessionId === 'ses_rm_1')
    expect(block).toBeTruthy()
    const metadata = block?.metadata as Record<string, unknown> | undefined
    expect(metadata?.eurekaRestored).toBe(true)
  })
})

describe('C1（2026-12-17）：restored interrupted 三态消费为非运行（不落 WRITING / 不重开 running）', () => {
  const seedRunning = (
    childSessionId: string,
    entities: Record<string, Record<string, unknown>>
  ): void => {
    entities['blk-active'] = {
      id: 'blk-active',
      messageId: 'msg-rm',
      type: MessageBlockType.SUBAGENT,
      status: MessageBlockStatus.WRITING,
      createdAt: '2026-12-17T10:00:00.000Z',
      childSessionId,
      parentSessionId: 'ses_parent_rm',
      subagent: { name: 'eureka', kind: 'task' },
      ref: `task_${childSessionId}`,
      task: '任务'
    }
    subagentStateRegistry.remove(childSessionId)
    subagentStateRegistry.ingestMadokaStatus(childSessionId, 'running')
  }

  const makeCallbacks = (entities: Record<string, Record<string, unknown>>) =>
    createSubagentCallbacks({
      blockManager: {
        hasInitialPlaceholder: false,
        initialPlaceholderBlockId: null,
        handleBlockTransition: vi.fn(async (block: Record<string, unknown>) => {
          entities[String(block.id)] = { ...block }
        }),
        smartBlockUpdate: vi.fn((id: string, changes: Record<string, unknown>) => {
          entities[id] = { ...(entities[id] ?? {}), ...changes, id }
        })
      } as never,
      assistantMsgId: 'msg-rm',
      topicId: 'topic-rm',
      getState: () => ({ messageBlocks: { entities } }) as never
    })

  it('resumable=true ⇒ 块不落 WRITING、registry=blocked（非运行、非终态）', () => {
    const entities: Record<string, Record<string, unknown>> = {}
    const child = 'ses_rm_interrupted_true'
    seedRunning(child, entities)
    const callbacks = makeCallbacks(entities)

    callbacks.onRawData(restoredStart(child, { status: 'interrupted', terminal_resumable: true }))

    const block = entities['blk-active']
    expect(block.status).not.toBe(MessageBlockStatus.WRITING)
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project(child).state).toBe('blocked')
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
    expect(subagentStateRegistry.project(child).isTerminal).toBe(false)
  })

  it('resumable=false ⇒ 块落 CANCELLED、registry=cancelled（非运行）', () => {
    const entities: Record<string, Record<string, unknown>> = {}
    const child = 'ses_rm_interrupted_false'
    seedRunning(child, entities)
    const callbacks = makeCallbacks(entities)

    callbacks.onRawData(restoredStart(child, { status: 'interrupted', terminal_resumable: false }))

    const block = entities['blk-active']
    expect(block.status).toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
  })

  it('resumable=null ⇒ 块不落 WRITING、registry 非运行（不重开 running）', () => {
    const entities: Record<string, Record<string, unknown>> = {}
    const child = 'ses_rm_interrupted_null'
    seedRunning(child, entities)
    const callbacks = makeCallbacks(entities)

    callbacks.onRawData(restoredStart(child, { status: 'interrupted', terminal_resumable: null }))

    const block = entities['blk-active']
    expect(block.status).not.toBe(MessageBlockStatus.WRITING)
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
  })
})
