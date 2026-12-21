/**
 * 2026-12-08 叶 R（终止按钮幂等修复）· 连点停止幂等合并（症状①）。
 *
 * 消费方（Inputbar `abortAgentSession`）以 `stopActionEnabled = runActive ∧ ¬stopOverlay`
 * 门控：stopping 期间（stopOverlay=true）重复点击早退，不重复发 stop intent / interrupt。
 *
 * 红先证：RED——若门控缺失（始终可动作），连点 2 次 actions 会 =2，断言 =1 必 FAIL；
 *         GREEN——首点（stopActionEnabled 真）后进入 stopping overlay，次点被合并 ⇒ actions=1。
 *
 * 环境：renderer project（jsdom，纯逻辑 hook；以 hook 门控模拟消费方）。
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 轻量 store 替身：hook 仅读 store.getState().messages（hasActiveAssistant）——避免全量 @renderer/store 导入峰值。
vi.mock('@renderer/store', () => ({
  default: {
    getState: () => ({ messages: { messageIdsByTopic: {}, entities: {} } }),
    subscribe: () => () => {}
  }
}))

import { markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
import { markSubagentStopIntents, resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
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
})

afterEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  delete (window as unknown as { api?: unknown }).api
})

describe('连点停止幂等合并（stopActionEnabled 门控）', () => {
  it('连点 onPause 2 次 ⇒ 仅 1 次 stop 动作', async () => {
    const root = 'stop-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()

    const { result } = renderHook(() => useTopicRunActive(root))
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
    })

    // 模拟真实 run 进行中。
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.stopActionEnabled).toBe(true)

    let actions = 0
    // 消费方语义：仅当 stopActionEnabled 时执行 stop 动作并登记 stopping overlay。
    const onPause = (): void => {
      if (!result.current.stopActionEnabled) return
      actions += 1
      markSubagentStopIntents([root])
    }

    act(() => onPause())
    act(() => onPause())

    expect(actions).toBe(1)
    expect(result.current.stopOverlay).toBe(true)
    expect(result.current.buttonMode).toBe('stopping')
    expect(result.current.stopActionEnabled).toBe(false)
  })
})
