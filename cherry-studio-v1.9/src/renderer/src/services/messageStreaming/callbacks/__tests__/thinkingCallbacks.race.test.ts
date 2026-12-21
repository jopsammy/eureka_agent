/**
 * thinking callbacks 竞态红先证（P0 输出完整性修复）
 *
 * 缺陷（运行时日志 2026-12-02 多条 `[BlockStateGuard] thinking_chunk_dropped`）：
 *   onThinkingChunk 无活跃块时 `await startThinkingBlock()`；建块过程（handleBlockTransition
 *   → saveUpdatesToDB 落库）可跨 microtask/macrotask 悬挂。期间 onThinkingComplete 把
 *   thinkingBlockId 置空，chunk 恢复后重读模块变量为 null ⇒ 文本被丢弃。
 *
 * 契约：
 *   (a) 建块悬挂期间到达的 complete 不得把在途 chunk 的文本丢弃；
 *   (b) 空 complete 不得清空 chunk 已写入的思考正文；
 *   (c) 不得出现 `thinking_chunk_dropped` 记账；
 *   (d) 收口后块状态 = SUCCESS。
 *
 * 红归因锚（未修复时）：
 *   用例①→ thinkingCallbacks.ts:74-79 `thinking_chunk_dropped` 记账；
 *   用例②→ onThinkingComplete 以空 finalText 覆盖 content。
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

import { BlockManager } from '@renderer/services/messageStreaming/BlockManager'
import { createThinkingCallbacks } from '@renderer/services/messageStreaming/callbacks/thinkingCallbacks'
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
  // 直接把节流写落地到 store：让块内容在测试中可读（生产为 150ms 节流）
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
  return {
    store,
    blockManager,
    thinking,
    releaseSave: () => releaseSave?.(),
    releaseSaveRef: () => releaseSave
  }
}

const thinkingBlocks = (store: any) =>
  Object.values(store.getState().messageBlocks.entities as Record<string, any>).filter(
    (b) => b?.type === MessageBlockType.THINKING
  )

const droppedLogs = () =>
  hoisted.error.mock.calls.filter((c) => String(c[0]).includes('thinking_chunk_dropped'))

describe('thinking 竞态：建块悬挂期间 complete 到达', () => {
  beforeEach(() => vi.clearAllMocks())

  it('① complete 与 chunk 交错：在途 chunk 不得被丢弃', async () => {
    const h = makeHarness({ deferSaveUpdates: true })
    const p = h.thinking.onThinkingChunk('alpha')
    // 建块已在 handleBlockTransition 处悬挂；complete 此刻到达
    h.thinking.onThinkingComplete('alpha final')
    h.releaseSave()
    await p

    expect(droppedLogs()).toHaveLength(0)
    const blocks = thinkingBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('alpha final')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })

  it('② 空 complete 不得清空 chunk 已写入的正文', async () => {
    const h = makeHarness({ deferSaveUpdates: true })
    const p = h.thinking.onThinkingChunk('alpha')
    h.thinking.onThinkingComplete('')
    h.releaseSave()
    await p

    expect(droppedLogs()).toHaveLength(0)
    const blocks = thinkingBlocks(h.store)
    expect(blocks).toHaveLength(1)
    expect(blocks[0].content).toBe('alpha')
    expect(blocks[0].status).toBe(MessageBlockStatus.SUCCESS)
  })
})
