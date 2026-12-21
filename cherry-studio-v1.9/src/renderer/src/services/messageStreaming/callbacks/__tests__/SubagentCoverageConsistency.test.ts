/**
 * F19 R2（2026-10-06，变更档 20261006_模块0_F19R2覆盖竞态与状态分叉.md）：
 * e6c 产品级发现 #1/#2 的红先证用例——
 *   ① 同签名多子会话 backfill 覆盖全量一致（e6c：PB/PC 两波各 3 同签名子会话，覆盖分裂
 *      = 3 done + 2 unknown + 1 store/Dexie 分叉；本用例钉「首块占位转换 ⇒ 全量覆盖收敛」）；
 *   ② 终态 upsert 后重载（重新初始化数据源）不回退 unknown（e6c xt6b15yvx：
 *      store='success' / Dexie='unknown' ⇒ 重载回退第三态）；
 *   ③ restored 终态块不得滞留 activeBlockInfo（stream 收尾 legacy 'success' finalize 的
 *      污染入口预防）。
 *
 * 保真纪律（popper-sword Guardrail 1 反镜像）：BlockManager 用**真实类**（blockStateGuard.
 * nullBlockId.test.ts:53-69 同款最小 deps）——缺陷 #1 恰依赖真实 getter 翻转语义
 * （BlockManager.ts:106-108 hasInitialPlaceholder = _activeBlockInfo?.type===UNKNOWN；
 * smartBlockUpdate :497/:505 同步翻转；handleBlockTransition :528 滞留指向），
 * E1 期静态布尔假 BlockManager（SubagentRestoredReplay.test.ts:47-60）对本缺陷零区分力。
 * store = 形状契约派发解释器（RTK entity adapter action 形状：updateOne{ id, changes } /
 * upsertOne(整块实体) / removeOne(id) / upsertBlockReference{ messageId, blockId }——按载荷
 * 形状分派，非按实现分支镜像）。
 * Dexie = 内存行表（put 整块 / update 字段级合并返 1）；reload = 从行表重建 entities
 * （= e6c 重载语义「数据源重新初始化」）。
 * 污染注入（②）= findBlockIdForCompletion 语义复刻（activeBlockInfo → 消息末块回退，
 * baseCallbacks.ts:69-88）+ smartBlockUpdate(target, {status:'success'}, …)（:315-322 同款）；
 * store-only（e6c 实证形态：该写未落 Dexie 行）。
 * 红锚（修前）：① 首块（占位转换块）store 恒 'unknown'（幽灵 id ⇒ C4 守卫 entities[ghost]
 * = undefined 静默跳过）+ Dexie 同滞留；② 守卫见 'success' ≠ UNKNOWN ⇒ 跳过 ⇒ Dexie 滞留
 * 'unknown' ⇒ reload 回退；③ 末块建后 activeBlockInfo 滞留 {id, SUBAGENT}。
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
  default: { message_blocks: { put: vi.fn(), bulkPut: vi.fn(), update: vi.fn() } }
}))

import db from '@renderer/databases'
import { BlockManager } from '../../BlockManager'
import { createSubagentCallbacks } from '../subagentCallbacks'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

const MESSAGE_ID = 'msg-e7'
const TOPIC_ID = 'topic-e7'
const SIGNATURE_TASK = '统计 .py 文件数 (@eureka subagent)' // 同签名（TASK_TITLE_SIGNATURE 形态）

/** Dexie 内存行表（put 整块 / update 字段级合并——persistDelegationBlockFields 契约形状）。 */
interface DexieTable {
  rows: Map<string, Record<string, unknown>>
}
interface Harness {
  callbacks: ReturnType<typeof createSubagentCallbacks>
  blockManager: BlockManager
  entities: Record<string, Record<string, unknown>>
  dexie: DexieTable
  resolveLookup: (r: { ok: boolean; status?: string; decision?: string }) => void
  lookupCalls: unknown[][]
  contaminateViaStreamFinalize: () => void
  statusOfChild: (cid: string) => unknown
  dexieStatusOfChild: (cid: string) => unknown
  reloadEntities: () => Record<string, Record<string, unknown>>
  armPlaceholder: (id: string) => void
}

