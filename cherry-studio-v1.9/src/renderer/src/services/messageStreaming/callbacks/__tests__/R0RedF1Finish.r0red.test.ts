/**
 * R0-2（W1-β / G0）红基线：F1 状态真相（C1）——finish 缺省/词表外不得结算 DONE。
 *
 * 契约真相源：test_reports/f27/v10_3_contract/contract.md §3 C1、fixtures.json：
 *   F-C1-FINISH-EVIDENCE-01 / F-C1-UNKNOWN-NOT-SUCCESS-NEG-01
 *
 * 纪律：
 * - 只读消费生产 `createSubagentCallbacks`；mock 面完整（@logger / databases / EventService），
 *   不改生产、不改既有测试期望。
 * - RED = 契约期望 vs 当前实现（缺省/词表外 status 落 DONE → 投影 succeeded）。
 * - GREEN 对照 = 同一断言组跑本地合规观测（证明判据非恒真）。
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

/** 内存版 message_blocks 表桩（与既有 R18J2 测试同构；只读复制最小 mock）。 */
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
import { projectSubagentState } from '@renderer/services/subagent/subagentState'

const MESSAGE_ID = 'msg-r0red-f1'
const TOPIC_ID = 'topic-r0red-f1'
const REF = 'S2:步1'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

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
  return { callbacks, entities }
}

const startEvent = (cherry: string) => ({
  type: 'subagent-start',
  ref: REF,
  subagent: { name: 'Homura', kind: 'governance' },
  childSessionId: cherry,
  parentSessionId: 'session_parent_r0red',
  task: '写入治理锚点 S2:步1'
})

/** finish 帧：status 按用例注入（缺省 / running / 词表外）。 */
const finishEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-finish',
  ref: REF,
  anchorPath: '.anchors/S2_步1.json',
  decision: 'ok',
  ...over
})

const runFinish = async (over: Record<string, unknown>, cherry: string) => {
  const { callbacks, entities } = setup()
  callbacks.onRawData(startEvent(cherry))
  await flush()
  expect(Object.keys(entities), '自检：start 建块确实发生').toHaveLength(1)
  callbacks.onRawData(finishEvent(over))
  await flush()
  const block = Object.values(entities)[0]
  const projected = projectSubagentState(cherry)
  return { block, projected }
}

// ============ 断言组（RED 与 GREEN 共用） ============

function assertUnknownNotSuccess(observed: { blockStatus?: string; projectedState?: string }): void {
  expect(observed.blockStatus, 'F-C1-FINISH-EVIDENCE-01：无 finish 证据必须 unknown（fail-closed）').toBe(
    MessageBlockStatus.UNKNOWN
  )
  expect(observed.projectedState, 'F-C1-UNKNOWN-NOT-SUCCESS-NEG-01：unknown 不得被读成 succeeded').not.toBe(
    'succeeded'
  )
}

const COMPLIANT_UNKNOWN = { blockStatus: MessageBlockStatus.UNKNOWN, projectedState: 'unknown' }

beforeEach(() => {
  fake.reset()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
})

describe('R0-2 红基线：F1 finish 证据门（C1）', () => {
  it('R0RED-C1-01 F-C1-FINISH-EVIDENCE-01：finish 缺省 status ⇒ unknown（当前 DONE）', async () => {
    const { block, projected } = await runFinish({}, 'session_cherry_r0red_f1_missing')
    assertUnknownNotSuccess({ blockStatus: block.status, projectedState: projected.state })
  })

  it('R0RED-C1-02 F-C1-FINISH-EVIDENCE-01：finish status=running ⇒ unknown（非完成证据）', async () => {
    const { block, projected } = await runFinish({ status: 'running' }, 'session_cherry_r0red_f1_running')
    assertUnknownNotSuccess({ blockStatus: block.status, projectedState: projected.state })
  })

  it('R0RED-C1-03 F-C1-FINISH-EVIDENCE-01：词表外 token（已闭合）⇒ unknown（禁止默认成功）', async () => {
    const { block, projected } = await runFinish({ status: '已闭合' }, 'session_cherry_r0red_f1_oov')
    assertUnknownNotSuccess({ blockStatus: block.status, projectedState: projected.state })
  })

  it('R0RED-C1-04 F-C1-UNKNOWN-NOT-SUCCESS-NEG-01：无 finish 证据时终态不得投影为 succeeded', async () => {
    const { projected } = await runFinish({}, 'session_cherry_r0red_f1_unknown')
    expect(projected.state, 'unknown 是合法一等终态，不得被读成成功').not.toBe('succeeded')
  })
})

describe('GREEN 对照：同一断言组 + 本地合规观测（判据可满足）', () => {
  it('R0GREEN-C1-01 unknown-not-success 断言可满足', () => {
    assertUnknownNotSuccess(COMPLIANT_UNKNOWN)
  })

  it('R0GREEN-C1-02 显式 unknown 终态（现有行为防回归 guard）', async () => {
    const { block, projected } = await runFinish({ status: 'unknown' }, 'session_cherry_r0red_f1_explicit_unknown')
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(projected.state).toBe('unknown')
  })
})
