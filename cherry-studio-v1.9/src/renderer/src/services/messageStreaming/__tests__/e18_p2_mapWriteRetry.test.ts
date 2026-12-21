// E18-A3【T9-I.2】P2/R3-1：kernel_message_map 写失败 → 流尾 flush 补偿重试一次
//（通道A 红先证用例）
//
// 变更档：.trae/documents/20260929_模块0_E18投影层同物归并.md（第三章 A3）。
// 取证卷：evidence/T9I/i1_recon.md §三 S8（fire-and-forget 暴露窗口）+ §四 R3-1。
//
// 手法库：#4/#5（故障注入按消费方契约——map put 首次 reject 为确定性注入，非概率
//   sleep；BlockManager / reducer / 别名机制全真身，mock 面仅 databases）。
// 观测面：①kernel_message_map mock put 调用序列（计数=写/重试波形）②mapRows 行集
//   （最终一致面）③真 Redux store（rekey 本地状态不受 map 写失败影响——本地自洽）。
// 基线：期望终态 = 对账收口分支（c）——map（第二证据源）在流尾窗口内与 rekey 终态
//   一致；旧码 = fire-and-forget 失败即弃（catch 仅 warn，BlockManager.ts:235-239）。
// 窗口常量：重试排空 vi.waitFor 1500ms——标定算式 = 节流底噪 500ms（messageThunk
//   throttledBlockUpdate / AgentMessageDataSource persister 同款 lodash throttle 500ms，
//   i1_recon §四通道A A3 同式）×3 安全系数 = 1.5s；put mock 为微任务级 settle，
//   1.5s 为宽松上界。宏任务屏障 setTimeout(0) = 确定性微任务排空（put reject
//   settle → catch 入队在全部微任务链内完成），非概率等待。
//
// 红先证（I8）：旧码（R3-1 未落地）map put reject 后无重试 → mapRows 恒空 →
//   waitFor 超时 FAIL（对账桥读侧去重失效 → uuid+round 双显暴露窗口实证，
//   指向 BlockManager.ts:229-239 writeKernelMessageMap fire-and-forget）。

import { configureStore } from '@reduxjs/toolkit'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import messageBlocksReducer from '@renderer/store/messageBlock'
import newMessagesReducer from '@renderer/store/newMessage'

// ---- mock 面（最小：仅 databases——BlockManager 其余依赖全真身） ----

const hoisted = vi.hoisted(() => {
  const mapRows = new Map<string, any>()
  const putCalls: Array<Record<string, any>> = []
  // state 对象承载可变开关：TS CFA 会把裸 let 捕获进对象字面量的属性窄化为
  // 赋值点字面量（TS2367/TS2322 根因），对象属性赋值不触发窄化。
  const state: { failMode: 'first' | 'always' | 'none' } = { failMode: 'none' }
  return { mapRows, putCalls, state }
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
        hoisted.putCalls.push(row)
        if (hoisted.state.failMode === 'always') throw new Error('injected map put failure (E18-A3 persistent)')
        if (hoisted.state.failMode === 'first' && hoisted.putCalls.length === 1) {
          throw new Error('injected map put failure (E18-A3 transient)')
        }
        hoisted.mapRows.set(row.cherryMessageId, row)
      }),
      get: vi.fn(async (id: string) => hoisted.mapRows.get(id))
    }
  }
}))

// writeKernelMessageMap 动态 import AgentMessageDataSource → 顶部 import 真身
// @renderer/store（全 reducer 链）；不 mock 则 dynamic import 拉真身链失败，
// put 永不发出（红侧首轮实测 putCalls=0 的测试自身缺陷，已修正——AGENTS.md §4.8）。
vi.mock('@renderer/store', () => ({
  default: {
    getState: vi.fn(() => testStore?.getState() ?? {}),
    dispatch: vi.fn((a: any) => testStore?.dispatch(a))
  }
}))

import { BlockManager } from '@renderer/services/messageStreaming/BlockManager'
import { newMessagesActions } from '@renderer/store/newMessage'
import { upsertOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockType } from '@renderer/types/newMessage'
import { createAssistantMessage } from '@renderer/utils/messageUtils/create'

const TOPIC = 'agent-session:ses_e18a3fixtures'
const AGENT_ID = 'agent-eureka'
const RECORD_ID = 'msg_e18a3assistant'
const ROUND_ID = `round_${RECORD_ID}`
const LIVE_ID = 'test-uuid-e18a3live'

let testStore: ReturnType<typeof makeStore> | undefined

function makeStore() {
  return configureStore({
    reducer: {
      messages: newMessagesReducer,
      messageBlocks: messageBlocksReducer
    } as any
  })
}

