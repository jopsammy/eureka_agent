/**
 * 2026-12-08 叶 R（终止按钮幂等修复）· 重挂载恢复（症状②③）。
 *
 * 重挂载后 runIntent 内存丢失，但根仍在跑（authority `runningSessionIds` 含 root /
 * mount `getKernelRunningState.running`）。派生须恢复 runActive 并**补种 runIntent**。
 *
 * 红先证：RED——若恢复路径缺失，mount 后 buttonMode 仍为 'send' / runIntent=false 断言必 FAIL；
 *         GREEN——authority/probe=running ⇒ runActive=true + runIntent 补种。
 *
 * 环境：renderer project（jsdom，纯逻辑 hook）。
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

import { isRunIntentActive, resetRunIntents } from '@renderer/store/runIntent'
import { resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { useTopicRunActive } from '../useTopicRunActive'

beforeEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
})

afterEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  delete (window as unknown as { api?: unknown }).api
})

describe('重挂载恢复：mount authority=running', () => {
  it('authority/probe=running ⇒ runActive 恢复 + 补种 runIntent', async () => {
    const root = 'remount-root'
    const topicId = buildAgentSessionTopicId(root)
    ;(window as unknown as { api?: unknown }).api = {
      agentSessionStream: {
        getKernelRunningState: vi.fn(async () => ({ running: true })),
        clusterSubtreeActivity: vi.fn(async () => ({ runningSessionIds: [root], activityUnknown: false }))
      }
    }

    // 初始无 runIntent（模拟重挂载丢失）。
    expect(isRunIntentActive(topicId)).toBe(false)

    const { result } = renderHook(() => useTopicRunActive(root))
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
      await Promise.resolve()
    })

    expect(result.current.runActive).toBe(true)
    expect(result.current.buttonMode).toBe('pause')
    expect(result.current.runIntent).toBe(true)
    expect(isRunIntentActive(topicId)).toBe(true)
  })
})
