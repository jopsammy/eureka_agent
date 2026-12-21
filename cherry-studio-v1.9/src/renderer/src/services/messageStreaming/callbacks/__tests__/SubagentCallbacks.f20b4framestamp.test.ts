/**
 * F20 批4 Track R（R-3/刀1① 消费面）——restored 帧**权威状态戳**消费：带 status 帧出生即定态。
 *
 * 主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三（出生路径：
 * 孙辈 spawn 于无人观看窗 ⇒ start 帧丢 ⇒ R4a 补产 restored 帧无 status ⇒ 卡诞生即
 * UNKNOWN）+ §五-2（帧契约：restored subagent-start 载荷新增可选 `status` 字段
 * （'running'|'succeeded'|'failed'；缺省 = 现行为 unknown）；M 轨产 / R 轨消费，
 * 接口语义单向冻结、不依赖 M 轨实现进度）。
 * 变更档：.trae/documents/20261013_模块8_F20批4渲染层修复批.md §2.4
 *
 * 证伪结构（popper-sword-coding，先红资产）：
 *   - 被证对象 = 真 createSubagentCallbacks → 真 handleSubagentStart(restored)（建块
 *     路径三处一致面：restoredOverrides / placeholder 分支 / registry ingest）。
 *   - 证伪输入 = restored start 帧带 `status:'running'`（M 轨将产的帧形态——mock 的
 *     是「输入」不是被证对象；window.api 反查桥**不装**——隔离 R-3 与 B1 写回路径）。
 *   - 反事实断言 = 「块出生即 WRITING（运行桶）+ registry 投影 running」——现状
 *     restoredOverrides 恒 UNKNOWN ⇒ 预期红。
 *   - **本文件是批4 修复（刀1① R 轨消费面）的 RED 基线：修复后应翻绿。**
 *
 * fail-closed 对照（恒绿锚）：status 缺省 / 词表外 ⇒ 现行为 UNKNOWN——修不得放宽。
 * harness 与 Fva1B1ReconcileUnknown.test.ts 同法（内存 db 桩 + 忠实 BlockManager 替身）。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

const loggerMocks = vi.hoisted(() => ({
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => loggerMocks
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()), off: vi.fn() }
}))

/** 内存版 message_blocks 表桩（同 Fva1 先例）。 */
const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const table = {
    async put(record: { id: string }) {
      store.set(record.id, JSON.parse(JSON.stringify(record)))
    },
    async bulkPut(records: Array<{ id: string }>) {
      for (const record of records) store.set(record.id, JSON.parse(JSON.stringify(record)))
    },
    async update(key: string, changes: Record<string, unknown>) {
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...JSON.parse(JSON.stringify(changes)) })
      return 1
    },
    async get(key: string) {
      return store.get(key) ? JSON.parse(JSON.stringify(store.get(key))) : undefined
    }
  }
  return { table, read: (id: string) => store.get(id), count: () => store.size, reset: () => store.clear() }
})

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  rememberTerminalFact,
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import { createSubagentCallbacks } from '../subagentCallbacks'

const flush = async (ticks = 8) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
  await new Promise((resolve) => setTimeout(resolve, 0))
}

