/**
 * anyaforger-full-wiring U1a · canonical 四轴 / `axes`（session_state_view 1.4.0）消费测试。
 *
 * 判据：
 * - `axes` 在场为权威结构化投影（优先于顶层 6 轴键；缺失兼容顶层/legacy；不得臆造缺失轴）。
 * - 顶层 6 轴键：lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable。
 * - `terminal_resumable` 三态 true/false/null 保真；仅 interrupted 有意义。
 * - suspended/stalled/suspend_kind=question 等合法等待/等待人类显式消费。
 * - legacy `suspended` 兼容投影为 running+suspended；legacy `abnormal` 仅属 transport，不得作 lifecycle。
 * - lifecycle 未判定（null/unknown/unavailable/axes 非法）不得当终态/死亡（返回 null + undecidable 边界）。
 */
import { describe, expect, it } from 'vitest'

import {
  deriveSessionStatusAxes,
  isLifecycleEvidenceUndecidable,
  lifecycleFromKernelState
} from '../useSessionStatusView'

describe('deriveSessionStatusAxes · axes 在场为权威结构化投影', () => {
  it('axes 权威：优先于顶层 6 轴键（含 transport/terminal_resumable 三态与 run_id）', () => {
    expect(
      deriveSessionStatusAxes({
        lifecycle: 'starting',
        liveness: 'active',
        suspend_kind: 'task',
        terminal_resumable: false,
        resumable: false,
        run_id: 'rs7',
        state: 'busy',
        transport: 'normal',
        axes: {
          lifecycle: 'running',
          liveness: 'suspended',
          suspend_kind: 'question',
          transport: 'reconnecting',
          terminal_resumable: null
        }
      })
    ).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: 'question',
      resumable: null,
      runId: 'rs7',
      transport: 'reconnecting',
      source: 'axes'
    })
  })

  it('axes 权威：顶层 resumable=true 不得覆盖 axes.terminal_resumable=null（不臆测）', () => {
    const derived = deriveSessionStatusAxes({
      lifecycle: 'interrupted',
      terminal_resumable: true,
      resumable: true,
      axes: {
        lifecycle: 'interrupted',
        liveness: null,
        suspend_kind: null,
        transport: 'normal',
        terminal_resumable: null
      }
    })
    expect(derived).not.toBeNull()
    expect(derived!.lifecycle).toBe('interrupted')
    expect(derived!.resumable).toBeNull()
    expect(derived!.source).toBe('axes')
  })

  it('axes 三态：interrupted + terminal_resumable=true/false 原值保真', () => {
    for (const resumable of [true, false] as const) {
      const d = deriveSessionStatusAxes({
        axes: {
          lifecycle: 'interrupted',
          liveness: null,
          suspend_kind: null,
          transport: 'normal',
          terminal_resumable: resumable
        }
      })
      expect(d?.lifecycle).toBe('interrupted')
      expect(d?.resumable).toBe(resumable)
    }
  })

  it('axes 在场但 lifecycle 非法/缺失 ⇒ fail-closed null（不回退顶层避免混源）', () => {
    expect(
      deriveSessionStatusAxes({
        lifecycle: 'completed',
        axes: { lifecycle: 'unknown', liveness: null, suspend_kind: null, transport: 'normal' }
      })
    ).toBeNull()
    expect(deriveSessionStatusAxes({ lifecycle: 'completed', axes: {} })).toBeNull()
  })

  it('suspended/stalled 与 suspend_kind 合法等待种类显式映射', () => {
    expect(
      deriveSessionStatusAxes({
        axes: {
          lifecycle: 'running',
          liveness: 'stalled',
          suspend_kind: 'phase',
          transport: 'abnormal',
          terminal_resumable: null
        }
      })
    ).toMatchObject({ lifecycle: 'running', liveness: 'stalled', suspendKind: null })
    expect(
      deriveSessionStatusAxes({
        axes: {
          lifecycle: 'running',
          liveness: 'suspended',
          suspend_kind: 'question',
          transport: 'normal',
          terminal_resumable: null
        }
      })
    ).toMatchObject({ lifecycle: 'running', liveness: 'suspended', suspendKind: 'question' })
  })
})

