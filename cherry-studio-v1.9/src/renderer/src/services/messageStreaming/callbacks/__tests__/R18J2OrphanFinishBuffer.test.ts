/**
 * F21 R18 lane J2：孤儿 finish 缓冲 + 核 id 配对（先红后绿资产）。
 *
 * 变更文档：.trae/documents/20261012_模块8_R18委派卡丢帧链修复.md
 * 发端断面：D4 机制细分（test_reports/f21/r17/d4/REPORT.md §二-B）——
 *   finish（prompt 投递即发布，无 childSessionId）先于块创建到达 ⇒
 *   `No matching SUBAGENT block found` 丢帧 ⇒ 卡滞留 WRITING ⇒ 15s 自愈兜底。
 *
 * 判据（本套件钉定）：
 *   R1 乱序（ref-only finish 先到，D4 案例形态）⇒ 建块后同 tick 收口 DONE（修前红：滞留 WRITING）
 *   R2 乱序（finish 带 childKernelSessionId〔J2-2 后主进程载荷形态〕）⇒ 核 id 腿配对收口
 *   R3 正常序回归守卫（start → finish）
 *   R4 TTL 过期不消费（边界，修前修后同绿；器械自检 = 过期 warn 落盘）
 *   R5 容量上限 50（第 51 条逐最旧；被逐条目不再消费）
 *   R6 重复 finish 幂等（不复发入缓冲，块保持 DONE）
 *   R7 乱序（finish 带 cherry childSessionId〔未来形态〕）⇒ cherry 腿配对收口
 *
 * 测试环境：权威 project renderer-browser（真实 Chromium，AGENTS.md §4.8）。
 * vi.mock 一律用 @renderer alias 形式（同 §4.8 约束 2）；mock 导出面完整。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, type SubagentMessageBlock } from '@renderer/types/newMessage'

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

/** 内存版 message_blocks 表桩（字段级 update 浅合并；put upsert）——同 SubagentBlockPersistIdempotency 先例。 */
const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const calls = {
    put: [] as unknown[],
    bulkPut: [] as unknown[],
    update: [] as Array<[string, Record<string, unknown>]>,
    get: [] as string[]
  }
  const clone = <T>(value: T): T => (value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T))
  const table = {
    async put(record: { id: string }) {
      calls.put.push(clone(record))
      store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async bulkPut(records: Array<{ id: string }>) {
      calls.bulkPut.push(clone(records))
      for (const record of records) store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async update(key: string, changes: Record<string, unknown>) {
      calls.update.push([key, clone(changes)])
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...(clone(changes) as Record<string, unknown>) })
      return 1
    },
    async get(key: string) {
      calls.get.push(key)
      return clone(store.get(key))
    }
  }
  return {
    table,
    calls,
    read: (id: string) => clone(store.get(id)),
    count: () => store.size,
    reset: () => {
      store.clear()
      calls.put.length = 0
      calls.bulkPut.length = 0
      calls.update.length = 0
      calls.get.length = 0
    }
  }
})

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-r18j2'
const TOPIC_ID = 'topic-r18j2'
const REF = 'S2:步1'
const CHERRY = 'session_cherry_j2_1'
const KERNEL = 'ses_kernel_j2_1'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

/** 忠实替身：handleBlockTransition/smartBlockUpdate 均落 entities（镜像 upsertOneBlock/updateOneBlock）。 */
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
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, handleBlockTransition, smartBlockUpdate }
}

/** D4 案例形态 start：ref + cherry childSessionId + 核 id（主进程 handleSubagentStart 双键发射）。 */
const startEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-start',
  ref: REF,
  subagent: { name: 'Homura', kind: 'governance' },
  childSessionId: CHERRY,
  childKernelSessionId: KERNEL,
  parentSessionId: 'session_parent_j2',
  task: '写入治理锚点 S2:步1',
  ...over
})

/**
 * D4 案例形态 finish：ref-only（桥非 submission 路径不带任何 child id）。
 *
 * 【旧口径引文（R1-2 反转前，逐字保留）】
 *   夹具原文：`status: '已闭合'`（词表外 token）；R1/R2/R3/R6/R7 多处期望
 *   `expect(block.status).toBe(MessageBlockStatus.DONE)`。
 *   旧口径：finish 缺省/词表外 ⇒ DONE；R1-2 反转为 UNKNOWN。
 * 本套件意图 = 乱序配对 / 字段级落库 / 幂等 / TTL / 容量（与 finish 状态词表无关），
 * 故夹具改为**显式完成证据** `status: 'completed'`，原意图零变化；
 * 「词表外/缺省 ⇒ UNKNOWN」由下方独立负例锁定。
 */
