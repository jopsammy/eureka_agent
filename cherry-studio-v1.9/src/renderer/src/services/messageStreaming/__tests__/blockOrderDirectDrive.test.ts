// A-4-direct【T9-B.5c】E6 直驱路径块序：直驱形态注入 → blocks 归属与顺序机判
// （test_design §一 A-4 + §二 B-2 绿腿 FAIL 根因 = E6 主档第五章-3 产品缺陷）。
//
// 变更档：.trae/documents/20260927_模块0_E6直驱路径身份接线.md。
//
// 手法库：#5（fixture 机械派生复用 blockorder 族——chunks_fail/control_b5.json
//   经真 mapToTextStreamPart 求值 + guard 钉定，禁手写镜像）+ #7（变因对照/消融：
//   观测层在场 vs 摘除，wrapper 承重性对照）。
// 观测面：真 Redux store 终态——assistant 消息 blocks 数组顺序 + messageBlocks.entities
//   块内容归属 + 块键形态（uuid vs blk_text_prt_*）；辅助探针 = dispatch 动作序列日志
//   （红侧归因锚 log_line 面，与 blockOrder.test.ts 同例）。
// 驱动形态：**直驱路径同构**（fetchAndProcessAgentResponseImpl messageThunk.ts:625-787
//   装配镜像：BlockManager + createCallbacks + createStreamProcessor +
//   LLM_RESPONSE_CREATED + adapter.processStream 直驱 ReadableStream——不走
//   setupChannelStream.ctrl.pushChunk bus 路径）。
// 基线：expected_blockorder_b5.json（独立反查源 = L1 同式块键重述期望序 + 段局部
//   内容真值）+ 消融形态（无观测层 = 旧单块语义两块混合，H1 缺陷形态）。
// 窗口常量：注入 → store 终态断言起点 ≥ 末帧后 300ms——标定算式 = W-N3
//   （渲染节流 150ms，messageThunk.ts:500-530 lodash throttle，test_design §〇-3）
//   ×2 = 300ms，本套件取 350ms（300 + 50ms 余量，与 blockOrder.test.ts 同算式）；
//   adapter.processStream await 收口 = 同步链终态，无其他时间窗。

import { configureStore } from '@reduxjs/toolkit'
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import messageBlocksReducer from '@renderer/store/messageBlock'
import newMessagesReducer from '@renderer/store/newMessage'

// ---- mock 面（与 blockOrder.test.ts 同例：导出面完整，真身保留 = 管线全链） ----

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

// 直驱路径装配依赖（真身：BlockManager / callbacks / StreamProcessingService / adapter / 观测层）
import { AiSdkToChunkAdapter } from '@renderer/aiCore/chunk/AiSdkToChunkAdapter'
import { BlockManager } from '@renderer/services/messageStreaming/BlockManager'
import { createCallbacks } from '@renderer/services/messageStreaming/callbacks'
import { createStreamProcessor } from '@renderer/services/StreamProcessingService'
import { newMessagesActions } from '@renderer/store/newMessage'
import { throttledBlockUpdate, cancelThrottledBlockUpdate, withUpcIdentityObservation } from '@renderer/store/thunk/messageThunk'
import { ChunkType } from '@renderer/types/chunk'
import { createAssistantMessage } from '@renderer/utils/messageUtils/create'
import { setUpcProjectionEnabled } from '@renderer/utils/featureFlags'

// ---- fixture（blockorder 族机械派生产物，禁手改；派生链见 blockOrder.test.ts 头注） ----

const HERE = dirname(fileURLToPath(import.meta.url))
const FIXTURES = resolve(HERE, '../../../../../main/services/agents/services/__tests__/fixtures/blockorder')
const loadJson = (name: string) => JSON.parse(readFileSync(resolve(FIXTURES, name), 'utf-8'))

const chunksFail = loadJson('chunks_fail_b5.json') as { chunks: any[] }
const chunksControl = loadJson('chunks_control_b5.json') as { chunks: any[] }
const expected = loadJson('expected_blockorder_b5.json')

const TOPIC = `agent-session:${expected.sessionID}`
const AGENT_ID = 'agent-eureka'

// ---- dispatch 动作序列探针（红归因锚 log_line 面：观测建块/写块动作序） ----

interface ProbeEntry {
  type: string
  blockId?: string
  blockType?: string
  contentSnippet?: string
}

let testStore: ReturnType<typeof makeStore> | undefined
let probeLog: ProbeEntry[] = []

function makeStore() {
  return configureStore({
    reducer: {
      messages: newMessagesReducer,
      messageBlocks: messageBlocksReducer,
      toolPermissions: (s: any = { resolvedInputs: {} }) => s
    } as any
  })
}

