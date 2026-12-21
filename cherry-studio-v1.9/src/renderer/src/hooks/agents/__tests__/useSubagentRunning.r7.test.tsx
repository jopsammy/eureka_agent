import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useClusterTerminalFacts } from '@renderer/pages/agents/hooks/useClusterTerminalFacts'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  latestTerminalFactOf,
  noteRunIdEvidence,
  noteRunStartEvidence,
  rememberTerminalFact
} from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

import type { DelegatedSessionItem } from '../useDelegatedSessions'
import { useRunningDelegatedSessions } from '../useRunningDelegatedSessions'
import { useRunningChildSessions } from '../useSubagentRunning'

const makeBlock = (
  id: string,
  status: MessageBlockStatus = MessageBlockStatus.WRITING,
  createdAt = '2026-10-25T00:00:00.000Z'
): SubagentMessageBlock =>
  ({
    id: `block-${id}`,
    messageId: 'm1',
    type: MessageBlockType.SUBAGENT,
    createdAt,
    status,
    subagent: { name: 'worker', kind: 'task' },
    ref: id,
    task: 'task',
    childSessionId: id
  }) as SubagentMessageBlock

describe('R7 主会话委派运行态幂等', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.remove('r7-child')
  })

  it('registry 已确认 cancelled 后，陈旧 WRITING 块不得把主会话琥珀条复活', async () => {
    const first = [makeBlock('r7-child')]
    const { result, rerender } = renderHook(({ blocks }) => useRunningChildSessions(blocks), {
      initialProps: { blocks: first }
    })

    await waitFor(() => expect(result.current.has('r7-child')).toBe(true))
    act(() => {
      subagentStateRegistry.settleFromEvidence('r7-child', 'cancelled', undefined, undefined, {
        allowTerminalNoop: true
      })
    })
    await waitFor(() => expect(result.current.has('r7-child')).toBe(false))

    // 模拟 stale 帧：块仍是 WRITING 且换了对象引用，终态仍然赢。
    rerender({ blocks: [makeBlock('r7-child')] })
    await waitFor(() => expect(result.current.has('r7-child')).toBe(false))
    expect(() => expect(result.current.has('r7-child')).toBe(true)).toThrow()
  })

  it('已确认终止事实优先于 reload 后重建的 WRITING registry', async () => {
    rememberTerminalFact('r7-child', {
      state: 'cancelled',
      endedAt: '2026-10-25T00:00:01.000Z'
    })
    subagentStateRegistry.remove('r7-child')
    subagentStateRegistry.ingestBlockStatus('r7-child', 'writing')

    const { result } = renderHook(() => useRunningChildSessions([makeBlock('r7-child')]))
    await waitFor(() => expect(result.current.has('r7-child')).toBe(false))
    expect(() => expect(result.current.has('r7-child')).toBe(true)).toThrow()
  })
})

/**
 * f27 R8 E4（2026-10-26）：同一 childSessionId 重新激活（新 run）后，旧 terminal fact
 * 不得继续压制。run 起点证据 = 该 run 委派块 `createdAt`（GROUP_CONTRACT §1）。
 * 红先证：修复前 `useRunningChildSessions` 只要见 fact 就排除（useSubagentRunning.ts:100）。
 */
