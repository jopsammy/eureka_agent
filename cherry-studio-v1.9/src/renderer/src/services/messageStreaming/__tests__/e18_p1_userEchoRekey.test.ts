// E18-A1【T9-I.2】P1/R1：user 域 rekey-on-echo → 对账桥无双实体（通道A 红先证用例）
//
// 变更档：.trae/documents/20260929_模块0_E18投影层同物归并.md（第三章 A1）。
// 取证卷：evidence/T9I/i1_recon.md §三 S3/S4（P1 决定性位点）+ §四 R1 + §五 红归因锚。
//
// 手法库：#5（schema mock 钉消费方——历史信封按 GetHistoryEnvelope 契约构造、
//   user 回声帧按 raw message.updated 观测契约构造；store / setupChannelStream 管线 /
//   reducer / 对账桥全真身，mock 面与 upcLiveProjection.test.ts 同例）。
// 观测面：①fetchMessages 输出消息集（消费方契约面）②kernel_message_map mock 行集
//   （对账桥写侧）③真 Redux store messageIdsByTopic / entities（rekey 保位替换）。
// 基线：期望终态 = E18 判据③（user 域键空间收敛：实时 uuid 与核 record.id 归一）；
//   收敛后形态参照 = i1_recon §三.2 静止态采样（活跃会话 user 全 msg_*、0 uuid）。
// 窗口常量：管线排空 vi.waitFor 5000ms（loader 翻转锚点，与 upcLiveProjection A-3
//   同值——同步 dispatch 链 + 微任务排空上限，非缺陷观测窗）；A1 主断言无时间窗。
//
// 红先证（I8）：旧码（R1 未落地）user 回声帧不触发 rekey → map 零 user 行 →
//   fetchMessages keptLocal 保留 uuid 行 → user 域消息集 [msg_*, uuid] 双实体 FAIL
//   （指向 AgentMessageDataSource.ts:363 keptLocal.push；根因 BlockManager.ts:187
//   「user 显式不触发」→ map 结构性零 user 行）。

import { configureStore } from '@reduxjs/toolkit'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import messageBlocksReducer from '@renderer/store/messageBlock'
import newMessagesReducer from '@renderer/store/newMessage'

// ---- mock 面（与 upcLiveProjection.test.ts 同例：导出面完整，真身保留 = 管线全链） ----

const hoisted = vi.hoisted(() => {
  const mapRows = new Map<string, any>()
  return { mapRows }
})

vi.mock('@renderer/databases', () => ({
  default: {
    message_blocks: {
      where: vi.fn(() => ({ anyOf: vi.fn(() => ({ toArray: vi.fn(async () => []) })) })),
      toArray: vi.fn(async () => []),
      put: vi.fn(async () => {})
    },
    kernel_message_map: {
      put: vi.fn(async (row: any) => {
        hoisted.mapRows.set(row.cherryMessageId, row)
      }),
      get: vi.fn(async (id: string) => hoisted.mapRows.get(id))
    }
  }
}))

vi.mock('@renderer/api/agent', () => ({ AgentApiClient: class {} }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
vi.mock('@renderer/hooks/useTopic', () => ({ autoRenameTopic: vi.fn() }))
vi.mock('@renderer/i18n', () => ({ default: { t: (k: string) => k } }))
vi.mock('@renderer/services/ApiService', () => ({
  fetchMessagesSummary: vi.fn(),
  transformMessagesAndFetch: vi.fn()
}))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: vi.fn(async () => {}),
    updateMessage: vi.fn(async () => {}),
    updateMessageAndBlocks: vi.fn(async () => {}),
    updateBlocks: vi.fn(async () => {}),
    updateSingleBlock: vi.fn(async () => {}),
    fetchMessages: vi.fn(async () => ({ messages: [], blocks: [] }))
  }
}))
vi.mock('@renderer/services/db/DbService', () => ({
  DbService: { getInstance: vi.fn(() => ({})) }
}))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn() }))
vi.mock('@renderer/store', () => ({
  default: {
    getState: vi.fn(() => testStore?.getState() ?? {}),
    dispatch: vi.fn((a: any) => testStore?.dispatch(a))
  }
}))
vi.mock('@renderer/store/assistants', () => ({ updateTopicUpdatedAt: vi.fn(() => ({ type: 'mock' })) }))
vi.mock('@renderer/utils/abortController', () => ({
  addAbortController: vi.fn(),
  removeAbortController: vi.fn()
}))
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: vi.fn(() => ({ add: vi.fn((fn: any) => fn()) })),
  waitForTopicQueue: vi.fn(async () => {})
}))
vi.mock('@shared/utils', () => ({ defaultAppHeaders: {} }))
vi.mock('swr', () => ({ mutate: vi.fn() }))

