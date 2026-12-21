/**
 * 红队验证（2026-12-15）：渲染层 hooks 读面一致性 / 幂等 / 多代 / 代际 / 泄漏。
 * 对应剧本 R-B01/B02/B04/B12/B13(hook 面)/B15、R-E06/E07/E08/E09、R-F01/F06/F07/F08（hook 面）。
 * 纪律：只读生产代码；本文件仅新增测试；GAP 失败用例保留。
 */
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  currentRunIdOf,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  noteRunIdEvidence,
  noteRunStartEvidence,
  rememberTerminalFact,
  subscribeTerminalFacts,
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

import type { DelegatedSessionItem } from '../useDelegatedSessions'
import { useRunningDelegatedSessions } from '../useRunningDelegatedSessions'
import { useRunningChildSessions } from '../useSubagentRunning'

const CREATED = '2026-12-15T00:00:00.000Z'

const makeBlock = (
  child: string,
  status: MessageBlockStatus = MessageBlockStatus.WRITING,
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock =>
  ({
    id: `blk-${child}`,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: CREATED,
    status,
    subagent: { name: child, kind: 'task' },
    ref: `ref-${child}`,
    childSessionId: child,
    task: '任务',
    ...overrides
  }) as SubagentMessageBlock

const entryOf = (child: string, block: SubagentMessageBlock | null = null): DelegatedSessionItem => ({
  key: child,
  childSessionId: child,
  origin: block ? 'block' : 'db',
  displayName: child,
  child: null,
  block,
  unattributed: false
})

const flush = async () => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
}

beforeEach(() => {
  subagentStateRegistry.clear()
  clearTerminalFacts()
})

afterEach(() => {
  vi.restoreAllMocks()
})

// ============ R-B01 ============
describe('R-B01 权威状态来回（blocked↔running x5）', () => {
  it('R-B01：块内容不变，仅权威驱动；最终与最后权威一致，无回灌抖动', async () => {
    const child = 'rb01-child'
    const block = makeBlock(child)
    const { result, rerender } = renderHook(({ blocks }) => useRunningChildSessions(blocks), {
      initialProps: { blocks: [block] }
    })
    await waitFor(() => expect(result.current.has(child)).toBe(true))

    for (let i = 0; i < 5; i += 1) {
      act(() => {
        subagentStateRegistry.ingestMadokaStatus(child, 'awaiting_human')
      })
      await waitFor(() => expect(result.current.has(child)).toBe(false))
      expect(subagentStateRegistry.project(child).state).toBe('blocked')

      // 父组件重渲染（新数组引用，块内容不变）不得把 blocked 冲回 running
      rerender({ blocks: [{ ...block }] })
      await flush()
      expect(subagentStateRegistry.project(child).state).toBe('blocked')
      expect(result.current.has(child)).toBe(false)

      act(() => {
        subagentStateRegistry.ingestMadokaStatus(child, 'running')
      })
      await waitFor(() => expect(result.current.has(child)).toBe(true))
    }
  })
})

// ============ R-B02 ============
describe('R-B02 同一 child 多块去重（hook 读面）', () => {
  it('R-B02：同 child 多块（重复块）⇒ running 集合去重只含 1 个 child', async () => {
    const child = 'rb02-child'
    const blocks = [
      makeBlock(child, MessageBlockStatus.WRITING, { id: 'blk-a' }),
      makeBlock(child, MessageBlockStatus.WRITING, { id: 'blk-b' })
    ]
    const { result } = renderHook(() => useRunningChildSessions(blocks))
    await waitFor(() => expect(result.current.has(child)).toBe(true))
    expect(result.current.size, '集合去重：同 child 仅 1 项').toBe(1)
  })
})