describe('R8 E4 同 child 重激活（run 维度）', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
  })

  it('E4.1（RED）：fact 早于新 run 块 createdAt ⇒ 不得压制新 run', async () => {
    rememberTerminalFact('e4-child', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    const block = makeBlock('e4-child', MessageBlockStatus.WRITING, '2026-10-25T10:05:00.000Z')
    const { result } = renderHook(() => useRunningChildSessions([block]))

    await waitFor(() => expect(result.current.has('e4-child')).toBe(true))
    // 反事实：若判据恒假（新 run 仍被压制），上一行已抛错；此处显式留红锚。
    expect(() => expect(result.current.has('e4-child')).toBe(false)).toThrow()
  })

  it('E4.1b：同一 run（块 createdAt 早于 fact.endedAt）仍压制', async () => {
    rememberTerminalFact('e4-child-same', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    const block = makeBlock('e4-child-same', MessageBlockStatus.WRITING, '2026-10-25T09:00:00.000Z')
    const { result } = renderHook(() => useRunningChildSessions([block]))

    await waitFor(() => expect(result.current.has('e4-child-same')).toBe(false))
    expect(() => expect(result.current.has('e4-child-same')).toBe(true)).toThrow()
  })

  it('E4.1c（fail-closed）：run 起点不可解析 ⇒ 仍压制，不把未知洗成运行中', async () => {
    rememberTerminalFact('e4-child-unknown', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    const block = makeBlock('e4-child-unknown')
    delete (block as unknown as { createdAt?: string }).createdAt
    const { result } = renderHook(() => useRunningChildSessions([block]))

    await waitFor(() => expect(result.current.has('e4-child-unknown')).toBe(false))
    expect(() => expect(result.current.has('e4-child-unknown')).toBe(true)).toThrow()
  })

  it('E4.1d：reload 后 run-start 证据仍在（块未重建）⇒ 旧 fact 仍失效', async () => {
    rememberTerminalFact('e4-child-reload', {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z'
    })
    // 块仍是旧 run 的 createdAt（确定性键复用/reload 未重建），但新 run 证据已持久化。
    noteRunStartEvidence('e4-child-reload', Date.parse('2026-10-25T10:05:00.000Z'), 'live-start')
    const block = makeBlock('e4-child-reload', MessageBlockStatus.WRITING, '2026-10-25T09:00:00.000Z')
    const { result } = renderHook(() => useRunningChildSessions([block]))

    await waitFor(() => expect(result.current.has('e4-child-reload')).toBe(true))
    expect(() => expect(result.current.has('e4-child-reload')).toBe(false)).toThrow()
  })

  it('E4.4：树图例/详情 hook 只暴露有效 fact（新 run 证据后旧 fact 退出 UI）', async () => {
    const root = 'root-e4-tree'
    const storageKey = `eureka:cluster-terminal-facts:${root}`
    window.localStorage.removeItem(storageKey)
    const { result } = renderHook(() => useClusterTerminalFacts(root))

    act(() => {
      window.dispatchEvent(
        new CustomEvent('eureka:cluster-terminal', {
          detail: {
            id: 'e4-tree-child',
            state: 'cancelled',
            endedAt: '2026-10-25T10:00:00.000Z',
            scope: 'node'
          }
        })
      )
    })
    await waitFor(() => expect(result.current['e4-tree-child']).toBeTruthy())

    act(() => {
      noteRunStartEvidence('e4-tree-child', Date.parse('2026-10-25T10:05:00.000Z'), 'block-createdAt')
    })
    await waitFor(() => expect(result.current['e4-tree-child']).toBeUndefined())
    expect(() => expect(result.current['e4-tree-child']).toBeTruthy()).toThrow()
    // 历史保留：原始 fact 仍在，仅被标 superseded。
    expect(latestTerminalFactOf('e4-tree-child')?.supersededAt).toBeTruthy()
    window.localStorage.removeItem(storageKey)
  })

  it('E4.5：localStorage 同 key + 新 block id ⇒ 树 fact 失效、主会话 running、旧记录历史保留', async () => {
    const root = 'root-e4-localstorage'
    const storageKey = `eureka:cluster-terminal-facts:${root}`
    const child = 'e4-localstorage-child'
    const endedAt = '2026-10-25T10:00:00.000Z'
    const oldBlockId = `blk_subagent_${child}`
    window.localStorage.setItem(
      storageKey,
      JSON.stringify({ [child]: { state: 'cancelled', endedAt, scope: 'node' } })
    )
    try {
      // 树/详情读面先按 localStorage 旧 fact 显示终止。
      const tree = renderHook(() => useClusterTerminalFacts(root))
      await waitFor(() => expect(tree.result.current[child]).toBeTruthy())

      // 同一 child 的新 run：新 block id + createdAt > endedAt（run 起点证据）。
      const newRunBlock: SubagentMessageBlock = {
        ...makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T10:05:00.000Z'),
        id: 'blk-e4-localstorage-new-run'
      }
      expect(newRunBlock.id).not.toBe(oldBlockId)
      const { result } = renderHook(() => useRunningChildSessions([newRunBlock]))

      await waitFor(() => expect(result.current.has(child)).toBe(true))
      await waitFor(() => expect(tree.result.current[child]).toBeUndefined())
      expect(() => expect(tree.result.current[child]).toBeTruthy()).toThrow()

      // 历史保留：旧 endedAt 未被删除/改写，只被新 run 证据作废。
      const raw = latestTerminalFactOf(child)
      expect(raw?.endedAt).toBe(endedAt)
      expect(raw?.supersededAt).toBeTruthy()
      expect(raw?.supersededBy).toBe('block-createdAt')
    } finally {
      window.localStorage.removeItem(storageKey)
    }
  })
})

/**
 * f27 R8 叶 R（2026-10-26）：左栏委派区（useRunningDelegatedSessions）同样必须按 run 判活。
 * 红先证：修复前该 hook 只用 `terminalFactOf(child)`（仅读已持久化 run-start），完全忽略
 * entry.block.createdAt；同 child 新 run 块（新 block id / 更晚 createdAt）仍被旧 fact 压制。
 */
const delegatedEntry = (
  childSessionId: string,
  block: SubagentMessageBlock | null = null
): DelegatedSessionItem => ({
  key: childSessionId,
  childSessionId,
  origin: block ? 'block' : 'db',
  displayName: childSessionId,
  child: null,
  block,
  unattributed: false
})

const seedDelegatedTerminated = (child: string, endedAt = '2026-10-25T10:00:00.000Z'): void => {
  rememberTerminalFact(child, { state: 'cancelled', endedAt })
  subagentStateRegistry.settleFromEvidence(child, 'cancelled', undefined, undefined, {
    allowTerminalNoop: true
  })
}

describe('R8 叶 R：委派区同 child 重激活（run 维度）', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
  })

  it('R8-R.1（RED）：新 run 块（新 block id，createdAt > endedAt）⇒ 委派区 running，旧 fact 历史保留', async () => {
    const child = 'r8r-deleg-new-run'
    const endedAt = '2026-10-25T10:00:00.000Z'
    seedDelegatedTerminated(child, endedAt)
    const newRunBlock: SubagentMessageBlock = {
      ...makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T10:05:00.000Z'),
      id: 'blk-r8r-deleg-new-run'
    }
    const entries = [delegatedEntry(child, newRunBlock)]

    const { result } = renderHook(() => useRunningDelegatedSessions(entries, 'actor-r8r'))
    await waitFor(() => expect(result.current.has(child)).toBe(true))

    expect(subagentStateRegistry.project(child).isRunning, 'registry 经合法原语回 running').toBe(true)
    const raw = latestTerminalFactOf(child)
    expect(raw?.endedAt, '旧终止记录保留（不删除、不改写）').toBe(endedAt)
    expect(raw?.supersededAt, '旧 fact 被新 run 证据作废').toBeTruthy()
    expect(() => expect(result.current.has(child)).toBe(false)).toThrow()
  })

  it('R8-R.2（对照）：同 run 块 createdAt <= fact.endedAt ⇒ 委派区仍不 running', async () => {
    const child = 'r8r-deleg-same-run'
    const endedAt = '2026-10-25T10:00:00.000Z'
    seedDelegatedTerminated(child, endedAt)
    const sameRunBlock = makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T09:00:00.000Z')

    const { result } = renderHook(() => useRunningDelegatedSessions([delegatedEntry(child, sameRunBlock)]))
    await waitFor(() => expect(result.current.has(child)).toBe(false))

    expect(latestTerminalFactOf(child)?.supersededAt ?? null).toBeNull()
    expect(() => expect(result.current.has(child)).toBe(true)).toThrow()
  })

  it('R8-R.3（fail-closed）：run 起点不可得（DB-only 行）⇒ 仍压制', async () => {
    const child = 'r8r-deleg-unknown-start'
    seedDelegatedTerminated(child, '2026-10-25T10:00:00.000Z')

    const { result } = renderHook(() => useRunningDelegatedSessions([delegatedEntry(child)]))
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    expect(() => expect(result.current.has(child)).toBe(true)).toThrow()
  })

  it('R8-R.6（BLOCKER-1 回归）：同 run 毫秒错位（run 起点 <= endedAt）⇒ 不 supersede、仍压制', async () => {
    const child = 'r8r-jitter-child'
    const endedAt = '2026-10-25T10:00:01.000Z'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt,
      runStartedAt: '2026-10-25T10:00:00.000Z'
    })
    subagentStateRegistry.settleFromEvidence(child, 'cancelled', undefined, undefined, {
      allowTerminalNoop: true
    })
    // live start 的 renderer 时钟比首块 createdAt 早 3ms：max(block, known) 仍是同 run 证据，
    // 不得被当成新 run 而 supersede 旧 fact。
    const block = makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T10:00:00.003Z')

    const { result } = renderHook(() => useRunningChildSessions([block]))
    await waitFor(() => expect(result.current.has(child)).toBe(false))

    expect(latestTerminalFactOf(child)?.supersededAt ?? null, '同 run 毫秒错位不得 supersede').toBeNull()
    expect(() => expect(result.current.has(child)).toBe(true)).toThrow()
  })

  it('R8-R.7（BLOCKER-1 / 委派区直测）：同 run 毫秒错位不 supersede、行不 running', async () => {
    const child = 'r8r-deleg-jitter'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:01.000Z',
      runStartedAt: '2026-10-25T10:00:00.000Z'
    })
    subagentStateRegistry.settleFromEvidence(child, 'cancelled', undefined, undefined, {
      allowTerminalNoop: true
    })
    const block = makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T10:00:00.003Z')

    const { result } = renderHook(() => useRunningDelegatedSessions([delegatedEntry(child, block)]))
    await waitFor(() => expect(result.current.has(child)).toBe(false))

    expect(latestTerminalFactOf(child)?.supersededAt ?? null, '同 run 毫秒错位不得 supersede').toBeNull()
    expect(() => expect(result.current.has(child)).toBe(true)).toThrow()
  })

  it('R8-R.4（防反向）：restored replay 块 createdAt 晚于 endedAt ⇒ 不得复活（主会话/委派区）', async () => {
    const child = 'r8r-replay-child'
    seedDelegatedTerminated(child, '2026-10-25T10:00:00.000Z')
    const replayBlock: SubagentMessageBlock = {
      ...makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T11:00:00.000Z'),
      metadata: { eurekaRestored: true },
      decision: '权威状态戳：历史重放仍在运行，已恢复运行态'
    }

    const main = renderHook(() => useRunningChildSessions([replayBlock]))
    const delegated = renderHook(() => useRunningDelegatedSessions([delegatedEntry(child, replayBlock)]))

    await waitFor(() => expect(main.result.current.has(child)).toBe(false))
    await waitFor(() => expect(delegated.result.current.has(child)).toBe(false))
    expect(latestTerminalFactOf(child)?.supersededAt ?? null, 'replay createdAt 不作新 run 证据').toBeNull()
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
    expect(() => expect(main.result.current.has(child)).toBe(true)).toThrow()
    expect(() => expect(delegated.result.current.has(child)).toBe(true)).toThrow()
  })

  it('R15.5g C（红先证）：无关 subagent 通知不得触发委派区重渲染（订阅选择器化）', async () => {
    subagentStateRegistry.clear()
    const child = 'r155g-c-own'
    const unrelated = 'r155g-c-unrelated'
    let renders = 0
    const { result } = renderHook(() => {
      renders += 1
      return useRunningDelegatedSessions([delegatedEntry(child)], 'actor-r155g')
    })
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    const before = renders
    act(() => {
      // 两个可观测投影变化（isRunning 起 + 终态），但与本 hook 的 entries 无关。
      subagentStateRegistry.driveTo(unrelated, 'succeeded')
    })
    await act(async () => {
      await Promise.resolve()
    })
    expect(renders, '无关会话通知不得触发委派区重渲染').toBe(before)
  })
})

