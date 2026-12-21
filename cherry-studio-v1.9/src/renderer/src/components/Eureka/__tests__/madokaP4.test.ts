/**
 * f43 P4 · 按钮完整承担 Madoka 唤起 + 视觉/事实解耦（通道 A 纯逻辑/静态）。
 *
 * 覆盖：
 * - T1 derivePrewarmIndicator（data-prewarm 五值映射；ready≠到达演出）
 * - T2 3.15s 从 eureka_ready 起算（buildEnterPlan + enter 源码顺序）
 * - T3 按钮主路径 = eurekaRuntime.ensure；legacy rollback 仅 lazy_runtime_disabled
 * - T4 MadokaSwitch data-prewarm，不锁按钮、不改 MadokaPhase
 * - T0 红先证：P4_RED_FIRST=1 → 反事实失败
 *
 * 纯逻辑/静态，走 renderer（jsdom）project；不渲染、不起 dev、不碰网络。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it, vi } from 'vitest'

vi.mock('../../../hooks/useEurekaEngage', () => ({
  useEurekaEngage: () => ({ engage: async () => undefined })
}))
vi.mock('../../../hooks/useBlackboxBringupWatch', () => ({
  watchBringupDone: async () => 'fallback'
}))
vi.mock('../../../hooks/agents/useEurekaProjectInit', () => ({
  useEurekaProjectInit: () => ({
    state: 'idle',
    performance: 'idle',
    root: null,
    probeResult: null,
    initResult: null,
    decision: null,
    open: false,
    error: null,
    forceInit: async () => undefined,
    approveInit: async () => undefined,
    declineInit: async () => undefined,
    close: () => undefined
  })
}))
vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  useAppSelector: (selector: (s: unknown) => unknown) =>
    selector({ settings: { madokaEnabled: false }, runtime: { madoka: { phase: 'idle' } } })
}))
vi.mock('@renderer/store/settings', () => ({ setMadokaEnabled: (payload: boolean) => payload }))
vi.mock('@renderer/store/runtime', () => ({ setMadokaPhase: (payload: string) => payload }))

import { buildEnterPlan, derivePrewarmIndicator, MADOKA_TIMINGS } from '../../../hooks/useMadokaMode'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')
const RED_FIRST = process.env.P4_RED_FIRST === '1'

const MODE_SRC = 'src/renderer/src/hooks/useMadokaMode.ts'
const ENGAGE_SRC = 'src/renderer/src/hooks/useEurekaEngage.ts'
const SWITCH_SRC = 'src/renderer/src/components/Eureka/MadokaSwitch.tsx'

describe('T1 · derivePrewarmIndicator（data-prewarm 五值）', () => {
  it('prewarming/warming/prewarmed/degraded/blocked 事实直映', () => {
    expect(derivePrewarmIndicator('prewarming')).toBe('prewarming')
    // warming = 暖机中（非失败）：呈现呼吸灯而非 X。
    expect(derivePrewarmIndicator('warming')).toBe('prewarming')
    expect(derivePrewarmIndicator('prewarmed')).toBe('prewarmed')
    expect(derivePrewarmIndicator('degraded')).toBe('degraded')
    expect(derivePrewarmIndicator('blocked')).toBe('blocked')
  })

  it('failed → degraded；ready → prewarmed（资源就绪，不是到达演出）', () => {
    expect(derivePrewarmIndicator('failed')).toBe('degraded')
    expect(derivePrewarmIndicator('ready')).toBe('prewarmed')
  })

  it('engaging 保持上一次；idle/cancelled/null → idle', () => {
    expect(derivePrewarmIndicator('engaging', 'prewarmed')).toBe('prewarmed')
    expect(derivePrewarmIndicator('engaging', 'idle')).toBe('prewarming')
    expect(derivePrewarmIndicator('idle', 'prewarmed')).toBe('idle')
    expect(derivePrewarmIndicator('cancelled', 'prewarmed')).toBe('idle')
    expect(derivePrewarmIndicator(null)).toBe('idle')
  })
})

describe('T2 · 3.15s 从 eureka_ready 起算', () => {
  it('buildEnterPlan(readyAt, readyAt) = 900 + 1200；总视觉 3150ms', () => {
    const readyAt = 1_000_000
    expect(buildEnterPlan(readyAt, readyAt).minRemainMs).toBe(
      MADOKA_TIMINGS.ARCS_ENTERED_MS + MADOKA_TIMINGS.MADOKA_MIN_BREATH_MS
    )
    expect(
      MADOKA_TIMINGS.ARCS_ENTERED_MS + MADOKA_TIMINGS.MADOKA_MIN_BREATH_MS + MADOKA_TIMINGS.ARRIVE_SETTLE_MS
    ).toBe(3150)
  })

  it('enter 源码：engage 之后才取 readyAt，buildEnterPlan 用 readyAt（非 click startedAt）', () => {
    const src = read(MODE_SRC)
    const engageIdx = src.indexOf('await engage(')
    const readyIdx = src.indexOf('const readyAt = Date.now()')
    const planIdx = src.indexOf('buildEnterPlan(readyAt')
    expect(engageIdx).toBeGreaterThan(-1)
    expect(readyIdx).toBeGreaterThan(engageIdx)
    expect(planIdx).toBeGreaterThan(readyIdx)
  })

  it('click 先进入 engaging（不做假快），cold 也是真实 engaging', () => {
    const src = read(MODE_SRC)
    expect(src).toContain("dispatch(setMadokaPhase('engaging'))")
    expect(src).toContain('await engage(')
  })
})

describe('T3 · 按钮主路径 = ensureEurekaRuntime；legacy 仅回退', () => {
  const src = read(ENGAGE_SRC)

  it('主路径调用 eurekaRuntime.ensure（单一 operation）', () => {
    expect(src).toContain('runtime.ensure(')
    expect(src).toContain("trigger,")
    expect(src).toContain('getEurekaAppInstanceId')
    expect(src).toContain('buildConfigFingerprint')
  })

  it('ready 才激活；非 ready 抛错（不假绿）', () => {
    expect(src).toContain("handle.state === 'ready'")
    expect(src).toContain('throw new Error(reason)')
    expect(src).toContain('ready but agentId is missing')
  })

  it('legacy rollback 仅在 lazy_runtime_disabled / 旧 preload 时进入', () => {
    expect(src).toContain("handle.error?.code === 'lazy_runtime_disabled'")
    expect(src).toContain('legacyRollbackEngage')
    expect(src).toContain('rollback only')
  })
})

describe('T4 · MadokaSwitch data-prewarm；不锁按钮 / 不改 MadokaPhase', () => {
  const src = read(SWITCH_SRC)

  it('挂载 data-prewarm（预 warm 事实）', () => {
    expect(src).toContain('data-prewarm={prewarm}')
  })

  it('锁按钮仍只由 MadokaPhase 驱动（不被 prewarm 锁）', () => {
    // 2026-12-04：进入冻结收敛为 madokaCore.isEnterLocked（同样只由相位锁定，
    // 且降级不冻结）；此处只需保证不引入 prewarm 作为锁来源。
    expect(src).toContain('isEnterLocked(phase, degraded, enabled)')
    expect(src).not.toMatch(/disabled=\{[^}]*prewarm/)
  })

  it('预 warm 事实来自 useMadokaMode，不含 setMadokaPhase 写入', () => {
    expect(src).toContain('useMadokaMode()')
    expect(src).not.toContain('setMadokaPhase')
  })

  it('单一预热面：MadokaSwitch 不再渲染 PrewarmHint（由 PrewarmIndicator 承载）', () => {
    expect(src).not.toContain('PrewarmHint')
    expect(src).not.toContain('data-prewarm-hint')
    expect(src).toContain('data-prewarm={prewarm}')
  })
})

describe('T0 · 红先证（判据非恒真）', () => {
  it('RED=反事实失败；GREEN=正向通过', () => {
    const mapped = derivePrewarmIndicator('ready')
    expect(mapped).toBe(RED_FIRST ? 'idle' : 'prewarmed')
  })
})
