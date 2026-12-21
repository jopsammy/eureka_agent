// F19 E4 / SubTask 4.1【N-1 红】AgentMessageDataSource 委派块跨策略/跨消息去重测试
// （spec §四 E4.2 V4.3：同一 block id 任一视图仅渲染一次——数据层等值判据：
//   任一 SUBAGENT block id 在 fetchMessages 返回 messages[].blocks 引用中出现次数 == 1；
//   任一 childSessionId 对应 SUBAGENT 块数 == 1；>1 = 重复渲染数据源（红））。
//
// 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md。
// 依据：Task 0.1 N-1 复核 = 红（结构性缺口存在）：
//   - 策略 A `existingBlockIds`（:312-315）只去重扁平 blocks 数组；`blockIdsByMessage`
//     附加仅查目标消息自身 currentSet（:322-323），不查其他消息；
//   - 回退附加（:292-298；:255-256 注释自述精确匹配「通常为空」⇒ 回退是常见路径）；
//   - 策略 B 在策略 A 之后并入 keptLocal（:365-368），可携同一 SUBAGENT block id；
//   - flag off 时同 childSessionId 两次 start 产生两个 uuid 块（create.ts:362-363，
//     语义级重复——由 create.f19e4 钉源头 + 本套件 T2 钉存量兜底）。
//
// 手法库：#7（变因对照/消融——修前/修后同套件两跑）+ #5（载荷按契约最小生成）。
// 窗口常量：无时间窗——fetchMessages 为同步逻辑 + 即时 mock，断言在单调用周期内完成。
// mock 面：@renderer/databases（Dexie message_blocks/kernel_message_map）与
//   @renderer/store 钉替身；window.electron.ipcRenderer.invoke 逐用例覆写
//   （tests/renderer.setup.ts 全局桩先例 = AgentMessageDataSource.threeValue.test.ts）。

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
        // 源码链：where('messageId').anyOf(ids).toArray()（AgentMessageDataSource.ts:263）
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

const TOPIC = 'agent-session:ses_f19e4_ds'

const histMessage = (id: string, minutes: number, blocks: string[] = []): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: `2026-10-05T10:${String(minutes).padStart(2, '0')}:00.000Z`,
    status: 'success',
    blocks
  }) as Message

const subBlock = (id: string, messageId: string, minutes: number, childSessionId: string): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.SUBAGENT,
    createdAt: `2026-10-05T10:${String(minutes).padStart(2, '0')}:00.000Z`,
    status: 'success',
    subagent: { name: 'GN-004', kind: 'governance' },
    ref: 'r1',
    childSessionId,
    parentSessionId: 'ses_parent',
    task: 't',
    metadata: { topicId: TOPIC }
  }) as MessageBlock

/** 观测面：SUBAGENT block id 在返回 messages[].blocks 引用中的出现次数 */
const subagentReferenceCounts = (messages: Message[]): Record<string, number> => {
  const counts: Record<string, number> = {}
  for (const m of messages) {
    for (const bid of m.blocks ?? []) {
      counts[bid] = (counts[bid] ?? 0) + 1
    }
  }
  return counts
}

/** 观测面：childSessionId → 返回 blocks 中该 child 的 SUBAGENT 块 id 集 */
const childSessionBlockIds = (blocks: MessageBlock[]): Record<string, string[]> => {
  const byChild: Record<string, string[]> = {}
  for (const b of blocks) {
    if (b.type !== MessageBlockType.SUBAGENT) continue
    const cid = (b as { childSessionId?: string | null }).childSessionId
    if (cid) (byChild[cid] ??= []).push(b.id)
  }
  return byChild
}

