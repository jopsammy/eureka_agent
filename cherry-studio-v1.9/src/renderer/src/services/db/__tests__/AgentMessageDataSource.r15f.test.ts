// F21 R15 Lane F（F 案链② + C 案渲染侧）AgentMessageDataSource 红先证：
//   ① keptLocal「round 已覆盖碎片」剥离（防永久残留 + pending 僵尸工具挂到结论之后，m5 §二）；
//   ② keptLocal 剥离写不可变构造（修 `:523` 冻结赋值 TypeError——m2 §三-放大环3）。
//
// 变更档：.trae/documents/20261011_模块8_R15F_渲染层两链修复.md
// 红先证（预修两跑）：C8（覆盖碎片未剥离 ⇒ L1 残留）/ C11（冻结对象赋值 TypeError ⇒
//   reconcile 降级吞掉 keptLocal 并入）修前 FAIL；C9/C10/C12 为防过修（fail-open）钉。
//
// mock 面：与 AgentMessageDataSource.f19e4.test.ts 同款（@renderer/databases +
//   @renderer/store 钉替身；window.electron.ipcRenderer.invoke 逐用例覆写）。

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const dexie = vi.hoisted(() => ({
  messageIdMatched: [] as MessageBlock[],
  allBlocks: [] as MessageBlock[],
  mapRows: {} as Record<string, unknown>
}))

vi.mock('@renderer/databases', () => ({
  default: {
    message_blocks: {
      where: vi.fn(() => ({
        anyOf: vi.fn(() => ({ toArray: vi.fn(async () => dexie.messageIdMatched) }))
      })),
      toArray: vi.fn(async () => dexie.allBlocks)
    },
    kernel_message_map: {
      get: vi.fn(async (id: string) => dexie.mapRows[id])
    }
  }
}))

const storeState = vi.hoisted(() => ({
  current: {} as Record<string, unknown>
}))

vi.mock('@renderer/store', () => ({
  default: { getState: vi.fn(() => storeState.current), dispatch: vi.fn() }
}))

import { AgentMessageDataSource } from '../AgentMessageDataSource'

const TOPIC = 'agent-session:ses_r15f_ds'

const histMessage = (id: string, iso: string, blocks: string[] = []): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: iso,
    status: 'success',
    blocks
  }) as Message

const mkBlock = (id: string, messageId: string, iso: string, type = MessageBlockType.MAIN_TEXT): MessageBlock =>
  ({
    id,
    messageId,
    type,
    createdAt: iso,
    status: 'success',
    content: id
  }) as unknown as MessageBlock

const subBlock = (id: string, messageId: string, iso: string, childSessionId: string): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.SUBAGENT,
    createdAt: iso,
    status: 'success',
    childSessionId,
    parentSessionId: 'ses_parent',
    metadata: { topicId: TOPIC }
  }) as unknown as MessageBlock

