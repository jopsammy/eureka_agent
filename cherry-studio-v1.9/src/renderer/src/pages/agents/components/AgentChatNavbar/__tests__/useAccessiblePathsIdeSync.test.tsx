/**
 * useAccessiblePathsIdeSync E11 判据（f13 T9-F.1 通道 A · 红先证→绿）。
 *
 * 双向幂等接线判据：
 * - 方向②：IDE roots 增删 → 回写 session.accessible_paths（EC-7 roots 排除）；
 * - 方向③：session.accessible_paths → idePanelStore.addRoot（幂等）；
 * - 断循环：写回后 session 更新回流不再触发二次写；
 * - 会话切换重基线：不携带上一会话 roots 差集写回。
 *
 * '@ide-panel' 以 vi.mock 钉替身（模块8 dist 既有导出面的最小模拟；
 * 替身语义 = 真实 store 的 subscribe/getState/addRoot/removeRoot 公开契约）。
 */
import type { AgentSessionEntity } from '@renderer/types'
import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useAccessiblePathsIdeSync } from '../useAccessiblePathsIdeSync'

/**
 * 模块8 idePanelStore 公开契约的最小替身（与真实实现同语义；
 * vi.hoisted 规避 vi.mock 工厂提升的 TDZ 环）。
 */
const fake = vi.hoisted(() => {
  const roots: string[] = []
  const listeners = new Set<() => void>()
  const contextRoots: string[] = []
  const store = {
    subscribe: (listener: () => void) => {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    },
    getState: () => ({ roots: [...roots] }),
    addRoot: (root: string) => {
      if (!root || roots.includes(root)) return
      roots.push(root)
      listeners.forEach((l) => l())
    },
    removeRoot: (root: string) => {
      const idx = roots.indexOf(root)
      if (idx < 0) return
      roots.splice(idx, 1)
      listeners.forEach((l) => l())
    },
    setRoots: (next: string[]) => {
      const normalized: string[] = []
      for (const root of next) {
        if (root && !normalized.includes(root)) normalized.push(root)
      }
      if (normalized.length === roots.length && normalized.every((r, i) => r === roots[i])) return
      roots.splice(0, roots.length, ...normalized)
      listeners.forEach((l) => l())
    }
  }
  return { roots, listeners, contextRoots, store }
})

vi.mock('@ide-panel', () => ({
  idePanelStore: fake.store,
  idePanelContextBus: {
    snapshot: () => ({ workspaceRoots: [...fake.contextRoots] })
  }
}))

const updateSession = vi.fn(async () => undefined)

vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({
  useUpdateSession: () => ({ updateSession })
}))

const makeSession = (id: string, accessible_paths: string[]): AgentSessionEntity =>
  ({ id, agentId: 'agent-1', accessible_paths }) as unknown as AgentSessionEntity

