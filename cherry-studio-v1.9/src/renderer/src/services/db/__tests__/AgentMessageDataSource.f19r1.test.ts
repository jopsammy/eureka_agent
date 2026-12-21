// F19 R1【红先证】AgentMessageDataSource 去重胜者「最新终态优先」测试
// （e6c 产品级发现 #3：E4 去重胜者=最旧块，陈旧 failed 块遮蔽新鲜 done 块——
//   一般视口「委派异常」文案真实来源；人类 2026-10-06 授权修复）。
//
// 变更档：.trae/documents/20261006_模块0_F19R1去重胜者最新终态优先.md。
// 上游（E4 去重骨架，不得破坏）：20261005_模块0_F19E4子会话重复渲染.md。
// 证据：test_reports/f19_live/e6c_v43_dedup.json（sdseqj234 / child 7xtwc35b5：
//   dexie 双块〔755c75de failed(旧) + blk_subagent_* done(新)〕→ store 面保留
//   failed 旧块——「createdAt 升序保首」胜者策略把陈旧失败态留在视口）。
//
// 胜者契约（变更档 §二）：
//   ① 终态新鲜度：done/success（覆盖收敛终态）> 无终态（unknown/restored 第三态
//      与 writing 等进行中）> failed/error（陈旧失败态载体）；
//   ② 同级 → 较新消息承载者优先（message createdAt；承载消息不在本批历史时
//      回退 block.createdAt 委派开始时间作代理）；
//   ③ 再平手 → block id 字典序升序（确定性，防 flapping）。
//   E4 既有性质钉：同 id 双源**同级不夺位**（首附着语义保持，W4/W5）；
//   无 childSessionId 块 fail-open 全保留（W6）；keptLocal「权威宿主=历史消息」
//   剥离语义保持——胜者换人后 keptLocal 同 child 陈旧引用一并剥离（W7，否则
//   V4.3「同 childSessionId 引用数==1」随胜者换人而回退）。
//
// 手法库：#7（变因对照/消融——修前红/修后绿/摘策略回红三跑）+ #5（载荷按契约
//   最小生成）。窗口常量：无时间窗——fetchMessages 为同步逻辑 + 即时 mock，
//   断言在单调用周期内完成。
// mock 面：与 AgentMessageDataSource.f19e4.test.ts 同款（@renderer/databases +
//   @renderer/store 钉替身；window.electron.ipcRenderer.invoke 逐用例覆写，
//   tests/renderer.setup.ts 全局桩先例）。

import type { Message, MessageBlock, SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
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

const TOPIC = 'agent-session:ses_f19r1_ds'

const histMessage = (id: string, minutes: number, blocks: string[] = []): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: `2026-10-06T10:${String(minutes).padStart(2, '0')}:00.000Z`,
    status: 'success',
    blocks
  }) as Message

const subBlock = (
  id: string,
  messageId: string,
  minutes: number,
  childSessionId: string | null,
  status: MessageBlockStatus,
  extra: Partial<MessageBlock> = {}
): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.SUBAGENT,
    createdAt: `2026-10-06T10:${String(minutes).padStart(2, '0')}:00.000Z`,
    status,
    subagent: { name: 'GN-004', kind: 'governance' },
    ref: 'r1',
    childSessionId,
    parentSessionId: 'ses_parent',
    task: 't',
    metadata: { topicId: TOPIC },
    ...extra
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

