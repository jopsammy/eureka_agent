/**
 * 模块17 #8 · 双态数据源纯函数单测（renderer 侧）。
 *
 * 判据（模块17 四轴接线 · AW 叶3）：
 * - `lifecycleFromKernelState` 优先读核四轴真值：`lifecycle`(starting/running/completed/failed/interrupted)
 *   + `liveness`(active/suspended/stalled，仅 running) + `suspend_kind`(task/question/io/phase，仅 suspended)
 *   + `terminal_resumable`(bool|null，仅 interrupted)。
 * - `running + liveness=suspended` 派生 `{lifecycle:'running', liveness:'suspended', suspendKind}`，
 *   **不再**折成 legacy `lifecycle='suspended'`，也**不再**靠 `data.tools` 猜 suspended。
 * - legacy 载荷（无 `lifecycle` 四轴，仅 `state`/`terminal`）仍派生合理值（idle→starting / busy/stopping→running /
 *   terminal.reason→终态）；缺证据 → 保守（不伪造终态 / 不伪造可续）。
 * - `/healthz.comm` 提取兼容 `{data}` 包裹；缺失 → undefined（不伪造）。
 */
import { describe, expect, it } from 'vitest'

import {
  deriveSessionStatusAxes,
  extractCommChannels,
  isLifecycleEvidenceUndecidable,
  lifecycleFromKernelState
} from '../useSessionStatusView'

