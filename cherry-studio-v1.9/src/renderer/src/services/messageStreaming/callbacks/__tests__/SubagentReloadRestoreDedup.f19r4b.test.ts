/**
 * F19 R4b（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md §5.6-5）：
 * 「reload → 重开视图 ⇒ restore 补产帧把同一 L1 块第二次落库」红先证。
 *
 * 病理（e9_quick_store_read_20261006_230506.json 实证）：同 child 同 topic 在 Dexie
 * message_blocks 出现两行 uuid（22b12b81… / 8f726204…）。机制链：
 *   ① 视图打开时 restore 补产帧（restored:true）成为新 assistant 消息流的**首个内容帧**
 *      （messageThunk isContentBearingChunk 含 raw subagent-start）⇒ materializeAssistant
 *      ⇒ LLM_RESPONSE_CREATED ⇒ UNKNOWN 占位块（baseCallbacks.ts:135-140）；
 *   ② handleSubagentStart 走 placeholder 分支 ⇒ 落库 id = 占位 uuid。create.ts:362 的
 *      确定性键 blk_subagent_<child> 被绕过；BlockManager placeholder rekey 只认 FIFO
 *      身份，SUBAGENT 无身份 ⇒ :476-486 不触发；
 *   ③ R4a-3 逐会话占位检查依赖 store 内旧块 + messages 水合（subagentCallbacks.ts:153-167）
 *      ——reload 冷启动早期 fail-open ⇒ 第二块以新 uuid `put` ⇒ 新行（Dexie 按 id upsert
 *      无法吸收非同键写入）⇒ 每次 reload 均可能 +1。
 *
 * 修复（最小改动，方向 b + c）：
 *   b) placeholder 分支确定性键优先（smartBlockUpdate preferredId ⇒ rekeyPlaceholder）——
 *      同 child 恒同 id ⇒ put 同键 upsert 不增行（live / restored 两路统一）；
 *   c) 落库原语同身份收敛——put 后清除同 (topicId, childSessionId) 的其它 id 存量行
 *      （修复前产生的 legacy uuid 行收敛为 1；幂等；表能力缺失/测试替身跳过）。
 *
 * 测试层位与保真纪律（SubagentCoverageConsistency.test.ts 同款）：
 *   - 真 BlockManager：placeholder rekey 为**被测语义**，静态布尔假替身零区分力；
 *   - store = 形状契约 dispatch 解释器（updateOne/upsertOne/removeOne/upsertBlockReference/
 *     updateMessage{updates.blocks} 按载荷形状分派）；
 *   - Dexie = 内存行表（put 整块 upsert / update 字段级合并 / filter+bulkDelete 收敛面）；
 *   - 「reload」= 全新 store/BlockManager 面（旧块不在 store）+ messages 面**未水合**
 *     （entities 为空——fail-open 形态；slice 存在，与真实 Redux 初态一致）。
 */
import { describe, expect, it, vi } from 'vitest'

const fake = vi.hoisted(() => {
  const rows = new Map<string, Record<string, unknown>>()
  const clone = <T,>(value: T): T =>
    value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T)
  const table = {
    async put(record: { id: string }) {
      rows.set(record.id, clone(record) as Record<string, unknown>)
    },
    async update(id: string, changes: Record<string, unknown>) {
      if (!rows.has(id)) return 0
      rows.set(id, { ...(rows.get(id) as object), ...(clone(changes) as object) })
      return 1
    },
    filter(fn: (row: Record<string, unknown>) => boolean) {
      return { toArray: async () => [...rows.values()].filter(fn).map((r) => clone(r)) }
    },
    async bulkDelete(keys: string[]) {
      let n = 0
      for (const key of keys) if (rows.delete(key)) n += 1
      return n
    }
  }
  return { table, rows, reset: () => rows.clear() }
})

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
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

import { BlockManager } from '../../BlockManager'
import { createSubagentCallbacks } from '../subagentCallbacks'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

const TOPIC = 'agent-session:session_main_r4b'
const REF = (child: string) => `task_${child}`

interface ViewSession {
  callbacks: ReturnType<typeof createSubagentCallbacks>
  blockManager: BlockManager
  entities: Record<string, Record<string, unknown>>
  armPlaceholder: (id: string) => void
}

/**
 * 一次「视图打开」会话：全新 store/BlockManager 面。
 * @param hydrated false = messages 面未水合（entities 空——reload 早期 fail-open 形态）
 */