/** 忠实替身（Fva1 同法）：handleBlockTransition/smartBlockUpdate 均落 entities。 */
const setup = () => {
  const entities: Record<string, SubagentMessageBlock> = {}
  const handleBlockTransition = vi.fn(async (newBlock: SubagentMessageBlock) => {
    entities[newBlock.id] = { ...newBlock }
  })
  const smartBlockUpdate = vi.fn((id: string, changes: Partial<SubagentMessageBlock>) => {
    entities[id] = { ...(entities[id] ?? ({} as SubagentMessageBlock)), ...changes, id }
  })
  const callbacks = createSubagentCallbacks({
    blockManager: {
      hasInitialPlaceholder: false,
      initialPlaceholderBlockId: null,
      handleBlockTransition,
      smartBlockUpdate
    } as never,
    assistantMsgId: 'msg-b4stamp',
    topicId: 'topic-b4stamp',
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, handleBlockTransition, smartBlockUpdate }
}

/** restored start 帧（帧契约 §五-2：可选 status 权威状态戳；缺省 = 现行为 unknown）。 */
const restoredStartEvent = (status?: 'running' | 'succeeded' | 'failed' | string) => ({
  type: 'subagent-start' as const,
  ref: 'T4:步1',
  subagent: { name: 'general', kind: 'task' },
  childSessionId: 'session_cherry_b4stamp',
  childKernelSessionId: 'ses_kernel_b4stamp',
  parentSessionId: 'session_parent_b4stamp',
  task: '批4 帧状态戳消费证伪',
  restored: true,
  ...(status !== undefined ? { status } : {})
})

beforeEach(() => {
  fake.reset()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
  subagentStateRegistry.clear()
  clearTerminalFacts()
})

describe('F20 批4 R-3（刀1① 消费面）：帧状态戳——带 status 帧出生即定态', () => {
  it('R3-1（RED 主锚）：restored 帧 status:"running" ⇒ 块出生即 WRITING（运行桶）+ registry 投影 running', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    // 器械自检：块确实创建（建块路径执行）
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.childSessionId).toBe('session_cherry_b4stamp')

    // ── 反事实断言（R-3 证伪记录本体）─────────────────────────────────────────
    // 现状 restoredOverrides 恒 UNKNOWN（subagentCallbacks.ts:635-641）——帧戳
    // 无人消费 ⇒ 出生即 UNKNOWN（主档 §三 出生路径）。修复后：present ⇒ 取帧值，
    // running ⇒ WRITING 桶；registry ingest 同态（ingestBlockStatus('writing')）。
    expect(entities[created.id].status, 'R3 反事实：带 running 戳的块应出生即 WRITING').toBe(
      MessageBlockStatus.WRITING
    )
    expect(
      subagentStateRegistry.project('session_cherry_b4stamp').isRunning,
      'R3 反事实：registry 投影 running（委派区行读面）'
    ).toBe(true)
    // Dexie 落库同态（出生路径完整：store↔Dexie 不分叉）
    expect(fake.read(created.id)!.status).toBe(MessageBlockStatus.WRITING)
  })

  it('R3-2：restored 帧 status:"succeeded" ⇒ 块出生即结算 DONE', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(restoredStartEvent('succeeded'))
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[created.id].status, '帧戳 succeeded ⇒ 直接结算 DONE').toBe(MessageBlockStatus.DONE)
    expect(fake.read(created.id)!.status).toBe(MessageBlockStatus.DONE)
  })

  it('R3-3（fail-closed 对照，恒绿）：status 缺省 ⇒ 现行为 UNKNOWN（M 轨未产/旧主进程兼容）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(restoredStartEvent())
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[created.id].status, '对照：缺省 ⇒ UNKNOWN（不放宽）').toBe(MessageBlockStatus.UNKNOWN)
    expect(fake.read(created.id)!.status).toBe(MessageBlockStatus.UNKNOWN)
  })

  it('R3-4（fail-closed 对照，恒绿）：词表外 status（"blocked"）⇒ UNKNOWN（不冒充）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(restoredStartEvent('blocked'))
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[created.id].status, '对照：词表外 ⇒ UNKNOWN（fail-closed）').toBe(MessageBlockStatus.UNKNOWN)
  })
})

// ─────────────────────────────────────────────────────────────────────────────
// f27 R8 E4（2026-10-26）：同一 childSessionId 重新激活（run 维度）
// 组级契约 = test_reports/f27/r8/GROUP_CONTRACT.md §1/§2。
// 红先证：
//   - live start（restored!==true）必须作废旧 fact / 合法重开 registry / 同 child 块回 WRITING；
//   - restored running 必须有「证据时刻 > fact.endedAt」门，否则不复活已终止 run。
// ─────────────────────────────────────────────────────────────────────────────
const E4_CHILD = 'session_cherry_b4stamp'
const E4_BLOCK_ID = `blk_subagent_${E4_CHILD}`

