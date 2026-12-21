// G-6a 门控族（6a-6）：桥死 mock + 2.05s 延迟 + 52 终态并发——与 G-3b 四格表互证。
//
// 边界登记（显式，不掩盖）：E17 门控求值生产代码在 cherry 侧
// cherry-studio-v1.9/src/main/services/idepanel/gateState.ts（本族只读不改 cherry）。
// 模块9 边界内无法 import cherry 源码（模块零依赖红线），故本文件承载
// 「模块9 能承载的最近形态」端到端实测：
// - 桥 = 真 node:http server（真网络栈，非函数 mock——G-3b 用例的 hangingQuery/
//   delayedQuery 是 Promise 假身，本族换成真 TCP/HTTP 往返）；
// - 求值器 = RC-3 修复后语义的规范对照实现（逐条引 cherry gateState.ts 行号：
//   终态备忘 L363 / Promise.all 并发 L411 / 1s race 截断 L306+GATE_QUERY_TIMEOUT_MS
//   L48 / fail-closed 谓词 L73-89），性质 = G-3b「红锚留档复制件」的对偶
//   （修复后语义复制件），用于跨仓互证，非产品镜像 mock；
// - 互证第三腿 = cherry 侧 G-3b 套件原样复跑（run_pnpm.py，只读执行，数字并排）。
//
// G-3b 四格表基线（20260911_模块0_RC3门控止血修复.md §四，2026-09-11 13:21 实测）：
// | 桥死（悬挂/连接拒绝 2.05s） | 107019ms | 1003ms（1s race 截断，≤1.5s M7，fail-closed） |
// | 桥活（5ms/条）             | 795ms    | first=14ms，second=0ms（备忘命中零查询）        |
// | 桥慢（800ms/条）           | 41.6s    | first=811ms（尾延迟量级）                       |
// | 超 1s 慢应答（2.05s/条）    | 106s     | ~1s fail-closed 且不缓存                        |
//
// 窗口标定：
// - M7 桥死档 ≤1500ms（增强A §A2.1 M7；cherry rc3 头注 L8）；
// - GATE_QUERY_TIMEOUT_MS=1000（cherry gateState.ts L48；1s < 2.05s 本机连接拒绝实测）；
// - 桥活档 ≤50ms（M7 同档；备忘命中零网络查询预期 ~0ms，50ms 为调度余量）；
// - 红锚串行 Σ 形态实证用缩小规模 N=6（52 全量档 = env G6A_GATE_FULL=1，见文末注释）。
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'

import { afterEach, describe, expect, it } from 'vitest'

const CHILD_COUNT = 52
const TERMINAL_STATUS = 'execution_succeeded'
const GATE_QUERY_TIMEOUT_MS = 1000
const M7_BRIDGE_DEAD_BUDGET_MS = 1500
const M7_BRIDGE_LIVE_BUDGET_MS = 50
/** 红锚串行形态实证规模（全量 52 档由 G6A_GATE_FULL=1 开启；6 条已够钉死 Σ 形态）。 */
const RED_SERIAL_N = process.env.G6A_GATE_FULL === '1' ? CHILD_COUNT : 6

// ---------------------------------------------------------------------------
// 真 HTTP 桥 mock（kernel 侧；请求计数 = 网络查询断言面）
// ---------------------------------------------------------------------------
type BridgeMode = 'live' | 'hang' | 'dead'

interface Bridge {
  port: number
  requestCount: () => number
  close: () => Promise<void>
}

async function startBridge(mode: BridgeMode, answer: string, liveDelayMs = 5): Promise<Bridge> {
  let count = 0
  const server: Server = createServer((req, res) => {
    count++
    if (mode === 'hang') return // 永不响应（桥死悬挂形态）
    setTimeout(() => {
      res.writeHead(200, { 'content-type': 'application/json' })
      res.end(JSON.stringify({ ok: true, status: answer }))
    }, liveDelayMs) // 桥活 5ms/条 / 桥慢档自定（G-3b 桥活档同参数 5ms）
  })
  await new Promise<void>((res) => server.listen(0, '127.0.0.1', res))
  const port = (server.address() as AddressInfo).port
  const bridge: Bridge = {
    port,
    requestCount: () => count,
    close: () =>
      new Promise<void>((res) => {
        server.closeAllConnections()
        server.close(() => res())
      })
  }
  if (mode === 'dead') {
    await bridge.close() // 先开再放掉 = 端口死亡（连接拒绝形态）
  }
  return bridge
}