describe('F19 E4 / 4.1 委派块跨策略/跨消息 block id 级去重（V4.3）', () => {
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

  it('T1【形态α · N-1 红】策略 A fallback 附加 + 策略 B keptLocal 并入 ⇒ 同 block id 双挂（修前红）', async () => {
    // 场景（N-1 形态α，UPC ON 默认）：历史 H1（kernel id）；本地 L1（Cherry uuid，
    // blocks 已挂 sb-1——实时流所建）；Dexie sb-1（topicId 匹配，messageId=L1 不在
    // 历史 id 集 ⇒ 走 fallback 附加到 H1）；kernel_message_map 未命中（rekey 未跑）⇒ L1 keptLocal。
    const H1 = histMessage('H1', 0)
    const L1 = { ...histMessage('L1', 1, ['sb-1']) }
    const SB1 = subBlock('sb-1', 'L1', 2, 'C1')
    seedHistory([H1])
    dexie.allBlocks = [SB1]
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    // V4.3 数据层等值判据：sb-1 出现次数 == 1（修前：H1 附加 + L1 并入 ⇒ 2 = 红）
    expect(subagentReferenceCounts(messages)['sb-1'], '同 block id 跨消息引用数必须 == 1').toBe(1)
    // keptLocal 消息保留（消息级去重属 Task 5.1/5.2 域，不越权删除）
    expect(messages.map((m) => m.id)).toContain('L1')
  })

  it('T2【形态γ · N-1 红】同 childSessionId 双块（flag off 期 uuid 存量）⇒ 仅一块（修前红）', async () => {
    const H1 = histMessage('H1', 0)
    const SBX = subBlock('sb-x', 'L-x', 1, 'C-dup')
    const SBY = subBlock('sb-y', 'L-y', 2, 'C-dup')
    seedHistory([H1])
    dexie.allBlocks = [SBX, SBY]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { blocks } = await ds.fetchMessages(TOPIC)

    // V4.3 childSessionId 等值判据：C-dup 块数 == 1（修前〔E4 修前〕2 = 红）。
    // F19 R1（2026-10-06）连带更新：胜者策略「最新终态优先」——sb-x/sb-y 同级
    // （success 终态）⇒ 较新承载者 sb-y（10:02）胜；原「保首 = createdAt 升序首个
    // sb-x」为 E4 旧胜者策略断言，随策略更正为 sb-y（块数==1 判据本身不变，
    // 变更档 20261006_模块0_F19R1去重胜者最新终态优先.md）。
    const byChild = childSessionBlockIds(blocks)
    expect(byChild['C-dup'], '同 childSessionId 的 SUBAGENT 块数必须 == 1').toEqual(['sb-y'])
  })

  it('T3【回归】单块 fallback 附加恰好单挂 + blocks 扁平数组恰一次（修前绿，钉住不回归）', async () => {
    const H1 = histMessage('H1', 0)
    const H2 = histMessage('H2', 5)
    const SB1 = subBlock('sb-1', 'L-gone', 2, 'C2')
    seedHistory([H1, H2])
    dexie.allBlocks = [SB1]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { messages, blocks } = await ds.fetchMessages(TOPIC)

    expect(subagentReferenceCounts(messages)['sb-1']).toBe(1)
    expect(blocks.filter((b) => b.id === 'sb-1')).toHaveLength(1)
  })

  it('T4【剥离语义】策略 B 剥离 keptLocal 重复引用后消息保留且引用归一（修后形态钉定）', async () => {
    const H1 = histMessage('H1', 0)
    const L1 = histMessage('L1', 1, ['sb-1'])
    const SB1 = subBlock('sb-1', 'L1', 2, 'C1')
    seedHistory([H1])
    dexie.allBlocks = [SB1]
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    const local = messages.find((m) => m.id === 'L1')
    const hist = messages.find((m) => m.id === 'H1')
    expect(local, 'keptLocal 消息必须保留').toBeDefined()
    // 权威宿主 = 历史消息（策略 A 附加目标）；keptLocal 剥离重复引用
    expect((hist?.blocks ?? []).includes('sb-1')).toBe(true)
    expect((local?.blocks ?? []).includes('sb-1')).toBe(false)
  })

  it('T5【map 命中同物去重回归】keptLocal 映射命中历史 ⇒ 整体丢弃（既有 fail-open 语义不变）', async () => {
    const H1 = histMessage('H1', 0)
    const L1 = histMessage('L1', 1)
    seedHistory([H1])
    dexie.mapRows = { L1: { cherryMessageId: 'L1', roundMessageId: 'H1' } }
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    expect(messages.map((m) => m.id)).toEqual(['H1'])
  })
})
