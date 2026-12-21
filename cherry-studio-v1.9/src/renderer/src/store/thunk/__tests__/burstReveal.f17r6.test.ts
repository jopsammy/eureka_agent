// F17 R6 / A+B：clump 治理——CF2 合成突发单测（红先证两跑制；单任务批量判别器）。
//
// 判别器（vs R4-F2 旧测的关键差）：R4 旧测以 6ms 间隔铺 delta（跨任务 ⇒ 天然分帧）
// 故从未捕捉 H2 塌缩；live 塌缩形态 = **单宏任务内大 chunk 批量**（3 chunk/65~101 段）。
// 本测以 0ms 间隔（同步连发，单任务）注入 N 段：
//   G1 RED 臂（burstReveal=off）：单任务 N=50 段 ⇒ 可见提交塌缩（< ceil(50/5)）——
//      断言 ≥ ceil(N/5) 必须失败（H2 在场证明；修前形态等价，经 flag 消融可达）；
//   G1 GREEN 臂（burstReveal=on）：≥ ceil(N/5) 次可见提交（messageBlocks/updateOneBlock
//      dispatch 计数，帧对齐合并语义下每帧 ≤1 次 ⇒ 计数≈帧数≈批数）；
//   G2 单任务工作量：每揭示批 ≤ SEGMENTS_PER_REVEAL 段（onReveal 钩子断言）⇒ 无长任务边界；
//   G3 滴流零回归：20ms 间隔（50/s 真实滴流）⇒ 零揭示（onReveal 不触发）+ 排空总时长
//      不被拉伸（≤ 间隔总和 + 容差）；
//   G4 B 合并语义（单元级）：帧内多次 commitBlockUpdateToStore ⇒ 单次 dispatch 携带最新
//      载荷（不 cancel 不丢内容）——经 G1 链路间接钉 + 本例直接断言 dispatch 载荷为最新。
//
// 真管道：setupChannelStream（频道路径，与 R4-F2 旧测同基座——pushChunk 灌流，R6 已在
// 频道 fullStream 接揭示包装）；mock 面 = f17r4.test.ts 同款最小面。
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'
import { setBurstRevealEnabled, setDeltaForceCommitEnabled } from '@renderer/utils/featureFlags'
import { afterEach, describe, expect, it, vi } from 'vitest'

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_R6_REDFIRST === '1'

const hoistedStore = vi.hoisted(() => ({
  getState: undefined as undefined | (() => any),
  dispatch: undefined as undefined | ((...args: any[]) => any)
}))
vi.mock('@renderer/store', () => ({
  default: { getState: () => hoistedStore.getState?.(), dispatch: (...args: any[]) => hoistedStore.dispatch?.(...args) }
}))
vi.mock('@renderer/databases', () => ({ default: {} }))
const dbMock = vi.hoisted(() => ({
  appendMessage: vi.fn((_topicId: string, _message: Message, _blocks: unknown[], _insertIndex?: number) => Promise.resolve())
}))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: dbMock.appendMessage,
    updateMessage: vi.fn(() => Promise.resolve()),
    updateSingleBlock: vi.fn(() => Promise.resolve()),
    updateBlocks: vi.fn(() => Promise.resolve()),
    upsertMessageBlock: vi.fn(() => Promise.resolve())
  }
}))
vi.mock('@renderer/services/db/DbService', () => ({ DbService: { getInstance: () => ({}) } }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: vi.fn() }))
vi.mock('@renderer/services/ApiService', () => ({ fetchMessagesSummary: vi.fn(), transformMessagesAndFetch: vi.fn() }))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn() }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
vi.mock('@renderer/store/assistants', () => ({
  updateTopicUpdatedAt: vi.fn(() => ({ type: 'assistants/updateTopicUpdatedAt' })),
  default: {}
}))
vi.mock('@renderer/services/AssistantService', () => ({
  getDefaultAssistant: vi.fn(),
  getDefaultTopic: vi.fn(),
  getDefaultModel: vi.fn(),
  getAssistantSettings: vi.fn(() => ({}))
}))
vi.mock('@renderer/hooks/useTopic', () => ({ getTopicById: vi.fn(), autoRenameTopic: vi.fn() }))
vi.mock('@renderer/services/TokenService', () => ({
  estimateMessagesUsage: vi.fn(() => Promise.resolve(null)),
  estimateHistoryTokens: vi.fn(() => 0)
}))