describe('lifecycleFromKernelState · 核四轴真值优先', () => {
  it('running + liveness=suspended + suspend_kind=task ⇒ running/suspended/task（不折成 legacy suspended）', () => {
    expect(
      lifecycleFromKernelState({ lifecycle: 'running', liveness: 'suspended', suspend_kind: 'task' })
    ).toEqual({ lifecycle: 'running', liveness: 'suspended', suspendKind: 'task', resumable: null })
  })

  it('running + liveness=active ⇒ running/active，suspendKind 强制 null', () => {
    expect(lifecycleFromKernelState({ lifecycle: 'running', liveness: 'active' })).toEqual({
      lifecycle: 'running',
      liveness: 'active',
      suspendKind: null,
      resumable: null
    })
  })

  it('running + liveness=stalled ⇒ running/stalled', () => {
    expect(lifecycleFromKernelState({ lifecycle: 'running', liveness: 'stalled' })).toEqual({
      lifecycle: 'running',
      liveness: 'stalled',
      suspendKind: null,
      resumable: null
    })
  })

  it('running 但缺失 liveness ⇒ 保守 null（不伪造 active/suspended）', () => {
    expect(lifecycleFromKernelState({ lifecycle: 'running' })).toEqual({
      lifecycle: 'running',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
  })

  it('suspend_kind 仅在 liveness=suspended 有意义；liveness 非 suspended 时强制 null', () => {
    expect(
      lifecycleFromKernelState({ lifecycle: 'running', liveness: 'active', suspend_kind: 'task' })
    ).toEqual({ lifecycle: 'running', liveness: 'active', suspendKind: null, resumable: null })
  })

  it('越域 suspend_kind ⇒ 保守 null（不伪造）', () => {
    expect(
      lifecycleFromKernelState({ lifecycle: 'running', liveness: 'suspended', suspend_kind: 'bogus' })
    ).toEqual({ lifecycle: 'running', liveness: 'suspended', suspendKind: null, resumable: null })
  })

  it('非 running 的 lifecycle ⇒ liveness/suspendKind 强制 null（轴不适用）', () => {
    expect(
      lifecycleFromKernelState({ lifecycle: 'completed', liveness: 'suspended', suspend_kind: 'task' })
    ).toEqual({ lifecycle: 'completed', liveness: null, suspendKind: null, resumable: null })
    expect(lifecycleFromKernelState({ lifecycle: 'starting' })).toEqual({
      lifecycle: 'starting',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
  })

  it('interrupted 优先读 terminal_resumable（true/false/null，不臆测）', () => {
    expect(lifecycleFromKernelState({ lifecycle: 'interrupted', terminal_resumable: false })).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: false
    })
    expect(lifecycleFromKernelState({ lifecycle: 'interrupted', terminal_resumable: true })).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: true
    })
    // 显式 null = 不可判定，不得回落解释为 true。
    expect(lifecycleFromKernelState({ lifecycle: 'interrupted', terminal_resumable: null })).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
  })

  it('interrupted 缺 terminal_resumable ⇒ 兼容回落 resumable 别名；缺失则 null（不伪造可续）', () => {
    expect(lifecycleFromKernelState({ lifecycle: 'interrupted', resumable: true })).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: true
    })
    expect(lifecycleFromKernelState({ lifecycle: 'interrupted' })).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
  })

  it('completed/failed 的可续性强制 null（仅 interrupted 有意义）', () => {
    expect(lifecycleFromKernelState({ lifecycle: 'completed', terminal_resumable: true })).toEqual({
      lifecycle: 'completed',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
    expect(lifecycleFromKernelState({ lifecycle: 'failed', terminal_resumable: false })).toEqual({
      lifecycle: 'failed',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
  })
})

describe('lifecycleFromKernelState · legacy 载荷向后兼容', () => {
  it('busy / running / stopping ⇒ running（非终态；liveness 缺省 null）', () => {
    for (const state of ['busy', 'running', 'stopping']) {
      expect(lifecycleFromKernelState({ state })).toEqual({
        lifecycle: 'running',
        liveness: null,
        suspendKind: null,
        resumable: null
      })
    }
  })

  it('legacy 显式 liveness=suspended + suspend_kind ⇒ running/suspended（读真实子轴，不折 legacy）', () => {
    expect(lifecycleFromKernelState({ state: 'busy', liveness: 'suspended', suspend_kind: 'question' })).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: 'question',
      resumable: null
    })
    // liveness_state 旧键兼容。
    expect(lifecycleFromKernelState({ state: 'busy', liveness_state: 'suspended', suspend_kind: 'io' })).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: 'io',
      resumable: null
    })
  })

  it('不再靠 data.tools 猜 suspended：busy + tools=[task] 仍是 running/liveness=null', () => {
    expect(lifecycleFromKernelState({ state: 'busy', tools: ['task'] })).toEqual({
      lifecycle: 'running',
      liveness: null,
      suspendKind: null,
      resumable: null
    })
  })

  it('idle / starting 且无终态 ⇒ starting（非 failed）', () => {
    for (const state of ['idle', 'starting']) {
      expect(lifecycleFromKernelState({ state })).toEqual({
        lifecycle: 'starting',
        liveness: null,
        suspendKind: null,
        resumable: null
      })
    }
  })

  it('terminal_confirmed + reason ⇒ 唯一终态来源', () => {
    expect(
      lifecycleFromKernelState({ state: 'terminal', terminal_confirmed: true, terminal: { reason: 'completed' } })
    ).toEqual({ lifecycle: 'completed', liveness: null, suspendKind: null, resumable: null })
    expect(
      lifecycleFromKernelState({ state: 'terminal', terminal_confirmed: true, terminal: { reason: 'failed' } })
    ).toEqual({ lifecycle: 'failed', liveness: null, suspendKind: null, resumable: null })
    expect(
      lifecycleFromKernelState({
        state: 'terminal',
        terminal_confirmed: true,
        terminal: { reason: 'interrupted', resumable: true }
      })
    ).toEqual({ lifecycle: 'interrupted', liveness: null, suspendKind: null, resumable: true })
  })

  it('terminal 未确认 / 缺 reason ⇒ 不伪造终态（null 保留上一帧）', () => {
    expect(lifecycleFromKernelState({ state: 'terminal' })).toBeNull()
    expect(lifecycleFromKernelState({ state: 'terminal', terminal: { reason: 'interrupted' } })).toBeNull()
    expect(lifecycleFromKernelState(null)).toBeNull()
  })
})