// ============ R17 C2：root 终态订阅收窄（terminal facts） ============
// 依据：.trae/specs/r17-dtotal-under-300/spec.md §1 R17-3 + topology.md W1 交付物②。
// 红先证：修前 useSubagentRunning.ts:131 的 subscribeTerminalFacts 无过滤——任何节点终态
// 事实都会 bump root hook；修后 C2 ON 只在本 hook 关注 childIds 的事实变化时 bump。
describe('R17 C2 · root 终态订阅收窄（terminal facts）', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
  })

  it('C2 ON：无关节点终态事实不 bump；本节点事实必须 bump（器械自检）', async () => {
    const own = 'r17-c2-own'
    let renders = 0
    const { result } = renderHook(() => {
      renders += 1
      return useRunningChildSessions([makeBlock(own)], true)
    })
    await waitFor(() => expect(result.current.has(own)).toBe(true))
    await act(async () => {
      await Promise.resolve()
    })
    const baseline = renders

    act(() => {
      rememberTerminalFact('r17-c2-unrelated', {
        state: 'cancelled',
        endedAt: '2026-11-19T10:00:00.000Z'
      })
    })
    await act(async () => {
      await Promise.resolve()
    })
    expect(renders, '无关节点终态事实不得触发 root 重渲染').toBe(baseline)
    // 反事实（红先证）：修前该断言必抛（全局订阅会 bump）。
    expect(() => expect(renders).toBeGreaterThan(baseline)).toThrow()

    // 器械自检：同一订阅通道对本节点事实变化必须真实触发（证明观测动作发生，不是恒假）。
    act(() => {
      rememberTerminalFact(own, {
        state: 'cancelled',
        endedAt: '2026-11-19T10:00:01.000Z'
      })
    })
    await act(async () => {
      await Promise.resolve()
    })
    await waitFor(() => expect(result.current.has(own)).toBe(false))
    expect(renders, '本节点终态事实必须 bump（器械自检）').toBeGreaterThan(baseline)
  })

  it('C2 OFF：保持全局行为逐字等价（无关事实仍 bump）', async () => {
    const own = 'r17-c2-off-own'
    let renders = 0
    const { result } = renderHook(() => {
      renders += 1
      return useRunningChildSessions([makeBlock(own)], false)
    })
    await waitFor(() => expect(result.current.has(own)).toBe(true))
    const baseline = renders

    act(() => {
      rememberTerminalFact('r17-c2-off-unrelated', {
        state: 'cancelled',
        endedAt: '2026-11-19T10:00:00.000Z'
      })
    })
    await act(async () => {
      await Promise.resolve()
    })
    expect(renders, 'C2 OFF 必须保持 R16.6 前全局行为（任何事实变化都 bump）').toBeGreaterThan(baseline)
  })
})

