/**
 * 块状态机 null 守卫 —— 先红后绿契约钉
 *
 * 缺陷（变更文档 20260914_模块8_块状态机null守卫.md §1.3）：
 *   完成/增量事件到达但「当前块」为 null / 不符时，调用方以非空断言把 null
 *   blockId 透传进 BlockManager.smartBlockUpdate（textCallbacks.ts:82
 *   `mainTextBlockId!`），再原样落到 saveUpdatedBlockToDB / throttledBlockUpdate
 *   → DbService.updateSingleBlock(null) → Dexie `update(null,…)` 抛
 *   "Cannot convert undefined or null to object"（app.log 14:20:11 行 45753-45755）。
 *
 * 契约：
 *   (a) 任何持久化入口（throttledBlockUpdate / saveUpdatedBlockToDB）不得收到 falsy blockId；
 *   (b) 三类完成/增量事件（text / thinking / tool）在无活跃块时必须有一条
 *       `[BlockStateGuard]` 明确记账日志，不得静默丢弃；
 *   (c) text 增量在无活跃块时必须「显式纠正」（重建可承载块），而非丢内容。
 *
 * 红归因锚（未修复时）：
 *   用例「null blockId 不得进入节流写入」→ 触发路径 textCallbacks.ts:82 /
 *   BlockManager.ts:101 → 状态前快照 throttledBlockUpdate 实收 (null, {…})。
 */
import { MessageBlockType } from '@renderer/types/newMessage'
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

// textCallbacks 仅在代码块进度占位时调用 i18n；此处最小替身即可
vi.mock('@renderer/i18n', () => ({ default: { t: (key: string) => key } }))
// handleToolCallChunk 仅在 builtin_knowledge_search 分支用到，隔离其重量级依赖图
vi.mock('@renderer/services/KnowledgeService', () => ({ processKnowledgeReferences: vi.fn() }))

import { ToolCallChunkHandler } from '@renderer/aiCore/chunk/handleToolCallChunk'
import { BlockManager } from '@renderer/services/messageStreaming/BlockManager'
import { createTextCallbacks } from '@renderer/services/messageStreaming/callbacks/textCallbacks'
import { createThinkingCallbacks } from '@renderer/services/messageStreaming/callbacks/thinkingCallbacks'

const makeBlockManager = () => {
  const throttledBlockUpdate = vi.fn()
  const saveUpdatedBlockToDB = vi.fn().mockResolvedValue(undefined)
  // handleBlockTransition 会读 state.messages.entities（真实 RootState 恒有该字段）
  const getState = () => ({ messageBlocks: { entities: {} }, messages: { entities: {} } }) as any
  const blockManager = new BlockManager({
    dispatch: vi.fn() as any,
    getState,
    saveUpdatedBlockToDB,
    saveUpdatesToDB: vi.fn(),
    assistantMsgId: 'assistant-msg-1',
    topicId: 'topic-1',
    throttledBlockUpdate,
    cancelThrottledBlockUpdate: vi.fn()
  })
  return { blockManager, throttledBlockUpdate, saveUpdatedBlockToDB }
}

const makeTextCallbacks = (blockManager: BlockManager) =>
  createTextCallbacks({
    blockManager,
    getState: () => ({ messageBlocks: { entities: {} }, messages: { entities: {} } }),
    assistantMsgId: 'assistant-msg-1',
    getCitationBlockId: () => null,
    getCitationBlockIdFromTool: () => null
  })

const makeThinkingCallbacks = (blockManager: BlockManager) =>
  createThinkingCallbacks({ blockManager, assistantMsgId: 'assistant-msg-1' })

/** 记为 falsy blockId 的持久化调用（缺陷签名） */
const falsyIdCalls = (spy: ReturnType<typeof vi.fn>) => spy.mock.calls.filter((call) => !call[0])

/** [BlockStateGuard] 记账日志 */
const guardLogs = () => hoisted.warn.mock.calls.filter((call) => String(call[0]).includes('[BlockStateGuard]'))

