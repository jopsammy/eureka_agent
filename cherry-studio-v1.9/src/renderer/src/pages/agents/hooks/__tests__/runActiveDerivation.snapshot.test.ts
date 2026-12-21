/**
 * 2026-12-08 叶 R（续接 · §7.2-bis F）：runActive 派生 · 历史快照不误显 + 资源降载。
 *
 * 症状③④：历史快照（`loadAgentSessionMessagesThunk`）也会把 topic `loading` 置 true，但**不是真实 run**。
 * 新派生用 `useTopicRunActive`（runIntent ∨ authority ∨ probe），快照**不置 runIntent**，authority/probe 皆 false
 * ⇒ `runActive=false / buttonMode='send'`。`hasActiveAssistant` 只**阻止清 intent**，**不置** runActive——
 * 故即便快照残留一条 processing assistant，无 runIntent/authority/probe 也不得点亮暂停键。
 *
 * 资源降载（F）：**不导入全量 `@renderer/store`**（适配器 2048 墙 BLOCKED 根因）；改轻量 mock
 * `@renderer/store`（仅 getState().messages）+ `terminalFacts` 轻量替身。目标：适配器证据不再 BLOCKED。
 *
 * 红先证（两跑制）：RED——若派生读 `loading` 或让 hasActiveAssistant 直接置 runActive，本用例断言 `send` 必 FAIL；
 *                   GREEN——快照 loading=true/残留 assistant 但无 runIntent/authority ⇒ send。
 *
 * 环境：jsdom `renderer`，纯逻辑 hook。
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  // 历史快照投影：一条 assistant（可设 success / processing）；loading 概念在快照层，hook 不读取。
  state: {
    messages: {
      messageIdsByTopic: {} as Record<string, string[]>,
      entities: {} as Record<string, { id: string; role: string; status?: string }>
    }
  }
}))

// 轻量 store 替身（避免全量 @renderer/store 导入峰值 2288MB）。
vi.mock('@renderer/store', () => ({
  default: {
    getState: () => hoisted.state,
    subscribe: () => () => {}
  }
}))

// 轻量 terminalFacts 替身（本文件不测 run 门）。
vi.mock('@renderer/services/subagent/terminalFacts', () => ({
  currentRunIdOf: () => null,
  currentRunStartOf: () => null
}))

import { isRunIntentActive, markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
import { resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { useTopicRunActive } from '../useTopicRunActive'

const installIdleApi = (): void => {
  ;(window as unknown as { api?: unknown }).api = {
    agentSessionStream: {
      getKernelRunningState: vi.fn(async () => ({ running: false })),
      clusterSubtreeActivity: vi.fn(async () => ({ runningSessionIds: [], activityUnknown: false }))
    }
  }
}

beforeEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  hoisted.state = { messages: { messageIdsByTopic: {}, entities: {} } }
})

afterEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  delete (window as unknown as { api?: unknown }).api
})

const flush = async (): Promise<void> => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
}

describe('runActive 派生 · 历史快照不误显（症状③④）', () => {
  it('快照 assistant=success + 无 runIntent/authority ⇒ runActive=false / send', async () => {
    const root = 'snap-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()
    // 历史快照：assistant 终态 success（非活动）。
    hoisted.state.messages.messageIdsByTopic[topicId] = ['a1']
    hoisted.state.messages.entities = { a1: { id: 'a1', role: 'assistant', status: 'success' } }

    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    // 反事实：若误把快照 loading/assistant 当 run（旧 canAbort），此处会是 'pause'。
    expect(result.current.runActive).toBe(false)
    expect(result.current.buttonMode).toBe('send')
    expect(isRunIntentActive(topicId)).toBe(false)
  })

  it('快照残留 processing assistant 但无 runIntent/authority ⇒ 仍 send（hasActiveAssistant 不置 runActive）', async () => {
    const root = 'snap-stale-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()
    hoisted.state.messages.messageIdsByTopic[topicId] = ['a1']
    hoisted.state.messages.entities = { a1: { id: 'a1', role: 'assistant', status: 'processing' } }

    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    expect(result.current.runActive, 'stale processing 快照不得点亮按钮（无 runIntent）').toBe(false)
    expect(result.current.buttonMode).toBe('send')

    // 正例对照（判据非恒真）：真实 send 置 runIntent ⇒ pause。
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.buttonMode).toBe('pause')
  })
})