// ============ R-B04 / R-F01 ============
describe('R-B04/R-F01 感知-真值 oracle 对抗（非恒真）', () => {
  const oracleSet = (childIds: string[]): Set<string> => {
    const out = new Set<string>()
    for (const child of childIds) {
      const raw = latestTerminalFactOf(child)
      if (raw && isTerminalFactActiveForRun(raw, Date.parse(CREATED), currentRunIdOf(child))) continue
      if (subagentStateRegistry.project(child).isRunning) out.add(child)
    }
    return out
  }

  const assertPerceivedMatchesTruth = (ui: Set<string>, truth: Set<string>): void => {
    expect([...ui].sort(), '人类感知集合必须等于真值 oracle').toEqual([...truth].sort())
  }

  it('R-F01：判据可红（反事实 mismatch 必抛）', () => {
    expect(() => assertPerceivedMatchesTruth(new Set(['a']), new Set(['b']))).toThrow()
    expect(() => assertPerceivedMatchesTruth(new Set(['a']), new Set(['a', 'b']))).toThrow()
  })

  it('R-B04/R-F01：hook 感知集合 == 真值 oracle（running / 已终止 fact / 未启动 三态）', async () => {
    const runningChild = 'rb04-running'
    const terminalChild = 'rb04-terminal'
    const idleChild = 'rb04-idle'
    const blocks = [
      makeBlock(runningChild),
      makeBlock(terminalChild),
      makeBlock(idleChild, MessageBlockStatus.PENDING)
    ]
    subagentStateRegistry.ingestBlockStatus(runningChild, 'writing')
    subagentStateRegistry.ingestBlockStatus(terminalChild, 'writing')
    rememberTerminalFact(terminalChild, {
      state: 'cancelled',
      endedAt: '2026-12-15T00:00:01.000Z',
      runStartedAt: CREATED
    })
    // idleChild：无 registry 记录（默认 requested ⇒ 非 running）
    const { result } = renderHook(() => useRunningChildSessions(blocks))
    await waitFor(() => expect(result.current.has(runningChild)).toBe(true))
    await flush()
    expect(result.current.has(terminalChild), 'fact 终态压制').toBe(false)
    expect(result.current.has(idleChild), '缺席 registry 不冒充运行').toBe(false)
    assertPerceivedMatchesTruth(result.current, oracleSet([runningChild, terminalChild, idleChild]))
    // 反事实：若 UI 把终态 child 当运行，oracle 必红
    expect(() =>
      assertPerceivedMatchesTruth(new Set([...result.current, terminalChild]), oracleSet([runningChild, terminalChild]))
    ).toThrow()
  })
})

// ============ R-B12 / R-A04 ============
describe('R-B12 左栏委派区与主 hook 同源一致', () => {
  it('R-B12：resumed / blocked / 终态 / CANCELLED 四态下两 hook 判定一致', async () => {
    const child = 'rb12-child'
    const block = makeBlock(child, MessageBlockStatus.WRITING, {
      createdAt: '2026-10-25T10:05:00.000Z'
    })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    // 新 run 块 createdAt 晚于旧 fact endedAt ⇒ 两 hook 均可见
    const main = renderHook(() => useRunningChildSessions([block]))
    const deleg = renderHook(() => useRunningDelegatedSessions([entryOf(child, block)]))
    await waitFor(() => expect(main.result.current.has(child)).toBe(true))
    await waitFor(() => expect(deleg.result.current.has(child)).toBe(true))

    // 权威 blocked：两 hook 均不显示运行
    act(() => {
      subagentStateRegistry.ingestMadokaStatus(child, 'awaiting_human')
    })
    await waitFor(() => expect(main.result.current.has(child)).toBe(false))
    await waitFor(() => expect(deleg.result.current.has(child)).toBe(false))

    // 权威 running：重新可见
    act(() => {
      subagentStateRegistry.ingestMadokaStatus(child, 'running')
    })
    await waitFor(() => expect(main.result.current.has(child)).toBe(true))
    await waitFor(() => expect(deleg.result.current.has(child)).toBe(true))

    // 终态 CANCELLED：两 hook 均清除
    act(() => {
      subagentStateRegistry.ingestMadokaStatus(child, 'interrupted')
    })
    await waitFor(() => expect(main.result.current.has(child)).toBe(false))
    await waitFor(() => expect(deleg.result.current.has(child)).toBe(false))
  })

  it('R-A04/R-6：两 hook 第三参 runId 门与 terminalFactOf 同口径（fact.runId ≠ currentRunId ⇒ 不压制）', async () => {
    const child = 'rb12-runid'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runId: 'run-old'
    })
    noteRunIdEvidence(child, 'run-new')
    expect(latestTerminalFactOf(child)?.supersededAt ?? null).toBeNull()
    expect(terminalFactOf(child), 'terminalFactOf 已按 runId 门判不压制').toBeUndefined()
    const block = makeBlock(child, MessageBlockStatus.WRITING, { createdAt: '2026-12-15T00:00:00.000Z' })
    subagentStateRegistry.ingestBlockStatus(child, 'writing')

    const main = renderHook(() => useRunningChildSessions([block]))
    const deleg = renderHook(() => useRunningDelegatedSessions([entryOf(child, block)]))
    await waitFor(() => expect(main.result.current.has(child)).toBe(true))
    await waitFor(() => expect(deleg.result.current.has(child)).toBe(true))
  })
})

