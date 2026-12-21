/**
 * R9 T2 · P-4：宿主 intent 桥接线（通道 A · renderer-browser 真实 Chromium）。
 *
 * 覆盖：
 * - `applyClusterIntentChunk` 纯处理：intent / start / cancel / 非法帧 / kernel→cherry 映射；
 * - `ClusterTreeEntry` 接线：`onChunk` 旁听（不 subscribe/unsubscribe）、chip 相位
 *   `preparing → working`、ghost 出现 / 替换归零、cancel 驻留后归零、面板非桶计数
 *   `data-cluster-stat-preparing`、面板关闭后 ghost 继续计时。
 *
 * 设计依据：`test_reports/f27/r9/cp_v/CP_V_DESIGN.md` §3.2/§3.3/§5/§8（人类 [V] 已批准）。
 */
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const runtimeState = vi.hoisted(() => ({
  activeAgentId: 'agent-r9' as string | null,
  activeSessionIdMap: { 'agent-r9': 'root-r9' } as Record<string, string>,
  generating: true
}))

const delegatedState = vi.hoisted(() => ({ entries: [] as unknown[] }))

const rootTurnState = vi.hoisted(() => ({
  startedAt: '2026-10-27T10:00:00.000Z' as string | null,
  toolCount: 0
}))

/** R9-1：根回合真实活跃源（topic loading / isTopicRunning）。 */
const rootActiveState = vi.hoisted(() => ({ value: true }))

const streamMocks = vi.hoisted(() => {
  const state = {
    handler: null as null | ((event: unknown) => void),
    onChunk: vi.fn(),
    subscribe: vi.fn(),
    unsubscribe: vi.fn()
  }
  return state
})

const actionMocks = vi.hoisted(() => ({
  terminateNode: vi.fn(),
  sendParentMessage: vi.fn()
}))

const eventMocks = vi.hoisted(() => ({ emit: vi.fn() }))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({
    chat: runtimeState,
    generating: runtimeState.generating
  }),
  modelGenerating: () => Promise.resolve()
}))

vi.mock('@renderer/hooks/agents/useRootInputId', () => ({
  useRootInputId: () => null
}))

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

vi.mock('@renderer/pages/agents/hooks/useRootTurnMeta', () => ({
  useRootTurnMeta: () => ({
    startedAt: rootTurnState.startedAt,
    endedAt: null,
    turnMs: 1000,
    toolCount: rootTurnState.toolCount,
    running: true,
    summary: null,
    boundaries: []
  }),
  formatClock: (value: string | null) => value ?? '',
  formatDuration: (ms: number | null) => (ms === null ? '' : `${ms}ms`)
}))

// R9-1：相位活跃源换为 topic loading（`runtime.generating` 在 agents 会话从不置 true）。
vi.mock('@renderer/pages/agents/hooks/useClusterRootTurnActive', () => ({
  useClusterRootTurnActive: () => rootActiveState.value,
  topicLoadingOf: (map: Record<string, boolean> | undefined, topicId: string) =>
    topicId !== '' ? Boolean(map?.[topicId]) : false
}))

const ROOT = 'root-r9'
const PARENT_KERNEL = 'ses_root_r9'
const CHILD_KERNEL = 'ses_child_r9'
const CHILD_CHERRY = 'child-r9-c1'

const intentFrame = (overrides: Record<string, unknown> = {}) => ({
  type: 'subagent-intent',
  childKernelSessionId: CHILD_KERNEL,
  parentKernelSessionId: PARENT_KERNEL,
  parentSessionId: ROOT,
  ref: '',
  intentKey: `${PARENT_KERNEL}:${CHILD_KERNEL}`,
  task: '统计 .py 文件数',
  subagent: { name: 'eureka', kind: 'task' },
  atMs: 1_793_000_000_000,
  source: 'main-subagent-start',
  restored: 'unknown',
  ...overrides
})