/**
 * 驱动直驱腿：chunks → adapter.processStream 直驱（fetchAndProcessAgentResponseImpl
 * messageThunk.ts:630-676 装配镜像）→ store 终态。红阶段 = 修前产品路径（无观测层，
 * stream 直入 adapter）；绿阶段 harness 同步修后产品路径（套 withUpcIdentityObservation，
 * 见变更档设计性判定 2——harness = 产品路径镜像，断言/注入零变更）。
 */
async function driveDirectPipeline(chunks: any[], observe: boolean = false) {
  testStore = makeStore()
  probeLog = []
  const rawDispatch = testStore.dispatch.bind(testStore)
  const probeDispatch = (action: any) => {
    const type = String(action?.type ?? '')
    if (type.includes('messageBlocks') || type.includes('newMessages')) {
      const p = action?.payload ?? {}
      const entry: ProbeEntry = { type: type.split('/').pop() ?? type }
      if (typeof p.id === 'string') entry.blockId = p.id
      if (typeof p.blockId === 'string') entry.blockId = p.blockId
      if (typeof p.blockType === 'string') entry.blockType = p.blockType
      if (typeof p.changes?.content === 'string') entry.contentSnippet = p.changes.content.slice(0, 40)
      probeLog.push(entry)
    }
    return rawDispatch(action)
  }
  const dispatch = probeDispatch as any
  const getState = testStore.getState.bind(testStore)

  // sendMessage thunk :1018-1027 同构：assistant 消息出生 + 入 store
  const assistantMessage = createAssistantMessage(AGENT_ID, TOPIC)
  dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: assistantMessage }))
  dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true }))

  // fetchAndProcessAgentResponseImpl :634-658 同构装配
  const blockManager = new BlockManager({
    dispatch,
    getState,
    saveUpdatedBlockToDB: async () => {},
    saveUpdatesToDB: async () => {},
    assistantMsgId: assistantMessage.id,
    topicId: TOPIC,
    throttledBlockUpdate,
    cancelThrottledBlockUpdate
  })
  const assistant = { id: AGENT_ID, name: '', prompt: '', topics: [], type: 'code-agent' as const, model: undefined }
  const callbacks = createCallbacks({
    blockManager,
    dispatch,
    getState,
    topicId: TOPIC,
    assistantMsgId: assistantMessage.id,
    saveUpdatesToDB: async () => {},
    assistant
  })
  const streamProcessorCallbacks = createStreamProcessor(callbacks)
  streamProcessorCallbacks({ type: ChunkType.LLM_RESPONSE_CREATED })

  // :751-767 同构：adapter 直驱（accumulate=true，与本端发送主路径一致）
  const adapter = new AiSdkToChunkAdapter(streamProcessorCallbacks, [], true, false)
  const rawStream = new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(chunk)
      controller.close()
    }
  })
  const fullStream = observe ? wrapWithObservation(rawStream, blockManager) : rawStream
  await adapter.processStream({ fullStream, text: Promise.resolve('') })

  // thunk finally :785 同构收口
  dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: false }))

  // W-N3 标定窗口：末帧后 ≥300ms（throttle 150ms×2）+ 50ms 余量 = 350ms（算式见文件头注）
  await new Promise((r) => setTimeout(r, 350))
  return testStore.getState()
}

/** 观测层 = 真实产品 helper（messageThunk.ts withUpcIdentityObservation，与直驱路径 :764 装配同构）。 */
function wrapWithObservation(stream: ReadableStream<any>, blockManager: BlockManager): ReadableStream<any> {
  return withUpcIdentityObservation(stream, blockManager)
}

/** 块序/归属判据面：回合消息 blocks 数组 + 各块内容（rekey 前 uuid / rekey 后 round_* 双态可查）。 */
function collectBlockOrder(state: any) {
  const entities = state.messages.entities as Record<string, any>
  let msg = entities[expected.messageKey]
  if (!msg) {
    // fail-open 态（无 rekey）：回合 assistant 消息仍为出生 uuid——按出生键族唯一命中
    const assistantIds = Object.keys(entities).filter((id) => entities[id]?.role === 'assistant')
    msg = assistantIds.length === 1 ? entities[assistantIds[0]] : undefined
  }
  const blocks = (msg?.blocks ?? []) as string[]
  const blockEntities = state.messageBlocks.entities as Record<string, any>
  return {
    messageFound: !!msg,
    messageId: msg?.id,
    order: blocks,
    contents: blocks.map((id) => ({ id, type: blockEntities[id]?.type, content: blockEntities[id]?.content }))
  }
}

