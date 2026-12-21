/**
 * 上下文用量装配测试（renderer / jsdom 纯逻辑装配例外，AGENTS §4.8 U-3=A）。
 *
 * 与 `useSessionContextUsage.logic.test.ts`（纯函数）不同：本文件用**真实**
 * `newMessage` reducer + 真实 `selectMessagesForTopic` selector + 真实 `computeContextUsage`
 * 派生，钉住「store 写入 → selector 取值 → 边界/状态机/用量派生」全回路。
 *
 * ⚠️ 不挂载 React 树：AGENTS §4.8 已定论 jsdom `renderer` project 环境级不可用（React 19 双实例）；
 * 「挂载 hook/组件」归 renderer-browser。故这里以「真 reducer + 真 selector + 真派生」组装，
 * 不 renderHook。hook 的订阅/刷新等副作用行为列入发布残差（人工活测）。
 *
 * 红先证（反事实断言，旧实现必炸）：
 * - 清空后无边界感知 → 显示清空前旧值 90000（现应 cleared/null）；
 * - 撤销删除后以 store 实际为准（现应回退前一条有效 usage）；
 * - 乱序无 usage 快照覆盖已有 usage（现应保留）；
 * - 中断态/未知分母/复合模型归属。
 */
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import newMessageReducer, { newMessagesActions, selectMessagesForTopic } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

import {
  computeContextUsage,
  deriveStateHint,
  findLastClearIndex,
  mergeContextEpoch,
  resolveContextTopicId,
  type ProviderLimitsMap
} from '../contextUsageModel'

const TOPIC = 'agent-session:root-1'

function buildStore() {
  return configureStore({ reducer: combineReducers({ messages: newMessageReducer }) })
}
type Store = ReturnType<typeof buildStore>

const LIMITS: ProviderLimitsMap = {
  models: {
    'deepseek-flash': { context: 128000 },
    'deepseek:deepseek-flash': { context: 128000 },
    'deepseek-v4-pro': { context: 256000 }
  },
  asOf: 1
}

function userMessage(id: string, over: Record<string, unknown> = {}): Message {
  return {
    id,
    role: 'user',
    topicId: TOPIC,
    createdAt: '2026-12-09T10:00:00Z',
    status: 'success',
    blocks: [],
    ...over
  } as unknown as Message
}

function assistantMessage(
  id: string,
  usage: Record<string, unknown> | undefined,
  over: Record<string, unknown> = {}
): Message {
  return {
    id,
    role: 'assistant',
    topicId: TOPIC,
    createdAt: '2026-12-09T10:01:00Z',
    status: 'success',
    blocks: [],
    usage,
    ...over
  } as unknown as Message
}

function seed(store: Store, topicId: string, messages: Message[], compaction?: Record<string, unknown>) {
  store.dispatch(
    newMessagesActions.messagesReceived({
      topicId,
      messages,
      ...(compaction ? { compaction: compaction as never } : {})
    })
  )
}

/** 真实 selector 取值 + 真实派生（评估 hook 内部的纯计算等价路径）。 */
function viewFor(store: Store, topicId: string, extra?: { epoch?: unknown; selectedModelRef?: string | null }) {
  const messages = selectMessagesForTopic(store.getState() as never, topicId)
  const clearIndex = findLastClearIndex(messages as never)
  const stateHint = deriveStateHint({
    hasTopic: Boolean(topicId),
    loaded: Boolean(store.getState().messages.messageIdsByTopic[topicId]),
    loading: false,
    unavailable: false,
    hasMessages: messages.length > 0
  })
  return computeContextUsage(messages as never, LIMITS, {
    clearIndex,
    stateHint,
    selectedModelRef: extra?.selectedModelRef ?? null,
    epoch: (extra?.epoch as never) ?? null
  })
}