const startFrame = (overrides: Record<string, unknown> = {}) => ({
  type: 'subagent-start',
  childKernelSessionId: CHILD_KERNEL,
  childSessionId: CHILD_CHERRY,
  ...overrides
})

const cancelFrame = (overrides: Record<string, unknown> = {}) => ({
  type: 'subagent-intent-cancelled',
  childKernelSessionId: CHILD_KERNEL,
  intentKey: `${PARENT_KERNEL}:${CHILD_KERNEL}`,
  atMs: 1_793_000_000_100,
  reason: 'register-failed',
  ...overrides
})

const load = () => import('../ClusterTreeTrigger')
const loadBridge = () => import('@renderer/pages/agents/hooks/useClusterIntentBridge')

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

const pushRaw = (raw: unknown, sessionId = ROOT): void => {
  const handler = streamMocks.handler
  expect(handler, '器械自检：onChunk 旁听已建立').not.toBeNull()
  act(() => {
    handler?.({ sessionId, type: 'chunk', chunk: { type: 'raw', rawValue: raw } })
  })
}

const pushChunk = (chunk: unknown, sessionId = ROOT): void => {
  const handler = streamMocks.handler
  expect(handler, '器械自检：onChunk 旁听已建立').not.toBeNull()
  act(() => {
    handler?.({ sessionId, type: 'chunk', chunk })
  })
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

beforeEach(async () => {
  // O9（F02-DEEP3）：面板 open 态持久化在 sessionStorage，跨用例不清会让下一次点击变「关闭」。
  ;(await load()).resetClusterPanelOpen()
  runtimeState.activeAgentId = 'agent-r9'
  runtimeState.activeSessionIdMap = { 'agent-r9': ROOT }
  runtimeState.generating = true
  rootActiveState.value = true
  delegatedState.entries = []
  // 回合起点 = 过去（progress 判定按「≥本回合起点」裁剪；固定字面量会受运行时钟影响）。
  rootTurnState.startedAt = new Date(Date.now() - 60_000).toISOString()
  rootTurnState.toolCount = 0
  actionMocks.terminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
  actionMocks.sendParentMessage.mockReset().mockResolvedValue({ delivered: false, reason: 'empty' })
  eventMocks.emit.mockReset()
  installStream()
  ;(globalThis as unknown as { __R9_INTENT_TIMINGS__?: unknown }).__R9_INTENT_TIMINGS__ = []
  delete (globalThis as unknown as { __R9_GHOST_START_HOLD_MS__?: unknown }).__R9_GHOST_START_HOLD_MS__
})

afterEach(() => {
  cleanup()
  delete (globalThis as unknown as { __R9_GHOST_START_HOLD_MS__?: unknown }).__R9_GHOST_START_HOLD_MS__
})

describe('R9 P-4 applyClusterIntentChunk（纯处理）', () => {
  it('intent ⇒ hidden ghost + 父核→父 cherry 映射', async () => {
    const { applyClusterIntentChunk } = await loadBridge()
    const { createGhostState, pendingIntentCount } = await import('@eureka/cluster-tree')
    const result = applyClusterIntentChunk(createGhostState(), new Map(), intentFrame(), 1000)
    expect(pendingIntentCount(result.state)).toBe(0) // hidden 未揭示 ⇒ 不计
    expect(result.state.ghosts.size).toBe(1)
    const ghost = [...result.state.ghosts.values()][0]
    expect(ghost.parentNodeId).toBe(PARENT_KERNEL)
    expect(result.kernelToCherryId.get(PARENT_KERNEL)).toBe(ROOT)
    // 红先证（反事实）：hidden 期若被当已揭示，断言必抛
    expect(() => expect(pendingIntentCount(result.state)).toBe(1)).toThrow()
  })

  it('start ⇒ ghost 同帧删除 + 子核→子 cherry 映射（父映射保留）', async () => {
    const { applyClusterIntentChunk } = await loadBridge()
    const { createGhostState, tickGhosts } = await import('@eureka/cluster-tree')
    const withIntent = applyClusterIntentChunk(createGhostState(), new Map(), intentFrame(), 1000)
    const visible = { ...withIntent, state: tickGhosts(withIntent.state, 1200) }
    expect(visible.state.ghosts.size).toBe(1)

    const afterStart = applyClusterIntentChunk(visible.state, visible.kernelToCherryId, startFrame(), 1250)
    expect(afterStart.state.ghosts.size).toBe(0)
    expect(afterStart.kernelToCherryId.get(CHILD_KERNEL)).toBe(CHILD_CHERRY)
    expect(afterStart.kernelToCherryId.get(PARENT_KERNEL)).toBe(ROOT)
    expect(() => expect(afterStart.state.ghosts.size).toBe(1)).toThrow()
  })

  it('restored start ⇒ 立即删除（不淡出）', async () => {
    const { applyClusterIntentChunk } = await loadBridge()
    const { createGhostState, tickGhosts } = await import('@eureka/cluster-tree')
    const withIntent = applyClusterIntentChunk(createGhostState(), new Map(), intentFrame(), 1000)
    const visible = { ...withIntent, state: tickGhosts(withIntent.state, 1200) }
    const afterStart = applyClusterIntentChunk(
      visible.state,
      visible.kernelToCherryId,
      startFrame({ restored: true }),
      1250
    )
    expect(afterStart.state.ghosts.size).toBe(0)
  })

  it('cancel ⇒ 已显形驻留到 min dwell 后淡出删除', async () => {
    const { applyClusterIntentChunk } = await loadBridge()
    const { createGhostState, tickGhosts } = await import('@eureka/cluster-tree')
    const withIntent = applyClusterIntentChunk(createGhostState(), new Map(), intentFrame(), 1000)
    const visible = tickGhosts(withIntent.state, 1200)
    expect(visible.ghosts.size).toBe(1)

    const cancelling = applyClusterIntentChunk(visible, withIntent.kernelToCherryId, cancelFrame(), 1250)
    expect(cancelling.state.ghosts.size).toBe(1)
    expect([...cancelling.state.ghosts.values()][0].visibility).toBe('removing')

    const stillDwelling = tickGhosts(cancelling.state, 1300)
    expect(stillDwelling.ghosts.size).toBe(1)
    const removed = tickGhosts(cancelling.state, 1250 + 1000)
    expect(removed.ghosts.size).toBe(0)
  })

  it('非法帧 / 未知类型 ⇒ 原 state 与映射不变', async () => {
    const { applyClusterIntentChunk } = await loadBridge()
    const { createGhostState } = await import('@eureka/cluster-tree')
    const base = createGhostState()
    const map = new Map<string, string>()
    const illegal = [
      intentFrame({ childKernelSessionId: '' }),
      intentFrame({ source: 'kernel-session-created' }),
      { type: 'subagent-intent-cancelled', childKernelSessionId: CHILD_KERNEL, intentKey: 'x', atMs: 1, reason: 'timeout' },
      { type: 'subagent-start', childKernelSessionId: '', childSessionId: CHILD_CHERRY },
      { type: 'something-else' },
      null
    ]
    for (const raw of illegal) {
      const result = applyClusterIntentChunk(base, map, raw, 1000)
      expect(result.state).toBe(base)
      expect(result.kernelToCherryId).toBe(map)
    }
    expect(base.ghosts.size).toBe(0)
    expect(map.size).toBe(0)
  })

  it('非法 cancel 不误删既有已显形 ghost', async () => {
    const { applyClusterIntentChunk } = await loadBridge()
    const { createGhostState, tickGhosts } = await import('@eureka/cluster-tree')
    const withIntent = applyClusterIntentChunk(createGhostState(), new Map(), intentFrame(), 1000)
    const visible = tickGhosts(withIntent.state, 1200)
    const result = applyClusterIntentChunk(
      visible,
      withIntent.kernelToCherryId,
      cancelFrame({ reason: 'register_failed' }),
      1300
    )
    expect(result.state).toBe(visible)
    expect(result.state.ghosts.size).toBe(1)
  })
})

describe('R9 P-4 ClusterTreeEntry 接线（chip / ghost / panel）', () => {
  it('intent 未揭示 ⇒ chip preparing；揭示后 working + ghost/面板计数；start ⇒ 归零', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())

    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    expect(trigger, '器械自检：入口 chip 命中 > 0').not.toBeNull()
    expect(trigger.getAttribute('data-r9-entry-chip')).toBe('1')
    expect(trigger.getAttribute('data-r9-entry-phase')).toBe('preparing')
    expect(trigger.getAttribute('title')).toBe('集群树（准备中）')

    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())

    pushRaw(intentFrame())
    // 诊断环（探针只读依赖）：intent 帧到达即入环（intentAt）。
    const ring = (globalThis as unknown as { __R9_INTENT_TIMINGS__?: Array<Record<string, unknown>> })
      .__R9_INTENT_TIMINGS__
    expect(Array.isArray(ring), '器械自检：诊断环存在').toBe(true)
    const timing = (ring ?? []).find((entry) => entry.intentKey === `${PARENT_KERNEL}:${CHILD_KERNEL}`)
    expect(timing, '诊断环记录 intentKey').toBeDefined()
    expect(typeof timing?.intentAt).toBe('number')
    // 150ms 揭示窗口内：无 ghost、pending 0、仍 preparing
    expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(0)
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0')
    expect(trigger.getAttribute('data-r9-entry-phase')).toBe('preparing')
    // 红先证（反事实）：隐藏期若已判 working，本断言必抛
    expect(() => expect(trigger.getAttribute('data-r9-entry-phase')).toBe('working')).toThrow()

    await waitFor(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(1))
    expect(trigger.getAttribute('data-r9-entry-phase')).toBe('working')
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('1')
    expect(trigger.closest('[data-r9-root-phase]')?.getAttribute('data-r9-root-phase')).toBe('working')
    // 红先证（反事实）：已揭示期若仍判 preparing / 无 ghost，断言必抛
    expect(() => expect(trigger.getAttribute('data-r9-entry-phase')).toBe('preparing')).toThrow()
    expect(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(0)).toThrow()
    expect(document.querySelector('[data-r9-pending-intents]')?.getAttribute('data-r9-pending-intents')).toBe('1')
    const stat = document.querySelector('[data-cluster-stat-preparing]')
    expect(stat, '面板非桶计数锚点').not.toBeNull()
    expect(stat?.getAttribute('data-cluster-stat-preparing')).toBe('1')
    expect(
      document
        .querySelector('[data-cluster-tree-panel="shell"] [data-r9-root-phase]')
        ?.getAttribute('data-r9-root-phase')
    ).toBe('working')

    pushRaw(startFrame())
    await waitFor(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(0))
    // G-T2b P0-1：真实 start 帧形状（无 parentKernelSessionId/intentKey）也必须回填 startAt，
    // 且不得覆盖既有 intentAt（否则 intent→start 差值被伪造成 0）。
    const ringAfterStart =
      (globalThis as unknown as { __R9_INTENT_TIMINGS__?: Array<Record<string, unknown>> })
        .__R9_INTENT_TIMINGS__ ?? []
    const startTiming = ringAfterStart.find((entry) => entry.childKernelSessionId === CHILD_KERNEL)
    expect(startTiming, '诊断环按 childKernelSessionId 关联 start').toBeDefined()
    expect(typeof startTiming?.startAt).toBe('number')
    expect(startTiming?.intentAt).toBe(timing?.intentAt)
    expect(() => expect(startTiming?.startAt).toBeUndefined()).toThrow()
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0')
    expect(document.querySelector('[data-cluster-stat-preparing]')).toBeNull()
    expect(streamMocks.subscribe, '旁听不得自行 subscribe').not.toHaveBeenCalled()
    expect(streamMocks.unsubscribe, '旁听不得自行 unsubscribe').not.toHaveBeenCalled()
  })

  it('关闭面板不丢 bridge：ghost 继续计时；start 仍能清空', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement

    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())
    pushRaw(intentFrame())
    await waitFor(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(1))

    fireEvent.click(document.querySelector('[data-cluster-tree-panel-close]') as HTMLElement)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).toBeNull())
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('1')

    pushRaw(startFrame())
    await waitFor(() => expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0'))
  })

  it('cancel ⇒ 驻留后归零（无失败立方体）', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement

    pushRaw(intentFrame())
    await waitFor(() => expect(trigger.getAttribute('data-r9-entry-pending')).toBe('1'))
    pushRaw(cancelFrame())
    await act(async () => {
      await sleep(80)
    })
    expect(trigger.getAttribute('data-r9-entry-pending'), '驻留期内仍可感知').toBe('1')
    await waitFor(() => expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0'))
    expect(document.querySelectorAll('[data-cluster-tree-trigger]').length).toBeGreaterThan(0)
  })

  it('非法帧不建 ghost；非 raw / 非本会话帧忽略', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement

    pushRaw(intentFrame({ childKernelSessionId: '' }))
    pushChunk({ type: 'text-delta', textDelta: 'x' })
    pushRaw(intentFrame({ intentKey: 'other:key' }), 'another-session')
    await sleep(300)
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0')
    // text-delta 是根进展证据 ⇒ 相位 working（不是 preparing）；但不建 ghost。
    expect(trigger.getAttribute('data-r9-entry-phase')).toBe('working')
    expect(document.querySelector('[data-r9-ghost]')).toBeNull()

    // 正控制：合法 intent 仍能建 ghost（证明上面不是「观测没发生」）
    pushRaw(intentFrame())
    await waitFor(() => expect(trigger.getAttribute('data-r9-entry-pending')).toBe('1'))
  })
})

