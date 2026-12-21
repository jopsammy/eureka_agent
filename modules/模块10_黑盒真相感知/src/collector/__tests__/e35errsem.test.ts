/**
 * E35 P2-C 端点探活扩面——静态错误语义探针判读 + 运行期参数化机制（probes 1.1.0）。
 *
 * 对端（popper-sword-coding）= 探针判读机制：错误语义分支（无效 id → 502/504 fail-closed
 * vs 200-空 fail-open，D-T9B-1 面）是否被正确判读。红先证反事实（I8）：
 * - RED：1.1.0 前探针族缺席（find undefined）、expectStatus 判读分支缺席（502 → 走 http_5xx
 *   未声明 → UNKNOWN，而非 ACTIVE）、resolveEndpointTemplate 未导出（typeof ≠ function）；
 * - GREEN：502/504 → ACTIVE（分支确证存活）、200（executor ok 路径）→ FAILED（fail-open
 *   形态被判读——判别力反事实）、tcp_refused → FAILED、500/404（∉ expectStatus）→ UNKNOWN。
 *
 * 五态零回归结构性保证：verdictRuleSet 冻结六条不动；既有 9 探针 expectStatus 全缺省 →
 * 判读路径与 1.0.3 逐字相同（「旧消费者降级」组全量断言）。
 */
import { describe, expect, it } from 'vitest'

import * as Registry from '../../shared/probesRegistry'
import { PROBES } from '../../shared/probesRegistry'
import { BlackboxOrchestrator, verdictOf } from '../index'
import type { BlackboxHost, EnabledContext, ProbeExecutors, ProbeOutcome, SessionRingSource } from '../index'

const NOW = 1_789_720_000_000

