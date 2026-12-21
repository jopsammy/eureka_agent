/**
 * 模块12 · canonical 状态轴消费对齐（2026-12-15 anyaforger-full-wiring U1b）。
 *
 * 契约：
 * - `public/schema/terminal/session_state_view.schema.json` 1.4.0（顶层 6 optional 轴键 + `axes` 对象）
 * - `public/schema/session/session_lifecycle.schema.json` 2.0.0（四轴 + `terminal_resumable` 三态）
 * - `public/schema/module17/state_envelope.schema.json` 1.0.0
 *
 * 判据：
 * - `axes` 在场优先（与顶层冲突时取 axes）；顶层 6 键保持兼容；缺失字段不臆造；
 * - `terminal_resumable` 三态 true/false/null 保真（null 不解释为 true/false）；
 * - `unknown` 为不可判定（非终态，不压扁为 failed/completed/interrupted）；
 * - transport 轴 abnormal 永不混入/改写 lifecycle（transport-never-terminal）；
 * - legacy `suspended`/`abnormal` 仅作顶层兼容投影，canonical `axes` 不产出 legacy 值。
 */
import { describe, expect, it } from 'vitest'

import { computeSessionStatusView } from '../domain/sessionStatusView'

describe('canonical axes：axes 在场优先、顶层 6 键兼容、缺失不臆造', () => {
  it('axes 优先于顶层 lifecycle/resumable/transport', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      resumable: false,
      transport: 'normal',
      axes: {
        lifecycle: 'interrupted',
        liveness: null,
        suspend_kind: null,
        transport: 'reconnecting',
        terminal_resumable: true
      }
    })
    expect(v.lifecycleKind).toBe('interrupted')
    expect(v.lifecycleTerminal).toBe(true)
    expect(v.lifecycleLabel).toBe('中断（可续）')
    expect(v.canResume).toBe(true)
    expect(v.terminalResumable).toBe(true)
    expect(v.transportKind).toBe('reconnecting')
  })

  it('顶层 6 键兼容：snake_case liveness / suspend_kind / terminal_resumable + transport', () => {
    const waiting = computeSessionStatusView({
      lifecycle: 'running',
      liveness: 'suspended',
      suspend_kind: 'question',
      transport: 'normal'
    })
    expect(waiting.lifecycleKind).toBe('running')
    expect(waiting.livenessKind).toBe('suspended')
    expect(waiting.suspendKind).toBe('question')
    expect(waiting.suspendLabel).toBe('等待人工确认')
    expect(waiting.banner).toBe('等待中：等待人工确认')
    expect(waiting.lifecycleTerminal).toBe(false)

    const resumable = computeSessionStatusView({
      lifecycle: 'interrupted',
      terminal_resumable: true,
      transport: 'normal'
    })
    expect(resumable.canResume).toBe(true)
    expect(resumable.terminalResumable).toBe(true)
    expect(resumable.lifecycleLabel).toBe('中断（可续）')
  })

  it('axes 缺失字段不臆造：liveness 缺失归 null 且不产进度横幅；suspend_kind 缺失兜底「等待中」', () => {
    const noLiveness = computeSessionStatusView({
      axes: { lifecycle: 'running', transport: 'normal' }
    })
    expect(noLiveness.livenessKind).toBeNull()
    expect(noLiveness.suspendKind).toBeNull()
    expect(noLiveness.banner).toBeNull()

    const noKind = computeSessionStatusView({
      axes: { lifecycle: 'running', liveness: 'suspended', transport: 'normal' }
    })
    expect(noKind.livenessKind).toBe('suspended')
    expect(noKind.suspendKind).toBeNull()
    expect(noKind.suspendLabel).toBeNull()
    expect(noKind.banner).toBe('等待中')
  })

  it('axes 在场但 lifecycle 缺失/非 canonical ⇒ unknown（不可判定非终态，不臆造 starting/终态）', () => {
    for (const badAxes of [
      { transport: 'normal' },
      { lifecycle: 'bogus', transport: 'normal' },
      { lifecycle: 'suspended', transport: 'normal' },
      { lifecycle: 'abnormal', transport: 'normal' }
    ] as const) {
      const v = computeSessionStatusView({ axes: badAxes as never })
      expect(v.lifecycleKind).toBe('unknown')
      expect(v.lifecycleTerminal).toBe(false)
      expect(v.lifecycleKind).not.toBe('failed')
      expect(v.lifecycleKind).not.toBe('completed')
      expect(v.lifecycleKind).not.toBe('interrupted')
      expect(v.banner).toBe('状态不明（不可判定）')
    }
  })
})

