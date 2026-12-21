// A-4【T9-B.5】E6 块顺序：合成帧序列注入 → blocks 归属与顺序机判
// （test_design §一 A-4：blocks = [blk_text_A, blk_tool, blk_text_B] 且序与核 part 序一致）。
//
// 变更档：.trae/documents/20260927_模块0_E6交错开块块序语义.md。
//
// 手法库：#5（schema/实帧生成 fixture——mapped 序列由
//   fixtures/blockorder/derive_blockorder_fixtures.mjs 从实帧派生资产机械派生，
//   chunks 由真 mapToTextStreamPart 求值（EurekaAgentService.blockOrderChunks.test.ts
//   再生 guard 钉定），禁手写镜像）。
// 观测面：真 Redux store 终态——messages.entities[round_*].blocks 数组顺序 +
//   messageBlocks.entities 块内容归属；辅助探针 = dispatch 动作序列日志
//   （包装 testStore.dispatch，记录 updateOneBlock/upsertBlockReference 等动作，
//   红侧归因锚 log_line 面——textCallbacks.ts:49 守卫静默无产品日志，探针替代已登记）。
// 基线：expected_blockorder_b5.json（独立反查源 = 注入序列声明的期望序 +
//   段局部内容真值，与实帧 text.ended 全文双源互证）+ 对照序列改前行为（器械自检）。
// 窗口常量：注入 → store 终态断言起点 ≥ 末帧后 300ms——标定算式 = W-N3
//   （渲染节流 150ms，messageThunk.ts:500-530 lodash throttle，test_design §〇-3）
//   ×2 = 300ms，本套件取 350ms（300 + 50ms 余量）；帧注入为同步 dispatch 链，
//   无其他时间窗（loading 收口等待沿用 B.4 先例 5000ms 上限轮询）。
//
// 红先证（I8）：失败序列（text.started A → delta A → tool.called → text.started B →
//   delta B，中间无 text.ended A）在现行代码下断言三块按序 → 期望 AssertionError
//   （实际 = 段 B delta 灌入块 1，blocks = [text A+B 混合, tool]，textCallbacks.ts:49
//   单块语义吞第二次 text-start）；对照序列（含 text.ended A）修前即绿 = 器械自检
//   （注入面能区分两态）。红侧原始输出落盘 evidence/T9B/a4_red_raw.txt。

import { configureStore } from '@reduxjs/toolkit'
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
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

import { setupChannelStream } from '@renderer/store/thunk/messageThunk'

// ---- fixture（机械派生，禁手改；派生链见文件头注） ----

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

/** 驱动实时腿：chunk 序列 → setupChannelStream 真管线 → store 终态（dispatch 全量过探针）。 */
async function driveLivePipeline(chunks: any[]) {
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
  const getState = testStore.getState.bind(testStore)
  const ctrl = setupChannelStream(probeDispatch as any, getState, TOPIC, AGENT_ID)
  for (const chunk of chunks) {
    ctrl.pushChunk(chunk)
  }
  ctrl.complete()
  await vi.waitFor(
    () => {
      expect(testStore!.getState().messages.loadingByTopic[TOPIC]).toBe(false)
    },
    { timeout: 5000 }
  )
  // W-N3 标定窗口：末帧后 ≥300ms（throttle 150ms×2）+ 50ms 余量 = 350ms，
  // 确保节流队列排空后再判定块内容（算式见文件头注；非概率 sleep——触发确定，
  // 本等待是 W-N3 强制观测起点纪律）
  await new Promise((r) => setTimeout(r, 350))
  return testStore.getState()
}

/** 块序/归属判据面：回合消息 blocks 数组 + 各块内容。 */
function collectBlockOrder(state: any) {
  const msg = state.messages.entities[expected.messageKey]
  const blocks = (msg?.blocks ?? []) as string[]
  const entities = state.messageBlocks.entities as Record<string, any>
  return {
    messageFound: !!msg,
    order: blocks,
    contents: blocks.map((id) => ({ id, type: entities[id]?.type, content: entities[id]?.content }))
  }
}

/** 证据落盘辅助：终态快照 + 探针序列打印进原始输出（红三件套 log_line/state_snapshot 源）。 */
function emitEvidence(tag: string, state: any) {
  const view = collectBlockOrder(state)
  console.log(`[A4-EVIDENCE ${tag}] message.blocks =`, JSON.stringify(view.order))
  console.log(
    `[A4-EVIDENCE ${tag}] block contents =`,
    JSON.stringify(view.contents.map((c) => ({ id: c.id, type: c.type, content: String(c.content ?? '').slice(0, 60) })))
  )
  console.log(`[A4-EVIDENCE ${tag}] dispatch probe =`, JSON.stringify(probeLog))
}

beforeEach(() => {
  hoisted.mapRows.clear()
})

describe('A-4 E6 块序（#5 合成帧序列注入 → blocks 归属与顺序机判）', () => {
  it('失败序列（无 text.ended A）：blocks = [blk_text_A, blk_tool, blk_text_B] 按核 part 序且段内容隔离', async () => {
    const state = await driveLivePipeline(chunksFail.chunks)
    emitEvidence('FAIL-SEQ', state)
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

  it('对照序列（含 text.ended A 正常序）：行为不变（修前即绿 = 器械自检，防过修锚）', async () => {
    const state = await driveLivePipeline(chunksControl.chunks)
    emitEvidence('CONTROL-SEQ', state)
    const view = collectBlockOrder(state)
    expect(view.messageFound).toBe(true)
    expect(view.order).toEqual(expected.expectedOrder)
    const [a, , b] = view.contents
    expect(a.content).toContain(expected.partA.text)
    expect(a.content).not.toContain(expected.partB.text)
    expect(b.content).toContain(expected.partB.text)
    expect(b.content).not.toContain(expected.partA.text)
  })
})
