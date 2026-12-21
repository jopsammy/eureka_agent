/**
 * 2026-12-08 叶 R（终止按钮幂等修复）· 按钮三态 send→pause→send。
 *
 * 症状③：输入后按钮出现；终态后收回。派生三态（冻结公式，见方案 §7.2）：
 *   buttonMode := stopOverlay ? 'stopping' : (runActive ? 'pause' : 'send')
 *
 * 红先证：RED——若 send 未同步置 runIntent，markRunIntent 后仍为 'send' 断言必 FAIL；
 *         GREEN——mark ⇒ 'pause'；clear ⇒ 'send'（三态翻转）。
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

import { clearRunIntent, markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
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
})

afterEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  delete (window as unknown as { api?: unknown }).api
})

describe('输入栏按钮三态 send→pause→send', () => {
  it('markRunIntent ⇒ pause；clearRunIntent ⇒ send', async () => {
    const root = 'toggle-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()

    const { result } = renderHook(() => useTopicRunActive(root))
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
    })
    expect(result.current.buttonMode).toBe('send')

    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.runActive).toBe(true)
    expect(result.current.buttonMode).toBe('pause')

    act(() => clearRunIntent(topicId))
    expect(result.current.runActive).toBe(false)
    expect(result.current.buttonMode).toBe('send')
  })
})
