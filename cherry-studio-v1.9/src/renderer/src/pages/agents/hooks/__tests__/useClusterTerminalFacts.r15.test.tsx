/**
 * R15.5d I1 · F2（终态扇出合并为单批）—— useClusterTerminalFacts 旧 per-hook 路径行为钉定。
 *
 * 变更档：.trae/documents/20261118_模块12_F2终态扇出合并.md
 * 设计依据：test_reports/r15_5d/analysis/f2_fanout.md §4.3 / §4.6 / §5。
 *
 * 覆盖：
 *   F2-HOOK-STORE   事件后 localStorage[key] 含该 fact（持久化在 React 更新前同步完成）；
 *   F2-HOOK-NORENDER 同值重复事件不触发 setFacts（render 计数不变）；
 *   F2-REDLINE-UNKNOWN `unknown`/非终态事件不得被合并为终态；
 *   F2-FLUSHSYNC-BRANCH flushSync 分支行为不变（flushSync(apply) 仍落地 + 持久化）；
 *   F2-SHARED-BRANCH   shared store 分支行为不变（模块级单监听路径仍收敛）。
 *
 * 环境：renderer project（jsdom 已实证本 hook 可 renderHook；与 useSubagentRunning.r7 同口径）。
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  __resetF02ClusterTerminalFactsStoreForTests,
  storageKeyOf
} from '../../../../services/subagent/clusterTerminalFactsStore'
import { clearTerminalFacts } from '../../../../services/subagent/terminalFacts'
import { useClusterTerminalFacts } from '../useClusterTerminalFacts'

const dispatchTerminal = (detail: Record<string, unknown>): void => {
  act(() => {
    window.dispatchEvent(new CustomEvent('eureka:cluster-terminal', { detail }))
  })
}

const storedOf = (root: string): Record<string, Record<string, unknown>> => {
  try {
    return JSON.parse(window.localStorage.getItem(storageKeyOf(root)) ?? '{}') as Record<
      string,
      Record<string, unknown>
    >
  } catch {
    return {}
  }
}

const ENDED_AT = '2026-11-18T00:00:10.000Z'

beforeEach(() => {
  window.localStorage.clear()
  clearTerminalFacts()
  __resetF02ClusterTerminalFactsStoreForTests()
})

afterEach(() => {
  const g = globalThis as Record<string, unknown>
  delete g.__eureka_facts_store_shared
  delete g.__eureka_terminal_facts_flush_sync
  __resetF02ClusterTerminalFactsStoreForTests()
  clearTerminalFacts()
  window.localStorage.clear()
})

describe('F2 旧 per-hook 路径（默认 OFF 开关 = 生产默认）', () => {
  it('F2-HOOK-STORE 事件后 localStorage[key] 与 hook 返回值均含该 fact', async () => {
    const root = 'root-r15-store'
    const child = 'child-r15-store'
    const { result } = renderHook(() => useClusterTerminalFacts(root))
    await act(async () => {
      await Promise.resolve()
    })

    dispatchTerminal({ id: child, state: 'cancelled', endedAt: ENDED_AT, reasonCode: 'human_withdrawal' })

    expect(storedOf(root)[child], '持久化写已落地（不依赖 setFacts updater）').toMatchObject({
      state: 'cancelled',
      endedAt: ENDED_AT
    })
    expect(result.current[child]).toMatchObject({ state: 'cancelled', endedAt: ENDED_AT })
  })

  it('F2-HOOK-NORENDER 同值重复事件不触发 setFacts（render 计数不变）', async () => {
    const root = 'root-r15-norender'
    const child = 'child-r15-norender'
    let renders = 0
    const { result } = renderHook(() => {
      renders += 1
      return useClusterTerminalFacts(root)
    })
    await act(async () => {
      await Promise.resolve()
    })

    const detail = { id: child, state: 'failed', reasonCode: null, endedAt: ENDED_AT }
    dispatchTerminal(detail)
    const rendersAfterFirst = renders
    expect(result.current[child]).toMatchObject({ state: 'failed', endedAt: ENDED_AT })

    dispatchTerminal({ ...detail })
    expect(renders, '同值重复事件 ⇒ apply 提前 return，不产生无意义 render').toBe(rendersAfterFirst)
    expect(result.current[child]).toMatchObject({ state: 'failed', endedAt: ENDED_AT })
  })

  it('F2-REDLINE-UNKNOWN 非终态（unknown/running）事件不得被合并为终态 fact', async () => {
    const root = 'root-r15-unknown'
    const child = 'child-r15-unknown'
    const { result } = renderHook(() => useClusterTerminalFacts(root))
    await act(async () => {
      await Promise.resolve()
    })

    dispatchTerminal({ id: child, state: 'unknown', endedAt: ENDED_AT })
    dispatchTerminal({ id: child, state: 'running', endedAt: ENDED_AT })

    expect(result.current[child]).toBeUndefined()
    expect(storedOf(root)[child]).toBeUndefined()
  })
})

describe('F2 既有分支行为不变', () => {
  it('F2-FLUSHSYNC-BRANCH flushSync 分支仍同步落地事实与持久化', async () => {
    ;(globalThis as Record<string, unknown>).__eureka_terminal_facts_flush_sync = true
    const root = 'root-r15-flush'
    const child = 'child-r15-flush'
    const { result } = renderHook(() => useClusterTerminalFacts(root))
    await act(async () => {
      await Promise.resolve()
    })

    dispatchTerminal({ id: child, state: 'cancelled', endedAt: ENDED_AT })

    expect(result.current[child]).toMatchObject({ state: 'cancelled', endedAt: ENDED_AT })
    expect(storedOf(root)[child]).toMatchObject({ state: 'cancelled', endedAt: ENDED_AT })
  })

  it('F2-SHARED-BRANCH shared store 分支仍由模块级单监听收敛（hook 自身不装 window 监听）', async () => {
    ;(globalThis as Record<string, unknown>).__eureka_facts_store_shared = true
    const root = 'root-r15-shared'
    const child = 'child-r15-shared'
    const { result } = renderHook(() => useClusterTerminalFacts(root))
    await act(async () => {
      await Promise.resolve()
    })

    dispatchTerminal({ id: child, state: 'failed', endedAt: ENDED_AT })

    expect(result.current[child]).toMatchObject({ state: 'failed', endedAt: ENDED_AT })
    expect(storedOf(root)[child]).toMatchObject({ state: 'failed', endedAt: ENDED_AT })
  })
})
