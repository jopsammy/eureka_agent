/**
 * F14d/SB8·F-1·批3'(D8)——黑盒探针桥口**运行期参数化**（probes 契约 1.2.0）。
 *
 * 对端（popper-sword-coding）= 桥口寻址求值（探针**执行目标**是否随本实例实际桥口）。
 * 红先证（offset≠0 实例，实际桥口 28771）：探针仍硬打契约里写死的 8770（错口）——
 *   ① 契约面无 endpointTemplate（endpoint 为字面 8770）；② 宿主 runtimeParams 被忽略；
 *   ③ 参数不可解析时不 fail-closed（静默打静态口）。
 * 绿：宿主探针层在执行时经 runtimeParams 注入本实例实际桥口（sidecar 权威）→ 打 28771；
 *   参数不可解析 → not_instrumented → UNKNOWN（fail-closed，绝不静默回落静态口）。
 *
 * 证据落盘 = .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59_f1/batch3p/。
 */
import { describe, expect, it } from 'vitest'

import { CHAIN_SEGMENTS, PROBES } from '../../shared/probesRegistry'
import { BlackboxOrchestrator } from '../index'
import type { BlackboxHost, EnabledContext, ProbeExecutors, ProbeOutcome, SessionRingSource } from '../index'

const T = 1_789_720_000_000
/** offset≠0 实例（如 dev-10 / self-iteration-20000）的真实桥口 base（sidecar 权威）。 */
const BRIDGE_BASE_OFFSET = 'http://127.0.0.1:28771'
/** 契约里曾经写死的静态口（错口；不得再被用作寻址目标）。 */
const HARDCODED = ':8770'

function makeHost(opts: { runtimeParams?: (source: string) => string | null; recorded?: string[] }): BlackboxHost {
  const recorded = opts.recorded ?? []
  const enabled: EnabledContext = { mode: 'dev', watcherHostEnabled: true, implemented: true }
  const executors: ProbeExecutors = {
    async http(endpoint) {
      recorded.push(endpoint)
      return { ok: true, latencyMs: 12, data: {}, status: 200 }
    },
    async tcp() {
      return { ok: true, latencyMs: 5 }
    },
    async internal() {
      return { ok: true, latencyMs: 1 }
    }
  }
  const sessions: SessionRingSource = {
    async listSessions() {
      return []
    },
    listActiveKernelSessionIds: () => [],
    childStatus: () => 'idle'
  }
  const host: BlackboxHost = {
    executors,
    enabledContext: () => enabled,
    nowMs: () => T,
    uptimeMs: () => 1_000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    channelAlive: () => true,
    sessions,
    governance: { lockRoot: () => null }
  }
  // 运行期参数解析（1.2.0 新增宿主注入面）——缺省 = 本实例实际桥口（sidecar 权威）。
  const resolver =
    opts.runtimeParams ?? ((source: string) => (source === 'runtime.bridgeActualBase' ? BRIDGE_BASE_OFFSET : null))
  Object.assign(host, { runtimeParams: resolver })
  return host
}

/** BRG 族探针（受桥口参数化影响的六条）与其执行目标特征串。 */
const BRG_FAMILY: ReadonlyArray<{ probeId: string; marker: string }> = [
  { probeId: 'N1', marker: '/healthz' },
  { probeId: 'N2', marker: '/api/blackbox/units' },
  { probeId: 'N3', marker: '/api/blackbox/ledger-tail' },
  { probeId: 'N4', marker: '/api/blackbox/pending' },
  { probeId: 'BRG-HIST-ERRSEM', marker: 'e35-errsem-invalid/message' },
  { probeId: 'BRG-ABORT-ERRSEM', marker: 'e35-errsem-invalid/interrupt' }
]

function endpointFor(recorded: string[], marker: string): string | undefined {
  return recorded.find((e) => e.includes(marker))
}

describe("F-1 批3'(D8) ①：契约面——桥口端点已运行期参数化（endpointTemplate + params）", () => {
  it('版本 1.2.0；BRG 族六探针 endpoint 为 null、endpointTemplate 含 {bridgeBase}、params source=runtime.bridgeActualBase', () => {
    for (const { probeId } of BRG_FAMILY) {
      const p = PROBES.find((x) => x.id === probeId)
      expect(p, `探针 ${probeId} 在册`).toBeDefined()
      expect(p!.endpoint, `${probeId} 静态端点须置 null（模板在场）`).toBeNull()
      expect(p!.endpointTemplate, `${probeId} 须有 endpointTemplate`).toBeTruthy()
      expect(String(p!.endpointTemplate)).toContain('{bridgeBase}')
      expect(String(p!.endpointTemplate)).not.toContain(HARDCODED)
      expect(p!.params?.[0]).toMatchObject({ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true })
    }
  })

  it('链段 BRG 标签不再含写死端口（桥接 8770 → 桥接）', () => {
    const brg = CHAIN_SEGMENTS.find((s) => s.member === 'BRG')
    expect(brg).toBeDefined()
    expect(brg!.label).toBe('桥接')
    expect(brg!.label).not.toContain(HARDCODED)
  })

  it('无任何探针仍以字面 8770 作为静态寻址端点', () => {
    for (const p of PROBES) {
      if (p.endpoint !== null) expect(p.endpoint, `探针 ${p.id} 仍含写死 8770`).not.toContain(HARDCODED)
    }
  })
})

describe("F-1 批3'(D8) ②：绿行为——探针执行目标随本实例实际桥口（offset≠0）", () => {
  it('宿主 runtimeParams 注入实际桥口 28771 → 六条 BRG 探针全部打 28771，无一打 8770', async () => {
    const recorded: string[] = []
    const o = new BlackboxOrchestrator(makeHost({ recorded }))
    o.setPanelOpen(true)
    await o.runChainTier()
    await o.runPanelTier()
    for (const { probeId, marker } of BRG_FAMILY) {
      const ep = endpointFor(recorded, marker)
      expect(ep, `${probeId} 执行目标应被记录`).toBeTruthy()
      expect(ep!.includes(BRIDGE_BASE_OFFSET), `${probeId} 打错口：${ep}`).toBe(true)
      expect(ep!, `${probeId} 仍打 8770`).not.toContain(HARDCODED)
    }
  })
})

describe("F-1 批3'(D8) ③：fail-closed——参数不可解析 → not_instrumented → UNKNOWN（绝不静默回落静态口）", () => {
  it('宿主 runtimeParams 返回 null → BRG 族探针不执行（UNKNOWN），且无任何执行目标', async () => {
    const recorded: string[] = []
    const o = new BlackboxOrchestrator(makeHost({ runtimeParams: () => null, recorded }))
    o.setPanelOpen(true)
    await o.runChainTier()
    await o.runPanelTier()
    // 无任何 BRG 族执行目标（未静默回落 8770）
    expect(recorded.some((e) => e.includes(HARDCODED))).toBe(false)
    for (const { probeId } of BRG_FAMILY) {
      const r = o.resultOf(probeId)
      expect(r, `${probeId} 应有结果项`).not.toBeNull()
      expect(r!.state, `${probeId} 参数不可解析须 UNKNOWN`).toBe('UNKNOWN')
    }
  })
})
