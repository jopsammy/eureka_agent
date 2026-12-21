/**
 * 2026-12-08 叶 R（续接 · §7.2-bis）：authority not-running 不得单独清 intent（症状③启动窗竞态）。
 *
 * 缺陷（主线程复核）：初版 authority 轮询在 `runningSessionIds` 不含 root 时累计 2 轮即无条件
 * `clearRunIntent`，未看 `activity.active` / `hasActiveAssistant` / intent 年龄 ⇒
 *   - 启动窗（kernel 未登记 busy、`runningSessionIds=[]` 但 `activity.active=true`）误清 send 刚置的 intent；
 *   - `mark → assistant 入 store` 窗口（无 active assistant、age<grace）误清。
 * ⇒ 按钮消失（症状③）。
 *
 * 覆盖：
 *   R_new1 slow-start keeps button —— authority 连续 3 轮 {active:true, running:[], unknown:false} + assistant=pending ⇒ intent 保持。
 *   R_new2 mark→assistant window   —— mark 后无 assistant，authority not-running 3 轮（age<grace）⇒ intent 保持。
 *   R_new3 natural completion     —— assistant→success + authority not-running 2 轮（seenActive 后）⇒ intent 清除。
 *
 * 红先证（两跑制）：
 *   R_new1 / R_new2 在**未修代码**上断言必 FAIL（authority 忽略 active / 无 grace ⇒ 2 轮误清）。
 *   R_new3 为自然完成收回守护（未修代码因过度清亦"绿"，修后沿自然完成路径仍绿；以「禁用自然完成清」变异证可红）。
 *
 * 环境：jsdom `renderer`，纯逻辑 hook；轻量 mock `@renderer/store` / `terminalFacts`（降导入面，避免 RSS 峰值）。
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  authority: {
    active: false,
    runningSessionIds: [] as string[],
    activityUnknown: false
  },
  state: {
    messages: {
      messageIdsByTopic: {} as Record<string, string[]>,
      entities: {} as Record<string, { id: string; role: string; status?: string }>
    }
  }
}))

// 轻量 store 替身：hook 只读 store.getState().messages（hasActiveAssistant 谓词）。避免全量 @renderer/store 导入峰值。
vi.mock('@renderer/store', () => ({
  default: {
    getState: () => hoisted.state,
    subscribe: () => () => {}
  }
}))

// 轻量 terminalFacts 替身：仅 D2 清 intent 消费（本文件不测 D2）。
vi.mock('@renderer/services/subagent/terminalFacts', () => ({
  currentRunIdOf: () => null,
  currentRunStartOf: () => null
}))

import { isRunIntentActive, markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
import { resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { useTopicRunActive } from '../useTopicRunActive'

const AUTHORITY_POLL_MS = 2_000

const installApi = (): void => {
  ;(window as unknown as { api?: unknown }).api = {
    agentSessionStream: {
      getKernelRunningState: vi.fn(async () => ({ running: false })),
      clusterSubtreeActivity: vi.fn(async () => hoisted.authority)
    }
  }
}

const setAssistant = (topicId: string, status: string | null): void => {
  if (status === null) {
    hoisted.state.messages.messageIdsByTopic[topicId] = []
    hoisted.state.messages.entities = {}
    return
  }
  hoisted.state.messages.messageIdsByTopic[topicId] = ['a1']
  hoisted.state.messages.entities = { a1: { id: 'a1', role: 'assistant', status } }
}

/** 冲刷 mount 即时 tick（async query 的微任务）。 */
const flushMountTick = async (): Promise<void> => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
}

/** 推进 n 个 authority 轮询周期（fake timers）。 */
const advanceRounds = async (rounds: number): Promise<void> => {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await vi.advanceTimersByTimeAsync(AUTHORITY_POLL_MS + 1)
    })
  }
}

beforeEach(() => {
  vi.useFakeTimers()
  resetRunIntents()
  resetSubagentStopIntents()
  hoisted.authority = { active: false, runningSessionIds: [], activityUnknown: false }
  hoisted.state = { messages: { messageIdsByTopic: {}, entities: {} } }
  installApi()
})