describe('deriveSessionStatusAxes · 顶层 6 轴键 / legacy 兼容', () => {
  it('顶层 canonical：interrupted + terminal_resumable=null + run_id 校验', () => {
    expect(
      deriveSessionStatusAxes({
        lifecycle: 'interrupted',
        terminal_resumable: null,
        run_id: 'rs12'
      })
    ).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: null,
      runId: 'rs12',
      transport: null,
      source: 'top-level'
    })
  })

  it('顶层 canonical：run_id 形态漂移 ⇒ null（不臆造 run 身份）；resumable 别名兼容', () => {
    const d = deriveSessionStatusAxes({
      lifecycle: 'interrupted',
      resumable: true,
      run_id: 'not-a-run'
    })
    expect(d?.resumable).toBe(true)
    expect(d?.runId).toBeNull()
    expect(d?.source).toBe('top-level')
  })

  it('legacy state 载荷兼容（liveness/suspend_kind 显式子轴）', () => {
    expect(
      deriveSessionStatusAxes({ state: 'busy', liveness: 'suspended', suspend_kind: 'task' })
    ).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: 'task',
      resumable: null,
      runId: null,
      transport: null,
      source: 'legacy'
    })
  })

  it('legacy suspended 并集兼容投影为 running+suspended（不产出 legacy suspended）', () => {
    expect(
      deriveSessionStatusAxes({ lifecycle: 'suspended', suspend_kind: 'task' })
    ).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: 'task',
      resumable: null,
      runId: null,
      transport: null,
      source: 'legacy'
    })
  })

  it('legacy abnormal 仅属 transport，不得作为 lifecycle（无其它 lifecycle 证据 ⇒ null）', () => {
    expect(deriveSessionStatusAxes({ lifecycle: 'abnormal' })).toBeNull()
    expect(lifecycleFromKernelState({ lifecycle: 'abnormal' })).toBeNull()
  })

  it('lifecycleFromKernelState 经 axes 同源消费（返回四轴子集）', () => {
    expect(
      lifecycleFromKernelState({
        lifecycle: 'starting',
        axes: {
          lifecycle: 'running',
          liveness: 'suspended',
          suspend_kind: 'io',
          transport: 'normal',
          terminal_resumable: null
        }
      })
    ).toEqual({ lifecycle: 'running', liveness: 'suspended', suspendKind: 'io', resumable: null })
  })
})

describe('lifecycle 未判定边界（不得当终态/死亡）', () => {
  it('lifecycle=null / unknown / state=unavailable ⇒ 不产出生命周期，且显式标记 undecidable', () => {
    for (const payload of [
      { lifecycle: null },
      { lifecycle: 'unknown' },
      { state: 'unavailable', unavailable_reason: 'kernel_unreachable' },
      { state: 'terminal' }
    ]) {
      expect(deriveSessionStatusAxes(payload)).toBeNull()
      expect(isLifecycleEvidenceUndecidable(payload)).toBe(true)
    }
    // 反事实：未判定不得被当作终态/死亡词。
    expect(deriveSessionStatusAxes({ lifecycle: 'unknown' })).not.toEqual(
      expect.objectContaining({ lifecycle: 'failed' })
    )
  })

  it('有效 canonical/legacy 生命周期证据 ⇒ undecidable=false', () => {
    expect(isLifecycleEvidenceUndecidable({ lifecycle: 'running', liveness: 'active' })).toBe(false)
    expect(isLifecycleEvidenceUndecidable({ state: 'busy' })).toBe(false)
    expect(
      isLifecycleEvidenceUndecidable({
        axes: {
          lifecycle: 'interrupted',
          liveness: null,
          suspend_kind: null,
          transport: 'normal',
          terminal_resumable: null
        }
      })
    ).toBe(false)
  })

  it('stale=true 观测不应用（保留上一帧，不当 undecidable 终态）', () => {
    expect(deriveSessionStatusAxes({ stale: true, lifecycle: 'completed' })).toBeNull()
    expect(isLifecycleEvidenceUndecidable({ stale: true, lifecycle: null })).toBe(false)
  })
})