describe('suspend_kind 四类等待（含等待人类）', () => {
  it('task/question/io/phase 均经 canonical axes 展示等待横幅', () => {
    const cases: ReadonlyArray<{ kind: 'task' | 'question' | 'io' | 'phase'; label: string }> = [
      { kind: 'task', label: '同步等待子任务' },
      { kind: 'question', label: '等待人工确认' },
      { kind: 'io', label: '等待外部 IO' },
      { kind: 'phase', label: '阶段等待' }
    ]
    for (const { kind, label } of cases) {
      const v = computeSessionStatusView({
        axes: {
          lifecycle: 'running',
          liveness: 'suspended',
          suspend_kind: kind,
          transport: 'normal',
          terminal_resumable: null
        }
      })
      expect(v.lifecycleKind).toBe('running')
      expect(v.lifecycleTerminal).toBe(false)
      expect(v.livenessKind).toBe('suspended')
      expect(v.suspendKind).toBe(kind)
      expect(v.suspendLabel).toBe(label)
      expect(v.banner).toBe(`等待中：${label}`)
    }
  })

  it('stalled ⇒ 「无进展，即将收口为中断」且仍非终态', () => {
    const v = computeSessionStatusView({
      axes: { lifecycle: 'running', liveness: 'stalled', suspend_kind: null, transport: 'normal', terminal_resumable: null }
    })
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.livenessKind).toBe('stalled')
    expect(v.banner).toBe('无进展，即将收口为中断')
  })
})

describe('terminal_resumable 三态与 unknown 边界', () => {
  it('interrupted 三态保真：true 可续 / false 不可续 / null 不可判定（不伪造可续/不可续）', () => {
    const t = computeSessionStatusView({
      axes: { lifecycle: 'interrupted', liveness: null, suspend_kind: null, transport: 'normal', terminal_resumable: true }
    })
    expect(t.terminalResumable).toBe(true)
    expect(t.canResume).toBe(true)
    expect(t.lifecycleLabel).toBe('中断（可续）')

    const f = computeSessionStatusView({
      axes: { lifecycle: 'interrupted', liveness: null, suspend_kind: null, transport: 'normal', terminal_resumable: false }
    })
    expect(f.terminalResumable).toBe(false)
    expect(f.canResume).toBe(false)
    expect(f.lifecycleLabel).toBe('中断（不可续）')

    const n = computeSessionStatusView({
      axes: { lifecycle: 'interrupted', liveness: null, suspend_kind: null, transport: 'normal', terminal_resumable: null }
    })
    expect(n.terminalResumable).toBeNull()
    expect(n.canResume).toBe(false)
    expect(n.lifecycleLabel).toBe('中断')
    expect(n.lifecycleLabel).not.toContain('可续）')
    expect(n.lifecycleLabel).not.toContain('不可续')
  })

  it('非 interrupted 一律不保留 terminal_resumable（axes 越域输入归 null）', () => {
    const v = computeSessionStatusView({
      axes: { lifecycle: 'running', liveness: 'active', suspend_kind: null, transport: 'normal', terminal_resumable: true }
    })
    expect(v.terminalResumable).toBeNull()
    expect(v.canResume).toBe(false)
  })

  it('unknown 不可判定不压终态：顶层 legacy unknown 亦非终态', () => {
    const v = computeSessionStatusView({ lifecycle: 'unknown', transport: 'normal' })
    expect(v.lifecycleKind).toBe('unknown')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.lifecycleKind).not.toBe('failed')
    expect(v.lifecycleKind).not.toBe('completed')
    expect(v.lifecycleKind).not.toBe('interrupted')
    expect(v.banner).toBe('状态不明（不可判定）')
    expect(v.livenessKind).toBeNull()
  })
})

describe('transport 轴与 lifecycle 正交（transport-never-terminal）', () => {
  it('canonical axes：transport abnormal/disconnected_confirmed 不改写 running/starting lifecycle', () => {
    for (const transport of ['abnormal', 'disconnected_confirmed', 'reconnecting'] as const) {
      const running = computeSessionStatusView({
        axes: { lifecycle: 'running', liveness: 'active', suspend_kind: null, transport, terminal_resumable: null }
      })
      expect(running.lifecycleKind).toBe('running')
      expect(running.lifecycleTerminal).toBe(false)
      expect(running.lifecycleKind).not.toBe('failed')
      expect(running.lifecycleKind).not.toBe('interrupted')

      const starting = computeSessionStatusView({
        axes: { lifecycle: 'starting', liveness: null, suspend_kind: null, transport, terminal_resumable: null }
      })
      expect(starting.lifecycleKind).toBe('starting')
      expect(starting.lifecycleTerminal).toBe(false)
    }
  })

  it('canonical 非 running 的 liveness / 非 suspended 的 suspend_kind 均归 null（不越域污染）', () => {
    const v = computeSessionStatusView({
      axes: {
        lifecycle: 'completed',
        liveness: 'suspended',
        suspend_kind: 'task',
        transport: 'normal',
        terminal_resumable: null
      }
    })
    expect(v.lifecycleTerminal).toBe(true)
    expect(v.livenessKind).toBeNull()
    expect(v.suspendKind).toBeNull()
    expect(v.terminalResumable).toBeNull()
    expect(v.banner).toBeNull()
  })
})

describe('legacy 兼容投影边界显式化', () => {
  it('legacy suspended / abnormal 仅在顶层兼容路径接受，保持原呈现且不冒充 canonical', () => {
    const suspended = computeSessionStatusView({ lifecycle: 'suspended', transport: 'normal' })
    expect(suspended.lifecycleLabel).toBe('等待中（同步 task）')
    expect(suspended.lifecycleTerminal).toBe(false)
    expect(suspended.livenessKind).toBeNull()

    const abnormal = computeSessionStatusView({ lifecycle: 'abnormal', transport: 'normal' })
    expect(abnormal.banner).toBe('不可观测，恢复中…')
    expect(abnormal.lifecycleTerminal).toBe(false)
  })
})