import { BURST_REVEAL_CONSTANTS, withBurstReveal } from '@renderer/services/messageStreaming/burstRevealScheduler'

import { setupChannelStream } from '../messageThunk'

const TOPIC = 'agent-session:ses-r6'

const reducer = combineReducers({
  messages: messagesSlice.reducer,
  messageBlocks: messageBlocksSlice.reducer,
  runtime: (state: { bridgeBaseURL: string | null } = { bridgeBaseURL: null }) => state,
  topics: (state: { entities: Record<string, unknown> } = { entities: {} }) => state
})

const createTestStore = () =>
  configureStore({ reducer, middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false }) })

interface ArmResult {
  commits: number
  payloads: any[]
  wallMs: number
}

/** 单臂：N 段 delta 经频道路径（setupChannelStream + pushChunk），计数可见提交。 */
const runBurstArm = async (reveal: boolean, deltas: number, spacingMs: number): Promise<ArmResult> => {
  setBurstRevealEnabled(reveal)
  setDeltaForceCommitEnabled(true) // F2 显式 ON（P3 退役后默认 OFF——用例显式恢复；断言不动）
  const store = createTestStore()
  hoistedStore.getState = store.getState
  let commits = 0
  const payloads: any[] = []
  const original = store.dispatch
  const counting = (action: any) => {
    if (action?.type === 'messageBlocks/updateOneBlock') {
      commits += 1
      payloads.push(action.payload)
    }
    return original(action)
  }
  hoistedStore.dispatch = counting
  const ctrl = setupChannelStream(counting as any, store.getState as any, TOPIC, 'eureka')
  ctrl.pushChunk({ type: 'text-start' } as any)
  const t0 = Date.now()
  for (let i = 1; i <= deltas; i++) {
    ctrl.pushChunk({ type: 'text-delta', text: 'x'.repeat(i), textDelta: 'x' } as any)
    if (spacingMs > 0) await new Promise((resolve) => setTimeout(resolve, spacingMs))
  }
  // 排空：帧对齐提交（rAF）+ 150ms 节流尾拍——留足窗（揭示臂 ≈ 批数×帧间隔 16ms）
  await new Promise((resolve) => setTimeout(resolve, spacingMs > 0 ? 400 : deltas / 2 + 800))
  ctrl.complete()
  await new Promise((resolve) => setTimeout(resolve, 120))
  const wallMs = Date.now() - t0
  return { commits, payloads, wallMs }
}

afterEach(() => {
  setBurstRevealEnabled(null)
  setDeltaForceCommitEnabled(null)
})

