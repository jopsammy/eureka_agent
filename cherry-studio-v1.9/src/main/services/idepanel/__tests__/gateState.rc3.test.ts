/**
 * RC-3 门控止血修复测试（F7 支线 G-3b / B5，轨C 旁路）。
 *
 * 变更文档：.trae/documents/20260911_模块0_RC3门控止血修复.md（先红后绿：
 * 修前实证 = 桥死 107024ms / 桥活 795ms，四格表见该档）。
 * 设计真相源：F7 融合定稿 v1 §2.4（终态备忘+并发+1s 超时+TTL；谓词一字不改
 * fail-closed 保持）+ v2 §2.4（poison 三腿：反向断言/账本对账/重启自愈）+
 * 增强A §A2.1 M7（桥死≤1.5s、桥活≤50ms；1s 标定 = 本机连接拒绝 2.05s 实测）。
 *
 * 覆盖：
 * - 红锚留档：旧串行算法复制件 52×2.05s >50s（危害模式永久实证，防"只跑绿"）；
 * - 终态单调性备忘：52 终态二次求值零网络查询；重登记作废重查；重启自愈（腿③）；
 * - Promise.all 并发 + 1s 超时：桥死悬挂形态 ≤1.5s 且 fail-closed（谓词不变）；
 * - TTL 5s 折叠：窗内零新增查询、过期重查；fail-closed 结果不缓存；
 * - poison 腿①反向断言（活跃会话永不入备忘）+ 腿②账本对账纯函数对抗用例。
 */
import { describe, expect, it, vi } from 'vitest'

import {
  createSessionRegistryGateSource,
  collectTerminalMemoPoison,
  GATE_STATUS_TTL_MS
} from '../gateState'
import type { SessionRegistryGateDeps } from '../gateState'

const TERMINAL_STATUS = 'execution_succeeded'
const CHILD_COUNT = 52

type GateRows = Awaited<ReturnType<SessionRegistryGateDeps['loadGateSessions']>>

/** 构造 N 条治理子会话登记行（RC-3 现场形态：52 条历史终态子会话只增不减）。 */
function buildChildRows(count: number): GateRows {
  return Array.from({ length: count }, (_, i) => ({
    id: `cherry-child-${i}`,
    name: 'GN-004',
    agent_session_id: `kernel-child-${i}`,
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  }))
}

function buildDeps(rows: GateRows, queryChildStatus: SessionRegistryGateDeps['queryChildStatus']) {
  const queryMock = vi.fn(queryChildStatus)
  const deps: SessionRegistryGateDeps = {
    loadGateSessions: () => Promise.resolve(rows),
    listActiveKernelSessions: () => [],
    queryChildStatus: queryMock
  }
  return { deps, queryMock }
}

/** 慢应答：delayMs 后应答给定状态（桥死慢应答形态 / 桥活形态共用具）。 */
function delayedQuery(delayMs: number, status: string): SessionRegistryGateDeps['queryChildStatus'] {
  return () => new Promise((resolve) => setTimeout(() => resolve({ ok: true, status }), delayMs))
}

/** 悬挂查询（桥死连接拒绝/无应答形态：永不 resolve，靠门控侧 1s race 截断）。 */
const hangingQuery: SessionRegistryGateDeps['queryChildStatus'] = () => new Promise(() => undefined)

// ---------------------------------------------------------------------------
// 红锚留档：修前串行算法复制件（逐行忠实于 2026-09-11 修复前实现）。
// 生产实测 106.3s；修前受控复刻 107024ms（变更文档四格表）。本用例永久保留
// 作为危害模式实证——它证明的是「逐条 await、无备忘无短路」这一模式本身。
// ---------------------------------------------------------------------------
describe('红锚留档：旧串行算法（修前形态复制件）', () => {
  /** 修前 createSessionRegistryGateSource 的逐条串行核（留档，勿改）。 */
  async function legacySerialQuery52(query: SessionRegistryGateDeps['queryChildStatus']): Promise<void> {
    for (let i = 0; i < CHILD_COUNT; i++) {
      await query(`kernel-child-${i}`)
    }
  }

  it(
    '52 终态会话 × 2.05s/条 串行 → 总耗时 >50s（生产 106.3s 受控复刻；修前实测 107024ms）',
    { timeout: 180_000 },
    async () => {
      const t0 = performance.now()
      await legacySerialQuery52(delayedQuery(2050, TERMINAL_STATUS))
      const elapsedMs = performance.now() - t0
      expect(elapsedMs).toBeGreaterThan(50_000)
      console.log(`[RC-3 红锚留档] 旧串行算法 elapsed=${elapsedMs.toFixed(0)}ms`)
    }
  )
})

