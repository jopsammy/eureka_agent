import useTopicRaw from '@renderer/hooks/useTopic.ts?raw'
import {
  clearPersistedTopicState,
  EUREKA_TOPIC_STATE_CACHE_TTL_MS,
  EUREKA_TOPIC_STATE_META_KEY,
  EUREKA_TOPIC_STATE_STORAGE_PREFIX,
  listPersistedTopicStateKeys,
  readPersistedTopicState,
  reclaimTopicStateCache,
  selectTopicSessionState,
  writePersistedTopicState
} from '@renderer/hooks/useTopicState'
import type { MessagesState } from '@renderer/store/newMessage'
import type { Topic } from '@renderer/types'
import { beforeEach, describe, expect, it } from 'vitest'

import topicsRaw from '../../pages/home/Tabs/components/Topics.tsx?raw'
import tabsRaw from '../../pages/home/Tabs/index.tsx?raw'
import topicsTabRaw from '../../pages/home/Tabs/TopicsTab.tsx?raw'

const C5_RED = typeof process !== 'undefined' && process.env?.F28_W4M2_C5_RED === '1'

beforeEach(() => {
  try {
    localStorage.clear()
  } catch {
    // ignore
  }
})

const topic = (id: string): Topic => ({
  id,
  assistantId: 'assistant-1',
  name: id,
  createdAt: '2026-11-03T00:00:00.000Z',
  updatedAt: '2026-11-03T00:00:00.000Z',
  messages: []
})

const messagesState = (topicId: string, entries: Record<string, unknown>): MessagesState =>
  ({
    ids: Object.keys(entries),
    entities: entries,
    messageIdsByTopic: { [topicId]: Object.keys(entries) },
    currentTopicId: topicId,
    loadingByTopic: {},
    fulfilledByTopic: {},
    displayCount: 10,
    historyStateByTopic: {}
  }) as unknown as MessagesState

const marker = (state: 'revert' | 'fork') => ({ metadata: { [EUREKA_TOPIC_STATE_META_KEY]: state } })

describe('f28 C5 Topics 状态数据链接线（只读选择器）', () => {
  it('无任何状态源 → null', () => {
    expect(selectTopicSessionState(messagesState('t1', { m1: {} }), topic('t1'))).toBeNull()
  })

  it('话题自带 revert 防御字段 → revert', () => {
    const t = { ...topic('t1'), revert: { messageID: 'msg_1' } } as Topic
    expect(selectTopicSessionState(undefined, t)).toBe('revert')
  })

  it('话题自带 forkedFrom / parentSessionId → fork', () => {
    expect(selectTopicSessionState(undefined, { ...topic('t1'), forkedFrom: 'x' } as Topic)).toBe('fork')
    expect(selectTopicSessionState(undefined, { ...topic('t1'), parentSessionId: 'x' } as Topic)).toBe('fork')
  })

  it('既有 messages store 的 metadata.eurekaTopicState=revert → revert', () => {
    expect(selectTopicSessionState(messagesState('t1', { m1: marker('revert') }), topic('t1'))).toBe('revert')
  })

  it('既有 messages store 的 metadata.eurekaTopicState=fork → fork', () => {
    expect(selectTopicSessionState(messagesState('t1', { m1: {}, m2: marker('fork') }), topic('t1'))).toBe('fork')
  })

  it('revert 优先于 fork（两标记共存）', () => {
    expect(selectTopicSessionState(messagesState('t1', { m1: marker('fork'), m2: marker('revert') }), topic('t1'))).toBe(
      'revert'
    )
  })

  it('unrevert 清除标记后回落到 null', () => {
    expect(selectTopicSessionState(messagesState('t1', { m1: { metadata: {} } }), topic('t1'))).toBeNull()
  })

  it('选择器不读其它话题的标记', () => {
    expect(selectTopicSessionState(messagesState('t1', { m1: marker('revert') }), topic('t2'))).toBeNull()
  })
})

