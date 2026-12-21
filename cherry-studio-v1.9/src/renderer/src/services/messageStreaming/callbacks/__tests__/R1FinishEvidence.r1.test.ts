/**
 * R1-2（W1-β / G1，2026-10-23）finish 证据门 + restored 权威消费（A4/A5/A6）。
 *
 * 契约真相源：
 * - test_reports/f27/redesign/audit/merged_plan.md §5.1 A4 / A5 / A6
 * - test_reports/f27/v10_3_contract/m13/contract.md §4 C1 / §6 R-CAP-C1-01/02
 * - test_reports/f27/red/R0_RED.md §2.3（C1-01..04 红基线，已由 R0RedF1Finish 覆盖）
 *
 * 本文件只补三条（不重复 C1-01..03 的缺省/running/词表外 UNKNOWN）：
 *   R1-2-A4 正例：finish 显式 completed ⇒ DONE + registry succeeded（非恒真对照）
 *   R1-2-A5 restored 权威消费：同 child 历史 done 块 + restored start status=running
 *            ⇒ registry 不得保持 succeeded（message 级 / topic 级两条早退路径）
 *   R1-2-A6 finish 先到（孤儿缓冲）+ 无 status ⇒ 建块后 UNKNOWN
 *
 * 纪律：只读消费生产 `createSubagentCallbacks`；mock 面完整；不改 vitest.config.ts
 *（include 由 G1 lead 预登记）。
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

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => loggerMocks
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()), off: vi.fn() }
}))

/** 内存版 message_blocks 表桩（与 R0RedF1Finish / R18J2 同构）。 */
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

import { createSubagentCallbacks } from '../subagentCallbacks'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'

const MESSAGE_ID = 'msg-r1-finish-evidence'
const TOPIC_ID = 'topic-r1-finish-evidence'
const OTHER_MESSAGE_ID = 'msg-r1-finish-evidence-other'
const REF = 'S2:步1'
const CHERRY = 'session_cherry_r1_finish'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

/** 忠实替身：handleBlockTransition / smartBlockUpdate 均落 entities。 */
const setup = (
  options: {
    assistantMsgId?: string
    entities?: Record<string, SubagentMessageBlock>
    state?: () => unknown
  } = {}
) => {
  const entities = options.entities ?? ({} as Record<string, SubagentMessageBlock>)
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
    assistantMsgId: options.assistantMsgId ?? MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () =>
      (options.state ? options.state() : { messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, handleBlockTransition, smartBlockUpdate }
}

const startEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-start',
  ref: REF,
  subagent: { name: 'Homura', kind: 'governance' },
  childSessionId: CHERRY,
  parentSessionId: 'session_parent_r1_finish',
  task: '写入治理锚点 S2:步1',
  ...over
})

/** finish 帧：status 按用例注入。 */
const finishEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-finish',
  ref: REF,
  anchorPath: '.anchors/S2_步1.json',
  decision: 'ok',
  ...over
})

/** 先建块再收口 completed：产出「历史 done 块 + registry succeeded」前置态。 */
const seedDoneBlock = async (options: Parameters<typeof setup>[0] = {}) => {
  const ctx = setup(options)
  ctx.callbacks.onRawData(startEvent())
  await flush()
  expect(Object.keys(ctx.entities), '自检：start 建块确实发生').toHaveLength(1)
  ctx.callbacks.onRawData(finishEvent({ status: 'completed' }))
  await flush()
  const blockId = Object.keys(ctx.entities)[0]
  return { ...ctx, blockId }
}

beforeEach(() => {
  fake.reset()
  subagentStateRegistry.clear()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
})

describe('R1-2 A4 finish 证据门正例（非恒真对照）', () => {
  it('finish 显式 status=completed ⇒ 块 DONE 且 registry succeeded', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    callbacks.onRawData(finishEvent({ status: 'completed' }))
    await flush()

    const block = Object.values(entities)[0]
    expect(block.status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('succeeded')
  })
})

describe('R1-2 A5 restored 权威状态必须消费（早退不得丢弃 status）', () => {
  it('message 级早退：历史 done 块 + restored running ⇒ registry 不得保持 succeeded', async () => {
    const { callbacks, entities, blockId } = await seedDoneBlock()
    // 前置态证据（证明该断言有区分力，不是恒真）
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('succeeded')

    callbacks.onRawData(startEvent({ restored: true, status: 'running' }))
    await flush()

    // 器械自检：早退确实发生（未新建块，块数仍为 1）
    expect(Object.keys(entities)).toHaveLength(1)
    const state = subagentStateRegistry.project(CHERRY).state
    expect(state, 'restored 权威 running 必须被消费，registry 不得停留 succeeded').not.toBe('succeeded')
    expect(['running', 'unknown'], '仅允许 running 或显式 unknown').toContain(state)
  })

  it('topic 级早退：跨 messageId 同 child 历史块 + restored running ⇒ registry 不得保持 succeeded', async () => {
    // 共享 state：先在本消息建 done 块，再以另一 assistantMsgId 的发帧触发 topic 级早退。
    const entities: Record<string, SubagentMessageBlock> = {}
    const messages: Record<string, { topicId?: string; blocks?: string[] }> = {}
    const sharedState = () => ({
      messageBlocks: { entities },
      messages: {
        entities: messages,
        messageIdsByTopic: { [TOPIC_ID]: [MESSAGE_ID, OTHER_MESSAGE_ID] }
      }
    })

    const first = setup({ assistantMsgId: MESSAGE_ID, entities, state: sharedState })
    first.callbacks.onRawData(startEvent())
    await flush()
    first.callbacks.onRawData(finishEvent({ status: 'completed' }))
    await flush()
    const blockId = Object.keys(entities)[0]
    messages[MESSAGE_ID] = { topicId: TOPIC_ID, blocks: [blockId] }
    messages[OTHER_MESSAGE_ID] = { topicId: TOPIC_ID, blocks: [] }
    expect(subagentStateRegistry.project(CHERRY).state).toBe('succeeded')

    // 新 assistant 消息：findBlockIdByKey 逐消息不命中 ⇒ topic 级 restored 早退。
    const second = setup({ assistantMsgId: OTHER_MESSAGE_ID, entities, state: sharedState })
    second.callbacks.onRawData(startEvent({ restored: true, status: 'running' }))
    await flush()

    expect(Object.keys(entities), '器械自检：topic 早退未新建块').toHaveLength(1)
    expect(second.handleBlockTransition).not.toHaveBeenCalled()
    const state = subagentStateRegistry.project(CHERRY).state
    expect(state, 'topic 级早退同样不得丢弃权威 running').not.toBe('succeeded')
    expect(['running', 'unknown'], '仅允许 running 或显式 unknown').toContain(state)
  })
})

describe('R1-2 A6 finish 先到（孤儿缓冲）无 status', () => {
  it('finish 先到且无 status ⇒ start 建块后 UNKNOWN（不得默认 DONE）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(finishEvent())
    await flush()
    // 器械自检：finish 先到时刻无块可配
    expect(handleBlockTransition).toHaveBeenCalledTimes(0)

    callbacks.onRawData(startEvent())
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const block = Object.values(entities)[0]
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project(CHERRY).state).not.toBe('succeeded')
    expect(
      [...loggerMocks.info.mock.calls, ...loggerMocks.warn.mock.calls].some((call) =>
        String(call[0]).includes('orphan finish consumed')
      ),
      '器械自检：缓冲消费路径确实发生'
    ).toBe(true)
  })
})
