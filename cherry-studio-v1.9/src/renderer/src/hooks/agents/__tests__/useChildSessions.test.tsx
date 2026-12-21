/**
 * F5（2026-09-05 委派区时序缺陷修复）——useChildSessions reload 时序回归
 * F19 R4b（2026-10-06）——数据源扩「按 parent 链全量子树」（BFS 有界下探）。
 *
 * 红锚（F5）：子会话经 registerChildSession 登记进 sessions 表时 activeSessionId 未变，
 * 原实现仅依赖 agentId/parentSessionId 变化才 reload，委派区恒空（④-d r2 活测反证）。
 * 修复：订阅 SUBAGENT_MANIFESTED（subagentCallbacks 建块后广播），按 parentSessionId
 * 过滤后 reload。本文件钉住「子会话登记后触发重拉」的消费方契约。
 *
 * F19 R4b：数据源由「直接子」扩为「全量子树」——挂载/重拉为有界 BFS（visited 去重、
 * 调用数上限、逐节点 fail-soft），F5 订阅语义与返回值契约（ChildSessionEntity[]）不变。
 * 本文件挂载期调用数断言随之更新为「直接子 + 逐层下探」（非放宽：F5 判据以差分形式保留）。
 */
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  collectChildSessionsBatched,
  collectChildSessionsBfs,
  collectChildSessionsToDepth,
  DEFAULT_SUBTREE_COLLECT_LIMIT,
  useChildSessions
} from '../useChildSessions'

// client 必须是稳定引用：真实 useAgentClient 用 useMemo 缓存 client，若 mock 每次
// 返回新对象，reload 的 useCallback deps 含 client 会致 reload 身份每渲染漂移，
// useEffect(() => reload, [reload]) 每渲染重跑 → listChildSessions 被无谓多次调用。
const mocks = vi.hoisted(() => {
  const listChildSessions = vi.fn()
  return { listChildSessions, client: { listChildSessions } }
})

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => mocks.client
}))

const child = {
  id: 'child-1',
  name: 'Homura',
  agent_session_id: 'kernel-child-1',
  parent_session_id: 'parent-1',
  governance_type: 'homura'
}