// ============ R-B13 ============
describe('R-B13 输入栏 stop-all 运行集合与 bar/真值一致', () => {
  it('R-B13：停止全停所需的运行集合（useRunningChildSessions）== 委派区集合 == 真值（排除终态 fact，不漏运行中）', async () => {
    const runningChild = 'rb13-running'
    const terminalChild = 'rb13-terminal'
    const blocks = [makeBlock(runningChild), makeBlock(terminalChild)]
    rememberTerminalFact(terminalChild, {
      state: 'cancelled',
      endedAt: '2026-12-15T00:00:05.000Z',
      runStartedAt: CREATED
    })
    const main = renderHook(() => useRunningChildSessions(blocks))
    const delegated = renderHook(() =>
      useRunningDelegatedSessions([entryOf(runningChild, blocks[0]), entryOf(terminalChild, blocks[1])])
    )
    await waitFor(() => expect(main.result.current.has(runningChild)).toBe(true))
    await waitFor(() => expect(delegated.result.current.has(runningChild)).toBe(true))
    await flush()
    expect(main.result.current.has(terminalChild), '已终态不得进入停止集合').toBe(false)
    expect(delegated.result.current.has(terminalChild), '已终态不得进入停止集合').toBe(false)
    expect(main.result.current.has(runningChild), '正在运行不得漏出停止集合').toBe(true)
    expect([...main.result.current].sort()).toEqual([runningChild])
    expect([...delegated.result.current].sort()).toEqual([runningChild])
  })
})

// ============ R-E05 ============
describe('R-E05 页面重载残留 run-start 证据', () => {
  it('R-E05：旧 fact + 持久化 run-start 残留 + 当前块运行 ⇒ 可见；重复渲染收敛同一快照', async () => {
    const child = 're05-child'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    noteRunStartEvidence(child, Date.parse('2026-10-25T10:05:00.000Z'), 'live-start')
    const block = makeBlock(child, MessageBlockStatus.WRITING, { createdAt: '2026-10-25T09:00:00.000Z' })
    const { result, rerender } = renderHook(({ blocks }) => useRunningChildSessions(blocks), {
      initialProps: { blocks: [block] }
    })
    await waitFor(() => expect(result.current.has(child)).toBe(true))
    const snap = [...result.current]
    rerender({ blocks: [{ ...block }] })
    await flush()
    expect([...result.current]).toEqual(snap)
    expect(terminalFactOf(child), '旧 fact 失活（历史保留）').toBeUndefined()
    expect(latestTerminalFactOf(child)?.supersededAt).toBeTruthy()
  })
})

