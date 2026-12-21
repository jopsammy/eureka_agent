/**
 * anyaforger-full-wiring U1a · subagentCallbacks canonical 三态 / 可续重开帧语义测试。
 *
 * 判据：
 * - finish status=interrupted + resumable=true ⇒ 不落终态、不写 terminal fact；registry → blocked（等待自动续跑）。
 * - finish status=interrupted + resumable=false ⇒ block CANCELLED + registry cancelled。
 * - finish status=interrupted + resumable=null ⇒ 不臆测永久（不写 CANCELLED/终态 fact）。
 * - 可续中断后 resumed 正向帧重开：registry 回 running + 块保持/回 WRITING，与既有 run 门幂等自洽。
 * - restored 治理反查：interrupted(resumable=true) 不把第三态块覆盖成 cancelled；resumable=false 覆盖为 CANCELLED。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, type SubagentMessageBlock } from '@renderer/types/newMessage'

const loggerMocks = vi.hoisted(() => ({
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))

const bridgeProbe = vi.hoisted(() => ({ fn: vi.fn() }))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => loggerMocks
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()), off: vi.fn() }
}))

const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const clone = <T>(value: T): T => (value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T))
  const table = {
    async put(record: { id: string }) {
      store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async bulkPut(records: Array<{ id: string }>) {
      for (const record of records) store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async update(key: string, changes: Record<string, unknown>) {
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...(clone(changes) as Record<string, unknown>) })
      return 1
    },
    async get(key: string) {
      return clone(store.get(key))
    }
  }
  return { table, reset: () => store.clear() }
})

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { clearTerminalFacts, terminalFactOf } from '@renderer/services/subagent/terminalFacts'

import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-canon-axes'
const TOPIC_ID = 'topic-canon-axes'
const REF = 'AX:步1'
const CHERRY = 'session_cherry_canon_axes'
const PARENT = 'session_parent_canon_axes'

const flush = async (ticks = 8) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
  await new Promise((resolve) => setTimeout(resolve, 0))
}

const setup = () => {
  const entities: Record<string, SubagentMessageBlock> = {}
  const handleBlockTransition = vi.fn(async (newBlock: SubagentMessageBlock) => {
    entities[newBlock.id] = { ...newBlock }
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
  return { callbacks, entities, smartBlockUpdate }
}

const startEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-start',
  ref: REF,
  subagent: { name: 'general', kind: 'task' },
  childSessionId: CHERRY,
  parentSessionId: PARENT,
  task: 'canonical axes resume test',
  ...over
})

const finishEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-finish',
  ref: REF,
  childSessionId: CHERRY,
  anchorPath: '.anchors/AX_步1.json',
  decision: 'decision',
  ...over
})

const blockOf = (entities: Record<string, SubagentMessageBlock>): SubagentMessageBlock =>
  Object.values(entities)[0]

const installBridge = () => {
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: { getGovernanceChildStatus: bridgeProbe.fn }
    },
    configurable: true,
    writable: true
  })
}

beforeEach(() => {
  fake.reset()
  subagentStateRegistry.clear()
  clearTerminalFacts()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
  bridgeProbe.fn.mockReset()
  installBridge()
})

describe('finish frame · interrupted(resumable) 三态', () => {
  it('resumable=true：非终态等待（registry=blocked，块保持 WRITING，无 terminal fact）', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    expect(subagentStateRegistry.project(CHERRY).state).toBe('running')

    callbacks.onRawData(finishEvent({ status: 'interrupted', resumable: true }))
    await flush()

    expect(blockOf(entities).status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('blocked')
    expect(subagentStateRegistry.project(CHERRY).isTerminal).toBe(false)
    expect(terminalFactOf(CHERRY)).toBeUndefined()
    // 反事实：不得静默压成 cancelled 终态。
    expect(subagentStateRegistry.project(CHERRY).state).not.toBe('cancelled')
  })

  it('resumable=true 后 resumed 正向帧重开：registry 回 running（run 门自洽）', async () => {
    const { callbacks } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    callbacks.onRawData(finishEvent({ status: 'interrupted', resumable: true }))
    await flush()
    expect(subagentStateRegistry.project(CHERRY).state).toBe('blocked')

    callbacks.onRawData(
      startEvent({ resumed: true, runId: 'rs2', childSessionId: CHERRY })
    )
    await flush()
    expect(subagentStateRegistry.project(CHERRY).state).toBe('running')
    expect(subagentStateRegistry.project(CHERRY).isRunning).toBe(true)
  })

  it('resumable=false：用户显式 stop 永久取消（块 CANCELLED + registry cancelled）', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()

    callbacks.onRawData(finishEvent({ status: 'interrupted', resumable: false }))
    await flush()

    expect(blockOf(entities).status).toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('cancelled')
  })

  it('resumable=null：不可判定不臆测永久（不写 CANCELLED / 不转终态）', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()

    callbacks.onRawData(finishEvent({ status: 'interrupted', resumable: null }))
    await flush()

    expect(blockOf(entities).status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('running')
    expect(subagentStateRegistry.project(CHERRY).isTerminal).toBe(false)
    expect(terminalFactOf(CHERRY)).toBeUndefined()
  })
})

describe('restored 治理反查 · interrupted(resumable) 透传', () => {
  it('resumable=true：不把 restored 第三态块覆盖成 CANCELLED（registry 非 cancelled）', async () => {
    const { callbacks, entities } = setup()
    bridgeProbe.fn.mockResolvedValue({
      ok: true,
      status: 'interrupted',
      terminal_resumable: true,
      decision: '核态对账：interrupted（可续）'
    })
    callbacks.onRawData(
      startEvent({ ref: 'AX:restored1', childSessionId: 'child-restored-true', restored: true })
    )
    await flush()

    const block = Object.values(entities)[0]
    expect(block.childSessionId).toBe('child-restored-true')
    expect(block.status).not.toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project('child-restored-true').state).not.toBe('cancelled')
    expect(subagentStateRegistry.project('child-restored-true').isTerminal).toBe(false)
  })

  it('resumable=false：用户显式 stop ⇒ restored 块覆盖为 CANCELLED + registry cancelled', async () => {
    const { callbacks, entities } = setup()
    bridgeProbe.fn.mockResolvedValue({
      ok: true,
      status: 'interrupted',
      terminal_resumable: false,
      decision: '核态对账：interrupted（用户 stop）'
    })
    callbacks.onRawData(
      startEvent({ ref: 'AX:restored2', childSessionId: 'child-restored-false', restored: true })
    )
    await flush()

    const block = Object.values(entities)[0]
    expect(block.childSessionId).toBe('child-restored-false')
    expect(block.status).toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project('child-restored-false').state).toBe('cancelled')
  })

  it('resumable=null：不可判定不臆测永久（保持第三态 UNKNOWN，不 CANCELLED）', async () => {
    const { callbacks, entities } = setup()
    bridgeProbe.fn.mockResolvedValue({
      ok: true,
      status: 'interrupted',
      terminal_resumable: null
    })
    callbacks.onRawData(
      startEvent({ ref: 'AX:restored3', childSessionId: 'child-restored-null', restored: true })
    )
    await flush()

    const block = Object.values(entities)[0]
    expect(block.childSessionId).toBe('child-restored-null')
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project('child-restored-null').state).not.toBe('cancelled')
  })
})