// ============ W2（2026-12-15）：写面回灌治理（权威 blocked 不被 stale 块回灌为 running） ============
describe('W2 写面回灌治理：权威 blocked / 终态不被块投影冲回 running', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
  })

  it('RED：awaiting_human→blocked 后重渲染（块内容未变）registry 不得翻回 running', async () => {
    const block = makeBlock('blocked-child', MessageBlockStatus.WRITING, new Date().toISOString())
    const { result, rerender } = renderHook(({ blocks }) => useRunningChildSessions(blocks), {
      initialProps: { blocks: [block] }
    })
    await waitFor(() => expect(result.current.has('blocked-child')).toBe(true))

    act(() => {
      subagentStateRegistry.ingestMadokaStatus('blocked-child', 'awaiting_human')
    })
    await waitFor(() => expect(subagentStateRegistry.project('blocked-child').state).toBe('blocked'))

    // 重渲染（新数组引用、块内容未变）：修前无依赖数组的写面 effect 每渲染以 WRITING 回灌
    // （blocked→running 合法边）⇒ registry 翻回 running。修后不得翻回。
    rerender({ blocks: [{ ...block }] })
    await act(async () => {
      await Promise.resolve()
    })
    expect(subagentStateRegistry.project('blocked-child').state, '权威 blocked 不得被 stale 块冲回 running').toBe(
      'blocked'
    )
    expect(result.current.has('blocked-child')).toBe(false)

    // 反事实红锚：若仍被冲回 running，上一断言已抛。
    expect(() => expect(subagentStateRegistry.project('blocked-child').state).toBe('running')).toThrow()
  })

  it('块真正变更为终态时仍能同步（不被回灌治理阻断）', async () => {
    const block = makeBlock('blocked-terminal-child', MessageBlockStatus.WRITING, new Date().toISOString())
    const { result, rerender } = renderHook(({ blocks }) => useRunningChildSessions(blocks), {
      initialProps: { blocks: [block] }
    })
    await waitFor(() => expect(result.current.has('blocked-terminal-child')).toBe(true))
    act(() => {
      subagentStateRegistry.ingestMadokaStatus('blocked-terminal-child', 'awaiting_human')
    })
    await waitFor(() =>
      expect(subagentStateRegistry.project('blocked-terminal-child').state).toBe('blocked')
    )

    const done: SubagentMessageBlock = {
      ...block,
      status: MessageBlockStatus.DONE,
      updatedAt: new Date(Date.now() + 1000).toISOString()
    }
    rerender({ blocks: [done] })
    await waitFor(() =>
      expect(subagentStateRegistry.project('blocked-terminal-child').state).toBe('succeeded')
    )
  })
})

