/**
 * R1-4 状态集成（W1-β / G1 状态真相组；A7）。
 *
 * 装配 = **真** `createSubagentCallbacks` → **真** `subagentStateRegistry` → **真**
 * `buildClusterTree` → **真** `ClusterTreePanel/Trigger`（经 `ClusterTreeEntry` 默认导出）；
 * 仅数据源边界（`useRuntime` / `useDelegatedSessions` / `useClusterTreeActions` / Dexie /
 * EventService）按既有组件测试范式 mock。
 *
 * 判据（组级契约）：
 * - 出生窗口（start 后 0.5s 采样）**不得**出现 `completed` 桶；
 * - 未知 / 缺席节点（registry 无记录）进 `unknown` 桶，而非 completed（也不得落伪 requested）；
 * - `completed` 只由显式完成证据（finish `status=completed`）派生（非恒真对照）；
 * - 状态唯一源 = registry（`stateOf` 真读取 + 订阅触发重算），不新增第二状态源。
 *
 * 先红先证：
 * - `A7-02` 缺席 ⇒ unknown：改前（`stateOf = projectSubagentState(id).state`）缺席落
 *   requested ⇒ 本断言 `AssertionError`（RED 证据见 integration/red_a7_absent.log）；
 * - 出生窗口 / 显式完成两条附正反控制（`CTRL-01` 证明 completed 可被观测；`A7-04`
 *   `it.fails` 反事实证明「出生即 completed」断言必失败）。
 */
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { SubagentMessageBlock } from '@renderer/types/newMessage'

const loggerMocks = vi.hoisted(() => ({
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))

vi.mock('@logger', () => ({
  loggerService: { withContext: () => loggerMocks }
}))

/** 内存版 message_blocks 表桩（与 R0RedF1Finish 同构）。 */
const fakeDb = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const clone = <T,>(value: T): T => (value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T))
  const table = {
    async put(record: { id: string }) {
      store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async bulkPut(records: Array<{ id: string }>) {
      for (const record of records) store.set(record.id, clone(record) as Record<string, unknown>)
    },
    async update(key: string, changes: Record<string, unknown>) {
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...(clone(changes) as Record<string, unknown>) })
      return 1
    },
    async get(key: string) {
      return clone(store.get(key))
    }
  }
  return { table, reset: () => store.clear() }
})

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fakeDb.table },
  db: { message_blocks: fakeDb.table }
}))

const runtimeState = vi.hoisted(() => ({
  activeAgentId: 'agent-r1' as string | null,
  activeSessionIdMap: { 'agent-r1': 'root-r1' } as Record<string, string>
}))

const delegatedState = vi.hoisted(() => ({ entries: [] as unknown[] }))

const actionMocks = vi.hoisted(() => ({
  terminateNode: vi.fn(),
  sendParentMessage: vi.fn()
}))

const eventMocks = vi.hoisted(() => ({ emit: vi.fn() }))

// R3-1 接线：本集成测试不注入真实根输入（null ⇒ unassigned，不影响状态真相判据）。
const rootInputState = vi.hoisted(() => ({ id: null as string | null }))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: runtimeState }),
  modelGenerating: () => Promise.resolve()
}))

vi.mock('@renderer/hooks/agents/useRootInputId', () => ({
  useRootInputId: () => rootInputState.id
}))

vi.mock('@renderer/hooks/agents/useDelegatedSessions', () => ({
  useDelegatedSessions: () => ({ delegatedSessions: delegatedState.entries, reload: async () => undefined }),
  mergeDelegatedSessions: () => []
}))

vi.mock('@renderer/pages/agents/hooks/useClusterTreeActions', () => ({
  useClusterTreeActions: () => actionMocks
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT', SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { emit: eventMocks.emit, on: () => () => undefined }
}))

const ROOT = 'root-r1'
const C1 = 'child-r1-c1'
const C2 = 'child-r1-c2'
const REF = 'task_child-r1-c1'

const FLUSH = () => new Promise((resolve) => setTimeout(resolve, 0))

const entry = (id: string, name: string) => ({
  key: id,
  childSessionId: id,
  origin: 'db' as const,
  displayName: name,
  child: { id, name, parent_session_id: ROOT, source: 'delegation' },
  block: null,
  unattributed: false
})

