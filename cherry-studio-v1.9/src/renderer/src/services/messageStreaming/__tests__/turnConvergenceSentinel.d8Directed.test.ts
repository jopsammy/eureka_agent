// F702 面-D / D8：收敛哨兵定向化（GREEN 正向 + RED 反事实两跑制）。
//
// 判据（face-checklist §二 D8 / face-topology §三 D8）：
//   ① 哨兵单会话定向：D_div/D_self 用 `GET /api/session/{sid}/state`（1 query），不再每 5s 全表 busy；
//   ② 成本：N 无关常数 1 query / 亚 KB（远 < N=103 全表 4842B）；字节/请求计数可观测（probeStats）；
//   ③ 四类 busy 语义：running/stopping=busy、idle/terminal=非 busy、404=非 busy、unavailable/形状漂移=无判据；
//   ④ 无假终态：核 busy / 无判据 ⇒ 不结算；核 idle 且静默 ⇒ 正常收敛（等价既有语义）。
//
// 跑法：
//   GREEN（默认全跑）：vitest run --project renderer <本文件>
//   RED（反事实，期望 AssertionError）：$env:F702_D8_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
//
// 窗口常量全部经注入 now() 手动时钟驱动——无真实等待、无 tick 计数依赖。
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  __disposeAllTurnSentinelsForTest,
  __setTurnSentinelTestConfigForTest,
  probeKernelSessionBusyFromBridge,
  TurnConvergenceSentinel,
  TURN_SENTINEL_CONSTANTS,
  type KernelBusyProbeResult,
  type KernelSessionBusyProbeResult,
  type TurnConvergenceReason,
  type TurnSentinelOptions
} from '../turnConvergenceSentinel'

const RED_RUN = typeof process !== 'undefined' && process.env?.F702_D8_REDFIRST === '1'

let clock = 0
const now = () => clock

const FULL_TABLE_N103_BYTES = 4842 // C1 实测：全表 /api/session/status @N=103

/** 真实形态 V2 SessionStateView（bridge `_handle_native_session_state` → `{data: view}`）。 */
const makeView = (state: string, extra: Record<string, unknown> = {}) => ({
  schema_version: '1.1.0',
  session_id: 'ses_round1',
  state_seq: 42,
  run_start_seq: 40,
  state,
  active: state === 'running' || state === 'stopping',
  active_executor:
    state === 'running'
      ? {
          shard_id: 'shard-1',
          pid: 1234,
          lease_id: 'lease-1',
          fencing_token: 1,
          lease_expires_at: '2026-11-26T00:00:09Z'
        }
      : null,
  last_event_seq: 42,
  last_event_id: 'evt_42',
  terminal: {
    schema_version: '1.1.0',
    session_id: 'ses_round1',
    status: state === 'terminal' ? 'confirmed' : 'none',
    confirmed: state === 'terminal',
    integrity: state === 'terminal' ? 'verified' : 'unverified',
    reason: null,
    accepted_at: null,
    confirmed_at: null,
    terminal_event_id: null,
    seq: 0,
    transaction_id: null
  },
  terminal_confirmed: state === 'terminal',
  accepted_at: '2026-11-26T00:00:01Z',
  confirmed_at: state === 'terminal' ? '2026-11-26T00:00:05Z' : null,
  fencing_token: 1,
  lease_valid: state === 'running',
  unavailable_reason: state === 'unavailable' ? 'kernel_not_ready' : null,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-26T00:00:06Z',
  ...extra
})

interface FetchCall {
  url: string
}

/** 构造 res：优先 text()（探针按 text 计字节），保留 json() 供其它路径。 */
const makeRes = (status: number, payload: unknown) => ({
  status,
  ok: status >= 200 && status < 300,
  text: async () => JSON.stringify(payload),
  json: async () => payload
})

const makeFetch =
  (handler: (url: string) => { status: number; payload: unknown }, calls: FetchCall[]) =>
  async (url: string) => {
    calls.push({ url })
    const { status, payload } = handler(url)
    return makeRes(status, payload)
  }

interface Harness {
  sentinel: TurnConvergenceSentinel
  events: TurnConvergenceReason[]
  setActive: (v: boolean) => void
  directedCalls: number
  fullTableCalls: number
  setDirected: (r: KernelSessionBusyProbeResult) => void
  setFullTable: (r: KernelBusyProbeResult) => void
}

