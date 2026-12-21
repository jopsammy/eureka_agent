/**
 * F21 R13-C 案3（2026-10-11）：restored 补产帧的逐会话幂等守卫——UPC rekey 后
 * 「块 messageId 悬空」形态的红先证用例。
 *
 * 变更档：.trae/documents/20261011_模块8_R13C_委派双渲染.md（§1.3 主因）。
 * 现场实证（会话 session_1791654234141_t185ukkd8）：
 *   - live 建块时块 messageId = live stub uuid（如 008b8dfc…）；
 *   - UPC rekey（messageThunk/BlockManager → newMessage.rekeyMessage）把 stub 实体移除
 *     并换为 round_msg_*；块字段 messageId 未随某（本批外）路径同步 ⇒ 悬空键；
 *   - restored 补产帧到达时，旧守卫 hasRestoredBlockInTopic 以 messages[block.messageId]
 *     解析 topic ⇒ 恒 undefined ⇒ fail-open=false ⇒ 重复建块 + 向新建 carrier 消息
 *     重复附着 ⇒ 同一 childSessionId 跨两条消息双渲染（人类「上面一条、下面一条」）。
 *
 * 本用例钉定罪据链的最小复现：stub 实体被 rekey 移除、块 messageId 悬空、同 topic
 * 另一消息（round）仍引用该块 ⇒ restored 帧必须 skip（引用数保持 1）。
 *
 * 预期：修前 RED（refs=2 + carrier 被附着）；修复（topic 引用面扫描）后 GREEN。
 * 红线对照：非同名 child 的 restored 帧、异 topic 同 child 帧不受影响（隔离护栏）。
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

const TOPIC_T = 'agent-session:session_R13C_parent'
const TOPIC_OTHER = 'agent-session:session_R13C_other'

interface MsgRow {
  topicId?: string
  blocks: string[]
}

interface Harness {
  entities: Record<string, Record<string, unknown>>
  messages: Record<string, MsgRow>
  messageIdsByTopic: Record<string, string[]>
  mk: (assistantMsgId: string, topicId: string) => ReturnType<typeof createSubagentCallbacks>
}

const createHarness = (): Harness => {
  const entities: Record<string, Record<string, unknown>> = {}
  const messages: Record<string, MsgRow> = {}
  const messageIdsByTopic: Record<string, string[]> = {}
  const mk = (assistantMsgId: string, topicId: string) => {
    const handleBlockTransition = vi.fn(async (newBlock: { id: string; messageId: string }) => {
      entities[newBlock.id] = { ...(newBlock as unknown as Record<string, unknown>) }
      const msg = messages[newBlock.messageId]
      if (msg && !msg.blocks.includes(newBlock.id)) msg.blocks.push(newBlock.id)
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
      getState: () =>
        ({
          messageBlocks: { entities },
          messages: { entities: messages, messageIdsByTopic }
        }) as never
    })
  }
  return { entities, messages, messageIdsByTopic, mk }
}

const liveStart = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  subagent: { name: 'general', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'session_R13C_parent',
  task: 'R13C 任务 (@general subagent)'
})

const restoredStart = (childSessionId: string) => ({
  ...liveStart(childSessionId),
  restored: true
})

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

/** 复现 UPC rekey 形态：stub 实体移除、round 实体接管其 blocks；块 messageId 成悬空键。 */
const simulateUpcRekey = (h: Harness, topicId: string, stubId: string, roundId: string): void => {
  const stub = h.messages[stubId]
  h.messages[roundId] = { topicId, blocks: [...(stub?.blocks ?? [])] }
  delete h.messages[stubId]
  h.messageIdsByTopic[topicId] = (h.messageIdsByTopic[topicId] ?? []).map((id) => (id === stubId ? roundId : id))
}

describe('F21 R13-C：restored 补产帧不得因块 messageId 悬空（UPC rekey 后）重复建块', () => {
  it('T1【红→绿】live 建块 → stub 被 rekey 移除（块 messageId 悬空）→ restored 帧 ⇒ 引用数保持 1、carrier 不附着', async () => {
    const h = createHarness()
    h.messages['stub-live'] = { topicId: TOPIC_T, blocks: [] }
    h.messageIdsByTopic[TOPIC_T] = ['stub-live']

    const cb1 = h.mk('stub-live', TOPIC_T)
    cb1.onRawData(liveStart('ses_R13C_C1'))
    await flush()
    expect(refsForChild(h, 'ses_R13C_C1'), 'live 首次附着').toBe(1)

    // UPC rekey：stub → round；块实体保留（messageId 仍指已移除的 stub-live —— 生产实证形态）
    simulateUpcRekey(h, TOPIC_T, 'stub-live', 'round_msg_R13C')
    expect(h.messages['stub-live'], 'stub 实体已被 rekey 移除').toBeUndefined()
    expect(h.entities['blk_subagent_ses_R13C_C1']?.messageId, '块 messageId 悬空（生产同构）').toBe('stub-live')

    // 视图订阅补产：新 carrier 消息（R12B 补产展示流物化形态）+ restored 帧
    h.messages['restored-carrier'] = { topicId: TOPIC_T, blocks: [] }
    h.messageIdsByTopic[TOPIC_T] = [...h.messageIdsByTopic[TOPIC_T], 'restored-carrier']
    const cb2 = h.mk('restored-carrier', TOPIC_T)
    cb2.onRawData(restoredStart('ses_R13C_C1'))
    await flush()

    expect(refsForChild(h, 'ses_R13C_C1'), 'T1：悬空 messageId 不得使守卫漏判（引用唯一）').toBe(1)
    expect(h.messages['restored-carrier'].blocks, 'T1：carrier 不得重复附着').toHaveLength(0)
  })

  it('T2【隔离护栏·非恒真】异 topic 同 child 的 restored 帧照常附着（逐会话作用域不误杀）', async () => {
    const h = createHarness()
    h.messages['stub-live'] = { topicId: TOPIC_T, blocks: [] }
    h.messageIdsByTopic[TOPIC_T] = ['stub-live']
    const cb1 = h.mk('stub-live', TOPIC_T)
    cb1.onRawData(liveStart('ses_R13C_C2'))
    await flush()
    simulateUpcRekey(h, TOPIC_T, 'stub-live', 'round_msg_R13C')

    h.messages['other-msg'] = { topicId: TOPIC_OTHER, blocks: [] }
    h.messageIdsByTopic[TOPIC_OTHER] = ['other-msg']
    const cbOther = h.mk('other-msg', TOPIC_OTHER)
    cbOther.onRawData(restoredStart('ses_R13C_C2'))
    await flush()

    expect(refsForChild(h, 'ses_R13C_C2'), 'T2：异 topic 引用不误杀（隔离作用域保持）').toBe(2)
    expect(h.messages['other-msg'].blocks).toHaveLength(1)
  })

  it('T3【负例·非恒真】同 topic 无该 child 引用时 restored 帧照常建块（不误伤首建）', async () => {
    const h = createHarness()
    h.messages['carrier-new'] = { topicId: TOPIC_T, blocks: [] }
    h.messageIdsByTopic[TOPIC_T] = ['carrier-new']

    const cb = h.mk('carrier-new', TOPIC_T)
    cb.onRawData(restoredStart('ses_R13C_C3'))
    await flush()

    expect(refsForChild(h, 'ses_R13C_C3'), 'T3：首建照常').toBe(1)
    expect(h.messages['carrier-new'].blocks).toHaveLength(1)
  })
})