// ---------------------------------------------------------------------------
// 修复四件套之一：终态单调性备忘
// ---------------------------------------------------------------------------
describe('终态单调性备忘（52 终态命中零网络查询）', () => {
  it('52 终态：首次求真 52 次并发，第二次求值零新增网络查询', async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(CHILD_COUNT), delayedQuery(0, TERMINAL_STATUS))
    const source = createSessionRegistryGateSource(deps)

    const first = await source()
    expect(queryMock).toHaveBeenCalledTimes(CHILD_COUNT)
    expect(first).toEqual({ available: true, sessions: [] })

    const t0 = performance.now()
    const second = await source()
    const elapsedMs = performance.now() - t0
    // 核心断言：终态备忘命中 → 零网络查询
    expect(queryMock).toHaveBeenCalledTimes(CHILD_COUNT)
    expect(second).toEqual({ available: true, sessions: [] })
    expect(elapsedMs).toBeLessThan(200)
  })

  it('kernelSessionId 重登记 → 备忘作废重查（同 kernelId 新登记行不被旧备忘拦截）', async () => {
    const rows = buildChildRows(1)
    let answer: string = TERMINAL_STATUS
    const { deps, queryMock } = buildDeps(rows, () => Promise.resolve({ ok: true, status: answer }))
    const source = createSessionRegistryGateSource(deps)

    await source()
    expect(queryMock).toHaveBeenCalledTimes(1)

    // 重登记：同 kernelId 出现在新登记行（新会话），且该会话实际活跃
    rows[0] = { ...rows[0], id: 'cherry-child-reregistered' }
    answer = 'running'
    const snapshot = await source()
    expect(queryMock).toHaveBeenCalledTimes(2)
    expect(snapshot).toEqual({
      available: true,
      sessions: [{ session_id: 'cherry-child-reregistered', agent: 'GN-004', status: 'running', root: 'D:/work/project-a' }]
    })
  })

  it('poison 腿③ 重启自愈：新 source 实例备忘为空（重新真查）', async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(1), delayedQuery(0, TERMINAL_STATUS))
    await createSessionRegistryGateSource(deps)()
    expect(queryMock).toHaveBeenCalledTimes(1)
    // 模拟进程重启 = 新实例：备忘不持久化 → 必须重新真查
    await createSessionRegistryGateSource(deps)()
    expect(queryMock).toHaveBeenCalledTimes(2)
  })
})