/** 真回调装配（块存储 = 本地 entities；Dexie = fakeDb.table）。 */
const setupCallbacks = async () => {
  const entities: Record<string, SubagentMessageBlock> = {}
  const handleBlockTransition = vi.fn(async (newBlock: SubagentMessageBlock) => {
    entities[newBlock.id] = { ...newBlock }
  })
  const smartBlockUpdate = vi.fn((id: string, changes: Partial<SubagentMessageBlock>) => {
    entities[id] = { ...(entities[id] ?? ({} as SubagentMessageBlock)), ...changes, id }
  })
  const { createSubagentCallbacks } = await import(
    '@renderer/services/messageStreaming/callbacks/subagentCallbacks'
  )
  const callbacks = createSubagentCallbacks({
    blockManager: {
      hasInitialPlaceholder: false,
      initialPlaceholderBlockId: null,
      handleBlockTransition,
      smartBlockUpdate
    } as never,
    assistantMsgId: 'msg-r1-integration',
    topicId: 'topic-r1-integration',
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities }
}

const startEvent = () => ({
  type: 'subagent-start',
  ref: REF,
  subagent: { name: 'general', kind: 'task' },
  childSessionId: C1,
  childKernelSessionId: 'ses_child_r1_c1',
  parentSessionId: ROOT,
  task: 'R1-4 集成子任务'
})

const finishEvent = (over: Record<string, unknown> = {}) => ({
  type: 'subagent-finish',
  ref: REF,
  childSessionId: C1,
  childKernelSessionId: 'ses_child_r1_c1',
  anchorPath: 'r1/out.md',
  decision: 'ok',
  ...over
})

const bucketOf = (id: string): string | null =>
  document
    .querySelector(`[data-cluster-node="${id}"]`)
    ?.getAttribute('data-cluster-bucket') ?? null

const openPanel = async (container: HTMLElement) => {
  fireEvent.click(container.querySelector('[data-cluster-tree-trigger]')!)
  await waitFor(() => {
    expect(document.querySelector('[data-cluster-panel="true"]')).not.toBeNull()
  })
  // 器械自检：目标节点锚点必须真实命中（0 命中 = 当前不可判定，不得报绿/红）
  await waitFor(() => {
    expect(document.querySelectorAll('[data-cluster-node]').length).toBeGreaterThanOrEqual(2)
  })
}

const load = () => import('../ClusterTreeTrigger')
const loadRegistry = async () => {
  const mod = await import('@renderer/services/subagent/subagentState')
  return mod.subagentStateRegistry
}

beforeEach(async () => {
  fakeDb.reset()
  // O9（F02-DEEP3）：面板 open 态持久化在 sessionStorage['eureka.cluster.panel.open']，
  // 跨用例不清会让下一次点击变成「关闭」而不是「打开」（产品提供 resetClusterPanelOpen 供测试隔离）。
  ;(await load()).resetClusterPanelOpen()
  runtimeState.activeAgentId = 'agent-r1'
  runtimeState.activeSessionIdMap = { 'agent-r1': ROOT }
  delegatedState.entries = [entry(C1, '集成子代理一'), entry(C2, '集成子代理二')]
  actionMocks.terminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
  actionMocks.sendParentMessage.mockReset().mockResolvedValue({ delivered: false, reason: 'empty' })
  eventMocks.emit.mockReset()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
})

afterEach(async () => {
  cleanup()
  const registry = await loadRegistry()
  registry.clear()
})

describe('R1-4 状态集成（A7：真 callbacks + registry + clusterTree + Panel）', () => {
  it('R1-4-A7-02 未知/缺席节点 ⇒ unknown 桶（不得 completed，也不得伪 requested）', async () => {
    const registry = await loadRegistry()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await openPanel(container)

    // 器械自检：两个节点 id 与 DB 行映射成功；registry 确实「缺席」（观测动作发生性）
    expect(document.querySelector(`[data-cluster-node="${C1}"]`)).not.toBeNull()
    expect(document.querySelector(`[data-cluster-node="${C2}"]`)).not.toBeNull()
    expect(registry.has(C1)).toBe(false)
    expect(registry.has(C2)).toBe(false)

    expect(bucketOf(C1)).toBe('unknown')
    expect(bucketOf(C2)).toBe('unknown')
    expect(bucketOf(C1)).not.toBe('completed')
    expect(bucketOf(C2)).not.toBe('completed')
  })

  it('R1-4-A7-01 出生窗口（start 后 0.5s 采样）内不得出现 completed', async () => {
    const registry = await loadRegistry()
    const { callbacks } = await setupCallbacks()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await openPanel(container)

    act(() => {
      callbacks.onRawData(startEvent())
    })
    await FLUSH()

    // 器械自检：start 写面确实发生（registry 有记录 + 节点 id 映射）
    expect(registry.has(C1)).toBe(true)
    expect(document.querySelector(`[data-cluster-node="${C1}"]`)).not.toBeNull()

    // 0.5s 窗口 = 5 × 100ms 采样；任一拍 completed 即红
    for (let i = 0; i < 5; i += 1) {
      if (i > 0) await new Promise((resolve) => setTimeout(resolve, 100))
      // React 状态可能晚一拍落地：采样前让微任务/渲染推进
      await FLUSH()
      expect(bucketOf(C1), `出生窗口第 ${i} 拍（t≈${i * 100}ms）不得 completed`).not.toBe('completed')
    }
    // 出生窗口结束仍不得 completed；且 registry 不是 succeeded
    expect(registry.project(C1).state).not.toBe('succeeded')
  })

  it('R1-4-A7-03 finish 缺省 status ⇒ unknown 桶（无证据不得 completed）', async () => {
    const registry = await loadRegistry()
    const { callbacks } = await setupCallbacks()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await openPanel(container)

    act(() => {
      callbacks.onRawData(startEvent())
    })
    await FLUSH()
    act(() => {
      callbacks.onRawData(finishEvent())
    })
    await FLUSH()

    // 器械自检：finish 帧确实被消费（registry 已存在）
    expect(registry.has(C1)).toBe(true)
    await waitFor(() => {
      expect(bucketOf(C1)).toBe('unknown')
    })
    expect(registry.project(C1).state).not.toBe('succeeded')
  })

  it('R1-4-CTRL-01 显式完成证据 ⇒ completed（非恒真对照：completed 桶可被观测）', async () => {
    const registry = await loadRegistry()
    const { callbacks } = await setupCallbacks()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await openPanel(container)

    act(() => {
      callbacks.onRawData(startEvent())
    })
    await FLUSH()
    act(() => {
      callbacks.onRawData(finishEvent({ status: 'completed' }))
    })
    await FLUSH()

    await waitFor(() => {
      expect(bucketOf(C1)).toBe('completed')
    })
    expect(registry.project(C1).state).toBe('succeeded')
  })

  it.fails('R1-4-A7-04 反事实（区分力）：出生即 completed 的断言必须失败', async () => {
    const { callbacks } = await setupCallbacks()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await openPanel(container)
    act(() => {
      callbacks.onRawData(startEvent())
    })
    await FLUSH()
    // 故意断言错误期望：出生窗口内 completed。判据若恒真则本用例不会失败 ⇒ 无区分力。
    expect(bucketOf(C1)).toBe('completed')
  })

  it('R1-4-A7-05 订阅驱动：finish 后 Panel 由 running(非 completed) 重算为 unknown（无第二状态源）', async () => {
    const registry = await loadRegistry()
    const { callbacks } = await setupCallbacks()
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    await openPanel(container)

    act(() => {
      callbacks.onRawData(startEvent())
    })
    await FLUSH()
    const afterStart = bucketOf(C1)
    expect(afterStart).not.toBe('completed')

    act(() => {
      callbacks.onRawData(finishEvent())
    })
    await waitFor(() => {
      expect(bucketOf(C1)).toBe('unknown')
    })
    expect(registry.has(C1)).toBe(true)
    // 块状态与 registry 同向（callbacks 消费 finish 的证据门，非 UI 层另判）
    expect(registry.project(C1).state).toBe('unknown')
  })
})
