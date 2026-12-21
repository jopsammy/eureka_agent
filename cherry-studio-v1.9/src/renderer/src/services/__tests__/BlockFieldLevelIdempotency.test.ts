/**
 * f8 收口 · 块写入的字段级幂等改造 —— 先红后绿资产（人类裁定 2026-09-14）。
 *
 * 变更文档：.trae/documents/20260914_模块8_块写入字段级幂等.md
 * 来源断面：spec.md §十.1 残余项、tasks.md §5.9（GN-004 MEDIUM 观察项）。
 *
 * 人类裁定原话：「把『读-改-写（整块回写）』改为**字段级更新**，从根上消除『副标被覆盖
 * （lost update）』的交错窗口。最终意图就是**处处幂等**，没有疑问。」
 * ⇒ 判定口径 = 幂等性：① 不覆盖他人字段；② 重复写同值无副作用。
 *
 * 本文件断言（针对 `persistDelegationBlockFields` 写入原语 + 生产者站点）：
 *   A. **交错（lost update）**：自愈站点先读到陈旧副本 → 中止写入 failureReason →
 *      自愈用旧副本落库 ⇒ failureReason **仍在**（整块回写会丢失 ⇒ 红）。
 *   B. **幂等**：同值连写 N(≥3) 次 ⇒ 字段值稳定、记录数不变、**无整块写入**（put/bulkPut 零调用）。
 *   C. **不覆盖他人字段**：写 status/decision 不改动 failureReason / metadata.topicId。
 *   D. **兜底 upsert**：记录不存在时仍落库（保住原 bulkPut 的 upsert 行为）。
 *   E. **生产者站点**：字段级 update 仅含 failureReason，**不读库、不整块写**。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, type SubagentMessageBlock } from '@renderer/types/newMessage'

import { persistDelegationBlockFields, reconcileDelegationHumanAbort } from '../delegationAbort'

/**
 * 内存版 message_blocks 表桩：忠实模拟 Dexie 原语语义——
 *  - `update(id, changes)`：**字段级浅合并**（只动给定 key；记录不存在返回 0）
 *  - `put` / `bulkPut`：**整条记录替换**（upsert）
 *  - `get`：返回快照克隆（结构化克隆语义）
 * `freezeStale()` 用于构造「读-改-写」交错窗口：让 `get` 恒返回**写入前**的快照。
 */
const fake = vi.hoisted(() => {
  const store = new Map<string, unknown>()
  const staleSnapshot = new Map<string, unknown>()
  let staleMode = false
  const calls = {
    get: [] as string[],
    update: [] as Array<[string, Record<string, unknown>]>,
    put: [] as unknown[],
    bulkPut: [] as unknown[]
  }
  const clone = <T>(value: T): T => (value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T))

  const table = {
    async get(key: string) {
      calls.get.push(key)
      const source = staleMode ? (staleSnapshot.get(key) ?? store.get(key)) : store.get(key)
      return clone(source)
    },
    async update(key: string, changes: Record<string, unknown>) {
      calls.update.push([key, clone(changes)])
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...(record as object), ...clone(changes) })
      return 1
    },
    async put(record: { id: string }) {
      calls.put.push(clone(record))
      store.set(record.id, clone(record))
    },
    async bulkPut(records: Array<{ id: string }>) {
      calls.bulkPut.push(clone(records))
      for (const record of records) {
        store.set(record.id, clone(record))
      }
    }
  }

  return {
    table,
    calls,
    seed: (record: { id: string }) => store.set(record.id, clone(record)),
    read: (id: string) => clone(store.get(id)) as Record<string, unknown> | undefined,
    count: () => store.size,
    freezeStale: () => {
      staleMode = true
      staleSnapshot.clear()
      for (const [key, value] of store) staleSnapshot.set(key, clone(value))
    },
    unfreezeStale: () => {
      staleMode = false
      staleSnapshot.clear()
    },
    reset: () => {
      store.clear()
      staleSnapshot.clear()
      staleMode = false
      calls.get.length = 0
      calls.update.length = 0
      calls.put.length = 0
      calls.bulkPut.length = 0
    }
  }
})

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock =>
  ({
    id: 'blk-1',
    messageId: 'msg-1',
    type: 'subagent',
    createdAt: '2026-09-14T00:00:00.000Z',
    status: 'writing',
    subagent: { name: 'Homura', kind: 'governance' },
    ref: 'S2:步1',
    childSessionId: 'child-1',
    task: '写入治理锚点 S2:步1',
    ...overrides
  }) as SubagentMessageBlock

