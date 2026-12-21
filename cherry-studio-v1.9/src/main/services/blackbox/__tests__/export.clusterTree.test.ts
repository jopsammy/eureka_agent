/**
 * 2026-10-25：README 人读摘要含集群树 UI 观测面（clusterTree）。
 *
 * 红先证：实现前 buildReadmeTxt 的 rendererProbe 段无 clusterTree 行 → `toContain('集群树 UI')`
 * 与计数字段断言红；本文件写在实现前（同日实测）。
 */
import { describe, expect, it } from 'vitest'

import { BringupRecorder, buildReadmeTxt } from '../export'
import type { BlackboxSnapshot } from '@eureka/blackbox'

const T0 = 1_789_800_000_000

function baseSnap(rendererProbe?: Record<string, unknown>): BlackboxSnapshot {
  return {
    meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion: '1.9.0', distMd5: { blackbox: null, idePanel: null } },
    processBus: [],
    chainLine: { pulseAgeMs: 420, state: 'continuous', T_path_ok_ms: 1500, asOfMs: T0 },
    sessionRing: { sessions: [], asOfMs: T0 },
    moduleMatrix: { cells: [], asOfMs: T0 },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
    eventTail: { events: [], seqCursor: 3, channelAlive: true, firstSeq: 1, droppedCount: 0, suppressedCount: 0, aggregatedCount: 0, asOfMs: T0 },
    ...(rendererProbe !== undefined ? { rendererProbe: { asOfMs: T0 - 400, ...rendererProbe } } : {}),
    selfState: { blackboxOnline: true }
  } as unknown as BlackboxSnapshot
}

const reading = {
  present: true,
  open: true,
  triggerState: 'active',
  triggerTip: '集群树',
  activeRootId: 'session_root',
  nodeCount: 3,
  runningCount: 2,
  terminatedCount: 1,
  selectedNodeId: 'session_child_1',
  terminalFactsCount: 1,
  archivedSnapshotCount: 4,
  buckets: { running: 2, blocked: 0, requested: 0, completed: 0, terminated: 1, unknown: 0 }
}

describe('README：集群树 UI 观测面', () => {
  it('在场 → 摘要含面板态/节点/运行/终止/选中/桶计数', () => {
    const readme = buildReadmeTxt(baseSnap({ clusterTree: reading }), new BringupRecorder(T0))
    expect(readme).toContain('集群树 UI（clusterTree）')
    expect(readme).toContain('面板打开')
    expect(readme).toContain('节点=3')
    expect(readme).toContain('运行=2')
    expect(readme).toContain('终止=1')
    expect(readme).toContain('选中=session_child_1')
    expect(readme).toContain('running=2')
    expect(readme).toContain('terminated=1')
    expect(readme).toContain('归档快照=4')
  })

  it('面板关闭 → open=false 且零计数（不伪造节点）', () => {
    const readme = buildReadmeTxt(
      baseSnap({
        clusterTree: {
          ...reading,
          open: false,
          present: false,
          triggerState: 'idle',
          activeRootId: null,
          nodeCount: 0,
          runningCount: 0,
          terminatedCount: 0,
          selectedNodeId: null,
          terminalFactsCount: 0,
          archivedSnapshotCount: 0,
          buckets: { running: 0, blocked: 0, requested: 0, completed: 0, terminated: 0, unknown: 0 }
        }
      }),
      new BringupRecorder(T0)
    )
    expect(readme).toContain('面板关闭')
    expect(readme).toContain('节点=0')
    expect(readme).toContain('运行=0')
  })

  it('无读数 → 显式 null 诚实行（不静默省略）', () => {
    const readme = buildReadmeTxt(baseSnap({}), new BringupRecorder(T0))
    expect(readme).toContain('集群树 UI（clusterTree）: 本包无读数')
  })
})