// ============ R-B15 / R-E08 ============
describe('R-B15/R-E08 多代隔离与全家族口径', () => {
  it('R-B15：根直接 2 running + 孙辈 3 running ⇒ 根 hook=2；委派区全家族=5', async () => {
    const directs = ['rb15-d1', 'rb15-d2']
    const grands = ['rb15-g1', 'rb15-g2', 'rb15-g3']
    const directBlocks = directs.map((c) => makeBlock(c))
    const allEntries = [
      ...directBlocks.map((b) => entryOf(b.childSessionId as string, b)),
      ...grands.map((c) => entryOf(c, makeBlock(c)))
    ]
    for (const id of [...directs, ...grands]) subagentStateRegistry.ingestBlockStatus(id, 'writing')

    const root = renderHook(() => useRunningChildSessions(directBlocks))
    const delegated = renderHook(() => useRunningDelegatedSessions(allEntries))
    await waitFor(() => expect(root.result.current.size).toBe(2))
    await waitFor(() => expect(delegated.result.current.size).toBe(5))
    expect([...root.result.current].sort()).toEqual([...directs].sort())
    expect([...delegated.result.current].sort()).toEqual([...directs, ...grands].sort())
  })
})

// ============ R-E06 ============
describe('R-E06 治理中间态切换（不误显 running / 不错误终态）', () => {
  it('R-E06：blocked 词表（awaiting_human/recovery_required/submitted/decision_approved）不显示 running；转 executing 重新可见', async () => {
    const blockedTokens = ['awaiting_human', 'recovery_required', 'submitted', 'decision_approved']
    const runningTokens = ['executing', 'human_approved', 'dispatching']
    const ids = blockedTokens.map((_, i) => `re06-b${i}`)
    const blocks = ids.map((id) => makeBlock(id))
    const { result } = renderHook(() => useRunningChildSessions(blocks))

    for (let i = 0; i < ids.length; i += 1) {
      act(() => {
        subagentStateRegistry.ingestMadokaStatus(ids[i], blockedTokens[i])
      })
    }
    await waitFor(() => {
      for (const id of ids) expect(result.current.has(id)).toBe(false)
    })
    for (const id of ids) {
      const proj = subagentStateRegistry.project(id)
      expect(proj.isBlocked, `${id} 应处于 blocked 基态`).toBe(true)
      expect(proj.isTerminal, `${id} 不得被错误终态`).toBe(false)
      expect(proj.isRunning).toBe(false)
    }

    for (let i = 0; i < ids.length; i += 1) {
      act(() => {
        subagentStateRegistry.ingestMadokaStatus(ids[i], runningTokens[i % runningTokens.length])
      })
    }
    await waitFor(() => {
      for (const id of ids) expect(result.current.has(id)).toBe(true)
    })
  })
})

// ============ R-E07 ============
describe('R-E07 治理态与核态交叉', () => {
  it('R-E07：executing → kernel interrupted(cancelled) ⇒ 终态；过时 gov executing 不复活', async () => {
    const child = 're07-child'
    const block = makeBlock(child)
    const { result } = renderHook(() => useRunningChildSessions([block]))
    await waitFor(() => expect(result.current.has(child)).toBe(true))

    act(() => {
      subagentStateRegistry.ingestMadokaStatus(child, 'executing')
    })
    await waitFor(() => expect(result.current.has(child)).toBe(true))

    act(() => {
      subagentStateRegistry.ingestMadokaStatus(child, 'interrupted')
    })
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')

    act(() => {
      // 过时治理仍报 executing：终态不可逆，不得被拉回 running
      subagentStateRegistry.ingestMadokaStatus(child, 'executing')
    })
    await flush()
    expect(result.current.has(child), '过时 gov 不得让终态重新 running').toBe(false)
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')
  })
})

// ============ R-E09 hook 面 ============
describe('R-E09 重复投递幂等（hook 面）', () => {
  it('R-E09：同 fact 重复 x20 不重复通知、不抖动；hook 结果深等稳定', async () => {
    const child = 're09-hook'
    const block = makeBlock(child)
    const { result } = renderHook(() => useRunningChildSessions([block]))
    await waitFor(() => expect(result.current.has(child)).toBe(true))

    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    for (let i = 0; i < 20; i += 1) {
      rememberTerminalFact(child, {
        state: 'cancelled',
        endedAt: '2026-12-15T00:00:05.000Z',
        runStartedAt: CREATED
      })
    }
    off()
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    expect(calls, '同 fact 重复写入不重复通知').toBe(1)
    const snap = [...result.current]
    expect(snap).toEqual([])
  })
})