const finishEventRefOnly = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-finish',
  ref: REF,
  anchorPath: '.anchors/S2_步1.json',
  status: 'completed',
  decision: 'ok',
  ...over
})

const logHas = (fragment: string) =>
  [...loggerMocks.info.mock.calls, ...loggerMocks.warn.mock.calls].some((call) =>
    String(call[0]).includes(fragment)
  )

beforeEach(() => {
  fake.reset()
  subagentStateRegistry.clear()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
})

describe('R1 乱序（ref-only finish 先到，D4 形态）', () => {
  it('finish 先到 → start 建块后同 tick 收口 DONE（修前红：滞留 WRITING）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(finishEventRefOnly())
    await flush()
    // 器械自检：finish 先到时刻无块可配（观测动作发生性——建块尚未发生）
    expect(handleBlockTransition).toHaveBeenCalledTimes(0)
    expect(fake.count()).toBe(0)

    callbacks.onRawData(startEvent())
    await flush()

    // 器械自检：块确实创建（观测动作发生）
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.childSessionId).toBe(CHERRY)

    const block = entities[created.id]
    expect(block).toBeTruthy()
    // 主判据（修前红锚：WRITING）
    expect(block.status).toBe(MessageBlockStatus.DONE)
    expect(block.anchorPath).toBe('.anchors/S2_步1.json')
    expect(block.decision).toBe('ok')
    // 器械自检：缓冲消费路径确实发生（日志观测）
    expect(logHas('orphan finish consumed')).toBe(true)
    // 落库：字段级 update 收口（含 anchorPath/decision）
    const record = fake.read(created.id)!
    expect(record.status).toBe(MessageBlockStatus.DONE)
    expect(record.anchorPath).toBe('.anchors/S2_步1.json')
  })
})

describe('R2 乱序（finish 带 childKernelSessionId，J2-2 载荷形态）', () => {
  it('核 id 腿配对：finish 先到（核 id）→ start 后收口 DONE', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(finishEventRefOnly({ ref: 'task_ses_x', childKernelSessionId: KERNEL }))
    await flush()
    callbacks.onRawData(startEvent({ ref: 'task_ses_x' }))
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[created.id].status).toBe(MessageBlockStatus.DONE)
    expect(entities[created.id].anchorPath).toBe('.anchors/S2_步1.json')
  })

  it('核 id 精确腿优先：同 ref 双委派，核 id 各自命中自身块（ref 不误配）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    // 两枚 finish 先到：同 ref、不同核 id
    callbacks.onRawData(finishEventRefOnly({ childKernelSessionId: 'ses_k_A', decision: 'A' }))
    callbacks.onRawData(finishEventRefOnly({ childKernelSessionId: 'ses_k_B', decision: 'B' }))
    await flush()

    // 委派 A 先建块（核 id ses_k_A）——只应消费 A 条目
    callbacks.onRawData(startEvent({ childSessionId: 'cherry_A', childKernelSessionId: 'ses_k_A' }))
    await flush()
    const blockA = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[blockA.id].status).toBe(MessageBlockStatus.DONE)
    expect(entities[blockA.id].decision).toBe('A')

    // 委派 B 建块（核 id ses_k_B）——消费 B 条目
    callbacks.onRawData(startEvent({ childSessionId: 'cherry_B', childKernelSessionId: 'ses_k_B' }))
    await flush()
    const blockB = handleBlockTransition.mock.calls[1][0] as SubagentMessageBlock
    expect(entities[blockB.id].status).toBe(MessageBlockStatus.DONE)
    expect(entities[blockB.id].decision).toBe('B')
  })
})

describe('R3 正常序回归守卫（start → finish）', () => {
  it('start 先到、finish 后到：直配路径收口 DONE（行为不变）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(startEvent())
    await flush()
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[created.id].status).toBe(MessageBlockStatus.WRITING)

    callbacks.onRawData(finishEventRefOnly())
    await flush()
    expect(entities[created.id].status).toBe(MessageBlockStatus.DONE)
    expect(entities[created.id].decision).toBe('ok')
    // 直配命中 ⇒ 不进入缓冲
    expect(logHas('orphan finish buffered')).toBe(false)
  })

  it('正常序（finish 带核 id）亦直配收口（核 id 腿）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(startEvent())
    await flush()
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock

    callbacks.onRawData(finishEventRefOnly({ childKernelSessionId: KERNEL }))
    await flush()
    expect(entities[created.id].status).toBe(MessageBlockStatus.DONE)
  })
})