const createViewSession = (messageId: string, hydrated: boolean): ViewSession => {
  const entities: Record<string, Record<string, unknown>> = {}
  const messages: Record<string, Record<string, unknown>> = {
    [messageId]: { id: messageId, topicId: TOPIC, blocks: [] as string[] }
  }

  // 形状契约派发解释器（RTK action 载荷形状分派；非按实现分支镜像）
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
      entities[row.id as string] = {
        ...(entities[row.id as string] ?? { id: row.id }),
        ...(row.changes as object),
        id: row.id
      }
      return
    }
    if ('messageId' in row && 'updates' in row) {
      // newMessagesActions.updateMessage（rekey 的 blocks 保位替换面）
      const msg = messages[row.messageId as string]
      const blocks = (row.updates as { blocks?: string[] })?.blocks
      if (msg && Array.isArray(blocks)) msg.blocks = [...blocks]
      return
    }
    if ('id' in row && 'type' in row && 'status' in row) {
      entities[row.id as string] = { ...row }
      const msg = messages[messageId]
      const blocks = msg.blocks as string[]
      if (!blocks.includes(row.id as string)) blocks.push(row.id as string)
      return
    }
    if ('messageId' in row && 'blockId' in row) {
      const msg = messages[row.messageId as string]
      if (msg) {
        const blocks = msg.blocks as string[]
        if (!blocks.includes(row.blockId as string)) blocks.push(row.blockId as string)
      }
    }
  }

  const blockManager = new BlockManager({
    dispatch: dispatch as never,
    getState: (() => ({
      messageBlocks: { entities },
      messages: { entities: hydrated ? messages : {} }
    })) as never,
    saveUpdatedBlockToDB: vi.fn().mockResolvedValue(undefined),
    saveUpdatesToDB: vi.fn().mockResolvedValue(undefined),
    assistantMsgId: messageId,
    topicId: TOPIC,
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn()
  })

  const callbacks = createSubagentCallbacks({
    blockManager: blockManager as never,
    assistantMsgId: messageId,
    topicId: TOPIC,
    getState: (() => ({
      messageBlocks: { entities },
      messages: { entities: hydrated ? messages : {} }
    })) as never
  })

  const armPlaceholder = (id: string) => {
    entities[id] = {
      id,
      messageId,
      type: MessageBlockType.UNKNOWN,
      status: MessageBlockStatus.PROCESSING,
      createdAt: new Date().toISOString()
    }
    ;(messages[messageId].blocks as string[]).push(id)
    // onLLMResponseCreated 形态（baseCallbacks.ts:135-140 / handleBlockTransition:527-528）
    blockManager.lastBlockType = MessageBlockType.UNKNOWN
    blockManager.activeBlockInfo = { id, type: MessageBlockType.UNKNOWN }
  }

  return { callbacks, blockManager, entities, armPlaceholder }
}

const restoredStart = (child: string) => ({
  type: 'subagent-start' as const,
  restored: true,
  subagent: { name: 'eureka', kind: 'task' },
  ref: REF(child),
  childSessionId: child,
  parentSessionId: 'session_parent_r4b',
  task: '嵌套委派 (@eureka subagent)'
})

const liveStart = (child: string) => ({
  type: 'subagent-start' as const,
  subagent: { name: 'eureka', kind: 'task' },
  ref: REF(child),
  childSessionId: child,
  parentSessionId: 'session_parent_r4b',
  task: '嵌套委派 (@eureka subagent)'
})

const rowsFor = (child: string) =>
  [...fake.rows.values()].filter(
    (r) => r.type === MessageBlockType.SUBAGENT && r.childSessionId === child &&
      (r.metadata as { topicId?: string } | undefined)?.topicId === TOPIC
  )

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

