/**
 * R9 T3 · H（2026-10-27）：根相位真实活跃源（通道 A · renderer-browser）。
 *
 * 修前缺陷（V2a 根因）：`ClusterTreeTrigger` 用 `runtime.generating` 派生 rootActive /
 * generatingForPhase，但 `runtime.generating` 在 agents/eureka 会话**从不置 true**
 * （仅 paintings 流程）⇒ `deriveRootPhase` 永远先返回 idle，`preparing` 不可能出现。
 *
 * 修后口径（PLAN.md C-1）：
 * - `rootTurnActive = isTopicRunning(messages.loadingByTopic[topicId])`（与输入栏停止钮同源）；
 * - 相位生成态 = `rootTurnActive || 本回合新建子节点 || pendingIntents`；
 * - **历史 running 子节点不得钉住 working**；
 * - 进展必须是**本回合**的（会话级 progress 不得跨回合冒充）；
 * - reload（turnStartAtMs=null，**无回合上下文**）⇒ **idle**（r9-fix，2026-11-03 人类裁
 *   「收窄判据 + 修假 working」：历史快照拉取的 loading 不是回合在飞，不得假 working）。
 *   原文保真（r8 口径，已被本次裁决推翻）：「reload（turnStartAtMs=null）⇒ working，不闪 preparing。」
 */
import { act, cleanup, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const runtimeState = vi.hoisted(() => ({
  activeAgentId: 'agent-r9' as string | null,
  activeSessionIdMap: { 'agent-r9': 'root-r9' } as Record<string, string>
}))

const delegatedState = vi.hoisted(() => ({ entries: [] as unknown[] }))
const rootActiveState = vi.hoisted(() => ({ value: true }))
const rootTurnState = vi.hoisted(() => ({
  startedAt: null as string | null,
  toolCount: 0
}))

const streamMocks = vi.hoisted(() => ({
  handler: null as null | ((event: unknown) => void),
  onChunk: vi.fn(),
  subscribe: vi.fn(),
  unsubscribe: vi.fn()
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: runtimeState }),
  modelGenerating: () => Promise.resolve()
}))

vi.mock('@renderer/hooks/agents/useRootInputId', () => ({ useRootInputId: () => null }))

vi.mock('@renderer/hooks/agents/useDelegatedSessions', () => ({
  useDelegatedSessions: () => ({ delegatedSessions: delegatedState.entries, reload: async () => undefined }),
  mergeDelegatedSessions: () => []
}))

vi.mock('@renderer/pages/agents/hooks/useClusterTreeActions', () => ({
  useClusterTreeActions: () => ({ terminateNode: vi.fn().mockResolvedValue({ ok: true }) })
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: vi.fn(), on: () => () => undefined }
}))

vi.mock('@renderer/pages/agents/hooks/useRootTurnMeta', () => ({
  useRootTurnMeta: () => ({
    startedAt: rootTurnState.startedAt,
    endedAt: null,
    turnMs: 1000,
    toolCount: rootTurnState.toolCount,
    running: rootActiveState.value,
    summary: null,
    boundaries: []
  }),
  formatClock: (value: string | null) => value ?? '',
  formatDuration: (ms: number | null) => (ms === null ? '' : `${ms}ms`)
}))

vi.mock('@renderer/pages/agents/hooks/useClusterRootTurnActive', () => ({
  useClusterRootTurnActive: () => rootActiveState.value,
  topicLoadingOf: (map: Record<string, boolean> | undefined, topicId: string) =>
    topicId !== '' ? Boolean(map?.[topicId]) : false
}))

const ROOT = 'root-r9'
const HISTORICAL_CHILD = 'child-old-running'

const load = () => import('../ClusterTreeTrigger')

const installStream = (): void => {
  streamMocks.handler = null
  streamMocks.onChunk.mockReset()
  streamMocks.onChunk.mockImplementation((callback: (event: unknown) => void) => {
    streamMocks.handler = callback
    return () => {
      streamMocks.handler = null
    }
  })
  ;(window as unknown as { api?: Record<string, unknown> }).api = {
    ...((window as unknown as { api?: Record<string, unknown> }).api ?? {}),
    agentSessionStream: {
      onChunk: streamMocks.onChunk,
      subscribe: streamMocks.subscribe,
      unsubscribe: streamMocks.unsubscribe
    }
  }
}

const pushChunk = (chunk: unknown): void => {
  const handler = streamMocks.handler
  expect(handler, '器械自检：onChunk 旁听已建立').not.toBeNull()
  act(() => {
    handler?.({ sessionId: ROOT, type: 'chunk', chunk })
  })
}

const phaseOf = (container: HTMLElement): string | null =>
  container
    .querySelector('[data-cluster-tree-trigger]')
    ?.getAttribute('data-r9-entry-phase') ?? null