describe('底座守卫：BlockManager.smartBlockUpdate 拒绝 falsy blockId', () => {
  beforeEach(() => vi.clearAllMocks())

  it('null blockId 不得进入节流写入（else 分支）', () => {
    const { blockManager, throttledBlockUpdate, saveUpdatedBlockToDB } = makeBlockManager()
    // 生产触发路径：textCallbacks.ts:82 → BlockManager.ts:101
    blockManager.smartBlockUpdate(null as unknown as string, { content: 'x' }, MessageBlockType.MAIN_TEXT)

    expect(falsyIdCalls(throttledBlockUpdate)).toHaveLength(0)
    expect(falsyIdCalls(saveUpdatedBlockToDB)).toHaveLength(0)
  })

  it('块类型切换时 null blockId 不得进入立即写入（if 分支）', () => {
    const { blockManager, throttledBlockUpdate, saveUpdatedBlockToDB } = makeBlockManager()
    blockManager.lastBlockType = MessageBlockType.THINKING
    blockManager.smartBlockUpdate(null as unknown as string, { content: 'x' }, MessageBlockType.MAIN_TEXT)

    expect(falsyIdCalls(saveUpdatedBlockToDB)).toHaveLength(0)
    expect(falsyIdCalls(throttledBlockUpdate)).toHaveLength(0)
  })
})

describe('text：完成事件与当前块不符不得写 null', () => {
  beforeEach(() => vi.clearAllMocks())

  it('text-start 缺失时增量不得写 null，且必须纠正出一个可承载的块', async () => {
    const { blockManager, throttledBlockUpdate, saveUpdatedBlockToDB } = makeBlockManager()
    const text = makeTextCallbacks(blockManager)

    // 生产路径：本断面全程无 TEXT_START，直接 text-delta（app.log 14:20:11–14:20:16）
    await text.onTextChunk('late fragment')

    expect(falsyIdCalls(throttledBlockUpdate)).toHaveLength(0)
    expect(falsyIdCalls(saveUpdatedBlockToDB)).toHaveLength(0)
    // 显式纠正：必须已建立活跃 MAIN_TEXT 块（内容有承载，而非丢弃）
    expect(blockManager.activeBlockInfo?.id).toBeTruthy()
    expect(blockManager.activeBlockInfo?.type).toBe(MessageBlockType.MAIN_TEXT)
  })

  it('text.complete 无活跃块必须记账且不写空', async () => {
    const { blockManager, throttledBlockUpdate, saveUpdatedBlockToDB } = makeBlockManager()
    const text = makeTextCallbacks(blockManager)

    await text.onTextComplete('orphan complete')

    expect(falsyIdCalls(throttledBlockUpdate)).toHaveLength(0)
    expect(falsyIdCalls(saveUpdatedBlockToDB)).toHaveLength(0)
    expect(guardLogs().length).toBeGreaterThan(0)
  })
})

describe('thinking：完成/增量事件不得静默丢弃', () => {
  beforeEach(() => vi.clearAllMocks())

  it('thinking.delta 无活跃块必须记账', async () => {
    const { blockManager } = makeBlockManager()
    const thinking = makeThinkingCallbacks(blockManager)

    await thinking.onThinkingChunk('deep thought')

    expect(guardLogs().length).toBeGreaterThan(0)
  })

  it('thinking.complete 无活跃块必须记账', () => {
    const { blockManager } = makeBlockManager()
    const thinking = makeThinkingCallbacks(blockManager)

    thinking.onThinkingComplete('orphan thinking')

    expect(guardLogs().length).toBeGreaterThan(0)
  })
})

describe('tool：完成事件未命中注册表必须记账', () => {
  beforeEach(() => vi.clearAllMocks())

  it('tool-result 无 tool-call start 必须记账（不得裸 warn 丢弃）', () => {
    const handler = new ToolCallChunkHandler(vi.fn(), [])
    // 生产触发路径：handleToolCallChunk.ts:334-338（tool-result 无对应 start）
    handler.handleToolResult({
      type: 'tool-result',
      toolCallId: 'call_00_orphan',
      output: 'done',
      input: {}
    } as any)

    expect(guardLogs().length).toBeGreaterThan(0)
  })

  it('tool-error 无 tool-call start 必须记账', () => {
    const handler = new ToolCallChunkHandler(vi.fn(), [])
    handler.handleToolError({
      type: 'tool-error',
      toolCallId: 'call_00_orphan_err',
      error: 'boom',
      input: {}
    } as any)

    expect(guardLogs().length).toBeGreaterThan(0)
  })
})