afterEach(() => {
  vi.useRealTimers()
  resetRunIntents()
  resetSubagentStopIntents()
  delete (window as unknown as { api?: unknown }).api
})

describe('§7.2-bis · authority not-running 不得单独清 intent（症状③）', () => {
  it('R_new1 slow-start keeps button：authority 连续 3 轮 {active:true, running:[], unknown:false} + assistant=pending ⇒ intent 保持 / 按钮可见', async () => {
    const root = 'rs-slow-start'
    const topicId = buildAgentSessionTopicId(root)
    // §7.2-ter：子树 `active` **不再**保根 intent（本案 intent 保持来自 `assistant=pending`（hasActiveAssistant），
    // 而非 activity.active）——故移除 activityActive 守卫后本案仍绿。
    hoisted.authority = { active: true, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, 'pending')
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick()
    await advanceRounds(3)

    expect(isRunIntentActive(topicId), '启动窗正证据(active=true) ⇒ 不得清 intent').toBe(true)
    expect(result.current.runActive, '按钮保持可见').toBe(true)
    expect(result.current.buttonMode).toBe('pause')
  })

  it('R_new2 mark→assistant window：mark 后无 assistant、authority not-running 3 轮（age<grace）⇒ intent 保持', async () => {
    const root = 'rs-mark-window'
    const topicId = buildAgentSessionTopicId(root)
    hoisted.authority = { active: false, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, null) // assistant 尚未 materialize
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick()
    await advanceRounds(3) // 3×2s = 6s < 10s grace

    expect(isRunIntentActive(topicId), 'grace 窗内（无 active assistant）⇒ 不得清 intent').toBe(true)
    expect(result.current.runActive).toBe(true)
  })

  it('R_new3 natural completion：assistant→success + authority not-running 2 轮（seenActive 后）⇒ intent 清除 / 按钮消失', async () => {
    const root = 'rs-natural-done'
    const topicId = buildAgentSessionTopicId(root)
    hoisted.authority = { active: false, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, 'processing') // run 确已跑起来（seenActive）
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick() // 首 tick 见 assistant=processing ⇒ seenActive=true
    expect(result.current.runActive).toBe(true)

    // 自然完成：assistant → success，随后 authority 连续 2 轮 not-running。
    act(() => setAssistant(topicId, 'success'))
    await advanceRounds(2)

    expect(isRunIntentActive(topicId), 'assistant 完成 + 2 轮 not-running ⇒ 清 intent').toBe(false)
    expect(result.current.runActive, '按钮消失').toBe(false)
  })

  it('R_new4 descendant-only active does not keep root button：authority {active:true, running:[child]} + 根 assistant=success（seenActive 已置）⇒ 2 轮后清 intent / 按钮收回', async () => {
    // §7.2-ter：子树 `active=true`（含后代）**不得**保根 intent。根回合已完成、仅后代委派仍在跑时，
    // 输入栏停止键须随根回合收口（子孙停止走集群树入口）。移除 activityActive 守卫后本断言成立；
    // 保留该守卫则 activity.active=true 会阻止清 ⇒ 断言「清除」必 FAIL（红先证）。
    const root = 'rs-descendant-only'
    const topicId = buildAgentSessionTopicId(root)
    hoisted.authority = { active: true, runningSessionIds: ['child'], activityUnknown: false }
    setAssistant(topicId, 'processing') // 先跑起来（seenActive）
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick() // 首 tick：root not-running、assistant=processing ⇒ seenActive=true
    expect(result.current.runActive).toBe(true)

    // 根回合完成：assistant → success（seenActive 已置，grace 不阻塞）。
    act(() => setAssistant(topicId, 'success'))
    await advanceRounds(2) // authority 仍 active=true（仅后代），连续 2 轮 root not-running

    expect(isRunIntentActive(topicId), '仅后代 active ⇒ 不得保根 intent（应清）').toBe(false)
    expect(result.current.runActive, '根回合结束 ⇒ 停止键收回（不并 childActive）').toBe(false)
  })
})