describe('useChildSessions F5 时序缺陷修复（SUBAGENT_MANIFESTED 触发 reload）', () => {
  beforeEach(() => {
    mocks.listChildSessions.mockReset().mockResolvedValue({ data: [] })
  })

  it('挂载时按 parentSessionId 拉一次子会话（R4b：+ 逐层下探调用）', async () => {
    mocks.listChildSessions.mockResolvedValue({ data: [child] })

    renderHook(() => useChildSessions('agent-a', 'parent-1'))

    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledWith('agent-a', 'parent-1'))
    // F5 判据（直接子拉取）以首调断言保留；R4b 后挂载期调用数 = 直接子 1 次 + 下探：
    // mock 对任意父都返回 [child] ⇒ 下探 child-1 命中自身，visited 截断（恰 2 次）。
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(2))
    expect(mocks.listChildSessions.mock.calls[0]).toEqual(['agent-a', 'parent-1'])
  })

  it('SUBAGENT_MANIFESTED（同 parentSessionId）触发 reload——子会话登记后委派区重拉', async () => {
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    // 空子树（beforeEach 桩 data=[]）⇒ 挂载期 BFS 恒一次直接子调用
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))
    const before = mocks.listChildSessions.mock.calls.length

    // 子会话登记后，subagentCallbacks 广播该信号（parentSessionId 与当前主会话一致）
    await EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: 'parent-1',
      childSessionId: 'child-1',
      ref: 't16-probe-4d-homura-public-r2'
    })

    // 差分断言（R4b 后挂载期调用数含下探，钉「重拉发生」而非绝对总数）
    await waitFor(() => expect(mocks.listChildSessions.mock.calls.length).toBeGreaterThan(before))
  })

  it('SUBAGENT_MANIFESTED（异 parentSessionId）不触发 reload', async () => {
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))
    const before = mocks.listChildSessions.mock.calls.length

    // 其他主会话的子会话登记信号——按 parentSessionId 过滤后不重拉本 hook
    await EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: 'parent-2',
      childSessionId: 'child-2',
      ref: 'other-session'
    })

    await new Promise((resolve) => setTimeout(resolve, 50))
    expect(mocks.listChildSessions.mock.calls.length).toBe(before)
  })

  // F20 批3 Track R / D-4（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）：
  // 孙辈 spawn 窗内无 renderer 出生事件（块未到场 ⇒ SUBAGENT_MANIFESTED 不发）而 DB 行
  // 已由主进程 1s 热扫登记——委派子树刷新信号（AgentChat 卫生反查 running 证据节流发射）
  // 触发既有 reload（BFS），补「发现面」。红先证：修前无该订阅 ⇒ 不 reload（红）。
  it('DELEGATION_SUBTREE_REFRESH（同根会话）触发 reload——spawn 窗内委派区发现 DB-only 行', async () => {
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))
    const before = mocks.listChildSessions.mock.calls.length

    await EventEmitter.emit(EVENT_NAMES.DELEGATION_SUBTREE_REFRESH, { sessionId: 'parent-1' })

    await waitFor(() => expect(mocks.listChildSessions.mock.calls.length).toBeGreaterThan(before))
  })

  it('DELEGATION_SUBTREE_REFRESH（异根会话）不触发 reload', async () => {
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))
    const before = mocks.listChildSessions.mock.calls.length

    await EventEmitter.emit(EVENT_NAMES.DELEGATION_SUBTREE_REFRESH, { sessionId: 'parent-2' })

    await new Promise((resolve) => setTimeout(resolve, 50))
    expect(mocks.listChildSessions.mock.calls.length).toBe(before)
  })

  // G2-F（2026-10-28，f27 R9 孙辈子树刷新单点修复）：根精确匹配之外，**当前已收集子树内
  // 的节点**作为 parent 也必须能触发 reload——孙辈（B 的 parent = A）注册时 parent ≠ root，
  // 原判据直接丢弃该事件；root 回合结算后 DELEGATION_SUBTREE_REFRESH 停摆 ⇒ 孙辈永久缺席
  // （v4_f34_t3 03:28 DOM maxDepth=1 实证）。未知外部 parent 仍不 reload（跨会话隔离）。
  it('SUBAGENT_MANIFESTED（parent = 已收集子树内节点）触发 reload——孙辈登记可见', async () => {
    mocks.listChildSessions.mockResolvedValue({ data: [child] })
    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(result.current.childSessions.map((c) => c.id)).toEqual(['child-1']))
    const before = mocks.listChildSessions.mock.calls.length

    // 孙辈登记：parent = child-1（root 子树内已收集节点），child = child-2
    await EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: 'child-1',
      childSessionId: 'child-2',
      ref: 'g2f-nested'
    })

    await waitFor(() => expect(mocks.listChildSessions.mock.calls.length).toBeGreaterThan(before))
  })

  it('SUBAGENT_MANIFESTED（孙辈）：两级 listChildSessions 数据下 childSessions 变 2', async () => {
    const byParent: Record<string, Array<Record<string, unknown>>> = {
      'parent-1': [child],
      'child-1': []
    }
    mocks.listChildSessions.mockImplementation(async (_agent: string, parent: string) => ({
      data: byParent[parent] ?? []
    }))

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(result.current.childSessions.map((c) => c.id)).toEqual(['child-1']))

    // DB 行此刻才登记（主进程热扫 / registerChildSession），随后广播孙辈建块信号。
    byParent['child-1'] = [{ ...child, id: 'child-2', name: 'Layer B', parent_session_id: 'child-1' }]
    await EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: 'child-1',
      childSessionId: 'child-2',
      ref: 'g2f-nested-2'
    })

    await waitFor(() => expect(result.current.childSessions.length).toBe(2))
    expect(result.current.childSessions.map((c) => c.id)).toEqual(['child-1', 'child-2'])
  })
})

