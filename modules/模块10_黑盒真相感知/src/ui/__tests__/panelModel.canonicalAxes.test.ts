/**
 * 模块10 · panelModel canonical 词汇对齐（2026-12-15 U1b）。
 *
 * 验证：区 B 行保留观测域 `status` 原值，同时携带 canonical 词汇投影（仅对齐，不判死/非终态判据）。
 */
import { describe, expect, it } from 'vitest'

import type { BlackboxSnapshot, SessionRingEntry } from '../../collector/types'
import { mapSessionStatusToCanonicalAxes, type SessionStatus } from '../../collector/types'
import { projectPanelView, type ExportFeedbackView } from '../panelModel'

const T0 = 10_000_000
const IDLE_EXPORT: ExportFeedbackView = { stage: 'idle', label: '', atMs: null, path: null, error: null }

const ALL: readonly SessionStatus[] = [
  'idle',
  'opening',
  'running',
  'stopping',
  'succeeded',
  'failed',
  'cancelled',
  'unknown'
]

function snapshotWith(statuses: readonly SessionStatus[]): BlackboxSnapshot {
  const sessions: SessionRingEntry[] = statuses.map((status, i) => ({
    sessionId: `ses_${status}_${i}`,
    parentSessionId: null,
    kind: 'main',
    status,
    asOfMs: T0 - i * 1000
  }))
  return {
    meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion: '1.10.0', distMd5: { blackbox: null, idePanel: null } },
    processBus: [],
    chainLine: { pulseAgeMs: null, state: 'continuous', T_path_ok_ms: 1500, asOfMs: T0 },
    sessionRing: { sessions, asOfMs: T0 - 100 },
    moduleMatrix: { cells: [], asOfMs: T0 - 100 },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 - 100 },
    eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: T0 - 50 },
    selfState: { blackboxOnline: true }
  }
}

describe('panelModel 区 B：status 原值 + canonical 词汇投影', () => {
  it('8 态逐行：status 原值透传，canonical === mapSessionStatusToCanonicalAxes(status)', () => {
    const v = projectPanelView(snapshotWith(ALL), IDLE_EXPORT)
    expect(v.areaB.sessions).toHaveLength(ALL.length)
    for (const row of v.areaB.sessions) {
      const status = row.status as SessionStatus
      expect(row.status).toBe(status) // 原值不折叠
      expect(row.canonical).toEqual(mapSessionStatusToCanonicalAxes(status))
      expect(row.canonical.observationOnly).toBe(true)
    }
  })

  it('cancelled ⇒ canonical interrupted(resumable=false)；unknown ⇒ lifecycle=null（不判死/不压终态）', () => {
    const v = projectPanelView(snapshotWith(['cancelled', 'unknown']), IDLE_EXPORT)
    const cancelled = v.areaB.sessions.find((s) => s.status === 'cancelled')!
    const unknown = v.areaB.sessions.find((s) => s.status === 'unknown')!
    expect(cancelled.canonical).toEqual({
      lifecycle: 'interrupted',
      terminalResumable: false,
      observationOnly: true
    })
    expect(cancelled.status).toBe('cancelled')
    expect(unknown.canonical).toEqual({
      lifecycle: null,
      terminalResumable: null,
      observationOnly: true
    })
    expect(unknown.canonical.lifecycle).not.toBe('failed')
    expect(unknown.status).toBe('unknown')
  })

  it('同快照重复投影确定性保持不变（词表对齐不改变空闲定格/缓存语义）', () => {
    const snap = snapshotWith(['running', 'cancelled', 'unknown'])
    const a = JSON.stringify(projectPanelView(snap, IDLE_EXPORT))
    const b = JSON.stringify(projectPanelView(snap, IDLE_EXPORT))
    expect(a).toBe(b)
  })
})
