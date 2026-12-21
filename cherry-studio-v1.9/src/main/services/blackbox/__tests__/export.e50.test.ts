/**
 * E50（f14 / F14c / SB7+ / OB-55）消费侧红先证测试（cherry blackbox 导出面）。
 *
 * 四子项的消费面：
 * - E50-b：README.txt 人读摘要含 promptSubmit 行（E31 未闭合项 4——数据在 snapshot，
 *   摘要看不到）；
 * - E50-c：app_log_tail 去噪（2Hz isRunning check debug 淹没 200 行预算的 88%——
 *   基线实测 evidence/SB7+/e50/e50c_noise_baseline.txt：noise 176/200）+ 去噪透明统计头；
 * - E50-d：README 含 watcher 自激对照段（desiredRoots vs watchedRoots + 畸形根标注 +
 *   aggregatedCount 引用）；
 * - E50-a：delegation 回退采样（运行期红 = SA0 导出包实物 children=[] + no_active_parent；
 *   机械面 = delegationSampling.test.ts）。
 *
 * 红先证（I8）：本文件写在实现前——旧 buildReadmeTxt 无 promptSubmit 行 / 无 watcher
 * 对照段、旧 buildAppLogTail 无去噪统计 → 行为红（非 import 红，可归因）。
 */
import { describe, expect, it } from 'vitest'

import { BringupRecorder, buildAppLogTail, buildReadmeTxt } from '../export'
import type { BlackboxSnapshot } from '@eureka/blackbox'

const T0 = 1_789_760_000_000

/** 最小快照骨架（rendererProbe / watcherAudit / delegation 可注入）。 */
function baseSnap(sections: { rendererProbe?: Record<string, unknown>; watcherAudit?: Record<string, unknown>; delegation?: Record<string, unknown> }): BlackboxSnapshot {
  return {
    meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion: '1.7.0', distMd5: { blackbox: null, idePanel: null } },
    processBus: [],
    chainLine: { pulseAgeMs: 420, state: 'continuous', T_path_ok_ms: 1500, asOfMs: T0 },
    sessionRing: { sessions: [], asOfMs: T0 },
    moduleMatrix: { cells: [], asOfMs: T0 },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
    eventTail: { events: [], seqCursor: 3, channelAlive: true, firstSeq: 1, droppedCount: 0, suppressedCount: 297, aggregatedCount: 32490, asOfMs: T0 },
    ...(sections.rendererProbe !== undefined ? { rendererProbe: { asOfMs: T0 - 400, ...sections.rendererProbe } } : {}),
    ...(sections.delegation !== undefined ? { delegation: sections.delegation } : {}),
    ...(sections.watcherAudit !== undefined ? { watcherAudit: sections.watcherAudit } : {}),
    selfState: { blackboxOnline: true }
  } as unknown as BlackboxSnapshot
}

// ------------------------------------------------------------------ E50-b：README promptSubmit 行

describe('E50-b：README 人读摘要含 promptSubmit 行', () => {
  it('红（旧模板无此行）→ 绿：成功态行含 intent/accepted/submitCount/failCount', () => {
    const snap = baseSnap({
      rendererProbe: { promptSubmit: { intent: true, accepted: true, error: null, atMs: T0 - 900, submitCount: 8, failCount: 0 } }
    })
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toMatch(/prompt/i) // 行标题在场（旧实现：rendererProbe 段无 promptSubmit → 红）
    expect(readme).toContain('submit=8')
    expect(readme).toContain('fail=0')
    expect(readme).toContain('accepted=true')
  })

  it('失败态：accepted=false + error 类别词呈现', () => {
    const snap = baseSnap({
      rendererProbe: { promptSubmit: { intent: true, accepted: false, error: 'http_500', atMs: T0 - 800, submitCount: 2, failCount: 1 } }
    })
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('accepted=false')
    expect(readme).toContain('http_500')
  })

  it('在途中间态：accepted=null 显式（诚实三值）', () => {
    const snap = baseSnap({
      rendererProbe: { promptSubmit: { intent: true, accepted: null, error: null, atMs: T0 - 100, submitCount: 1, failCount: 0 } }
    })
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('accepted=null')
  })

  it('降级容忍：无 promptSubmit（旧形态/未提交）→ 显式缺席行（不伪造、不炸）', () => {
    const snap = baseSnap({ rendererProbe: { pulseAgeMs: 420, lineState: 'continuous' } })
    expect(() => buildReadmeTxt(snap, new BringupRecorder(T0))).not.toThrow()
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toMatch(/prompt[^\n]*（无读数|未提交|缺席|null/i) // 缺席显式（旧实现：无行 → 红）
  })
})

// ------------------------------------------------------------------ E50-c：app_log_tail 去噪