describe('装配：真 reducer + 真 selector + 真派生', () => {
  it('打开即有历史（最后 assistant usage）→ input=75198 / percent=59', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 75198, completion_tokens: 946 }, { modelId: 'deepseek-flash' })
    ])
    const view = viewFor(store, TOPIC)
    expect(view.inputTokens).toBe(75198)
    expect(view.percent).toBe(59)
    expect(view.state).toBe('ready')
    expect(view.limitContext).toBe(128000)
  })

  it('清空/新上下文：最后一条 type:clear 之后无 assistant → cleared，绝不显示清空前旧值（反事实：旧 90000/70%）', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 90000 }, { modelId: 'deepseek-flash' }),
      { ...userMessage('c1'), type: 'clear' } as unknown as Message
    ])
    const view = viewFor(store, TOPIC)
    expect(view.state).toBe('cleared')
    expect(view.cleared).toBe(true)
    expect(view.inputTokens).toBeNull()
    expect(view.percent).toBeNull()
  })

  it('清空后再来一轮 assistant → 恢复 ready 并取新值', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 90000 }, { modelId: 'deepseek-flash' }),
      { ...userMessage('c1'), type: 'clear' } as unknown as Message,
      userMessage('u2'),
      assistantMessage('a2', { prompt_tokens: 40000 }, { modelId: 'deepseek-flash' })
    ])
    const view = viewFor(store, TOPIC)
    expect(view.state).toBe('ready')
    expect(view.inputTokens).toBe(40000)
    expect(view.percent).toBe(31)
  })

  it('撤销/删除：删除最后 assistant 后以 store 实际为准，回退到前一条有效 usage', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 12800 }, { modelId: 'deepseek-flash' }),
      userMessage('u2'),
      assistantMessage('a2', { prompt_tokens: 64000 }, { modelId: 'deepseek-flash' })
    ])
    expect(viewFor(store, TOPIC).inputTokens).toBe(64000)
    store.dispatch(newMessagesActions.removeMessage({ topicId: TOPIC, messageId: 'a2' }))
    const view = viewFor(store, TOPIC)
    expect(view.inputTokens).toBe(12800)
    expect(view.percent).toBe(10)
  })

  it('中断：最后 assistant status=interrupted → state interrupted，仍展示最后用量', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 50000 }, { modelId: 'deepseek-flash', status: 'interrupted' })
    ])
    const view = viewFor(store, TOPIC)
    expect(view.state).toBe('interrupted')
    expect(view.interrupted).toBe(true)
    expect(view.inputTokens).toBe(50000)
  })

  it('未知分母（无选中回退）→ degraded，percent=null 但 tokens 仍在', () => {
    const store = buildStore()
    seed(store, TOPIC, [userMessage('u1'), assistantMessage('a1', { prompt_tokens: 50000 }, { modelId: 'unknown-model' })])
    const view = viewFor(store, TOPIC)
    expect(view.state).toBe('degraded')
    expect(view.percent).toBeNull()
    expect(view.inputTokens).toBe(50000)
  })

  it('乱序无 usage 快照不覆盖已有 usage（真 reducer）', () => {
    const store = buildStore()
    seed(store, TOPIC, [userMessage('u1'), assistantMessage('a1', { prompt_tokens: 64000 }, { modelId: 'deepseek-flash' })])
    expect(viewFor(store, TOPIC).inputTokens).toBe(64000)
    // 同 id「无 usage」快照晚到（重启/乱序）——不得抹掉已有 usage。
    seed(store, TOPIC, [userMessage('u1'), assistantMessage('a1', undefined, { modelId: 'deepseek-flash' })])
    const view = viewFor(store, TOPIC)
    expect(view.inputTokens).toBe(64000)
    expect(view.percent).toBe(50)
  })
})

