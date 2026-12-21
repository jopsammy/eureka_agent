import {
  callEurekaCapability,
  capabilityPath,
  clearTopicStateMarkers,
  EUREKA_FORK_SESSION_CREATED_EVENT,
  extractForkChildId,
  normalizeEurekaBridgeBaseUrl,
  subscribeEurekaForkSessionCreated,
  writeTopicStateMarker
} from '@renderer/hooks/useMessageOperations'
import {
  readPersistedTopicState,
  selectTopicSessionState,
  topicStateStorageKey
} from '@renderer/hooks/useTopicState'
import store from '@renderer/store'
import { newMessagesActions } from '@renderer/store/newMessage'
import type { MessagesState } from '@renderer/store/newMessage'
import type { Topic } from '@renderer/types'
import { beforeEach, describe, expect, it, vi } from 'vitest'

// f28 WP3：能力 id → U0 桥端点接线（纯函数两层：路径构造 + 调用三态）。
// 红先证：F28_WP3_RED=1 时启用反事实断言（期望失败），正向跑不启用。
const RED = typeof process !== 'undefined' && process.env?.F28_WP3_RED === '1'
const PERSIST_RED = typeof process !== 'undefined' && process.env?.F28_C5_PERSIST_RED === '1'

type FetchCall = { url: string; init?: RequestInit }

const makeFetch = (
  handler: (call: FetchCall) => Promise<{ ok: boolean; status: number; json?: () => Promise<unknown> }>
) => {
  const calls: FetchCall[] = []
  const impl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const call = { url: String(input), init }
    calls.push(call)
    return handler(call)
  })
  return { fetchImpl: impl as unknown as typeof fetch, calls }
}

describe('capabilityPath (f28 WP3)', () => {
  it('四能力路径与端点映射（compact → summarize）', () => {
    expect(capabilityPath('revert', 'ses_1', { messageId: 'msg_1' })).toBe('/api/session/ses_1/revert')
    expect(capabilityPath('unrevert', 'ses_1')).toBe('/api/session/ses_1/unrevert')
    expect(capabilityPath('compact', 'ses_1')).toBe('/api/session/ses_1/summarize')
    expect(capabilityPath('fork', 'ses_1', { messageId: 'msg_1' })).toBe('/api/session/ses_1/fork')
  })

  it('revert / fork 缺 messageId 时拒绝构造（不静默拼串）', () => {
    expect(() => capabilityPath('revert', 'ses_1')).toThrow(/messageId/)
    expect(() => capabilityPath('fork', 'ses_1')).toThrow(/messageId/)
  })

  it('RED counterfactual：compact 端点断言可失败（区分力证明）', () => {
    if (!RED) return
    expect(capabilityPath('compact', 'ses_1')).toBe('/api/session/ses_1/compact')
  })
})

describe('normalizeEurekaBridgeBaseUrl (f28 WP3)', () => {
  it('去空白与尾斜杠', () => {
    expect(normalizeEurekaBridgeBaseUrl(' http://127.0.0.1:8770/ ')).toBe('http://127.0.0.1:8770')
    expect(normalizeEurekaBridgeBaseUrl('http://127.0.0.1:8770///')).toBe('http://127.0.0.1:8770')
    expect(normalizeEurekaBridgeBaseUrl(null)).toBe('')
  })
})