const seedChildBlock = (
  entities: Record<string, SubagentMessageBlock>,
  overrides: Partial<SubagentMessageBlock> = {}
): void => {
  entities[E4_BLOCK_ID] = {
    id: E4_BLOCK_ID,
    messageId: 'msg-b4stamp',
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-10-25T09:00:00.000Z',
    status: 'cancelled' as MessageBlockStatus,
    subagent: { name: 'general', kind: 'task' },
    ref: 'T4:步1',
    task: '重激活',
    childSessionId: E4_CHILD,
    decision: '权威状态戳：历史重放仍在运行，已恢复运行态',
    ...overrides
  } as SubagentMessageBlock
}

const seedTerminated = (endedAt = '2026-10-25T10:00:00.000Z'): void => {
  rememberTerminalFact(E4_CHILD, { state: 'cancelled', endedAt })
  subagentStateRegistry.settleFromEvidence(E4_CHILD, 'cancelled', undefined, undefined, {
    allowTerminalNoop: true
  })
}

const liveStartEvent = () => ({
  type: 'subagent-start' as const,
  ref: 'T4:步1',
  subagent: { name: 'general', kind: 'task' },
  childSessionId: E4_CHILD,
  childKernelSessionId: 'ses_kernel_b4stamp',
  parentSessionId: 'session_parent_b4stamp',
  task: '重激活 live run'
})