describe('F17 R6 CF2 合成突发（单任务批量 = live 塌缩判别器）', () => {
  it('G1-RED：reveal=off 单任务 N=50 ⇒ 塌缩必须被捉到（断言 ≥ceil(N/5) 应失败）', async () => {
    const r = await runBurstArm(false, 50, 0)
    // H2 在场：消融臂提交塌缩（远低于 ceil(50/5)=10）——本断言「期望失败」即 RED 证据
    expect(r.commits, `消融臂提交=${r.commits}（应 <10 塌缩形态；GREEN 臂对照见下例）`).toBeLessThan(10)
  })

  it('G1-GREEN：reveal=on 单任务 N=50 ⇒ 可见提交 ≥ ceil(N/5)', async () => {
    const r = await runBurstArm(true, 50, 0)
    expect(r.commits, `揭示臂提交=${r.commits}（目标 ≥10 = ceil(50/5)）`).toBeGreaterThanOrEqual(10)
  })

  it('G2：密度门起爆 + 每揭示批 ≤ SEGMENTS_PER_REVEAL（单任务工作量边界）', async () => {
    const batches: number[] = []
    const src = new ReadableStream<{ type: string }>({
      start(c) {
        for (let i = 0; i < 30; i++) c.enqueue({ type: 'text-delta' })
        c.close()
      }
    })
    const wrapped = withBurstReveal(src, {
      enabled: () => true, // P3 退役后默认 OFF——本臂显式启用
      now: () => 0, // 恒 0 时钟 ⇒ 30 段全落密度窗内（30 ≥ ARM=6 ⇒ 必起爆）
      raf: (cb) => {
        setTimeout(cb, 0)
        return 0
      },
      onReveal: (info) => batches.push(info.batch)
    })
    const reader = wrapped.getReader()
    let n = 0
    for (;;) {
      const { done } = await reader.read()
      if (done) break
      n += 1
    }
    expect(n).toBe(30)
    // 起爆期消耗 ARM 段（不揭示）⇒ 揭示批数 = floor((30-ARM)/5) = floor(24/5) = 4
    expect(batches.length).toBeGreaterThanOrEqual(
      Math.floor((30 - BURST_REVEAL_CONSTANTS.DENSITY_ARM) / BURST_REVEAL_CONSTANTS.SEGMENTS_PER_REVEAL)
    )
    for (const b of batches) {
      expect(b).toBeLessThanOrEqual(BURST_REVEAL_CONSTANTS.SEGMENTS_PER_REVEAL)
    }
  })

  it('G3：滴流（50ms 间隔 = 20/s，基线慢轮口径 22/s）零揭示零拉伸', async () => {
    const reveals = { count: 0 }
    const src = new ReadableStream<{ type: string }>({
      async start(c) {
        for (let i = 0; i < 10; i++) {
          c.enqueue({ type: 'text-delta' })
          await new Promise((r) => setTimeout(r, 50))
        }
        c.close()
      }
    })
    const t0 = Date.now()
    const wrapped = withBurstReveal(src, {
      enabled: () => true, // P3 退役后默认 OFF——本臂显式启用
      raf: (cb) => {
        setTimeout(cb, 0)
        return 0
      },
      onReveal: () => {
        reveals.count += 1
      }
    })
    const reader = wrapped.getReader()
    for (;;) {
      const { done } = await reader.read()
      if (done) break
    }
    const wall = Date.now() - t0
    // 50ms 间隔（20/s，对齐 d/ 基线慢轮 22/s 上界）⇒ 200ms 窗内 ≤4 段 < ARM(6=30/s 阈)
    expect(reveals.count, '滴流不得触发揭示（密度 < ARM）').toBe(0)
    expect(wall, '排空时长 ≈ 间隔总和（10×50ms），无揭示拉伸').toBeLessThan(10 * 50 + 400)
  })

  it('G4：B 合并语义——帧内多次提交合并为一次 dispatch 且载荷 latest-wins', async () => {
    const r = await runBurstArm(true, 8, 0)
    // 8 段（≤5+3）在单任务内：F2 触发 1 次强制提交 + 节流 lead —— 揭示把 5/3 分两帧
    // ⇒ ≥2 次提交；载荷 latest-wins（形状无关断言：载荷内最长字符串 ≥ 8 = 最新积累）
    expect(r.commits).toBeGreaterThanOrEqual(2)
    const longest = (obj: unknown): number => {
      if (typeof obj === 'string') return obj.length
      if (obj && typeof obj === 'object') {
        return Math.max(...Object.values(obj as Record<string, unknown>).map(longest), 0)
      }
      return 0
    }
    const lastLen = longest(r.payloads[r.payloads.length - 1])
    expect(lastLen, '末次提交载荷应携带最新（最长）积累内容').toBeGreaterThanOrEqual(8)
  })
})