describe('E50-c：app_log_tail 去噪（isRunning check debug 过滤 + 透明统计头）', () => {
  const noiseLine = (ts: string) => `{"hasServer":true,"isListening":true,"level":"debug","message":"isRunning check","result":true,"timestamp":"${ts}"}`
  const infoLine = (msg: string, ts: string) => `{"agentId":"agent_x","level":"info","message":"${msg}","timestamp":"${ts}"}`

  it('红（旧无去噪）→ 绿：噪声行被滤除、信息行保留', () => {
    const input = [
      noiseLine('2026-09-30 12:43:36'),
      noiseLine('2026-09-30 12:43:37'),
      infoLine('Child sessions listed', '2026-09-30 12:45:01'),
      noiseLine('2026-09-30 12:45:02'),
      infoLine('API request completed', '2026-09-30 12:45:03')
    ]
    // 新签名：{ lines, rawTailCount, noiseFiltered }（旧签名收 string[]——对象形态下旧行为不匹配 → 红）
    const out = buildAppLogTail({ lines: input, rawTailCount: input.length, noiseFiltered: 3 })
    expect(out).not.toContain('"message":"isRunning check"') // 噪声 JSON 行零残留（统计头说明文字除外——透明性要求其在场；旧实现全量直出 → 红）
    expect(out).toContain('Child sessions listed')
    expect(out).toContain('API request completed')
  })

  it('透明统计头：raw_tail / noise_filtered / kept 三计数在场（去噪不静默）', () => {
    const out = buildAppLogTail({ lines: [infoLine('A', 't1')], rawTailCount: 200, noiseFiltered: 176 })
    expect(out).toContain('raw_tail=200')
    expect(out).toContain('noise_filtered(isRunning check debug)=176')
    expect(out).toContain('kept=1')
  })

  it('窄规则：非 isRunning 的 debug 行不误杀（如 Listing child sessions）', () => {
    const input = [
      `{"level":"debug","message":"Listing child sessions","timestamp":"t1"}`,
      noiseLine('t2'),
      `{"level":"debug","message":"Listing agents","timestamp":"t3"}`
    ]
    const out = buildAppLogTail({ lines: input, rawTailCount: 3, noiseFiltered: 1 })
    expect(out).toContain('Listing child sessions')
    expect(out).toContain('Listing agents')
    expect(out).not.toContain('"message":"isRunning check"') // 噪声 JSON 行零残留（说明文字除外）
  })

  it('降级容忍：null 源 → unavailable 说明行（既有语义保持）', () => {
    const out = buildAppLogTail(null)
    expect(out).toContain('status=unavailable')
    expect(out).toContain('源不可达')
  })
})

// ------------------------------------------------------------------ E50-d：README watcher 自激对照段

describe('E50-d：README 含 watcher 自激对照段（desired vs watched + 畸形根标注）', () => {
  it('红（旧模板无此段）→ 绿：对照行 + 畸形根标注 + aggregatedCount 引用', () => {
    const snap = baseSnap({
      watcherAudit: {
        desiredRoots: ['d:\\eureka_agent', 'd:\\sandbox'],
        watchedRoots: ['d:\\eureka_agent', 'd:sandbox', 'eureka_agent'],
        rootsDiff: { missing: ['d:\\sandbox'], extra: ['d:sandbox', 'eureka_agent'] },
        malformedRoots: [
          { root: 'd:sandbox', issue: 'missing_separator', scope: 'watched' },
          { root: 'eureka_agent', issue: 'not_absolute', scope: 'watched' }
        ],
        watchedCount: 3,
        asOfMs: T0
      }
    })
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toMatch(/watcher/i) // 段标题在场（旧实现：无 → 红）
    expect(readme).toContain('missing=1') // rootsDiff.missing 计数
    expect(readme).toContain('extra=2') // rootsDiff.extra 计数（整仓被观测信号）
    expect(readme).toContain('d:sandbox') // 畸形根呈现（脱敏不改形——畸形自证）
    expect(readme).toContain('missing_separator') // 畸形类别词
    expect(readme).toContain('32490') // aggregatedCount 引用（自激强度信号回链 eventTail）
  })

  it('对照一致（desired==watched 且无畸形）→ 无差异行 + 无畸形行（不虚报）', () => {
    const snap = baseSnap({
      watcherAudit: {
        desiredRoots: ['d:\\eureka_agent'],
        watchedRoots: ['d:\\eureka_agent'],
        rootsDiff: { missing: [], extra: [] },
        malformedRoots: [],
        watchedCount: 1,
        asOfMs: T0
      }
    })
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('missing=0')
    expect(readme).toContain('extra=0')
    expect(readme).not.toContain('missing_separator')
    expect(readme).not.toContain('not_absolute')
  })

  it('降级容忍：无 watcherAudit（旧形态/m8 缺席）→ 不炸、无对照段', () => {
    const snap = baseSnap({})
    expect(() => buildReadmeTxt(snap, new BringupRecorder(T0))).not.toThrow()
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).not.toMatch(/watcher 自激对照/)
  })
})

// ------------------------------------------------------------------ E50-a：README delegation 口径呈现

describe('E50-a：README 委派行含采样口径（sampledFrom）', () => {
  it('回退口径呈现：sampledFrom=recent_main_fallback 显式（不冒充 active）', () => {
    const snap = baseSnap({
      delegation: {
        children: [
          { sessionId: 'ses_c1', rowSessionId: 'row_1', parentSessionId: 'row_main', kind: 'child', governanceType: null, source: 'delegation', status: 'succeeded', registeredAtMs: null }
        ],
        sampledFrom: 'recent_main_fallback',
        asOfMs: T0
      }
    })
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('recent_main_fallback') // 口径显式（旧实现：无 → 红）
    expect(readme).toMatch(/委派子会话[^\n]*1 条/)
  })

  it('active 口径呈现 + 降级（no_active_parent）不炸', () => {
    const snapActive = baseSnap({
      delegation: {
        children: [
          { sessionId: 'ses_c2', rowSessionId: 'row_2', parentSessionId: 'row_main', kind: 'child', governanceType: null, source: 'delegation', status: 'running', registeredAtMs: null }
        ],
        sampledFrom: 'active_turns',
        asOfMs: T0
      }
    })
    expect(buildReadmeTxt(snapActive, new BringupRecorder(T0))).toContain('active_turns')
    const snapEmpty = baseSnap({ delegation: { children: [], reason: 'no_active_parent', sampledFrom: null, asOfMs: T0 } })
    expect(() => buildReadmeTxt(snapEmpty, new BringupRecorder(T0))).not.toThrow()
    expect(buildReadmeTxt(snapEmpty, new BringupRecorder(T0))).toContain('no_active_parent')
  })
})
