/**
 * R9 · GUI 路径端到端契约测试（G-GATE，2026-10-27；A+ 核心交付）。
 *
 * 为什么需要它：R9 live 在真实 dev 实例上发现两个产品断链（intent / start 被
 * `publishToBus=false` 抑制），而通道 A 只测 helper/mock。本用例在**真实 renderer
 * 组件路径**上跑完整回合相位链——不 mock `useClusterRootTurnActive`、不 mock
 * `useRootTurnMeta`、不 mock `useClusterIntentBridge`：
 *
 *   真实 store（messages.loadingByTopic + user 消息回合边界）
 *     → useClusterRootTurnActive（topic loading）
 *     → useClusterIntentBridge（真实 onChunk 旁听 + ghost 状态机）
 *     → ClusterTreeEntry 相位派生
 *     → DOM 锚点（data-r9-entry-phase / data-r9-ghost / data-r9-entry-pending）
 *
 * 覆盖：turn loading → preparing → intent 揭示 → working → start ghost→real →
 *       助手文本进展 → working → 本回合 running 子节点保持 working → 子节点终态 → idle。
 *
 * 红先证：用例内含反事实断言（错误期望必抛）；另在交付记录中给出「移除修复」
 * 变异跑（把 rootTurnActive 换回 runtime.generating=false）的红跑证据。
 *
 * 外部依赖仅 mock 数据服务（useRuntime 当前会话选择 / useDelegatedSessions 子树
 * 拉取 / 面板动作 / EventService）——不参与被测相位语义。`runtime.generating`
 * 刻意置 false：若产品回退到旧活跃源，preparing 不可能出现 ⇒ 本用例必红。
 */
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const runtimeState = vi.hoisted(() => ({
  activeAgentId: 'agent-r9e2e' as string | null,
  activeSessionIdMap: { 'agent-r9e2e': 'root-r9e2e' } as Record<string, string>,
  // 旧活跃源：agents/eureka 会话从不置 true。若相位仍吃它 ⇒ 永远 idle（红）。
  generating: false
}))

const delegatedState = vi.hoisted(() => ({ entries: [] as unknown[] }))
const actionMocks = vi.hoisted(() => ({
  terminateNode: vi.fn(),
  sendParentMessage: vi.fn()
}))
const eventMocks = vi.hoisted(() => ({ emit: vi.fn() }))
const streamMocks = vi.hoisted(() => ({
  handler: null as null | ((event: unknown) => void),
  onChunk: vi.fn(),
  subscribe: vi.fn(),
  unsubscribe: vi.fn()
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: runtimeState, generating: runtimeState.generating }),
  modelGenerating: () => Promise.resolve()
}))

vi.mock('@renderer/hooks/agents/useRootInputId', () => ({ useRootInputId: () => null }))

vi.mock('@renderer/hooks/agents/useDelegatedSessions', () => ({
  useDelegatedSessions: () => ({ delegatedSessions: delegatedState.entries, reload: async () => undefined }),
  mergeDelegatedSessions: () => []
}))

vi.mock('@renderer/pages/agents/hooks/useClusterTreeActions', () => ({
  useClusterTreeActions: () => actionMocks
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: eventMocks.emit, on: () => () => undefined }
}))

import store from '@renderer/store'
import { upsertOneBlock } from '@renderer/store/messageBlock'
import { newMessagesActions } from '@renderer/store/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { MessageBlockType } from '@renderer/types/newMessage'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'

const ROOT = 'root-r9e2e'
const TOPIC = buildAgentSessionTopicId(ROOT)
const PARENT_KERNEL = 'ses_root_r9e2e'
const CHILD_KERNEL = 'ses_child_r9e2e'
const CHILD_CHERRY = 'cherry_child_r9e2e'
const USER_MESSAGE_ID = 'u-r9e2e'
const USER_BLOCK_ID = 'b-r9e2e'

