/**
 * 模块17 · 四轴（lifecycle / liveness / suspend_kind / transport）UI 呈现 —— 叶D。
 *
 * 契约：`.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md` §三/§八。
 * 纪律：纯函数投影；transport-never-terminal（INV-3）不变；越域输入保守回退、不伪造终态。
 */
import { describe, expect, it } from 'vitest'

import {
  computeSessionStatusView,
  type Liveness,
  type SuspendKind
} from '../domain/sessionStatusView'

describe('四轴呈现：lifecycle × liveness × suspend_kind 正交', () => {
  it('running + suspended(task) ⇒ 「等待中：同步等待子任务」，且不判终态/卡死/失败', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'normal',
      liveness: 'suspended',
      suspendKind: 'task'
    })
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.livenessKind).toBe('suspended')
    expect(v.suspendKind).toBe('task')
    expect(v.suspendLabel).toBe('同步等待子任务')
    expect(v.banner).toBe('等待中：同步等待子任务')
    expect(v.lifecycleLabel).not.toContain('失败')
    expect(v.canResume).toBe(false)
  })

  it('suspended 四类 suspend_kind ⇒ 各自标签且横幅前缀「等待中：」', () => {
    const cases: ReadonlyArray<{ kind: SuspendKind; label: string }> = [
      { kind: 'task', label: '同步等待子任务' },
      { kind: 'question', label: '等待人工确认' },
      { kind: 'io', label: '等待外部 IO' },
      { kind: 'phase', label: '阶段等待' }
    ]
    for (const { kind, label } of cases) {
      const v = computeSessionStatusView({
        lifecycle: 'running',
        transport: 'normal',
        liveness: 'suspended',
        suspendKind: kind
      })
      expect(v.livenessKind).toBe('suspended')
      expect(v.suspendKind).toBe(kind)
      expect(v.suspendLabel).toBe(label)
      expect(v.banner).toBe(`等待中：${label}`)
    }
  })

  it('running + stalled ⇒ 「无进展，即将收口为中断」，不伪造终态', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'normal',
      liveness: 'stalled'
    })
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.livenessKind).toBe('stalled')
    expect(v.banner).toBe('无进展，即将收口为中断')
  })

  it('running + active ⇒ 无新增进度横幅', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'normal',
      liveness: 'active'
    })
    expect(v.livenessKind).toBe('active')
    expect(v.banner).toBeNull()
  })

  it('suspended 优先于传输横幅（合法等待不被断连掩盖）', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'disconnected_confirmed',
      liveness: 'suspended',
      suspendKind: 'task'
    })
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.banner).toBe('等待中：同步等待子任务')
  })
})

describe('INV-3 不变：传输永不改写生命周期', () => {
  it('running + disconnected_confirmed（含各 liveness 输入）仍为 running 非终态', () => {
    for (const liveness of [null, 'active', 'suspended', 'stalled'] as const) {
      const v = computeSessionStatusView({
        lifecycle: 'running',
        transport: 'disconnected_confirmed',
        liveness,
        suspendKind: liveness === 'suspended' ? 'task' : null
      })
      expect(v.lifecycleKind).toBe('running')
      expect(v.lifecycleTerminal).toBe(false)
      expect(v.lifecycleKind).not.toBe('failed')
      expect(v.lifecycleKind).not.toBe('interrupted')
    }
  })
})

describe('interrupted 可续性（canResume 仍仅由 interrupted + resumable 决定）', () => {
  it('resumable=true ⇒ canResume=true 且「中断（可续）」', () => {
    const v = computeSessionStatusView({ lifecycle: 'interrupted', resumable: true, transport: 'normal' })
    expect(v.canResume).toBe(true)
    expect(v.lifecycleLabel).toBe('中断（可续）')
    expect(v.lifecycleTerminal).toBe(true)
  })

  it('resumable=false / null / 缺席 ⇒ canResume=false（不伪造可续）', () => {
    expect(
      computeSessionStatusView({ lifecycle: 'interrupted', resumable: false, transport: 'normal' }).canResume
    ).toBe(false)
    expect(
      computeSessionStatusView({ lifecycle: 'interrupted', resumable: null, transport: 'normal' }).canResume
    ).toBe(false)
    expect(computeSessionStatusView({ lifecycle: 'interrupted', transport: 'normal' }).canResume).toBe(false)
  })
})

