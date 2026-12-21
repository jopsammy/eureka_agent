/**
 * E19（T9-J.3）通道A红侧 A6——面②GES 断连窗口的 renderer 侧补偿边沿。
 *
 * 变更档：.trae/documents/20260928_模块0_E19会话来源归一与委派区.md（第三章 A6）。
 * 红锚（J.1 §一/§5.2-4）：桥死（OB-26）→ GES 断 → 断连窗口内主进程直写 DB 落库的
 * 子行不达 renderer（SUBAGENT_MANIFESTED 链断）且无刷新触发——hook reload 仅由
 * activeSessionId 变化与该广播驱动（useChildSessions.ts:31-49）。
 *
 * 补偿口径（主线程裁决③）：GES/桥重连在 renderer 无可订阅边沿（EventService 与
 * IPC 面均无该信号，J.1 勘察结论）——以 window focus / visibilitychange→visible 为
 * renderer 侧补偿边沿（用户回到窗口时 reload 对账，对账收口分支 c）。
 *
 * 手法2（事件注入窗口）：dispatchEvent 同步触发监听器，reload 为异步微任务链；
 * settle 100ms = 微任务链兜底（事件投递同步，无概率面——非终态窗口常量）。
 */
import { renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useChildSessions } from '../useChildSessions'

const mocks = vi.hoisted(() => {
  const listChildSessions = vi.fn()
  return { listChildSessions, client: { listChildSessions } }
})

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => mocks.client
}))

const settle = (ms = 100) => new Promise((resolve) => setTimeout(resolve, ms))

describe('useChildSessions E19 GES 断连补偿（A6：focus/visibility 边沿触发 reload）', () => {
  beforeEach(() => {
    mocks.listChildSessions.mockReset().mockResolvedValue({ data: [] })
  })

  it('window focus 事件 → reload 重拉（断连窗口内落库子行的补偿对账）', async () => {
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))

    // GES 断连窗口结束、用户回到窗口：focus 边沿应触发补偿 reload
    window.dispatchEvent(new Event('focus'))
    await settle()

    // 红归因锚（未修复时）：旧实现无任何 focus 订阅——计数停在 1
    expect(mocks.listChildSessions).toHaveBeenCalledTimes(2)
    expect(mocks.listChildSessions).toHaveBeenLastCalledWith('agent-a', 'parent-1')
  })

  it('visibilitychange → visible 触发 reload（切回标签页形态）', async () => {
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))

    Object.defineProperty(document, 'visibilityState', {
      configurable: true,
      get: () => 'visible'
    })
    document.dispatchEvent(new Event('visibilitychange'))
    await settle()

    expect(mocks.listChildSessions).toHaveBeenCalledTimes(2)
  })

  it('卸载后补偿监听移除（无泄漏：unmount 后 focus 不再触发 reload）', async () => {
    const { unmount } = renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))
    unmount()

    window.dispatchEvent(new Event('focus'))
    await settle()

    expect(mocks.listChildSessions).toHaveBeenCalledTimes(1)
  })
})
