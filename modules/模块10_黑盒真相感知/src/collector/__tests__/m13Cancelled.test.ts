/**
 * M13 H1=A：`cancelled` = 人类/治理终止的非失败终态（snapshot.schema @1.9.0 MINOR）。
 *
 * 契约真相源：`public/schema/blackbox/snapshot.schema.json` @1.9.0——
 *   `sessionRing.sessions[].status` enum 增 `cancelled`；`stateTimeline.transitions[].to`
 *   coordinator 域同增（H1=A：人类终止 ≠ 失败，读取方不得折叠成 failed/succeeded）。
 *
 * RED（改前）：`SessionStatus` 未含 `cancelled` → 本文件类型面直接拒收（typecheck 红，
 *   见 test_reports/f36/kernel_m13/blackbox_1_9_0/ REPORT 的 RED 段）。
 * GREEN（改后）：编排层 sessionRing 原值透传 + 面板投影零折叠（cancelled 不入 A 层在飞）。
 */
import { describe, expect, it } from 'vitest'

import { BlackboxOrchestrator } from '../orchestrator'
import type { BlackboxHost, SessionRingSource, SessionStatus } from '../types'
import type { BlackboxSnapshot } from '../types'
import { projectPanelView } from '../../ui/panelModel'

const NOW = 1_789_720_000_000

// 类型面 RED 锚点：契约枚举必须承认 cancelled（改前 tsc 在此报错）
const CANCELLED: SessionStatus = 'cancelled'

function makeHost(childStatus: SessionStatus): BlackboxHost {
  const sessions: SessionRingSource = {
    async listSessions() {
      return [
        { agentSessionId: 'ses-main', parentSessionId: null, updatedAtMs: NOW - 60_000 },
        { agentSessionId: 'ses-child', parentSessionId: 'ses-main', updatedAtMs: NOW - 30_000 }
      ]
    },
    listActiveKernelSessionIds: () => [],
    childStatus: (id) => (id === 'ses-child' ? childStatus : 'unknown')
  }
  return {
    executors: {
      async http() {
        return { ok: true, latencyMs: 5 }
      },
      async tcp() {
        return { ok: true, latencyMs: 5 }
      },
      async internal() {
        return { ok: true, latencyMs: 5 }
      }
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: false, implemented: true }),
    nowMs: () => NOW,
    uptimeMs: () => 1_000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    channelAlive: () => true,
    sessions,
    governance: { lockRoot: () => null }
  }
}

function panelSnapshot(status: SessionStatus): BlackboxSnapshot {
  return {
    meta: { capturedAtMs: NOW, uptimeMs: 1_000, schemaVersion: '1.10.0', distMd5: { blackbox: null, idePanel: null } },
    processBus: [],
    chainLine: { pulseAgeMs: null, state: 'continuous', T_path_ok_ms: 1500, asOfMs: NOW },
    sessionRing: {
      sessions: [
        { sessionId: 'ses-main', parentSessionId: null, kind: 'main', status: 'running', asOfMs: NOW },
        { sessionId: 'ses-child', parentSessionId: 'ses-main', kind: 'child', status, asOfMs: NOW }
      ],
      totalCount: 2,
      activeCount: 1,
      omittedCount: 0,
      asOfMs: NOW
    },
    moduleMatrix: { cells: [], asOfMs: NOW },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: NOW },
    eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: NOW },
    selfState: { blackboxOnline: true }
  }
}

describe('M13 H1=A：cancelled 透传（不折叠成 failed/succeeded）', () => {
  it('编排层 sessionRing：cancelled 原值入快照，且不计入 A 层在飞（activeCount=0）', async () => {
    const o = new BlackboxOrchestrator(makeHost(CANCELLED))
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    const child = ring.sessions.find((s) => s.sessionId === 'ses-child')!
    expect(child.status).toBe('cancelled')
    expect(child.status).not.toBe('failed')
    expect(child.status).not.toBe('succeeded')
    // cancelled 是终态：既非在飞、也不是失败——只由 status 原值承载
    expect(ring.activeCount).toBe(0)
    expect(ring.totalCount).toBe(2)
  })

  it('面板投影：status 原值透传（零折叠）', () => {
    const v = projectPanelView(panelSnapshot(CANCELLED), {
      stage: 'idle',
      label: '',
      atMs: null,
      path: null,
      error: null
    })
    const child = v.areaB.sessions.find((s) => s.sessionId === 'ses-child')!
    expect(child.status).toBe('cancelled')
    expect(child.status).not.toBe('failed')
    expect(child.status).not.toBe('succeeded')
  })
})