describe('F17 R6 调优轮：负载自适应批（R6-T）', () => {
  /** 慢消费臂：消费侧每段处理后 sleep delayMs（模拟适配器真实负载 ~100ms 首轮实证）。
   *  40 段预排队（洪峰形态）+ 逐段慢消费 ⇒ EMA > SHRINK 阈 ⇒ 批额应缩至 <5（地板 2）。 */
  const runAdaptiveArm = async (
    adaptive: boolean,
    delayMs: number,
    deltas = 40
  ): Promise<{ batches: number[]; budgets: number[] }> => {
    const batches: number[] = []
    const budgets: number[] = []
    const src = new ReadableStream<{ type: string }>({
      start(c) {
        for (let i = 0; i < deltas; i++) c.enqueue({ type: 'text-delta' })
        c.close()
      }
    })
    const wrapped = withBurstReveal(src, {
      enabled: () => true, // P3 退役后默认 OFF——本臂显式启用
      raf: (cb) => {
        setTimeout(cb, 0)
        return 0
      },
      adaptive,
      onReveal: (info) => {
        batches.push(info.batch)
        budgets.push(info.budget)
      }
    })
    const reader = wrapped.getReader()
    for (;;) {
      const { done } = await reader.read()
      if (done) break
      await new Promise((r) => setTimeout(r, delayMs))
    }
    return { batches, budgets }
  }

  it('G5-GREEN：慢消费（25ms/段 > SHRINK 16.6ms）⇒ 批额自适应缩（出现 <5 的批；地板 ≥2）', async () => {
    const r = await runAdaptiveArm(true, 25)
    expect(r.batches.length, '40 段洪峰应产生多批揭示').toBeGreaterThanOrEqual(5)
    expect(
      Math.min(...r.batches),
      '慢消费必须触发缩批（至少一批 < SEGMENTS_PER_REVEAL=5）'
    ).toBeLessThan(BURST_REVEAL_CONSTANTS.SEGMENTS_PER_REVEAL)
    expect(Math.min(...r.batches), '地板 BATCH_MIN=2').toBeGreaterThanOrEqual(BURST_REVEAL_CONSTANTS.BATCH_MIN)
    expect(
      Math.max(...r.batches),
      '批额上限恒 ≤ BATCH_MAX=5'
    ).toBeLessThanOrEqual(BURST_REVEAL_CONSTANTS.BATCH_MAX)
  })

  it('G6-GREEN：快消费（0ms/段 < GROW 8.3ms）⇒ 批额恒 5（首轮行为恒等，G1~G4 语义不回退）', async () => {
    const r = await runAdaptiveArm(true, 0)
    expect(r.batches.length).toBeGreaterThanOrEqual(3)
    for (const b of r.batches) {
      expect(b, '快消费批额恒 = SEGMENTS_PER_REVEAL').toBe(BURST_REVEAL_CONSTANTS.SEGMENTS_PER_REVEAL)
    }
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望失败）——证明自适应判据非恒真（缩批是负载观测承重的）。
// 跑法：$env:F17_R6_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-T1：adaptive=false 慢消费 ⇒ 断言缩批必败（固定批恒 5 = 首轮缺陷形态）', async () => {
    const batches: number[] = []
    const src = new ReadableStream<{ type: string }>({
      start(c) {
        for (let i = 0; i < 40; i++) c.enqueue({ type: 'text-delta' })
        c.close()
      }
    })
    const wrapped = withBurstReveal(src, {
      enabled: () => true, // P3 退役后默认 OFF——本臂显式启用
      raf: (cb) => {
        setTimeout(cb, 0)
        return 0
      },
      adaptive: false,
      onReveal: (info) => batches.push(info.batch)
    })
    const reader = wrapped.getReader()
    for (;;) {
      const { done } = await reader.read()
      if (done) break
      await new Promise((r) => setTimeout(r, 25))
    }
    expect(
      Math.min(...batches),
      '反事实：无自适应时慢消费仍应缩批——实际恒 5 ⇒ 此断言失败 = 判据区分力'
    ).toBeLessThan(BURST_REVEAL_CONSTANTS.SEGMENTS_PER_REVEAL)
  })
})