describe('F19 R4b：useChildSessions 全量子树（BFS 有界下探）', () => {
  beforeEach(() => {
    mocks.listChildSessions.mockReset()
  })

  it('R 红→绿：主→L1→L2 两跳全量返回（父先于孙 BFS 序）', async () => {
    const byParent: Record<string, Array<Record<string, unknown>>> = {
      'parent-1': [child],
      'child-1': [{ ...child, id: 'child-2', name: '探查任务', parent_session_id: 'child-1' }],
      'child-2': []
    }
    mocks.listChildSessions.mockImplementation(async (_agent: string, parent: string) => ({
      data: byParent[parent] ?? []
    }))

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))

    await waitFor(() => expect(result.current.childSessions.length).toBe(2))
    expect(result.current.childSessions.map((c) => c.id)).toEqual(['child-1', 'child-2'])
  })

  it('环/自引用防炸：visited 去重 + 终止（c1 → c2 → c1 不成环热点）', async () => {
    const byParent: Record<string, Array<Record<string, unknown>>> = {
      'parent-1': [child],
      'child-1': [{ ...child, id: 'child-2', name: 'B', parent_session_id: 'child-1' }],
      'child-2': [{ ...child, id: 'child-1', name: 'A', parent_session_id: 'child-2' }]
    }
    mocks.listChildSessions.mockImplementation(async (_agent: string, parent: string) => ({
      data: byParent[parent] ?? []
    }))

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))

    await waitFor(() => expect(result.current.childSessions.length).toBe(2))
    expect(result.current.childSessions.map((c) => c.id)).toEqual(['child-1', 'child-2'])
  })

  it('fail-soft：下探节点查询失败不阻塞已得层（委派区保留直接子）', async () => {
    mocks.listChildSessions.mockImplementation(async (_agent: string, parent: string) => {
      if (parent === 'parent-1') return { data: [child] }
      throw new Error('boom')
    })

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))

    await waitFor(() => expect(result.current.childSessions.length).toBe(1))
    expect(result.current.childSessions[0].id).toBe('child-1')
  })
})

describe('G2-FIX / GN-004 r7 P1-1：核镜像登记边沿（onSessionsListChanged）驱动 root 子树刷新', () => {
  const handlers: Array<(data: { agentId?: string | null }) => void> = []

  beforeEach(() => {
    handlers.length = 0
    mocks.listChildSessions.mockReset()
    ;(window as unknown as { api?: Record<string, unknown> }).api = {
      ...((window as unknown as { api?: Record<string, unknown> }).api ?? {}),
      agentSessionStream: {
        onSessionsListChanged: (callback: (data: { agentId?: string | null }) => void) => {
          handlers.push(callback)
          return () => {
            const index = handlers.indexOf(callback)
            if (index >= 0) handlers.splice(index, 1)
          }
        }
      }
    }
  })

  afterEach(() => {
    delete (window as unknown as { api?: Record<string, unknown> }).api
  })

  it('镜像登记新增（含孙辈 DB 行）⇒ 去抖后 reload，root 子树看到孙辈（修复前 root 收不到该边沿）', async () => {
    const byParent: Record<string, Array<Record<string, unknown>>> = { 'parent-1': [child], 'child-1': [] }
    mocks.listChildSessions.mockImplementation(async (_agent: string, parent: string) => ({
      data: byParent[parent] ?? []
    }))

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(result.current.childSessions.length).toBe(1))
    expect(handlers.length).toBeGreaterThan(0)

    // 孙辈 B 在核镜像登记面新增（root 视图收不到 SUBAGENT_MANIFESTED；只收到列表变更边沿）。
    byParent['child-1'] = [{ ...child, id: 'child-2', name: 'B', parent_session_id: 'child-1' }]
    for (const handler of [...handlers]) handler({ agentId: null })

    await waitFor(() => expect(result.current.childSessions.length).toBe(2))
    expect(result.current.childSessions.map((row) => row.id)).toEqual(['child-1', 'child-2'])
    expect(() => expect(result.current.childSessions.length).toBe(1)).toThrow()
  })

  it('定向 agentId 不匹配 ⇒ 不 reload（跨会话隔离不变）', async () => {
    mocks.listChildSessions.mockResolvedValue({ data: [] })
    renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(handlers.length).toBeGreaterThan(0))
    await waitFor(() => expect(mocks.listChildSessions).toHaveBeenCalledTimes(1))
    const before = mocks.listChildSessions.mock.calls.length

    for (const handler of [...handlers]) handler({ agentId: 'agent-b' })
    await new Promise((resolve) => setTimeout(resolve, 150))
    expect(mocks.listChildSessions.mock.calls.length).toBe(before)
  })
})

