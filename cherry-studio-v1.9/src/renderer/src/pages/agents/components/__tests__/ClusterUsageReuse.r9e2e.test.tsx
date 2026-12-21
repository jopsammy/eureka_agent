/**
 * R9 / G2-FIX（2026-10-27）：跨回合复用 usage — **真实组件路径**端到端契约（通道 A）。
 *
 * 目的：不 mock `useRootTurnMeta` / `useClusterUsageInstances` / Panel / Canvas。
 * 真实 store（messages + messageBlocks）→ 真实 hooks → ClusterTreeEntry 面板 → DOM 锚点。
 * 只 mock 数据服务（useRuntime 会话选择 / useDelegatedSessions 子树 / 面板动作 / EventService）。
 *
 * 覆盖（CP-V S6 / G2 任务）：
 * 1. **真实块形态**：ToolMessageBlock 只有 `metadata.rawMcpToolResponse.{tool.name,arguments}`，
 *    没有顶层 `toolName` / `arguments`（L-LIVE 根因：旧实现只读顶层 ⇒ usage_total=0）；
 * 2. **late fill（先空后补齐）**：块先建空 arguments ⇒ 0；同一块被 store 更新补齐 `task_id`
 *    ⇒ 反应式重算为 1（不需要 reload / 重新挂载）；
 * 3. **当前树注入**：child 创建于旧回合（created_at 早于当前回合起点）仍进入当前树
 *    （nodeId 恒 = childSessionId，instanceId 只作注记）；
 * 4. **DOM 锚点**：`data-r9-usage-total` / `data-r9-usage-instance` / `data-r9-usage-count` /
 *    `data-r9-usage-origin` / `data-r9-usage-reuse` / `data-r9-usage-badge`；
 * 5. **归档不抛**：切到归档 tab（真实 `buildTurnArchive` 路径）无错误边界 / 无 alert。
 *
 * 反事实断言内嵌：0 与 1 两个状态都必须可区分；instanceId 绝不等作 nodeId。
 */
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const runtimeState = vi.hoisted(() => ({
  activeAgentId: 'agent-r9reuse' as string | null,
  activeSessionIdMap: { 'agent-r9reuse': 'root-r9reuse' } as Record<string, string>,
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
import { updateOneBlock, upsertOneBlock } from '@renderer/store/messageBlock'
import { newMessagesActions } from '@renderer/store/newMessage'
import type { MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

const ROOT = 'root-r9reuse'
const TOPIC = buildAgentSessionTopicId(ROOT)
const CHILD = 'session_child_r9reuse'
const TASK_BLOCK_ID = 'blk-task-r9reuse'
const U1 = 'u-r9reuse-1'
const U2 = 'u-r9reuse-2'
const A2 = 'a-r9reuse-2'
const T1_START = '2026-10-27T10:00:00.000Z'
const T1_CHILD_CREATED = '2026-10-27T10:00:10.000Z'
const T2_START = '2026-10-27T10:05:00.000Z'
const TASK_AT = '2026-10-27T10:05:30.000Z'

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

/** 真实块形态：无顶层 toolName / arguments；参数只在 metadata.rawMcpToolResponse.arguments。 */
const taskBlock = (taskIdArguments: Record<string, unknown>): MessageBlock =>
  ({
    id: TASK_BLOCK_ID,
    messageId: A2,
    type: MessageBlockType.TOOL,
    createdAt: TASK_AT,
    status: 'success',
    metadata: {
      rawMcpToolResponse: {
        id: 'call-r9reuse-1',
        tool: { id: 'task', name: 'task', description: 'task', type: 'provider' },
        arguments: taskIdArguments,
        status: 'pending'
      }
    }
  }) as unknown as MessageBlock

const panelRoot = (): HTMLElement | null => document.querySelector('[data-cluster-panel-root]')
const usageTotal = (): string | null => panelRoot()?.getAttribute('data-r9-usage-total') ?? null
const childNode = (): HTMLElement | null => document.querySelector(`[data-r9-session-id="${CHILD}"]`)

const seedTurns = (): void => {
  act(() => {
    store.dispatch(
      newMessagesActions.addMessage({
        topicId: TOPIC,
        message: { id: U1, role: 'user', topicId: TOPIC, createdAt: T1_START, status: 'success', blocks: [] } as never
      })
    )
    store.dispatch(
      newMessagesActions.addMessage({
        topicId: TOPIC,
        message: { id: U2, role: 'user', topicId: TOPIC, createdAt: T2_START, status: 'success', blocks: [] } as never
      })
    )
    store.dispatch(
      newMessagesActions.addMessage({
        topicId: TOPIC,
        message: {
          id: A2,
          role: 'assistant',
          topicId: TOPIC,
          createdAt: TASK_AT,
          status: 'success',
          blocks: [TASK_BLOCK_ID]
        } as never
      })
    )
  })
}

const fillTaskId = (taskId: string): void => {
  act(() => {
    store.dispatch(
      updateOneBlock({
        id: TASK_BLOCK_ID,
        changes: {
          metadata: {
            rawMcpToolResponse: {
              id: 'call-r9reuse-1',
              tool: { id: 'task', name: 'task', description: 'task', type: 'provider' },
              arguments: { task_id: taskId },
              status: 'done'
            }
          }
        } as never
      })
    )
  })
}

beforeEach(async () => {
  // O9（F02-DEEP3）：面板 open 态持久化在 sessionStorage，跨用例不清会让 openPanel() 变成「关闭」。
  ;(await import('../ClusterTreeTrigger')).resetClusterPanelOpen()
  runtimeState.activeAgentId = 'agent-r9reuse'
  runtimeState.activeSessionIdMap = { 'agent-r9reuse': ROOT }
  delegatedState.entries = [
    {
      childSessionId: CHILD,
      displayName: '复用子节点',
      child: { created_at: T1_CHILD_CREATED },
      block: null
    }
  ]
  actionMocks.terminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
  actionMocks.sendParentMessage.mockReset().mockResolvedValue({ delivered: false, reason: 'empty' })
  eventMocks.emit.mockReset()
  installStream()
  ;(globalThis as unknown as { __R9_INTENT_TIMINGS__?: unknown }).__R9_INTENT_TIMINGS__ = []
  delete (globalThis as unknown as { __R9_GHOST_START_HOLD_MS__?: unknown }).__R9_GHOST_START_HOLD_MS__
  seedTurns()
  // 先空（真实“先空后补齐”窗口）
  act(() => {
    store.dispatch(upsertOneBlock(taskBlock({})))
  })
  act(() => {
    store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: false }))
  })
})

afterEach(() => {
  cleanup()
})

const openPanel = async (): Promise<void> => {
  const { default: ClusterTreeEntry } = await import('../ClusterTreeTrigger')
  const { container } = render(<ClusterTreeEntry />)
  const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement | null
  expect(trigger, '器械自检：集群树 chip 存在').not.toBeNull()
  fireEvent.click(trigger as HTMLElement)
  await waitFor(() => expect(panelRoot()).not.toBeNull())
}

describe('R9 G2 · 跨回合复用 usage 的真实组件路径（store → hooks → DOM）', () => {
  it('空 arguments ⇒ 0；补齐 task_id ⇒ 反应式 1；旧 created_at 的 child 仍注入当前树', async () => {
    await openPanel()

    // 阶段 1：块在，但 metadata arguments 为空 ⇒ 不伪造 usage；child 创建于旧回合 ⇒ 当前树不含它。
    expect(usageTotal(), '空参数不得伪造 usage').toBe('0')
    expect(document.querySelector('[data-r9-usage-instance]'), '无 instance 注记').toBeNull()
    expect(childNode(), '旧 created_at 的 child 默认不在当前树').toBeNull()

    // 阶段 2：同一块被 store 更新（late fill）⇒ 反应式重算，无需 reload / 重新挂载。
    fillTaskId(CHILD)

    await waitFor(() => expect(usageTotal()).toBe('1'))
    const node = childNode()
    expect(node, '复用 child 已注入当前树').not.toBeNull()
    // 节点身份恒为真实 childSessionId；instanceId 只作注记（CP-V S6：绝不作 nodeId）。
    expect(node?.getAttribute('data-r9-session-id')).toBe(CHILD)
    expect(node?.getAttribute('data-r9-usage-instance')).toBe(`reuse:${U2}:${CHILD}`)
    expect(node?.getAttribute('data-r9-instance-id')).toBe(`reuse:${U2}:${CHILD}`)
    expect(node?.getAttribute('data-r9-usage-session')).toBe(CHILD)
    expect(node?.getAttribute('data-r9-usage-origin')).toBe(U2)
    expect(node?.getAttribute('data-r9-usage-count')).toBe('1')
    expect(node?.getAttribute('data-r9-usage-reuse')).toBe('true')
    const badge = node?.querySelector('[data-r9-usage-badge]')
    expect(badge, '复用徽标存在').not.toBeNull()
    expect((badge?.textContent ?? '').trim()).toBe('×1')

    // 反事实：instanceId 绝不等于 nodeId；total 不得回 0。
    expect(node?.getAttribute('data-r9-usage-instance')).not.toBe(CHILD)
    expect(() => expect(usageTotal()).toBe('0')).toThrow()
  })

  it('同回合多次使用：合并为 1 个复用实例，usageCount 累加', async () => {
    await openPanel()
    // 同一回合已经有一次使用（late fill 补齐第一个块）。
    fillTaskId(CHILD)
    await waitFor(() => expect(usageTotal()).toBe('1'))

    // 第二个 task 块（同回合）出现在同一 assistant 消息里。
    act(() => {
      store.dispatch(
        upsertOneBlock({
          id: 'blk-task-r9reuse-2',
          messageId: A2,
          type: MessageBlockType.TOOL,
          createdAt: '2026-10-27T10:05:40.000Z',
          status: 'success',
          metadata: {
            rawMcpToolResponse: {
              id: 'call-r9reuse-2',
              tool: { id: 'task', name: 'task', description: 'task', type: 'provider' },
              arguments: { task_id: CHILD },
              status: 'done'
            }
          }
        } as never)
      )
      store.dispatch(
        newMessagesActions.updateMessage({
          topicId: TOPIC,
          messageId: A2,
          updates: { blocks: [TASK_BLOCK_ID, 'blk-task-r9reuse-2'] }
        } as never)
      )
    })

    expect(store.getState().messages.entities[A2]?.blocks).toEqual([TASK_BLOCK_ID, 'blk-task-r9reuse-2'])
    expect(Boolean(store.getState().messageBlocks.entities['blk-task-r9reuse-2'])).toBe(true)
    await waitFor(() => expect(childNode()?.getAttribute('data-r9-usage-count')).toBe('2'))
    expect(usageTotal()).toBe('1')
    const node = childNode()
    expect(node?.getAttribute('data-r9-usage-count')).toBe('2')
    expect(node?.querySelector('[data-r9-usage-badge]')?.textContent?.trim()).toBe('×2')
    // 反事实：合并失败会得到 2。
    expect(() => expect(usageTotal()).toBe('2')).toThrow()
  })

  it('归档 tab（真实 buildTurnArchive 路径）不抛：无错误边界 / 无 alert', async () => {
    await openPanel()
    fillTaskId(CHILD)
    await waitFor(() => expect(usageTotal()).toBe('1'))

    const before = document.querySelectorAll('[role="alert"]').length
    const tabs = Array.from(document.querySelectorAll('[role="tab"]')) as HTMLElement[]
    const archiveTab = tabs.find((tab) => (tab.textContent ?? '').trim() === '归档')
    expect(archiveTab, '器械自检：归档 tab 存在').toBeDefined()
    fireEvent.click(archiveTab as HTMLElement)

    await waitFor(() => expect(document.querySelector('[data-cluster-archive-view="true"]')).not.toBeNull())
    // u1 的历史记录确实含同一 child（created_at 10:00:10 → u1）；当前回合按 instanceId 分组 ⇒ 不撞组/不抛。
    expect(
      document.querySelector('[data-cluster-archive]')?.getAttribute('data-archive-history-count')
    ).toBe('1')
    expect(document.querySelectorAll('[role="alert"]').length).toBe(before)
    expect(document.querySelector('[data-cluster-panel-root]')).not.toBeNull()

    // 返回当前：复用节点仍在（场景切换不丢当前树）。
    const currentTab = Array.from(document.querySelectorAll('[role="tab"]')).find(
      (tab) => (tab.textContent ?? '').trim() === '当前'
    ) as HTMLElement | undefined
    expect(currentTab).toBeDefined()
    fireEvent.click(currentTab as HTMLElement)
    await waitFor(() => expect(childNode()).not.toBeNull())
  })
})