describe('L2-① 复活 / stale 守卫（2026-12-14）', () => {
  it('stale=true 的观测不应用（保留上一帧，防旧终态误显）', () => {
    expect(
      lifecycleFromKernelState({
        stale: true,
        state: 'terminal',
        terminal_confirmed: true,
        terminal: { reason: 'completed' }
      })
    ).toBeNull()
  })

  it('活体 state=running 优先于残留 terminal_confirmed（复活 run 不误显已完成）', () => {
    expect(
      lifecycleFromKernelState({ state: 'running', terminal_confirmed: true, terminal: { reason: 'completed' } })
    ).toEqual({ lifecycle: 'running', liveness: null, suspendKind: null, resumable: null })
  })

  it('state=terminal + terminal_confirmed ⇒ 正常终态', () => {
    expect(
      lifecycleFromKernelState({ state: 'terminal', terminal_confirmed: true, terminal: { reason: 'completed' } })
    ).toEqual({ lifecycle: 'completed', liveness: null, suspendKind: null, resumable: null })
  })
})

describe('canonical 四轴 / axes 消费（anyaforger-full-wiring U1a）', () => {
  it('axes 在场为权威结构化投影（优先顶层 6 轴键；三态/等待种类/transport/run_id）', () => {
    expect(
      deriveSessionStatusAxes({
        lifecycle: 'starting',
        liveness: 'active',
        run_id: 'rs9',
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
      runId: 'rs9',
      transport: 'reconnecting',
      source: 'axes'
    })
  })

  it('顶层 6 轴键兼容（axes 缺失）：interrupted + terminal_resumable 三态保真', () => {
    expect(
      deriveSessionStatusAxes({ lifecycle: 'interrupted', terminal_resumable: null, run_id: 'rs3' })
    ).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspendKind: null,
      resumable: null,
      runId: 'rs3',
      transport: null,
      source: 'top-level'
    })
    expect(deriveSessionStatusAxes({ lifecycle: 'interrupted', terminal_resumable: true })?.resumable).toBe(true)
    expect(deriveSessionStatusAxes({ lifecycle: 'interrupted', terminal_resumable: false })?.resumable).toBe(false)
  })

  it('legacy suspended 兼容投影 → running+suspended；abnormal 仅 transport 不作 lifecycle', () => {
    expect(deriveSessionStatusAxes({ lifecycle: 'suspended', suspend_kind: 'task' })).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: 'task',
      resumable: null,
      runId: null,
      transport: null,
      source: 'legacy'
    })
    expect(deriveSessionStatusAxes({ lifecycle: 'abnormal' })).toBeNull()
  })

  it('lifecycle 未判定（null/unknown/unavailable/axes 非法）⇒ null + undecidable（不当终态/死亡）', () => {
    expect(deriveSessionStatusAxes({ lifecycle: 'unknown' })).toBeNull()
    expect(deriveSessionStatusAxes({ lifecycle: null })).toBeNull()
    expect(deriveSessionStatusAxes({ state: 'unavailable' })).toBeNull()
    expect(deriveSessionStatusAxes({ axes: { lifecycle: 'nope' } })).toBeNull()
    expect(isLifecycleEvidenceUndecidable({ lifecycle: 'unknown' })).toBe(true)
    expect(isLifecycleEvidenceUndecidable({ state: 'unavailable' })).toBe(true)
    expect(isLifecycleEvidenceUndecidable({ lifecycle: 'running', liveness: 'active' })).toBe(false)
  })
})

describe('extractCommChannels', () => {
  it('顶层 / {data} 包裹均可提取 channels', () => {
    const channels = { bridge_to_kernel: { state: 'dead' } }
    expect(extractCommChannels({ channels })).toEqual(channels)
    expect(extractCommChannels({ data: { channels } })).toEqual(channels)
    expect(extractCommChannels({ comm: { channels } })).toEqual(channels)
    expect(extractCommChannels({ data: { comm: { channels } } })).toEqual(channels)
  })

  it('缺失 comm/channels ⇒ undefined（不伪造）', () => {
    expect(extractCommChannels({})).toBeUndefined()
    expect(extractCommChannels({ comm: {} })).toBeUndefined()
    expect(extractCommChannels(null)).toBeUndefined()
  })
})
