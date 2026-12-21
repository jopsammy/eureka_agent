// A-1【T9-B.2 止血】loadAgentSessionMessagesThunk 三值分流 + reducer 物理禁 REPLACE 测试
// （test_design §一 A-1 观测面①：渲染 store 状态快照对——messageIdsByTopic / entities
//   注入前后逐字节比对；三选一不变量归口 (b) 失败关闭）。
//
// 变更档：.trae/documents/20260927_模块0_E3会话召回止血三值.md。
//
// 手法库：#5（schema 生成 mock——dbService.fetchMessages 的 reject/resolve 载荷按
//   三值契约生成；消息按 Message 类型必填字段 schema 最小生成）+ #7（变因对照：
//   修前跑同套件录红侧，修后同套件转绿）。
// 窗口常量：无时间窗——thunk→reducer 为同步链，mock 为即时 resolve/reject，
//   断言在单 thunk 派发周期内完成。注释依据：「本案例无窗口常量，依据 = 同步
//   reducer 链 + 即时 mock」（test_design A-1 窗口常量行原文口径）。
// mock 面：messageThunk 重依赖链全部钉替身（ActionUtils.test.ts 先例 + AGENTS.md
//   §4.8 导出面完整）；真身保留 = newMessage slice（reducer + actions）、
//   AgentMessageDataSource 的 HistoryUnavailableError、agentSession 工具函数。
//
// 红形态注明（GN-004 O-4）：修前 historyStateByTopic / markHistoryUnavailable /
//   HistoryUnavailableError 均不存在——涉及它们的断言红 = 「断言目标缺席」
//   （A-2 合法先例同族）；T3/T4/T5 为**行为红**：修前 catch 路径
//   messagesReceived([]) REPLACE 清空本地（E3 病灶复现，断点 B-6/B-7）。

import { configureStore } from '@reduxjs/toolkit'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  fetchMessages: vi.fn()
}))

vi.mock('@renderer/aiCore/chunk/AiSdkToChunkAdapter', () => ({ AiSdkToChunkAdapter: class {} }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: class {} }))
vi.mock('@renderer/databases', () => ({ default: {} }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
vi.mock('@renderer/services/ApiService', () => ({
  fetchMessagesSummary: vi.fn(),
  transformMessagesAndFetch: vi.fn()
}))
vi.mock('@renderer/services/db', () => ({ dbService: { fetchMessages: hoisted.fetchMessages } }))
vi.mock('@renderer/services/db/DbService', () => ({
  DbService: { getInstance: vi.fn(() => ({})) }
}))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/messageStreaming/BlockManager', () => ({ BlockManager: class {} }))
vi.mock('@renderer/services/messageStreaming/callbacks', () => ({ createCallbacks: vi.fn(() => ({})) }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn() }))
vi.mock('@renderer/services/StreamProcessingService', () => ({ createStreamProcessor: vi.fn(() => ({})) }))
vi.mock('@renderer/store', () => ({ default: { dispatch: vi.fn(), getState: vi.fn(() => ({})) } }))
vi.mock('@renderer/store/assistants', () => ({ updateTopicUpdatedAt: vi.fn(() => ({ type: 'mock' })) }))
vi.mock('@renderer/utils', () => ({ uuid: vi.fn(() => 'mock-uuid') }))
vi.mock('@renderer/utils/abortController', () => ({
  addAbortController: vi.fn(),
  removeAbortController: vi.fn()
}))
vi.mock('@renderer/utils/messageUtils/create', () => ({
  createAssistantMessage: vi.fn(),
  createTranslationBlock: vi.fn(),
  resetAssistantMessage: vi.fn()
}))
vi.mock('@renderer/utils/messageUtils/find', () => ({ getMainTextContent: vi.fn(() => '') }))
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: vi.fn(() => ({ add: vi.fn() })),
  waitForTopicQueue: vi.fn(async () => {})
}))
vi.mock('@shared/utils', () => ({ defaultAppHeaders: {} }))
vi.mock('i18next', () => ({ t: vi.fn((k: string) => k) }))
vi.mock('swr', () => ({ mutate: vi.fn() }))
vi.mock('../../messageBlock', () => ({
  removeManyBlocks: vi.fn(),
  updateOneBlock: vi.fn(),
  upsertManyBlocks: vi.fn((blocks: unknown) => ({ type: 'messageBlock/upsertManyBlocks', payload: blocks })),
  upsertOneBlock: vi.fn()
}))

import newMessagesReducer, { newMessagesActions } from '../../newMessage'
import { loadAgentSessionMessagesThunk } from '../messageThunk'

