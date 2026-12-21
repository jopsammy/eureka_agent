/**
 * 叶 T · 独立对抗验证（渲染投影）· 红侧：E5④「旧 run 终态不得复活/影响新 run」。
 *
 * 来源：方案 §7.2 冻结契约明确要求——「清/补消费者：run 匹配终态 fact（用
 * `runGate.decideV2FactRunGate` 判『属于当前 run』）⇒ clearRunIntent」。即：终态事件必须带
 * run 身份匹配（runId）才可清新 run 的意图。
 *
 * 实测偏差：`useTopicRunActive.ts` 的 `eureka:cluster-terminal/session-terminal` 监听仅校验
 * `detail.id === rootSessionId && state∈{cancelled,failed}`，**忽略 detail.runId**（该字段由
 * `useClusterTreeActions.ts:501` 实际派发），因此一条**旧 run** 的迟到终态事件会无条件清除
 * **新 run** 的 runIntent ⇒ 新 run 的停止键被旧终态误收（症状④「旧 terminal 影响新 run」）。
 *
 * ⚠️ 本文件当前为 **RED = 缺陷在场**：旧 run 终态事件派发后 `runActive` 变 false（应保持 true）。
 *    修复后（按 runId run-match）本用例应转绿。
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

import { isRunIntentActive, markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
import { resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { useTopicRunActive } from '../useTopicRunActive'

type StreamStub = {
  getKernelRunningState: ReturnType<typeof vi.fn>
  clusterSubtreeActivity: ReturnType<typeof vi.fn>
}

const installIdleApi = (): void => {
  const api: StreamStub = {
    getKernelRunningState: vi.fn(async () => ({ running: false })),
    clusterSubtreeActivity: vi.fn(async () => ({ runningSessionIds: [] as string[], activityUnknown: false }))
  }
  ;(window as unknown as { api?: { agentSessionStream?: StreamStub } }).api = { agentSessionStream: api }
}

const flush = async (): Promise<void> => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
    await Promise.resolve()
    await Promise.resolve()
  })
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

describe('叶 T 对抗（渲染红侧）：E5④ 旧 run 终态不影响新 run', () => {
  it('新 run 置 intent 后，旧 run 的迟到 terminal 事件（runId=run-OLD）不得清新 run（runActive 应仍 true）', async () => {
    const root = 't-e5d-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()

    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    // 新 run2 起跑（send 置 intent）。
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.runActive, 'run2 进行中').toBe(true)
    expect(isRunIntentActive(topicId)).toBe(true)

    // 旧 run1 的迟到终态事件（detail.runId 可区分旧 run；实际派发见 useClusterTreeActions.ts:501）。
    act(() => {
      window.dispatchEvent(
        new CustomEvent('eureka:session-terminal', {
          detail: { id: root, state: 'cancelled', runId: 'run-OLD' }
        })
      )
    })
    await flush()

    // 硬判据（方案 §7.2「run 匹配终态 fact」）：旧 run 终态不得清新 run 意图。
    expect(isRunIntentActive(topicId), '旧 run 终态不得清新 run 的 runIntent').toBe(true)
    expect(result.current.runActive, '旧 run 终态不得使新 run 停止键消失').toBe(true)
  })

  it('对照（非恒真）：不同 id 的 terminal 事件不影响本 topic', async () => {
    const root = 't-e5d-ctrl'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()
    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    act(() => {
      window.dispatchEvent(
        new CustomEvent('eureka:session-terminal', {
          detail: { id: 'other-session', state: 'cancelled', runId: 'run-x' }
        })
      )
    })
    await flush()
    expect(result.current.runActive, '其他 id 事件不影响本 topic').toBe(true)
    expect(isRunIntentActive(topicId)).toBe(true)
  })
})
