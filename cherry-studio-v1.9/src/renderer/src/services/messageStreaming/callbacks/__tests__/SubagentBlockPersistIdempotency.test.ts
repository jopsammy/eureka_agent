/**
 * f8 收口 · 委派流程"处处幂等"收口（①）—— 先红后绿资产（人类裁定 2026-09-14）。
 *
 * 变更文档：.trae/documents/20260914_模块8_委派流程幂等收口.md
 * 来源断面：spec.md §十.1、tasks.md §5.10（GN-004 HIGH 观察项）。
 *
 * 人类判据：「一条记录若有多个所有者（多处以不同目的写它），则必须字段级写；单一所有者允许整块写。」
 * ① `subagentCallbacks.persistSubagentBlock` 属**多所有权**（start 建块 / finish 收口 / 中止副标各写自有字段）
 *   ⇒ finish 必须字段级；start 语义为"新建记录"⇒ `put`（create）。
 *
 * 本文件断言（针对 `subagentCallbacks` 的落库出口）：
 *   A. start：新块以 `put` 落库（含 metadata.topicId），不发生 `bulkPut`（创建语义不变）。
 *   B. finish 交错：先以字段级写入 failureReason（他人字段），再用 store 中的**陈旧副本**
 *      （经 smartBlockUpdate 合并后仍不含 failureReason）finish ⇒ failureReason 仍在。
 *   C. finish 幂等：同值连写 N=3 次 ⇒ 记录值稳定、记录数不变、正常路径**零整块写入**（put/bulkPut 零调用）。
 *
 * 替身忠实性：`handleBlockTransition` / `smartBlockUpdate` 落 entities，镜像真实 `upsertOneBlock` /
 * `updateOneBlock` 的派发语义，使"store 实体 = 当前内存副本"成立（红归因不落测试替身）。
 * 测试环境：权威 project renderer-browser（真实 Chromium，AGENTS.md §4.8）。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, type SubagentMessageBlock } from '@renderer/types/newMessage'

/**
 * 内存版 message_blocks 表桩：忠实模拟 Dexie 原语语义——
 *  - `update(id, changes)`：**字段级浅合并**（只动给定 key；记录不存在返回 0）
 *  - `put` / `bulkPut`：**整条记录替换（upsert）**
 */
const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const calls = {
    put: [] as unknown[],
    bulkPut: [] as unknown[],
    update: [] as Array<[string, Record<string, unknown>]>,
    get: [] as string[]
  }
  const clone = <T>(value: T): T => (value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T))

  const table = {
    async put(record: { id: string }) {
      calls.put.push(clone(record))
      store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async bulkPut(records: Array<{ id: string }>) {
      calls.bulkPut.push(clone(records))
      for (const record of records) store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async update(key: string, changes: Record<string, unknown>) {
      calls.update.push([key, clone(changes)])
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...(clone(changes) as Record<string, unknown>) })
      return 1
    },
    async get(key: string) {
      calls.get.push(key)
      return clone(store.get(key))
    }
  }

  return {
    table,
    calls,
    read: (id: string) => clone(store.get(id)),
    count: () => store.size,
    clearCalls: () => {
      calls.put.length = 0
      calls.bulkPut.length = 0
      calls.update.length = 0
      calls.get.length = 0
    },
    reset: () => {
      store.clear()
      calls.put.length = 0
      calls.bulkPut.length = 0
      calls.update.length = 0
      calls.get.length = 0
    }
  }
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()), off: vi.fn() }
}))

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-1'
const TOPIC_ID = 'topic-1'
const REF = 'S2:步1'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

const startEvent = () => ({
  type: 'subagent-start',
  ref: REF,
  subagent: { name: 'Homura', kind: 'governance' },
  task: 't'
})

