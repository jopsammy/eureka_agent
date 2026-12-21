import {
  createCompactionStatusStore,
  isCompacting,
  type CompactionStatus
} from '@renderer/services/CompactionStatusService'
import { describe, expect, it, vi } from 'vitest'

// 2026-12-10（压缩中状态跨会话感知修复）：服务层 entry 隔离红先证资产（纯逻辑 jsdom renderer）。
// 要求：A 的 compacting 不得写进 / 通知 B；切回 A 命中缓存（banner 立即显示），无需重新拉取即可读。
// 说明：CompactionStatusService 的 useCompactionStatus 已随 [sessionId] 重建 subscribe/getSnapshot，
// 本文件锁死 store 级 entry 隔离语义（banner 依赖此语义做跨会话不串态）。

const jsonResponse = (status: number, body: unknown) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body
})

const opCompacting = {
  operation_id: 'op_A',
  state: 'compacting',
  phase: 'generating',
  started_at_ms: 1000,
  updated_at_ms: 1000,
  can_cancel: true,
  initiator: 'human'
}

const makeStore = (fetchImpl: typeof fetch) =>
  createCompactionStatusStore({
    getBaseUrl: () => 'http://127.0.0.1:8770',
    fetchImpl,
    setTimeoutImpl: () => ({}) as unknown as ReturnType<typeof setTimeout>,
    clearTimeoutImpl: () => {}
  })

describe('CompactionStatusService entry 隔离（跨会话不串态）', () => {
  it('A compacting / B 无 operation：各 entry 独立；A 刷新不通知 B；切回 A 命中缓存', async () => {
    const fetchImpl = vi.fn(async (input: string | URL | Request) => {
      const url = String(input)
      if (url.includes('/session/ses_A/compaction')) {
        return jsonResponse(200, { ok: true, operation: opCompacting, can_compact: false })
      }
      if (url.includes('/session/ses_B/compaction')) {
        return jsonResponse(200, { ok: true, operation: null, can_compact: true })
      }
      return jsonResponse(404, {})
    }) as unknown as typeof fetch

    const store = makeStore(fetchImpl)

    await store.refresh('ses_A')
    await store.refresh('ses_B')

    expect(isCompacting(store.getSnapshot('ses_A'))).toBe(true)
    // B 有状态对象但 operation 为 null —— 绝不能读到 A 的 compacting。
    const bStatus = store.getSnapshot('ses_B')
    expect(bStatus).not.toBeNull()
    expect((bStatus as CompactionStatus).operation).toBeNull()
    expect(isCompacting(bStatus)).toBe(false)

    // B 的订阅者不被 A 的刷新通知（entry 隔离）。
    let bNotified = 0
    const unsubscribeB = store.subscribe('ses_B', () => {
      bNotified += 1
    })
    await store.refresh('ses_A')
    expect(bNotified).toBe(0)
    expect(isCompacting(store.getSnapshot('ses_A'))).toBe(true)

    // 切回 A：缓存即 compacting（无需先 interact 再显示）。
    expect(store.getSnapshot('ses_A')?.operation?.state).toBe('compacting')

    // A 的订阅者确实被通知（对照组，证明计数探针有效）。
    let aNotified = 0
    const unsubscribeA = store.subscribe('ses_A', () => {
      aNotified += 1
    })
    await store.refresh('ses_A')
    expect(aNotified).toBeGreaterThan(0)

    unsubscribeB()
    unsubscribeA()
  })

  it('B 刷新失败不污染 A 的 compacting 状态', async () => {
    const fetchImpl = vi.fn(async (input: string | URL | Request) => {
      const url = String(input)
      if (url.includes('/session/ses_A/compaction')) {
        return jsonResponse(200, { ok: true, operation: opCompacting, can_compact: false })
      }
      throw new Error('network down for B')
    }) as unknown as typeof fetch

    const store = makeStore(fetchImpl)
    await store.refresh('ses_A')
    expect(isCompacting(store.getSnapshot('ses_A'))).toBe(true)

    // B 网络失败：其 entry 保持 null（不静默伪造），A 不受影响。
    await store.refresh('ses_B')
    expect(store.getSnapshot('ses_B')).toBeNull()
    expect(isCompacting(store.getSnapshot('ses_A'))).toBe(true)
  })
})