const SESSION_ID = 'ses_t9b2_a1'
const TOPIC = `agent-session:${SESSION_ID}`

/** schema 最小 Message（必填字段见 @renderer/types/newMessage Message 定义） */
const schemaMinimalMessage = (id: string): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: '2026-09-27T02:05:23.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: []
  }) as Message

// TestStore 由 makeStore 推断返回类型派生——显式标注 `: TestStore` 会构成
// TS2456/TS2577 循环自引用（G.4 OB-22 清零修复，类型注解面零运行时影响）
type TestStore = ReturnType<typeof makeStore>

function makeStore(seed = true) {
  const store = configureStore({ reducer: { messages: newMessagesReducer } })
  if (seed) {
    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [schemaMinimalMessage('m1'), schemaMinimalMessage('m2')] })
    )
  }
  return store
}

/** 观测面①：messageIdsByTopic[TOPIC] 与 entities 的逐字节快照 */
const byteSnapshot = (store: TestStore): string => {
  const s = store.getState().messages
  return JSON.stringify({ ids: s.messageIdsByTopic[TOPIC], entities: s.entities })
}

const historyMark = (store: TestStore) =>
  (store.getState().messages as unknown as { historyStateByTopic?: Record<string, unknown> }).historyStateByTopic?.[TOPIC]

