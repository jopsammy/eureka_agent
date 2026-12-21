/**
 * F20 B6-3d-A · F-3 补产活体豁免 + I-3 终态禁降级——红先证两跑用例。
 *
 * 变更档：.trae/documents/20261007_模块8_F20B63d渲染回调修复.md
 * 归因依据：test_reports/f20_live/b6/b6_3_block_degradation_analysis.md
 *   §2.5/§三（R3 两块 WAL 版本序列：writing → unknown×3，与三波订阅补产一一对应）；
 *   §三/§六-6（终态回退 re-put：failed(human_aborted)→writing、done→writing）。
 *
 * 被测面：subagentCallbacks.persistSubagentBlockCreated 整块 put 前置守卫
 * （rePutGuardSkips）——「confirmed-empty 误判 → REPLACE 清 store → 重挂载补产 →
 * 覆盖活体」链的渲染层持久化段（主进程段 = B6-3d-B，本批不碰）。
 *
 * 保真纪律（SubagentBlockPersistIdempotency.test.ts 同款）：
 *  - Dexie = 内存行表桩（put 整块替换 / update 字段浅合并 / get 读现值 / filter+
 *    bulkDelete 收敛面——守卫与 R4b 收敛均走真实表语义）；
 *  - 「REPLACE 清 store 后」形态 = 全新 callbacks 实例（空 entities + messages 面），
 *    同 child 同键（blk_subagent_<child> 确定性键）Dexie 行跨实例存活；
 *  - BlockManager 捕获式替身（无 placeholder → 新建分支；handleBlockTransition 落 entities）。
 *
 * 红先证（两跑制）：RED = 反事实断言（期望旧缺陷行为 ⇒ AssertionError 证明判据有
 * 区分力）；GREEN = 正向断言。证据：test_reports/f20_live/b6/b6_3d_a/。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

/**
 * 内存版 message_blocks 表桩：忠实模拟 Dexie 原语语义——
 *  - `get(key)`：读现值（守卫判据输入）
 *  - `put` / `bulkPut`：整条记录替换（upsert）
 *  - `update(id, changes)`：字段级浅合并（记录不存在返回 0）
 *  - `filter` + `bulkDelete`：R4b 同身份收敛面
 */
