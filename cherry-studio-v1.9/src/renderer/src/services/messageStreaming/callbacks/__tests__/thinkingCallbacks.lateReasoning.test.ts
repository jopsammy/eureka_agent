/**
 * thinking callbacks 迟到 reasoning 尾部并入（思考链尾部乱序纵深防御）
 *
 * 背景（核侧 delta_sink 会把同一 step 的 reasoning 尾部推迟到 text 之后；本测试钉
 * 渲染层纵深防御）：
 *   THINKING_START → THINKING_DELTA(R1) → THINKING_COMPLETE(R1) → TEXT_START →
 *   TEXT_DELTA(T) → THINKING_DELTA(late tail R2) → THINKING_COMPLETE(late tail R2)
 *
 * 契约（修后）：
 *   (a) 迟到的 reasoning 尾部并入「最近收口的 THINKING 块」，不新建块、不尾插到正文后；
 *   (b) 该 THINKING 块仍在 MAIN_TEXT 之前；
 *   (c) 其内容 = R1 + R2；
 *   (d) 消息里只有一个 THINKING 块。
 *
 * 红归因锚（未修复时）：onThinkingChunk 无活跃块 ⇒ startThinkingBlock 新建块并尾插，
 * 产出第二个 THINKING 块（在 MAIN_TEXT 之后）、其内容仅 R2。
 */
import { configureStore } from '@reduxjs/toolkit'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  warn: vi.fn(),
  error: vi.fn(),
  info: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => hoisted,
    warn: hoisted.warn,
    error: hoisted.error,
    info: hoisted.info,
    debug: hoisted.debug,
    silly: hoisted.silly
  }
}))

vi.mock('@renderer/i18n', () => ({ default: { t: (key: string) => key } }))

import { BlockManager } from '@renderer/services/messageStreaming/BlockManager'
import { createTextCallbacks } from '@renderer/services/messageStreaming/callbacks/textCallbacks'
import { createThinkingCallbacks } from '@renderer/services/messageStreaming/callbacks/thinkingCallbacks'
import messageBlocksReducer, { updateOneBlock } from '@renderer/store/messageBlock'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'

const ASSISTANT_ID = 'assistant-late-reasoning'
const TOPIC_ID = 'topic-late-reasoning'

const makeHarness = () => {
  const store = configureStore({
    reducer: {
      messages: newMessagesReducer,
      messageBlocks: messageBlocksReducer
    }
  })
  store.dispatch(
    newMessagesActions.addMessage({
      topicId: TOPIC_ID,
      message: { id: ASSISTANT_ID, role: 'assistant', blocks: [] } as any
    })
  )

  const saveUpdatedBlockToDB = vi.fn(async () => {})
  const saveUpdatesToDB = vi.fn(async () => {})
  // 节流写直接落地到 store（生产为 150ms 节流），让块内容在测试中可读。
  const throttledBlockUpdate = vi.fn((id: string, changes: any) => {
    store.dispatch(updateOneBlock({ id, changes }))
  })
  const blockManager = new BlockManager({
    dispatch: store.dispatch as any,
    getState: store.getState as any,
    saveUpdatedBlockToDB,
    saveUpdatesToDB: saveUpdatesToDB as any,
    assistantMsgId: ASSISTANT_ID,
    topicId: TOPIC_ID,
    throttledBlockUpdate,
    cancelThrottledBlockUpdate: vi.fn()
  })
  const thinking = createThinkingCallbacks({ blockManager, assistantMsgId: ASSISTANT_ID })
  const text = createTextCallbacks({
    blockManager,
    getState: store.getState,
    assistantMsgId: ASSISTANT_ID,
    getCitationBlockId: () => null,
    getCitationBlockIdFromTool: () => null
  })
  return { store, blockManager, thinking, text }
}

const blockEntities = (store: any) => store.getState().messageBlocks.entities as Record<string, any>
const thinkingBlocks = (store: any) =>
  Object.values(blockEntities(store)).filter((b) => b?.type === MessageBlockType.THINKING)
const messageBlockIds = (store: any) => (store.getState().messages.entities[ASSISTANT_ID]?.blocks ?? []) as string[]

describe('thinking 迟到尾部 reasoning 并入最近思考块', () => {
  beforeEach(() => vi.clearAllMocks())

  it('THINKING(R1) → TEXT(T) → late THINKING(R2)：并入 R1 块、仍先于正文、不尾插第二块', async () => {
    const h = makeHarness()

    await h.thinking.onThinkingStart()
    await h.thinking.onThinkingChunk('R1')
    h.thinking.onThinkingComplete('R1')

    await h.text.onTextStart()
    await h.text.onTextChunk('T')

    // 迟到尾部 reasoning：正文已开始后到达
    await h.thinking.onThinkingChunk('R2')
    h.thinking.onThinkingComplete('R2')

    const blocks = thinkingBlocks(h.store)
    const order = messageBlockIds(h.store)
    const entities = blockEntities(h.store)

    // (d) 只有一个 THINKING 块（修复前 = 2：R1 块 + 尾插 R2 块）
    expect(blocks).toHaveLength(1)
    const thinkingId = blocks[0].id

    // (b) THINKING 仍在 MAIN_TEXT 之前
    const thinkingIdx = order.indexOf(thinkingId)
    const mainTextIdx = order.findIndex((id) => entities[id]?.type === MessageBlockType.MAIN_TEXT)
    expect(thinkingIdx).toBeGreaterThanOrEqual(0)
    expect(mainTextIdx).toBeGreaterThanOrEqual(0)
    expect(thinkingIdx).toBeLessThan(mainTextIdx)

    // (c) 内容含 R1 + R2；保持收口语义（SUCCESS，不 reopen 成 STREAMING）
    expect(blocks[0].content).toContain('R1')
    expect(blocks[0].content).toContain('R2')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })
})
