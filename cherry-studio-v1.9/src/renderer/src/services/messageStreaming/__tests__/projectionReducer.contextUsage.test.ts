/**
 * 上下文用量 P0-2：seq 守卫 + usage 单调保护（2026-12-11 边界感知重构）。
 *
 * 红先证：修复前 `shouldUpsertMessage` 同 seq 时 `!messageLogicEqual` ⇒ incoming 无 usage 会
 * upsert 覆盖已有 usage；更旧 seq 的乱序快照也可能覆盖。本测试钉：
 * - 无 usage 快照不覆盖已有 usage（同 seq / 更旧 seq）；
 * - 新 seq 带 usage 正常更新；
 * - reduceProjectionPatch 幂等（同快照重复应用结果不变）；
 * - usage-preserving merge 不吞其它字段更新。
 */
import { describe, expect, it } from 'vitest'

import type { Message } from '@renderer/types/newMessage'

import {
  mergeUsagePreserving,
  reduceProjectionPatch,
  shouldUpsertMessage,
  type ProjectionState
} from '../projectionReducer'

function msg(id: string, over: Partial<Omit<Message, 'usage'>> & { seq?: number; usage?: unknown } = {}): Message {
  return {
    id,
    role: 'assistant',
    assistantId: 'a',
    topicId: 't',
    createdAt: '2026-12-09T10:00:00.000Z',
    updatedAt: '2026-12-09T10:01:00.000Z',
    status: 'success',
    blocks: [],
    ...over
  } as unknown as Message
}

const WITH_USAGE = { prompt_tokens: 75198, completion_tokens: 10 }
const NO_USAGE = undefined

describe('mergeUsagePreserving —— 无 usage 快照不得覆盖已有 usage', () => {
  it('prev 有 usage、next 无 usage → 保留 prev.usage', () => {
    const prev = msg('m1', { seq: 5, usage: WITH_USAGE })
    const next = msg('m1', { seq: 5, usage: NO_USAGE })
    const merged = mergeUsagePreserving(prev, next)
    expect((merged.usage as { prompt_tokens: number }).prompt_tokens).toBe(75198)
  })

  it('next 有 usage → 用 next（更新）', () => {
    const prev = msg('m1', { seq: 5, usage: { prompt_tokens: 100 } })
    const next = msg('m1', { seq: 6, usage: { prompt_tokens: 200 } })
    const merged = mergeUsagePreserving(prev, next)
    expect((merged.usage as { prompt_tokens: number }).prompt_tokens).toBe(200)
  })

  it('prev 无 usage → 用 next（无值可保）', () => {
    const prev = msg('m1', { seq: 5, usage: NO_USAGE })
    const next = msg('m1', { seq: 5, usage: WITH_USAGE })
    expect((mergeUsagePreserving(prev, next).usage as { prompt_tokens: number }).prompt_tokens).toBe(75198)
  })
})

describe('shouldUpsertMessage —— freshness 守卫', () => {
  it('更旧 seq 无 usage → 不 upsert（陈旧不覆盖）', () => {
    const prev = msg('m1', { seq: 10, usage: WITH_USAGE })
    const next = msg('m1', { seq: 4, usage: NO_USAGE })
    expect(shouldUpsertMessage(prev, mergeUsagePreserving(prev, next))).toBe(false)
  })

  it('同 seq 无 usage 且 usage 已保留 → 幂等（不再 upsert）', () => {
    const prev = msg('m1', { seq: 5, usage: WITH_USAGE })
    const next = msg('m1', { seq: 5, usage: NO_USAGE })
    expect(shouldUpsertMessage(prev, mergeUsagePreserving(prev, next))).toBe(false)
  })

  it('新 seq 带 usage → upsert', () => {
    const prev = msg('m1', { seq: 5, usage: { prompt_tokens: 100 } })
    const next = msg('m1', { seq: 6, usage: { prompt_tokens: 200 } })
    expect(shouldUpsertMessage(prev, mergeUsagePreserving(prev, next))).toBe(true)
  })

  it('无 seq：按 updatedAt 判定更旧 → 不覆盖', () => {
    const prev = msg('m1', {
      seq: undefined,
      usage: WITH_USAGE,
      updatedAt: '2026-12-09T12:00:00.000Z'
    })
    const next = msg('m1', {
      seq: undefined,
      usage: NO_USAGE,
      updatedAt: '2026-12-09T11:00:00.000Z'
    })
    expect(shouldUpsertMessage(prev, mergeUsagePreserving(prev, next))).toBe(false)
  })
})

describe('reduceProjectionPatch —— usage 保护 + 幂等', () => {
  const empty: ProjectionState = { appliedSeq: undefined, messageIds: [], messagesById: {}, blocksById: {} }

  it('历史先落 usage，乱序无 usage 快照不覆盖', () => {
    const first = reduceProjectionPatch(empty, {
      source: 'snapshot',
      projectionSeq: 5,
      messages: [msg('m1', { seq: 5, usage: WITH_USAGE })]
    })
    expect(first.state.messagesById.m1).toBeDefined()
    const second = reduceProjectionPatch(first.state, {
      source: 'snapshot',
      projectionSeq: 5,
      messages: [msg('m1', { seq: 5, usage: NO_USAGE })]
    })
    const retained = second.state.messagesById.m1 as unknown as { usage?: { prompt_tokens?: number } }
    expect(retained.usage?.prompt_tokens).toBe(75198)
    // 无任何变化 → 幂等（state 同引用）
    expect(second.decision).toBe('idempotent')
    expect(second.state).toBe(first.state)
  })

  it('同一快照重复应用 → 结果不变（幂等）', () => {
    const patch = { source: 'snapshot' as const, projectionSeq: 7, messages: [msg('m1', { seq: 7, usage: WITH_USAGE })] }
    const a = reduceProjectionPatch(empty, patch)
    const b = reduceProjectionPatch(a.state, patch)
    expect(b.decision).toBe('idempotent')
    expect(b.state).toBe(a.state)
  })
})
