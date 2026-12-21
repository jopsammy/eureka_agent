/**
 * 委派块归属键贯通 —— 先红后绿用例（f8-delegation-presentation / T2 规则 2）。
 *
 * 变更文档：.trae/documents/20260914_模块8_委派归属键贯通.md
 * 来源断面：.trae/specs/f8-delegation-presentation/tasks.md §一 T2 闭合判据
 *           ① 新建委派块时字段非空（有归属）／显式 null（无归属，不得丢字段）
 *           ② 单测覆盖"有归属/无归属"两路
 *          spec.md §四不变量 I4（未归属 → 占位呈现）+ §五规则 2（归属键贯通）
 *
 * 字段命名（复用约定）：规则 2 的 `delegationId`/`parentDelegationId` 复用既有等价字段
 * `childSessionId`/`parentSessionId`（见变更文档第一章"字段命名选择"），不引入重复字段名。
 *
 * 测试层位：委派块工厂 `createSubagentBlock`（块字段契约唯一出口）
 *           + `subagent-start` 事件 → `createSubagentCallbacks.onRawData` → 块落 store 的贯通链。
 * 测试环境：权威 project renderer-browser（真实 Chromium，AGENTS.md §4.8）。
 *           vi.mock 一律用 @renderer alias 形式（同 §4.8 约束 2）。
 */
import { describe, expect, it, vi } from 'vitest'

// ---- 依赖桩（Browser Mode：vi.mock 一律用 @renderer alias 形式）----
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT', SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn(), off: vi.fn() }
}))

// f8 收口（三）：start 落库原语由整块 bulkPut 改为字段级 put（create）⇒ 桩面补 put。
// 仅补桩面，不改动本文件任何断言（原断言只覆盖 handleBlockTransition/smartBlockUpdate 入参）。
vi.mock('@renderer/databases', () => ({
  default: { message_blocks: { put: vi.fn().mockResolvedValue(undefined), bulkPut: vi.fn().mockResolvedValue(undefined) } }
}))

import { createSubagentCallbacks } from '../subagentCallbacks'
import { createSubagentBlock } from '@renderer/utils/messageUtils/create'

const MESSAGE_ID = 'msg-1'
const TOPIC_ID = 'topic-1'

/** 捕获式假 BlockManager：无 placeholder 走 handleBlockTransition，有 placeholder 走 smartBlockUpdate。 */
const createFakeBlockManager = (hasPlaceholder = false) => {
  const handleBlockTransition = vi.fn().mockResolvedValue(undefined)
  const smartBlockUpdate = vi.fn()
  return {
    blockManager: {
      hasInitialPlaceholder: hasPlaceholder,
      initialPlaceholderBlockId: hasPlaceholder ? 'placeholder-1' : null,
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
    // 仅取 onRawData 路径；BlockManager 以捕获桩替代（非被测对象）
    blockManager: fake.blockManager as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities: {} } }) as never
  })
  return { callbacks, ...fake }
}

// ============ 断言组 1：块工厂的归属键契约（有归属 / 无归属 / 空串） ============
describe('createSubagentBlock 归属键契约（规则 2 / I4）', () => {
  it('有归属：childSessionId / parentSessionId 均为真值', () => {
    const block = createSubagentBlock(MESSAGE_ID, {
      subagent: { name: 'Homura', kind: 'governance' },
      ref: 'S2:步1',
      task: '写入治理锚点 S2:步1',
      childSessionId: 'ses_child_1',
      parentSessionId: 'ses_parent_1'
    })

    expect(block.childSessionId).toBe('ses_child_1')
    expect(block.parentSessionId).toBe('ses_parent_1')
  })

  it('无归属（字段缺省）：两键必须存在且为 null，不得为 undefined/缺失', () => {
    const block = createSubagentBlock(MESSAGE_ID, {
      subagent: { name: 'Homura', kind: 'governance' },
      ref: 'S2:步1',
      task: '写入治理锚点 S2:步1'
    })

    // 红归因锚（状态快照）：pre-fix 下两键值为 undefined
    expect('childSessionId' in block, `keys=${Object.keys(block).join(',')}`).toBe(true)
    expect('parentSessionId' in block, `keys=${Object.keys(block).join(',')}`).toBe(true)
    expect(block.childSessionId).toBeNull()
    expect(block.parentSessionId).toBeNull()
  })

  it('无归属（childSessionId 为空串）：归一化为 null（空串 ≠ 有效委派子会话）', () => {
    const block = createSubagentBlock(MESSAGE_ID, {
      subagent: { name: 'Homura', kind: 'governance' },
      ref: 'S2:步1',
      task: '写入治理锚点 S2:步1',
      childSessionId: '',
      parentSessionId: ''
    })

    expect(block.childSessionId).toBeNull()
    expect(block.parentSessionId).toBeNull()
  })
})

// ============ 断言组 2：事件 → 块创建/更新 → store 的贯通链 ============
describe('subagent-start 事件归属键贯通（onRawData → 块落 store）', () => {
  it('有归属：事件 childSessionId/parentSessionId 贯通到所建委派块', () => {
    const { callbacks, handleBlockTransition } = createCallbacks(false)

    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' },
      task: '写入治理锚点 S2:步1',
      childSessionId: 'ses_child_1',
      parentSessionId: 'ses_parent_1'
    })

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const block = handleBlockTransition.mock.calls[0][0] as Record<string, unknown>
    expect(block.childSessionId).toBe('ses_child_1')
    expect(block.parentSessionId).toBe('ses_parent_1')
  })

  it('无归属：事件缺键时委派块仍保留两键且为 null（下游 T3/T4 未归属占位判据）', () => {
    const { callbacks, handleBlockTransition } = createCallbacks(false)

    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步2',
      subagent: { name: 'Homura', kind: 'governance' },
      task: '写入治理锚点 S2:步2'
    })

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const block = handleBlockTransition.mock.calls[0][0] as Record<string, unknown>
    expect('childSessionId' in block).toBe(true)
    expect('parentSessionId' in block).toBe(true)
    expect(block.childSessionId).toBeNull()
    expect(block.parentSessionId).toBeNull()
  })

  it('占位符分支：无归属时写入 store 的 changes 仍保留两键且为 null', () => {
    const { callbacks, smartBlockUpdate } = createCallbacks(true)

    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步3',
      subagent: { name: 'Homura', kind: 'governance' },
      task: '写入治理锚点 S2:步3'
    })

    expect(smartBlockUpdate).toHaveBeenCalledTimes(1)
    const changes = smartBlockUpdate.mock.calls[0][1] as Record<string, unknown>
    expect('childSessionId' in changes).toBe(true)
    expect('parentSessionId' in changes).toBe(true)
    expect(changes.childSessionId).toBeNull()
    expect(changes.parentSessionId).toBeNull()
  })
})