describe('R8 E4：同 child 重激活（live start / restored 证据门）', () => {
  it('E4.2（RED）：live start 作废旧 fact、registry 合法重开、同 child 块回 WRITING', async () => {
    const { callbacks, entities } = setup()
    seedChildBlock(entities)
    seedTerminated()

    callbacks.onRawData(liveStartEvent())
    await flush()

    expect(entities[E4_BLOCK_ID].status, 'live start ⇒ 同 child 块回 WRITING').toBe(MessageBlockStatus.WRITING)
    expect(terminalFactOf(E4_CHILD), '旧 fact 变历史，不再压制').toBeUndefined()
    expect(subagentStateRegistry.project(E4_CHILD).isRunning, 'registry 经合法路径 running').toBe(true)
    expect(() => expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(false)).toThrow()
  })

  it('E4.3a（RED）：restored running 证据早于 fact.endedAt ⇒ 不复活已终止 run', async () => {
    const { callbacks, entities } = setup()
    seedChildBlock(entities, { createdAt: '2026-10-25T09:00:00.000Z' })
    seedTerminated('2026-10-25T10:00:00.000Z')

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(subagentStateRegistry.project(E4_CHILD).isRunning, '历史 restored running 不得复活').toBe(false)
    expect(entities[E4_BLOCK_ID].status).toBe('cancelled')
    expect(terminalFactOf(E4_CHILD), 'fact 仍有效').toBeTruthy()
    expect(() => expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(true)).toThrow()
  })

  it('E4.3b（RED）：restored running 证据晚于 fact.endedAt（真实新 run 块）⇒ 作为新 run 重开并作废旧 fact', async () => {
    const { callbacks, entities } = setup()
    // 真实新 run 块：WRITING + 无 replay 标记 + createdAt 晚于旧 fact（旧 setup 用 cancelled
    // 块冒充新 run，语义不自洽；R8 叶 R 的 replay/终态过滤会正确拒绝它）。
    seedChildBlock(entities, {
      createdAt: '2026-10-25T10:05:00.000Z',
      status: MessageBlockStatus.WRITING,
      decision: ''
    })
    seedTerminated('2026-10-25T10:00:00.000Z')

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(subagentStateRegistry.project(E4_CHILD).isRunning, '新 run 证据 ⇒ 重开').toBe(true)
    expect(terminalFactOf(E4_CHILD), '旧 fact 变历史').toBeUndefined()
    expect(entities[E4_BLOCK_ID].status, '同 child 块回 WRITING').toBe(MessageBlockStatus.WRITING)
  })

  it('E4.3d（RED，2026-10-26 live 回归）：updatedAt 晚于 endedAt 但 createdAt 早于 endedAt ⇒ 仍不复活', async () => {
    // 实证（e4/live_postfix_snapshot.json）：reload 后 restored 重复帧曾把块 updatedAt 当作
    // 新 run 证据，误复活已终止 run（qdcfc9lb4 / 1wln91q18）。run 起点只认 createdAt。
    const { callbacks, entities } = setup()
    seedChildBlock(entities, {
      createdAt: '2026-10-25T09:00:00.000Z',
      updatedAt: '2026-10-25T11:00:00.000Z'
    })
    seedTerminated('2026-10-25T10:00:00.000Z')

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(subagentStateRegistry.project(E4_CHILD).isRunning, 'updatedAt 不是 run 起点证据').toBe(false)
    expect(entities[E4_BLOCK_ID].status).toBe('cancelled')
    expect(() => expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(true)).toThrow()
  })

  it('E4.3c（RED/fail-closed）：证据时刻不可解析 ⇒ 不复活', async () => {
    const { callbacks, entities } = setup()
    seedChildBlock(entities)
    delete (entities[E4_BLOCK_ID] as unknown as { createdAt?: string }).createdAt
    seedTerminated('2026-10-25T10:00:00.000Z')

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(subagentStateRegistry.project(E4_CHILD).isRunning, '无证据 ⇒ fail-closed 不洗成运行中').toBe(false)
    expect(entities[E4_BLOCK_ID].status).toBe('cancelled')
    expect(() => expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(true)).toThrow()
  })

  it('E4.3e（RED，防反向）：restored running 新建块（createdAt=重放时刻）⇒ 不得复活已终止 run', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()
    seedTerminated('2026-10-25T10:00:00.000Z')

    // 无既有块 ⇒ 走 restored 建块路径；新块 createdAt 是「现在」而非旧 run 起点。
    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.metadata?.eurekaRestored, 'replay 建块必须显式标记').toBe(true)
    expect(entities[created.id].metadata?.eurekaRestored).toBe(true)
    expect(terminalFactOf(E4_CHILD), '旧 fact 仍有效（不得被重放建块作废）').toBeTruthy()
    expect(
      subagentStateRegistry.project(E4_CHILD).isRunning,
      'restored 新建块不得把 registry 洗成 running'
    ).toBe(false)
    expect(() => expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(true)).toThrow()
  })

  it('BZ2 裁决后：restored running 无 terminal fact 无 fresh-run 证据 ⇒ 不重开终态块（复核问题5）', async () => {
    const { callbacks, entities } = setup()
    // 既有终态块（cancelled）且无 terminal fact；restored running 帧命中 duplicate 早退。
    seedChildBlock(entities)

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(entities[E4_BLOCK_ID].status, 'restored running 无证据不得重开为 WRITING').toBe(
      MessageBlockStatus.CANCELLED
    )
    expect(subagentStateRegistry.project(E4_CHILD).isRunning, '不得被 restored running 驱动为运行中').toBe(false)
    expect(terminalFactOf(E4_CHILD), '无 fact ⇒ 不产生压制').toBeUndefined()
  })

  it('E4.3f（RED，防反向）：replay 块 createdAt 晚于 endedAt ⇒ 重复 restored running 仍不复活', async () => {
    const { callbacks, entities } = setup()
    // 该块本身是 restored 新建（重放时刻 11:00 晚于 fact 10:00），不是真实新 run。
    seedChildBlock(entities, {
      createdAt: '2026-10-25T11:00:00.000Z',
      status: MessageBlockStatus.WRITING,
      metadata: { eurekaRestored: true }
    })
    seedTerminated('2026-10-25T10:00:00.000Z')

    callbacks.onRawData(restoredStartEvent('running'))
    await flush()

    expect(terminalFactOf(E4_CHILD), 'replay 块 createdAt 不作新 run 证据').toBeTruthy()
    expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(false)
    expect(() => expect(subagentStateRegistry.project(E4_CHILD).isRunning).toBe(true)).toThrow()
  })
})