const createRealHarness = (lookup?: { ok: boolean; status?: string; decision?: string }): Harness => {
  const entities: Record<string, Record<string, unknown>> = {}
  const messages: Record<string, Record<string, unknown>> = {
    [MESSAGE_ID]: { id: MESSAGE_ID, topicId: TOPIC_ID, blocks: [] as string[] }
  }
  const dexie: DexieTable = { rows: new Map() }

  // 形状契约派发解释器（RTK action 载荷形状分派；未知形状忽略——本测试无其它消费面）
  const dispatch = (action: unknown) => {
    const p = (action as { payload?: unknown })?.payload
    if (!p) return
    if (typeof p === 'string') {
      delete entities[p] // removeOneBlock(id)
      return
    }
    if (typeof p !== 'object') return
    const row = p as Record<string, unknown>
    if ('changes' in row && 'id' in row && !('type' in row)) {
      entities[row.id as string] = { ...(entities[row.id as string] ?? { id: row.id }), ...(row.changes as object), id: row.id }
    } else if ('id' in row && 'type' in row && 'status' in row) {
      entities[row.id as string] = { ...row }
      const msg = messages[MESSAGE_ID]
      const blocks = msg.blocks as string[]
      if (!blocks.includes(row.id as string)) blocks.push(row.id as string)
    } else if ('messageId' in row && 'blockId' in row) {
      const msg = messages[row.messageId as string]
      if (msg) {
        const blocks = msg.blocks as string[]
        if (!blocks.includes(row.blockId as string)) blocks.push(row.blockId as string)
      }
    }
    // newMessagesActions.updateMessage（blockInstruction 等）：本测试无消费面，忽略
  }

  const blockManager = new BlockManager({
    dispatch: dispatch as never,
    getState: (() => ({ messageBlocks: { entities }, messages: { entities: messages } })) as never,
    saveUpdatedBlockToDB: vi.fn().mockResolvedValue(undefined),
    saveUpdatesToDB: vi.fn().mockResolvedValue(undefined),
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn()
  })

  // Dexie 内存行表重绑（SubagentRestoredReplay dbUpdateSpy 同款模式）
  ;(db.message_blocks.put as unknown as ReturnType<typeof vi.fn>).mockImplementation(async (b: Record<string, unknown>) => {
    dexie.rows.set(b.id as string, { ...b })
    return b.id
  })
  ;(db.message_blocks.update as unknown as ReturnType<typeof vi.fn>).mockImplementation(
    async (id: string, fields: Record<string, unknown>) => {
      if (!dexie.rows.has(id)) return 0
      dexie.rows.set(id, { ...(dexie.rows.get(id) as object), ...fields })
      return 1
    }
  )

  // IPC 桩：默认立即应答；传 deferred 标记时挂起待测内 resolve（await 窗口内注入用）
  let resolveLookup: Harness['resolveLookup'] = () => undefined
  const lookupCalls: unknown[][] = []
  const deferred = lookup === undefined
  const getGovernanceChildStatus = vi.fn(
    (...args: unknown[]) =>
      new Promise<unknown>((resolve) => {
        lookupCalls.push(args)
        if (deferred) {
          resolveLookup = (r) => resolve(r)
        } else {
          resolve(lookup as unknown)
        }
      })
  )
  ;(window as unknown as { api: unknown }).api = {
    agentSessionStream: { getGovernanceChildStatus }
  }

  const callbacks = createSubagentCallbacks({
    blockManager: blockManager as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: (() => ({ messageBlocks: { entities }, messages: { entities: messages } })) as never
  })

  const armPlaceholder = (id: string) => {
    // onLLMResponseCreated 形态（baseCallbacks.ts:135-140）：UNKNOWN 占位块 + 活跃指向
    entities[id] = { id, messageId: MESSAGE_ID, type: MessageBlockType.UNKNOWN, status: MessageBlockStatus.PROCESSING, createdAt: new Date().toISOString() }
    ;(messages[MESSAGE_ID].blocks as string[]).push(id)
    blockManager.activeBlockInfo = { id, type: MessageBlockType.UNKNOWN }
  }

  const contaminateViaStreamFinalize = () => {
    // baseCallbacks.ts:69-88 findBlockIdForCompletion + :315-322 onComplete 形状复刻：
    // activeBlockInfo → 消息末块回退；以 legacy 'success' finalize（store-only）
    const active = blockManager.activeBlockInfo
    const blocks = messages[MESSAGE_ID].blocks as string[]
    const targetId = active?.id ?? blocks[blocks.length - 1]
    blockManager.smartBlockUpdate(targetId as string, { status: MessageBlockStatus.SUCCESS }, MessageBlockType.SUBAGENT, true)
  }

  const blocksOfChild = (cid: string) => Object.values(entities).filter((b) => b.childSessionId === cid)

  return {
    callbacks,
    blockManager,
    entities,
    dexie,
    resolveLookup: (r) => resolveLookup(r),
    lookupCalls,
    contaminateViaStreamFinalize,
    armPlaceholder,
    statusOfChild: (cid) => blocksOfChild(cid).map((b) => b.status),
    dexieStatusOfChild: (cid) =>
      [...dexie.rows.values()].filter((r) => r.childSessionId === cid).map((r) => r.status),
    reloadEntities: () => Object.fromEntries([...dexie.rows.values()].map((r) => [r.id, { ...r }]))
  }
}

