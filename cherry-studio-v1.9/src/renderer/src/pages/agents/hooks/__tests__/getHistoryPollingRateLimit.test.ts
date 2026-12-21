/**
 * GetHistory 2s 级自激循环修复 —— 红先证测试（2026-12-18）。
 *
 * 变更档：.trae/documents/20261218_模块0_GetHistory自激与OOM重载修复.md
 * 现场证据：test_reports/incident_20261217_oom/raw/app_log_key_excerpts.txt
 *
 * 覆盖判据：
 * - useClusterTurnToolCount：running 子会话经 60s 分钟窗口轮询，load 次数受限（退避）；
 * - useClusterChildDetail：running 节点经 60s 分钟窗口轮询，load 次数受限；
 * - FinalReplyReconciler：dirty 持续 + 多拍 tick 合并 + 最小对账间隔 + 无变化退避；
 * - AgentMessageDataSource：轮询语义（forceReload=false）连续调用只打一次 IPC（单飞 + 冷却），
 *   权威语义（forceReload=true/缺省）仍强制刷新，三值/返回形状保持。
 *
 * 红先证：改前四项均不满足（60s 窗口 load ≈31 次 / dirty 每拍 reconcile / 每次 fetch 都 IPC）。
 */
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/databases', () => ({
  default: {
    message_blocks: {
      where: vi.fn(() => ({ anyOf: vi.fn(() => ({ toArray: vi.fn(async () => []) })) })),
      toArray: vi.fn(async () => [])
    },
    kernel_message_map: { get: vi.fn(async () => undefined) }
  }
}))

vi.mock('@renderer/store', () => ({
  default: {
    getState: vi.fn(() => ({ messages: { messageIdsByTopic: {}, entities: {} }, messageBlocks: { entities: {} } })),
    dispatch: vi.fn()
  }
}))

import { AgentMessageDataSource } from '@renderer/services/db/AgentMessageDataSource'
import { FinalReplyReconciler } from '@renderer/services/subagent/finalReplyReconcile'

import { useClusterChildDetail } from '../useClusterChildDetail'
import { useClusterTurnToolCount } from '../useClusterTurnToolCount'

const T0 = Date.parse('2026-12-18T10:00:00.000Z')
const at = (offsetMs: number): string => new Date(T0 + offsetMs).toISOString()

const toolBlock = (id: string, createdAt: string): MessageBlock =>
  ({ id, messageId: 'm', type: MessageBlockType.TOOL, createdAt, status: 'success' }) as unknown as MessageBlock

const assistantMessage = (id: string, createdAt: string, blockIds: string[]): Message =>
  ({ id, role: 'assistant', createdAt, blocks: blockIds }) as unknown as Message

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

/** 逐拍推进 fake timers：每拍后 flush React effect / microtask（避免多拍 setState 批合为 1 次 effect）。 */
const advanceInSteps = async (totalMs: number, stepMs: number): Promise<void> => {
  const steps = Math.ceil(totalMs / stepMs)
  for (let i = 0; i < steps; i += 1) {
    await act(async () => {
      await vi.advanceTimersByTimeAsync(stepMs)
    })
  }
}

describe('useClusterTurnToolCount —— running 轮询限频（60s 窗口）', () => {
  it('running 子会话 2s tick 下 load 次数受限（无变化指数退避），且结果仍正确', async () => {
    vi.useFakeTimers()
    const child = 'child-running'
    const children = [{ id: child, running: true }]
    const data = {
      messages: [assistantMessage('a1', at(1000), ['t1', 't2'])],
      blocks: [toolBlock('t1', at(1000)), toolBlock('t2', at(2000))]
    }
    const load = vi.fn(async () => data)

    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: true, rootCount: 1, children, fromMs: T0, load })
    )
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    expect(result.current.total).toBe(3)

    await advanceInSteps(60_000, 2000)
    const calls = load.mock.calls.length
    // 改前：每 2s 一拍（约 31 次/分）。修复后：退避至 ≤10 次/分。
    expect(calls, `60s 窗口 load 次数应受限（实际 ${calls}）`).toBeLessThanOrEqual(10)
    expect(calls).toBeGreaterThanOrEqual(2)
    // 反事实：改前无退避 2s 轮询会超过 20 次/分钟。
    expect(() => expect(calls).toBeGreaterThan(20)).toThrow()
    expect(result.current.total).toBe(3)
  })

  it('数据变化后仍能及时更新（变化重置退避）', async () => {
    vi.useFakeTimers()
    const child = 'child-change'
    const children = [{ id: child, running: true }]
    let tools = 1
    const load = vi.fn(async () => ({
      messages: [assistantMessage('a1', at(1000), Array.from({ length: tools }, (_, i) => `t${i}`))],
      blocks: Array.from({ length: tools }, (_, i) => toolBlock(`t${i}`, at(1000 + i)))
    }))

    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: true, rootCount: 0, children, fromMs: T0, load })
    )
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    expect(result.current.total).toBe(1)

    // 先让无变化退避增长（20s）。
    await advanceInSteps(20_000, 2000)
    // 内容变化：新工具块到达。
    tools = 2
    await advanceInSteps(35_000, 2000)
    expect(result.current.total, '新工具数必须被同步').toBe(2)
  })
})

