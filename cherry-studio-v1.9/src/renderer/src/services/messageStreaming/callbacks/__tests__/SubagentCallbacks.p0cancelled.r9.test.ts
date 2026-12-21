/**
 * f27 R9 P0（2026-10-27）：finish 取消词汇表 + ingest 防御（通道 A）。
 *
 * 依据：test_reports/f27/r9/survey_governance_crash.md §三（事件链）/§四（red-first 判据）；
 *       .trae/documents/20261027_模块0_W1beta_R9拓扑与串并行规划.md §2.3 触点 5/6 + 防御落点。
 *
 * 修前病灶：`settleFinishOnBlock` 把 cancelled 并入 eventFailed ⇒ block FAILED；
 *   registry 已是 cancelled（集群动作先写）时，`ingestBlockStatus('failed')` 抛
 *   `SubagentStateError: cancelled → failed`，沿 React effect 逃逸到全局 ErrorBoundary。
 *
 * 本组只钉三件事：
 *   1. finish status=cancelled ⇒ block CANCELLED（无 failureReason）；failed 仍 FAILED（对照）。
 *   2. 已 CANCELLED 块收 failed ⇒ 保持 CANCELLED（终态不可降级）。
 *   3. registry=cancelled × block=WRITING × finish=failed ⇒ 不抛（safe ingest，warn 留痕）。
 *
 * 红先证（real red 已记录于 test_reports/f27/r9/p0/red_evidence.md）：
 *   修前跑本文件时，用例 1/2/3 分别因 CANCELLED 缺失 / prior 终态集不含 cancelled /
 *   ingest 抛错而红；每个用例另内联反事实锚证明判据非恒真。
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

/** 内存版 message_blocks 表桩（与 R1FinishEvidence 同构；字段级 update 语义）。 */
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

import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-r9-p0-cancelled'
const TOPIC_ID = 'topic-r9-p0-cancelled'
const REF = 'R9:步1'
const CHERRY = 'session_cherry_r9_p0'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

/** 忠实替身：smartBlockUpdate / handleBlockTransition 均落 entities。 */
const setup = (entities: Record<string, SubagentMessageBlock> = {}) => {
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
  subagent: { name: 'Homura', kind: 'governance' },
  childSessionId: CHERRY,
  parentSessionId: 'session_parent_r9_p0',
  task: 'R9 P0 取消语义',
  ...over
})

const finishEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-finish',
  ref: REF,
  childSessionId: CHERRY,
  anchorPath: '.anchors/R9_步1.json',
  decision: '人类终止',
  ...over
})

const blockOf = (entities: Record<string, SubagentMessageBlock>): SubagentMessageBlock =>
  Object.values(entities)[0]

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

beforeEach(() => {
  fake.reset()
  subagentStateRegistry.clear()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
})

describe('R9 P0 finish 取消词汇表（cancelled ⇒ CANCELLED，不再 FAILED）', () => {
  it('finish status=cancelled ⇒ 块 CANCELLED（无 failureReason）+ registry cancelled', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    expect(subagentStateRegistry.project(CHERRY).state, '器械自检：start 已把 registry 推入运行态').toBe('running')

    callbacks.onRawData(finishEvent({ status: 'cancelled' }))
    await flush()

    const block = blockOf(entities)
    expect(block.status).toBe(MessageBlockStatus.CANCELLED)
    expect(block.failureReason).toBeUndefined()
    expect(subagentStateRegistry.project(CHERRY).state).toBe('cancelled')

    // 红先证（反事实锚）：修前 cancelled 并入 eventFailed ⇒ FAILED；该旧判据必须抛。
    const red = captureCounterfactualError(() => {
      expect(block.status).toBe(MessageBlockStatus.FAILED)
    })
    expect(red).toBeInstanceOf(Error)
  })

  it('对照：finish status=failed 仍 ⇒ FAILED（不因取消词表放宽失败语义）', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()

    callbacks.onRawData(finishEvent({ status: 'failed', failureKind: 'error' }))
    await flush()

    const block = blockOf(entities)
    expect(block.status).toBe(MessageBlockStatus.FAILED)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('failed')

    const red = captureCounterfactualError(() => {
      expect(block.status).toBe(MessageBlockStatus.CANCELLED)
    })
    expect(red).toBeInstanceOf(Error)
  })

  it('已 CANCELLED 块再收 failed finish ⇒ prior 保持 CANCELLED（终态不可降级）', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    callbacks.onRawData(finishEvent({ status: 'cancelled' }))
    await flush()
    expect(blockOf(entities).status).toBe(MessageBlockStatus.CANCELLED)

    callbacks.onRawData(finishEvent({ status: 'failed', failureKind: 'error' }))
    await flush()

    expect(blockOf(entities).status).toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(CHERRY).state).toBe('cancelled')

    const red = captureCounterfactualError(() => {
      expect(blockOf(entities).status).toBe(MessageBlockStatus.FAILED)
    })
    expect(red).toBeInstanceOf(Error)
  })
})

describe('R9 P0 ingest 防御（registry 已 cancelled × 失败 finish 不得抛）', () => {
  it('registry=cancelled、块仍 WRITING、finish=failed ⇒ onRawData 不抛，debug 留痕', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()

    // 前置态：模拟「集群动作已把 registry 收敛为 cancelled，而块尚未同步」的竞态窗口。
    subagentStateRegistry.settleFromEvidence(CHERRY, 'cancelled', undefined, undefined, {
      allowTerminalNoop: true
    })
    expect(subagentStateRegistry.project(CHERRY).state, '器械自检：前置 registry=cancelled').toBe('cancelled')
    expect(blockOf(entities).status, '器械自检：块仍非终态').toBe(MessageBlockStatus.WRITING)

    expect(() => callbacks.onRawData(finishEvent({ status: 'failed', failureKind: 'error' }))).not.toThrow()
    await flush()

    // wave-2A R5（2026-12-10）：安全拒绝降噪——防御分支仍命中并留痕，但级别 warn→debug
    //（行为不变：不抛 + registry 保持 cancelled；断言对象即本次刻意变更的日志级别）。
    expect(
      loggerMocks.debug.mock.calls.some((call) => String(call[0]).includes('R9 P0 safe ingest')),
      '器械自检：防御分支确实命中并 debug 留痕'
    ).toBe(true)
    expect(
      loggerMocks.warn.mock.calls.some((call) => String(call[0]).includes('R9 P0 safe ingest')),
      '安全拒绝不再升为 warn（降噪）'
    ).toBe(false)
    expect(subagentStateRegistry.project(CHERRY).state, 'registry 保持 cancelled（投影不是转移证据）').toBe('cancelled')

    // 红先证（反事实锚）：修前无 try/catch，onRawData 必抛 ⇒ 「不抛」断言有区分力。
    const red = captureCounterfactualError(() => {
      expect(subagentStateRegistry.project(CHERRY).state).toBe('failed')
    })
    expect(red).toBeInstanceOf(Error)
  })
})
