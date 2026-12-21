/**
 * 模块10 · canonical 词汇对齐（2026-12-15 anyaforger-full-wiring U1b）。
 *
 * 纪律：黑盒仅观察/非关键路径；不参与运行期防呆，不构成死亡证据源；
 * 不新增任何判死/kill/终止/写会话终态能力。
 *
 * 契约对齐：
 * - `public/schema/session/session_lifecycle.schema.json` 2.0.0（lifecycle/liveness/suspend_kind/transport + terminal_resumable 三态）
 * - `public/schema/module17/state_envelope.schema.json` 1.0.0（unknown≠dead / transport-never-terminal / closed≠dead）
 */
import { describe, expect, it } from 'vitest'

import { FIVE_STATE_CANONICAL_BOUNDARY } from '../../shared/types'
import { BlackboxOrchestrator } from '../orchestrator'
import {
  BLACKBOX_IS_DEATH_EVIDENCE_SOURCE,
  BLACKBOX_NON_CRITICAL_PATH,
  BLACKBOX_SESSION_STATUS_DOMAIN,
  SESSION_STATUS_CANONICAL_MAP,
  mapSessionStatusToCanonicalAxes,
  type BlackboxHost,
  type SessionStatus
} from '../types'

const NOW = 1_789_720_000_000

const ALL_STATUSES: readonly SessionStatus[] = [
  'idle',
  'opening',
  'running',
  'stopping',
  'succeeded',
  'failed',
  'cancelled',
  'unknown'
]

function makeHost(childStatuses: Partial<Record<string, SessionStatus>>): BlackboxHost {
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
    sessions: {
      async listSessions() {
        return [
          { agentSessionId: 'ses-main', parentSessionId: null, updatedAtMs: NOW - 60_000 },
          ...Object.keys(childStatuses).map((id) => ({
            agentSessionId: id,
            parentSessionId: 'ses-main',
            updatedAtMs: NOW - 30_000
          }))
        ]
      },
      listActiveKernelSessionIds: () => [],
      childStatus: (id) => childStatuses[id] ?? 'unknown'
    },
    governance: { lockRoot: () => null }
  }
}

describe('黑盒仅观察/非关键路径声明（不判死、非死亡证据源）', () => {
  it('显式声明常量：BLACKBOX_NON_CRITICAL_PATH=true / BLACKBOX_IS_DEATH_EVIDENCE_SOURCE=false / observation-only', () => {
    expect(BLACKBOX_NON_CRITICAL_PATH).toBe(true)
    expect(BLACKBOX_IS_DEATH_EVIDENCE_SOURCE).toBe(false)
    expect(BLACKBOX_SESSION_STATUS_DOMAIN).toBe('observation-only')
  })

  it('orchestrator 不新增任何 terminate/kill/writeTerminal 能力（仅观察）', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    const surface = o as unknown as Record<string, unknown>
    for (const forbidden of ['terminate', 'kill', 'killSession', 'writeTerminal', 'terminateSession', 'abortSession']) {
      expect(surface[forbidden], `不得存在 ${forbidden}`).toBeUndefined()
    }
    // 观察面仍在（探针编排/事件注入行为不变）
    expect(typeof o.runPanelTier).toBe('function')
    expect(typeof o.appendKernelEvent).toBe('function')
  })
})

describe('SessionStatus（8 态）→ canonical 词汇映射（仅对齐，非运行期判据）', () => {
  it('cancelled → interrupted(resumable=false)：人类/治理终止，不折叠为 failed/succeeded', () => {
    expect(mapSessionStatusToCanonicalAxes('cancelled')).toEqual({
      lifecycle: 'interrupted',
      terminalResumable: false,
      observationOnly: true
    })
    expect(mapSessionStatusToCanonicalAxes('cancelled').lifecycle).not.toBe('failed')
    expect(mapSessionStatusToCanonicalAxes('cancelled').lifecycle).not.toBe('completed')
  })

  it('unknown → 观测未知（lifecycle=null，不判死/不压终态）', () => {
    const mapped = mapSessionStatusToCanonicalAxes('unknown')
    expect(mapped).toEqual({ lifecycle: null, terminalResumable: null, observationOnly: true })
    expect(mapped.lifecycle).not.toBe('failed')
    expect(mapped.lifecycle).not.toBe('completed')
    expect(mapped.lifecycle).not.toBe('interrupted')
    // unknown 不携带任何伪终态/可续语义
    expect(mapped.terminalResumable).toBeNull()
  })

  it('其余 6 态映射成文且全部 observationOnly', () => {
    expect(mapSessionStatusToCanonicalAxes('idle').lifecycle).toBe('starting')
    expect(mapSessionStatusToCanonicalAxes('opening').lifecycle).toBe('starting')
    expect(mapSessionStatusToCanonicalAxes('running').lifecycle).toBe('running')
    expect(mapSessionStatusToCanonicalAxes('stopping').lifecycle).toBe('running')
    expect(mapSessionStatusToCanonicalAxes('succeeded').lifecycle).toBe('completed')
    expect(mapSessionStatusToCanonicalAxes('failed').lifecycle).toBe('failed')
    for (const s of ALL_STATUSES) {
      expect(mapSessionStatusToCanonicalAxes(s).observationOnly).toBe(true)
      expect(SESSION_STATUS_CANONICAL_MAP[s]).toEqual(mapSessionStatusToCanonicalAxes(s))
    }
  })

  it('词表外输入 fail-closed 回退 unknown（不猜、不折成终态）', () => {
    expect(mapSessionStatusToCanonicalAxes('bogus' as SessionStatus)).toEqual({
      lifecycle: null,
      terminalResumable: null,
      observationOnly: true
    })
  })
})

describe('orchestrator 观测域原值透传：cancelled/unknown 不折叠、不计在飞', () => {
  it('sessionRing：cancelled/unknown 原值入快照，activeCount 不把它们算在飞', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({ 'ses-cancelled': 'cancelled', 'ses-unknown': 'unknown' })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    const cancelled = ring.sessions.find((s) => s.sessionId === 'ses-cancelled')!
    const unknown = ring.sessions.find((s) => s.sessionId === 'ses-unknown')!
    expect(cancelled.status).toBe('cancelled')
    expect(unknown.status).toBe('unknown')
    expect(unknown.status).not.toBe('failed')
    expect(ring.activeCount).toBe(0)
    // 映射仅用于词汇对齐；unknown 不得被映射为死亡/终态
    expect(mapSessionStatusToCanonicalAxes(unknown.status).lifecycle).toBeNull()
  })
})

describe('FiveState 边界：探针观测判定词表，不冒充 canonical lifecycle / 死亡证据', () => {
  it('五态全部标注 probe_observation / not_applicable / terminal=false / deathEvidence=false', () => {
    for (const s of ['ACTIVE', 'IDLE', 'ABSENT', 'UNKNOWN', 'FAILED'] as const) {
      const b = FIVE_STATE_CANONICAL_BOUNDARY[s]
      expect(b.domain).toBe('probe_observation')
      expect(b.canonicalLifecycle).toBe('not_applicable')
      expect(b.terminal).toBe(false)
      expect(b.deathEvidence).toBe(false)
    }
    expect(FIVE_STATE_CANONICAL_BOUNDARY.UNKNOWN.note).toContain('unknown≠dead')
    expect(FIVE_STATE_CANONICAL_BOUNDARY.UNKNOWN.note).toContain('不压终态')
    expect(FIVE_STATE_CANONICAL_BOUNDARY.FAILED.note).toContain('不冒充')
  })
})
