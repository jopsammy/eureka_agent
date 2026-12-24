/**
 * useClusterTurnToolCount 逻辑测试（2026-12-09，AH）。
 *
 * 纯逻辑（不挂载产品 React 组件树；经 renderHook 驱动 hook 状态机，jsdom `renderer` project）。
 * `load` 以固定 messages/blocks 注入，验证：多子聚合 / 本回合裁剪 / 失败不伪造 0 / disabled·非法起点。
 *
 * 红先证（反事实断言）：每条核心判据旁附 `expect(() => expect(actual).toBe(<错误值>)).toThrow()`。
 *
 * 运行（经 Python subprocess 调 node.exe；PowerShell 直调 node.exe 被安全层拦截）：
 *   pnpm exec vitest run --project renderer src/renderer/src/pages/agents/hooks/__tests__/useClusterTurnToolCount.logic.test.ts
 */
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { cleanup, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { useClusterTurnToolCount } from '../useClusterTurnToolCount'

const T0 = Date.parse('2026-12-09T10:00:00.000Z')
const at = (offsetMs: number): string => new Date(T0 + offsetMs).toISOString()

const toolBlock = (id: string, createdAt: string): MessageBlock =>
  ({ id, messageId: 'm', type: MessageBlockType.TOOL, createdAt, status: 'success' }) as unknown as MessageBlock
const assistantMessage = (id: string, createdAt: string, blockIds: string[]): Message =>
  ({ id, role: 'assistant', createdAt, blocks: blockIds }) as unknown as Message

const counterfactualThrows = (fn: () => void): void => {
  expect(fn).toThrow()
}

afterEach(() => {
  cleanup()
})

describe('useClusterTurnToolCount —— 多子聚合', () => {
  it('total = 根 + 各子代理本回合工具块数（含孙辈）', async () => {
    const childA = 'child-a'
    const childB = 'child-b'
    const children = [
      { id: childA, running: false },
      { id: childB, running: false }
    ]
    const mapping: Record<string, { messages: Message[]; blocks: MessageBlock[] }> = {
      [buildAgentSessionTopicId(childA)]: {
        messages: [assistantMessage('a1', at(1000), ['a-t1', 'a-t2'])],
        blocks: [toolBlock('a-t1', at(1000)), toolBlock('a-t2', at(2000))]
      },
      [buildAgentSessionTopicId(childB)]: {
        messages: [assistantMessage('b1', at(1000), ['b-t1', 'b-t2', 'b-t3'])],
        blocks: [toolBlock('b-t1', at(1000)), toolBlock('b-t2', at(2000)), toolBlock('b-t3', at(3000))]
      }
    }
    const load = vi.fn(async (topicId: string) => mapping[topicId] ?? { messages: [], blocks: [] })

    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: true, rootCount: 1, children, fromMs: T0, load })
    )

    await waitFor(() => expect(result.current.total).toBe(6)) // 1 + 2 + 3
    expect(result.current.complete).toBe(true)
    // 反事实：只算根（1）会错。
    counterfactualThrows(() => expect(result.current.total).toBe(1))
  })
})

describe('useClusterTurnToolCount —— 本回合裁剪（复用只计 fromMs 之后）', () => {
  it('复用子代理：早于本回合起点的 TOOL 块不计', async () => {
    const child = 'reuse-child'
    const children = [{ id: child, running: false }]
    const mapping: Record<string, { messages: Message[]; blocks: MessageBlock[] }> = {
      [buildAgentSessionTopicId(child)]: {
        // 承载消息晚于起点；块一前一后（复用的上一回合工具 + 本回合工具）。
        messages: [assistantMessage('m1', at(0), ['old-tool', 'new-tool'])],
        blocks: [toolBlock('old-tool', at(-60_000)), toolBlock('new-tool', at(1000))]
      }
    }
    const load = vi.fn(async (topicId: string) => mapping[topicId] ?? { messages: [], blocks: [] })

    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: true, rootCount: 0, children, fromMs: T0, load })
    )

    await waitFor(() => expect(result.current.total).toBe(1))
    // 反事实：把旧的也计进去会得 2。
    counterfactualThrows(() => expect(result.current.total).toBe(2))
  })
})

describe('useClusterTurnToolCount —— 失败不伪造 0', () => {
  it('单 child 读取失败 ⇒ 不计 0、complete=false，total 为已知下界', async () => {
    const okChild = 'ok-child'
    const badChild = 'bad-child'
    const children = [
      { id: okChild, running: false },
      { id: badChild, running: false }
    ]
    const okData = {
      messages: [assistantMessage('o1', at(1000), ['o-t1', 'o-t2'])],
      blocks: [toolBlock('o-t1', at(1000)), toolBlock('o-t2', at(2000))]
    }
    const load = vi.fn(async (topicId: string) => {
      if (topicId === buildAgentSessionTopicId(badChild)) throw new Error('boom')
      return okData
    })

    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: true, rootCount: 0, children, fromMs: T0, load })
    )

    await waitFor(() => expect(result.current.total).toBe(2))
    expect(result.current.complete).toBe(false)
    // 反事实：把「有子未判定」误报为 complete 会错。
    counterfactualThrows(() => expect(result.current.complete).toBe(true))
  })
})

describe('useClusterTurnToolCount —— disabled / 非法起点', () => {
  it('enabled=false ⇒ total null + complete false，且不读', async () => {
    const load = vi.fn(async () => ({ messages: [], blocks: [] }))
    const children = [{ id: 'c', running: false }]
    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: false, rootCount: 5, children, fromMs: T0, load })
    )
    await new Promise((resolve) => setTimeout(resolve, 10))
    expect(result.current.total).toBeNull()
    expect(result.current.complete).toBe(false)
    expect(load).not.toHaveBeenCalled()
    counterfactualThrows(() => expect(result.current.total).toBe(5))
  })

  it('enabled=true 但 fromMs 非法 ⇒ 不读子会话，仍展示根计数（total=5, complete=false）', async () => {
    const load = vi.fn(async () => ({ messages: [], blocks: [] }))
    const children = [{ id: 'c', running: false }]
    const { result } = renderHook(() =>
      useClusterTurnToolCount({ enabled: true, rootCount: 5, children, fromMs: Number.NaN, load })
    )
    await new Promise((resolve) => setTimeout(resolve, 10))
    // SW-2：根计数是真实下界 ⇒ 展示；但未聚合子代理 ⇒ complete=false。
    expect(result.current.total).toBe(5)
    expect(result.current.complete).toBe(false)
    expect(load).not.toHaveBeenCalled() // fromMs 非法 ⇒ 无法裁剪，不读子会话
    // 反事实：把该边界态误省为 null 会错（相对旧行为是回退）。
    counterfactualThrows(() => expect(result.current.total).toBeNull())
  })
})