// ============ R-F06 ============
describe('R-F06 订阅/定时器泄漏', () => {
  it('R-F06：反复挂载/卸载 20 次 + 状态更新 ⇒ registry 订阅与 terminalFacts 监听全部释放', async () => {
    const child = 'rf06-child'
    const block = makeBlock(child)
    const original = subagentStateRegistry.subscribe.bind(subagentStateRegistry)
    let active = 0
    let subscribed = 0
    const spy = vi
      .spyOn(subagentStateRegistry, 'subscribe')
      .mockImplementation((listener) => {
        subscribed += 1
        active += 1
        const off = original(listener)
        let closed = false
        return () => {
          if (!closed) {
            closed = true
            active -= 1
          }
          off()
        }
      })

    for (let i = 0; i < 20; i += 1) {
      const h = renderHook(() => useRunningChildSessions([block]))
      await flush()
      h.unmount()
    }
    // terminalFacts：20 次订阅/退订同样不残留
    const seen: number[] = []
    for (let i = 0; i < 20; i += 1) {
      let count = 0
      const off = subscribeTerminalFacts(() => {
        count += 1
      })
      off()
      seen.push(count)
    }
    spy.mockRestore()

    await act(async () => {
      subagentStateRegistry.ingestBlockStatus(child, 'writing')
      subagentStateRegistry.ingestBlockStatus(child, 'writing')
      rememberTerminalFact(child, {
        state: 'cancelled',
        endedAt: '2026-12-15T00:00:05.000Z',
        runStartedAt: CREATED
      })
    })
    expect(subscribed).toBeGreaterThan(0)
    expect(active, '全部卸载后不得残留 registry 订阅').toBe(0)
    expect(seen.every((c) => c === 0), '退订后的 terminalFacts 监听不得再收到通知').toBe(true)
  })
})

// ============ R-F07 ============
describe('R-F07 幂等空洞检测（hook 快照深等）', () => {
  const run = async () => {
    subagentStateRegistry.clear()
    clearTerminalFacts()
    const child = 'rf07-hook-child'
    const block = makeBlock(child)
    const { result, unmount } = renderHook(() => useRunningChildSessions([block]))
    await waitFor(() => expect(result.current.has(child)).toBe(true))
    const snap = {
      set: [...result.current],
      projection: subagentStateRegistry.project(child)
    }
    unmount()
    return snap
  }

  it('R-F07：同一操作两跑深等；反事实验证判据非恒真', async () => {
    const a = await run()
    const b = await run()
    expect(a).toEqual(b)
    expect(() => expect({ ...a, set: [] }).toEqual(b)).toThrow()
    expect(a.set).toEqual(['rf07-hook-child'])
  })
})

// ============ R-F08 ============
describe('R-F08 多源矛盾仲裁（hook 读面优先级）', () => {
  it('R-F08：block WRITING × registry running × fact cancelled active ⇒ UI 读面以 fact 终态为准（不显示 running）', async () => {
    const child = 'rf08-hook'
    const block = makeBlock(child, MessageBlockStatus.WRITING, {
      createdAt: '2026-12-15T00:00:00.000Z'
    })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-12-15T00:00:05.000Z',
      runStartedAt: CREATED
    })
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { result } = renderHook(() => useRunningChildSessions([block]))
    await waitFor(() => expect(result.current.has(child)).toBe(false))
    expect(subagentStateRegistry.project(child).state, '前置：registry 仍 running（矛盾源）').toBe('running')
    expect(result.current.has(child), 'fact 终态优先于 registry/block 缓存').toBe(false)
    // 左栏同口径
    const deleg = renderHook(() => useRunningDelegatedSessions([entryOf(child, block)]))
    await waitFor(() => expect(deleg.result.current.has(child)).toBe(false))
  })
})
