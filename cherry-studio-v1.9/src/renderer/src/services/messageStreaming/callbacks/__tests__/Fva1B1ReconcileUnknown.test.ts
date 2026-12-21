/**
 * F20 批4-0 通道 A（FV-1）——B1 断点证伪记录：reconcileRestoredTerminal 非终态即 return。
 *
 * 主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 P0（B1）
 * 变更档：.trae/documents/20261013_模块0_F20批4_0通道A证伪测试.md
 *
 * 证伪结构（popper-sword-coding，先红资产）：
 *   - 被证对象 = 真 createSubagentCallbacks → 真 handleSubagentStart(restored) → 真
 *     reconcileRestoredTerminal（宿主回调真实执行路径，非导出函数经其宿主触发）。
 *   - 证伪输入 = restored start 帧 + window.api 反查 mock 返 {ok:true,status:'running'}
 *     （桥日志实证形态：13/13 全 200 全 running——mock 的是「输入」不是被证对象）。
 *   - 反事实断言 = 「块 status 被写为运行态（WRITING）」——现状代码在
 *     subagentCallbacks.ts:541（!isTerminal ⇒ return）处拒写 ⇒ 预期 AssertionError（红）
 *     = B1 证伪记录。**本文件是批4 修复（刀1②）的 RED 基线：修复后应翻绿。**
 *
 * harness 与 R18J2OrphanFinishBuffer.test.ts 同法（内存 db 桩 + 忠实 BlockManager 替身）。
 * 测试环境：renderer-browser（真实 Chromium，AGENTS.md §4.8）；vi.mock 用 @renderer alias 形式。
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

/** 证伪输入：权威反查 mock（桥日志形态 {ok:true,status:'running'}；非被证对象）。 */
const probe = vi.hoisted(() => ({
  bridge: vi.fn()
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

/** 内存版 message_blocks 表桩（同 R18J2 先例）。 */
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

import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-fva1'
const TOPIC_ID = 'topic-fva1'
const CHERRY = 'session_cherry_fva1'
const PARENT = 'session_parent_fva1'

const flush = async (ticks = 8) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
  await new Promise((resolve) => setTimeout(resolve, 0))
}

/** 忠实替身（R18J2 同法）：handleBlockTransition/smartBlockUpdate 均落 entities。 */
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

/** R4a 补产 restored 帧（出生路径：视图首开补产、无 status 字段、诞生即 UNKNOWN）。 */
const restoredStartEvent = () => ({
  type: 'subagent-start' as const,
  ref: 'T4:步1',
  subagent: { name: 'general', kind: 'task' },
  childSessionId: CHERRY,
  childKernelSessionId: 'ses_kernel_fva1',
  parentSessionId: PARENT,
  task: '证伪任务：反查 running 应写回运行态',
  restored: true
})

/** 注入反查 mock（证伪输入）。 */
const installBridge = () => {
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: { getGovernanceChildStatus: probe.bridge }
    },
    configurable: true,
    writable: true
  })
}

beforeEach(() => {
  fake.reset()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
  probe.bridge.mockReset().mockResolvedValue({ ok: true, status: 'running' })
  installBridge()
})

describe('FV-1（B1）：reconcileRestoredTerminal 非终态即 return——权威 running 不写块', () => {
  it('器械自检：restored 帧建块出生即 UNKNOWN 且反查确实发起（观测动作发生性）', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(restoredStartEvent())
    await flush()

    // 自检 1：块确实创建（建块路径执行）
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.childSessionId).toBe(CHERRY)

    // 自检 2：出生即 UNKNOWN（建块时点快照——restoredOverrides 真实路径；帧无状态戳 ⇒
    // fail-closed 第三态。批4 修复连带更新：修前断言 flush 后 entities 仍 UNKNOWN——那
    // 正是 B1 缺陷态本体（写回缺席），修复后该时点已被权威 running 写回 WRITING，故改
    // 断言建块载荷快照（恒真面）+ 下方自检 4 的 store↔Dexie 同态（C3 一致性面）。）
    expect(created.status, '自检：建块载荷出生即 UNKNOWN').toBe(MessageBlockStatus.UNKNOWN)

    // 自检 3：reconcile 确实发起反查且拿到权威 running（探针输入送达）
    expect(probe.bridge).toHaveBeenCalledWith(CHERRY, PARENT)

    // 自检 4：Dexie 落库与 store 同态（C3 一致性——修复后两面均 = 写回终值，不分叉）
    expect(fake.read(created.id)!.status, '自检：store↔Dexie 同态').toBe(entities[created.id].status)
  })

  it('FV-1 反事实断言：权威 {ok:true,status:"running"} ⇒ 块应写回运行态（WRITING）——预期红', async () => {
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(restoredStartEvent())
    await flush()

    // 器械自检（红前必须成立）：块已创建（建块载荷出生即 UNKNOWN——快照）、反查已发起且返回 running
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(probe.bridge).toHaveBeenCalledWith(CHERRY, PARENT)

    // ── 反事实断言（B1 证伪记录本体）─────────────────────────────────────────
    // 主档 §三 B1：subagentCallbacks.ts:539-541 —— !result.ok/.status 早退后，
    // mapMadokaStatus('running')={to:'running'}，deriveProjections('running').isTerminal=false
    // ⇒ 第 541 行 return：running 结果不写块，UNKNOWN 保留（注释自证「保持第三态」）。
    // 若断点不存在：权威 running 应把块写回运行态 WRITING（批4 刀1② 语义）。
    expect(entities[created.id].status, 'B1 反事实：权威 running ⇒ 块应写回运行态（WRITING）').toBe(
      MessageBlockStatus.WRITING
    )
  })
})