describe('callEurekaCapability (f28 WP3)', () => {
  it('成功态：POST 到桥端点并回传 data', async () => {
    const { fetchImpl, calls } = makeFetch(async () => ({ ok: true, status: 200, json: async () => ({ child: 'ses_2' }) }))
    const result = await callEurekaCapability('http://127.0.0.1:8770', 'revert', 'ses_1', { messageId: 'msg_1' }, fetchImpl)

    expect(result).toEqual({ ok: true, status: 200, data: { child: 'ses_2' } })
    expect(calls).toHaveLength(1)
    expect(calls[0].url).toBe('http://127.0.0.1:8770/api/session/ses_1/revert')
    expect(calls[0].init?.method).toBe('POST')
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ messageID: 'msg_1' })
  })

  it('base 尾斜杠归一（不产生双斜杠路径）', async () => {
    const { fetchImpl, calls } = makeFetch(async () => ({ ok: true, status: 200, json: async () => ({}) }))
    await callEurekaCapability('http://127.0.0.1:8770///', 'fork', 'ses_1', { messageId: 'msg_9' }, fetchImpl)
    expect(calls[0].url).toBe('http://127.0.0.1:8770/api/session/ses_1/fork')
  })

  it('HTTP 失败态：不抛，返回 ok=false + status + data', async () => {
    const { fetchImpl } = makeFetch(async () => ({ ok: false, status: 500, json: async () => ({ error: 'boom' }) }))
    const result = await callEurekaCapability('http://127.0.0.1:8770', 'compact', 'ses_1', {}, fetchImpl)
    expect(result).toEqual({ ok: false, status: 500, data: { error: 'boom' } })
  })

  it('网络错：不抛，返回 ok=false / status=0', async () => {
    const fetchImpl = vi.fn(async () => {
      throw new Error('ECONNREFUSED')
    }) as unknown as typeof fetch
    const result = await callEurekaCapability('http://127.0.0.1:8770', 'unrevert', 'ses_1', {}, fetchImpl)
    expect(result).toEqual({ ok: false, status: 0 })
  })

  it('无 base：直接 ok=false 且不发请求', async () => {
    const { fetchImpl, calls } = makeFetch(async () => ({ ok: true, status: 200, json: async () => ({}) }))
    const result = await callEurekaCapability('', 'compact', 'ses_1', {}, fetchImpl)
    expect(result).toEqual({ ok: false, status: 0 })
    expect(calls).toHaveLength(0)
  })

  it('compact 不带伪造 body（只接线，不自造压缩参数）', async () => {
    const { fetchImpl, calls } = makeFetch(async () => ({ ok: true, status: 200, json: async () => ({}) }))
    await callEurekaCapability('http://127.0.0.1:8770', 'compact', 'ses_1', {}, fetchImpl)
    expect(calls[0].init?.body).toBeUndefined()
  })
})

// f28 C5 reload 持久化（2026-11-04）：UI 投影缓存，非第二套能力实现。
const TOPIC = 'topic-c5'
const emptyMessages = (): MessagesState =>
  ({
    ids: [],
    entities: {},
    messageIdsByTopic: {},
    currentTopicId: TOPIC,
    loadingByTopic: {},
    fulfilledByTopic: {},
    displayCount: 10,
    historyStateByTopic: {}
  }) as unknown as MessagesState

const topic = (id: string): Topic => ({
  id,
  assistantId: 'assistant-1',
  name: id,
  createdAt: '2026-11-04T00:00:00.000Z',
  updatedAt: '2026-11-04T00:00:00.000Z',
  messages: []
})

const seedMessage = (topicId: string, messageId: string) => {
  store.dispatch(
    newMessagesActions.addMessage({
      topicId,
      message: { id: messageId, topicId, role: 'assistant', blocks: [], metadata: {} } as never
    })
  )
}