const makeHarness = (
  overrides: Partial<TurnSentinelOptions> = {},
  opts: { withDirected?: boolean; withFullTable?: boolean } = {}
): Harness => {
  const events: TurnConvergenceReason[] = []
  let active = true
  let directed: KernelSessionBusyProbeResult = { reachable: true, busy: false }
  let fullTable: KernelBusyProbeResult = { reachable: true, busyIds: [] }
  const h: Harness = {
    sentinel: null as unknown as TurnConvergenceSentinel,
    events,
    setActive: (v) => {
      active = v
    },
    directedCalls: 0,
    fullTableCalls: 0,
    setDirected: (r) => {
      directed = r
    },
    setFullTable: (r) => {
      fullTable = r
    }
  }
  const base: TurnSentinelOptions = {
    isMessageActive: () => active,
    kernelSessionId: () => 'ses_round1',
    bridgeBaseUrl: () => 'http://127.0.0.1:8770',
    onConverge: (reason) => events.push(reason),
    now
  }
  if (opts.withDirected !== false) {
    base.probeSessionBusy = async () => {
      h.directedCalls += 1
      return directed
    }
  }
  if (opts.withFullTable) {
    base.probeKernel = async () => {
      h.fullTableCalls += 1
      return fullTable
    }
  }
  h.sentinel = new TurnConvergenceSentinel({ ...base, ...overrides })
  return h
}

beforeEach(() => {
  clock = 0
  __setTurnSentinelTestConfigForTest({})
})

afterEach(() => {
  __disposeAllTurnSentinelsForTest()
  __setTurnSentinelTestConfigForTest(null)
})

// ---------------------------------------------------------------------------
// ① 定向探针：命中 /state（非 /session/status）、1 query、字节计数
// ---------------------------------------------------------------------------
describe('D8 定向探针 probeKernelSessionBusyFromBridge', () => {
  it('G-命中 /state 且 1 query（非 /session/status 全表）', async () => {
    const calls: FetchCall[] = []
    const fetchFn = makeFetch(() => ({ status: 200, payload: { data: makeView('running') } }), calls)
    const r = await probeKernelSessionBusyFromBridge('http://127.0.0.1:8770', 'ses_round1', fetchFn as unknown as typeof fetch)
    expect(calls).toHaveLength(1)
    expect(calls[0].url).toBe('http://127.0.0.1:8770/api/session/ses_round1/state')
    expect(calls.some((c) => c.url.includes('/api/session/status'))).toBe(false)
    expect(r).toMatchObject({ reachable: true, busy: true })
  })

  it('G-字节计数：单会话 V2 视图为亚 KB 常数且严格 < 全表 N=103（4842B）；与 N 无关 = 1 query', async () => {
    const calls: FetchCall[] = []
    const fetchFn = makeFetch(() => ({ status: 200, payload: { data: makeView('running') } }), calls)
    const r = await probeKernelSessionBusyFromBridge('http://127.0.0.1:8770', 'ses_round1', fetchFn as unknown as typeof fetch)
    expect(typeof r.bytes).toBe('number')
    // 请求计数与 N 无关（无论核有 10 个还是 103 个会话，本探针恒 1 query）。
    expect(calls).toHaveLength(1)
    // 亚 KB 常数（远小于全表 N=103 的 4842B）。
    expect(r.bytes as number).toBeGreaterThan(0)
    expect(r.bytes as number).toBeLessThan(2048)
    expect(r.bytes as number).toBeLessThan(FULL_TABLE_N103_BYTES)
  })
})

