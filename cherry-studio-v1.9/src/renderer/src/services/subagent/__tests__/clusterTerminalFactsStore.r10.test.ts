/**
 * F02-R10 WP1：集群终态事实共享 store（单监听 / 单订阅 / 稳定快照）回归套件。
 *
 * 背景（R10 前缺陷）：`useClusterTerminalFacts` 在 `ClusterTreeTrigger.tsx` 被实例化两次
 *（入口 `ClusterTreeEntry` / 面板 `ClusterTreePanelHost`）——两个实例各自 useState、
 * 各自 `window.addEventListener('eureka:cluster-terminal')`、各自 `subscribeTerminalFacts`；
 * 同一终态事件重复 `blockCreatedAtOf`（扫描全部 messageBlocks）、重复 setState、
 * 重复 localStorage 写。
 *
 * 本套件钉：
 * ① 单窗口监听（两 hook 实例 ⇒ `addEventListener('eureka:cluster-terminal')` 一次）；
 * ② 单事件单次 store 更新（localStorage 每键一次 + 每桶 listener 一次）；
 * ③ 快照引用稳定（同内容重复 getSnapshot / 重复事件 ⇒ 同一对象引用）；
 * ④ 按 rootSessionId 分桶隔离；
 * ⑤ `__eureka_facts_store_shared=false` ⇒ 逐字回退旧 per-hook 路径（行为仍正确）。
 *
 * 红先证（两跑制）：把 ① 的期望由 1 改成 2 ⇒ 必然 AssertionError（见
 * test_reports/f34/w3i/f02deep10/wp1_facts_store.md）；本文件保持绿。
 */
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useClusterTerminalFacts } from '../../../pages/agents/hooks/useClusterTerminalFacts'
import {
  __f02StoreListenerCountForTests,
  __isF02StoreInstalledForTests,
  __resetF02ClusterTerminalFactsStoreForTests,
  getSnapshot,
  subscribe
} from '../clusterTerminalFactsStore'
import { clearTerminalFacts } from '../terminalFacts'

const TERMINAL_EVENT = 'eureka:cluster-terminal'

interface TerminalDetail {
  id?: string
  state?: string
  endedAt?: string
  reasonCode?: string | null
  note?: string | null
  runId?: string | null
  runStartedAt?: string | null
  scope?: 'node' | 'subtree' | null
}

const dispatchTerminal = (detail: TerminalDetail): void => {
  window.dispatchEvent(new CustomEvent(TERMINAL_EVENT, { detail }))
}

const terminalAddCalls = (spy: ReturnType<typeof vi.spyOn>): unknown[][] =>
  spy.mock.calls.filter((call) => call[0] === TERMINAL_EVENT)

const storageKey = (root: string | null): string => `eureka:cluster-terminal-facts:${root ?? 'none'}`

beforeEach(() => {
  cleanup()
  __resetF02ClusterTerminalFactsStoreForTests()
  clearTerminalFacts()
  window.localStorage.clear()
  // R10 最终裁决：生产默认已回滚为 OFF（见 f02OptimizationSwitches）。本套件专门验证
  // **实验路径**，因此显式置 ON；回退路径由下方 `__eureka_facts_store_shared=false` 用例覆盖。
  ;(globalThis as Record<string, unknown>).__eureka_facts_store_shared = true
  delete (globalThis as Record<string, unknown>).__eureka_terminal_facts_flush_sync
})

afterEach(() => {
  cleanup()
  __resetF02ClusterTerminalFactsStoreForTests()
  clearTerminalFacts()
  window.localStorage.clear()
  delete (globalThis as Record<string, unknown>).__eureka_facts_store_shared
  delete (globalThis as Record<string, unknown>).__eureka_terminal_facts_flush_sync
  vi.restoreAllMocks()
})

