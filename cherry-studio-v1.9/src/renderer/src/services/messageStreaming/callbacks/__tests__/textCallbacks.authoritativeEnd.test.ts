// 2026-12-08 最终回复漏吐修复（C）：textCallbacks.finalizeMainText 优先使用
// providerMetadata.text.value 作 part 权威全文，跳过 slicePartText；缺失时回退现状。
// 变更档 = .trae/documents/20261208_模块8_最终回复漏吐修复.md。
//
// 红先证：改前 onTextComplete('', {text:{value:'最终回复'}}) 只认 finalText='' ⇒ 块内容为空；
// 改后用权威全文。回归：已有正文 + 空权威文本不清空（现状守卫）。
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

const ASSISTANT_ID = 'assistant-msg-auth'
const TOPIC_ID = 'topic-auth'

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

  const saveUpdatesToDB = vi.fn(() => Promise.resolve())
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
  return { store, text }
}

const mainTextBlocks = (store: any) =>
  Object.values(store.getState().messageBlocks.entities as Record<string, any>).filter(
    (b) => b?.type === MessageBlockType.MAIN_TEXT
  )

const authoritativeMeta = (value: string) => ({ text: { value } }) as any

describe('最终回复漏吐 C：finalizeMainText 权威全文', () => {
  beforeEach(() => vi.clearAllMocks())

  it('RED→GREEN：onTextComplete("", {text.value}) → MAIN_TEXT 内容 = 权威全文 + SUCCESS', async () => {
    const h = makeHarness()
    await h.text.onTextComplete('', authoritativeMeta('最终回复'))

    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('最终回复')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })

  it('权威全文优先于 finalText（跳过 slicePartText）', async () => {
    const h = makeHarness()
    await h.text.onTextStart()
    await h.text.onTextChunk('partial')
    await h.text.onTextComplete('garbled-final', authoritativeMeta('最终回复'))

    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('最终回复')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })

  it('回归：已有正文 + 空权威文本 → 不清空正文', async () => {
    const h = makeHarness()
    await h.text.onTextStart()
    await h.text.onTextChunk('hello world')
    await h.text.onTextComplete('', authoritativeMeta(''))

    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('hello world')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })

  it('回归：无权威文本时维持 slicePartText(finalText) 现状', async () => {
    const h = makeHarness()
    await h.text.onTextComplete('legacy final text')

    const blocks = mainTextBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('legacy final text')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })
})
