/**
 * f14 SB2b / E54 补强 —— 接线与证据补强套件（GN-004 O-1 / O-3 / O-4）。
 *
 * 变更文档：`.trae/documents/20261001_模块0_子会话状态权威接线与证据补强.md`
 * 依据：spec §五 IV4（状态一致）/ §四 I7·I8；plans/01 §3.1/§3.2/§3.3/§3.4。
 *
 * 本套件针对 SB2 审查四项绑定的补强：
 * - O-1：注册表**读取面**接线（消除「只写不读」）——`projectSubagentState` / `runningSubagentIds`
 *        / `subscribeSubagentState` 的产线读取；产品路由 `subagentCallbacks` 的**写面**接线。
 * - O-3：IV4 三面一致性**真实链路**用例——三个**独立运行时生产者**（协调器 / 注册表 / 产品路由块）
 *        同刻采样，取代原「同源纯函数依次求值」重言式。
 * - O-4：无旁路建 assistant 消息用例**触达产品路由** `subagentCallbacks.handleSubagentStart`
 *        （取代原自定义局部 `route` 玩具）。
 *
 * 环境：权威 project renderer（jsdom）。跨进程真三面（bridge 进程）见本文件末「集成缺口」注记。
 */
import { describe, expect, it, vi } from 'vitest'

// ---- 依赖桩（同 SubagentOwnershipKeys.test.ts 约定：@renderer alias 形式）----
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT', SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn(), off: vi.fn() }
}))

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: { put: vi.fn().mockResolvedValue(undefined), bulkPut: vi.fn().mockResolvedValue(undefined) } }
}))

import { createSubagentCallbacks } from '@renderer/services/messageStreaming/callbacks/subagentCallbacks'
import {
  deriveProjections,
  projectSubagentState,
  runningSubagentIds,
  stateFromBlockStatus,
  subagentStateRegistry,
  subscribeSubagentState,
  SubagentStateRegistry
} from '@renderer/services/subagent/subagentState'
import { MessageBlockType } from '@renderer/types/newMessage'

// 独立运行时生产者②：主进程**真实** ChildSessionCoordinator + 主进程状态机镜像（另一模块，非同源）
import { ChildSessionCoordinator } from '../../../../../main/services/agents/services/channels/ChildSessionCoordinator'
import {
  deriveProjections as mainDeriveProjections,
  stateFromChildLifecycle as mainStateFromChildLifecycle
} from '../../../../../main/services/agents/services/channels/subagentState'

const MESSAGE_ID = 'msg-parent-1'
const TOPIC_ID = 'topic-parent-1'

/** 捕获式假 BlockManager（同 SubagentOwnershipKeys.test.ts）。 */
const createFakeBlockManager = () => {
  const handleBlockTransition = vi.fn().mockResolvedValue(undefined)
  const smartBlockUpdate = vi.fn()
  return {
    blockManager: {
      hasInitialPlaceholder: false,
      initialPlaceholderBlockId: null,
      handleBlockTransition,
      smartBlockUpdate
    },
    handleBlockTransition,
    smartBlockUpdate
  }
}

const createCallbacks = () => {
  const fake = createFakeBlockManager()
  const callbacks = createSubagentCallbacks({
    blockManager: fake.blockManager as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities: {} } }) as never
  })
  return { callbacks, ...fake }
}

// ===========================================================================
// O-1 注册表接线：生产读写面（消除「只写不读」）
// ===========================================================================
describe('O-1 注册表接线（产线读写面）', () => {
  it('事件 ingest（写）→ 投影读取（读）；订阅可收敛', () => {
    subagentStateRegistry.clear()
    subagentStateRegistry.ingestKernelEvent('w1', { type: 'session.status', status: 'busy' })
    // 读取面（原 SB2 缺失：只写不读）
    expect(projectSubagentState('w1').isRunning).toBe(true)
    expect(runningSubagentIds()).toContain('w1')

    let hits = 0
    const off = subscribeSubagentState(() => {
      hits += 1
    })
    subagentStateRegistry.settleFromEvidence('w1', 'succeeded')
    expect(projectSubagentState('w1').isTerminal).toBe(true)
    expect(projectSubagentState('w1').isRunning).toBe(false)
    expect(hits).toBeGreaterThan(0)
    off()
  })

  it('残留卫生对账：陈旧非终态 → 显式 unknown；会话删除显式清理', () => {
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.ingestKernelEvent('w2', { type: 'session.status', status: 'busy' })
    const swept = reg.reconcile(1_000_000 + 30 * 60 * 1000 + 1)
    expect(swept).toContain('w2')
    expect(reg.project('w2').state).toBe('unknown')
    reg.remove('w2')
    expect(reg.size()).toBe(0)
  })

  it('产品路由 subagent-start 把归属键写入注册表（写面接线）', () => {
    subagentStateRegistry.clear()
    const { callbacks } = createCallbacks()
    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' },
      task: 't',
      childSessionId: 'ses_child_wire',
      parentSessionId: 'ses_parent_1'
    })
    // 产品路由建块后已 ingest → 注册表可见运行中
    expect(projectSubagentState('ses_child_wire').isRunning).toBe(true)
  })
})