describe('useAccessiblePathsIdeSync（E11 双向幂等）', () => {
  beforeEach(() => {
    fake.roots.length = 0
    fake.listeners.clear()
    fake.contextRoots.length = 0
    updateSession.mockClear()
  })

  it('方向②：IDE 新增 root → 回写 accessible_paths（追加尾部）', () => {
    renderHook(() => useAccessiblePathsIdeSync('agent-1', makeSession('s-1', ['D:/ws/a'])))

    act(() => fake.store.addRoot('D:/ws/ext'))

    expect(updateSession).toHaveBeenCalledWith(
      { id: 's-1', accessible_paths: ['D:/ws/a', 'D:/ws/ext'] },
      expect.objectContaining({ showSuccessToast: false })
    )
  })

  it('方向②：EC-7 上下文 root 不回写', () => {
    fake.contextRoots.push('D:/ctx/tmp')
    renderHook(() => useAccessiblePathsIdeSync('agent-1', makeSession('s-1', ['D:/ws/a'])))

    act(() => fake.store.addRoot('D:/ctx/tmp'))

    expect(updateSession).not.toHaveBeenCalled()
  })

  it('方向②：IDE 移除 root（归一化命中清单）→ 回写移除', () => {
    fake.roots.push('D:/ws/a', 'D:/ws/ext')
    renderHook(() => useAccessiblePathsIdeSync('agent-1', makeSession('s-1', ['D:\\ws\\a', 'D:/ws/ext'])))

    act(() => fake.store.removeRoot('D:/ws/ext'))

    expect(updateSession).toHaveBeenCalledWith(
      { id: 's-1', accessible_paths: ['D:\\ws\\a'] },
      expect.objectContaining({ showSuccessToast: false })
    )
  })

  it('方向③：session.accessible_paths → 整组重建进 store（幂等归一化）', () => {
    renderHook(() => useAccessiblePathsIdeSync('agent-1', makeSession('s-1', ['D:\\ws\\a'])))

    expect(fake.roots).toEqual(['D:/ws/a'])
    // 幂等：源自 session 的重建不触发回写
    expect(updateSession).not.toHaveBeenCalled()
  })

  it('方向②：删除最后一个 root → 回写 accessible_paths=[]（进入未选工程仓态，不回退默认）', () => {
    fake.roots.push('D:/ws/a')
    renderHook(() => useAccessiblePathsIdeSync('agent-1', makeSession('s-1', ['D:/ws/a'])))

    act(() => fake.store.removeRoot('D:/ws/a'))

    expect(fake.roots).toEqual([])
    expect(updateSession).toHaveBeenCalledWith(
      { id: 's-1', accessible_paths: [] },
      expect.objectContaining({ showSuccessToast: false })
    )
  })

  it('断循环：写回后 session 更新回流（addRoot 幂等）不二次写', () => {
    const { rerender } = renderHook(({ session }) => useAccessiblePathsIdeSync('agent-1', session), {
      initialProps: { session: makeSession('s-1', ['D:/ws/a']) }
    })

    act(() => fake.store.addRoot('D:/ws/ext'))
    expect(updateSession).toHaveBeenCalledTimes(1)

    // SWR 回流：accessible_paths 更新为写回结果
    rerender({ session: makeSession('s-1', ['D:/ws/a', 'D:/ws/ext']) })

    expect(updateSession).toHaveBeenCalledTimes(1)
  })

  it('会话切换：roots 随新会话重建，不残留上一会话 roots；切换本身不写回', () => {
    fake.roots.push('D:/ws/old')
    const { rerender } = renderHook(({ session }) => useAccessiblePathsIdeSync('agent-1', session), {
      initialProps: { session: makeSession('s-1', ['D:/ws/old']) }
    })

    // 切换到 s-2：store roots 必须重建为 s-2 的根，上一会话旧根清除
    rerender({ session: makeSession('s-2', ['D:/ws/b']) })
    expect(fake.roots).toEqual(['D:/ws/b'])
    expect(fake.roots).not.toContain('D:/ws/old')
    expect(updateSession).not.toHaveBeenCalled()

    // 切换后差集相对新会话计算
    act(() => fake.store.addRoot('D:/ws/c'))
    expect(updateSession).toHaveBeenCalledWith(
      { id: 's-2', accessible_paths: ['D:/ws/b', 'D:/ws/c'] },
      expect.objectContaining({ showSuccessToast: false })
    )
  })

  it('2026-12-22：空 session 态清理 IDE roots（不残留上一会话工作根）', () => {
    fake.roots.push('D:/ws/old')
    const { rerender } = renderHook(
      ({ session }: { session: ReturnType<typeof makeSession> | null }) =>
        useAccessiblePathsIdeSync('agent-1', session),
      {
        initialProps: {
          session: makeSession('s-1', ['D:/ws/old']) as ReturnType<typeof makeSession> | null
        }
      }
    )
    expect(fake.roots).toEqual(['D:/ws/old'])

    rerender({ session: null })
    expect(fake.roots).toEqual([])
    expect(updateSession).not.toHaveBeenCalled()
  })

  it('2026-12-22：切会话后旧订阅/旧 roots 异步 emit 不得用旧基线回写（避免跳仓）', () => {
    fake.roots.push('D:/ws/old')
    const { rerender } = renderHook(({ session }) => useAccessiblePathsIdeSync('agent-1', session), {
      initialProps: { session: makeSession('s-1', ['D:/ws/old']) }
    })
    const staleListener = [...fake.listeners][0]
    expect(typeof staleListener).toBe('function')

    rerender({ session: makeSession('s-2', ['D:/ws/new']) })
    expect(fake.roots).toEqual(['D:/ws/new'])
    expect(updateSession).not.toHaveBeenCalled()

    // 模拟切换窗口内旧 store roots 的延迟 emit（旧监听闭包仍携带 s-1）
    fake.roots.splice(0, fake.roots.length, 'D:/ws/old')
    act(() => {
      staleListener()
    })
    expect(updateSession).not.toHaveBeenCalled()
  })
})
