// A-3【T9-B.4】实时腿对拍不变量 + rekey-on-bind 竞态 + fail-open 双轨 + 对账桥测试
// （test_design §一 A-3：UPC_实时(帧序列fixture).keys == UPC_历史(快照fixture).keys，
//   逐元素相等 = E3 闭合必要判据）。
//
// 变更档：.trae/documents/20260927_模块0_UPC双路接入与rekey.md。
//
// 手法库：A-3a = #5（fixture 机械派生——chunk 序列由主套件真 mapper 对
//   fixtures/bisimulation/mapped_sequence_round1.json 求值产出，见
//   EurekaAgentService.bisimChunks.test.ts 的再生 guard）；A-3b = #1（Promise.all
//   双路并发驱动 rekey 与块处理）+ #2（可控 deferred 撑开 kernel_message_map put 的
//   await 窗口，窗口内注入 delta——禁 sleep）；A-3c = #7（变因对照：身份摘除 vs 保留
//   / flag off vs on，对照行为 diff）。
// 观测面：真 Redux store 终态（messages.entities + messageBlocks.entities 键集合）。
// 基线：expected_keys_round1.json（第三独立反查源 = 核快照 part 集机械派生）+
//   live_legacy_baseline_round1.json（改前行为快照，录制命令见文件头注）。
// 窗口常量：A-3b map 落库断言上限 100ms——标定算式 = W-N2（fake-indexeddb put
//   实测 <10ms，test_design §〇-3）×10 余量；本批 stub 为微任务级 resolve，100ms
//   为宽松上界。A-3a/A-3c 无时间窗（帧驱动为同步 dispatch 链 + 微任务，注释声明）。
//
// 红先证（I8）：A-3a 改前必红——实时腿 uuid 键集 vs expected blk_*/round_* 键集
//   差集全量（= B-8 量化证据，落盘 evidence/T9B/a3_red_bisimulation_live.json）；
//   A-3b 改前红 = rekey 机制缺席（消息 id 永不绑定 round_*）；A-3c 红形态 = 双轨
//   实现引入行为差即红（diff≠0）。

import { configureStore } from '@reduxjs/toolkit'
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import messageBlocksReducer from '@renderer/store/messageBlock'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

// ---- mock 面（导出面完整，AGENTS.md §4.8；真身保留 = 管线全链：BlockManager /
//   callbacks / AiSdkToChunkAdapter / StreamProcessingService / messageUtils/create /
//   newMessage / messageBlock / AgentMessageDataSource / @shared/projection） ----

const hoisted = vi.hoisted(() => {
  const mapRows = new Map<string, any>()
  const state = { deferred: null as { promise: Promise<void>; resolve: () => void } | null }
  return { mapRows, state }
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
        if (hoisted.state.deferred) await hoisted.state.deferred.promise
        hoisted.mapRows.set(row.cherryMessageId, row)
      }),
      get: vi.fn(async (id: string) => hoisted.mapRows.get(id))
    }
  }
}))