const intentFrame = () => ({
  type: 'subagent-intent',
  childKernelSessionId: CHILD_KERNEL,
  parentKernelSessionId: PARENT_KERNEL,
  parentSessionId: ROOT,
  ref: '',
  intentKey: `${PARENT_KERNEL}:${CHILD_KERNEL}`,
  task: '统计 .py 文件数',
  subagent: { name: 'eureka', kind: 'task' },
  atMs: 1_793_100_000_000,
  source: 'main-subagent-start',
  restored: 'unknown'
})

const startFrame = () => ({
  type: 'subagent-start',
  childKernelSessionId: CHILD_KERNEL,
  childSessionId: CHILD_CHERRY
})

const installStream = (): void => {
  streamMocks.handler = null
  streamMocks.onChunk.mockReset()
  streamMocks.onChunk.mockImplementation((callback: (event: unknown) => void) => {
    streamMocks.handler = callback
    return () => {
      streamMocks.handler = null
    }
  })
  streamMocks.subscribe.mockReset()
  streamMocks.unsubscribe.mockReset()
  ;(window as unknown as { api?: Record<string, unknown> }).api = {
    ...((window as unknown as { api?: Record<string, unknown> }).api ?? {}),
    agentSessionStream: {
      onChunk: streamMocks.onChunk,
      subscribe: streamMocks.subscribe,
      unsubscribe: streamMocks.unsubscribe
    }
  }
}

const pushRaw = (raw: unknown): void => {
  const handler = streamMocks.handler
  expect(handler, '器械自检：真实 bridge onChunk 旁听已建立').not.toBeNull()
  act(() => {
    handler?.({ sessionId: ROOT, type: 'chunk', chunk: { type: 'raw', rawValue: raw } })
  })
}

const pushChunk = (chunk: unknown): void => {
  const handler = streamMocks.handler
  expect(handler, '器械自检：真实 bridge onChunk 旁听已建立').not.toBeNull()
  act(() => {
    handler?.({ sessionId: ROOT, type: 'chunk', chunk })
  })
}

const phaseOf = (container: HTMLElement): string | null =>
  container.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-r9-entry-phase') ?? null

const pendingOf = (container: HTMLElement): string | null =>
  container.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-r9-entry-pending') ?? null

const ghostCount = (): number => document.querySelectorAll('[data-r9-ghost="1"]').length

const setLoading = (loading: boolean): void => {
  act(() => {
    store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading }))
  })
}

const seedCurrentTurn = (): void => {
  const createdAt = new Date(Date.now() - 5_000).toISOString()
  act(() => {
    store.dispatch(
      upsertOneBlock({
        id: USER_BLOCK_ID,
        messageId: USER_MESSAGE_ID,
        type: MessageBlockType.MAIN_TEXT,
        createdAt,
        status: 'success',
        content: '这次要统计 .py 文件数'
      } as never)
    )
    store.dispatch(
      newMessagesActions.addMessage({
        topicId: TOPIC,
        message: {
          id: USER_MESSAGE_ID,
          role: 'user',
          assistantId: 'agent-r9e2e',
          topicId: TOPIC,
          createdAt,
          status: 'success',
          blocks: [USER_BLOCK_ID]
        } as never
      })
    )
  })
}

beforeEach(() => {
  runtimeState.activeAgentId = 'agent-r9e2e'
  runtimeState.activeSessionIdMap = { 'agent-r9e2e': ROOT }
  delegatedState.entries = []
  actionMocks.terminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
  actionMocks.sendParentMessage.mockReset().mockResolvedValue({ delivered: false, reason: 'empty' })
  eventMocks.emit.mockReset()
  subagentStateRegistry.remove(CHILD_CHERRY)
  installStream()
  ;(globalThis as unknown as { __R9_INTENT_TIMINGS__?: unknown }).__R9_INTENT_TIMINGS__ = []
  delete (globalThis as unknown as { __R9_GHOST_START_HOLD_MS__?: unknown }).__R9_GHOST_START_HOLD_MS__
  seedCurrentTurn()
  setLoading(true)
})

afterEach(() => {
  setLoading(false)
  subagentStateRegistry.remove(CHILD_CHERRY)
  cleanup()
})