describe('F19 R1 去重胜者「最新终态优先」（e6c 发现 #3）', () => {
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

  it('W1【F1 面 · 任务指定红】同 block id：历史承载 stale-failed + Dexie fresh-done ⇒ fresh-done 胜者上屏（修前红）', async () => {
    // 场景：历史 H1 承载 sb-dup（stale failed）；Dexie 同 id 块已覆盖收敛为 done。
    // 修前：existingBlockIds 先附着 ⇒ 历史 failed 版本留在扁平 blocks ⇒ 视口「委派异常」。
    const H1 = histMessage('H1', 0, ['sb-dup'])
    const staleHosted = subBlock('sb-dup', 'H1', 1, 'C1', MessageBlockStatus.FAILED)
    const freshDexie = subBlock('sb-dup', 'L-gone', 2, 'C1', MessageBlockStatus.DONE)
    seedHistory([H1], [staleHosted])
    dexie.allBlocks = [freshDexie]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { messages, blocks } = await ds.fetchMessages(TOPIC)

    // 契约①：done 终态 > failed——新鲜终态内容必须胜出（修前 = failed ⇒ 红）
    const surviving = blocks.find((b) => b.id === 'sb-dup')
    expect(surviving?.status, '同 id 双源：新鲜 done 终态必须胜出上屏').toBe('done')
    // V4.3 引用计数不受夺位影响（消息引用按 id 不变）
    expect(subagentReferenceCounts(messages)['sb-dup']).toBe(1)
  })

  it('W2【F2 面 · e6c 镜像红】同 childSessionId：stale uuid failed（旧）+ fresh 确定性 done（新）⇒ done 胜者（修前红）', async () => {
    // e6c sdseqj234 / child 7xtwc35b5 镜像：755c75de（uuid, failed, 旧）压住
    // blk_subagent_*（确定性键, done, 新）。修前「升序保首」⇒ failed 旧块胜出。
    const H1 = histMessage('H1', 0)
    const staleUuid = subBlock('uuid-old', 'L-gone', 1, 'C-e6c', MessageBlockStatus.FAILED)
    const freshDet = subBlock('blk-det', 'L-gone', 4, 'C-e6c', MessageBlockStatus.DONE)
    seedHistory([H1])
    dexie.allBlocks = [staleUuid, freshDet]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { blocks } = await ds.fetchMessages(TOPIC)

    // 契约① + V4.3：同 childSessionId 块数 == 1 且胜者为新鲜 done（修前 = ['uuid-old'] ⇒ 红）
    expect(childSessionBlockIds(blocks)['C-e6c'], '同 childSessionId 胜者必须为新鲜 done 块').toEqual(['blk-det'])
  })

  it('W3【契约② · 红】同级（均无终态 unknown）⇒ 较新承载者胜（修前红）', async () => {
    const H1 = histMessage('H1', 0)
    const older = subBlock('sb-u1', 'L-a', 1, 'C-u', MessageBlockStatus.UNKNOWN)
    const newer = subBlock('sb-u2', 'L-b', 5, 'C-u', MessageBlockStatus.UNKNOWN)
    seedHistory([H1])
    dexie.allBlocks = [older, newer]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { blocks } = await ds.fetchMessages(TOPIC)

    // 契约②：同 childSessionId 同级双候选 ⇒ 较新者胜（修前升序保首 = sb-u1 ⇒ 红）
    expect(childSessionBlockIds(blocks)['C-u'], '同级双候选必须较新承载者胜').toEqual(['sb-u2'])
  })

  it('W4【E4 性质钉】同 id 双源同级（done vs done）⇒ 首附着保持，不夺位（修前修后恒绿）', async () => {
    const H1 = histMessage('H1', 0, ['sb-eq'])
    const hosted = subBlock('sb-eq', 'H1', 1, 'C-eq', MessageBlockStatus.DONE, { task: 'hosted' })
    const challenger = subBlock('sb-eq', 'L-gone', 2, 'C-eq', MessageBlockStatus.DONE, { task: 'challenger' })
    seedHistory([H1], [hosted])
    dexie.allBlocks = [challenger]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { blocks } = await ds.fetchMessages(TOPIC)

    // E4 首附着语义：夺位仅当挑战者终态层级严格更高；同级保持先附着
    const surviving = blocks.find((b) => b.id === 'sb-eq') as SubagentMessageBlock | undefined
    expect(surviving?.task).toBe('hosted')
  })

  it('W5【E4 性质钉】同 id 双源挑战者层级更低（unknown vs hosted done）⇒ 首附着保持（修前修后恒绿）', async () => {
    const H1 = histMessage('H1', 0, ['sb-eq2'])
    const hosted = subBlock('sb-eq2', 'H1', 1, 'C-eq2', MessageBlockStatus.DONE, { task: 'hosted' })
    const challenger = subBlock('sb-eq2', 'L-gone', 2, 'C-eq2', MessageBlockStatus.UNKNOWN, { task: 'challenger' })
    seedHistory([H1], [hosted])
    dexie.allBlocks = [challenger]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { blocks } = await ds.fetchMessages(TOPIC)

    const surviving2 = blocks.find((b) => b.id === 'sb-eq2') as SubagentMessageBlock | undefined
    expect(surviving2?.task).toBe('hosted')
  })

  it('W6【fail-open 钉】无 childSessionId 块不受胜者去重影响，全保留（修前修后恒绿）', async () => {
    const H1 = histMessage('H1', 0)
    const noChild1 = subBlock('sb-nc1', 'L-a', 1, null, MessageBlockStatus.WRITING)
    const noChild2 = subBlock('sb-nc2', 'L-b', 2, null, MessageBlockStatus.FAILED)
    seedHistory([H1])
    dexie.allBlocks = [noChild1, noChild2]
    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }

    const { blocks } = await ds.fetchMessages(TOPIC)

    const ids = blocks.filter((b) => b.type === MessageBlockType.SUBAGENT).map((b) => b.id)
    expect(ids.sort()).toEqual(['sb-nc1', 'sb-nc2'])
  })

  it('W7【策略 B 剥离面 · 红】keptLocal 承载 stale 败者（同 childSessionId）⇒ 剥离，唯一引用=新鲜胜者（修前红）', async () => {
    // 胜者换人后，keptLocal（本地残留，fail-open 保留消息）对同 childSessionId
    // 陈旧败者块的引用必须剥离——否则 V4.3「同 child 引用数==1」随胜者换人回退
    // （修前：胜者=uuid-old 附着历史 + keptLocal 剥离 ⇒ 唯一引用为 stale ⇒ 红）。
    const H1 = histMessage('H1', 0)
    const L1 = histMessage('L1', 3, ['uuid-old'])
    const staleUuid = subBlock('uuid-old', 'L1', 1, 'C-strip', MessageBlockStatus.FAILED)
    const freshDet = subBlock('blk-det', 'L1', 4, 'C-strip', MessageBlockStatus.DONE)
    seedHistory([H1])
    dexie.allBlocks = [staleUuid, freshDet]
    storeState.current = {
      messages: { messageIdsByTopic: { [TOPIC]: ['L1'] }, entities: { L1 } }
    }

    const { messages } = await ds.fetchMessages(TOPIC)

    const refs = subagentReferenceCounts(messages)
    const totalRefs = (refs['uuid-old'] ?? 0) + (refs['blk-det'] ?? 0)
    expect(totalRefs, '同 childSessionId 全消息面引用数必须 == 1').toBe(1)
    expect(refs['blk-det'], '唯一引用必须是新鲜 done 胜者（keptLocal 陈旧引用已剥离）').toBe(1)
    // keptLocal 消息保留（消息级去重不越权，E4 语义）
    expect(messages.map((m) => m.id)).toContain('L1')
  })
})
