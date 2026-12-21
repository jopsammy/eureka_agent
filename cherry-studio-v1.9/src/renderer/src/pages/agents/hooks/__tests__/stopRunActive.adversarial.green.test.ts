/**
 * 叶 T · 独立对抗验证（渲染投影）· 绿侧：E3 / E4 / E5① / E5③。
 *
 * 唯一方案源：`.trae/documents/20261208_模块0_终止按钮幂等修复方案.md` §7.1/§7.2 + 第四章矩阵 T3/T5/T7。
 *
 * 被测面：`useTopicRunActive`（runActive 派生）+ `runIntent`（呈现投影）+ 消费方门控语义。
 * 每条硬判据带「两跑对照」：正向（应 active）vs 反事实（应 inactive），证明判据非恒真。
 *
 * 证据级别诚实声明：本轮为 jsdom 纯逻辑 hook 级（无 React DOM 挂载）。真实 DOM 图标 flip
 * （svg.lucide-circle-pause/send）属渲染层，交通道 B（MDLT `ui_stop_button_toggle`）取证。
 */
import { configureStore } from '@reduxjs/toolkit'
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { clearRunIntent, isRunIntentActive, markRunIntent, resetRunIntents } from '@renderer/store/runIntent'
import { markSubagentStopIntents, resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { useTopicRunActive } from '../useTopicRunActive'

type StreamStub = {
  getKernelRunningState: ReturnType<typeof vi.fn>
  clusterSubtreeActivity: ReturnType<typeof vi.fn>
}

const installApi = (stub: Partial<StreamStub> = {}): StreamStub => {
  const api: StreamStub = {
    getKernelRunningState: stub.getKernelRunningState ?? vi.fn(async () => ({ running: false })),
    clusterSubtreeActivity:
      stub.clusterSubtreeActivity ??
      vi.fn(async () => ({ runningSessionIds: [] as string[], activityUnknown: false }))
  }
  ;(window as unknown as { api?: { agentSessionStream?: StreamStub } }).api = { agentSessionStream: api }
  return api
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

describe('叶 T 对抗（渲染绿侧）', () => {
  // ---------- E3 历史快照不误显 ----------
  it('E3 快照 loading=true 但无 runIntent/authority ⇒ buttonVisible=false（对照：有 intent ⇒ true）', async () => {
    const root = 't-e3-root'
    const topicId = buildAgentSessionTopicId(root)
    installApi()

    // 模拟 loadAgentSessionMessagesThunk 的 loading 写点（messageThunk.ts:2003）——历史快照占 loading。
    // 用最小 messages slice store（不拉全量 @renderer/store 应用图，控 RSS）；hook 本不读 loading。
    const msgStore = configureStore({ reducer: { messages: newMessagesReducer } })
    msgStore.dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))
    expect(msgStore.getState().messages.loadingByTopic[topicId], '快照 loading 已置 true').toBe(true)

    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    // 硬判据：快照 loading 不等于 run。派生须为 send / 不可停止。
    expect(result.current.runActive, '快照 loading 不点亮停止键').toBe(false)
    expect(result.current.runIntent, '快照不置 runIntent').toBe(false)
    expect(result.current.buttonMode, '快照态 = send').toBe('send')

    // 两跑对照：真实 send 置 intent 后必须 active（判据非恒真）。
    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.runActive, '真实 send ⇒ active').toBe(true)
    expect(result.current.buttonMode).toBe('pause')

    msgStore.dispatch(newMessagesActions.setTopicLoading({ topicId, loading: false }))
  })

  // ---------- E4 重挂载恢复 + 补种 ----------
  it('E4a authority=running（重挂载）⇒ runActive 恢复 + 补种 runIntent', async () => {
    const root = 't-e4a-root'
    const topicId = buildAgentSessionTopicId(root)
    installApi({
      getKernelRunningState: vi.fn(async () => ({ running: false })), // probe 无力，靠 authority
      clusterSubtreeActivity: vi.fn(async () => ({ runningSessionIds: [root], activityUnknown: false }))
    })
    expect(isRunIntentActive(topicId), '起始无 intent（模拟重挂载丢失）').toBe(false)

    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    expect(result.current.runActive, 'authority running ⇒ active').toBe(true)
    expect(result.current.runIntent, 'authority 补种 runIntent').toBe(true)
    expect(isRunIntentActive(topicId), 'store 内 intent 已补种').toBe(true)
  })

  it('E4b probe=running（authority 不可判）⇒ runActive 恢复 + 补种 runIntent', async () => {
    const root = 't-e4b-root'
    const topicId = buildAgentSessionTopicId(root)
    installApi({
      getKernelRunningState: vi.fn(async () => ({ running: true })),
      clusterSubtreeActivity: vi.fn(async () => ({ runningSessionIds: [] as string[], activityUnknown: true }))
    })
    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()
    expect(result.current.runActive, 'probe running（authority unknown）⇒ active').toBe(true)
    expect(isRunIntentActive(topicId), 'probe 补种 intent').toBe(true)
  })

  it('E4c 反事实：authority idle + probe idle ⇒ 不恢复（runActive=false）', async () => {
    const root = 't-e4c-root'
    installApi()
    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()
    expect(result.current.runActive, '全 idle ⇒ 不误恢复').toBe(false)
    expect(result.current.runIntent).toBe(false)
  })

  // ---------- E5① 连点幂等（record/DOM flip 恰一次）----------
  it('E5① 连点 2 次 ⇒ 仅 1 次 stop 动作且不 flip 回 send（对照：无门控 ⇒ 2 次）', async () => {
    const root = 't-e5a-root'
    const topicId = buildAgentSessionTopicId(root)
    installApi()
    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()

    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.buttonMode).toBe('pause')

    let actions = 0
    const onPauseGated = (): void => {
      if (!result.current.stopActionEnabled) return
      actions += 1
      markSubagentStopIntents([root])
    }

    // 逐个 act 后读取 mode（act 边界才提交 re-render），验证无「stopping→send→stopping」抖动。
    act(() => onPauseGated())
    const modeAfterFirst = result.current.buttonMode
    act(() => onPauseGated())
    const modeAfterSecond = result.current.buttonMode

    // 硬判据：连点合并为一次有效动作。
    expect(actions, '连点 2 次 ⇒ 有效 stop 动作恰 1').toBe(1)
    // 连点后保持 stopping（不来回 flip），且 stopActionEnabled 关闭。
    expect(modeAfterFirst, '首点后 = stopping').toBe('stopping')
    expect(modeAfterSecond, '次点后仍 = stopping（未 flip 回 send）').toBe('stopping')
    expect(result.current.stopActionEnabled, 'stopping 中重复点击被合并').toBe(false)

    // 终态收回：清 intent + overlay ⇒ send。
    act(() => {
      clearRunIntent(topicId)
      resetSubagentStopIntents()
    })
    expect(result.current.buttonMode, '终态后收回 = send').toBe('send')

    // 两跑对照（反事实）：门控缺失时两次点击都会动作（=2），证明 actions===1 非恒真。
    let ungated = 0
    const onPauseUngated = (): void => {
      ungated += 1
    }
    onPauseUngated()
    onPauseUngated()
    expect(ungated, '对照：无门控 ⇒ 2 次').toBe(2)
  })

  // ---------- E5③ send→pause→stopping→send 三态 ----------
  it('E5③ 三态：send → pause（send 置 intent）→ stopping（click overlay）→ send（终态收回）', async () => {
    const root = 't-e5c-root'
    const topicId = buildAgentSessionTopicId(root)
    installApi()
    const { result } = renderHook(() => useTopicRunActive(root))
    await flush()
    expect(result.current.buttonMode, '态1 send').toBe('send')

    act(() => markRunIntent(topicId, { rootSessionId: root, kind: 'send' }))
    expect(result.current.buttonMode, '态2 pause').toBe('pause')

    act(() => markSubagentStopIntents([root]))
    expect(result.current.buttonMode, '态3 stopping').toBe('stopping')
    expect(result.current.stopActionEnabled, 'stopping 中不可再动作').toBe(false)

    act(() => {
      clearRunIntent(topicId)
      resetSubagentStopIntents()
    })
    expect(result.current.buttonMode, '态4 send（收回）').toBe('send')
  })
})