describe('R9 GUI 路径 E2E：真实 store → 真实 hooks → DOM 相位/ghost', () => {
  it('loading→preparing → intent 揭示 working → start ghost→real → 文本进展 working → 子节点活跃 working → 终态 idle', async () => {
    const { default: ClusterTreeEntry } = await import('../ClusterTreeTrigger')
    const { container } = render(<ClusterTreeEntry />)

    // —— 1. 本回合 loading 已开始、尚无进展 = preparing（旧活跃源 generating=false 时不可能）
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())
    await waitFor(() => expect(phaseOf(container)).toBe('preparing'))
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    expect(trigger, '器械自检：入口 chip 命中 > 0').not.toBeNull()
    expect(pendingOf(container), '无 ghost ⇒ pending=0').toBe('0')
    // 红先证（反事实）：preparing 期若断言 working，必抛
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()

    // —— 2. 打开面板（ghost DOM 只在面板挂载时渲染）
    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())

    // —— 3. 注入 intent：150ms 揭示窗内无 ghost / pending=0 / 仍 preparing；揭示后 working
    pushRaw(intentFrame())
    expect(ghostCount(), '揭示窗内 hidden 不渲染').toBe(0)
    expect(pendingOf(container), 'hidden 未计入 pending').toBe('0')
    expect(phaseOf(container), 'intent 未揭示 ⇒ 仍 preparing').toBe('preparing')

    await waitFor(() => expect(ghostCount()).toBe(1))
    await waitFor(() => expect(phaseOf(container)).toBe('working'))
    expect(pendingOf(container), '揭示后 pending=1').toBe('1')
    const ghostKey = document.querySelector('[data-r9-ghost="1"]')?.getAttribute('data-r9-intent-key')
    expect(ghostKey, 'ghost 身份 = intentKey（可复核）').toBe(`${PARENT_KERNEL}:${CHILD_KERNEL}`)
    // 红先证（反事实）：已揭示期若仍判 preparing / 无 ghost，断言必抛
    expect(() => expect(phaseOf(container)).toBe('preparing')).toThrow()
    expect(() => expect(ghostCount()).toBe(0)).toThrow()

    // —— 4. 助手文本进展帧（回合内进度证据）⇒ working（ghost 之外的第二活跃源）
    pushChunk({ type: 'text-delta', text: '开始统计', textDelta: '开始统计' })
    await waitFor(() => expect(phaseOf(container)).toBe('working'))

    // —— 5. 注入真实 start：ghost→real 同帧替换，pending 归零，已有本回合进展 ⇒ 仍 working
    pushRaw(startFrame())
    await waitFor(() => expect(ghostCount()).toBe(0))
    await waitFor(() => expect(pendingOf(container)).toBe('0'))
    expect(phaseOf(container), 'start 后本回合进展仍在 ⇒ working').toBe('working')
    expect(streamMocks.subscribe, '旁听桥不得自行 subscribe').not.toHaveBeenCalled()

    // —— 6. 本回合 running 子节点：loading 结束也保持 working（活跃证据）
    const createdAt = new Date().toISOString()
    delegatedState.entries = [
      {
        childSessionId: CHILD_CHERRY,
        displayName: '子节点',
        child: { created_at: createdAt },
        block: null
      }
    ]
    act(() => {
      subagentStateRegistry.apply(CHILD_CHERRY, 'spawning')
      subagentStateRegistry.apply(CHILD_CHERRY, 'running')
    })
    setLoading(false)
    pushChunk({ type: 'text-delta', text: '继续', textDelta: '继续' })
    await waitFor(() => expect(phaseOf(container)).toBe('working'))
    // 反事实：子节点仍 running 时若判 idle，必抛
    expect(() => expect(phaseOf(container)).toBe('idle')).toThrow()

    // —— 7. 子节点终态（settling → succeeded）⇒ 无活跃证据 ⇒ idle
    act(() => {
      subagentStateRegistry.apply(CHILD_CHERRY, 'settling')
      subagentStateRegistry.apply(CHILD_CHERRY, 'succeeded')
    })
    await waitFor(() => expect(phaseOf(container)).toBe('idle'))
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()
  })
})