/** 真 HTTP 查询（queryChildStatus 的真网络形态；失败 = {ok:false}）。 */
function httpQueryChildStatus(port: number, kernelId: string): Promise<{ ok: boolean; status?: string }> {
  return new Promise((resolve) => {
    const req = (
      globalThis as unknown as { fetch: typeof fetch }
    ).fetch(`http://127.0.0.1:${port}/status?id=${encodeURIComponent(kernelId)}`, {
      signal: AbortSignal.timeout(30_000) // 悬挂由门控侧 race 截断；此为兜底防泄漏
    })
    req
      .then(async (r) => resolve((await r.json()) as { ok: boolean; status?: string }))
      .catch(() => resolve({ ok: false }))
  })
}

// ---------------------------------------------------------------------------
// RC-3 修复后语义的规范对照实现（跨仓互证用；逐条引 cherry gateState.ts 行号）
// ---------------------------------------------------------------------------
interface GateRow {
  id: string
  name: string
  agent_session_id: string | null
  parent_session_id: string | null
  accessible_paths: string[]
}
type GateSnapshot =
  | { available: true; sessions: Array<{ session_id: string; agent: string; status: string; root: string }> }
  | { available: false; cause?: string }

/** 单条查询 1s race 截断（cherry gateState.ts L306 queryChildWithTimeout + L48 常量）。 */
async function queryChildWithTimeout(
  query: (id: string) => Promise<{ ok: boolean; status?: string }>,
  kernelId: string
): Promise<{ outcome: 'ok'; status: string } | { outcome: 'timeout' } | { outcome: 'error' }> {
  return Promise.race([
    query(kernelId).then(
      (r): { outcome: 'ok'; status: string } | { outcome: 'error' } =>
        r.ok && r.status ? { outcome: 'ok', status: r.status } : { outcome: 'error' }
    ),
    new Promise<{ outcome: 'timeout' }>((res) => setTimeout(() => res({ outcome: 'timeout' }), GATE_QUERY_TIMEOUT_MS))
  ])
}

/**
 * 修复后源（cherry L355-440 语义对照）：终态备忘 + Promise.all 并发 + 1s 截断 +
 * fail-closed（任一查询不可达 → 整体 available:false；谓词语义零变更）。
 */
function createRepairedGateSource(
  rows: GateRow[],
  query: (id: string) => Promise<{ ok: boolean; status?: string }>
): () => Promise<GateSnapshot> {
  const terminalMemo = new Map<string, string>() // cherry L363：kernelId → 备忘时的登记行 id
  return async () => {
    const sessions: NonNullable<Extract<GateSnapshot, { available: true }>['sessions']> = []
    const pending: Array<Promise<void>> = []
    for (const row of rows) {
      const kernelId = row.agent_session_id ?? ''
      if (!row.parent_session_id || !kernelId) continue
      if (terminalMemo.get(kernelId) === row.id) continue // 备忘命中零查询（cherry L387-390）
      pending.push(
        queryChildWithTimeout(query, kernelId).then((outcome) => {
          if (outcome.outcome !== 'ok') throw new Error(`child-unreachable:${outcome.outcome}`)
          if (outcome.status === TERMINAL_STATUS) {
            terminalMemo.set(kernelId, row.id) // cherry L430
            return
          }
          for (const root of row.accessible_paths) {
            sessions.push({ session_id: row.id, agent: row.name, status: outcome.status, root })
          }
        })
      )
    }
    try {
      await Promise.all(pending) // cherry L411
    } catch (e) {
      return { available: false, cause: String(e) } // fail-closed（cherry L293-294 同向）
    }
    return { available: true, sessions }
  }
}

/** 修前串行无备忘无截断形态（G-3b 红锚留档同构：证明的是模式本身）。 */
async function legacySerialQuery(
  n: number,
  query: (id: string) => Promise<{ ok: boolean; status?: string }>
): Promise<void> {
  for (let i = 0; i < n; i++) {
    await query(`kernel-child-${i}`)
  }
}