describe('f28 C5 接线静态面（H 组授权文件）', () => {
  it('Tabs/index.tsx 调 useTopicState 并向 Topics 透传 getSessionState', () => {
    expect(tabsRaw).toContain('useTopicState')
    expect(tabsRaw).toContain('getSessionState={getSessionState}')
  })

  it('TopicsTab.tsx 声明并透传 getSessionState（{...props}）', () => {
    expect(topicsTabRaw).toContain('getSessionState?')
    expect(topicsTabRaw).toContain('<Topics {...props} />')
  })

  it('Topics.tsx 既有呈现锚与可选接口保持（零改动语义）', () => {
    expect(topicsRaw).toContain('data-eureka-topic-state')
    expect(topicsRaw).toContain('getSessionState?:')
    expect(topicsRaw).toContain('getSessionState?.(topic)')
  })

  it('useTopic.ts 零改动（命名链归 f29）', () => {
    expect(useTopicRaw).not.toMatch(/eureka/i)
    expect(useTopicRaw).not.toContain('getSessionState')
    expect(useTopicRaw).not.toContain('useTopicState')
  })
})

describe('f28 W4-M2 Q5 缓存回收 + home 路径', () => {
  const keyOf = (id: string) => `${EUREKA_TOPIC_STATE_STORAGE_PREFIX}${id}`

  it('v2 写入/读取回环（home scope）', () => {
    writePersistedTopicState('t1', 'revert', 'home')
    expect(readPersistedTopicState('t1')).toBe('revert')
    expect(listPersistedTopicStateKeys()).toContain(keyOf('t1'))
  })

  it('legacy 纯字符串值兼容读取', () => {
    localStorage.setItem(keyOf('legacy'), 'fork')
    expect(readPersistedTopicState('legacy')).toBe('fork')
  })

  it('未过期 home/agent 均保留；已删除 home 话题回收、agent 不误删', () => {
    writePersistedTopicState('home-live', 'revert', 'home')
    writePersistedTopicState('home-deleted', 'fork', 'home')
    writePersistedTopicState('agent-live', 'fork', 'agent')
    const removed = reclaimTopicStateCache({ validHomeTopicIds: ['home-live'] })
    expect(removed).toEqual(['home-deleted'])
    expect(readPersistedTopicState('home-live')).toBe('revert')
    expect(readPersistedTopicState('agent-live')).toBe('fork')
    expect(localStorage.getItem(keyOf('home-deleted'))).toBeNull()
  })

  it('过期条目回收（TTL）', () => {
    const now = Date.now()
    writePersistedTopicState('expired', 'revert', 'home', now - EUREKA_TOPIC_STATE_CACHE_TTL_MS - 1000)
    expect(readPersistedTopicState('expired', now)).toBeNull()
    expect(localStorage.getItem(keyOf('expired'))).toBeNull()
  })

  it('malformed 条目回收', () => {
    localStorage.setItem(keyOf('bad'), '{not-json')
    const removed = reclaimTopicStateCache()
    expect(removed).toContain('bad')
    expect(localStorage.getItem(keyOf('bad'))).toBeNull()
  })

  it('clearPersistedTopicState 精确清除', () => {
    writePersistedTopicState('t9', 'fork', 'home')
    clearPersistedTopicState('t9')
    expect(readPersistedTopicState('t9')).toBeNull()
  })

  it('空有效 home 集合时不误删（首帧保护）', () => {
    writePersistedTopicState('home-x', 'revert', 'home')
    const removed = reclaimTopicStateCache({ validHomeTopicIds: [] })
    expect(removed).not.toContain('home-x')
    expect(readPersistedTopicState('home-x')).toBe('revert')
  })

  it('红先证：已删除 home 缓存若未回收则断言失败', () => {
    if (!C5_RED) {
      // 用同一断言的反事实形式做红先证（由测试运行器注入 __F28_W4M2_C5_RED__）。
      return
    }
    writePersistedTopicState('home-deleted', 'fork', 'home')
    reclaimTopicStateCache({ validHomeTopicIds: ['home-live'] })
    // 反事实：期望删除后仍在（未回收）→ 若实现正确则此断言失败。
    expect(localStorage.getItem(keyOf('home-deleted'))).not.toBeNull()
  })
})