const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const calls = {
    put: [] as unknown[],
    bulkPut: [] as unknown[],
    update: [] as Array<[string, Record<string, unknown>]>,
    get: [] as string[],
    bulkDelete: [] as string[][]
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
      store.set(key, { ...record, ...clone(changes) })
      return 1
    },
    async get(key: string) {
      calls.get.push(key)
      return clone(store.get(key))
    },
    filter(fn: (row: Record<string, unknown>) => boolean) {
      return { toArray: async () => [...store.values()].filter(fn).map((r) => clone(r)) }
    },
    async bulkDelete(keys: string[]) {
      calls.bulkDelete.push([...keys])
      for (const key of keys) store.delete(key)
      return keys.length
    }
  }

  return {
    table,
    calls,
    read: (id: string) => clone(store.get(id)),
    count: () => store.size,
    keys: () => [...store.keys()],
    clearCalls: () => {
      calls.put.length = 0
      calls.bulkPut.length = 0
      calls.update.length = 0
      calls.get.length = 0
      calls.bulkDelete.length = 0
    },
    reset: () => {
      store.clear()
      calls.put.length = 0
      calls.bulkPut.length = 0
      calls.update.length = 0
      calls.get.length = 0
      calls.bulkDelete.length = 0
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

const MESSAGE_ID = 'msg-b63da'
const TOPIC_ID = 'topic-b63da'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

const blockIdOf = (child: string) => `blk_subagent_${child}`

/** 直播 start（live）：入参状态 WRITING。 */
const liveStart = (child: string) => ({
  type: 'subagent-start' as const,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${child}`,
  childSessionId: child,
  parentSessionId: 'ses_parent_b63da',
  task: '委派任务 (@eureka subagent)'
})

/** 补产 start（restored）：入参状态 UNKNOWN（第三态）。 */
const restoredStart = (child: string) => ({ ...liveStart(child), restored: true })

/** 种子行：模拟「上一视图会话已落库」的 Dexie 现值（跨实例存活）。 */
const seedRow = async (child: string, fields: Partial<SubagentMessageBlock>) => {
  await fake.table.put({
    id: blockIdOf(child),
    messageId: MESSAGE_ID,
    type: MessageBlockType.SUBAGENT,
    status: MessageBlockStatus.WRITING,
    subagent: { name: 'eureka', kind: 'task' },
    ref: `task_${child}`,
    task: '委派任务 (@eureka subagent)',
    childSessionId: child,
    createdAt: '2026-10-07T06:40:00.000Z',
    metadata: { topicId: TOPIC_ID },
    ...fields
  } as SubagentMessageBlock)
}

/**
 * 全新 callbacks 实例 = 「REPLACE 清 store 后 / 重挂载新 assistant 消息」形态：
 * entities 空（块不在 store）+ messages 面未水合（hasRestoredBlockInTopic fail-open）。
 */
const freshCallbacks = () => {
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
    getState: () => ({ messageBlocks: { entities }, messages: { entities: {} } }) as never
  })
  return { callbacks, entities }
}

describe('F20 B6-3d GREEN：re-put 守卫后行为（正向断言）', () => {
  beforeEach(() => fake.reset())

  it('G1 F-3：Dexie 活行（writing）不被补产 re-put 覆盖（零 put、行保持 writing）', async () => {
    const child = 'ses_b63da_f3'
    await seedRow(child, { status: MessageBlockStatus.WRITING })
    fake.clearCalls()
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(restoredStart(child))
    await flush()
    await flush()

    expect(fake.calls.put, '补产整块 put 被守卫跳过').toHaveLength(0)
    const row = fake.read(blockIdOf(child))!
    expect(row.status).toBe(MessageBlockStatus.WRITING)
    expect(row.childSessionId).toBe(child)
  })

  it('G2 I-3 done→writing：终态行不被重复 live start 回退（status/anchorPath/decision 全保留）', async () => {
    const child = 'ses_b63da_done'
    await seedRow(child, {
      status: MessageBlockStatus.DONE,
      anchorPath: 'a.md',
      decision: 'ok'
    })
    fake.clearCalls()
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(liveStart(child))
    await flush()
    await flush()

    expect(fake.calls.put, '回退整块 put 被守卫跳过').toHaveLength(0)
    const row = fake.read(blockIdOf(child))!
    expect(row.status).toBe(MessageBlockStatus.DONE)
    expect(row.anchorPath).toBe('a.md')
    expect(row.decision).toBe('ok')
  })

  it('G3 I-3 failed→writing：终态行（failed+human_aborted）不被回退（WAL aql6d5e3g 回归形态）', async () => {
    const child = 'ses_b63da_failed'
    await seedRow(child, {
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted'
    })
    fake.clearCalls()
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(liveStart(child))
    await flush()
    await flush()

    expect(fake.calls.put, '回退整块 put 被守卫跳过').toHaveLength(0)
    const row = fake.read(blockIdOf(child))!
    expect(row.status).toBe(MessageBlockStatus.FAILED)
    expect(row.failureReason).toBe('human_aborted')
  })

  it('G4 守卫不过拦创建语义：无现值 ⇒ 正常整块 put 落库（live = writing / restored = unknown）', async () => {
    const childLive = 'ses_b63da_new_live'
    const childRestored = 'ses_b63da_new_restored'
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(liveStart(childLive))
    callbacks.onRawData(restoredStart(childRestored))
    await flush()

    expect(fake.calls.put).toHaveLength(2)
    expect(fake.read(blockIdOf(childLive))!.status).toBe(MessageBlockStatus.WRITING)
    expect(fake.read(blockIdOf(childRestored))!.status).toBe(MessageBlockStatus.UNKNOWN)
  })

  it('G5 幂等同值 re-put 放行：现值 unknown + 补产 unknown ⇒ put 照常（R4b 同键 upsert 语义不变）', async () => {
    const child = 'ses_b63da_uu'
    await seedRow(child, { status: MessageBlockStatus.UNKNOWN })
    fake.clearCalls()
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(restoredStart(child))
    await flush()

    expect(fake.calls.put, '同值幂等 re-put 不受守卫拦截').toHaveLength(1)
    expect(fake.read(blockIdOf(child))!.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(fake.count()).toBe(1)
  })

  it('G6 幂等同值 re-put 放行：现值 writing + live writing ⇒ put 照常（重复 live 投递同值刷新）', async () => {
    const child = 'ses_b63da_ww'
    await seedRow(child, { status: MessageBlockStatus.WRITING })
    fake.clearCalls()
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(liveStart(child))
    await flush()

    expect(fake.calls.put, '同值幂等 re-put 不受守卫拦截').toHaveLength(1)
    expect(fake.read(blockIdOf(child))!.status).toBe(MessageBlockStatus.WRITING)
  })

  it('G7 守卫跳过 ⇒ R4b 收敛一并跳过（未写入不删他人行）', async () => {
    const child = 'ses_b63da_conv'
    await seedRow(child, { status: MessageBlockStatus.WRITING })
    // 同身份 legacy uuid 行（R4b 收敛的删除对象——守卫跳过时必须存活）
    await fake.table.put({
      id: '22b12b81-legacy-uuid-row',
      messageId: 'msg-legacy',
      type: MessageBlockType.SUBAGENT,
      status: MessageBlockStatus.WRITING,
      subagent: { name: 'eureka', kind: 'task' },
      ref: `task_${child}`,
      task: 'legacy row',
      childSessionId: child,
      createdAt: '2026-10-07T06:30:00.000Z',
      metadata: { topicId: TOPIC_ID }
    } as SubagentMessageBlock)
    fake.clearCalls()
    const { callbacks } = freshCallbacks()
    callbacks.onRawData(restoredStart(child))
    await flush()
    await flush()

    expect(fake.calls.put).toHaveLength(0)
    expect(fake.calls.bulkDelete, '守卫跳过 ⇒ 收敛不执行').toHaveLength(0)
    expect(fake.count(), '两行均在（未写入不删他人行）').toBe(2)
  })
})