function makeHost(overrides: {
  httpScript?: Record<string, ProbeOutcome>
  enabled?: Partial<EnabledContext>
}): BlackboxHost {
  const enabled: EnabledContext = {
    mode: 'dev',
    watcherHostEnabled: true,
    implemented: overrides.enabled?.implemented ?? true,
    ...overrides.enabled
  }
  const executors: ProbeExecutors = {
    async http(endpoint) {
      return overrides.httpScript?.[endpoint] ?? { ok: true, latencyMs: 12, status: 200 }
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
    childStatus: () => 'unknown'
  }
  return {
    executors,
    enabledContext: () => enabled,
    nowMs: () => NOW,
    uptimeMs: () => 1_000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    runtimeParams: (source: string) => (source === 'runtime.bridgeActualBase' ? 'http://127.0.0.1:8770' : null),
    channelAlive: () => true,
    sessions,
    governance: { lockRoot: () => null }
  }
}

const HIST_EP = 'GET http://127.0.0.1:8770/api/session/e35-errsem-invalid/message'
const ABORT_EP = 'POST http://127.0.0.1:8770/api/session/e35-errsem-invalid/interrupt'
// 1.2.0〔F-1〕：两条错误语义探针亦桥口参数化——静态 endpoint 为 null，模板承载路径。
const HIST_TPL = 'GET {bridgeBase}/api/session/e35-errsem-invalid/message'
const ABORT_TPL = 'POST {bridgeBase}/api/session/e35-errsem-invalid/interrupt'

// ------------------------------------------------- ① 契约面：新探针在册且钉死

describe('E35 ①：两条静态错误语义探针在册（BRG-HIST-ERRSEM / BRG-ABORT-ERRSEM）', () => {
  it('REGISTRY_VERSION = 1.4.0（1.3.0 核口参数化 → 1.4.0 HSG-HEALTH / CUI-PRODUCER 两条非链探针 MINOR）', () => {
    expect(Registry.REGISTRY_VERSION).toBe('1.4.0')
  })

  it('探针数 = 13（既有 11 条零删改 + 新增 2 条：HSG-HEALTH / CUI-PRODUCER）', () => {
    expect(PROBES.length).toBe(13)
    const ids = PROBES.map((p) => p.id)
    expect(ids).toContain('BRG-HIST-ERRSEM')
    expect(ids).toContain('BRG-ABORT-ERRSEM')
    // 既有九条全部在册（零删除）
    for (const id of ['N1', 'N2', 'N3', 'N4', 'N5', 'N6', 'N7', 'KRL-HEALTH', 'WCH-HEARTBEAT']) {
      expect(ids).toContain(id)
    }
  })

  it('BRG-HIST-ERRSEM 逐字段钉死（历史端点 · 无效 id 哨兵 · expectStatus [502,504] · 1.2.0 桥口参数化）', () => {
    const e = PROBES.find((p) => p.id === 'BRG-HIST-ERRSEM')
    expect(e).toBeDefined()
    expect(e!.endpoint).toBeNull()
    expect(e!.endpointTemplate).toBe(HIST_TPL)
    expect(e!.params?.[0]).toMatchObject({ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true })
    expect(e!.kind).toBe('http')
    expect(e!.timeoutMs).toBe(300)
    expect(e!.enabledWhen).toBe('implemented===true')
    expect(e!.T_idle_ms).toBeNull()
    expect(e!.phase).toBeNull()
    expect(e!.chainSegment).toBeNull()
    expect(e!.verdictRules).toEqual(['tcp_refused', 'tcp_timeout', 'probe_self_failure'])
    expect(e!.cadenceTier).toBe(3)
    expect(e!.expectStatus).toEqual([502, 504])
  })

  it('BRG-ABORT-ERRSEM 逐字段钉死（abort 端点 · POST · 同语义 · 1.2.0 桥口参数化）', () => {
    const e = PROBES.find((p) => p.id === 'BRG-ABORT-ERRSEM')
    expect(e).toBeDefined()
    expect(e!.endpoint).toBeNull()
    expect(e!.endpointTemplate).toBe(ABORT_TPL)
    expect(e!.params?.[0]).toMatchObject({ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true })
    expect(e!.kind).toBe('http')
    expect(e!.verdictRules).toEqual(['tcp_refused', 'tcp_timeout', 'probe_self_failure'])
    expect(e!.expectStatus).toEqual([502, 504])
    expect(e!.cadenceTier).toBe(3)
  })

  it('哨兵 id 处于核 ses_* 命名空间之外（永不撞真实会话 → 无效 id 语义稳定）', () => {
    for (const id of ['BRG-HIST-ERRSEM', 'BRG-ABORT-ERRSEM']) {
      const tpl = PROBES.find((p) => p.id === id)!.endpointTemplate ?? ''
      expect(tpl).toContain('e35-errsem-invalid')
      expect(tpl).not.toMatch(/\/ses_/)
    }
  })

  it('不变量：expectStatus 在场 ⇒ verdictRules 不含 http_5xx（全量探针，防双口径冲突；逆命题不设——无 expectStatus 的探针可含 http_5xx）', () => {
    for (const p of PROBES) {
      const hasExpect = Array.isArray(p.expectStatus) && p.expectStatus.length > 0
      if (hasExpect) {
        expect(p.verdictRules.includes('http_5xx'), `探针 ${p.id} expectStatus 与 http_5xx 双口径冲突`).toBe(false)
      }
    }
  })
})

// ------------------------------------------------- ② 判读面：错误语义分支

describe('E35 ②：expectStatus 判读（错误语义分支——502/504 vs 200-空）', () => {
  const hist = PROBES.find((p) => p.id === 'BRG-HIST-ERRSEM')!
  const n1 = PROBES.find((p) => p.id === 'N1')!

  it('502（无效 id · 核不可达/会话未知 fail-closed）→ ACTIVE（分支确证存活）', () => {
    const outcome: ProbeOutcome = { ok: false, observation: 'http_5xx', latencyMs: 30, status: 502, reason: 'http_502' }
    expect(verdictOf(hist, outcome, null, NOW)).toBe('ACTIVE')
  })

  it('504（核超时 fail-closed）→ ACTIVE', () => {
    const outcome: ProbeOutcome = { ok: false, observation: 'http_5xx', latencyMs: 30, status: 504, reason: 'http_504' }
    expect(verdictOf(hist, outcome, null, NOW)).toBe('ACTIVE')
  })

  it('200（executor ok 路径 = 200-空/静默成功形态）→ FAILED（D-T9B-1 fail-open 复辟信号——判别力反事实）', () => {
    const outcome: ProbeOutcome = { ok: true, latencyMs: 30, data: { data: [] }, status: 200 }
    expect(verdictOf(hist, outcome, null, NOW)).toBe('FAILED')
  })

  it('tcp_refused（桥死）→ FAILED；tcp_timeout / probe_self_failure → UNKNOWN（机械映射不破）', () => {
    expect(verdictOf(hist, { ok: false, observation: 'tcp_refused', latencyMs: null }, null, NOW)).toBe('FAILED')
    expect(verdictOf(hist, { ok: false, observation: 'tcp_timeout', latencyMs: null }, null, NOW)).toBe('UNKNOWN')
    expect(verdictOf(hist, { ok: false, observation: 'probe_self_failure', latencyMs: null }, null, NOW)).toBe('UNKNOWN')
  })

  it('500（5xx 但 ∉ expectStatus）→ UNKNOWN（http_5xx 未声明 → fail-closed 不猜，不误报 FAILED）', () => {
    const outcome: ProbeOutcome = { ok: false, observation: 'http_5xx', latencyMs: 30, status: 500, reason: 'http_500' }
    expect(verdictOf(hist, outcome, null, NOW)).toBe('UNKNOWN')
  })

  it('404（端点形状漂移）→ UNKNOWN（field_missing 未声明）', () => {
    const outcome: ProbeOutcome = { ok: false, observation: 'field_missing', latencyMs: 30, status: 404, reason: 'http_404' }
    expect(verdictOf(hist, outcome, null, NOW)).toBe('UNKNOWN')
  })

  it('旧消费者降级（零回归）：既有探针 expectStatus 全缺省，判读与 1.0.3 逐字相同', () => {
    for (const p of PROBES) {
      if (p.id === 'BRG-HIST-ERRSEM' || p.id === 'BRG-ABORT-ERRSEM') continue
      expect(p.expectStatus).toBeUndefined()
    }
    // N1 五态判定与既有套件同口径（回归锚：六条冻结映射 + 未声明 fail-closed + T_idle）
    expect(verdictOf(n1, { ok: false, observation: 'http_5xx', latencyMs: 20, status: 500 }, null, NOW)).toBe('FAILED')
    expect(verdictOf(n1, { ok: false, observation: 'tcp_refused', latencyMs: null }, null, NOW)).toBe('FAILED')
    expect(verdictOf(n1, { ok: false, observation: 'tcp_timeout', latencyMs: null }, null, NOW)).toBe('UNKNOWN')
    expect(verdictOf(n1, { ok: true, latencyMs: 12, status: 200 }, null, NOW)).toBe('IDLE')
    expect(verdictOf(n1, { ok: true, latencyMs: 12, status: 200 }, NOW - 5_000, NOW)).toBe('ACTIVE')
  })
})

// ------------------------------------------------- ③ 编排面：调度与 reason 注记

describe('E35 ③：编排接线（tier3 调度 + enabledWhen 闸门 + reason 注记）', () => {
  it('502 实测：runPanelTier 后探针态 ACTIVE，reason 带 expect_status_match，observation 保留原始事实', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          [HIST_EP]: { ok: false, observation: 'http_5xx', latencyMs: 30, status: 502, reason: 'http_502' },
          [ABORT_EP]: { ok: false, observation: 'http_5xx', latencyMs: 30, status: 502, reason: 'http_502' }
        }
      })
    )
    o.setPanelOpen(true)
    await o.runPanelTier()
    const r = o.resultOf('BRG-HIST-ERRSEM')
    expect(r).not.toBeNull()
    expect(r!.state).toBe('ACTIVE')
    expect(r!.observation).toBe('http_5xx')
    expect(String(r!.reason)).toContain('expect_status_match')
  })

  it('200 实测（fail-open 形态）：探针态 FAILED，reason 指明 outside_expectStatus', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          [HIST_EP]: { ok: true, latencyMs: 30, data: { data: [] }, status: 200 },
          [ABORT_EP]: { ok: true, latencyMs: 30, data: { data: [] }, status: 200 }
        }
      })
    )
    o.setPanelOpen(true)
    await o.runPanelTier()
    const r = o.resultOf('BRG-ABORT-ERRSEM')
    expect(r!.state).toBe('FAILED')
    expect(String(r!.reason)).toContain('outside_expectStatus')
  })

  it('enabledWhen 闸门：implemented=false → ABSENT（不执行）', async () => {
    const o = new BlackboxOrchestrator(makeHost({ enabled: { implemented: false } }))
    o.setPanelOpen(true)
    await o.runPanelTier()
    const r = o.resultOf('BRG-HIST-ERRSEM')
    expect(r!.state).toBe('ABSENT')
    expect(r!.enabled).toBe(false)
  })
})