import { AgentMessageDataSource } from '@renderer/services/db/AgentMessageDataSource'
import { addChannelUserMessage, setupChannelStream } from '@renderer/store/thunk/messageThunk'

const TOPIC = 'agent-session:ses_e18a1fixtures'
const AGENT_ID = 'agent-eureka'
const KERNEL_USER_RECORD_ID = 'msg_e18a1userrecord01'

let testStore: ReturnType<typeof makeStore> | undefined

function makeStore() {
  return configureStore({
    reducer: {
      messages: newMessagesReducer,
      messageBlocks: messageBlocksReducer,
      toolPermissions: (s: any = { resolvedInputs: {} }) => s
    } as any
  })
}

/** 历史信封（schema mock：GetHistoryEnvelope 契约，user 行 id = 核 record.id）。 */
const historyEnvelope = (userRecordId: string) => ({
  status: 'ok',
  messages: [
    {
      message: {
        id: userRecordId,
        role: 'user',
        assistantId: AGENT_ID,
        topicId: TOPIC,
        createdAt: '2026-09-29T03:00:00.000Z',
        status: 'success',
        blocks: []
      },
      blocks: []
    }
  ]
})

beforeEach(() => {
  hoisted.mapRows.clear()
  testStore = undefined
  const invokeMock = window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>
  invokeMock.mockReset()
})