describe('D7（F702 面-D / W4-11）：集群树批量化 / 增量 / 无 256-2s 截断', () => {
  const row = (id: string, parent: string) => ({ id, name: id, parent_session_id: parent })

  beforeEach(() => {
    mocks.listChildSessions.mockReset()
    delete (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
    delete (globalThis as unknown as Record<string, unknown>).__eureka_subtree_legacy_bfs
  })

  afterEach(() => {
    delete (globalThis as unknown as Record<string, unknown>).__eureka_subtree_collect_limit
    delete (globalThis as unknown as Record<string, unknown>).__eureka_subtree_legacy_bfs
  })

  it('红先证①：单 chunk 仍受 256 采集安全界截断（RED）；续采采到 260（GREEN）', async () => {
    const rows = Array.from({ length: 260 }, (_, i) => row(`c-${i + 1}`, 'parent-1'))
    const byParent: Record<string, Array<Record<string, unknown>>> = { 'parent-1': rows }
    const list = async (_agent: string, parent: string) => ({ data: byParent[parent] ?? [] })

    const single = await collectChildSessionsBfs('agent-a', 'parent-1', list)
    expect(single.childSessions).toHaveLength(DEFAULT_SUBTREE_COLLECT_LIMIT)
    expect(single.truncated).toBe(true)
    expect(single.truncatedReason).toBe('limit')
    // RED：旧单 chunk 路径并未采到 260（反事实断言必须抛 AssertionError）。
    expect(() => expect(single.childSessions).toHaveLength(260)).toThrow()

    const all = await collectChildSessionsToDepth('agent-a', 'parent-1', list)
    console.info(`[D7] no256: single=${single.childSessions.length} continued=${all.childSessions.length} chunks=${all.chunks}`)
    expect(all.childSessions).toHaveLength(260)
    expect(all.truncated).toBe(false)
    expect(all.truncatedReason).toBeNull()
    expect(all.omitted).toBe(0)
    expect(all.seen).toBe(all.childSessions.length + all.omitted + all.orphans.length)
    expect(all.chunks).toBeGreaterThan(1)
    // GREEN 反事实：续采后仍宣称截断必须抛。
    expect(() => expect(all.truncated).toBe(true)).toThrow()
  })

  it('红先证②：2s 预算命中不阻断目标深度（单 chunk time_budget 截断 vs toDepth 续采到叶）', async () => {
    const byParent: Record<string, Array<Record<string, unknown>>> = {
      'parent-1': [row('d1', 'parent-1')],
      d1: [row('d2', 'd1')],
      d2: [row('d3', 'd2')],
      d3: []
    }
    const list = async (_agent: string, parent: string) => ({ data: byParent[parent] ?? [] })

    let tick = 0
    const now = () => tick++
    const single = await collectChildSessionsBfs('agent-a', 'parent-1', list, DEFAULT_SUBTREE_COLLECT_LIMIT, {
      timeBudgetMs: 6,
      now
    })
    expect(single.truncatedReason).toBe('time_budget')
    expect(single.childSessions.map((r) => r.id)).not.toContain('d3')
    // RED：单 chunk 未达目标深度 d3（反事实断言必须抛）。
    expect(() => expect(single.childSessions.map((r) => r.id)).toContain('d3')).toThrow()

    tick = 0
    const all = await collectChildSessionsToDepth('agent-a', 'parent-1', list, DEFAULT_SUBTREE_COLLECT_LIMIT, {
      timeBudgetMs: 6,
      now
    })
    console.info(`[D7] timebudget: single=${single.childSessions.length} continued=${all.childSessions.length} chunks=${all.chunks}`)
    expect(all.childSessions.map((r) => r.id)).toEqual(['d1', 'd2', 'd3'])
    expect(all.truncated).toBe(false)
    expect(all.chunks).toBeGreaterThan(1)
    // GREEN 反事实：续采后仍宣称截断必须抛。
    expect(() => expect(all.truncated).toBe(true)).toThrow()
  })

  it('有限并发批：同波 siblings 并发查询（maxInFlight ∈ [2, concurrency]）', async () => {
    const rows = [row('a', 'parent-1'), row('b', 'parent-1'), row('c', 'parent-1'), row('d', 'parent-1')]
    const byParent: Record<string, Array<Record<string, unknown>>> = { 'parent-1': rows }
    let inFlight = 0
    let maxInFlight = 0
    const list = async (_agent: string, parent: string) => {
      inFlight += 1
      maxInFlight = Math.max(maxInFlight, inFlight)
      await new Promise((resolve) => setTimeout(resolve, 1))
      inFlight -= 1
      return { data: byParent[parent] ?? [] }
    }

    await collectChildSessionsBatched('agent-a', 'parent-1', list, DEFAULT_SUBTREE_COLLECT_LIMIT, { concurrency: 4 })
    console.info(`[D7] batching: maxInFlight=${maxInFlight}`)
    expect(maxInFlight).toBeGreaterThanOrEqual(2)
    expect(maxInFlight).toBeLessThanOrEqual(4)
    // RED：若仍逐 parent 串行（并发未生效）并发度恒为 1，反事实断言必须抛。
    expect(() => expect(maxInFlight).toBe(1)).toThrow()
  })

  it('事件→增量：已知孙辈 parent 只拉该 parent 子树，不重扫 root 全树（BFS 调用计数）', async () => {
    const byParent: Record<string, Array<Record<string, unknown>>> = { 'parent-1': [row('child-1', 'parent-1')], 'child-1': [] }
    const calls: Array<[string, string]> = []
    mocks.listChildSessions.mockImplementation(async (agent: string, parent: string) => {
      calls.push([agent, parent])
      return { data: byParent[parent] ?? [] }
    })

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(result.current.childSessions.map((r) => r.id)).toEqual(['child-1']))

    const rootCallsBefore = calls.filter(([, parent]) => parent === 'parent-1').length
    const afterMountIndex = calls.length

    byParent['child-1'] = [row('child-2', 'child-1')]
    await EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: 'child-1',
      childSessionId: 'child-2',
      ref: 'd7-incremental'
    })

    await waitFor(() => expect(result.current.childSessions.map((r) => r.id)).toEqual(['child-1', 'child-2']))
    const afterEvent = calls.slice(afterMountIndex)
    const rootCallsAfter = afterEvent.filter(([, parent]) => parent === 'parent-1').length
    console.info(`[D7] incremental: rootCallsBefore=${rootCallsBefore} rootCallsAfterEvent=${rootCallsAfter} eventCalls=${JSON.stringify(afterEvent)}`)

    // 事件后只拉 child-1 子树；root parent 未被重扫（全量重扫消除）。
    expect(rootCallsAfter).toBe(0)
    expect(afterEvent.some(([, parent]) => parent === 'child-1')).toBe(true)
    // RED：若仍全量重扫 root，则事件后 root 调用数必 > 0，反事实断言必须抛。
    expect(() => expect(rootCallsAfter).toBeGreaterThan(0)).toThrow()
  })

  it('回退点：__eureka_subtree_legacy_bfs ⇒ 事件回到旧全量 BFS（root 被重扫，记录成本）', async () => {
    (globalThis as unknown as Record<string, unknown>).__eureka_subtree_legacy_bfs = true
    const byParent: Record<string, Array<Record<string, unknown>>> = { 'parent-1': [row('child-1', 'parent-1')], 'child-1': [] }
    const calls: Array<[string, string]> = []
    mocks.listChildSessions.mockImplementation(async (agent: string, parent: string) => {
      calls.push([agent, parent])
      return { data: byParent[parent] ?? [] }
    })

    const { result } = renderHook(() => useChildSessions('agent-a', 'parent-1'))
    await waitFor(() => expect(result.current.childSessions.map((r) => r.id)).toEqual(['child-1']))
    const afterMountIndex = calls.length

    byParent['child-1'] = [row('child-2', 'child-1')]
    await EventEmitter.emit(EVENT_NAMES.SUBAGENT_MANIFESTED, {
      parentSessionId: 'child-1',
      childSessionId: 'child-2',
      ref: 'd7-legacy'
    })

    await waitFor(() => expect(result.current.childSessions.map((r) => r.id)).toEqual(['child-1', 'child-2']))
    const afterEvent = calls.slice(afterMountIndex)
    const rootCallsAfter = afterEvent.filter(([, parent]) => parent === 'parent-1').length
    console.info(`[D7] legacy: rootCallsAfterEvent=${rootCallsAfter} eventCalls=${JSON.stringify(afterEvent)}`)
    expect(rootCallsAfter).toBeGreaterThan(0)
  })
})