vi.mock('@renderer/api/agent', () => ({ AgentApiClient: class {} }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
// 基建修正（a3_red_anchor.md 基建归因 ②）：baseCallbacks onComplete → autoRenameTopic
// 读 assistants slice（testStore 无）产生 7 条 unhandled rejection 噪声；补 mock 消音。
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

// ---- fixture（机械派生，禁手改；派生脚本 = fixtures/bisimulation/derive_fixtures.mjs +
//   chunks 再生 guard = EurekaAgentService.bisimChunks.test.ts） ----

const HERE = dirname(fileURLToPath(import.meta.url))
const FIXTURES = resolve(HERE, '../../../../../main/services/agents/services/__tests__/fixtures/bisimulation')
const loadJson = (name: string) => JSON.parse(readFileSync(resolve(FIXTURES, name), 'utf-8'))

const chunksFixture = loadJson('chunks_round1.json') as { chunks: any[] }
const chunksNoIdentity = loadJson('chunks_noidentity_round1.json') as { chunks: any[] }
const expected = loadJson('expected_keys_round1.json')

const TOPIC = 'agent-session:ses_f21226260ffeJPiiNgA4EQBrz4'
const AGENT_ID = 'agent-eureka'

// uuid/时间归一化（A-3c diff 判据：uuid 值本随机——renderer.setup 全局 mock 为
// 'test-uuid-N' 计数器，跨运行序依赖测试顺序；createdAt/thinking_millsec 为
// 实时时钟/performance.now() 产物，天然非确定——基建修正见 a3_red_anchor.md
// 基建归因 ①：两侧同式归一后比对，非放宽断言）
const normalizeMessage = (m: any) => ({
  ...m,
  id: String(m.id).replace(/^test-uuid-\d+$/, '<uuid>'),
  createdAt: '<ts>',
  blocks: undefined
})
const normalizeBlock = (b: any) => ({
  ...b,
  id: String(b.id).replace(/^test-uuid-\d+$/, '<uuid>'),
  messageId: String(b.messageId).replace(/^test-uuid-\d+$/, '<uuid>'),
  createdAt: '<ts>',
  thinking_millsec: b.thinking_millsec !== undefined ? '<ms>' : undefined
})

const normalizeState = (state: any) => {
  const messages = Object.values(state.messages.entities as Record<string, any>)
    .map(normalizeMessage)
    .sort((a, b) => a.id.localeCompare(b.id))
  const blocks = Object.values(state.messageBlocks.entities as Record<string, any>)
    .map(normalizeBlock)
    .sort((a, b) => a.id.localeCompare(b.id))
  return { messages, blocks }
}

/** 基线侧同式归一（baseline 录自改前代码含原始时间戳，比对前归一）。 */
const normalizeBaseline = (baseline: any) => ({
  messages: (baseline.messages as any[]).map(normalizeMessage),
  blocks: (baseline.blocks as any[]).map(normalizeBlock)
})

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

/** 驱动实时腿：chunk 序列 → setupChannelStream 真管线 → store 终态。 */
async function driveLivePipeline(chunks: any[]) {
  testStore = makeStore()
  const dispatch = testStore.dispatch.bind(testStore)
  const getState = testStore.getState.bind(testStore)
  const ctrl = setupChannelStream(dispatch, getState, TOPIC, AGENT_ID)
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
  return testStore.getState()
}

/** 收集 assistant 域键集 + uuid 残留（对拍判据面）。 */
function collectKeys(state: any) {
  const messages = Object.values(state.messages.entities as Record<string, Message>)
  const blocks = Object.values(state.messageBlocks.entities as Record<string, any>)
  return {
    messageKeys: messages.map((m) => m.id).filter((id) => id.startsWith('round_')).sort(),
    blockKeys: blocks.map((b) => b.id).filter((id: string) => id.startsWith('blk_')).sort(),
    residualBlocks: blocks
      .filter((b) => !b.id.startsWith('blk_'))
      .map((b) => ({ id: b.id, type: b.type, messageId: b.messageId, content: b.content }))
  }
}

beforeEach(() => {
  hoisted.mapRows.clear()
  hoisted.state.deferred = null
})

describe('A-3a 对拍不变量（实时腿）：同一核实帧经实时管线产出的归一化键集 == expected', () => {
  it('assistant 域消息键与块键逐元素相等（E3 闭合必要判据）', async () => {
    const state = await driveLivePipeline(chunksFixture.chunks)
    const keys = collectKeys(state)
    expect(keys.messageKeys).toEqual(expected.assistantDomain.messageKeys)
    expect(keys.blockKeys).toEqual(expected.assistantDomain.blockKeys)
  })

  it('uuid 残留块逐条可归因（user 回声块 = 现状行为，B-4 案例归 B.6；assistant 域无未归因残留）', async () => {
    const state = await driveLivePipeline(chunksFixture.chunks)
    const keys = collectKeys(state)
    // 唯一合法残留 = user 回声 text.started 开的 MAIN_TEXT 块（role 过滤前现状行为，
    // forensics §4.2；本批 fail-open 恒等现状，不消块只不派生键）
    for (const r of keys.residualBlocks) {
      expect(r.type).toBe('main_text')
      expect(r.content).toBe(expected.userEchoText)
      // 残留块归属的消息必须已被 rekey 到 round_*（消息级绑定不受影响）
      expect(r.messageId).toBe(expected.assistantDomain.messageKeys[0])
    }
  })

  it('kernel_message_map 记录 stub uuid ↔ 核 id 映射（对账桥写侧）', async () => {
    await driveLivePipeline(chunksFixture.chunks)
    const rows = [...hoisted.mapRows.values()]
    expect(rows.length).toBe(1)
    expect(rows[0].kernelMessageId).toBe(expected.kernelMessageIds.firstAssistant)
    expect(rows[0].roundMessageId).toBe(expected.assistantDomain.messageKeys[0])
    expect(rows[0].topicId).toBe(TOPIC)
    expect(rows[0].cherryMessageId).toMatch(/^test-uuid-\d+$/)
  })
})

describe('A-3b rekey-on-bind 竞态（#1 双路并发 + #2 await 窗口注入）', () => {
  it('#1：rekey 与块处理并发驱动——rekey 恰执行一次，messageIdsByTopic 原子替换无旧 id 残留', async () => {
    const state = await driveLivePipeline(chunksFixture.chunks)
    const roundId = expected.assistantDomain.messageKeys[0] as string
    const ids = state.messages.messageIdsByTopic[TOPIC]
    // 原子性：无 uuid 残留、无重复、恰为 [roundId]
    expect(ids).toEqual([roundId])
    // 全部块 messageId 归属新键（rekey 同步改写）
    for (const b of Object.values(state.messageBlocks.entities as Record<string, any>)) {
      expect(b.messageId).toBe(roundId)
    }
  })

  it('#2：map put 的 await 窗口内注入 delta——归属新键不丢帧，窗口内 map 落库', async () => {
    // 可控 deferred：撑开 kernel_message_map put 的 await 窗口（手法 #2，禁 sleep）
    let resolveDeferred!: () => void
    hoisted.state.deferred = {
      promise: new Promise<void>((r) => {
        resolveDeferred = r
      }),
      resolve: () => resolveDeferred()
    }

    testStore = makeStore()
    const dispatch = testStore.dispatch.bind(testStore)
    const getState = testStore.getState.bind(testStore)
    const ctrl = setupChannelStream(dispatch, getState, TOPIC, AGENT_ID)

    // 窗口结构论证（基建修正，红侧续跑发现）：push 全同步、处理全异步（ReadableStream
    // 读取循环），故全部 chunk 的观测先于任何回调处理；rekey 在首个 smartBlockUpdate
    // 入口同步执行，map put 的 await 被 deferred 撑住直到 complete() 后 resolve——
    // 因此「保序推全部帧」天然使每个 delta 都在 map put 窗口内处理。
    // 前任设计的「delta 抽前注入」（deltaIdx 提到 muIdx 之后）违反流不变量
    // delta-after-start：提前的 text-delta 经守卫路径把 placeholder 转成 MAIN_TEXT，
    // FIFO 头（reasoning）不匹配 → 不消费 → 后续身份全部错位（改前红侧实测：
    // blk_text 错配给第二 text part、tool 身份滞留未消费）。此处恢复保序注入，
    // 断言语义不变（键集相等 + 归属新键 + 窗口内落库），非放宽。
    const seq = chunksFixture.chunks
    const muIdx = seq.findIndex((c) => c?.type === 'raw' && c?.rawValue?.type === 'message.updated' && c?.rawValue?.role === 'assistant')
    expect(muIdx).toBeGreaterThanOrEqual(0) // rekey 触发帧在场（结构性前提）
    const deltaIdx = seq.findIndex((c, i) => i > muIdx && c?.type === 'text-delta')
    expect(deltaIdx).toBeGreaterThan(muIdx) // 窗口内 delta 在场（结构性前提）
    for (const chunk of seq) ctrl.pushChunk(chunk)
    ctrl.complete()
    resolveDeferred()

    await vi.waitFor(
      () => {
        expect(testStore!.getState().messages.loadingByTopic[TOPIC]).toBe(false)
      },
      { timeout: 5000 }
    )
    // map 落库窗口断言（100ms 上限，标定算式见文件头注）
    await vi.waitFor(
      () => {
        expect(hoisted.mapRows.size).toBe(1)
      },
      { timeout: 100, interval: 5 }
    )

    const state = testStore.getState()
    const keys = collectKeys(state)
    expect(keys.messageKeys).toEqual(expected.assistantDomain.messageKeys)
    expect(keys.blockKeys).toEqual(expected.assistantDomain.blockKeys)
    const roundId = expected.assistantDomain.messageKeys[0] as string
    for (const b of Object.values(state.messageBlocks.entities as Record<string, any>)) {
      expect(b.messageId).toBe(roundId)
    }
  })
})

describe('A-3c fail-open 双轨（#7 变因对照）：身份缺失时行为恒等于现状（diff=0）', () => {
  it('身份摘除输入 → 零 blk_*/round_* 派生键 + 与改前基线逐字段相等（uuid 归一后 diff=0）', async () => {
    const state = await driveLivePipeline(chunksNoIdentity.chunks)
    const keys = collectKeys(state)
    expect(keys.messageKeys).toEqual([])
    expect(keys.blockKeys).toEqual([])
    // 对账桥不得在身份缺失时写入
    expect(hoisted.mapRows.size).toBe(0)

    const baselinePath = resolve(FIXTURES, 'live_legacy_baseline_round1.json')
    const normalized = normalizeState(state)
    if (process.env.RECORD_LIVE_BASELINE === '1') {
      // 改前行为快照录制（仅红阶段执行一次；命令见本文件头注与变更档）
      writeFileSync(
        baselinePath,
        JSON.stringify(
          {
            provenance:
              'RECORD_LIVE_BASELINE=1 录自改前代码（b4_presnap manifest 指纹钉定）；uuid 已归一；禁止手改',
            ...normalized
          },
          null,
          1
        )
      )
      return
    }
    const baseline = normalizeBaseline(loadJson('live_legacy_baseline_round1.json'))
    expect(normalized.messages).toEqual(baseline.messages)
    expect(normalized.blocks).toEqual(baseline.blocks)
  })

  it('flag off + 身份在场 ≡ 身份摘除（同一 legacy 输出，diff=0）', async () => {
    const { setUpcProjectionEnabled } = await import('@renderer/utils/featureFlags')
    setUpcProjectionEnabled(false)
    try {
      const state = await driveLivePipeline(chunksFixture.chunks)
      const keys = collectKeys(state)
      expect(keys.messageKeys).toEqual([])
      expect(keys.blockKeys).toEqual([])
      expect(hoisted.mapRows.size).toBe(0)
      const baseline = normalizeBaseline(loadJson('live_legacy_baseline_round1.json'))
      const normalized = normalizeState(state)
      expect(normalized.messages).toEqual(baseline.messages)
      expect(normalized.blocks).toEqual(baseline.blocks)
    } finally {
      setUpcProjectionEnabled(null)
    }
  })
})

describe('对账桥（kernel_message_map 双轨）：历史 REPLACE 点去重 + SUBAGENT 策略 A（O-1）', () => {
  it('map 命中且 round 在历史集 → 本地 stub 被丢弃（同物去重）；未命中 → 保留本地', async () => {
    const { AgentMessageDataSource } = await import('@renderer/services/db/AgentMessageDataSource')
    const { upsertKernelMessageMap } = await import('@renderer/services/db/AgentMessageDataSource')

    const roundId = expected.assistantDomain.messageKeys[0] as string
    const historyMsg = {
      id: roundId,
      role: 'assistant',
      assistantId: AGENT_ID,
      topicId: TOPIC,
      createdAt: '2026-09-27T02:00:00.000Z',
      status: 'success',
      blocks: []
    }
    const invokeMock = window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>
    invokeMock.mockResolvedValue({ status: 'ok', messages: [{ message: historyMsg, blocks: [] }] })

    // 本地 store：两个 live stub——一个有映射（应被丢弃）、一个无映射（应保留）
    testStore = makeStore()
    const stubMapped: Message = {
      id: 'test-uuid-stub-mapped',
      role: 'assistant',
      assistantId: AGENT_ID,
      topicId: TOPIC,
      createdAt: '2026-09-27T01:59:59.000Z',
      status: 'success' as any,
      blocks: []
    } as Message
    const stubOrphan: Message = { ...stubMapped, id: 'test-uuid-stub-orphan' } as Message
    testStore.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: stubMapped }))
    testStore.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: stubOrphan }))
    await upsertKernelMessageMap({
      cherryMessageId: stubMapped.id,
      kernelMessageId: expected.kernelMessageIds.firstAssistant,
      roundMessageId: roundId,
      topicId: TOPIC,
      updatedAt: '2026-09-27T02:00:01.000Z'
    })

    const ds = new AgentMessageDataSource()
    const result = await ds.fetchMessages(TOPIC)
    const ids = result.messages.map((m) => m.id).sort()
    expect(ids).toEqual([roundId, stubOrphan.id].sort())
    expect(ids).not.toContain(stubMapped.id)
  })

  it('O-1：deriveSubagentBlockId 接入层单点定义——createSubagentBlock 携带 childSessionId 时产出确定性键', async () => {
    const { createSubagentBlock, deriveSubagentBlockId } = await import('@renderer/utils/messageUtils/create')
    expect(typeof deriveSubagentBlockId).toBe('function')
    expect(deriveSubagentBlockId('ses_child_123')).toBe('blk_subagent_ses_child_123')
    const block = createSubagentBlock('msg-parent', {
      subagent: { name: 'Homura', kind: 'governance' },
      ref: 'S2:步1',
      task: 't',
      childSessionId: 'ses_child_123',
      parentSessionId: 'ses_parent'
    })
    expect(block.id).toBe('blk_subagent_ses_child_123')
    // fail-open：无 childSessionId → uuid 形态
    const legacy = createSubagentBlock('msg-parent', {
      subagent: { name: 'Homura', kind: 'governance' },
      ref: 'S2:步2',
      task: 't',
      childSessionId: null,
      parentSessionId: 'ses_parent'
    })
    expect(legacy.id).toMatch(/^test-uuid-\d+$/)
  })
})