function buildRows(count: number): GateRow[] {
  return Array.from({ length: count }, (_, i) => ({
    id: `cherry-child-${i}`,
    name: 'GN-004',
    agent_session_id: `kernel-child-${i}`,
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  }))
}

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))

describe('6a-6 门控族：桥死端到端最近形态（真 HTTP 桥）与 G-3b 四格表互证', () => {
  const bridges: Bridge[] = []
  afterEach(async () => {
    for (const b of bridges) await b.close().catch(() => undefined)
    bridges.length = 0
  })

  it('绿·桥死悬挂（真 TCP 连接永不响应）：52 非终态并发 + 1s race → ≤1.5s fail-closed（对标 1003ms）', async () => {
    const bridge = await startBridge('hang', 'running')
    bridges.push(bridge)
    const source = createRepairedGateSource(buildRows(CHILD_COUNT), (id) =>
      httpQueryChildStatus(bridge.port, id)
    )

    const t0 = performance.now()
    const snap = await source()
    const elapsed = performance.now() - t0

    expect(snap.available).toBe(false) // fail-closed（绝不 fail-open）
    expect(elapsed).toBeLessThanOrEqual(M7_BRIDGE_DEAD_BUDGET_MS)
    expect(bridge.requestCount()).toBe(CHILD_COUNT) // 52 条并发真发出（Promise.all 证据）
    console.log(
      `[6a-6绿·悬挂] 52 非终态真 HTTP 悬挂：求值=${elapsed.toFixed(0)}ms(≤${M7_BRIDGE_DEAD_BUDGET_MS}) ` +
        `fail-closed 请求数=${bridge.requestCount()} | G-3b 互证基线=1003ms（同量级判定）`
    )
  }, 30000)

  it('绿·桥死连接拒绝（端口死亡）：52 非终态 → 快速失败 fail-closed ≤1.5s（本机拒绝延迟实测）', async () => {
    const bridge = await startBridge('dead', 'running')
    bridges.push(bridge)
    // 单条连接拒绝底噪实测（RC-3 的 2.05s 为 cherry 桥目标端口形态；本 harness
    // 为 127.0.0.1 直联，拒绝延迟是本平台真值——差异登记报告）
    const tRef = performance.now()
    await httpQueryChildStatus(bridge.port, 'refuse-probe')
    const refuseMs = performance.now() - tRef

    const source = createRepairedGateSource(buildRows(CHILD_COUNT), (id) =>
      httpQueryChildStatus(bridge.port, id)
    )
    const t0 = performance.now()
    const snap = await source()
    const elapsed = performance.now() - t0

    expect(snap.available).toBe(false)
    expect(elapsed).toBeLessThanOrEqual(M7_BRIDGE_DEAD_BUDGET_MS)
    console.log(
      `[6a-6绿·拒绝] 单条连接拒绝底噪=${refuseMs.toFixed(1)}ms（RC-3 记录 cherry 桥形态 2.05s）；` +
        `52 非终态并发求值=${elapsed.toFixed(0)}ms(≤${M7_BRIDGE_DEAD_BUDGET_MS}) fail-closed`
    )
  }, 30000)

  it('绿·52 终态并发：首次求真查并发（尾延迟）→ 二次求值备忘命中零网络请求（对标 second=0ms）', async () => {
    const bridge = await startBridge('live', TERMINAL_STATUS)
    bridges.push(bridge)
    const source = createRepairedGateSource(buildRows(CHILD_COUNT), (id) =>
      httpQueryChildStatus(bridge.port, id)
    )

    const t0 = performance.now()
    const first = await source()
    const firstMs = performance.now() - t0
    expect(first).toEqual({ available: true, sessions: [] })
    expect(bridge.requestCount()).toBe(CHILD_COUNT)
    // 尾延迟量级：串行 Σ = 52×(5ms+HTTP 开销)，并发应 ≪ Σ（实测打印）
    const serialLowerBoundMs = CHILD_COUNT * 5
    expect(firstMs).toBeLessThan(serialLowerBoundMs)

    const t1 = performance.now()
    const second = await source()
    const secondMs = performance.now() - t1
    expect(second).toEqual({ available: true, sessions: [] })
    expect(bridge.requestCount()).toBe(CHILD_COUNT) // 零新增网络查询（备忘命中）
    expect(secondMs).toBeLessThanOrEqual(M7_BRIDGE_LIVE_BUDGET_MS)
    console.log(
      `[6a-6绿·52终态] first=${firstMs.toFixed(0)}ms（并发尾延迟，串行下界=${serialLowerBoundMs}ms）` +
        ` second=${secondMs.toFixed(1)}ms(≤${M7_BRIDGE_LIVE_BUDGET_MS}) 请求数恒=${bridge.requestCount()} ` +
        `| G-3b 互证基线 first=14ms second=0ms`
    )
  }, 30000)

  it('红·悬挂形态旧串行无截断算法：3s 窗口内不 settle（悬挂实证，危害模式在案）', async () => {
    const bridge = await startBridge('hang', TERMINAL_STATUS)
    bridges.push(bridge)
    const t0 = performance.now()
    const verdict = await Promise.race([
      legacySerialQuery(RED_SERIAL_N, (id) => httpQueryChildStatus(bridge.port, id)).then(() => 'settled'),
      sleep(3000).then(() => 'timeout')
    ])
    const elapsed = performance.now() - t0
    // 红：旧算法在 3s 窗口内未收敛（悬挂 = 永久等待；生产 106.3s 的形态根源）
    expect(verdict).toBe('timeout')
    console.log(
      `[6a-6红·悬挂串行] 旧算法 ${RED_SERIAL_N} 条悬挂查询 3000ms 窗口不 settle（elapsed=${elapsed.toFixed(0)}ms）` +
        `——无超时截断时悬挂=永久等待（G-3b 红锚 107019ms 的模块9 真 HTTP 复现）`
    )
  }, 30000)

  it('红·桥慢旧串行 vs 并发：N 条 300ms/条 → 串行 = Σ 形态 vs 修复后并发 = 尾延迟（G-3b 桥慢格对照）', async () => {
    // 设计说明：本机 127.0.0.1 连接拒绝实测 27ms/条（run1 绿·拒绝臂），快速失败
    // 的 Σ 形态被测量噪声淹没（拒绝太快，单条探测方差 > 串行稳态差）——故 Σ vs
    // 尾延迟的形态对照改用**桥慢档**（300ms/条确定性延迟应答，对应 G-3b 桥慢
    // 800ms/条格的缩比复现；延迟由 server setTimeout 保证，零测量噪声）。
    const SLOW_MS = 300
    const bridge = await startBridge('live', 'running', SLOW_MS)
    bridges.push(bridge)

    // 红：旧串行 N×300ms = Σ
    const t0 = performance.now()
    await legacySerialQuery(RED_SERIAL_N, (id) => httpQueryChildStatus(bridge.port, id))
    const serialMs = performance.now() - t0
    expect(serialMs).toBeGreaterThanOrEqual(RED_SERIAL_N * SLOW_MS * 0.9)

    // 绿对照：修复后并发（同桥同延迟）= 尾延迟量级（≈300ms，非 Σ）
    const source = createRepairedGateSource(buildRows(RED_SERIAL_N), (id) =>
      httpQueryChildStatus(bridge.port, id)
    )
    const t1 = performance.now()
    const snap = await source()
    const concurrentMs = performance.now() - t1
    expect(snap.available).toBe(true) // running 非终态 → 入快照（桥活可得证）
    expect(concurrentMs).toBeLessThan(serialMs / 2) // 尾延迟 ≪ Σ（一半即确定性分离）
    console.log(
      `[6a-6红绿·桥慢] ${RED_SERIAL_N} 条 × ${SLOW_MS}ms：串行=${serialMs.toFixed(0)}ms（Σ 形态）vs ` +
        `并发=${concurrentMs.toFixed(0)}ms（尾延迟） | G-3b 桥慢格：41.6s → 811ms` +
        `${process.env.G6A_GATE_FULL === '1' ? '（全量 52 档）' : '（全量 52 档跑法：G6A_GATE_FULL=1）'}`
    )
  }, 120_000)
})
