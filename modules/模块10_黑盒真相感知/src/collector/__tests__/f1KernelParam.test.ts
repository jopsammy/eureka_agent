/**
 * 问题2（KRL-HEALTH 写死旧核 4096 → 永远核不明）修复——黑盒核口**运行期参数化**（probes 契约 1.3.0）。
 *
 * 对端（popper-sword-coding）= 核口寻址求值（KRL-HEALTH 探针执行目标是否随本实例实际核 base）。
 * 红先证：KRL-HEALTH 静态 endpoint 写死 `GET http://127.0.0.1:4096/api/health`——
 *   ① 契约面无 endpointTemplate（endpoint 为字面 4096）；② 宿主 runtimeParams 被忽略；
 *   ③ 参数不可解析时不 fail-closed（静默打静态 4096）。
 * 绿：宿主探针层在执行时经 runtimeParams 注入本实例实际核 base（sidecar.kernelBaseUrl 权威）→ 打 23336；
 *   参数不可解析 → not_instrumented → UNKNOWN（fail-closed，绝不静默回落静态 4096）。
 *
 * 变更档 = .trae/documents/20261201_模块10_核探针运行期参数化.md。
 */
import { describe, expect, it } from 'vitest'

import { CHAIN_SEGMENTS, PROBES, resolveEndpointTemplate } from '../../shared/probesRegistry'
import { BlackboxOrchestrator } from '../index'
import type { BlackboxHost, EnabledContext, ProbeExecutors, SessionRingSource } from '../index'

const T = 1_789_720_000_000
/** 本实例实际核 base（sidecar.kernelBaseUrl 权威；新核 prokaryon 23336）。 */
const KERNEL_BASE = 'http://127.0.0.1:23336'
/** 契约里曾经写死的旧核静态口（错口；不得再被用作寻址目标）。 */
const HARDCODED = ':4096'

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
  // 运行期参数解析（1.3.0 新增宿主注入面）——缺省 = 本实例实际核 base（sidecar 权威）；桥口不解析。
  const resolver =
    opts.runtimeParams ??
    ((source: string) => (source === 'runtime.kernelActualBase' ? KERNEL_BASE : null))
  Object.assign(host, { runtimeParams: resolver })
  return host
}

function healthEndpointOf(recorded: string[]): string | undefined {
  return recorded.find((e) => e.includes('/api/health'))
}

describe('问题2 ①：契约面——核口端点已运行期参数化（endpointTemplate + params）', () => {
  it('KRL-HEALTH endpoint 为 null、endpointTemplate 含 {kernelBase}、params source=runtime.kernelActualBase、不再含 :4096', () => {
    const p = PROBES.find((x) => x.id === 'KRL-HEALTH')
    expect(p, 'KRL-HEALTH 在册').toBeDefined()
    expect(p!.endpoint, 'KRL-HEALTH 静态端点须置 null（模板在场）').toBeNull()
    expect(p!.endpointTemplate, 'KRL-HEALTH 须有 endpointTemplate').toBeTruthy()
    expect(String(p!.endpointTemplate)).toContain('{kernelBase}')
    expect(String(p!.endpointTemplate)).not.toContain(HARDCODED)
    expect(p!.params?.[0]).toMatchObject({ name: 'kernelBase', source: 'runtime.kernelActualBase', required: true })
  })

  it('链段 KRL 标签不再含写死端口（核 4096 → 核）', () => {
    const krl = CHAIN_SEGMENTS.find((s) => s.member === 'KRL')
    expect(krl).toBeDefined()
    expect(krl!.label).toBe('核')
    expect(krl!.label).not.toContain(HARDCODED)
  })

  it('无任何探针仍以字面 :4096 作为静态寻址端点', () => {
    for (const p of PROBES) {
      if (p.endpoint !== null) expect(p.endpoint, `探针 ${p.id} 仍含写死 4096`).not.toContain(HARDCODED)
    }
  })

  it('resolveEndpointTemplate 对 KRL-HEALTH 模板 + kernelBase=23336 解析出含 :23336 的端点（不含 :4096）', () => {
    const p = PROBES.find((x) => x.id === 'KRL-HEALTH')!
    const resolved = resolveEndpointTemplate(String(p.endpointTemplate), { kernelBase: KERNEL_BASE })
    expect(resolved).toBe('GET http://127.0.0.1:23336/api/health')
    expect(resolved).toContain(':23336')
    expect(resolved).not.toContain(HARDCODED)
  })
})

describe('问题2 ②：绿行为——KRL-HEALTH 执行目标随本实例实际核 base', () => {
  it('宿主 runtimeParams 注入实际核 base 23336 → KRL-HEALTH 打 23336，不打 4096', async () => {
    const recorded: string[] = []
    const o = new BlackboxOrchestrator(makeHost({ recorded }))
    await o.runChainTier()
    const ep = healthEndpointOf(recorded)
    expect(ep, 'KRL-HEALTH 执行目标应被记录').toBeTruthy()
    expect(ep!.includes(KERNEL_BASE), `KRL-HEALTH 打错口：${ep}`).toBe(true)
    expect(ep!, 'KRL-HEALTH 仍打 4096').not.toContain(HARDCODED)
  })
})

describe('问题2 ③：fail-closed——参数不可解析 → not_instrumented → UNKNOWN（绝不静默回落静态口）', () => {
  it('宿主 runtimeParams 返回 null → KRL-HEALTH 不执行（UNKNOWN），且无 :4096 执行目标', async () => {
    const recorded: string[] = []
    const o = new BlackboxOrchestrator(makeHost({ runtimeParams: () => null, recorded }))
    await o.runChainTier()
    expect(recorded.some((e) => e.includes(HARDCODED))).toBe(false)
    const r = o.resultOf('KRL-HEALTH')
    expect(r, 'KRL-HEALTH 应有结果项').not.toBeNull()
    expect(r!.state, 'KRL-HEALTH 参数不可解析须 UNKNOWN').toBe('UNKNOWN')
  })
})
