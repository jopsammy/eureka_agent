/**
 * E29-α 红先证测试（blackbox 导出补面 P0，I8 红先证纪律）。
 *
 * 设计真相源 = .trae/documents/20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md §2.3 P0。
 * 本文件先于实现落地（TDD 红→绿）：
 * - 红：渲染层上报通道缺失（rendererProbe 节缺席 / chainLine.pulseAgeMs 恒 null）；
 *       M8 真相面缺失（moduleMatrix.M8 恒 UNKNOWN）；治理·委派明细缺失（无 pendingList / delegation 节）。
 * - 绿判据（任务书 E29-α）：三面落地 + 降级容忍（新字段缺席可判、旧消费路径不炸）+ 基线零劣化。
 */
import { describe, expect, it } from 'vitest'

import { BlackboxOrchestrator } from '../orchestrator'
import type { BlackboxHost, SessionRingSource } from '../types'
import type { ProbeOutcome } from '../types'

// ------------------------------------------------------------------ 测试宿主（同 collector.test 形制）

const T0 = 1_789_720_000_000

function makeE29Host(overrides: {
  httpScript?: Record<string, ProbeOutcome>
  sessions?: SessionRingSource
  /** 1.7.0（E50-a）形态：{ children, sampledFrom } | null（DelegationSourceResult 投影，宽松 Record 形态）。 */
  delegation?: () => Promise<{ children: Array<Record<string, unknown>>; sampledFrom: string } | null>
  m8?: () => Record<string, unknown> | null
}): BlackboxHost {
  return {
    executors: {
      async http(endpoint) {
        return overrides.httpScript?.[endpoint] ?? { ok: true, latencyMs: 12 }
      },
      async tcp() {
        return { ok: true, latencyMs: 8 }
      },
      async internal() {
        return { ok: true, latencyMs: 5 }
      }
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 2_531_000,
    distMd5: () => ({ blackbox: 'b'.repeat(32), idePanel: 'a'.repeat(32) }),
    runtimeParams: (source: string) => (source === 'runtime.bridgeActualBase' ? 'http://127.0.0.1:8770' : null),
    channelAlive: () => true,
    sessions:
      overrides.sessions ?? {
        async listSessions() {
          return [
            { agentSessionId: 'ses_main_1', parentSessionId: null, updatedAtMs: T0 - 1_000 },
            { agentSessionId: 'ses_child_1', parentSessionId: 'ses_main_1', updatedAtMs: T0 - 2_000 }
          ]
        },
        listActiveKernelSessionIds: () => ['ses_main_1'],
        childStatus: (id) => (id === 'ses_child_1' ? 'running' : 'unknown')
      },
    governance: { lockRoot: () => null },
    // E29-α add-only 可选注入面（旧实现无 → 红）
    delegation: overrides.delegation ?? null ?? undefined,
    m8: overrides.m8 ?? null ?? undefined
  } as BlackboxHost
}

// ------------------------------------------------------------------ P0-A 渲染层观测面

describe('E29-α P0-A：渲染层观测面（rendererProbe + chainLine.pulseAgeMs 真值）', () => {
  it('红①：渲染层上报后快照含 rendererProbe 节且 chainLine.pulseAgeMs 填真实值（旧实现恒 null → 红）', async () => {
    const o = new BlackboxOrchestrator(makeE29Host({}))
    // 模拟渲染层 1Hz 上报（ipc blackbox:renderReport → orchestrator.ingestRendererReport）
    const o2 = o as unknown as { ingestRendererReport?: (r: unknown) => void }
    expect(typeof o2.ingestRendererReport).toBe('function') // 旧实现：undefined → 红（通道缺失铁证）
    o2.ingestRendererReport?.({
      asOfMs: T0 - 500,
      visibility: 'visible',
      pulseAgeMs: 420,
      lineState: 'continuous',
      longTaskCount: 3,
      longTaskMaxMs: 180,
      elDelayP50Ms: 60,
      elDelayP99Ms: 180,
      blankSuspected: false
    })
    const s = await o.getSnapshot()
    expect(s.rendererProbe).toBeDefined() // 旧实现：undefined → 红
    expect(s.rendererProbe!.pulseAgeMs).toBe(420)
    expect(s.rendererProbe!.visibility).toBe('visible')
    expect(s.chainLine.pulseAgeMs).toBe(420) // 消解恒 null（设计档 §2.3 P0-A）
    expect(s.chainLine.state).toBe('continuous')
  })

  it('降级容忍：无上报 → rendererProbe 缺席 + chainLine 保持 null/broken fail-closed（既有语义不变）', async () => {
    const o = new BlackboxOrchestrator(makeE29Host({}))
    const s = await o.getSnapshot()
    expect(s.rendererProbe).toBeUndefined() // 缺席可判（消费方 'rendererProbe' in snapshot 判降级）
    expect(s.chainLine.pulseAgeMs).toBeNull()
    expect(s.chainLine.state).toBe('broken')
  })

  it('reportAgeMs 新鲜度可判（快照时刻 − 上报时刻）', async () => {
    const o = new BlackboxOrchestrator(makeE29Host({}))
    ;(o as unknown as { ingestRendererReport: (r: unknown) => void }).ingestRendererReport({ asOfMs: T0 - 3_500, pulseAgeMs: 300 })
    const s = await o.getSnapshot()
    expect(s.rendererProbe!.reportAgeMs).toBe(3_500) // > 2×1Hz 周期 = 通道疑似断流可判
  })
})

// ------------------------------------------------------------------ P0-B M8 真相面

describe('E29-α P0-B：M8 真相面（moduleMatrix.M8 消除恒 UNKNOWN）', () => {
  it('红②：宿主 m8 源在场 → M8 真实态（ACTIVE/IDLE），不再是 UNKNOWN/no_activity_truth_surface_yet', async () => {
    const o = new BlackboxOrchestrator(
      makeE29Host({
        m8: () => ({ watcherState: 'running', desiredRoots: ['d:/repo/a'], watchedRoots: ['d:/repo/a'], lastFrameAtMs: T0 - 1_000 })
      })
    )
    const s = await o.getSnapshot()
    const m8 = s.moduleMatrix.cells.find((c) => c.unitId === 'M8')!
    expect(m8.state).not.toBe('UNKNOWN') // 旧实现：恒 UNKNOWN → 红
    expect(['ACTIVE', 'IDLE']).toContain(m8.state)
    expect(m8.lastActivityAtMs).not.toBeNull()
  })

  it('降级容忍：宿主无 m8 源 → M8 保持 UNKNOWN + reason（诚实语义不变）', async () => {
    const o = new BlackboxOrchestrator(makeE29Host({}))
    const s = await o.getSnapshot()
    const m8 = s.moduleMatrix.cells.find((c) => c.unitId === 'M8')!
    expect(m8.state).toBe('UNKNOWN')
    expect(m8.reason).toBe('no_activity_truth_surface_yet')
  })
})

// ------------------------------------------------------------------ P0-C 治理·委派明细

describe('E29-α P0-C：治理·委派明细（pendingList + delegation 节）', () => {
  const pendingScript: Record<string, ProbeOutcome> = {
    'GET http://127.0.0.1:8770/api/blackbox/pending': {
      ok: true,
      latencyMs: 10,
      data: {
        data: {
          pending: [
            { submissionId: 'sub-1', status: 'awaiting_human', submissionType: 'file_write', target: 'd:/secret/path/plan.md', createdAt: T0 - 60_000 },
            { submissionId: 'sub-2', status: 'awaiting_human' }
          ]
        }
      }
    }
  }

  it('红③：N4 pending 明细 → governance.pendingList（submissionId 可判、target 脱敏留尾段、ageMs 如实）', async () => {
    const o = new BlackboxOrchestrator(makeE29Host({ httpScript: pendingScript }))
    o.setPanelOpen(true)
    await o.runPanelTier()
    const s = await o.getSnapshot()
    expect(s.governance.pendingList).toBeDefined() // 旧实现：undefined → 红
    expect(s.governance.pendingList!.length).toBe(2)
    expect(s.governance.pendingList![0].submissionId).toBe('sub-1')
    expect(s.governance.pendingList![0].targetTail).toBe('plan.md') // #9 脱敏：路径只留末段
    expect(s.governance.pendingList![0].ageMs).toBe(60_000)
    expect(s.governance.pendingCount).toBe(2) // pendingCount 保留不删（add-only 铁证）
  })

  it('降级容忍：pending 探针未跑 → pendingList null + pendingCount null（同因不可达，不省略）', async () => {
    const o = new BlackboxOrchestrator(makeE29Host({}))
    const s = await o.getSnapshot()
    expect(s.governance.pendingCount).toBeNull()
    expect(s.governance.pendingList).toBeNull() // 缺席可判，与 pendingCount 同因
  })

  it('红④：delegation 节 = active 主会话的委派子会话明细（双 id 空间显式并排）', async () => {
    const o = new BlackboxOrchestrator(
      makeE29Host({
        delegation: async () => ({
          children: [
            {
              sessionId: 'ses_child_1',
              rowSessionId: 'session_row_1',
              parentSessionId: 'ses_main_1',
              kind: 'child' as const,
              governanceType: 'permission_gate',
              source: 'kernel',
              status: 'running'
            }
          ],
          sampledFrom: 'active_turns' as const
        })
      })
    )
    const s = await o.getSnapshot()
    expect(s.delegation).toBeDefined() // 旧实现：undefined → 红
    expect(s.delegation!.children).toHaveLength(1)
    const c = s.delegation!.children[0]
    expect(c.sessionId).toBe('ses_child_1') // 核空间
    expect(c.rowSessionId).toBe('session_row_1') // cherry 空间（OB-34 id 混用可机械判）
    expect(c.governanceType).toBe('permission_gate')
    expect(s.delegation!.sampledFrom).toBe('active_turns') // 1.7.0（E50-a）：口径透传
  })

  it('降级容忍：无 active 且回退后仍无子会话 → delegation.children 空数组 + reason=no_active_parent（不缺席不伪造）', async () => {
    // 1.7.0（E50-a）连带改写：DelegationSource 返回形态升级为 { children, sampledFrom }；
    // 返回 null 的语义 = 「无 active 且回退采样后仍无任何子会话」（旧语义「无 active 即恒空」
    // 正是 SA0 实证的缺陷行为——回退采样在 cherry 侧实现，本用例钉降级容仍在）。
    const o = new BlackboxOrchestrator(
      makeE29Host({
        delegation: async () => null
      })
    )
    const s = await o.getSnapshot()
    expect(s.delegation).toBeDefined()
    expect(s.delegation!.children).toEqual([])
    expect(s.delegation!.reason).toBe('no_active_parent')
    expect(s.delegation!.sampledFrom).toBeNull()
  })
})
