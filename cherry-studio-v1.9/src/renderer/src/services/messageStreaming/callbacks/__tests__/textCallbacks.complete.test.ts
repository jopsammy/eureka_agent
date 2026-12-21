/**
 * text callbacks 完成事件红先证（P0 输出完整性修复）
 *
 * 缺陷：
 *   ① onTextComplete 无活跃 MAIN_TEXT 块时只 warn，finalText 被丢弃（正文丢失）；
 *   ② onTextComplete 的 finalText 为空（或段切片为空）时仍以空 content 覆盖已有正文；
 *   ③ 建块悬挂期间到达的 complete 与在途 chunk 交错，chunk 被 `text_chunk_dropped` 丢弃。
 *
 * 契约：
 *   (a) TEXT_COMPLETE 无块时必须新建 MAIN_TEXT 并写入 finalText；
 *   (b) 空 finalText 且现有块有内容时只更新状态、不清空内容；
 *   (c) 交错竞态不得丢弃 chunk，且最终只有单块、内容正确、状态 SUCCESS。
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
import messageBlocksReducer, { updateOneBlock } from '@renderer/store/messageBlock'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'

const ASSISTANT_ID = 'assistant-msg-1'
const TOPIC_ID = 'topic-1'

const makeHarness = (opts: { deferSaveUpdates?: boolean } = {}) => {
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

  let releaseSave: (() => void) | null = null
  const saveUpdatesToDB = vi.fn(() => {
    if (opts.deferSaveUpdates) {
      return new Promise<void>((resolve) => {
        releaseSave = resolve
      })
    }
    return Promise.resolve()
  })
  const saveUpdatedBlockToDB = vi.fn(async () => {})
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
  const text = createTextCallbacks({
    blockManager,
    getState: store.getState,
    assistantMsgId: ASSISTANT_ID,
    getCitationBlockId: () => null,
    getCitationBlockIdFromTool: () => null
  })
  return { store, blockManager, text, releaseSave: () => releaseSave?.() }
}

const mainTextBlocks = (store: any) =>
  Object.values(store.getState().messageBlocks.entities as Record<string, any>).filter(
    (b) => b?.type === MessageBlockType.MAIN_TEXT
  )

const guardLogs = () => hoisted.warn.mock.calls.filter((c) => String(c[0]).includes('[BlockStateGuard]'))
const droppedLogs = () => hoisted.error.mock.calls.filter((c) => String(c[0]).includes('text_chunk_dropped'))

describe('text 完成事件：无块 / 空内容 / 交错竞态', () => {
  beforeEach(() => vi.clearAllMocks())

  it('① TEXT_COMPLETE 无活跃块：新建 MAIN_TEXT 并写入 finalText', async () => {
    const h = makeHarness()
    await h.text.onTextComplete('orphan final text')

    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('orphan final text')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
    expect(guardLogs().length).toBeGreaterThan(0)
  })

  it('② 空 finalText 不覆盖已有正文', async () => {
    const h = makeHarness()
    await h.text.onTextStart()
    await h.text.onTextChunk('hello world')
    await h.text.onTextComplete('')

    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('hello world')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })

  it('③ complete 与 chunk 交错：在途 chunk 不丢弃且仅单块', async () => {
    const h = makeHarness({ deferSaveUpdates: true })
    const p = h.text.onTextChunk('streamed')
    h.text.onTextComplete('streamed')
    h.releaseSave()
    await p

    expect(droppedLogs()).toHaveLength(0)
    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('streamed')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })
})