describe('A. 交错（lost update）：字段级写入不覆盖他人字段', () => {
  beforeEach(() => fake.reset())

  it('先写 failureReason，再用陈旧副本执行自愈落库 ⇒ failureReason 仍在', async () => {
    fake.seed(makeBlock({ status: MessageBlockStatus.WRITING, metadata: { topicId: 'topic-x' } }))

    // ① 自愈站点读取（陈旧副本）——get 发生在中止写入之前（交错窗口的「读」侧）
    fake.freezeStale()
    const staleSelfHealRead = (await fake.table.get('blk-1')) as SubagentMessageBlock

    // ② 中止生产者随后写入 failureReason（字段级）
    await fake.table.update('blk-1', { failureReason: 'human_aborted' })

    // ③ 自愈站点用【旧副本】执行落库合并（交错窗口的「写」侧）
    await persistDelegationBlockFields('blk-1', { status: MessageBlockStatus.DONE, decision: 'ok' }, staleSelfHealRead)

    const record = fake.read('blk-1')!
    // 修复前（整块回写）⇒ 此处 failureReason 丢失（红）；修复后（字段级）⇒ 仍在（绿）
    expect(record.failureReason).toBe('human_aborted')
    expect(record.status).toBe('done')
    expect(record.decision).toBe('ok')
    // 他人字段（metadata.topicId）不受影响
    expect(record.metadata).toEqual({ topicId: 'topic-x' })
    expect(fake.count()).toBe(1)
  })

  it('生产者写入 failureReason 后再执行自愈 ⇒ 两路各自字段并存（端到端交错）', async () => {
    fake.seed(makeBlock({ status: MessageBlockStatus.FAILED, metadata: { topicId: 'topic-y' } }))
    ;(window as unknown as { api: unknown }).api = {
      agentSessionStream: {
        getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' })
      }
    }
    fake.freezeStale()
    const staleSelfHealRead = (await fake.table.get('blk-1')) as SubagentMessageBlock

    await reconcileDelegationHumanAbort(vi.fn(), [makeBlock({ status: MessageBlockStatus.FAILED })], 'child-1')
    await persistDelegationBlockFields('blk-1', { status: MessageBlockStatus.FAILED, decision: 'aborted' }, staleSelfHealRead)

    const record = fake.read('blk-1')!
    expect(record.failureReason).toBe('human_aborted')
    expect(record.decision).toBe('aborted')
    expect(record.metadata).toEqual({ topicId: 'topic-y' })
    expect(fake.count()).toBe(1)
  })
})

describe('B. 幂等：重复写同值无副作用', () => {
  beforeEach(() => fake.reset())

  it('同一 helper 连写 3 次同值 ⇒ 结果与 1 次相同（字段稳定、记录数不变、无整块写入）', async () => {
    fake.seed(makeBlock({ status: MessageBlockStatus.WRITING, metadata: { topicId: 'topic-x' } }))

    await persistDelegationBlockFields('blk-1', { failureReason: 'human_aborted' }, makeBlock())
    const afterOne = fake.read('blk-1')!

    await persistDelegationBlockFields('blk-1', { failureReason: 'human_aborted' }, makeBlock())
    await persistDelegationBlockFields('blk-1', { failureReason: 'human_aborted' }, makeBlock())
    const afterThree = fake.read('blk-1')!

    expect(afterThree).toEqual(afterOne)
    expect(afterThree.failureReason).toBe('human_aborted')
    expect(afterThree.status).toBe('writing') // 他人字段未被触碰
    expect(fake.count()).toBe(1)
    // 可观察副作用：无整块写入（put / bulkPut 零调用）
    expect(fake.calls.put).toHaveLength(0)
    expect(fake.calls.bulkPut).toHaveLength(0)
  })
})

describe('C/D. 字段级写入的边界', () => {
  beforeEach(() => fake.reset())

  it('字段级：只动给定 key，保留库中他人字段（failureReason + metadata）', async () => {
    fake.seed(
      makeBlock({ status: MessageBlockStatus.FAILED, decision: 'old', failureReason: 'human_aborted', metadata: { topicId: 'topic-z' } })
    )
    await persistDelegationBlockFields('blk-1', { status: MessageBlockStatus.DONE }, makeBlock({ status: MessageBlockStatus.FAILED }))
    const record = fake.read('blk-1')!
    expect(record.status).toBe('done')
    expect(record.decision).toBe('old')
    expect(record.failureReason).toBe('human_aborted')
    expect(record.metadata).toEqual({ topicId: 'topic-z' })
  })

  it('兜底 upsert：记录不存在时仍落库（保住原 bulkPut 的 upsert 行为）', async () => {
    await persistDelegationBlockFields(
      'blk-1',
      { status: MessageBlockStatus.DONE, decision: 'ok' },
      makeBlock({ metadata: { topicId: 'topic-new' } })
    )
    const record = fake.read('blk-1')!
    expect(record).toMatchObject({ id: 'blk-1', status: 'done', decision: 'ok', metadata: { topicId: 'topic-new' } })
    expect(fake.count()).toBe(1)
  })
})

describe('E. 生产者站点：字段级写入，不读库、不整块写', () => {
  beforeEach(() => fake.reset())

  it('命中 failed(human_aborted) ⇒ update 仅含 failureReason；get/bulkPut/put 零调用', async () => {
    fake.seed(makeBlock({ status: MessageBlockStatus.FAILED, metadata: { topicId: 'topic-z' } }))
    ;(window as unknown as { api: unknown }).api = {
      agentSessionStream: {
        getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' })
      }
    }
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ status: MessageBlockStatus.FAILED })], 'child-1')

    expect(dispatch).toHaveBeenCalledTimes(1)
    expect(fake.calls.update).toHaveLength(1)
    expect(fake.calls.update[0][0]).toBe('blk-1')
    expect(fake.calls.update[0][1]).toEqual({ failureReason: 'human_aborted' })
    expect(fake.calls.get).toHaveLength(0) // 字段级写入无需读库（修复前整块回写需 get ⇒ 红）
    expect(fake.calls.bulkPut).toHaveLength(0)
    expect(fake.calls.put).toHaveLength(0)
    expect(fake.read('blk-1')!.failureReason).toBe('human_aborted')
  })
})