/** 证据落盘辅助：终态快照 + 探针序列打印进原始输出（红三件套 log_line/state_snapshot 源）。 */
function emitEvidence(tag: string, state: any) {
  const view = collectBlockOrder(state)
  console.log(`[A4D-EVIDENCE ${tag}] messageId =`, view.messageId)
  console.log(`[A4D-EVIDENCE ${tag}] message.blocks =`, JSON.stringify(view.order))
  console.log(
    `[A4D-EVIDENCE ${tag}] block contents =`,
    JSON.stringify(view.contents.map((c) => ({ id: c.id, type: c.type, content: String(c.content ?? '').slice(0, 60) })))
  )
  console.log(`[A4D-EVIDENCE ${tag}] dispatch probe =`, JSON.stringify(probeLog))
}

beforeEach(() => {
  hoisted.mapRows.clear()
  setUpcProjectionEnabled(null) // 默认 ON（B.4 flag 语义：fail-open 双轨默认开）
})

describe('A-4-direct E6 直驱路径块序（直驱形态：adapter.processStream 直驱本端发送主路径同构）', () => {
  it('失败序列（无 text.ended A）· 观测层在场：blocks = [blk_text_A, blk_tool, blk_text_B] 按核 part 序且段内容隔离', async () => {
    const state = await driveDirectPipeline(chunksFail.chunks, true)
    emitEvidence('DIRECT-FAIL-SEQ-OBSERVED', state)
    const view = collectBlockOrder(state)
    expect(view.messageFound).toBe(true)
    // 块序对账（三选一 (c)：与核 part 序逐位对平，错乱即红，无静默形态）
    expect(view.order).toEqual(expected.expectedOrder)
    // 段内容隔离：块 A 含段 A 全文且不含段 B；块 B 含段 B 全文且不含段 A
    const [a, , b] = view.contents
    expect(a.content).toContain(expected.partA.text)
    expect(a.content).not.toContain(expected.partB.text)
    expect(b.content).toContain(expected.partB.text)
    expect(b.content).not.toContain(expected.partA.text)
  })

  it('对照序列（含 text.ended A 正常序）· 观测层在场：三块按序（器械自检 + 防过修锚）', async () => {
    const state = await driveDirectPipeline(chunksControl.chunks, true)
    emitEvidence('DIRECT-CONTROL-SEQ', state)
    const view = collectBlockOrder(state)
    expect(view.messageFound).toBe(true)
    expect(view.order).toEqual(expected.expectedOrder)
    const [a, , b] = view.contents
    expect(a.content).toContain(expected.partA.text)
    expect(a.content).not.toContain(expected.partB.text)
    expect(b.content).toContain(expected.partB.text)
    expect(b.content).not.toContain(expected.partA.text)
  })

  it('消融锚（#7 变因对照）：摘除观测层 → 旧单块语义（两块、键全 uuid、A+B 混合）——观测层承重性对照', async () => {
    // 红阶段实测形态永久化（a4_direct_red_raw.txt / a4_direct_red_anchor.md）：
    // 摘除 withUpcIdentityObservation（= 修前产品路径）失败序列产出两块混合。
    // 本用例钉「无观测层 ⇒ 旧语义」的对照形态，与用例 1 构成 #7 消融对——
    // 行为差不来自测试自身，而来自观测层这一唯一变量。
    const state = await driveDirectPipeline(chunksFail.chunks, false)
    emitEvidence('DIRECT-ABLATION-NO-OBSERVER', state)
    const view = collectBlockOrder(state)
    expect(view.messageFound).toBe(true)
    // 旧单块语义：两块（text 混合 + tool）、键全 uuid（无 blk_* 派生）、消息无 rekey
    expect(view.order).toHaveLength(2)
    expect(view.order.every((id: string) => !id.startsWith('blk_'))).toBe(true)
    expect(view.messageId).not.toBe(expected.messageKey)
    const mixed = view.contents[0]
    expect(mixed.type).toBe('main_text')
    expect(mixed.content).toContain(expected.partA.text)
    expect(mixed.content).toContain(expected.partB.text)
  })

  it('fail-open（A-3c 家族）：flag OFF + 观测层在场 ≡ 摘除观测层（渲染终态 diff=0）', async () => {
    setUpcProjectionEnabled(false)
    const stateFlagOff = await driveDirectPipeline(chunksFail.chunks, true)
    emitEvidence('DIRECT-FLAGOFF-OBSERVED', stateFlagOff)
    const viewFlagOff = collectBlockOrder(stateFlagOff)
    // 与消融锚（无观测层）同形态：两块、键全 uuid、内容混合、无 rekey——
    // flag OFF 时观测层为纯透传，行为恒等修前（E6 主档回滚方案判据）
    expect(viewFlagOff.order).toHaveLength(2)
    expect(viewFlagOff.order.every((id: string) => !id.startsWith('blk_'))).toBe(true)
    expect(viewFlagOff.messageId).not.toBe(expected.messageKey)
    expect(viewFlagOff.contents[0].content).toContain(expected.partA.text)
    expect(viewFlagOff.contents[0].content).toContain(expected.partB.text)
  })
})