describe('F21 R15 F链② keptLocal「round 已覆盖碎片」剥离 + 不可变构造（红先证）', () => {
  let ds: AgentMessageDataSource

  beforeEach(() => {
    ds = new AgentMessageDataSource()
    dexie.messageIdMatched = []
    dexie.allBlocks = []
    dexie.mapRows = {}
    storeState.current = {}
    ;(window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>).mockReset()
  })

  const seedHistory = (messages: Message[], blocks: MessageBlock[] = []) => {
    ;(window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>).mockResolvedValue({
      status: 'ok',
      messages: messages.map((m) => ({ message: m, blocks: blocks.filter((b) => (m.blocks ?? []).includes(b.id)) }))
    })
  }

  it('C8【红侧】碎片块时间域被 round 覆盖（最新块 ≤ round 最新块）⇒ 整条剥离（修前残留 = 红）', async () => {
    const H1 = histMessage('H1', '2026-10-11T10:00:00.000Z', ['hb1', 'hb2'])
    seedHistory(
      [H1],
      [
        mkBlock('hb1', 'H1', '2026-10-11T10:00:05.000Z'),
        mkBlock('hb2', 'H1', '2026-10-11T10:00:35.000Z')
      ]
    )
    const L1 = histMessage('L1', '2026-10-11T10:02:00.000Z', ['lo1', 'lo2'])
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } },
      messageBlocks: {
        entities: {
          lo1: mkBlock('lo1', 'L1', '2026-10-11T10:00:18.000Z'),
          lo2: mkBlock('lo2', 'L1', '2026-10-11T10:00:25.000Z', MessageBlockType.TOOL)
        }
      }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    expect(messages.map((m) => m.id), 'round 已覆盖的 live 碎片必须剥离（防僵尸挂结论后）').toEqual(['H1'])
  })

  it('C9【防过修】碎片块领先 round 覆盖（最新块 > round 最新块）⇒ 保留（fail-open 保内容）', async () => {
    const H1 = histMessage('H1', '2026-10-11T10:00:00.000Z', ['hb1'])
    seedHistory([H1], [mkBlock('hb1', 'H1', '2026-10-11T10:00:05.000Z')])
    const L1 = histMessage('L1', '2026-10-11T10:02:00.000Z', ['lo1'])
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } },
      messageBlocks: { entities: { lo1: mkBlock('lo1', 'L1', '2026-10-11T10:09:00.000Z') } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    expect(messages.map((m) => m.id), '领先覆盖的碎片是活内容 ⇒ 必须保留').toContain('L1')
  })

  it('C10【防过修】含 SUBAGENT 块的碎片 ⇒ 不剥离（R13C 委派卡资产保护）', async () => {
    const H1 = histMessage('H1', '2026-10-11T10:00:00.000Z', ['hb1'])
    seedHistory([H1], [mkBlock('hb1', 'H1', '2026-10-11T10:00:35.000Z')])
    const L1 = histMessage('L1', '2026-10-11T10:02:00.000Z', ['sb-keep'])
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } },
      messageBlocks: { entities: { 'sb-keep': subBlock('sb-keep', 'L1', '2026-10-11T10:00:20.000Z', 'C1') } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    expect(messages.map((m) => m.id), '委派卡承载消息不得被覆盖剥离').toContain('L1')
  })

  it('C11【红侧】冻结 keptLocal（RTK/immer）剥离重复引用 ⇒ 不可变构造，不得 TypeError 降级吞并', async () => {
    const H1 = histMessage('H1', '2026-10-11T10:00:00.000Z')
    seedHistory([H1])
    // 策略 A/B：Dexie sb-1（topicId 命中、messageId=L1 不在历史）⇒ fallback 附加到 H1 ⇒ sb-1 成历史引用
    dexie.allBlocks = [subBlock('sb-1', 'L1', '2026-10-11T10:00:02.000Z', 'C1')]
    const L1 = Object.freeze(histMessage('L1', '2026-10-11T10:01:00.000Z', ['sb-1', 'k-keep']))
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    const local = messages.find((m) => m.id === 'L1')
    expect(local, 'keptLocal 必须并入（修前冻结写 TypeError ⇒ 整体降级吞并）').toBeDefined()
    expect(local?.blocks, '重复引用剥离后保留本地独有块').toEqual(['k-keep'])
    expect(L1.blocks, '原冻结对象不得被改动（不可变构造纪律）').toEqual(['sb-1', 'k-keep'])
  })

  it('C12【回归】map 命中同物去重 / 未命中保留本地（既有 fail-open 语义恒等）', async () => {
    const H1 = histMessage('H1', '2026-10-11T10:00:00.000Z')
    const L1 = histMessage('L1', '2026-10-11T10:01:00.000Z')
    const L2 = histMessage('L2', '2026-10-11T10:02:00.000Z', ['k2'])
    seedHistory([H1])
    dexie.mapRows = { L1: { cherryMessageId: 'L1', roundMessageId: 'H1' } }
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1', 'L2'] }, entities: { L1, L2 } },
      messageBlocks: { entities: { k2: mkBlock('k2', 'L2', '2026-10-11T10:00:10.000Z') } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    expect(messages.map((m) => m.id).includes('L1'), 'map 命中同物 ⇒ 整体丢弃').toBe(false)
    expect(messages.map((m) => m.id).includes('L2'), '未命中且未被覆盖 ⇒ 保留').toBe(true)
  })
})
