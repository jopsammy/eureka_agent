/**
 * 模块17 叶2 · `NodeLifecycle ↔ 内核 lifecycle` 映射成文（基线 §二2.2）—— 红先证。
 *
 * 契约：`.trae/documents/20261213_模块17_三套状态词汇映射基线.md` §二2.2。
 * 纪律：`unknown` = 未判定（不得压扁为任一终态）；`stopped` = 终态族 + reason；不改 9 态状态机行为。
 */
import { describe, expect, it } from 'vitest'

import {
  nodeLifecycleToKernelLifecycle,
  type NodeLifecycleView
} from '../view/ClusterTreeCardModel'

const view = (
  lifecycle: NodeLifecycleView['lifecycle'],
  stoppedReason: NodeLifecycleView['stoppedReason'] = null
): NodeLifecycleView => ({ lifecycle, stoppedReason })

describe('NodeLifecycle ↔ lifecycle 映射（基线 §二2.2）', () => {
  it('preparing ↔ starting；running ↔ running（进度落 liveness 子轴；NodeLifecycle 粒度不臆造 liveness）', () => {
    expect(nodeLifecycleToKernelLifecycle(view('preparing'))).toEqual({
      lifecycle: 'starting',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('running'))).toEqual({
      lifecycle: 'running',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
  })

  it('stopped 原因 → 终态族：completed / failed / interrupted', () => {
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'completed')).lifecycle).toBe('completed')
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'failed')).lifecycle).toBe('failed')
  })

  it('terminated / human_terminated ⇒ interrupted(resumable=false)，显式终止不复活', () => {
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'terminated'))).toEqual({
      lifecycle: 'interrupted',
      resumable: false,
      liveness: null,
      suspendKind: null
    })
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'human_terminated'))).toEqual({
      lifecycle: 'interrupted',
      resumable: false,
      liveness: null,
      suspendKind: null
    })
  })

  it('mechanical_stop ⇒ interrupted，但 resumable 不臆测（null）', () => {
    expect(nodeLifecycleToKernelLifecycle(view('stopped', 'mechanical_stop'))).toEqual({
      lifecycle: 'interrupted',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
  })

  it('unknown ⇒ 未判定（不得压扁为 failed / interrupted / completed / stopped）', () => {
    const mapped = nodeLifecycleToKernelLifecycle(view('unknown'))
    expect(mapped.lifecycle).toBe('unknown')
    expect(mapped.lifecycle).not.toBe('failed')
    expect(mapped.lifecycle).not.toBe('interrupted')
    expect(mapped.lifecycle).not.toBe('completed')
    expect(mapped.resumable).toBeNull()
    expect(mapped.liveness).toBeNull()
    expect(mapped.suspendKind).toBeNull()
  })

  it('stopped 无原因 ⇒ 保守归 interrupted(resumable=null)，不臆测可续', () => {
    expect(nodeLifecycleToKernelLifecycle(view('stopped', null))).toEqual({
      lifecycle: 'interrupted',
      resumable: null,
      liveness: null,
      suspendKind: null
    })
  })
})