describe('越域输入保守回退（不伪造终态）', () => {
  it('越域 liveness / suspend_kind 归 null，不产生进度横幅', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'normal',
      liveness: 'zombie' as unknown as Liveness,
      suspendKind: 'nope' as unknown as SuspendKind
    })
    expect(v.livenessKind).toBeNull()
    expect(v.suspendKind).toBeNull()
    expect(v.suspendLabel).toBeNull()
    expect(v.banner).toBeNull()
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
  })

  it('越域 lifecycle 回退 starting（非终态），越域 transport 回退 abnormal', () => {
    const v = computeSessionStatusView({
      lifecycle: 'bogus' as never,
      transport: 'bogus' as never
    })
    expect(v.lifecycleKind).toBe('starting')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.transportKind).toBe('abnormal')
    expect(v.banner).toBe('连接异常，正在恢复…')
  })

  it('终态 completed + 越域 liveness ⇒ 不复活、不产横幅', () => {
    const v = computeSessionStatusView({
      lifecycle: 'completed',
      transport: 'normal',
      liveness: 'stalled'
    })
    expect(v.lifecycleTerminal).toBe(true)
    expect(v.livenessKind).toBeNull()
    expect(v.banner).toBeNull()
  })

  it('liveness 仅 lifecycle=running 有意义：非 running 输入归 null', () => {
    const v = computeSessionStatusView({ lifecycle: 'starting', transport: 'normal', liveness: 'active' })
    expect(v.livenessKind).toBeNull()
    expect(v.banner).toBeNull()
  })

  it('suspended 但 suspend_kind 缺席/越域 ⇒ 兜底横幅「等待中」，标签不伪造', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'normal',
      liveness: 'suspended'
    })
    expect(v.suspendKind).toBeNull()
    expect(v.suspendLabel).toBeNull()
    expect(v.banner).toBe('等待中')
  })
})

describe('canonical axes 对齐（2026-12-15 U1b）：axes 优先 / 三态 / legacy 边界', () => {
  it('axes 在场优先于顶层，且 transport abnormal 不改写 running lifecycle（正交）', () => {
    const v = computeSessionStatusView({
      lifecycle: 'starting',
      transport: 'normal',
      axes: {
        lifecycle: 'running',
        liveness: 'stalled',
        suspend_kind: null,
        transport: 'abnormal',
        terminal_resumable: null
      }
    })
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.livenessKind).toBe('stalled')
    expect(v.transportKind).toBe('abnormal')
    expect(v.banner).toBe('无进展，即将收口为中断')
  })

  it('interrupted 保留 terminal_resumable 三态；axes 不接受 legacy suspended/abnormal（归 unknown 非终态）', () => {
    const tri = computeSessionStatusView({
      axes: { lifecycle: 'interrupted', liveness: null, suspend_kind: null, transport: 'normal', terminal_resumable: null }
    })
    expect(tri.lifecycleKind).toBe('interrupted')
    expect(tri.terminalResumable).toBeNull()
    expect(tri.canResume).toBe(false)

    const legacyInAxes = computeSessionStatusView({
      axes: { lifecycle: 'abnormal', liveness: null, suspend_kind: null, transport: 'normal', terminal_resumable: null }
    })
    expect(legacyInAxes.lifecycleKind).toBe('unknown')
    expect(legacyInAxes.lifecycleTerminal).toBe(false)
    expect(legacyInAxes.banner).toBe('状态不明（不可判定）')
  })
})

describe('legacy 兼容保持不变', () => {
  it('lifecycle=suspended ⇒ 「等待中（同步 task）」且无新增横幅', () => {
    const v = computeSessionStatusView({ lifecycle: 'suspended', transport: 'normal' })
    expect(v.lifecycleLabel).toBe('等待中（同步 task）')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.livenessKind).toBeNull()
    expect(v.banner).toBeNull()
  })

  it('lifecycle=abnormal + transport normal ⇒ 「不可观测，恢复中…」非终态', () => {
    const v = computeSessionStatusView({ lifecycle: 'abnormal', transport: 'normal' })
    expect(v.banner).toBe('不可观测，恢复中…')
    expect(v.lifecycleTerminal).toBe(false)
  })
})
