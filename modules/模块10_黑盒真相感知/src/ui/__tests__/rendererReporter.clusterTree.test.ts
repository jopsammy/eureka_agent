/**
 * 通道 A（2026-10-25）：rendererReport 帧携带 clusterTree（与既有 u6Card/promptSubmit 同构）。
 *
 * 红先证：实现前 `RendererReporterDeps` 无 `readClusterTree` → 组帧不含 `clusterTree` → 红。
 */
import { describe, expect, it } from 'vitest'

import type { ClusterTreeReading } from '../../collector/types'
import { createRendererReporter, type RendererReporterDeps } from '../rendererReporter'

function baseDeps(overrides: Partial<RendererReporterDeps> = {}): RendererReporterDeps {
  return {
    send: () => undefined,
    nowMs: () => 1_000_000,
    readPulse: () => ({ pulseAgeMs: 512, line: 'continuous' as const }),
    getVisibility: () => 'visible',
    probeBlankSuspected: () => false,
    hydratedAtMs: 900_000,
    ...overrides
  }
}

const reading: ClusterTreeReading = {
  present: true,
  open: true,
  triggerState: 'active',
  triggerTip: '集群树',
  activeRootId: 'session_root',
  nodeCount: 2,
  runningCount: 1,
  terminatedCount: 1,
  selectedNodeId: 'session_child',
  terminalFactsCount: 1,
  archivedSnapshotCount: 3,
  buckets: { running: 1, blocked: 0, requested: 0, completed: 0, terminated: 1, unknown: 0 }
}

describe('rendererReporter：clusterTree 随帧上报', () => {
  it('dep 在场 → 帧内 clusterTree 与读数一致', () => {
    const report = createRendererReporter(baseDeps({ readClusterTree: () => reading })).report()
    expect(report.clusterTree).toEqual(reading)
  })

  it('dep 缺席 → 不写键（可选字段缺席即诚实降级）', () => {
    expect('clusterTree' in createRendererReporter(baseDeps()).report()).toBe(false)
  })

  it('dep 返回 null（UI 锚点不存在）→ 不写键', () => {
    expect('clusterTree' in createRendererReporter(baseDeps({ readClusterTree: () => null })).report()).toBe(false)
  })
})
