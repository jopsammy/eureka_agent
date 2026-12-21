/**
 * P0-B（f13 T9-N6b）：M8 真相面渲染层回退（红先证，I8）。
 *
 * 假闭合风险 = 「M8 非 UNKNOWN 是否只是 watcher 恰在场的巧合」——本测试钉住：
 * 宿主无 m8 watcher 源、但渲染层上报帧携带 IDE 活动面时，M8 仍须有真相面（非 UNKNOWN）。
 * 即模块8 埋点（五指标）= M8 的第二真相面，消除「面板未开 → watcher 未建 → M8 恒 UNKNOWN」。
 *
 * 红先证：改前 orchestrator M8 仅认 host.m8() → 无源即 UNKNOWN/no_activity_truth_surface_yet → 断言红。
 */
import { describe, expect, it } from 'vitest'

import { BlackboxOrchestrator } from '../orchestrator'
import type { BlackboxHost, ProbeOutcome } from '../types'

const T0 = 1_789_720_000_000

function makeHost(): BlackboxHost {
  return {
    executors: {
      async http(): Promise<ProbeOutcome> {
        return { ok: true, latencyMs: 12 }
      },
      async tcp(): Promise<ProbeOutcome> {
        return { ok: true, latencyMs: 8 }
      },
      async internal(): Promise<ProbeOutcome> {
        return { ok: true, latencyMs: 5 }
      }
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: false, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 2_531_000,
    distMd5: () => ({ blackbox: 'b'.repeat(32), idePanel: 'a'.repeat(32) }),
    runtimeParams: (source: string) => (source === 'runtime.bridgeActualBase' ? 'http://127.0.0.1:8770' : null),
    channelAlive: () => true,
    sessions: {
      async listSessions() {
        return []
      },
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'unknown' as const
    },
    governance: { lockRoot: () => null }
    // 无 m8 源（watcher host 未建 = 面板从未打开）
  }
}

function ingest(o: BlackboxOrchestrator, report: Record<string, unknown>): void {
  ;(o as unknown as { ingestRendererReport: (r: unknown) => void }).ingestRendererReport({ asOfMs: T0, ...report })
}

describe('P0-B：M8 真相面渲染层回退（IDE 活动面五指标）', () => {
  it('红：无 m8 watcher 源 + 上报帧含 IDE 活动 → M8 非 UNKNOWN（改前恒 UNKNOWN → 红）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    ingest(o, {
      visibility: 'visible',
      revealRequests: 1,
      treeNodesLoaded: 12,
      editorOpenCount: 1,
      lastRevealPathTail: 'e25b2_probe.md',
      lastRevealSource: 'chat_ref'
    })
    const s = await o.getSnapshot()
    const m8 = s.moduleMatrix.cells.find((c) => c.unitId === 'M8')!
    expect(m8.state).not.toBe('UNKNOWN') // 改前：UNKNOWN → 红
    expect(['ACTIVE', 'IDLE']).toContain(m8.state)
    expect(m8.lastActivityAtMs).not.toBeNull()
  })

  it('降级容忍：无 m8 源 + 无上报 → M8 保持 UNKNOWN/no_activity_truth_surface_yet（诚实语义不变）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    const s = await o.getSnapshot()
    const m8 = s.moduleMatrix.cells.find((c) => c.unitId === 'M8')!
    expect(m8.state).toBe('UNKNOWN')
    expect(m8.reason).toBe('no_activity_truth_surface_yet')
  })

  it('优先 watcher 源：m8 源在场时以 watcher 真值判定（渲染回退不覆盖既有真相面）', async () => {
    const host = makeHost()
    host.m8 = () => ({ watcherState: 'RUNNING', isHung: false, lastHeartbeatAtMs: T0 - 1_000, lastFrameAtMs: T0 - 1_000, watchedRoots: [] })
    const o = new BlackboxOrchestrator(host)
    ingest(o, { revealRequests: 0, treeNodesLoaded: 0, editorOpenCount: 0 })
    const s = await o.getSnapshot()
    const m8 = s.moduleMatrix.cells.find((c) => c.unitId === 'M8')!
    expect(['ACTIVE', 'IDLE']).toContain(m8.state)
    expect(m8.lastActivityAtMs).toBe(T0 - 1_000) // watcher 真值优先
  })
})