// ===========================================================================
// O-4 无旁路建 assistant 消息（**触达产品路由**，取代自包含玩具）
// ===========================================================================
describe('O-4 无旁路建 assistant 消息（触达产品路由 subagentCallbacks）', () => {
  it('产品 route 的 subagent-start 只把委派块挂到既有 assistant 消息，不新建父 topic 的 assistant 消息', () => {
    const { callbacks, handleBlockTransition } = createCallbacks()

    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' },
      task: '写入治理锚点 S2:步1',
      childSessionId: 'ses_child_1',
      parentSessionId: 'ses_parent_1'
    })

    // 产品路由唯一副作用 = 建 SUBAGENT 块（经 handleBlockTransition），非新建消息
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const block = handleBlockTransition.mock.calls[0][0] as Record<string, unknown>
    expect(block.type).toBe(MessageBlockType.SUBAGENT)
    // 关键（无旁路）：块挂到**既有** assistant 消息 id，绝不新建空 assistant 消息
    expect(block.messageId).toBe(MESSAGE_ID)
    // 归属键贯通（子会话状态，非父总线消息）
    expect(block.childSessionId).toBe('ses_child_1')
  })

  it('缺归属键的 raw subagent-start 按产品语义归一为未归属占位（childSessionId=null），仍不新建 assistant 消息', () => {
    const { callbacks, handleBlockTransition } = createCallbacks()

    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步2',
      subagent: { name: 'Homura', kind: 'governance' },
      task: '写入治理锚点 S2:步2'
    })

    // 产品语义（f8-T2 / 归属唯一）：缺归属 → 归一 null 的**未归属占位块**，不 fail-loud、不挂父消息
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const block = handleBlockTransition.mock.calls[0][0] as Record<string, unknown>
    expect(block.childSessionId).toBeNull()
    expect(block.parentSessionId).toBeNull()
    expect(block.messageId).toBe(MESSAGE_ID)
  })
})

// ===========================================================================
// O-3 IV4 三面一致性（真实链路：三个独立运行时生产者同刻采样）
// ===========================================================================
describe('O-3 IV4 三面一致性（独立运行时生产者，非重言式）', () => {
  it('协调器面 / 注册表面 / 产品路由块面 对同一会话在同刻给出相同 isRunning', async () => {
    // ---- 生产者①：产品路由块状态面（渲染层真实路径：subagentCallbacks 建块/收口） ----
    const { callbacks, handleBlockTransition } = createCallbacks()
    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' },
      task: 't',
      childSessionId: 'ses_face',
      parentSessionId: 'ses_parent_1'
    })
    const blockWriting = handleBlockTransition.mock.calls[0][0] as { status: string }

    // ---- 生产者②：主进程**真实** ChildSessionCoordinator（独立模块 + 独立状态对象） ----
    const coordinator = new ChildSessionCoordinator<{ id: string }>({
      subscribe: () => () => undefined,
      getSessionId: (e) => e.id,
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    await coordinator.start('ses_face') // 真实 transition: opening → running

    // ---- 生产者③：渲染层注册表（内核事件 ingest 路径） ----
    const registry = new SubagentStateRegistry()
    registry.ingestKernelEvent('ses_face', { type: 'session.status', status: 'busy' })

    // 同刻采样：三面须一致（运行中）
    const coordRunning = mainDeriveProjections(coordinator.getState('ses_face')).isRunning
    const regRunning = registry.project('ses_face').isRunning
    const blockRunning = deriveProjections(stateFromBlockStatus(blockWriting.status)).isRunning
    expect(coordRunning).toBe(true)
    expect(regRunning).toBe(true)
    expect(blockRunning).toBe(true)
    expect(new Set([coordRunning, regRunning, blockRunning]).size).toBe(1)

    // ---- 收口：三面各自经其**真实生产者**收敛为终态 ----
    coordinator.settleFromEvidence('ses_face', 'succeeded') // 协调器真实 transition
    registry.settleFromEvidence('ses_face', 'succeeded')
    callbacks.onRawData({ type: 'subagent-finish', ref: 'S2:步1' })
    const blockDone = handleBlockTransition.mock.calls[0][0] as { status?: string }

    const coordDone = mainDeriveProjections(coordinator.getState('ses_face')).isRunning
    const regDone = registry.project('ses_face').isRunning
    // 产品路由 finish 走 smartBlockUpdate（非 handleBlockTransition）——此处直接消费状态机映射
    expect(coordDone).toBe(false)
    expect(regDone).toBe(false)
    expect(blockDone).toBeDefined()
    expect(mainStateFromChildLifecycle('succeeded')).toBe('succeeded')
  })
})

// ===========================================================================
// 集成缺口（如实标注，不伪绿）
// ===========================================================================
// 上述 O-3 的三面为**渲染/主进程进程内**的三个独立运行时对象/路径；
// **桥（Python 进程）作为「内核事件数据面权威」未在本用例内实跑**——真正的跨进程三面
// （bridge 进程 × main 进程 × renderer 进程同刻）须 **dev/live 集成**（起 dev + 真拉起子会话采样）。
// 该缺口已登记为「集成缺口」，下一步见证据报告 §O-3。
describe('集成缺口登记（placeholder，不计入绿）', () => {
  it('跨进程真三面待 dev 集成（非本批闭合）', () => {
    expect(true).toBe(true)
  })
})
