/**
 * 2026-12-08 叶 R（续接）· D2：旧 run 终态不得清新 run intent（run 匹配门）。
 *
 * 缺陷（叶 T 对抗验证 E5④）：`useTopicRunActive`/`AgentSessionMessages` 的 terminal 监听原先
 * **忽略 `detail.runId`**，任何根终态事件都会无条件清 `runIntent`——旧 run 终态会误清「新 run
 * intent」，违背冻结 §7.2「run 匹配终态 fact ⇒ clear」。
 *
 * 判据（硬）：
 *   ① 旧 run 终态（`detail.runId` 与当前 run id 不符）⇒ 新 run intent **保留**；
 *   ② 当前 run 终态（runId 相符）⇒ intent **清除**。
 *
 * 红先证（两跑制）：
 *   RED（改前/变异）：忽略 runId ⇒ 旧 run 终态也清 intent ⇒ 断言①「保留」FAIL；
 *   GREEN：`terminalMatchesRun` 门生效 ⇒ ①保留 ②清除。
 *
 * 环境：renderer project（jsdom，纯逻辑 hook，无 React DOM / 无 module12 import）。
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 轻量 store 替身：hook 仅读 store.getState().messages（hasActiveAssistant）——避免全量 @renderer/store 导入峰值。
// 注：terminalFacts 保持真模块（本文件需 noteRunIdEvidence/currentRunIdOf 复算 run 门）。
vi.mock('@renderer/store', () => ({
  default: {
    getState: () => ({ messages: { messageIdsByTopic: {}, entities: {} } }),
    subscribe: () => () => {}
  }
}))

import {
  clearTerminalFacts,
  currentRunIdOf,
  noteRunIdEvidence
} from '@renderer/services/subagent/terminalFacts'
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

const dispatchTerminal = (detail: Record<string, unknown>): void => {
  act(() => {
    window.dispatchEvent(new CustomEvent('eureka:cluster-terminal', { detail }))
    window.dispatchEvent(new CustomEvent('eureka:session-terminal', { detail }))
  })
}

beforeEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  clearTerminalFacts()
})

afterEach(() => {
  resetRunIntents()
  resetSubagentStopIntents()
  clearTerminalFacts()
  delete (window as unknown as { api?: unknown }).api
})

describe('D2 · run 匹配门：旧 run 终态不得清新 run intent', () => {
  it('旧 run 终态（runId 不符）⇒ intent 保留；当前 run 终态（runId 相符）⇒ intent 清除', async () => {
    const root = 'runmatch-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()

    // 当前 run 身份 = 'run-current'（模拟 main 投影/子树活动已确认）。
    noteRunIdEvidence(root, 'run-current', 'new-run')
    expect(currentRunIdOf(root)).toBe('run-current')

    const { result } = renderHook(() => useTopicRunActive(root))
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
    })

    // 新 run intent 在场。
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.runActive).toBe(true)
    expect(isRunIntentActive(topicId)).toBe(true)

    // 旧 run 终态（runId 不符）⇒ 必须保留 intent（RED：改前无条件清 ⇒ 此处 FAIL）。
    dispatchTerminal({
      id: root,
      state: 'cancelled',
      endedAt: '2026-12-08T10:00:00.000Z',
      runId: 'run-old'
    })
    expect(isRunIntentActive(topicId), '旧 run 终态不得清新 run intent').toBe(true)
    expect(result.current.runActive).toBe(true)

    // 当前 run 终态（runId 相符）⇒ 清除 intent。
    dispatchTerminal({
      id: root,
      state: 'cancelled',
      endedAt: '2026-12-08T10:05:00.000Z',
      runId: 'run-current'
    })
    expect(isRunIntentActive(topicId), '当前 run 终态 ⇒ 清 intent').toBe(false)
    expect(result.current.runActive).toBe(false)
  })

  it('runId 缺失（无当前 run id）⇒ 回退按 id 清（残余 fail-soft，不失清）', async () => {
    const root = 'runmatch-fallback-root'
    const topicId = buildAgentSessionTopicId(root)
    installIdleApi()
    // 不设 currentRunId（未知）⇒ runId 缺失 ⇒ 回退清（authority 兜底口径）。
    const { result } = renderHook(() => useTopicRunActive(root))
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
    })
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.runActive).toBe(true)

    dispatchTerminal({ id: root, state: 'cancelled', endedAt: '2026-12-08T10:00:00.000Z' })
    expect(isRunIntentActive(topicId), 'runId 缺失 ⇒ 回退按 id 清').toBe(false)
  })
})