describe('f28 C5 reload 持久化（localStorage UI 投影缓存）', () => {
  beforeEach(() => {
    localStorage.clear()
    store.dispatch(newMessagesActions.clearTopicMessages(TOPIC))
  })

  it('写标记 → 同步写 localStorage → 清空 messages store 后 selector 仍返回 revert', () => {
    seedMessage(TOPIC, 'm1')
    writeTopicStateMarker(TOPIC, 'm1', 'revert')

    expect(store.getState().messages.entities.m1.metadata?.eurekaTopicState).toBe('revert')
    expect(JSON.parse(localStorage.getItem(topicStateStorageKey(TOPIC)) ?? '{}').state).toBe('revert')
    expect(readPersistedTopicState(TOPIC)).toBe('revert')
    // 清空 messages store（进程内投影丢失）后仍可由缓存恢复
    expect(selectTopicSessionState(emptyMessages(), topic(TOPIC))).toBe('revert')
  })

  it('写 fork 标记同样持久化，并在 store 未命中时恢复', () => {
    seedMessage(TOPIC, 'm2')
    writeTopicStateMarker(TOPIC, 'm2', 'fork')
    expect(JSON.parse(localStorage.getItem(topicStateStorageKey(TOPIC)) ?? '{}').state).toBe('fork')
    expect(selectTopicSessionState(emptyMessages(), topic(TOPIC))).toBe('fork')
  })

  it('unrevert（clearTopicStateMarkers）清 store + 清缓存 → selector 回 null', () => {
    seedMessage(TOPIC, 'm3')
    writeTopicStateMarker(TOPIC, 'm3', 'revert')
    clearTopicStateMarkers(TOPIC)

    expect(store.getState().messages.entities.m3.metadata?.eurekaTopicState).toBeUndefined()
    expect(localStorage.getItem(topicStateStorageKey(TOPIC))).toBeNull()
    expect(selectTopicSessionState(emptyMessages(), topic(TOPIC))).toBeNull()
  })

  it('缓存按 topic id 隔离（不串话题）', () => {
    writeTopicStateMarker('topic-a', 'missing-message', 'revert')
    expect(selectTopicSessionState(emptyMessages(), topic('topic-a'))).toBe('revert')
    expect(selectTopicSessionState(emptyMessages(), topic('topic-b'))).toBeNull()
  })

  it('非法缓存值不生效（只认 revert / fork）', () => {
    localStorage.setItem(topicStateStorageKey(TOPIC), 'bogus')
    expect(readPersistedTopicState(TOPIC)).toBeNull()
    expect(selectTopicSessionState(emptyMessages(), topic(TOPIC))).toBeNull()
  })

  it('RED counterfactual：缓存兜底断言可失败（区分力证明）', () => {
    if (!PERSIST_RED) return
    writeTopicStateMarker(TOPIC, 'm-red', 'revert')
    expect(localStorage.getItem(topicStateStorageKey(TOPIC))).toBeNull()
  })
})

// 2026-12-10：fork 成功 → 左侧会话列表刷新链路（事件契约层面）。
// 用户现场：fork HTTP 200 且核已注册 child，但左侧列表不出现新 session。修复 = 派发
// `eureka:fork-session-created` 事件，Sessions 监听后 reload()。
describe('fork 会话创建事件（2026-12-10 左侧列表刷新）', () => {
  it('事件名常量稳定（派发方与监听方共享，防字符串漂移）', () => {
    expect(EUREKA_FORK_SESSION_CREATED_EVENT).toBe('eureka:fork-session-created')
  })

  it('extractForkChildId 兼容嵌套形状 { data: { id, session_id } }', () => {
    expect(extractForkChildId({ data: { id: 'ses_child', session_id: 'ses_child' } })).toBe('ses_child')
    // id 缺失时回退 session_id
    expect(extractForkChildId({ data: { session_id: 'ses_only_sid' } })).toBe('ses_only_sid')
  })

  it('extractForkChildId 兼容扁平形状 { id, session_id }', () => {
    expect(extractForkChildId({ id: 'ses_flat', session_id: 'ses_flat' })).toBe('ses_flat')
    expect(extractForkChildId({ session_id: 'ses_flat_sid' })).toBe('ses_flat_sid')
  })

  it('extractForkChildId 在缺字段/非对象/空串时返回 null（不伪造 id）', () => {
    expect(extractForkChildId(null)).toBeNull()
    expect(extractForkChildId(undefined)).toBeNull()
    expect(extractForkChildId('ses_x')).toBeNull()
    expect(extractForkChildId({ data: {} })).toBeNull()
    expect(extractForkChildId({ id: '' })).toBeNull()
  })

  it('subscribeEurekaForkSessionCreated 收到事件时触发 handler，清理后不再触发', () => {
    const handler = vi.fn()
    const unsubscribe = subscribeEurekaForkSessionCreated(handler)

    window.dispatchEvent(
      new CustomEvent(EUREKA_FORK_SESSION_CREATED_EVENT, { detail: { childId: 'ses_c', sessionId: 'ses_c' } })
    )
    expect(handler).toHaveBeenCalledTimes(1)

    unsubscribe()
    window.dispatchEvent(
      new CustomEvent(EUREKA_FORK_SESSION_CREATED_EVENT, { detail: { childId: 'ses_c', sessionId: 'ses_c' } })
    )
    expect(handler).toHaveBeenCalledTimes(1)
  })
})