describe('A-1 loadAgentSessionMessagesThunk 三值分流 + 物理禁 REPLACE', () => {
  beforeEach(() => {
    hoisted.fetchMessages.mockReset()
  })

  it('T1【R1/A-1a】mapping-missing unavailable → 本地逐字节不变 + 显式标记 reason=mapping-missing', async () => {
    const mod = (await import('@renderer/services/db/AgentMessageDataSource')) as Record<string, unknown>
    // 修前红形态：HistoryUnavailableError 导出缺席（O-4：断言目标缺席，非断言失败）
    expect(typeof mod.HistoryUnavailableError, 'HistoryUnavailableError 导出缺席').toBe('function')
    const Err = mod.HistoryUnavailableError as new (reason: string) => Error

    const store = makeStore()
    const before = byteSnapshot(store)
    hoisted.fetchMessages.mockRejectedValue(new Err('mapping-missing'))

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch)

    expect(byteSnapshot(store), 'unavailable 注入后 messageIdsByTopic/entities 必须逐字节不变（物理禁 REPLACE）').toBe(before)
    expect(historyMark(store)).toMatchObject({ status: 'unavailable', reason: 'mapping-missing' })
  })

  it('T2【R2/A-1b】fetch-error unavailable → 本地逐字节不变 + 显式标记 reason=fetch-error', async () => {
    const mod = (await import('@renderer/services/db/AgentMessageDataSource')) as Record<string, unknown>
    expect(typeof mod.HistoryUnavailableError, 'HistoryUnavailableError 导出缺席').toBe('function')
    const Err = mod.HistoryUnavailableError as new (reason: string) => Error

    const store = makeStore()
    const before = byteSnapshot(store)
    hoisted.fetchMessages.mockRejectedValue(new Err('fetch-error'))

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch)

    expect(byteSnapshot(store)).toBe(before)
    expect(historyMark(store)).toMatchObject({ status: 'unavailable', reason: 'fetch-error' })
  })

  it('T3【R2b 行为红：E3 病灶复现】未知异常 → 本地逐字节不变 + 标记 reason=ipc-error', async () => {
    const store = makeStore()
    const before = byteSnapshot(store)
    hoisted.fetchMessages.mockRejectedValue(new Error('ipc boom'))

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch)

    // 修前红：catch 路径 dispatch messagesReceived([]) → messageIdsByTopic 被 REPLACE 清空
    expect(byteSnapshot(store), 'E3 病灶：修前此处被 messagesReceived([]) 清空').toBe(before)
    expect(historyMark(store)).toMatchObject({ status: 'unavailable', reason: 'ipc-error' })
  })

  it('T4【R3/A-1c】confirmed-empty → 允许 REPLACE 清空（可收敛）+ 三态可分', async () => {
    // 三态可分：同一预置本地，unavailable 路径（保留）与 confirmed-empty 路径（清空）必须不同
    const storeU = makeStore()
    hoisted.fetchMessages.mockRejectedValueOnce(new Error('kernel down'))
    await loadAgentSessionMessagesThunk(SESSION_ID)(storeU.dispatch)

    const storeE = makeStore()
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [], blocks: [] })
    await loadAgentSessionMessagesThunk(SESSION_ID)(storeE.dispatch)

    const idsU = storeU.getState().messages.messageIdsByTopic[TOPIC]
    const idsE = storeE.getState().messages.messageIdsByTopic[TOPIC]
    // confirmed-empty：REPLACE 结果为空（真删除会话可收敛，此形态必须保持可清空）
    expect(idsE, 'confirmed-empty 必须允许 REPLACE 为空').toEqual([])
    // 三态可分断言：修前两路径同为清空（不可区分）→ 红；修后保留 ≠ 清空 → 绿
    expect(idsU, 'unavailable 路径必须与 confirmed-empty 可分（修前两者同为清空=不可分）').not.toEqual(idsE)
    expect(idsU).toEqual(['m1', 'm2'])
    // confirmed-empty 不得留下 unavailable 标记
    expect((historyMark(storeE) as { status?: string } | undefined)?.status).not.toBe('unavailable')

    // ok 非空 → 正常 REPLACE
    const storeOk = makeStore()
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [schemaMinimalMessage('m3')], blocks: [] })
    await loadAgentSessionMessagesThunk(SESSION_ID)(storeOk.dispatch)
    expect(storeOk.getState().messages.messageIdsByTopic[TOPIC]).toEqual(['m3'])
  })

  it('T5【reducer 守卫】source=history-unavailable 的非权威 payload 物理拒绝 REPLACE', () => {
    const store = makeStore()
    const before = byteSnapshot(store)

    store.dispatch(
      newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [], source: 'history-unavailable' } as never)
    )

    expect(byteSnapshot(store), 'reducer 守卫：非权威 payload 必须物理拒绝 REPLACE').toBe(before)
  })

  it('T6【标记生命周期】markHistoryUnavailable 只置标记不动数据；权威源 REPLACE 清除标记', () => {
    // 修前红形态：markHistoryUnavailable 缺席（O-4：断言目标缺席）
    expect(
      typeof (newMessagesActions as Record<string, unknown>).markHistoryUnavailable,
      'markHistoryUnavailable action 缺席'
    ).toBe('function')

    const store = makeStore()
    const before = byteSnapshot(store)
    store.dispatch(
      (newMessagesActions as unknown as Record<string, (p: unknown) => { type: string; payload: unknown }>).markHistoryUnavailable({
        topicId: TOPIC,
        reason: 'kernel-unreachable'
      })
    )
    expect(byteSnapshot(store), 'markHistoryUnavailable 不得触碰 messages/messageIdsByTopic').toBe(before)
    expect(historyMark(store)).toMatchObject({ status: 'unavailable', reason: 'kernel-unreachable' })

    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [schemaMinimalMessage('m9')],
        source: 'history-snapshot'
      } as never)
    )
    expect(store.getState().messages.messageIdsByTopic[TOPIC]).toEqual(['m9'])
    expect(historyMark(store), '权威源 REPLACE 后 unavailable 标记必须清除').toBeUndefined()
  })

  it('T7【f14 SB5 / E40 幂等重拉】同签名核快照 → 跳过 REPLACE（messageIdsByTopic 引用不变）；异签名仍 REPLACE', async () => {
    // 判据：spec §五 IV1（同一性）+ plans/01 §10.2 E40（治「重挂载致 REPLACE 全量重拉 → id/序抖动」）。
    // 红先证（I8）：修前 thunk 无条件 REPLACE → messageIdsByTopic 引用必变（消融回红见 evidence/SB5）。
    const store = makeStore() // seeds m1/m2
    const idsRefBefore = store.getState().messages.messageIdsByTopic[TOPIC]

    // 同签名（id 有序集合 + 块序逐位一致）⇒ 跳过 REPLACE，引用不变
    hoisted.fetchMessages.mockResolvedValueOnce({
      messages: [schemaMinimalMessage('m1'), schemaMinimalMessage('m2')],
      blocks: []
    })
    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
    expect(store.getState().messages.messageIdsByTopic[TOPIC], '同签名必须跳过 REPLACE（引用不变）').toBe(
      idsRefBefore
    )

    // 防过修：异签名仍必须 REPLACE（新增 m3）
    hoisted.fetchMessages.mockResolvedValueOnce({
      messages: [schemaMinimalMessage('m1'), schemaMinimalMessage('m2'), schemaMinimalMessage('m3')],
      blocks: []
    })
    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
    expect(store.getState().messages.messageIdsByTopic[TOPIC]).toEqual(['m1', 'm2', 'm3'])
  })
})