describe('useClusterChildDetail —— running 刷新限频（60s 窗口）', () => {
  it('running 选中节点 60s 内 load 次数受限，详情仍正确', async () => {
    vi.useFakeTimers()
    const user: Message = {
      id: 'u1',
      role: 'user',
      assistantId: 'agent-a',
      topicId: 'agent-session:child-poll',
      createdAt: at(0),
      status: 'success',
      blocks: ['u-txt']
    } as unknown as Message
    const assistant: Message = {
      id: 'a1',
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: 'agent-session:child-poll',
      createdAt: at(1000),
      updatedAt: at(2000),
      status: 'success',
      blocks: ['a-tool']
    } as unknown as Message
    const textBlock: MessageBlock = {
      id: 'u-txt',
      messageId: 'u1',
      type: MessageBlockType.MAIN_TEXT,
      content: '任务',
      createdAt: at(0),
      status: 'success'
    } as unknown as MessageBlock
    const tool: MessageBlock = toolBlock('a-tool', at(1500))
    const data = { messages: [user, assistant], blocks: [textBlock, tool] }

    const load = vi.fn(async () => data)
    const { result } = renderHook(() => useClusterChildDetail('child-poll', { load, running: true }))
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    expect(result.current.status).toBe('ready')
    expect(result.current.tools).toBe(1)

    await advanceInSteps(60_000, 2000)
    const calls = load.mock.calls.length
    // 改前：2s 刷新（约 31 次/分）。修复后：指数退避 ≤10 次/分。
    expect(calls, `60s 窗口 load 次数应受限（实际 ${calls}）`).toBeLessThanOrEqual(10)
    expect(calls).toBeGreaterThanOrEqual(2)
    expect(() => expect(calls).toBeGreaterThan(20)).toThrow()
    expect(result.current.tools).toBe(1)
    expect(result.current.task).toBe('任务')
  })

  it('选中节点内容变化后仍能及时更新', async () => {
    vi.useFakeTimers()
    let tools = 1
    const load = vi.fn(async () => {
      const blocks: MessageBlock[] = [toolBlock('t0', at(1000))]
      if (tools > 1) blocks.push(toolBlock('t1', at(2000)))
      return {
        messages: [
          {
            id: 'a1',
            role: 'assistant',
            assistantId: 'agent-a',
            topicId: 'agent-session:child-change',
            createdAt: at(0),
            status: 'success',
            blocks: tools > 1 ? ['t0', 't1'] : ['t0']
          } as unknown as Message
        ],
        blocks
      }
    })
    const { result } = renderHook(() => useClusterChildDetail('child-change', { load, running: true }))
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    expect(result.current.tools).toBe(1)
    await advanceInSteps(20_000, 2000)
    tools = 2
    await advanceInSteps(35_000, 2000)
    expect(result.current.tools, '新工具必须被同步').toBe(2)
  })
})