const restoredStart = (childSessionId: string) => ({
  type: 'subagent-start' as const,
  restored: true,
  subagent: { name: 'eureka', kind: 'task' },
  ref: `task_${childSessionId}`,
  childSessionId,
  parentSessionId: 'ses_parent_e7',
  task: SIGNATURE_TASK
})

const OK_SUCCEEDED = { ok: true, status: 'succeeded', decision: '核态对账：task 类子会话回合已收口（kernel idle）' }

/** 微任务冲刷（C4 链：start → IPC promise → then → smartBlockUpdate/persist）。 */
const flush = async (n = 4) => {
  for (let i = 0; i < n; i++) await new Promise((resolve) => setTimeout(resolve, 0))
}

describe('F19 R2 ①：同签名多子会话 backfill 覆盖全量一致（真 BlockManager）', () => {
  afterEach(() => {
    delete (window as unknown as { api?: unknown }).api
    ;(db.message_blocks.put as unknown as ReturnType<typeof vi.fn>).mockReset()
    ;(db.message_blocks.update as unknown as ReturnType<typeof vi.fn>).mockReset()
  })

  it('占位转换首块 + 后续块全覆盖为 done + Dexie 全写通（旧实现首块滞留 unknown ⇒ 红）', async () => {
    const ctx = createRealHarness(OK_SUCCEEDED)
    ctx.armPlaceholder('placeholder-e7a') // 重放会话首 start 消费占位（e6c 两波首块形态）

    const wave = ['ses_e7a_c1', 'ses_e7a_c2', 'ses_e7a_c3'] // 同签名三连投递
    for (const cid of wave) ctx.callbacks.onRawData(restoredStart(cid))
    await flush()

    // 覆盖全量一致：三块 store 全 done（红锚：修前首块 = 占位转换块恒 'unknown'）
    for (const cid of wave) expect(ctx.statusOfChild(cid), `store[${cid}]`).toEqual(['done'])
    // 终态写通 Dexie：三块持久层全 done（红锚：修前首块 Dexie 恒 'unknown'）
    for (const cid of wave) expect(ctx.dexieStatusOfChild(cid), `dexie[${cid}]`).toEqual(['done'])
    // 反查全量发生（不按签名短路——每 child 恰一次）
    expect(ctx.lookupCalls.map((c) => c[0])).toEqual(wave)
  })

  it('同 child 多块（跨波旧块在场）⇒ 覆盖全量迭代到所有可覆盖块（旧实现单块化 ⇒ 红）', async () => {
    const ctx = createRealHarness(OK_SUCCEEDED)
    // 预置同 child 的既有第三态块（e6c 实测形态：同 childSessionId 多块）
    ctx.entities['blk_legacy_same_child'] = {
      id: 'blk_legacy_same_child',
      messageId: 'msg-old',
      type: MessageBlockType.SUBAGENT,
      status: MessageBlockStatus.UNKNOWN,
      childSessionId: 'ses_e7a_multi',
      createdAt: '2026-10-05T00:00:00.000Z'
    }
    ctx.callbacks.onRawData(restoredStart('ses_e7a_multi')) // 新建分支（无占位）
    await flush()

    // 两块（既有块 + 新建块）均被覆盖（红锚：修前仅交付块单块覆盖，既有块滞留 unknown）
    expect(ctx.statusOfChild('ses_e7a_multi')).toEqual(['done', 'done'])
    expect(ctx.dexieStatusOfChild('ses_e7a_multi')).toEqual(['done', 'done'])
  })
})

