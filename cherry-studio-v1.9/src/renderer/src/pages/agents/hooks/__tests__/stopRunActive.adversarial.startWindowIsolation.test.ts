/**
 * 叶 T（续接 · 独立对抗）· §7.2-bis 守卫隔离 + 互不吞（**§7.2-ter 修正**）。
 *
 * 目的（不采信 R 自述）：
 *  - ADV1（§7.2-ter）子树 `activity.active===true` **不保**根 intent：grace 过期 + 无 assistant + seenActive=false
 *         时 active=true 也不得清保护——2 轮后必清（子树口径含后代，不得保根；根回合结束即收回）。
 *  - ADV2 守卫互不吞：assistant(active)∧intent 同时在场 5 轮不清；翻到 success 后**第 1 轮不得清**
 *         （证计数被 B 守卫归零、非被吞涨），第 2 轮才清。
 *  - ADV3 隔离 `hasActiveAssistant`（B）：active=false、running=[]、grace 过期，仅 assistant=processing
 *         可保 intent；然后 success + 2 轮清。
 *
 * 红先证（两跑制）：若对应守卫缺失或保留活动→3 会在 2 轮后误清（断言 FAIL）；ADV2 若守卫未归零计数，
 * 翻转后 1 轮即清（断言 FAIL）。各条均内建反向断言，防「永不清」式误留。
 *
 * 环境：jsdom renderer，纯逻辑 hook；轻量 mock @renderer/store + terminalFacts（降导入面）。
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

vi.mock('@renderer/store', () => ({
  default: {
    getState: () => hoisted.state,
    subscribe: () => () => {}
  }
}))

vi.mock('@renderer/services/subagent/terminalFacts', () => ({
  currentRunIdOf: () => null,
  currentRunStartOf: () => null
}))

import { isRunIntentActive, markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
import { resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { useTopicRunActive } from '../useTopicRunActive'

const AUTHORITY_POLL_MS = 2_000
const GRACE = 10_000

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

const flushMountTick = async (): Promise<void> => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
}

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

describe('叶 T 对抗 · §7.2-bis 守卫隔离 + 互不吞（§7.2-ter 修正）', () => {
  it('ADV1（§7.2-ter）子树 activity.active 不保根 intent：grace 过期 + 无 assistant ⇒ active=true 也不得保；2 轮后必清', async () => {
    const root = 'adv1-root'
    const topicId = buildAgentSessionTopicId(root)
    // 子树 active（含后代/等待）为真，但 root 不在 runningSessionIds（后代在跑 / 仅 inGrace）。
    hoisted.authority = { active: true, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, null) // 无 assistant，排除 B
    // 过 grace（20s > 10s），排除 D；seenActive 保持 false（无 running / 无 active assistant）。
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }, Date.now() - GRACE - 10_000))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick()
    await advanceRounds(3)

    // §7.2-ter：子树 `active` 不得单独保根 intent（旧 C 守卫已移除）⇒ 自然完成 2 轮必清。
    expect(isRunIntentActive(topicId), '子树 active 不保根 intent（应清）').toBe(false)
    expect(result.current.runActive, '根回合结束 ⇒ 按钮收回（不并子树 active）').toBe(false)
  })

  it('ADV2 守卫互不吞：assistant(active)∧intent 5 轮不清；翻 success 后第1轮不清、第2轮清', async () => {
    const root = 'adv2-root'
    const topicId = buildAgentSessionTopicId(root)
    hoisted.authority = { active: true, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, 'pending') // B 守卫（§7.2-ter：active 不再参与保 intent，仅 assistant 承担）
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }, Date.now() - GRACE - 10_000))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick()
    await advanceRounds(5)

    expect(isRunIntentActive(topicId), 'B(assistant active) 守卫 5 轮不得清').toBe(true)
    expect(result.current.runActive).toBe(true)

    // 翻转：仅剩「自然完成」路径。若守卫未把计数归零（被吞涨），第 1 轮即会 clear。
    hoisted.authority = { active: false, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, 'success')
    await advanceRounds(1)
    expect(isRunIntentActive(topicId), '翻转第 1 轮不得清（证明计数被守卫归零）').toBe(true)
    await advanceRounds(1)
    expect(isRunIntentActive(topicId), '第 2 轮自然完成收回').toBe(false)
  })

  it('ADV3 隔离 hasActiveAssistant：active=false + running=[] + grace 过期 ⇒ assistant=processing 保 intent；success 后 2 轮清', async () => {
    const root = 'adv3-root'
    const topicId = buildAgentSessionTopicId(root)
    hoisted.authority = { active: false, runningSessionIds: [], activityUnknown: false }
    setAssistant(topicId, 'processing') // 只有 B 能保（grace 过期、active=false、running=[]）
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }, Date.now() - GRACE - 10_000))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick()
    await advanceRounds(3)

    expect(isRunIntentActive(topicId), 'B：assistant 活动单独保 intent').toBe(true)
    expect(result.current.runActive).toBe(true)

    setAssistant(topicId, 'success')
    await advanceRounds(2)
    expect(isRunIntentActive(topicId), 'assistant 完成 + 2 轮清').toBe(false)
    expect(result.current.runActive).toBe(false)
  })

  it('ADV4 根回合结束 + 后代在跑：runningSessionIds=[child]、子树 active=true、根 grace 过期无 assistant ⇒ 根 intent 清、runActive=false（后代不保根）', async () => {
    const root = 'adv4-root'
    const topicId = buildAgentSessionTopicId(root)
    // 仅后代在跑（root 不在 runningSessionIds），子树 active=true（含后代）。
    hoisted.authority = { active: true, runningSessionIds: ['child'], activityUnknown: false }
    setAssistant(topicId, null) // 根无 assistant（根回合已完成/无 materialize），排除 B
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }, Date.now() - GRACE - 10_000))

    const { result } = renderHook(() => useTopicRunActive(root))
    await flushMountTick()
    await advanceRounds(2)

    // 硬判据（R17 J1 / f39 T13 对齐）：后代活跃不得让根停止键滞留。
    expect(isRunIntentActive(topicId), '后代 running 不保根 intent').toBe(false)
    expect(result.current.runActive, '根按钮收回（不并 childActive）').toBe(false)
    expect(result.current.authoritativeRunning, 'authoritativeRunning 仅由 root running 置真').toBe(false)
  })
})