// ============ GAP-3 / R-6：读面 runId 第三参数口径（与 terminalFactOf 一致） ============
describe('GAP-3/R-6 读面 runId 门：currentRunId 与 fact.runId 不同 ⇒ 不压制新 run', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
  })

  it('useRunningChildSessions 与 useRunningDelegatedSessions 均按 runId 门判活', async () => {
    const child = 'gap3-readface-runid'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runId: 'run-old'
    })
    // 非 new-run 仅登记 currentRunId（不 supersede fact）；fact 仍存在但 runId 不同。
    noteRunIdEvidence(child, 'run-new')
    expect(latestTerminalFactOf(child)?.supersededAt ?? null).toBeNull()
    const block = makeBlock(child, MessageBlockStatus.WRITING, '2026-10-25T09:00:00.000Z')

    const main = renderHook(() => useRunningChildSessions([block]))
    await waitFor(() => expect(main.result.current.has(child)).toBe(true))

    const delegated = renderHook(() => useRunningDelegatedSessions([delegatedEntry(child, block)]))
    await waitFor(() => expect(delegated.result.current.has(child)).toBe(true))

    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })
})

// ============ R17 C2：默认参数收窄（省略第二参 = 自动 C2 ON） ============
// 依据：lead 残差裁决（2026-11-19）——`AgentSessionInputbar.tsx:400` 省略第二参仍走全局订阅。
// 判据：省略第二参 + C2 ON ⇒ per-node 收窄；省略第二参 + OFF override ⇒ 旧全局行为。
// 红先证：修前默认值 `false` ⇒ 省略第二参即 OFF，无关事实会 bump，第一条用例必红。
describe('R17 C2 · 默认参数收窄（省略第二参）', () => {
  const g = globalThis as unknown as Record<string, unknown>
  const env = (globalThis as unknown as { process?: { env?: Record<string, string | undefined> } }).process?.env
  const saved = { c2: g.__eureka_c2, legacy: g.__eureka_r16_6_c2, env: env?.EUREKA_C2 }

  const reset = (): void => {
    delete g.__eureka_c2
    delete g.__eureka_r16_6_c2
    if (env) delete env.EUREKA_C2
  }

  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
    reset()
  })
  afterEach(() => {
    reset()
    if (saved.c2 !== undefined) g.__eureka_c2 = saved.c2
    if (saved.legacy !== undefined) g.__eureka_r16_6_c2 = saved.legacy
    if (env && saved.env !== undefined) env.EUREKA_C2 = saved.env
  })

  it('省略第二参 + C2 ON：无关节点终态事实不 bump；本节点事实必须 bump（器械自检）', async () => {
    const own = 'r17-default-on-own'
    let renders = 0
    const { result } = renderHook(() => {
      renders += 1
      return useRunningChildSessions([makeBlock(own)])
    })
    await waitFor(() => expect(result.current.has(own)).toBe(true))
    await act(async () => {
      await Promise.resolve()
    })
    const baseline = renders

    act(() => {
      rememberTerminalFact('r17-default-on-unrelated', {
        state: 'cancelled',
        endedAt: '2026-11-19T11:00:00.000Z'
      })
    })
    await act(async () => {
      await Promise.resolve()
    })
    expect(renders, '省略第二参 + C2 ON 必须走 per-node 收窄').toBe(baseline)
    // 反事实（红先证）：修前默认值 false ⇒ 全局订阅 bump，本断言必抛。
    expect(() => expect(renders).toBeGreaterThan(baseline)).toThrow()

    // 器械自检：本节点事实变化必须真实触发（证明订阅动作发生，不是恒假判据）。
    act(() => {
      rememberTerminalFact(own, {
        state: 'cancelled',
        endedAt: '2026-11-19T11:00:01.000Z'
      })
    })
    await act(async () => {
      await Promise.resolve()
    })
    await waitFor(() => expect(result.current.has(own)).toBe(false))
    expect(renders, '本节点事实必须 bump（器械自检）').toBeGreaterThan(baseline)
  })

  it('省略第二参 + OFF override：无关节点终态事实仍 bump（旧全局行为）', async () => {
    g.__eureka_c2 = 'off'
    const own = 'r17-default-off-own'
    let renders = 0
    const { result } = renderHook(() => {
      renders += 1
      return useRunningChildSessions([makeBlock(own)])
    })
    await waitFor(() => expect(result.current.has(own)).toBe(true))
    const baseline = renders

    act(() => {
      rememberTerminalFact('r17-default-off-unrelated', {
        state: 'cancelled',
        endedAt: '2026-11-19T11:00:00.000Z'
      })
    })
    await act(async () => {
      await Promise.resolve()
    })
    expect(renders, 'OFF override 必须回旧全局行为（任何事实变化都 bump）').toBeGreaterThan(baseline)
    expect(() => expect(renders).toBe(baseline)).toThrow()
  })
})