// ---------------------------------------------------------------------------
// ② 四类 busy 语义（逐条对表）
// ---------------------------------------------------------------------------
describe('D8 四类 busy 语义（逐条对表）', () => {
  const run = async (status: number, payload: unknown) => {
    const calls: FetchCall[] = []
    const fetchFn = makeFetch(() => ({ status, payload }), calls)
    return probeKernelSessionBusyFromBridge('http://127.0.0.1:8770', 'ses_round1', fetchFn as unknown as typeof fetch)
  }

  it('running ⇒ busy', async () => {
    await expect(run(200, { data: makeView('running') })).resolves.toMatchObject({ reachable: true, busy: true })
  })

  it('stopping ⇒ busy（wind-down 仍有 executor，防假终态）', async () => {
    await expect(run(200, { data: makeView('stopping') })).resolves.toMatchObject({ reachable: true, busy: true })
  })

  it('idle ⇒ 非 busy', async () => {
    await expect(run(200, { data: makeView('idle') })).resolves.toMatchObject({ reachable: true, busy: false })
  })

  it('terminal ⇒ 非 busy（核已收口）', async () => {
    await expect(run(200, { data: makeView('terminal') })).resolves.toMatchObject({ reachable: true, busy: false })
  })

  it('404（会话缺席）⇒ reachable 且非 busy（等价全表「不在状态表」识别信号）', async () => {
    await expect(run(404, { error: { code: 'EUREKA_SESSION_NOT_FOUND' } })).resolves.toMatchObject({
      reachable: true,
      busy: false
    })
  })

  it('unavailable ⇒ 无判据（reachable=false，fail-closed，不得当 idle）', async () => {
    await expect(run(200, { data: makeView('unavailable') })).resolves.toMatchObject({ reachable: false, busy: false })
  })

  it('非 2xx（503/502/504）⇒ 无判据 reachable=false', async () => {
    for (const status of [500, 502, 503, 504]) {
      await expect(run(status, { error: { code: 'X' } })).resolves.toMatchObject({ reachable: false, busy: false })
    }
  })

  it('形状漂移（非 object / 缺 state / 未知 state / 空体）⇒ 无判据 reachable=false', async () => {
    await expect(run(200, { data: 'not-an-object' })).resolves.toMatchObject({ reachable: false, busy: false })
    await expect(run(200, { data: { active: true } })).resolves.toMatchObject({ reachable: false, busy: false })
    await expect(run(200, { data: { state: 'weird' } })).resolves.toMatchObject({ reachable: false, busy: false })
    await expect(run(200, { data: null })).resolves.toMatchObject({ reachable: false, busy: false })
  })

  it('网络异常/超时 ⇒ 无判据 reachable=false', async () => {
    const reject = async () => {
      throw new Error('ECONNREFUSED')
    }
    await expect(
      probeKernelSessionBusyFromBridge('http://x', 'ses_round1', reject as unknown as typeof fetch)
    ).resolves.toMatchObject({ reachable: false, busy: false })
  })
})

