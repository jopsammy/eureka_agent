/**
 * f8 收口 · 委派流程"处处幂等"收口（②）—— 先红后绿资产（人类裁定 2026-09-14）。
 *
 * 变更文档：.trae/documents/20260914_模块8_委派流程幂等收口.md
 * 来源断面：spec.md §十.1、tasks.md §5.10。
 *
 * 人类判据：「多所有权 ⇒ 必须字段级写。」② `useSessionMergeMapReconcile` 启动期把被删行 topicId
 * 的委派块重指到主行——它**只拥有 `metadata` 键**（status/failureReason/decision/anchorPath 属他人），
 * 原实现整块 `bulkPut` ⇒ 交错时会抹掉他人字段。修复：字段级 `update`，只写 `metadata`。
 *
 * 本文件断言：启动期重指 ⇒ **字段级 update**（只写 metadata）、**不整块写**（bulkPut/put 零调用）、
 * 他人字段（failureReason/status）不被覆盖、记录数不变、非孤儿未被触碰、markApplied 仍被调用
 * （保留一次性启动期语义）。
 *
 * 桩法：`toArray()` 返回**冻结的陈旧快照**，随后才通过 `patch` 向底层写入 failureReason——
 * 复现"读取窗口内另一写者已写入该字段"的交错；整块回写会用陈旧快照覆盖（红），字段级则保留（绿）。
 * 测试环境：权威 project renderer-browser（真实 Chromium + 真 hook，AGENTS.md §4.8）。
 */
import { renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useSessionMergeMapReconcile } from '../useSessionMergeMapReconcile'

/** 忠实模拟 Dexie 原语：update=字段级浅合并；put/bulkPut=整条替换；toArray 可返回冻结陈旧快照。 */
const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  let frozen: Map<string, Record<string, unknown>> | null = null
  const calls = {
    toArray: 0,
    update: [] as Array<[string, Record<string, unknown>]>,
    put: [] as unknown[],
    bulkPut: [] as unknown[]
  }
  const clone = <T>(value: T): T => (value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T))

  const table = {
    async toArray() {
      calls.toArray += 1
      const source = frozen ?? store
      return [...source.values()].map((record) => clone(record))
    },
    async update(key: string, changes: Record<string, unknown>) {
      calls.update.push([key, clone(changes)])
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...(clone(changes) as Record<string, unknown>) })
      return 1
    },
    async put(record: { id: string }) {
      calls.put.push(clone(record))
      store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async bulkPut(records: Array<{ id: string }>) {
      calls.bulkPut.push(clone(records))
      for (const record of records) store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async get(key: string) {
      return clone(store.get(key))
    }
  }

  return {
    table,
    calls,
    seed: (record: { id: string } & Record<string, unknown>) =>
      store.set(record.id, clone(record) as Record<string, unknown>),
    patch: (id: string, changes: Record<string, unknown>) => {
      const record = store.get(id)
      if (record) store.set(id, { ...record, ...clone(changes) })
    },
    read: (id: string) => clone(store.get(id)),
    count: () => store.size,
    /** 冻结当前 store 为 toArray 的陈旧读源（模拟"读取窗口内"的快照） */
    freezeStale: () => {
      frozen = new Map([...store].map(([key, value]) => [key, clone(value)]))
    },
    reset: () => {
      store.clear()
      frozen = null
      calls.toArray = 0
      calls.update.length = 0
      calls.put.length = 0
      calls.bulkPut.length = 0
    }
  }
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

const markApplied = vi.fn(async () => undefined)

describe('② useSessionMergeMapReconcile：启动期重指 = 字段级 update（不整块写）', () => {
  beforeEach(() => {
    fake.reset()
    markApplied.mockClear()
    ;(window as unknown as { api: unknown }).api = {
      agentSessionStream: {
        getSessionMergeMap: async () => ({ merges: [{ removedId: 'removed', keptId: 'kept' }] }),
        markSessionMergeMapApplied: markApplied
      }
    }
  })

  it('只 update 孤儿块的 metadata；他人字段不被覆盖、无整块写、记录数不变', async () => {
    fake.seed({ id: 'blk-orphan', metadata: { topicId: 'agent-session:removed' }, status: 'failed' })
    fake.seed({ id: 'blk-other', metadata: { topicId: 'agent-session:kept' }, status: 'done' })

    // 交错：hook 读到的孤儿快照（不含 failureReason）；此后另一写者向底层写入该字段
    fake.freezeStale()
    fake.patch('blk-orphan', { failureReason: 'human_aborted' })

    renderHook(() => useSessionMergeMapReconcile())

    await waitFor(() => expect(fake.read('blk-orphan')!.metadata).toEqual({ topicId: 'agent-session:kept' }))

    const orphan = fake.read('blk-orphan')!
    // 修复前（整块回写陈旧快照）⇒ failureReason 被抹（红）；修复后（字段级）⇒ 仍在（绿）
    expect(orphan.failureReason).toBe('human_aborted')
    expect(orphan.status).toBe('failed')

    expect(fake.calls.update).toHaveLength(1)
    expect(fake.calls.update[0][0]).toBe('blk-orphan')
    expect(fake.calls.update[0][1]).toEqual({ metadata: { topicId: 'agent-session:kept' } })
    expect(fake.calls.bulkPut).toHaveLength(0)
    expect(fake.calls.put).toHaveLength(0)

    expect(fake.count()).toBe(2)
    // 非孤儿未被触碰（仍指向 kept）
    expect(fake.read('blk-other')).toEqual({ id: 'blk-other', metadata: { topicId: 'agent-session:kept' }, status: 'done' })
    // 一次性启动期语义保持：消费成功标记 applied
    expect(markApplied).toHaveBeenCalledTimes(1)
  })
})