beforeEach(() => {
  runtimeState.activeAgentId = 'agent-r9'
  runtimeState.activeSessionIdMap = { 'agent-r9': ROOT }
  delegatedState.entries = []
  rootActiveState.value = true
  rootTurnState.startedAt = new Date(Date.now() - 60_000).toISOString()
  rootTurnState.toolCount = 0
  installStream()
})

afterEach(async () => {
  cleanup()
  const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
  subagentStateRegistry.remove(HISTORICAL_CHILD)
})

describe('R9-1 根相位真实活跃源', () => {
  it('真实回合 loading 下无进展 ⇒ preparing；本回合进展帧 ⇒ working；loading 结束 ⇒ idle', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    expect(phaseOf(container), '器械自检：入口 chip 命中').toBe('preparing')
    // 红先证（反事实）：真实回合刚开始（无进展）若被判 working，必抛
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()

    pushChunk({ type: 'text-delta', textDelta: 'x' })
    await waitFor(() => expect(phaseOf(container)).toBe('working'))
    expect(() => expect(phaseOf(container)).toBe('preparing')).toThrow()

    rootActiveState.value = false
    // mock hook 不是响应式的：推一个 progress 帧触发 re-render（此时 generating=false ⇒ idle）。
    pushChunk({ type: 'text-delta', textDelta: 'y' })
    await waitFor(() => expect(phaseOf(container)).toBe('idle'))
  })

  it('历史 running 子节点不得钉住 working（旧 created_at + registry running）', async () => {
    const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
    subagentStateRegistry.apply(HISTORICAL_CHILD, 'spawning')
    subagentStateRegistry.apply(HISTORICAL_CHILD, 'running')
    delegatedState.entries = [
      {
        childSessionId: HISTORICAL_CHILD,
        displayName: '历史子会话',
        child: { created_at: new Date(Date.now() - 3_600_000).toISOString() },
        block: null
      }
    ]
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    // 历史 running（activity.running>0）但本回合无进展 ⇒ preparing（不得 working）
    await waitFor(() => expect(phaseOf(container)).toBe('preparing'))
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()
  })

  it('历史 progress 不把本回合钉成 working（lastProgressAt < 本回合起点 ⇒ preparing）', async () => {
    // 本回合起点在未来：等价于「已有 progress 全部早于本回合」（clock skew/上一回合残留）。
    rootTurnState.startedAt = new Date(Date.now() + 60_000).toISOString()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(phaseOf(container)).toBe('preparing'))

    // 会话级 lastProgressAt 已写入（bridge 真实记录），但早于本回合起点 ⇒ 不算本回合进展。
    pushChunk({ type: 'text-delta', textDelta: '上一回合的尾巴' })
    await new Promise((resolve) => setTimeout(resolve, 60))
    expect(phaseOf(container), '历史 progress 不得冒充本回合进展').toBe('preparing')
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()

    // 把起点改回过去 + 再推一帧触发 re-render ⇒ 本回合 progress 成立 ⇒ working。
    rootTurnState.startedAt = new Date(Date.now() - 60_000).toISOString()
    pushChunk({ type: 'text-delta', textDelta: '本回合进展' })
    await waitFor(() => expect(phaseOf(container)).toBe('working'))
  })

  // r9-fix（2026-11-03 人类裁：收窄 reload 判据 + 修假 working）：reload 后 store 为空
  // （无回合上下文）时的 loading 是历史快照拉取，不是回合在飞 ⇒ 必须 idle。
  // 原文保真（r8 口径，已被推翻）：「reload（turnStartAtMs=null）⇒ working，不闪 preparing」。
  it('reload（turnStartAtMs=null，无回合上下文）⇒ idle（不得假 working）', async () => {
    rootTurnState.startedAt = null
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(phaseOf(container)).toBe('idle'))
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()
    expect(() => expect(phaseOf(container)).toBe('preparing')).toThrow()
  })

  it('loading=false 且无子节点 ⇒ idle', async () => {
    rootActiveState.value = false
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(phaseOf(container)).toBe('idle'))
  })

  it('本回合子节点已结束且 loading=false ⇒ idle（不得把 chip 永远钉在 working）', async () => {
    delegatedState.entries = [
      {
        childSessionId: 'child-finished-r9',
        displayName: '已结束子会话',
        child: { created_at: new Date().toISOString() },
        block: null
      }
    ]
    rootActiveState.value = false
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(phaseOf(container)).toBe('idle'))
    // 红先证（反事实）：子节点“存在”不等于“活跃”，若判 working 必抛
    expect(() => expect(phaseOf(container)).toBe('working')).toThrow()
  })

  it('loading=true + 已结束子节点 ⇒ working（活跃由 loading 驱动）', async () => {
    delegatedState.entries = [
      {
        childSessionId: 'child-finished-r9',
        displayName: '已结束子会话',
        child: { created_at: new Date().toISOString() },
        block: null
      }
    ]
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(phaseOf(container)).toBe('working'))
    expect(() => expect(phaseOf(container)).toBe('idle')).toThrow()
  })
})