describe('装配：残差 R1/R2/R3/R4（真 reducer + 真 selector + 真派生）', () => {
  it('R1：hasAppliedCompaction 无 seq/时间 → epoch_unknown，绝不以 ready 旧值呈现', () => {
    const store = buildStore()
    seed(store, TOPIC, [userMessage('u1'), assistantMessage('a1', { prompt_tokens: 90000 }, { modelId: 'deepseek-flash' })])
    const view = viewFor(store, TOPIC, { epoch: { hasAppliedCompaction: true } })
    expect(view.state).toBe('epoch_unknown')
    expect(view.percent).toBeNull()
    expect(view.epochUnknown).toBe(true)
    expect(view.inputTokens).toBe(90000) // 旧 tokens 可显示，但状态非 ready
    expect(view.state).not.toBe('ready')
  })

  it('R2：历史消息仅扁平 modelId，provider 从同 topic assistant 推导复合分母', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      // 有效历史消息：模型对象含 provider（p1），仅用于推导 provider hint
      assistantMessage('a1', { prompt_tokens: 1 }, { model: { id: 'deepseek-flash', provider: 'deepseek' }, modelId: 'deepseek-flash' }),
      // usage 消息仅扁平 modelId（无 model.provider）
      assistantMessage('a2', { prompt_tokens: 64000 }, { modelId: 'deepseek-flash' })
    ])
    const view = viewFor(store, TOPIC)
    expect(view.limitContext).toBe(128000) // deepseek:deepseek-flash 复合键（assembly LIMITS 已含）
    expect(view.percent).toBe(50)
  })

  it('R3：clear 与压缩并存，压缩更晚且边界后无 usage → compacted', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 90000 }, { modelId: 'deepseek-flash', seq: 3 }),
      { ...userMessage('c1'), type: 'clear' } as unknown as Message,
      { ...userMessage('u2'), seq: 6 } as unknown as Message
    ])
    const view = viewFor(store, TOPIC, { epoch: { lastCompactedSeq: 8, hasAppliedCompaction: true } })
    expect(view.state).toBe('compacted')
    expect(view.compacted).toBe(true)
    expect(view.hasUsage).toBe(false)
  })

  it('R4：最后一条 assistant prompt_tokens=0 → 视为无 usage，回退前一条有效值', () => {
    const store = buildStore()
    seed(store, TOPIC, [
      userMessage('u1'),
      assistantMessage('a1', { prompt_tokens: 12800 }, { modelId: 'deepseek-flash' }),
      userMessage('u2'),
      assistantMessage('a2', { prompt_tokens: 0 }, { modelId: 'deepseek-flash' })
    ])
    const view = viewFor(store, TOPIC)
    expect(view.inputTokens).toBe(12800)
    expect(view.percent).toBe(10)
  })
})

describe('resolveContextTopicId —— topicId 优先 / sessionId 回退 / 都空 → 空串', () => {
  it('topicId 非空 → 原样返回（首页 home topic 直传）', () => {
    expect(resolveContextTopicId({ topicId: 'home-topic-1' })).toBe('home-topic-1')
    expect(resolveContextTopicId({ sessionId: 'sess-1', topicId: 'home-topic-1' })).toBe('home-topic-1')
  })

  it('topicId 空 → 回退 agent-session:<sessionId>', () => {
    expect(resolveContextTopicId({ sessionId: 'abc' })).toBe('agent-session:abc')
    expect(resolveContextTopicId({ sessionId: 'abc', topicId: '' })).toBe('agent-session:abc')
  })

  it('都空 → 空串（优雅降级）', () => {
    expect(resolveContextTopicId({})).toBe('')
    expect(resolveContextTopicId({ sessionId: '', topicId: '' })).toBe('')
    expect(resolveContextTopicId({ sessionId: undefined, topicId: undefined })).toBe('')
  })
})

describe('mergeContextEpoch / deriveStateHint —— hook 纯派生规则', () => {
  it('信封 + 实时压缩各取最大 seq/时间', () => {
    const epoch = mergeContextEpoch(
      { lastCompactedSeq: 8, lastCompactedAt: null, hasAppliedCompaction: true },
      { uptoSeq: 12, updatedAtMs: 2000, succeeded: true }
    )
    expect(epoch?.lastCompactedSeq).toBe(12)
    expect(epoch?.lastCompactedAt).toBe(2000)
  })

  it('无任何信号 → null', () => {
    expect(mergeContextEpoch(undefined, undefined)).toBeNull()
  })

  it('stateHint：no session / loading / error 派生', () => {
    expect(deriveStateHint({ hasTopic: false, loaded: false, loading: false, unavailable: false, hasMessages: false })).toBe(
      'no_session'
    )
    expect(deriveStateHint({ hasTopic: true, loaded: false, loading: true, unavailable: false, hasMessages: false })).toBe(
      'loading'
    )
    expect(deriveStateHint({ hasTopic: true, loaded: false, loading: false, unavailable: true, hasMessages: false })).toBe(
      'error'
    )
    expect(deriveStateHint({ hasTopic: true, loaded: true, loading: false, unavailable: false, hasMessages: true })).toBeNull()
  })
})