function makeBlockManager() {
  testStore = testStore ?? makeStore()
  const dispatch = testStore.dispatch.bind(testStore)
  const getState = testStore.getState.bind(testStore)
  const assistantMessage = { ...createAssistantMessage(AGENT_ID, TOPIC), id: LIVE_ID }
  dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: assistantMessage }))
  dispatch(
    upsertOneBlock({
      id: 'blk-e18a3-text',
      messageId: LIVE_ID,
      type: MessageBlockType.MAIN_TEXT,
      content: '',
      createdAt: new Date().toISOString()
    } as any)
  )
  const bm = new BlockManager({
    dispatch,
    getState,
    saveUpdatedBlockToDB: vi.fn(async () => {}),
    saveUpdatesToDB: vi.fn(async () => {}),
    assistantMsgId: LIVE_ID,
    topicId: TOPIC,
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn()
  })
  return { bm, getState }
}

/** 驱动 rekey（观测帧 + 首块处理入口同步执行）。 */
function driveRekey(bm: BlockManager) {
  expect(
    bm.observeChunk({
      type: 'raw',
      rawValue: { type: 'message.updated', recordId: RECORD_ID, role: 'assistant' }
    })
  ).toBe('pass')
  bm.smartBlockUpdate('blk-e18a3-text', { content: 'e18-a3' }, MessageBlockType.MAIN_TEXT)
}

/** 宏任务屏障：确定性排空 put reject settle → catch 入队的微任务链。 */
const drainMicrotasks = () => new Promise<void>((resolve) => setTimeout(resolve, 0))

/**
 * 首写锚：等待首次 put 发出并 settle（writeKernelMessageMap 为 dynamic import——
 * 首次加载晚于单个宏任务，drainMicrotasks 不足，红侧二轮实测；A-3b 先例同以
 * waitFor 捕动态加载后的落库。确定性事件等待——put 必然发出（rekey 已发生），
 * 等待上限 500ms = dynamic import 首载宽上界，非概率重试）。
 */
const waitForFirstPut = () =>
  vi.waitFor(
    () => {
      expect(hoisted.putCalls.length).toBeGreaterThanOrEqual(1)
    },
    { timeout: 500, interval: 10 }
  )

beforeEach(() => {
  hoisted.mapRows.clear()
  hoisted.putCalls.length = 0
  hoisted.state.failMode = 'none'
  testStore = undefined
})

describe('E18-A3 P2/R3-1：map 写瞬时失败 → 流尾 flush 重试一次收敛（对账收口）', () => {
  it('put 首次 reject → flushPendingRekey 补偿重试 → map 最终一致且恰重试一次', async () => {
    hoisted.state.failMode = 'first'
    const { bm, getState } = makeBlockManager()

    driveRekey(bm)

    // 本地状态自洽锚：rekey 同步完成（map 写失败不回滚本地——设计语义）
    expect(getState().messages.entities[ROUND_ID]).toBeDefined()
    expect(getState().messages.entities[LIVE_ID]).toBeUndefined()

    await waitForFirstPut()
    await drainMicrotasks() // put reject settle → catch 入队（微任务链排空）
    // 注入生效锚：首写已发出且失败（旧码在此即终局——无重试）
    expect(hoisted.putCalls).toHaveLength(1)

    // 流尾 flush（setupChannelStream.complete() 同一调用点）
    bm.flushPendingRekey()

    // 窗口化断言（N=1500ms，标定见文件头注）：map 最终一致
    await vi.waitFor(
      () => {
        expect(hoisted.mapRows.get(LIVE_ID)).toMatchObject({
          cherryMessageId: LIVE_ID,
          kernelMessageId: RECORD_ID,
          roundMessageId: ROUND_ID,
          topicId: TOPIC
        })
      },
      { timeout: 1500, interval: 20 }
    )
    // 「至多重试一次」上限钉定：成功后不得再写
    expect(hoisted.putCalls).toHaveLength(2)
  })

  it('重试仍失败 → warn 保留（fire-and-forget 收窄为至多一次，不无限重试不阻塞）', async () => {
    hoisted.state.failMode = 'always'
    const { bm } = makeBlockManager()

    driveRekey(bm)
    await waitForFirstPut()
    await drainMicrotasks()
    expect(hoisted.putCalls).toHaveLength(1)

    bm.flushPendingRekey()
    // 重试恰一次（promise 链排空后计数；旧码无重试 → 恒 1 → FAIL 即红形态）
    await vi.waitFor(
      () => {
        expect(hoisted.putCalls).toHaveLength(2)
      },
      { timeout: 500, interval: 10 }
    )
    expect(hoisted.mapRows.size).toBe(0)

    // 幂等锚：再次 flush 不触发第三次写（结构性断言，无时间窗）
    bm.flushPendingRekey()
    await drainMicrotasks()
    expect(hoisted.putCalls).toHaveLength(2)
  })

  it('map 写成功路径零劣化：无失败时 flush 不产生额外写', async () => {
    const { bm } = makeBlockManager()
    driveRekey(bm)
    await waitForFirstPut()
    await drainMicrotasks()
    expect(hoisted.mapRows.get(LIVE_ID)?.roundMessageId).toBe(ROUND_ID)

    bm.flushPendingRekey()
    await drainMicrotasks()
    expect(hoisted.putCalls).toHaveLength(1) // 恰首写一次，无多余重试
  })
})
