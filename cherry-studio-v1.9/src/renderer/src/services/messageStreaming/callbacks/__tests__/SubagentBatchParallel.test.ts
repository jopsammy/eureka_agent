/**
 * 委派块并列配对主键 —— 先红后绿用例（f14 SB4 / E56）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
 * 依据：plans/01 §5.2（消灭单指针族：`refToBlockIdMap` 以 ref 为主键 ⇒ ref 冲突静默丢块）
 *       /§5.1（并列语义：主键 = childSessionId 唯一）；spec §五 IV1（同一性）。
 *
 * 红主断言（修前红）：两条 start 共享同一 `ref`、不同 `childSessionId`（渲染层契约允许——
 * `useDelegatedSubagentBlocks` 明示「不按 ref 去重」）⇒ 现状 `refToBlockIdMap` 以 ref 为键，
 * 第二条命中缓存被 `duplicate ref, skip create` ⇒ **只建 1 块（丢块）**。
 *
 * 测试环境：renderer-browser（真实 Chromium，AGENTS.md §4.8；vi.mock 用 @renderer alias）。
 */
import { describe, expect, it, vi } from 'vitest'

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

import { createSubagentCallbacks } from '../subagentCallbacks'

const MESSAGE_ID = 'msg-1'
const TOPIC_ID = 'topic-1'

const createFakeBlockManager = () => {
  const handleBlockTransition = vi.fn().mockResolvedValue(undefined)
  const smartBlockUpdate = vi.fn()
  return {
    blockManager: {
      hasInitialPlaceholder: false,
      initialPlaceholderBlockId: null,
      handleBlockTransition,
      smartBlockUpdate
    },
    handleBlockTransition,
    smartBlockUpdate
  }
}

const createCallbacks = () => {
  const fake = createFakeBlockManager()
  const callbacks = createSubagentCallbacks({
    blockManager: fake.blockManager as never,
    assistantMsgId: MESSAGE_ID,
    topicId: TOPIC_ID,
    getState: () => ({ messageBlocks: { entities: {} } }) as never
  })
  return { callbacks, ...fake }
}

describe('N 路并列配对主键（§5.2 主键=childSessionId）', () => {
  it('同 ref 不同 childSessionId → 各自建块（不丢块）', () => {
    const { callbacks, handleBlockTransition } = createCallbacks()

    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' },
      childSessionId: 'ses_c1',
      parentSessionId: 'ses_p1'
    })
    callbacks.onRawData({
      type: 'subagent-start',
      ref: 'S2:步1', // 同 ref（跨回合/并发重放）
      subagent: { name: 'Homura', kind: 'governance' },
      childSessionId: 'ses_c2', // 不同 childSessionId ⇒ 独立委派
      parentSessionId: 'ses_p1'
    })

    // 修前：第二条命中 ref 缓存被 skip ⇒ 1 次；修后：主键 = childSessionId ⇒ 2 次
    expect(handleBlockTransition).toHaveBeenCalledTimes(2)
    const ids = handleBlockTransition.mock.calls.map((c) => (c[0] as { childSessionId: string }).childSessionId)
    expect(ids).toEqual(['ses_c1', 'ses_c2'])
  })

  it('真正重复（同 childSessionId）仍幂等 skip', () => {
    const { callbacks, handleBlockTransition } = createCallbacks()
    const frame = {
      type: 'subagent-start' as const,
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' },
      childSessionId: 'ses_c1',
      parentSessionId: 'ses_p1'
    }
    callbacks.onRawData(frame)
    callbacks.onRawData(frame)
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
  })

  it('N=8 并列（不同 childSessionId）→ 8 次建块', () => {
    const { callbacks, handleBlockTransition } = createCallbacks()
    for (let i = 1; i <= 8; i++) {
      callbacks.onRawData({
        type: 'subagent-start',
        ref: 'S2:步' + i,
        subagent: { name: 'eureka', kind: 'task' },
        childSessionId: 'ses_c' + i,
        parentSessionId: 'ses_p1'
      })
    }
    expect(handleBlockTransition).toHaveBeenCalledTimes(8)
  })
})