describe('FinalReplyReconciler —— dirty 多拍合并 + 最小对账间隔 + 无变化退避', () => {
  const makeStuckCtx = () => {
    const state = {
      dirty: true,
      reconciles: 0,
      signature: 'sig-1',
      nowMs: 0,
      isDirtyCalls: 0
    }
    const isSessionDirty = vi.fn(async () => {
      state.isDirtyCalls += 1
      return { dirty: state.dirty }
    })
    const reconcile = vi.fn(async () => {
      state.reconciles += 1
      // dirty 持续为 true（模拟主进程无订阅者持续丢帧置脏）——不得每拍重拉。
    })
    const reconciler = new FinalReplyReconciler({
      sessionId: 'session-reconcile-poll',
      isSessionDirty,
      reconcile,
      isStreaming: () => false,
      visibleSignature: () => state.signature,
      minReconcileIntervalMs: 5000,
      maxReconcileBackoffMs: 20000,
      now: () => state.nowMs,
      pollMs: 10
    })
    return { state, reconciler, reconcile, isSessionDirty }
  }

  it('dirty 持续时多拍 tick 合并 + 退避（有界），不无限 reconcile', async () => {
    const { state, reconciler } = makeStuckCtx()
    // 模拟 60s 内每 2s 一拍（共 31 拍）——改前每拍都会 reconcile（31 次）。
    const times: number[] = []
    for (let t = 0; t <= 60_000; t += 2000) times.push(t)
    for (const t of times) {
      state.nowMs = t
      await reconciler.attempt()
    }
    const reconciles = state.reconciles
    // 退避阶梯：0s(未变→10s)、10s(未变→20s)、30s(未变→20s)、50s(未变→20s) ≈ 4 次
    expect(reconciles, `dirty 持续 60s 内 reconcile 次数应受限（实际 ${reconciles}/31 拍）`).toBeLessThanOrEqual(6)
    expect(reconciles).toBeGreaterThanOrEqual(1)
    expect(() => expect(reconciles).toBeGreaterThan(20)).toThrow()
  })

  it('可见签名变化 ⇒ 重置退避，允许下一次及时对账', async () => {
    const { state, reconciler } = makeStuckCtx()
    await reconciler.attempt() // t=0 → reconcile 1
    state.nowMs = 5000
    await reconciler.attempt() // 未变 → interval 变长
    state.nowMs = 10_000
    await reconciler.attempt()
    const before = state.reconciles
    state.signature = 'sig-2'
    state.nowMs = 30_000
    await reconciler.attempt() // 签名变化（若未变化此时仍在退避窗：20s+10s=30s 边界）
    state.nowMs = 35_000
    await reconciler.attempt() // 变化已重置 base 5s ⇒ 此时必放行
    expect(state.reconciles).toBeGreaterThan(before)
  })
})

describe('AgentMessageDataSource —— 轮询语义单飞/冷却（IPC 计数）', () => {
  const TOPIC_ID = buildAgentSessionTopicId('ses_red_gate_1')
  const SESSION_ID = 'ses_red_gate_1'
  const schemaMinimalMessage = (id: string): Message =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-eureka',
      topicId: TOPIC_ID,
      createdAt: '2026-12-18T02:00:00.000Z',
      status: 'success',
      blocks: []
    }) as unknown as Message

  beforeEach(() => {
    ;(window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>).mockReset()
  })

  it('forceReload=false 连续轮询调用只打 1 次 GetHistory（单飞 + 冷却返回上次快照）', async () => {
    const invoke = window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>
    invoke.mockResolvedValue({
      status: 'ok',
      messages: [{ message: schemaMinimalMessage('m1'), blocks: [] }]
    })
    const ds = new AgentMessageDataSource()

    const results = await Promise.all(
      Array.from({ length: 10 }, () => ds.fetchMessages(TOPIC_ID, false))
    )
    // 冷却期内再来一次串行轮询调用
    const again = await ds.fetchMessages(TOPIC_ID, false)

    const calls = invoke.mock.calls.filter(
      (c) => c[0] === 'agent-message:get-history' && (c[1] as { sessionId?: string })?.sessionId === SESSION_ID
    ).length
    expect(calls, `10+1 次轮询调用应只打 1 次 IPC（实际 ${calls}）`).toBe(1)
    expect(results[0].messages.map((m) => m.id)).toEqual(['m1'])
    expect(again.messages.map((m) => m.id)).toEqual(['m1'])
    // 反事实：改前每次调用都 IPC（11 次）。
    expect(() => expect(calls).toBeGreaterThan(5)).toThrow()
  })

  it('权威语义（forceReload 缺省/true）仍强制刷新，不被冷却吞掉', async () => {
    const invoke = window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>
    invoke.mockResolvedValue({
      status: 'ok',
      messages: [{ message: schemaMinimalMessage('m1'), blocks: [] }]
    })
    const ds = new AgentMessageDataSource()
    await ds.fetchMessages(TOPIC_ID, false)
    await ds.fetchMessages(TOPIC_ID) // 缺省 = 快照作者语义，必须新鲜
    await ds.fetchMessages(TOPIC_ID, true)
    expect(invoke.mock.calls.length).toBe(3)
  })
})
