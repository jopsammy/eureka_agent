import { describe, expect, it } from 'vitest'

import { computeAssistantTextEvidence } from '../entryEvidence'
import { isEntryNarrowSubscriptionEnabled } from '../f02OptimizationSwitches'

const ROOT = 'session_1'
const TOPIC = `agent-session:${ROOT}`

type Msg = { id: string; role: string; blocks: string[] }

const messagesOf = (list: Msg[]) => ({
  entities: Object.fromEntries(list.map((m) => [m.id, m])),
  messageIdsByTopic: { [TOPIC]: list.map((m) => m.id) }
})
const blocksOf = (map: Record<string, { type: string; content?: string }>) => ({ entities: map })

const base = {
  rootSessionId: ROOT,
  turnStartAtMs: 1000,
  turnEndedAt: '1970-01-01T00:00:02.000Z',
  boundaries: [{ originInputId: 'u1' }]
}

describe('R11 entry evidence（窄化订阅的单一判定口径）', () => {
  it('有 origin 之后的非空 assistant 文本 ⇒ true', () => {
    expect(
      computeAssistantTextEvidence({
        ...base,
        messages: messagesOf([
          { id: 'u1', role: 'user', blocks: [] },
          { id: 'a1', role: 'assistant', blocks: ['b1'] }
        ]),
        blocks: blocksOf({ b1: { type: 'main_text', content: 'hello' } })
      })
    ).toBe(true)
  })

  it('空 assistant 文本 / 空块 ⇒ false（不得把「消息壳存在」当证据）', () => {
    expect(
      computeAssistantTextEvidence({
        ...base,
        messages: messagesOf([
          { id: 'u1', role: 'user', blocks: [] },
          { id: 'a1', role: 'assistant', blocks: ['b1'] }
        ]),
        blocks: blocksOf({ b1: { type: 'main_text', content: '   ' } })
      })
    ).toBe(false)
  })

  it('origin 之前的 assistant 文本不算本回合 ⇒ false', () => {
    expect(
      computeAssistantTextEvidence({
        ...base,
        messages: messagesOf([
          { id: 'a0', role: 'assistant', blocks: ['b0'] },
          { id: 'u1', role: 'user', blocks: [] }
        ]),
        blocks: blocksOf({ b0: { type: 'main_text', content: 'old turn' } })
      })
    ).toBe(false)
  })

  it('时间门不成立（endedAt < turnStart）⇒ false', () => {
    expect(
      computeAssistantTextEvidence({
        ...base,
        turnEndedAt: '1970-01-01T00:00:00.500Z',
        messages: messagesOf([
          { id: 'u1', role: 'user', blocks: [] },
          { id: 'a1', role: 'assistant', blocks: ['b1'] }
        ]),
        blocks: blocksOf({ b1: { type: 'main_text', content: 'hello' } })
      })
    ).toBe(false)
  })

  it('缺 boundaries / 缺 rootSessionId ⇒ false（不猜）', () => {
    const messages = messagesOf([
      { id: 'u1', role: 'user', blocks: [] },
      { id: 'a1', role: 'assistant', blocks: ['b1'] }
    ])
    const blocks = blocksOf({ b1: { type: 'main_text', content: 'hello' } })
    expect(computeAssistantTextEvidence({ ...base, boundaries: [], messages, blocks })).toBe(false)
    expect(computeAssistantTextEvidence({ ...base, rootSessionId: null, messages, blocks })).toBe(false)
  })

  it('legacy 快照与 narrow 快照同口径（同一 store 片）', () => {
    const messages = messagesOf([
      { id: 'u1', role: 'user', blocks: [] },
      { id: 'a1', role: 'assistant', blocks: ['b1'] }
    ])
    const blocks = blocksOf({ b1: { type: 'main_text', content: 'hello' } })
    const legacy = computeAssistantTextEvidence({ ...base, messages, blocks })
    const narrow = computeAssistantTextEvidence({ ...base, messages: { ...messages }, blocks: { ...blocks } })
    expect(narrow).toBe(legacy)
  })

  it('A/B 开关：缺省 OFF；显式置 true 才启用', () => {
    const g = globalThis as unknown as Record<string, unknown>
    const prev = g.__eureka_entry_narrow
    try {
      delete g.__eureka_entry_narrow
      // R17-NOTIFY A/B（2026-11-20）：live 2 例对 notify_gap 无显著影响 ⇒ 生产缺省保持 OFF。
      expect(isEntryNarrowSubscriptionEnabled()).toBe(false)
      g.__eureka_entry_narrow = true
      expect(isEntryNarrowSubscriptionEnabled()).toBe(true)
      g.__eureka_entry_narrow = false
      expect(isEntryNarrowSubscriptionEnabled()).toBe(false)
    } finally {
      if (prev === undefined) delete g.__eureka_entry_narrow
      else g.__eureka_entry_narrow = prev
    }
  })
})
