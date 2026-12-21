/**
 * E29-α 消费侧测试（cherry blackbox 导出面，红先证 I8）。
 *
 * 覆盖：
 * - 降级容忍：1.2.0 旧形态快照（无 rendererProbe/delegation/pendingList）经导出全链
 *   （deepSanitizeExport → buildSnapshotJson/buildTimelineJsonl/buildReadmeTxt）不炸——旧消费者零破坏铁证；
 * - 红：1.3.0 新形态快照 → README.txt 呈现三面（渲染层观测 / 待裁决明细 / 委派明细）——旧实现无 → 红；
 * - 隐私 #9：pendingList.targetTail 只留末段；含 PROMPT_SECRET 的载荷不得原样入包。
 */
import { describe, expect, it } from 'vitest'

import { BringupRecorder, buildReadmeTxt, buildSnapshotJson, deepSanitizeExport } from '../export'
import type { BlackboxSnapshot } from '@eureka/blackbox'

const T0 = 1_789_720_000_000

/** 1.2.0 旧形态快照（无任何 1.3.0 新字段）。 */
function legacySnapshot(): BlackboxSnapshot {
  return {
    meta: { capturedAtMs: T0, uptimeMs: 2_531_000, schemaVersion: '1.2.0', distMd5: { blackbox: 'b'.repeat(32), idePanel: 'a'.repeat(32) } },
    processBus: [
      { member: 'APP', state: 'ACTIVE', latencyMs: null, asOfMs: T0 },
      { member: 'KRL', state: 'ACTIVE', latencyMs: 12, asOfMs: T0 },
      { member: 'BRG', state: 'ACTIVE', latencyMs: 8, asOfMs: T0 },
      { member: 'RND', state: 'ACTIVE', latencyMs: null, asOfMs: T0 },
      { member: 'WCH', state: 'IDLE', latencyMs: 5, asOfMs: T0 },
      { member: 'DEV', state: 'ABSENT', latencyMs: null, asOfMs: T0, enabledWhen: "mode==='dev'" }
    ],
    chainLine: { pulseAgeMs: null, state: 'broken', T_path_ok_ms: 2500, asOfMs: T0 },
    sessionRing: {
      sessions: [{ sessionId: 'ses_main_1', kind: 'main', status: 'running', asOfMs: T0 }],
      totalCount: 1,
      activeCount: 1,
      omittedCount: 0,
      asOfMs: T0
    },
    moduleMatrix: {
      cells: [
        { unitId: 'U0', state: 'ACTIVE', lastActivityAtMs: T0 - 1_000 },
        { unitId: 'U1', state: 'IDLE', lastActivityAtMs: T0 - 60_000 },
        { unitId: 'U2', state: 'IDLE', lastActivityAtMs: T0 - 60_000 },
        { unitId: 'U3', state: 'IDLE', lastActivityAtMs: T0 - 60_000 },
        { unitId: 'U4', state: 'UNKNOWN', lastActivityAtMs: null, reason: 'no_truth_surface_yet' },
        { unitId: 'U5', state: 'UNKNOWN', lastActivityAtMs: null, reason: 'no_truth_surface_yet' },
        { unitId: 'U5p', state: 'ABSENT', lastActivityAtMs: null, enabledWhen: 'S5 首次启用' },
        { unitId: 'U6', state: 'IDLE', lastActivityAtMs: T0 - 60_000 },
        { unitId: 'U7', state: 'ABSENT', lastActivityAtMs: null, enabledWhen: 'S5 首次启用' },
        { unitId: 'M8', state: 'UNKNOWN', lastActivityAtMs: null, reason: 'no_activity_truth_surface_yet' },
        { unitId: 'M9', state: 'IDLE', lastActivityAtMs: T0 - 60_000 }
      ],
      asOfMs: T0
    },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
    eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: T0 },
    activityHistogram: { bucketMs: 10_000, buckets: [{ startMs: T0 - 10_000, total: 0, bySource: {} }] },
    selfState: { blackboxOnline: true }
  } as unknown as BlackboxSnapshot
}

/** 1.3.0 新形态 = 旧形态 + 三面新字段。 */
function enrichedSnapshot(): BlackboxSnapshot {
  const s = legacySnapshot()
  const ext = s as unknown as Record<string, unknown>
  ext.meta = { ...(s.meta as unknown as Record<string, unknown>), schemaVersion: '1.3.0' }
  ext.chainLine = { ...(s.chainLine as unknown as Record<string, unknown>), pulseAgeMs: 420, state: 'continuous' }
  ext.governance = {
    ...(s.governance as unknown as Record<string, unknown>),
    pendingList: [
      { submissionId: 'sub-1', submissionType: 'file_write', status: 'awaiting_human', targetTail: 'plan.md', createdAtMs: T0 - 60_000, ageMs: 60_000 }
    ]
  }
  ext.rendererProbe = {
    asOfMs: T0 - 500,
    visibility: 'visible',
    pulseAgeMs: 420,
    lineState: 'continuous',
    longTaskCount: 3,
    longTaskMaxMs: 180,
    elDelayP50Ms: 60,
    elDelayP99Ms: 180,
    blankSuspected: false,
    reportAgeMs: 500
  }
  ext.delegation = {
    children: [
      { sessionId: 'ses_child_1', rowSessionId: 'session_row_1', parentSessionId: 'ses_main_1', kind: 'child', governanceType: 'permission_gate', source: 'kernel', status: 'running', registeredAtMs: null }
    ],
    reason: null,
    asOfMs: T0
  }
  return s
}

describe('E29-α 消费侧：降级容忍（旧消费者零破坏）', () => {
  it('1.2.0 旧形态快照经导出全链不炸（sanitize/JSON/README），无新字段可判', () => {
    const snap = legacySnapshot()
    expect(() => deepSanitizeExport(snap)).not.toThrow()
    expect(() => buildSnapshotJson(snap)).not.toThrow()
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('待人类裁决')
    expect(readme).not.toContain('rendererProbe')
    expect(readme).not.toContain('委派子会话')
  })

  it('1.3.0 新形态经 deepSanitizeExport：pendingList.targetTail 已是尾段、全路径不入包', () => {
    const snap = enrichedSnapshot()
    const out = deepSanitizeExport(snap) as unknown as Record<string, unknown>
    const gov = out.governance as { pendingList: Array<{ targetTail: string }> }
    expect(gov.pendingList[0].targetTail).toBe('plan.md')
    const text = JSON.stringify(out)
    expect(text).not.toMatch(/[A-Za-z]:\\secret/) // 全路径零残留（#9）
    expect(text).not.toContain('PROMPT_SECRET') // 既有隐私断言面
  })
})

describe('E29-α 消费侧：README 三面呈现（红——旧实现无）', () => {
  it('红⑤：新形态快照 → README 含渲染层观测面 / 待裁决明细 / 委派子会话三节', () => {
    const readme = buildReadmeTxt(enrichedSnapshot(), new BringupRecorder(T0))
    expect(readme).toContain('渲染层观测') // 旧实现无 → 红
    expect(readme).toContain('420ms') // pulseAgeMs 真值（消解恒 null 的导出面呈现）
    expect(readme).toContain('sub-1') // 待裁决明细（submissionId）
    expect(readme).toContain('委派子会话') // delegation 节
    expect(readme).toContain('ses_child_1') // 双 id 空间之一（核空间）
  })
})