// ---------------------------------------------------------------------------
// 修复四件套之二/三：Promise.all 并发 + 单条 1s 超时（谓词 fail-closed 不变）
// ---------------------------------------------------------------------------
describe('并发 + 1s 超时（M7 桥死档 ≤1.5s，fail-closed 保持）', () => {
  // F21 R9-2β F7 连带（Guardrail 6 论证）：生产默认 race 截断已由 1s 重标定为 3500ms
  // （共享桥实测最差 2406ms×1.46，见 gateState.r92b.test.ts 钉死新默认）。本组用例
  // 测的是 **race 截断语义本身**（悬挂截断/超时不缓存），注入 queryTimeoutMs=1000
  // 保留 M7 微观标定形态——race/fail-closed 断言一字未改，非放宽。
  // F20 批4 刀2③ 连带（同 Guardrail 6 论证，2026-10-13）：生产默认残余真查已由无界
  // Promise.all 改为帽内工作池（GATE_CHILD_QUERY_CONCURRENCY=8——P1 桥饱和放大器
  // 根治，主档 20261013 §三 P1/§五 刀2）。本组用例测的是 **并发尾延迟语义本身**
  // （单波尾延迟 ≈ 单条延迟，非 52×串行），注入 maxConcurrentChildQueries=CHILD_COUNT
  // 保留 RC-3 微观标定形态——时延/fail-closed 断言一字未改，非放宽；帽行为由
  // gateState.f20b4.test.ts R-M2-D 钉（max in-flight ≤ 8）。
  it('桥死悬挂形态：52 条并发被 1s race 截断 → 单次求值 ≤1.5s 且整体 fail-closed', { timeout: 30_000 }, async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(CHILD_COUNT), hangingQuery)
    const source = createSessionRegistryGateSource(deps, {
      queryTimeoutMs: 1_000,
      maxConcurrentChildQueries: CHILD_COUNT
    })
    const t0 = performance.now()
    const snapshot = await source()
    const elapsedMs = performance.now() - t0
    expect(queryMock).toHaveBeenCalledTimes(CHILD_COUNT) // 并发发出（非串行 52×）
    expect(elapsedMs).toBeLessThanOrEqual(1_500)
    // 谓词一字不改：超时 = 无证据证明收口 → fail-closed
    expect(snapshot.available).toBe(false)
    console.log(`[RC-3 四格表] 桥死×修后（悬挂截断） elapsed=${elapsedMs.toFixed(0)}ms`)
  })

  it('慢应答形态（800ms/条，低于 1s 截断线）：并发尾延迟 ~0.8s（非 52×0.8s=41.6s 串行），二次备忘命中 ≈0', { timeout: 30_000 }, async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(CHILD_COUNT), delayedQuery(800, TERMINAL_STATUS))
    // F20 批4 刀2③ 连带：注入无界并发保留 RC-3 尾延迟标定形态（见 describe 头注）
    const source = createSessionRegistryGateSource(deps, { maxConcurrentChildQueries: CHILD_COUNT })
    const t0 = performance.now()
    const first = await source()
    const firstMs = performance.now() - t0
    expect(first).toEqual({ available: true, sessions: [] })
    // 并发证据：总耗时 ≈ 单条尾延迟（0.8s 量级），而非串行 41.6s
    expect(firstMs).toBeGreaterThan(700)
    expect(firstMs).toBeLessThan(1_500)

    const t1 = performance.now()
    await source()
    const secondMs = performance.now() - t1
    expect(queryMock).toHaveBeenCalledTimes(CHILD_COUNT) // 二次零新增查询
    expect(secondMs).toBeLessThan(200)
    console.log(`[RC-3 四格表] 桥慢×修后（并发+备忘） first=${firstMs.toFixed(0)}ms second=${secondMs.toFixed(0)}ms`)
  })

  it('超 1s 慢应答（2.05s/条）被截断 → ~1s fail-closed 且不缓存（1s 截断线语义钉死：1s < 2.05s 连接拒绝实测；注入 1s——生产默认已重标定 3500ms，见 F7）', { timeout: 30_000 }, async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(CHILD_COUNT), delayedQuery(2050, TERMINAL_STATUS))
    const source = createSessionRegistryGateSource(deps, {
      queryTimeoutMs: 1_000,
      maxConcurrentChildQueries: CHILD_COUNT
    })
    const t0 = performance.now()
    const first = await source()
    const firstMs = performance.now() - t0
    // 2.05s 应答晚于 1s 截断线 → 全部按超时处理：fail-closed，~1s 返回
    expect(first.available).toBe(false)
    expect(firstMs).toBeLessThanOrEqual(1_500)
    // 超时结果不落备忘/缓存：第二次仍全量真查
    await source()
    expect(queryMock).toHaveBeenCalledTimes(CHILD_COUNT * 2)
  })

  it('桥活形态：52 终态 5ms/条 → 首次并发 ms 级，二次备忘命中 ≈0', { timeout: 30_000 }, async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(CHILD_COUNT), delayedQuery(5, TERMINAL_STATUS))
    const source = createSessionRegistryGateSource(deps)
    const t0 = performance.now()
    await source()
    const firstMs = performance.now() - t0
    expect(firstMs).toBeLessThan(1_000) // 修前同形态 795ms 串行；并发后更低

    const t1 = performance.now()
    await source()
    const secondMs = performance.now() - t1
    expect(queryMock).toHaveBeenCalledTimes(CHILD_COUNT)
    expect(secondMs).toBeLessThan(200)
    console.log(`[RC-3 四格表] 桥活×修后 first=${firstMs.toFixed(0)}ms second=${secondMs.toFixed(0)}ms`)
  })

  it('查询抛异常 → fail-closed 且结果不缓存（下次仍真查）', async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(1), () => Promise.reject(new Error('bridge boom')))
    const source = createSessionRegistryGateSource(deps)
    const first = await source()
    expect(first.available).toBe(false)
    expect(queryMock).toHaveBeenCalledTimes(1)
    const second = await source()
    expect(second.available).toBe(false)
    expect(queryMock).toHaveBeenCalledTimes(2) // 失败结果不缓存：每次真查
  })

  it("unknown 状态 → fail-closed 且不入备忘/缓存（R-02：无证据证明收口）", async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(1), () => Promise.resolve({ ok: true, status: 'unknown' }))
    const source = createSessionRegistryGateSource(deps)
    expect((await source()).available).toBe(false)
    expect((await source()).available).toBe(false)
    expect(queryMock).toHaveBeenCalledTimes(2)
  })

  it('同批部分失败：终态条目仍落备忘（单调真理），失败条目不缓存且整体 fail-closed', { timeout: 30_000 }, async () => {
    const rows = buildChildRows(2)
    const { deps, queryMock } = buildDeps(rows, (kernelId) =>
      kernelId === 'kernel-child-0' ? Promise.resolve({ ok: true, status: TERMINAL_STATUS }) : hangingQuery(kernelId)
    )
    const source = createSessionRegistryGateSource(deps)
    expect((await source()).available).toBe(false) // 悬挂条 1s 截断 → fail-closed
    expect(queryMock).toHaveBeenCalledTimes(2)
    // 第二次：终态条目备忘命中零查询，仅失败条目重查
    await source()
    expect(queryMock).toHaveBeenCalledTimes(3)
    expect(queryMock.mock.calls[2][0]).toBe('kernel-child-1')
  })
})