describe('R4 TTL 过期不消费（边界）', () => {
  it('超 TTL 的孤儿 finish 不配对：start 建块后保持 WRITING + 过期 warn', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    try {
      const t0 = new Date('2026-10-12T02:00:00.000Z')
      vi.setSystemTime(t0)
      const { callbacks, entities, handleBlockTransition } = setup()

      callbacks.onRawData(finishEventRefOnly())
      await flush()

      // 推进 61s（> 60s TTL）
      vi.setSystemTime(new Date(t0.getTime() + 61_000))
      callbacks.onRawData(startEvent())
      await flush()

      expect(handleBlockTransition).toHaveBeenCalledTimes(1)
      const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
      expect(entities[created.id].status).toBe(MessageBlockStatus.WRITING)
      expect(logHas('expired unmatched')).toBe(true)
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('R5 容量上限 50（禁无界缓冲）', () => {
  it('第 51 条逐最旧：被逐条目不再消费，末条正常消费', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    // 50 条（R0..R49）+ 第 51 条（R50）⇒ 逐 R0
    for (let i = 0; i <= 50; i++) {
      callbacks.onRawData(finishEventRefOnly({ ref: `ref_${i}` }))
    }
    await flush()

    // R0 已被逐：start R0 ⇒ 块保持 WRITING
    callbacks.onRawData(startEvent({ ref: 'ref_0', childSessionId: 'cherry_r0', childKernelSessionId: 'ses_k_r0' }))
    await flush()
    const block0 = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[block0.id].status).toBe(MessageBlockStatus.WRITING)

    // R50 在缓冲内：start R50 ⇒ 收口 DONE
    callbacks.onRawData(startEvent({ ref: 'ref_50', childSessionId: 'cherry_r50', childKernelSessionId: 'ses_k_r50' }))
    await flush()
    const block50 = handleBlockTransition.mock.calls[1][0] as SubagentMessageBlock
    expect(entities[block50.id].status).toBe(MessageBlockStatus.DONE)
    expect(logHas('capacity exceeded')).toBe(true)
  })
})

describe('R6 重复 finish 幂等', () => {
  it('start → finish → 重复 finish：块保持 DONE、不复发入缓冲', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(startEvent())
    await flush()
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock

    callbacks.onRawData(finishEventRefOnly())
    await flush()
    loggerMocks.info.mockClear()
    loggerMocks.warn.mockClear()

    callbacks.onRawData(finishEventRefOnly())
    await flush()

    expect(entities[created.id].status).toBe(MessageBlockStatus.DONE)
    // 重复帧仍按直配（实体扫描）命中 ⇒ 不进入缓冲
    expect(logHas('orphan finish buffered')).toBe(false)
  })
})

describe('R7 乱序（finish 带 cherry childSessionId，未来形态）', () => {
  it('cherry 腿配对：finish 先到（cherry id）→ start 后收口 DONE', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(finishEventRefOnly({ childSessionId: CHERRY }))
    await flush()
    callbacks.onRawData(startEvent())
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(entities[created.id].status).toBe(MessageBlockStatus.DONE)
  })
})

describe('R7b R1-2 新语义负例：词表外 / 缺省 finish ⇒ UNKNOWN（锁定）', () => {
  // 旧口径（逐字引文）：`status: '已闭合'` 在本套件 R1/R2/R3/R6/R7 期望 DONE。
  // R1-2 反转：词表外 token 与缺省均不得默认成功，必须 UNKNOWN（fail-closed）。
  it('词表外 token（已闭合）⇒ UNKNOWN 且 registry 不得 succeeded', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    callbacks.onRawData(finishEventRefOnly({ status: '已闭合' }))
    await flush()

    const block = Object.values(entities)[0]
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project(CHERRY).state).not.toBe('succeeded')
  })

  it('缺省 status ⇒ UNKNOWN（不得默认 DONE）', async () => {
    const { callbacks, entities } = setup()
    callbacks.onRawData(startEvent())
    await flush()
    callbacks.onRawData(finishEventRefOnly({ status: undefined }))
    await flush()

    const block = Object.values(entities)[0]
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project(CHERRY).state).not.toBe('succeeded')
  })
})