/** 忠实替身：handleBlockTransition/smartBlockUpdate 均落 entities（镜像 upsertOneBlock/updateOneBlock）。 */
const setup = (hasPlaceholder = false, placeholderId: string | null = null) => {
  const entities: Record<string, SubagentMessageBlock> = {}
  const handleBlockTransition = vi.fn(async (newBlock: SubagentMessageBlock) => {
    entities[newBlock.id] = { ...newBlock }
  })
  const smartBlockUpdate = vi.fn((id: string, changes: Partial<SubagentMessageBlock>) => {
    // 真实 store 实体恒含 id（updateOneBlock 按 id 定位）——替身同步补 id
    entities[id] = { ...(entities[id] ?? ({} as SubagentMessageBlock)), ...changes, id }
  })
  const callbacks = createSubagentCallbacks({
    blockManager: {
      hasInitialPlaceholder: hasPlaceholder,
      initialPlaceholderBlockId: placeholderId,
      handleBlockTransition,
      smartBlockUpdate
    } as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, handleBlockTransition, smartBlockUpdate }
}

/** 驱动一次 start 并从 handleBlockTransition 捕获实际落库的 block id。 */
const startAndCapture = async () => {
  const ctx = setup()
  ctx.callbacks.onRawData(startEvent())
  await flush()
  const created = ctx.handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
  return { ...ctx, blockId: created.id, createdBlock: created }
}

describe('① start：创建语义不变（put create，不整块 bulkPut）', () => {
  beforeEach(() => fake.reset())

  it('新建委派块以 put 落库（含 metadata.topicId），且不发生 bulkPut', async () => {
    const { callbacks } = setup()
    callbacks.onRawData(startEvent())
    await flush()

    expect(fake.calls.put).toHaveLength(1)
    const created = fake.calls.put[0] as SubagentMessageBlock
    expect(created.id).toBeTruthy()
    expect(created.status).toBe(MessageBlockStatus.WRITING)
    expect(created.metadata).toEqual({ topicId: TOPIC_ID })
    expect(fake.count()).toBe(1)
    expect(fake.calls.bulkPut).toHaveLength(0)
  })

  it('placeholder 分支亦以 put 落库（id = placeholder id），且不发生 bulkPut', async () => {
    const { callbacks, smartBlockUpdate } = setup(true, 'placeholder-1')
    callbacks.onRawData(startEvent())
    await flush()

    expect(smartBlockUpdate).toHaveBeenCalledTimes(1)
    expect(fake.calls.put).toHaveLength(1)
    const created = fake.calls.put[0] as SubagentMessageBlock
    expect(created.id).toBe('placeholder-1')
    expect(created.status).toBe(MessageBlockStatus.WRITING)
    expect(created.metadata).toEqual({ topicId: TOPIC_ID })
    expect(fake.count()).toBe(1)
    expect(fake.calls.bulkPut).toHaveLength(0)
  })
})

describe('① finish：字段级 update（不覆盖他人字段 + 重复写同值无副作用）', () => {
  beforeEach(() => fake.reset())

  it('交错：先写 failureReason，再用 store 陈旧副本 finish ⇒ failureReason 仍在、他人字段不被覆盖', async () => {
    const { callbacks, blockId } = await startAndCapture()

    // 中止生产者（另一所有者）：字段级写入 failureReason（仅落库，不写 store）
    await fake.table.update(blockId, { failureReason: 'human_aborted' })
    fake.clearCalls() // 只统计 finish 产生的写入

    // finish：smartBlockUpdate 把 {done, anchorPath, decision} 合并进 store 实体（仍不含 failureReason）
    // 【旧口径引文（R1-2 反转前，逐字保留）】
    //   `{ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok' }`（无 status）
    //   + `expect(record.status).toBe(MessageBlockStatus.DONE)`。
    //   旧口径：finish 缺省 ⇒ DONE；R1-2 反转为 UNKNOWN。
    // 本用例意图 = 字段级合并 / 不覆盖他人字段 ⇒ 夹具补显式完成证据 `status: 'completed'`。
    callbacks.onRawData({ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok', status: 'completed' })
    await flush()

    const record = fake.read(blockId)!
    // 修复前（整块回写 store 陈旧副本）⇒ 此处 failureReason 丢失（红）；修复后（字段级）⇒ 仍在（绿）
    expect(record.failureReason).toBe('human_aborted')
    expect(record.status).toBe(MessageBlockStatus.DONE)
    expect(record.decision).toBe('ok')
    expect(record.anchorPath).toBe('a.md')
    expect(record.metadata).toEqual({ topicId: TOPIC_ID })
    expect(fake.count()).toBe(1)
    expect(fake.calls.update).toHaveLength(1)
    expect(fake.calls.update[0][0]).toBe(blockId)
    expect(fake.calls.update[0][1]).toEqual({
      status: MessageBlockStatus.DONE,
      anchorPath: 'a.md',
      decision: 'ok'
    })
    expect(fake.calls.bulkPut).toHaveLength(0) // 正常路径无整块写
    expect(fake.calls.put).toHaveLength(0) // 记录存在 ⇒ 不兜底 put
  })

  it('重复写同值 N=3 ⇒ 记录稳定、记录数不变、正常路径零整块写入', async () => {
    const { callbacks, blockId } = await startAndCapture()
    fake.clearCalls()

    for (let i = 0; i < 3; i++) {
      // 旧口径引文（R1-2 反转前）：本行原文无 `status`；旧口径 finish 缺省 ⇒ DONE。
      // 幂等意图不变 ⇒ 补显式完成证据 `status: 'completed'`（R1-2 后缺省 ⇒ UNKNOWN）。
      callbacks.onRawData({ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok', status: 'completed' })
      await flush()
    }

    const record = fake.read(blockId)!
    expect(record.status).toBe(MessageBlockStatus.DONE)
    expect(record.anchorPath).toBe('a.md')
    expect(record.decision).toBe('ok')
    expect(record.metadata).toEqual({ topicId: TOPIC_ID })
    expect(fake.count()).toBe(1)
    expect(fake.calls.put).toHaveLength(0)
    expect(fake.calls.bulkPut).toHaveLength(0)
    expect(fake.calls.update).toHaveLength(3)
    const expected = JSON.stringify({
      status: MessageBlockStatus.DONE,
      anchorPath: 'a.md',
      decision: 'ok'
    })
    for (const [, changes] of fake.calls.update) {
      expect(JSON.stringify(changes)).toBe(expected)
    }
  })

  it('1.1.0: late cancelReason correction turns DONE into FAILED with evidence', async () => {
    const ctx = setup()
    const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
    subagentStateRegistry.clear()
    ctx.callbacks.onRawData({
      ...startEvent(),
      childSessionId: 'child-correction-1',
      parentSessionId: 'parent-1'
    })
    await flush()
    const created = ctx.handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    const blockId = created.id

    ctx.callbacks.onRawData({ type: 'subagent-finish', ref: REF, status: 'completed' })
    await flush()
    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project('child-correction-1').state).toBe('succeeded')

    ctx.callbacks.onRawData({
      type: 'subagent-finish',
      ref: REF,
      status: 'failed',
      correction: true,
      cause: { reason: 'interrupted', source: 'arbiter', sessionId: 'child-correction-1' }
    })
    await flush()
    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.FAILED)
    const rec = subagentStateRegistry.get('child-correction-1')
    expect(rec.state).toBe('failed')
    expect(rec.lastEvidence).toMatchObject({ kind: 'cancel_reason', priorState: 'succeeded' })
  })

  it('1.1.0: normal finish can settle a restored UNKNOWN block to DONE (unknown is reversible)', async () => {
    const ctx = setup()
    const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
    subagentStateRegistry.clear()
    ctx.callbacks.onRawData({
      ...startEvent(),
      restored: true,
      childSessionId: 'child-unknown-finish',
      parentSessionId: 'parent-1'
    })
    await flush()
    const created = ctx.handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project('child-unknown-finish').state).toBe('unknown')

    ctx.callbacks.onRawData({ type: 'subagent-finish', ref: REF, status: 'completed' })
    await flush()
    expect(fake.read(created.id)?.status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project('child-unknown-finish').state).toBe('succeeded')
  })

  it('C（2026-10-21）：finish status=failed 落 FAILED；后续 completed 不反转终态', async () => {
    const { callbacks, blockId } = await startAndCapture()
    fake.clearCalls()

    callbacks.onRawData({ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'aborted', status: 'failed' })
    await flush()
    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.FAILED)

    callbacks.onRawData({ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok', status: 'completed' })
    await flush()
    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.FAILED)
  })

  it('R1-2 负例：finish 缺省 status ⇒ UNKNOWN（旧口径 DONE，已反转）', async () => {
    // 旧口径（逐字引文）：`{ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok' }`
    // 期望 `MessageBlockStatus.DONE`。R1-2：无完成证据不得默认成功 ⇒ UNKNOWN，且不得洗成 succeeded。
    const { callbacks, blockId } = await startAndCapture()

    callbacks.onRawData({ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok' })
    await flush()

    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.UNKNOWN)
  })
})

// ============ F19 批次2 Task 2（E1 C3/V1.4）：restored 第三态块落库/回灌幂等 ============
// 变更档：20261005_模块0_F19E1委派误显第三态.md
// 判据：restored 块以第三态 UNKNOWN 整块 put 落库 ⇒ 表内记录同态；模拟重启回灌
// （重读表记录 + 注册表 ingest 陈旧 asOf + reconcile）⇒ 无 FAILED 复发写（不复发 =
// 记录值稳定，无二次状态迁移）。修前（FAILED 载体）无第三态可回灌 = 本块红锚。
describe('F19 E1 C3：restored 第三态块落库/回灌幂等（重启回灌不复发）', () => {
  beforeEach(() => fake.reset())

  const restoredStartEvent = () => ({
    type: 'subagent-start' as const,
    restored: true,
    ref: `task_ses_rr_c3`,
    subagent: { name: 'eureka', kind: 'task' },
    childSessionId: 'ses_rr_c3',
    parentSessionId: 'session_parent_c3',
    task: '统计 .py 文件数 (@eureka subagent)'
  })

  it('restored ⇒ put 整块带第三态 unknown；重读同态；回灌 ingest+reconcile 零 FAILED 复发写', async () => {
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

    callbacks.onRawData(restoredStartEvent())
    await flush()

    // 建块：第三态整块落库
    expect(fake.calls.put).toHaveLength(1)
    const created = fake.calls.put[0] as SubagentMessageBlock
    expect(created.status).toBe(MessageBlockStatus.UNKNOWN)
    const blockId = created.id
    expect(fake.read(blockId)!.status).toBe(MessageBlockStatus.UNKNOWN)

    // 模拟重启回灌：注册表为空，按表记录重放逐批对账（AgentChat:204-209 同链）——
    // asOf 取记录 updatedAt（早于 30min 阈值的历史块）⇒ 第三态须被判终态不清扫
    const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
    const record = fake.read(blockId) as unknown as SubagentMessageBlock
    const asOf = Date.parse(record.updatedAt ?? record.createdAt)
    subagentStateRegistry.ingestBlockStatus(record.childSessionId!, record.status, asOf)
    const now = asOf + 60 * 60 * 1000 // 1h 后（超 30min 陈旧阈值）
    const swept = subagentStateRegistry.reconcile(now)
    expect(swept).not.toContain(record.childSessionId) // 修前红锚：第三态被误清扫 ⇒ FAILED 复发
    expect(subagentStateRegistry.project(record.childSessionId!).state).toBe('unknown')

    // 复发写检查：清扫不命中 ⇒ 表记录无二次状态迁移（无 FAILED 覆写）
    expect(fake.read(blockId)!.status).toBe(MessageBlockStatus.UNKNOWN)
    fake.clearCalls()
    expect(fake.calls.put).toHaveLength(0)
    expect(fake.calls.update).toHaveLength(0)
  })
})
