// E18-A2【T9-I.2】P3/R2：回调闭包消息 id 活引用化——rekey 后 onComplete 命中实体
//（通道A 红先证用例）
//
// 变更档：.trae/documents/20260929_模块0_E18投影层同物归并.md（第三章 A2）。
// 取证卷：evidence/T9I/i1_recon.md §三 S5/S6（P3 不对称铁证）+ §四 R2。
//
// 手法库：#5（消费方契约钉定——直接钉 createCallbacks 返回的 onComplete 消费方
//   契约：rekey 后终态 status 必须收敛到 round_* 实体；BlockManager / baseCallbacks /
//   reducer / 别名解析全真身）。
// 观测面：①真 Redux store 终态（messages.entities[round_*].status——判据②主面）
//   ②EventEmitter MESSAGE_COMPLETE emit 记录（log_line 锚：emit id 分叉形态）
//   ③kernel_message_map mock 行集（rekey 已发生的结构性前提锚）。
// 基线：期望终态 = E18 判据②（rekey 后 onComplete 命中实体、status 收敛、呼吸点必消）。
// 窗口常量：无时间窗（同步 dispatch 链 + await onComplete 收口；map put 为微任务级
//   resolve，vi.waitFor 500ms 仅作 map 前提锚排空上界——put mock 实测即时 settle）。
//
// 红先证（I8）：旧码（R2 未落地）callbacks/index.ts:25 解构即字符串拷贝 → rekey 后
//   onComplete 持旧 uuid 查 entities 必 miss（baseCallbacks.ts:300）→ updateMessage
//   no-op → round_* 实体 status 残留 PENDING → 断言 FAIL（P3 静默不收敛实证）。

import { configureStore } from '@reduxjs/toolkit'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import messageBlocksReducer from '@renderer/store/messageBlock'
import newMessagesReducer from '@renderer/store/newMessage'

// ---- mock 面（upcLiveProjection.test.ts 同例 + EventService emit 探针） ----

const hoisted = vi.hoisted(() => {
  const mapRows = new Map<string, any>()
  const messageCompleteEmits: Array<Record<string, any>> = []
  return { mapRows, messageCompleteEmits }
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
// log_line 探针：MESSAGE_COMPLETE emit 记录（旧码 emit id=旧 uuid = 分叉形态锚）
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { MESSAGE_COMPLETE: 'message:complete' },
  EventEmitter: {
    emit: vi.fn((name: string, payload: Record<string, any>) => {
      if (name === 'message:complete') hoisted.messageCompleteEmits.push({ name, ...payload })
    })
  }
}))

import { BlockManager } from '@renderer/services/messageStreaming/BlockManager'
import { createCallbacks } from '@renderer/services/messageStreaming/callbacks'
import { newMessagesActions } from '@renderer/store/newMessage'
import { AssistantMessageStatus, MessageBlockType } from '@renderer/types/newMessage'
import { createAssistantMessage } from '@renderer/utils/messageUtils/create'

const TOPIC = 'agent-session:ses_e18a2fixtures'
const AGENT_ID = 'agent-eureka'
const RECORD_ID = 'msg_e18a2assistant'
const ROUND_ID = `round_${RECORD_ID}`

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

beforeEach(() => {
  hoisted.mapRows.clear()
  hoisted.messageCompleteEmits.length = 0
  testStore = undefined
})

describe('E18-A2 P3/R2：rekey 后 onComplete 经别名解析命中实体（判据②）', () => {
  it('rekey 发生后 onComplete：entities[round_*] status 收敛 SUCCESS 且 emit id 随迁', async () => {
    testStore = makeStore()
    const dispatch = testStore.dispatch.bind(testStore)
    const getState = testStore.getState.bind(testStore)

    const assistantMessage = createAssistantMessage(AGENT_ID, TOPIC)
    const liveId = assistantMessage.id
    dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: assistantMessage }))

    const blockManager = new BlockManager({
      dispatch,
      getState,
      saveUpdatedBlockToDB: vi.fn(async () => {}),
      saveUpdatesToDB: vi.fn(async () => {}),
      assistantMsgId: liveId,
      topicId: TOPIC,
      throttledBlockUpdate: vi.fn(),
      cancelThrottledBlockUpdate: vi.fn()
    })

    const callbacks = createCallbacks({
      blockManager,
      dispatch,
      getState,
      topicId: TOPIC,
      assistantMsgId: liveId,
      saveUpdatesToDB: vi.fn(async () => {}),
      assistant: { id: AGENT_ID, name: '', prompt: '', topics: [], type: 'code-agent' }
    })

    // 流首：建 UNKNOWN placeholder（真回调链）
    await callbacks.onLLMResponseCreated()
    const placeholderId = blockManager.initialPlaceholderBlockId
    expect(placeholderId).toBeTruthy() // 结构性前提：placeholder 在场

    // 核回声：raw message.updated(assistant) → pending rekey
    expect(
      blockManager.observeChunk({
        type: 'raw',
        rawValue: { type: 'message.updated', recordId: RECORD_ID, role: 'assistant' }
      })
    ).toBe('pass')

    // 首块处理入口 → executePendingRekey 同步执行（uuid → round_*）
    blockManager.smartBlockUpdate(placeholderId!, { content: 'e18-a2' }, MessageBlockType.MAIN_TEXT)

    // 结构性前提锚：rekey 已发生（实体键已替换 + map 已落）
    expect(getState().messages.entities[liveId]).toBeUndefined()
    expect(getState().messages.entities[ROUND_ID]).toBeDefined()
    await vi.waitFor(
      () => {
        expect(hoisted.mapRows.get(liveId)?.roundMessageId).toBe(ROUND_ID)
      },
      { timeout: 500 }
    )

    // 被测契约：onComplete（闭包捕获的 liveId 已失效——须经别名解析）
    await callbacks.onComplete(AssistantMessageStatus.SUCCESS)

    // 主断言（判据②）：status 收敛到 round_* 实体（旧码：onComplete 持 liveId
    // 直查 entities miss → updateMessage no-op → status 残留 pending → FAIL）
    expect(getState().messages.entities[ROUND_ID]?.status).toBe(AssistantMessageStatus.SUCCESS)

    // log_line 锚：MESSAGE_COMPLETE emit id 随 rekey 迁移（旧码 emit 旧 uuid = 分叉）
    expect(hoisted.messageCompleteEmits).toHaveLength(1)
    expect(hoisted.messageCompleteEmits[0].id).toBe(ROUND_ID)
  })
})