// ---------------------------------------------------------------------------
// 修复四件套之四：TTL 5s 折叠（可控时钟注入）
// ---------------------------------------------------------------------------
describe('TTL 折叠（非终态结果 5s 窗内零新增查询，过期重查）', () => {
  it('非终态 running：TTL 窗内重复求值零新增查询；TTL 过期后重查', async () => {
    let clock = 100_000
    const { deps, queryMock } = buildDeps(buildChildRows(1), () => Promise.resolve({ ok: true, status: 'running' }))
    const source = createSessionRegistryGateSource(deps, { now: () => clock })

    await source()
    expect(queryMock).toHaveBeenCalledTimes(1)

    clock += GATE_STATUS_TTL_MS - 1 // 窗内
    const cached = await source()
    expect(queryMock).toHaveBeenCalledTimes(1)
    expect(cached).toEqual({
      available: true,
      sessions: [{ session_id: 'cherry-child-0', agent: 'GN-004', status: 'running', root: 'D:/work/project-a' }]
    })

    clock += 2 // 越过 TTL 边界
    await source()
    expect(queryMock).toHaveBeenCalledTimes(2)
  })
})

// ---------------------------------------------------------------------------
// poison 三腿对抗用例（增强B §B3.1：全 FMEA 唯一 fail-open 方向失效，消灭向）
// ---------------------------------------------------------------------------
describe('poison 三腿', () => {
  it('腿① 反向断言：活跃会话永不入终态备忘——TTL 过期后仍真查（备忘不拦截活跃会话）', async () => {
    let clock = 0
    const { deps, queryMock } = buildDeps(buildChildRows(1), () => Promise.resolve({ ok: true, status: 'running' }))
    const source = createSessionRegistryGateSource(deps, { now: () => clock })
    await source()
    // 若 running 被错写进终态备忘（poison），此处将零查询（fail-open）——必须为 2
    clock += GATE_STATUS_TTL_MS + 1
    const snapshot = await source()
    expect(queryMock).toHaveBeenCalledTimes(2)
    expect(snapshot.available).toBe(true) // running 入快照 = 锁定依据保留
  })

  it('腿② 账本对账：备忘 ⊆ 账本终态集合 → 通过；poison 注入（备忘有账本外 id）→ 检出', () => {
    const ledgerTerminal = new Set(['kernel-child-0', 'kernel-child-1', 'kernel-child-2'])
    expect(collectTerminalMemoPoison(['kernel-child-0', 'kernel-child-2'], ledgerTerminal)).toEqual([])
    // poison 注入：活跃会话被错写进备忘（账本终态无此 id）→ 必须被对账检出
    expect(collectTerminalMemoPoison(['kernel-child-0', 'kernel-active-poisoned'], ledgerTerminal)).toEqual([
      'kernel-active-poisoned'
    ])
  })

  it('腿③ 重启自愈：备忘纯内存闭包持有，无持久化面（新实例零备忘，见上「重启自愈」用例）', async () => {
    // 结构性断言由「新 source 实例备忘为空」用例承载；此处显式钉死：
    // 同一 deps 双实例互不共享备忘（无模块级单例状态）。
    const { deps, queryMock } = buildDeps(buildChildRows(1), delayedQuery(0, TERMINAL_STATUS))
    const a = createSessionRegistryGateSource(deps)
    const b = createSessionRegistryGateSource(deps)
    await a()
    await b()
    expect(queryMock).toHaveBeenCalledTimes(2)
  })
})