describe('R9-1 诊断环 start 关联（真实帧形状）', () => {
  it('intent(childKernel) 后 start(childKernel only) 合并为单条（intentAt 保留 + startAt 写入）', async () => {
    const bridge = await import('@renderer/pages/agents/hooks/useClusterIntentBridge')
    bridge.resetIntentTimings()
    const intent = {
      type: 'subagent-intent',
      childKernelSessionId: 'ses_k1',
      parentKernelSessionId: 'ses_p1',
      parentSessionId: 'cherry_p1',
      ref: '',
      intentKey: 'ses_p1:ses_k1',
      task: 't',
      subagent: { name: 'eureka', kind: 'task' },
      atMs: 1,
      source: 'main-subagent-start',
      restored: 'unknown'
    }
    const start = { type: 'subagent-start', childKernelSessionId: 'ses_k1', childSessionId: 'cherry_c1' }
    bridge.recordIntentFrameTiming(intent, 1000)
    bridge.recordIntentFrameTiming(start, 1328)
    const ring = bridge.readIntentTimings()
    expect(ring).toHaveLength(1)
    expect(ring[0].intentAt).toBe(1000)
    expect(ring[0].startAt).toBe(1328)
    expect(ring[0].childSessionId).toBe('cherry_c1')
    expect(() => expect(ring).toHaveLength(2)).toThrow()
  })

  it('多实例乱序：start-only 先落 + intent 后到 + start 再到 ⇒ 最终单条（无重复 start）', async () => {
    const bridge = await import('@renderer/pages/agents/hooks/useClusterIntentBridge')
    bridge.resetIntentTimings()
    const intent = {
      type: 'subagent-intent',
      childKernelSessionId: 'ses_k2',
      parentKernelSessionId: 'ses_p2',
      parentSessionId: 'cherry_p2',
      ref: '',
      intentKey: 'ses_p2:ses_k2',
      task: 't',
      subagent: { name: 'eureka', kind: 'task' },
      atMs: 1,
      source: 'main-subagent-start',
      restored: 'unknown'
    }
    const start = { type: 'subagent-start', childKernelSessionId: 'ses_k2', childSessionId: 'cherry_c2' }
    // 模拟晚挂载实例：start-only 先写
    bridge.recordIntentFrameTiming(start, 900)
    expect(bridge.readIntentTimings()).toHaveLength(1)
    // 另一实例的 intent 后到：立即合并 start-only（不再依赖后续 start）
    bridge.recordIntentFrameTiming(intent, 1000)
    expect(bridge.readIntentTimings()).toHaveLength(1)
    expect(bridge.readIntentTimings()[0].startAt).toBe(900)
    // 再一个 start：就地更新同一条
    bridge.recordIntentFrameTiming(start, 1328)
    const ring = bridge.readIntentTimings()
    expect(ring).toHaveLength(1)
    expect(ring[0].intentAt).toBe(1000)
    expect(ring[0].startAt).toBe(1328)
    expect(() => expect(ring).toHaveLength(2)).toThrow()
  })
})

