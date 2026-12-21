/**
 * F19 R4a（2026-10-06）：嵌套补产帧的**逐会话（topic）作用域幂等**。
 *
 * 变更档：.trae/documents/20261006_模块0_F19R4嵌套呈现三缺口.md
 * 病理（e8nest）：L1 视图打开需补产 L2 块（订阅补产），但重开视图 = 新 assistant 消息
 * ⇒ 既有 `findBlockIdByKey`（只扫当前 assistantMsgId）不命中旧块 ⇒ restored 帧重复走建块
 * 路径：块 id 虽确定性（blk_subagent_<child>，Dexie put 同键覆盖不增行），但**消息引用
 * 重复附着**（同 child 引用数 >1）+ 每次打开冷建 assistant 消息（"重复事件不重登/不重块"违反）。
 *
 * 判据（观测 = 消息→块引用链，复现真实 BlockManager attach 语义；块 id 为确定性键）：
 * - T1：同一 topic 内已存在同 childSessionId 的 SUBAGENT 引用（跨 messageId）⇒ restored 帧
 *   skip 建块/附着（引用数保持 1）——旧实现第二个 callbacks（新 assistant 消息）再附着 ⇒ 引用 2（RED）；
 * - T2：live 帧不受该检查影响（语义不变，钉住边界）；
 * - T3：逐会话作用域隔离——异 topic 同 child 的 restored 帧照常附着（不跨会话误杀）。
 *
 * 测试环境 = renderer project（alias mock 同款）。
 */
import { describe, expect, it, vi } from 'vitest'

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
  default: { message_blocks: { put: vi.fn().mockResolvedValue(undefined), bulkPut: vi.fn(), update: vi.fn() } }
}))

import { createSubagentCallbacks } from '../subagentCallbacks'

const TOPIC_T = 'agent-session:session_L1'
const TOPIC_OTHER = 'agent-session:session_Z'

interface Harness {
  entities: Record<string, Record<string, unknown>>
  messages: Record<string, { topicId?: string; blocks: string[] }>
  mk: (assistantMsgId: string, topicId: string) => ReturnType<typeof createSubagentCallbacks>
}

const createHarness = (): Harness => {
  const entities: Record<string, Record<string, unknown>> = {}
  const messages: Record<string, { topicId?: string; blocks: string[] }> = {}
  const mk = (assistantMsgId: string, topicId: string) => {
    // 复现真实 attach 语义：块进 entities（id 键）+ 消息 blocks 追加引用
    const handleBlockTransition = vi.fn(async (newBlock: { id: string; messageId: string }) => {
      entities[newBlock.id] = { ...(newBlock as unknown as Record<string, unknown>) }
      const msg = messages[newBlock.messageId]
      if (msg) msg.blocks.push(newBlock.id)
    })
    const smartBlockUpdate = vi.fn((id: string, changes: Record<string, unknown>) => {
      entities[id] = { ...(entities[id] as object), ...changes, id }
    })
    return createSubagentCallbacks({
      blockManager: {
        hasInitialPlaceholder: false,
        initialPlaceholderBlockId: null,
        handleBlockTransition,
        smartBlockUpdate
      } as never,
      assistantMsgId,
      topicId,
      getState: () => ({ messageBlocks: { entities }, messages: { entities: messages } }) as never
    })
  }
  return { entities, messages, mk }
}

const restoredStart = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  restored: true,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'session_parent',
  task: '嵌套任务 (@eureka subagent)'
})

const liveStart = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'session_parent',
  task: '嵌套任务 (@eureka subagent)'
})

/** 消息→块引用计数（同 child 全消息引用链） */
const refsForChild = (h: Harness, childSessionId: string): number => {
  let n = 0
  for (const msg of Object.values(h.messages)) {
    for (const bid of msg.blocks) {
      if (h.entities[bid]?.childSessionId === childSessionId) n += 1
    }
  }
  return n
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

describe('F19 R4a：restored 帧逐会话（topic）作用域幂等', () => {
  it('T1 红→绿：跨 assistant 消息（重开视图）的 restored 帧 ⇒ 同 topic 同 child 引用保持 1', async () => {
    const h = createHarness()
    h.messages['msg-1'] = { topicId: TOPIC_T, blocks: [] }
    h.messages['msg-2'] = { topicId: TOPIC_T, blocks: [] }

    const cb1 = h.mk('msg-1', TOPIC_T)
    cb1.onRawData(restoredStart('ses_L2'))
    await flush()
    expect(refsForChild(h, 'ses_L2'), '首次补产附着').toBe(1)

    // 重开视图（新 assistant 消息、同 topic）——旧实现按 messageId 去重不命中 ⇒ 二次附着（RED）
    const cb2 = h.mk('msg-2', TOPIC_T)
    cb2.onRawData(restoredStart('ses_L2'))
    await flush()

    expect(refsForChild(h, 'ses_L2'), 'T1：同 topic 重开不重复附着').toBe(1)
    // 确定性块 id（blk_subagent_<child>）恒一把（防双源漂移回归）
    expect(h.messages['msg-2'].blocks).toHaveLength(0)
  })

  it('T2 边界：live 帧不走逐会话检查（逐消息幂等语义不变，非重复建块职责在 DataSource 去重）', async () => {
    const h = createHarness()
    h.messages['msg-1'] = { topicId: TOPIC_T, blocks: [] }
    h.messages['msg-2'] = { topicId: TOPIC_T, blocks: [] }

    const cb1 = h.mk('msg-1', TOPIC_T)
    cb1.onRawData(liveStart('ses_live_x'))
    await flush()
    const cb2 = h.mk('msg-2', TOPIC_T)
    cb2.onRawData(liveStart('ses_live_x'))
    await flush()

    // live 语义未变：跨消息 live 帧仍各自附着（渲染期 R1 胜者去重收口）——钉住边界防过度拦截
    expect(refsForChild(h, 'ses_live_x')).toBe(2)
  })

  it('T3 隔离：异 topic 同 child 的 restored 帧不受同 child 他 topic 引用影响（逐会话作用域）', async () => {
    const h = createHarness()
    h.messages['msg-1'] = { topicId: TOPIC_T, blocks: [] }
    h.messages['msg-3'] = { topicId: TOPIC_OTHER, blocks: [] }

    const cb1 = h.mk('msg-1', TOPIC_T)
    cb1.onRawData(restoredStart('ses_L2z'))
    await flush()
    const cb3 = h.mk('msg-3', TOPIC_OTHER)
    cb3.onRawData(restoredStart('ses_L2z'))
    await flush()

    expect(refsForChild(h, 'ses_L2z'), 'T3：逐会话作用域——他 topic 引用不误杀本 topic 补产').toBe(2)
    expect(h.messages['msg-3'].blocks).toHaveLength(1)
  })
})
