/**
 * E51-c 二批（2026-10-03，变更档 20261003_模块0_会话复用残块锁修复E51c二批.md）：
 * 渲染层 restored 终态建块——历史重放帧（subagent-start 带 restored:true）在诞生帧内
 * 收敛**终态**，不得以 WRITING 落块（run_C21：5 块恒 writing → delegatedRunning
 * 恒真 → r2 提交锁——本文件钉死「诞生即终态」的渲染侧半边）。
 *
 * F19 批次2 Task 2（E1，2026-10-05，变更档 20261005_模块0_F19E1委派误显第三态.md）：
 * 终态载体由 FAILED 升级为**显式第三态** MessageBlockStatus.UNKNOWN（'历史重放·未判定'，
 * 区别于 FAILED 真失败/DONE 成功/WRITING 委派中）——E51-c 三要素不变：诞生即终态、
 * 不冒充成功（≠done）、不滞留 WRITING（Guardrail 6 连带论证：非放宽，载体语义修正）。
 *
 * 测试层位：subagentCallbacks.onRawData → createSubagentBlock（新建/placeholder 双分支）
 *           + subagentStateRegistry ingest 投影（锁链解除证据：isRunning=false）
 *           + C4 核态对账覆盖（restored → 反查命中 → 真实终态覆盖第三态，不锁死）。
 * 测试环境：权威 project renderer（vi.mock 一律 @renderer alias，SubagentOwnershipKeys 同款）。
 * G1 守护：无 restored 标的 live 帧（B21 形态）必须保持 WRITING。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

// ---- 依赖桩（renderer project：vi.mock 一律 @renderer alias 形式）----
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

import db from '@renderer/databases'
import { createSubagentCallbacks } from '../subagentCallbacks'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'

// 模块级 db 桩的 update 句柄（C4 harness 重绑观察；afterEach 恢复为无害 vi.fn）
const dbUpdateSpy = db.message_blocks.update as unknown as ReturnType<typeof vi.fn>

const MESSAGE_ID = 'msg-rr'
const TOPIC_ID = 'topic-rr'

/** 捕获式假 BlockManager（SubagentOwnershipKeys 同款）：无 placeholder 走 handleBlockTransition。 */
const createFakeBlockManager = (hasPlaceholder = false) => {
  const handleBlockTransition = vi.fn().mockResolvedValue(undefined)
  const smartBlockUpdate = vi.fn()
  return {
    blockManager: {
      hasInitialPlaceholder: hasPlaceholder,
      initialPlaceholderBlockId: hasPlaceholder ? 'placeholder-rr' : null,
      handleBlockTransition,
      smartBlockUpdate
    },
    handleBlockTransition,
    smartBlockUpdate
  }
}

const createCallbacks = (hasPlaceholder = false) => {
  const fake = createFakeBlockManager(hasPlaceholder)
  const callbacks = createSubagentCallbacks({
    blockManager: fake.blockManager as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities: {} } }) as never
  })
  return { callbacks, ...fake }
}

const restoredStart = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  restored: true,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'ses_parent_rr',
  task: '统计 .py 文件数 (@eureka subagent)'
})

const liveStart = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'ses_parent_rr',
  task: '统计 .py 文件数 (@eureka subagent)'
})

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

/** C3 用：db.message_blocks.put 可观察的 callbacks 工厂（模块级 db 桩 impl 重绑）。 */
const createCallbacksWithDb = (_cid: string) => {
  const putCalls: unknown[] = []
  ;(db.message_blocks.put as unknown as ReturnType<typeof vi.fn>).mockImplementation(async (r: unknown) => {
    putCalls.push(r)
    return undefined
  })
  const fake = createFakeBlockManager(false)
  const callbacks = createSubagentCallbacks({
    blockManager: fake.blockManager as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities: {} } }) as never
  })
  return { callbacks, putCalls }
}

/**
 * C4 用忠实 harness：entities 闭包镜像 store（smartBlockUpdate 落 entities——红归因不落
 * 替身）；db.update 可观察（模块级 db 桩 impl 重绑，afterEach 恢复）；window.api.
 * agentSessionStream.getGovernanceChildStatus 注入桩（result=null 表示不注入——测无 api
 * 环境的优雅降级）。
 */