describe('R9-1 start-hold 测试 seam（仅注入口径）', () => {
  it('seam 边界：缺省/0/负数/NaN/Infinity/字符串 ⇒ 0（生产零行为）', async () => {
    const bridgeMod = await import('@renderer/pages/agents/hooks/useClusterIntentBridge')
    const g = globalThis as unknown as Record<string, unknown>
    for (const value of [undefined, 0, -1, Number.NaN, Number.POSITIVE_INFINITY, '500']) {
      if (value === undefined) delete g.__R9_GHOST_START_HOLD_MS__
      else g.__R9_GHOST_START_HOLD_MS__ = value
      expect(bridgeMod.readStartHoldMs(), `值 ${String(value)} ⇒ 0`).toBe(0)
    }
    g.__R9_GHOST_START_HOLD_MS__ = 400
    expect(bridgeMod.readStartHoldMs(), '生效值 = 正数毫秒').toBe(400)
    delete g.__R9_GHOST_START_HOLD_MS__
    // 红先证（反事实）：缺省时若判有注入延迟，必抛
    expect(() => expect(bridgeMod.readStartHoldMs()).toBe(400)).toThrow()
  })

  it('无 seam（hold=0）与生产同构：start 同帧消费，ghost 立即消失（无延迟）', async () => {
    const bridgeMod = await import('@renderer/pages/agents/hooks/useClusterIntentBridge')
    expect(bridgeMod.readStartHoldMs(), '器械自检：无注入').toBe(0)
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())
    pushRaw(intentFrame())
    await waitFor(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(1))
    // pushRaw 已包在 act 内：start 在本帧同步消费（无 setTimeout 窗口）
    pushRaw(startFrame())
    expect(document.querySelectorAll('[data-r9-ghost="1"]').length, '无 seam ⇒ 同帧归零').toBe(0)
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0')
    // 红先证（反事实）：若生产路径被注入延迟，此断言必抛
    expect(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(1)).toThrow()
  })

  it('hold>0：ghost 保留到 hold 到期后才被 start 清除', async () => {
    ;(globalThis as unknown as { __R9_GHOST_START_HOLD_MS__?: number }).__R9_GHOST_START_HOLD_MS__ = 500
    const bridgeMod = await import('@renderer/pages/agents/hooks/useClusterIntentBridge')
    expect(bridgeMod.readStartHoldMs(), '器械自检：seam 可读').toBe(500)
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await waitFor(() => expect(streamMocks.handler).not.toBeNull())
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())
    pushRaw(intentFrame())
    await waitFor(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(1))
    pushRaw(startFrame())
    await sleep(150)
    // hold 内：start 未被消费 ⇒ ghost 仍在（证明 seam 生效）
    expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(1)
    await waitFor(() => expect(document.querySelectorAll('[data-r9-ghost="1"]').length).toBe(0), { timeout: 2500 })
    expect(trigger.getAttribute('data-r9-entry-pending')).toBe('0')
  })
})