describe('F19 R4b：reload 后 restore 重复落库（R4a-3 fail-open 形态）', () => {
  it('T1 红→绿：reload 后 restore（messages 未水合）⇒ 同 child 同 topic Dexie 恒 1 行（确定性键 upsert）', async () => {
    fake.reset()
    const CHILD = 'session_1791298564612_iceaqi15p'

    // 视图打开 #1：restore 补产帧消费 UNKNOWN 占位（live 实证首行 22b12b81… 同机制）
    const view1 = createViewSession('msg-r4b-1', true)
    view1.armPlaceholder('ph-r4b-1')
    view1.callbacks.onRawData(restoredStart(CHILD))
    await flush()
    expect(rowsFor(CHILD).length, '器械自检：首视图确已落 1 行').toBe(1)

    // reload：全新 store/BlockManager + messages 未水合 ⇒ R4a-3 逐会话检查 fail-open
    const view2 = createViewSession('msg-r4b-2', false)
    view2.armPlaceholder('ph-r4b-2')
    view2.callbacks.onRawData(restoredStart(CHILD))
    await flush()

    // 红锚（修前）：view2 落库 id = ph-r4b-2（新 uuid）⇒ 2 行
    expect(rowsFor(CHILD).length, 'T1：重开视图不重复落库').toBe(1)
    expect([...fake.rows.keys()], 'T1：行 id 恒为确定性键').toEqual([`blk_subagent_${CHILD}`])
    // store 面单块 + 第三态语义不变（restored ⇒ UNKNOWN）
    expect(Object.keys(view2.entities)).toEqual([`blk_subagent_${CHILD}`])
    const block = view2.entities[`blk_subagent_${CHILD}`]
    expect(block.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(String(block.decision)).toContain('重放')
  })

  it('T2 红→绿：同身份 legacy uuid 存量行（live 实证两行形态）在 restore 落库后收敛为 1 行', async () => {
    fake.reset()
    const CHILD = 'session_1791298564612_iceaqi15p'
    // live 实证存量：同 child 同 topic 两行 uuid
    for (const legacyId of ['22b12b81-2576-4008-b7a7-a536db5f0d20', '8f726204-993a-499d-a968-dd80d7346985']) {
      fake.rows.set(legacyId, {
        id: legacyId,
        messageId: 'msg-legacy',
        type: MessageBlockType.SUBAGENT,
        status: 'done',
        childSessionId: CHILD,
        ref: REF(CHILD),
        createdAt: '2026-10-06T22:00:00.000Z',
        metadata: { topicId: TOPIC }
      })
    }

    const view = createViewSession('msg-r4b-legacy', false)
    view.armPlaceholder('ph-r4b-legacy')
    view.callbacks.onRawData(restoredStart(CHILD))
    await flush()

    // 红锚（修前）：新 uuid 行叠加 ⇒ 3 行；绿：确定性键写入 + 同身份 legacy 清除 ⇒ 1 行
    expect(rowsFor(CHILD).length, 'T2：同身份存量行收敛').toBe(1)
    expect([...fake.rows.keys()]).toEqual([`blk_subagent_${CHILD}`])
  })

  it('T3 边界钉：live 帧（首内容=占位转换）同样落确定性键——两路径统一 id 空间', async () => {
    fake.reset()
    const CHILD = 'session_r4b_live_first'
    const view = createViewSession('msg-r4b-live', true)
    view.armPlaceholder('ph-r4b-live')
    view.callbacks.onRawData(liveStart(CHILD))
    await flush()

    // 红锚（修前）：行 id = ph-r4b-live（uuid）⇒ 后续 reload 补产无法同键 upsert
    expect([...fake.rows.keys()]).toEqual([`blk_subagent_${CHILD}`])
    expect(view.entities[`blk_subagent_${CHILD}`]?.status).toBe(MessageBlockStatus.WRITING)
  })

  it('T4 配对回归：确定性重键后 finish 仍按 childSessionId 配对（配对表存实际落库 id）', async () => {
    fake.reset()
    const CHILD = 'session_r4b_finish'
    const view = createViewSession('msg-r4b-fin', true)
    view.armPlaceholder('ph-r4b-fin')
    view.callbacks.onRawData(restoredStart(CHILD))
    await flush()

    // 【旧口径引文（R1-2 反转前，逐字保留）】
    //   原文：`{ type: 'subagent-finish', ref: REF(CHILD), childSessionId: CHILD,
    //          anchorPath: 'a.md', decision: 'ok' }`（无 status）
    //   + `expect(block?.status).toBe(MessageBlockStatus.DONE)`。
    //   旧口径：finish 缺省 ⇒ DONE；R1-2 反转为 UNKNOWN。
    // 本用例意图 = 确定性重键后按 childSessionId 配对（与状态词表无关）
    // ⇒ 补显式完成证据 `status: 'completed'`，配对意图零变化。
    view.callbacks.onRawData({
      type: 'subagent-finish',
      ref: REF(CHILD),
      childSessionId: CHILD,
      anchorPath: 'a.md',
      decision: 'ok',
      status: 'completed'
    })
    await flush()

    const block = view.entities[`blk_subagent_${CHILD}`]
    expect(block?.status).toBe(MessageBlockStatus.DONE)
    expect(block?.anchorPath).toBe('a.md')
    expect(block?.decision).toBe('ok')
  })
})