const createC4Harness = (lookupResult: { ok: boolean; status?: string; decision?: string } | null) => {
  const entities: Record<string, unknown> = {}
  const dbUpdateCalls: Array<[string, Record<string, unknown>]> = []
  const handleBlockTransition = vi.fn(async (newBlock: { id: string }) => {
    entities[newBlock.id] = { ...newBlock }
  })
  const smartBlockUpdate = vi.fn((id: string, changes: Record<string, unknown>) => {
    entities[id] = { ...(entities[id] as object), ...changes, id }
  })
  const getGovernanceChildStatus = vi.fn(async () => lookupResult as object)
  if (lookupResult !== null) {
    ;(window as unknown as { api: unknown }).api = {
      agentSessionStream: { getGovernanceChildStatus }
    }
  }
  // 模块级 db 桩重绑：记录字段级 update 调用（返回 1 = 记录存在，不触发兜底 put）
  dbUpdateSpy.mockImplementation(async (id: string, fields: Record<string, unknown>) => {
    dbUpdateCalls.push([id, fields])
    return 1
  })
  const callbacks = createSubagentCallbacks({
    blockManager: {
      hasInitialPlaceholder: false,
      initialPlaceholderBlockId: null,
      handleBlockUpdate: undefined,
      handleBlockTransition,
      smartBlockUpdate
    } as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, smartBlockUpdate, dbUpdateCalls, getGovernanceChildStatus }
}

describe('E51-c 二批 + F19 E1：restored 重放帧诞生即终态（第三态载体）', () => {
  it('R2 红→绿：restored start ⇒ 新建块 status=UNKNOWN(第三态) + decision 明示重放 + updatedAt（≠failed/≠done/≠writing）', () => {
    const { callbacks, handleBlockTransition } = createCallbacks(false)

    callbacks.onRawData(restoredStart('ses_rr_hist'))

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const block = handleBlockTransition.mock.calls[0][0] as Record<string, unknown>
    // E51-c 红锚（二批修前）：status='writing'——重放帧冒充 live 帧，块逃逸 T1/T2 → 恒 writing → r2 锁
    // F19 E1 红锚（本批修前）：status='failed'——以 FAILED 作「未判定」载体 = 假失败病灶
    expect(block.status).toBe('unknown') // 第三态（历史重放·未判定）
    expect(block.status).not.toBe('failed') // V1.1：不显示失败
    expect(block.status).not.toBe('done') // C2 fail-loud：不冒充成功
    expect(block.status).not.toBe('writing') // C1：不滞留委派中
    expect(String(block.decision)).toContain('重放')
    // 终态块必须带 updatedAt（AgentChat 逐批对账 asOf 回退链取 updatedAt ?? createdAt——
    // 终态块无所谓陈旧判定，但字段形态一致性防下游误读）
    expect(typeof block.updatedAt).toBe('string')
  })

  it('R2b 红→绿：placeholder 原地转换分支同样按 restored 落第三态（changes.status=UNKNOWN）', () => {
    const { callbacks, smartBlockUpdate } = createCallbacks(true)

    callbacks.onRawData(restoredStart('ses_rr_ph'))

    expect(smartBlockUpdate).toHaveBeenCalledTimes(1)
    const changes = smartBlockUpdate.mock.calls[0][1] as Record<string, unknown>
    // 红锚（二批修前）：changes.status='writing'（硬编码 WRITING）；E1 修前：'failed'
    expect(changes.status).toBe('unknown')
    expect(String(changes.decision)).toContain('重放')
  })

  it('R2c 红→绿：restored 块 ingest 终态 ⇒ registry 投影 isRunning=false（delegatedRunning 锁链解除）', () => {
    const { callbacks } = createCallbacks(false)

    callbacks.onRawData(restoredStart('ses_rr_lock'))

    const projection = subagentStateRegistry.project('ses_rr_lock')
    // 红锚（修前）：ingest WRITING → isRunning=true（run_C21 r2 snap_when_locked：
    // 锁 = delegatedRunning 单一分量在场）；第三态 'unknown' 为终态 ⇒ isTerminal=true
    expect(projection.isRunning).toBe(false)
    expect(projection.isTerminal).toBe(true)
  })

  it('C3 落库同态：restored 第三态块经 persist put 落库带终态（回灌取回同态不复发）', async () => {
    const { callbacks, putCalls } = createCallbacksWithDb('ses_rr_c3')
    try {
      callbacks.onRawData(restoredStart('ses_rr_c3'))
      await flush()

      expect(putCalls).toHaveLength(1)
      const persisted = putCalls[0] as Record<string, unknown>
      expect(persisted.status).toBe('unknown') // 整块落库带第三态（下次回灌取回同态）
      // 同 childSessionId 重复投递 ⇒ 建块幂等（无第二块）
      callbacks.onRawData(restoredStart('ses_rr_c3'))
      await flush()
      expect(putCalls).toHaveLength(1)
    } finally {
      ;(db.message_blocks.put as unknown as ReturnType<typeof vi.fn>).mockReset().mockResolvedValue(undefined)
    }
  })

  it('G1r 守护：无 restored 标的 live 帧（B21 形态）⇒ 保持 WRITING 运行态 + registry isRunning=true', () => {
    const { callbacks, handleBlockTransition } = createCallbacks(false)

    callbacks.onRawData(liveStart('ses_rr_live'))

    const block = handleBlockTransition.mock.calls[0][0] as Record<string, unknown>
    // G1：真 live 委派块绝不能被误标/误清——B21 形态（kernel 侧 child 本轮真实产出）
    // 实测持续 6 轮未被误清，本用例钉死渲染侧半边
    expect(block.status).toBe('writing')
    expect(subagentStateRegistry.project('ses_rr_live').isRunning).toBe(true)
  })
})

describe('F19 E1 C4：核态对账覆盖（第三态不锁死，反查命中 → 真实终态）', () => {
  afterEach(() => {
    // 还原 window.api 桩 + db update 桩（隔离：不影响其他 describe）
    delete (window as unknown as { api?: unknown }).api
    dbUpdateSpy.mockReset().mockResolvedValue(undefined)
  })

  it('C4-命中 succeeded ⇒ 第三态被 DONE 覆盖 + 字段级落库 + registry 沉降 succeeded', async () => {
    const ctx = createC4Harness({ ok: true, status: 'execution_succeeded', decision: '治理结论：已闭合' })
    ctx.callbacks.onRawData(restoredStart('ses_c4_ok'))
    await flush()

    // 覆盖断言：smartBlockUpdate 以真实终态覆盖第三态
    const cover = ctx.smartBlockUpdate.mock.calls.find(
      (c: unknown[]) => (c[1] as Record<string, unknown>).status === 'done'
    )
    expect(cover).toBeTruthy()
    expect((cover![1] as Record<string, unknown>).decision).toBe('治理结论：已闭合')
    // 字段级落库（只写 status/decision，不整块回写）
    expect(ctx.dbUpdateCalls.length).toBeGreaterThanOrEqual(1)
    // registry：unknown → succeeded（契约可逆终态转移）
    expect(subagentStateRegistry.project('ses_c4_ok').state).toBe('succeeded')
  })

  it('C4-命中 failed ⇒ 第三态被 FAILED 覆盖（真失败 ≠ 第三态）', async () => {
    const ctx = createC4Harness({ ok: true, status: 'execution_failed', decision: '红：证据不足' })
    ctx.callbacks.onRawData(restoredStart('ses_c4_fail'))
    await flush()

    const cover = ctx.smartBlockUpdate.mock.calls.find(
      (c: unknown[]) => (c[1] as Record<string, unknown>).status === 'failed'
    )
    expect(cover).toBeTruthy()
    expect(subagentStateRegistry.project('ses_c4_fail').state).toBe('failed')
  })

  it('C4-未命中（task 类无治理事务）⇒ 保持第三态（V1.2），不误冒充', async () => {
    const ctx = createC4Harness({ ok: false })
    ctx.callbacks.onRawData(restoredStart('ses_c4_miss'))
    await flush()

    expect(ctx.smartBlockUpdate).not.toHaveBeenCalled() // 无覆盖写
    const entity = ctx.entities['ses_c4_miss-entity'] // harness 以固定 entity 键演示；主断言在 registry
    expect(entity).toBeUndefined()
    expect(subagentStateRegistry.project('ses_c4_miss').state).toBe('unknown') // 第三态保持
  })

  it('C4-非终态（running）⇒ 权威 running 被消费（写回 WRITING + registry running）', async () => {
    const ctx = createC4Harness({ ok: true, status: 'running' })
    ctx.callbacks.onRawData(restoredStart('ses_c4_run'))
    await flush()

    // 【旧口径引文（F20 批4 R-1/B1 反转前，逐字保留）】
    //   `expect(ctx.smartBlockUpdate).not.toHaveBeenCalled()`；
    //   `expect(subagentStateRegistry.project('ses_c4_run').state).toBe('unknown')`。
    //   旧口径：非终态（running）⇒ 不覆盖，第三态保持。
    // F20 批4 + R1-2：权威 running 必须被消费（restored 权威状态不得丢弃）⇒ 第三态块
    // 经重开原语写回 WRITING（registry running）；不再静默停留 unknown。
    const cover = ctx.smartBlockUpdate.mock.calls.find(
      (c: unknown[]) => (c[1] as Record<string, unknown>).status === 'writing'
    )
    expect(cover).toBeTruthy()
    expect(subagentStateRegistry.project('ses_c4_run').state).toBe('running')
  })

  it('C4-无 window.api（测试/异常环境）⇒ 优雅跳过，第三态保持（fail-safe 不炸）', async () => {
    const ctx = createC4Harness(null) // 不注入 api
    let threw = false
    try {
      ctx.callbacks.onRawData(restoredStart('ses_c4_noapi'))
      await flush()
    } catch {
      threw = true
    }
    expect(threw).toBe(false)
    expect(subagentStateRegistry.project('ses_c4_noapi').state).toBe('unknown')
  })
})