describe('F19 R2 ②：终态 upsert 后重载不回退 unknown（store↔Dexie 终态一致）', () => {
  afterEach(() => {
    delete (window as unknown as { api?: unknown }).api
    ;(db.message_blocks.put as unknown as ReturnType<typeof vi.fn>).mockReset()
    ;(db.message_blocks.update as unknown as ReturnType<typeof vi.fn>).mockReset()
  })

  it('stream 收尾 legacy success 污染窗口内反查到达 ⇒ store 归一 done + Dexie 写通 ⇒ reload 非 unknown（旧实现 ⇒ 红）', async () => {
    const ctx = createRealHarness() // deferred：IPC 挂起，制造 await 窗口
    ctx.callbacks.onRawData(restoredStart('ses_e7b_c1')) // 非占位分支（e6c xt6b15yvx 形态）

    await flush(1)
    ctx.contaminateViaStreamFinalize() // 窗口内注入：store-only 'success'（e6c 实证形态）
    expect(ctx.statusOfChild('ses_e7b_c1')).toEqual(['success']) // 注入动作发生性自检（器械自检）

    ctx.resolveLookup(OK_SUCCEEDED)
    await flush()

    // 覆盖归一：污染态被真实终态覆盖（红锚：修前守卫见 'success' ≠ UNKNOWN ⇒ 跳过，store 恒 'success'）
    expect(ctx.statusOfChild('ses_e7b_c1')).toEqual(['done'])
    // 终态写通 Dexie（红锚：修前 Dexie 行恒出生态 'unknown'）
    expect(ctx.dexieStatusOfChild('ses_e7b_c1')).toEqual(['done'])
    // 重载（数据源重新初始化）不回退 unknown（红锚：修前 reload = 'unknown'）
    const reloaded = ctx.reloadEntities()
    const reloadedBlock = Object.values(reloaded).find((b) => b.childSessionId === 'ses_e7b_c1')
    expect(reloadedBlock?.status).not.toBe('unknown')
    expect(reloadedBlock?.status).toBe('done')
  })

  it('终态已写（done）⇒ 后到重复反查不降级（幂等 upsert：done 不被回滚）', async () => {
    const ctx = createRealHarness(OK_SUCCEEDED)
    ctx.callbacks.onRawData(restoredStart('ses_e7b_c2'))
    await flush()
    expect(ctx.statusOfChild('ses_e7b_c2')).toEqual(['done'])

    // 第二波重复投递（同 child 重建 callbacks 实例——跨波重放形态）：新块诞生即第三态，
    // 反查到达后覆盖；既有 done 块不被任何 unknown 回滚
    const ctx2 = createRealHarness(OK_SUCCEEDED)
    ctx2.entities['blk_first_wave'] = {
      id: 'blk_first_wave',
      messageId: MESSAGE_ID,
      type: MessageBlockType.SUBAGENT,
      status: MessageBlockStatus.DONE,
      childSessionId: 'ses_e7b_c2',
      createdAt: '2026-10-05T00:00:00.000Z'
    }
    ctx2.callbacks.onRawData(restoredStart('ses_e7b_c2'))
    await flush()

    const statuses = ctx2.statusOfChild('ses_e7b_c2')
    expect(statuses).toContain('done')
    expect(statuses).not.toContain('unknown') // 禁降级：无任何块滞留/回退 unknown
  })
})

describe('F19 R2 ③：restored 终态块不滞留 activeBlockInfo（污染入口预防）', () => {
  afterEach(() => {
    delete (window as unknown as { api?: unknown }).api
    ;(db.message_blocks.put as unknown as ReturnType<typeof vi.fn>).mockReset()
    ;(db.message_blocks.update as unknown as ReturnType<typeof vi.fn>).mockReset()
  })

  it('restored 建块后 activeBlockInfo 为 null——stream 收尾不得以 legacy success finalize 终态块（旧实现末块滞留 ⇒ 红）', async () => {
    const ctx = createRealHarness()
    ctx.armPlaceholder('placeholder-e7c')
    ctx.callbacks.onRawData(restoredStart('ses_e7c_c1')) // 占位分支（smartBlockUpdate isComplete ⇒ 本就清空）
    ctx.callbacks.onRawData(restoredStart('ses_e7c_c2')) // 新建分支（handleBlockTransition :528 滞留）
    await flush(1)

    // 红锚：修前 activeBlockInfo = {id: blk_..._ses_e7c_c2, type: SUBAGENT}（滞留）
    expect(ctx.blockManager.activeBlockInfo).toBeNull()
  })
})