// ============ C1（2026-12-17）：interrupted(resumable) 非运行（G-B4 不进入运行集合） ============
describe('C1 G-B4：canonical interrupted 不进入运行集合', () => {
  beforeEach(() => {
    clearTerminalFacts()
    subagentStateRegistry.clear()
  })
  afterEach(() => {
    delete (window as unknown as { api?: unknown }).api
    vi.restoreAllMocks()
  })

  it('restored replay 第三态块 + 权威 blocked（已中断·可续）⇒ 主会话运行集合不含该 child，registry 保持 blocked', async () => {
    const child = 'c1-gb4-blocked-preserve'
    subagentStateRegistry.ingestMadokaStatus(child, 'running')
    subagentStateRegistry.ingestMadokaStatus(child, 'interrupted', undefined, true)
    expect(subagentStateRegistry.project(child).state).toBe('blocked')

    const replayUnknown: SubagentMessageBlock = {
      ...makeBlock(child, MessageBlockStatus.UNKNOWN, '2026-12-17T10:00:00.000Z'),
      metadata: { eurekaRestored: true },
      decision: '权威状态戳：已中断·可续（非运行）'
    }
    const { result } = renderHook(() => useRunningChildSessions([replayUnknown]))
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    await act(async () => {
      await Promise.resolve()
    })
    expect(subagentStateRegistry.project(child).state, '权威 blocked 不被 replay UNKNOWN 冲成 unknown').toBe('blocked')
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
  })

  it('委派区反查返回 interrupted(resumable=true) ⇒ 不进入运行集合、registry=blocked（非运行）', async () => {
    const child = 'c1-gb4-authority-true'
    const bridge = vi.fn().mockResolvedValue({
      ok: true,
      status: 'interrupted',
      terminal_resumable: true,
      decision: '核态对账：interrupted(resumable=true)'
    })
    ;(window as unknown as { api?: unknown }).api = {
      agentSessionStream: { getGovernanceChildStatus: bridge }
    }
    const replayUnknown: SubagentMessageBlock = {
      ...makeBlock(child, MessageBlockStatus.UNKNOWN, '2026-12-17T10:00:00.000Z'),
      metadata: { eurekaRestored: true },
      decision: '权威状态戳：已中断·可续（非运行）'
    }
    const { result } = renderHook(() =>
      useRunningDelegatedSessions([delegatedEntry(child, replayUnknown)], 'actor-gb4')
    )
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    await waitFor(() => expect(subagentStateRegistry.project(child).state).toBe('blocked'))
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
  })
})