describe('R10 共享 facts store：单监听 / 单订阅', () => {
  it('两个 hook 实例共享同一个窗口监听（addEventListener 恰一次）+ 唯一全局订阅', () => {
    const addSpy = vi.spyOn(window, 'addEventListener')

    const entry = renderHook(() => useClusterTerminalFacts('root-shared'))
    const panel = renderHook(() => useClusterTerminalFacts('root-shared'))

    // 红先证锚点：此处若期望 2（旧 per-hook 行为）即 AssertionError。
    expect(terminalAddCalls(addSpy)).toHaveLength(1)
    expect(__isF02StoreInstalledForTests()).toBe(true)
    // 两个 hook 各自订阅（useSyncExternalStore listener），但只有一份窗口监听 + 一份全局订阅。
    expect(__f02StoreListenerCountForTests()).toBe(2)

    entry.unmount()
    panel.unmount()
    // 最后一个订阅者退出 ⇒ 窗口监听卸载（无泄漏）。
    expect(__isF02StoreInstalledForTests()).toBe(false)
    expect(__f02StoreListenerCountForTests()).toBe(0)
    expect(terminalAddCalls(addSpy)).toHaveLength(1)
  })

  it('一次终止事件只做一次 store 更新（localStorage 单写 + 每桶通知一次）', () => {
    const setSpy = vi.spyOn(Storage.prototype, 'setItem')
    const notifications = vi.fn()

    const entry = renderHook(() => useClusterTerminalFacts('root-once'))
    const panel = renderHook(() => useClusterTerminalFacts('root-once'))
    const unsubscribe = subscribe('root-once', notifications)

    act(() => {
      dispatchTerminal({
        id: 'child-once',
        state: 'cancelled',
        endedAt: '2026-11-09T10:00:00.000Z',
        runId: 'run:once'
      })
    })

    const key = storageKey('root-once')
    expect(setSpy.mock.calls.filter((call) => call[0] === key)).toHaveLength(1)
    expect(notifications).toHaveBeenCalledTimes(1)
    expect(entry.result.current['child-once']?.state).toBe('cancelled')
    expect(panel.result.current['child-once']?.state).toBe('cancelled')
    expect(entry.result.current).toBe(panel.result.current)

    unsubscribe()
  })

  it('快照引用稳定：同内容重复 getSnapshot / 重复事件返回同一对象', () => {
    renderHook(() => useClusterTerminalFacts('root-stable'))

    const first = getSnapshot('root-stable')
    expect(getSnapshot('root-stable')).toBe(first)

    act(() => {
      dispatchTerminal({ id: 'child-stable', state: 'failed', endedAt: '2026-11-09T11:00:00.000Z' })
    })
    const afterFirstEvent = getSnapshot('root-stable')
    expect(afterFirstEvent['child-stable']?.state).toBe('failed')
    expect(getSnapshot('root-stable')).toBe(afterFirstEvent)

    // 重复同一终态（单调门返回既有 fact）不得改写桶 ⇒ 快照引用必须保持。
    act(() => {
      dispatchTerminal({ id: 'child-stable', state: 'failed', endedAt: '2026-11-09T11:00:00.000Z' })
    })
    expect(getSnapshot('root-stable')).toBe(afterFirstEvent)
  })

  it('按 rootSessionId 分桶隔离（互不串味，快照对象各自独立）', () => {
    window.localStorage.setItem(
      storageKey('root-A'),
      JSON.stringify({ 'child-a': { state: 'cancelled', endedAt: '2026-11-09T09:00:00.000Z' } })
    )

    const a = renderHook(() => useClusterTerminalFacts('root-A'))
    const b = renderHook(() => useClusterTerminalFacts('root-B'))

    expect(Object.keys(a.result.current)).toEqual(['child-a'])
    expect(a.result.current['child-a']?.state).toBe('cancelled')
    expect(b.result.current).toEqual({})
    expect(getSnapshot('root-A')).not.toBe(getSnapshot('root-B'))
  })

  it('切换 rootSessionId ⇒ 快照对应切换（水合各自 localStorage 桶）', () => {
    window.localStorage.setItem(
      storageKey('root-X'),
      JSON.stringify({ 'child-x': { state: 'cancelled', endedAt: '2026-11-09T12:00:00.000Z' } })
    )
    window.localStorage.setItem(
      storageKey('root-Y'),
      JSON.stringify({ 'child-y': { state: 'failed', endedAt: '2026-11-09T12:30:00.000Z' } })
    )

    const { result, rerender } = renderHook(({ root }: { root: string | null }) => useClusterTerminalFacts(root), {
      initialProps: { root: 'root-X' as string | null }
    })
    expect(Object.keys(result.current)).toEqual(['child-x'])

    rerender({ root: 'root-Y' })
    expect(Object.keys(result.current)).toEqual(['child-y'])
    expect(result.current['child-y']?.state).toBe('failed')
  })
})

describe('R10 共享 facts store：A/B 开关回退', () => {
  it('__eureka_facts_store_shared=false ⇒ 旧 per-hook 路径（每实例一个窗口监听）', () => {
    ;(globalThis as Record<string, unknown>).__eureka_facts_store_shared = false
    const addSpy = vi.spyOn(window, 'addEventListener')
    const setSpy = vi.spyOn(Storage.prototype, 'setItem')

    const entry = renderHook(() => useClusterTerminalFacts('root-legacy'))
    const panel = renderHook(() => useClusterTerminalFacts('root-legacy'))

    // 旧控制臂签名：每个 hook 实例各自 addEventListener。
    expect(terminalAddCalls(addSpy)).toHaveLength(2)
    expect(__isF02StoreInstalledForTests()).toBe(false)
    expect(__f02StoreListenerCountForTests()).toBe(0)

    act(() => {
      dispatchTerminal({ id: 'child-legacy', state: 'cancelled', endedAt: '2026-11-09T13:00:00.000Z' })
    })

    const key = storageKey('root-legacy')
    expect(setSpy.mock.calls.filter((call) => call[0] === key)).toHaveLength(2)
    expect(entry.result.current['child-legacy']?.state).toBe('cancelled')
    expect(panel.result.current['child-legacy']?.state).toBe('cancelled')
  })

  it('flushSync 开关为 true ⇒ 回退旧路径（flushSync 兼容臂）', () => {
    ;(globalThis as Record<string, unknown>).__eureka_terminal_facts_flush_sync = true
    const addSpy = vi.spyOn(window, 'addEventListener')

    renderHook(() => useClusterTerminalFacts('root-fs'))
    renderHook(() => useClusterTerminalFacts('root-fs'))

    expect(terminalAddCalls(addSpy)).toHaveLength(2)
    expect(__isF02StoreInstalledForTests()).toBe(false)
  })
})