// ---------------------------------------------------------------------------
// ③ 哨兵路由：定向优先（默认不再全表）、回退与成本记录
// ---------------------------------------------------------------------------
describe('D8 哨兵路由与成本', () => {
  it('G-定向优先：同带定向 + 全表 hook 时只走定向（全表 0 次）；probeStats.directed=1 / fullTable=0', async () => {
    const h = makeHarness({}, { withDirected: true, withFullTable: true })
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setDirected({ reachable: true, busy: true }) // busy ⇒ 不收敛，保证走完一拍探针
    clock = 20_000
    await h.sentinel.tick()
    expect(h.directedCalls).toBe(1)
    expect(h.fullTableCalls).toBe(0)
    expect(h.sentinel.probeStats).toMatchObject({ directed: 1, fullTable: 0 })
  })

  it('G-默认路径 = 定向（无注入 hook）：请求 `/state`，不请求 `/session/status`', async () => {
    const calls: FetchCall[] = []
    const origFetch = globalThis.fetch
    globalThis.fetch = makeFetch(() => ({ status: 200, payload: { data: makeView('running') } }), calls) as unknown as typeof fetch
    try {
      const h = makeHarness({}, { withDirected: false })
      h.setActive(true)
      clock = 5_000
      h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
      clock = 20_000
      await h.sentinel.tick() // running ⇒ busy ⇒ 不收敛
      expect(calls.length).toBe(1)
      expect(calls[0].url).toBe('http://127.0.0.1:8770/api/session/ses_round1/state')
      expect(calls.some((c) => c.url.includes('/api/session/status'))).toBe(false)
      expect(h.sentinel.probeStats.directed).toBe(1)
      expect(h.sentinel.probeStats.fullTable).toBe(0)
    } finally {
      globalThis.fetch = origFetch
    }
  })

  it('G-回退成本记录：缺 kernelSessionId ⇒ 全表路径（probeStats.fullTable 增长）且 D_div/D_self 不触发', async () => {
    const h = makeHarness({ kernelSessionId: () => undefined }, { withDirected: false, withFullTable: true })
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setFullTable({ reachable: true, busyIds: ['ses_round1'] })
    clock = 120_000
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.fullTableCalls).toBe(1)
    expect(h.sentinel.probeStats).toMatchObject({ directed: 0, fullTable: 1 })
    expect(h.events).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// ④ 无假终态（核心）：busy / 无判据 ⇒ 不结算；idle 且静默 ⇒ 正常收敛
// ---------------------------------------------------------------------------
describe('D8 无假终态', () => {
  it('G-核 busy（running）+ 静默 ≥15s ⇒ D_div 不结算（busy 抑制）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setDirected({ reachable: true, busy: true })
    clock = 120_000
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-核 busy（running）+ 重连 + 静默 ≥15s ⇒ D_self 不结算（busy 抑制）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    // 持续断（连续 2 拍不可达 ⇒ 确认级）
    h.setDirected({ reachable: false, busy: false })
    clock = 16_000
    await h.sentinel.tick()
    clock = 21_000
    await h.sentinel.tick()
    // 恢复拍：核仍 busy
    h.setDirected({ reachable: true, busy: true })
    clock = 26_000
    await h.sentinel.tick()
    clock = 41_000
    expect(await h.sentinel.tick(), 'busy ⇒ D_self 不得收敛').toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-核 unavailable（无判据）+ 静默 ⇒ 不结算（fail-closed，不制造假终态）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setDirected({ reachable: false, busy: false })
    clock = 120_000
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-核 idle（非 busy）+ 静默 ≥15s ⇒ 正常 D_div 收敛（等价既有语义）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setDirected({ reachable: true, busy: false })
    clock = 20_000
    expect(await h.sentinel.tick()).toBe('D_div')
    expect(h.events).toEqual(['D_div'])
  })

  it('G-核 terminal（非 busy）+ 静默 ⇒ D_div 收敛（核已收口而渲染未收敛）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setDirected({ reachable: true, busy: false })
    clock = 20_000
    expect(await h.sentinel.tick()).toBe('D_div')
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望 AssertionError）——证明上述 GREEN 判据非恒真。
// 跑法：$env:F702_D8_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-FIRST 1：断言定向探针「命中 /session/status 全表」——实为 /state ⇒ 必失败', async () => {
    const calls: FetchCall[] = []
    const fetchFn = makeFetch(() => ({ status: 200, payload: { data: makeView('running') } }), calls)
    await probeKernelSessionBusyFromBridge('http://127.0.0.1:8770', 'ses_round1', fetchFn as unknown as typeof fetch)
    expect(calls[0].url, '反事实：定向探针实为 /state，此处断言 /status 应失败').toBe(
      'http://127.0.0.1:8770/api/session/status'
    )
  })

  it('RED-FIRST 2：断言请求数 = 103（全表 N）——实为 1 ⇒ 必失败', async () => {
    const calls: FetchCall[] = []
    const fetchFn = makeFetch(() => ({ status: 200, payload: { data: makeView('running') } }), calls)
    await probeKernelSessionBusyFromBridge('http://127.0.0.1:8770', 'ses_round1', fetchFn as unknown as typeof fetch)
    expect(calls.length, '反事实：定向恒 1 query，此处断言 103 应失败').toBe(103)
  })

  it('RED-FIRST 3：核 busy + 静默断言「收敛」——实为不收敛 ⇒ 必失败（无假终态判据非恒真）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setDirected({ reachable: true, busy: true })
    clock = 30_000
    await h.sentinel.tick()
    expect(h.events, '反事实：核 busy 不得收敛，此处断言收敛应失败').toEqual(['D_div'])
  })

  it('RED-FIRST 4：断言 unavailable「可达」——实为无判据 reachable=false ⇒ 必失败', async () => {
    const calls: FetchCall[] = []
    const fetchFn = makeFetch(() => ({ status: 200, payload: { data: makeView('unavailable') } }), calls)
    const r = await probeKernelSessionBusyFromBridge('http://127.0.0.1:8770', 'ses_round1', fetchFn as unknown as typeof fetch)
    expect(r.reachable, '反事实：unavailable 应 fail-closed，此处断言可达应失败').toBe(true)
  })
})

// 参考：TURN_SENTINEL_CONSTANTS 用于阈值复算可见性（DIV/SELF 窗口常量）。
void TURN_SENTINEL_CONSTANTS
