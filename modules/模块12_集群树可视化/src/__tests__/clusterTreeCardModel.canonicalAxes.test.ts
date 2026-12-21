/**
 * 模块12 · ClusterTreeCardModel `NodeLifecycle` canonical 映射边界（2026-12-15 U1b）。
 *
 * 契约：`public/schema/session/session_lifecycle.schema.json` 2.0.0 四轴 + `terminal_resumable` 三态。
 *
 * 边界声明：
 * - `NodeLifecycle` 粒度只到 lifecycle（preparing/running/stopped/unknown），不承载 liveness/suspend_kind；
 *   映射结果显式 `liveness: null` / `suspendKind: null`（不臆造 active/suspended/stalled）；
 * - `resumable` 三态保真：true/false/null（null=不可判定，不臆测）；
 * - `unknown` 为未判定哨兵，绝不压扁为 failed/completed/interrupted；
 * - `canReviveLifecycle` 仅为 UI 复活入口门，不是 canonical 死亡/可续判据。
 */
import { describe, expect, it } from 'vitest'

import {
  NODE_LIFECYCLE_GRANULARITY,
  canReviveLifecycle,
  nodeLifecycleToKernelLifecycle,
  type NodeLifecycleView
} from '../view/ClusterTreeCardModel'

const view = (
  lifecycle: NodeLifecycleView['lifecycle'],
  stoppedReason: NodeLifecycleView['stoppedReason'] = null
): NodeLifecycleView => ({ lifecycle, stoppedReason })

describe('NodeLifecycle → canonical lifecycle 映射边界', () => {
  it('粒度声明 = lifecycle-only（不臆造 liveness/suspend_kind）', () => {
    expect(NODE_LIFECYCLE_GRANULARITY).toBe('lifecycle-only')
    const mapped = nodeLifecycleToKernelLifecycle(view('running'))
    expect(mapped.lifecycle).toBe('running')
    expect(mapped.liveness).toBeNull()
    expect(mapped.suspendKind).toBeNull()
  })

  it('preparing→starting / running→running：liveness/suspendKind 恒 null，resumable 恒 null', () => {
    for (const lc of ['preparing', 'running'] as const) {
      const mapped = nodeLifecycleToKernelLifecycle(view(lc))
      expect(mapped.liveness).toBeNull()
      expect(mapped.suspendKind).toBeNull()
      expect(mapped.resumable).toBeNull()
    }
    expect(nodeLifecycleToKernelLifecycle(view('preparing')).lifecycle).toBe('starting')
    expect(nodeLifecycleToKernelLifecycle(view('running')).lifecycle).toBe('running')
  })

  it('stopped 原因映射契约对齐：completed→completed / failed→failed / human_terminated→interrupted(false) / mechanical_stop→interrupted(null) / 无原因→interrupted(null)', () => {
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'completed'))).toEqual({
      lifecycle: 'completed',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'failed'))).toEqual({
      lifecycle: 'failed',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'human_terminated'))).toEqual({
      lifecycle: 'interrupted',
      resumable: false,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'terminated'))).toEqual({
      lifecycle: 'interrupted',
      resumable: false,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'mechanical_stop'))).toEqual({
      lifecycle: 'interrupted',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('stopped', null))).toEqual({
      lifecycle: 'interrupted',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
  })

  it('unknown 不压扁：lifecycle=unknown、非终态族，liveness/suspendKind/resumable 均不臆造', () => {
    const mapped = nodeLifecycleToKernelLifecycle(view('unknown'))
    expect(mapped).toEqual({
      lifecycle: 'unknown',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
    expect(mapped.lifecycle).not.toBe('failed')
    expect(mapped.lifecycle).not.toBe('interrupted')
    expect(mapped.lifecycle).not.toBe('completed')
    expect(mapped.lifecycle).not.toBe('starting')
    expect(mapped.lifecycle).not.toBe('running')
  })

  it('canonical 投影不含 legacy suspended/abnormal（Lifecycle 单值枚举边界）', () => {
    const all = (
      [
        view('preparing'),
        view('running'),
        view('stopped', 'completed'),
        view('stopped', 'failed'),
        view('stopped', 'terminated'),
        view('stopped', 'human_terminated'),
        view('stopped', 'mechanical_stop'),
        view('stopped', null),
        view('unknown')
      ] as NodeLifecycleView[]
    ).map((v) => nodeLifecycleToKernelLifecycle(v).lifecycle)
    expect(all).not.toContain('suspended')
    expect(all).not.toContain('abnormal')
  })
})

describe('canReviveLifecycle 边界：仅 UI 复活入口门，不是 canonical 死亡/可续判据', () => {
  it('仅 stopped 返回 true；unknown/running/preparing 返回 false', () => {
    expect(canReviveLifecycle('stopped')).toBe(true)
    expect(canReviveLifecycle('unknown')).toBe(false)
    expect(canReviveLifecycle('running')).toBe(false)
    expect(canReviveLifecycle('preparing')).toBe(false)
  })

  it('反例证明不可当 canonical 可续判据：stopped+human_terminated 映射 resumable=false，但 canReviveLifecycle(stopped)=true', () => {
    const mapped = nodeLifecycleToKernelLifecycle(view('stopped', 'human_terminated'))
    expect(mapped.lifecycle).toBe('interrupted')
    expect(mapped.resumable).toBe(false)
    expect(canReviveLifecycle('stopped')).toBe(true)
  })
})