describe('E18-A1 P1/R1：user 回声 rekey-on-echo → fetchMessages 对账无双实体', () => {
  it('user 回声帧后历史回放：user 域单实体（核 record.id），无 uuid 残留（E18 判据③）', async () => {
    testStore = makeStore()
    const dispatch = testStore.dispatch.bind(testStore)
    const getState = testStore.getState.bind(testStore)

    // 预置本地 uuid user 行（live 发送路径：addChannelUserMessage → uuid 构造，S2 位点）
    addChannelUserMessage(dispatch, TOPIC, AGENT_ID, 'hi e18-a1')
    const localUserIds = testStore
      .getState()
      .messages.messageIdsByTopic[TOPIC].filter((id) => testStore!.getState().messages.entities[id]?.role === 'user')
    expect(localUserIds).toHaveLength(1)
    const localUserUuid = localUserIds[0]
    expect(localUserUuid).toMatch(/^test-uuid-\d+$/) // 结构性前提：本地 uuid 形态在场

    // 推流：核 user record 回声帧（raw message.updated 契约）
    const ctrl = setupChannelStream(dispatch, getState, TOPIC, AGENT_ID)
    ctrl.pushChunk({
      type: 'raw',
      rawValue: { type: 'message.updated', recordId: KERNEL_USER_RECORD_ID, role: 'user' }
    })
    ctrl.complete()
    await vi.waitFor(
      () => {
        expect(testStore!.getState().messages.loadingByTopic[TOPIC]).toBe(false)
      },
      { timeout: 5000 }
    )

    // 历史回放（核真值：user 行 id = record.id）
    const invokeMock = window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>
    invokeMock.mockResolvedValue(historyEnvelope(KERNEL_USER_RECORD_ID))

    const ds = new AgentMessageDataSource()
    const result = await ds.fetchMessages(TOPIC)

    // 主断言（消费方契约面）：user 域消息集 == [核 record.id]——无双实体
    const userIds = result.messages.filter((m) => m.role === 'user').map((m) => m.id)
    expect(userIds).toEqual([KERNEL_USER_RECORD_ID])
    // 对账桥写侧：map 覆盖 user 域（cherry=uuid / kernel=recordId / round=recordId 恒等式）
    expect(hoisted.mapRows.get(localUserUuid)).toMatchObject({
      cherryMessageId: localUserUuid,
      kernelMessageId: KERNEL_USER_RECORD_ID,
      roundMessageId: KERNEL_USER_RECORD_ID,
      topicId: TOPIC
    })
    // store 面：user 行保位 rekey（uuid 元素被替换为核 id）
    expect(testStore.getState().messages.messageIdsByTopic[TOPIC]).toContain(KERNEL_USER_RECORD_ID)
    expect(testStore.getState().messages.messageIdsByTopic[TOPIC]).not.toContain(localUserUuid)
  })

  it('R1 块归属改写：user rekey 后其块 messageId 跟随新键（无悬挂块引用）', async () => {
    testStore = makeStore()
    const dispatch = testStore.dispatch.bind(testStore)
    const getState = testStore.getState.bind(testStore)
    addChannelUserMessage(dispatch, TOPIC, AGENT_ID, 'block ownership probe')

    const ctrl = setupChannelStream(dispatch, getState, TOPIC, AGENT_ID)
    ctrl.pushChunk({
      type: 'raw',
      rawValue: { type: 'message.updated', recordId: KERNEL_USER_RECORD_ID, role: 'user' }
    })
    ctrl.complete()
    await vi.waitFor(
      () => {
        expect(testStore!.getState().messages.loadingByTopic[TOPIC]).toBe(false)
      },
      { timeout: 5000 }
    )

    const userMsg = testStore.getState().messages.entities[KERNEL_USER_RECORD_ID]
    expect(userMsg).toBeDefined()
    for (const blockId of userMsg?.blocks ?? []) {
      expect(testStore.getState().messageBlocks.entities[blockId]?.messageId).toBe(KERNEL_USER_RECORD_ID)
    }
  })

  it('R1 防误绑 fail-open：recordId 非 ^msg 前缀 → 不 rekey（user 行保持 uuid，恒等现状）', async () => {
    testStore = makeStore()
    const dispatch = testStore.dispatch.bind(testStore)
    const getState = testStore.getState.bind(testStore)
    addChannelUserMessage(dispatch, TOPIC, AGENT_ID, 'prefix guard probe')

    const ctrl = setupChannelStream(dispatch, getState, TOPIC, AGENT_ID)
    ctrl.pushChunk({
      type: 'raw',
      rawValue: { type: 'message.updated', recordId: 'bad-prefix-not-msg', role: 'user' }
    })
    ctrl.complete()
    await vi.waitFor(
      () => {
        expect(testStore!.getState().messages.loadingByTopic[TOPIC]).toBe(false)
      },
      { timeout: 5000 }
    )

    const ids = testStore.getState().messages.messageIdsByTopic[TOPIC]
    const userIds = ids.filter((id) => testStore!.getState().messages.entities[id]?.role === 'user')
    expect(userIds).toHaveLength(1)
    expect(userIds[0]).toMatch(/^test-uuid-\d+$/) // 前缀拒绝 → 保持本地 uuid（fail-open）
    expect(hoisted.mapRows.size).toBe(0) // 契约拒绝时对账桥不得写入
  })

  it('R1 单次绑定：后续 user 回声帧（不同 recordId）不再改绑（防历史帧误绑）', async () => {
    testStore = makeStore()
    const dispatch = testStore.dispatch.bind(testStore)
    const getState = testStore.getState.bind(testStore)
    addChannelUserMessage(dispatch, TOPIC, AGENT_ID, 'single bind probe')

    const ctrl = setupChannelStream(dispatch, getState, TOPIC, AGENT_ID)
    ctrl.pushChunk({
      type: 'raw',
      rawValue: { type: 'message.updated', recordId: KERNEL_USER_RECORD_ID, role: 'user' }
    })
    ctrl.pushChunk({
      type: 'raw',
      rawValue: { type: 'message.updated', recordId: 'msg_e18a1laterframe', role: 'user' }
    })
    ctrl.complete()
    await vi.waitFor(
      () => {
        expect(testStore!.getState().messages.loadingByTopic[TOPIC]).toBe(false)
      },
      { timeout: 5000 }
    )

    // 单次绑定：首帧 recordId 生效，后帧不覆盖
    expect(testStore.getState().messages.entities[KERNEL_USER_RECORD_ID]).toBeDefined()
    expect(testStore.getState().messages.entities['msg_e18a1laterframe']).toBeUndefined()
  })
})