// ------------------------------------------------- ④ 机制面：运行期参数化（契约承载）

describe('E35 ④：运行期参数化探针机制（endpointTemplate + params + fail-closed 解析）', () => {
  it('RUNTIME_PARAMS 顶层节在册（policy/sources/sseDiscipline/staticLimitation 四键）', () => {
    const rp = (Registry as { RUNTIME_PARAMS?: Record<string, unknown> }).RUNTIME_PARAMS
    expect(rp).toBeDefined()
    expect(Object.keys(rp!).sort()).toEqual(['policy', 'sources', 'sseDiscipline', 'staticLimitation'].sort())
    // E33 吸收：SSE 纪律入契约（禁攒缓冲形态；Read timed out = 客户端语义噪声）
    expect(String(rp!.sseDiscipline)).toContain('iter_content')
    // E34 吸收：actualPort 语义入 source 词表（探 API server 禁字面端口）
    expect(String(rp!.sources)).toContain('runtime.apiActualPort')
  })

  it('resolveEndpointTemplate：全参有值 → 绑定产物（回写禁令之外——纯函数无副作用）', () => {
    const fn = (Registry as { resolveEndpointTemplate?: unknown }).resolveEndpointTemplate
    expect(typeof fn).toBe('function')
    const resolve = fn as (t: string, v: Record<string, string>) => string | null
    expect(
      resolve('GET http://127.0.0.1:8770/api/session/{sessionId}/message', { sessionId: 'ses_live_1' })
    ).toBe('GET http://127.0.0.1:8770/api/session/ses_live_1/message')
    expect(resolve('GET http://127.0.0.1:{port}/healthz', { port: '23333' })).toBe('GET http://127.0.0.1:23333/healthz')
  })

  it('resolveEndpointTemplate：任一占位无值 → null（fail-closed：not_instrumented 语义，禁猜测禁伪造）', () => {
    const resolve = (Registry as { resolveEndpointTemplate: (t: string, v: Record<string, string>) => string | null })
      .resolveEndpointTemplate
    expect(resolve('GET http://x/api/session/{sessionId}/message', {})).toBeNull()
    expect(resolve('GET http://x/api/session/{sessionId}/message', { other: '1' })).toBeNull()
  })

  it('resolveEndpointTemplate：无占位模板 → 原样返回', () => {
    const resolve = (Registry as { resolveEndpointTemplate: (t: string, v: Record<string, string>) => string | null })
      .resolveEndpointTemplate
    expect(resolve('GET http://127.0.0.1:8770/healthz', {})).toBe('GET http://127.0.0.1:8770/healthz')
  })
})
