/**
 * E29-β 消费侧测试（cherry blackbox 导出面，红先证 I8）。
 *
 * 覆盖：
 * - P2-B/G9：sanitizeSummary 修正正斜杠盘符路径漏判（d:/... 只留末段）。
 * - P2-B/G8：export 附 app_log_tail.txt（逐行脱敏；源不可达 → status=unavailable 说明行）。
 * - P1-A：README 呈现回合作用域 turnTrace（admitted 与送模型可分）。
 * - P2-C：N5 detail 增 apiPort/apiHost 透传。
 * - P1-C：makeWatcherHandler 贯通宿主 rootsDiff（归一化后差集）。
 */
import { describe, expect, it } from 'vitest'

import { sanitizeSummary } from '@eureka/blackbox'
import type { BlackboxSnapshot } from '@eureka/blackbox'

import { buildAppLogTail, buildReadmeTxt, BringupRecorder } from '../export'
import { makeN5Handler, makeWatcherHandler } from '../handlers'
import type { WatcherHostHealthSnapshot } from '../../idepanel/watcher/client/watcherHost'

const T0 = 1_789_730_000_000

describe('E29-β P2-B/G9：sanitizeSummary 正斜杠盘符路径修正', () => {
  it('红①：d:/eureka_agent/public → public（旧实现漏判正斜杠盘符 → 截为 d:public）', () => {
    expect(sanitizeSummary('d:/eureka_agent/public')).toBe('public') // 旧实现：'d:public' → 红
    expect(sanitizeSummary('D:\\eureka_agent\\public')).toBe('public') // 反斜杠形态不回归
    expect(sanitizeSummary('参考 d:/repo/a/b/app.ts 文件')).toContain('app.ts')
    expect(sanitizeSummary('参考 d:/repo/a/b/app.ts 文件')).not.toContain('repo')
  })
})

describe('E29-β P2-B/G8：app_log_tail.txt（逐行脱敏）', () => {
  it('红②：日志尾逐行脱敏（路径只留末段）+ 源不可达显式说明行', () => {
    // 1.7.0（E50-c）连带：buildAppLogTail 入参升级为去噪读数形态 { lines, rawTailCount }
    const out = buildAppLogTail({ lines: ['info 读取 d:/secret/dir/plan.md 完成', 'warn 无路径行'], rawTailCount: 2, noiseFiltered: 0 })
    expect(out).toContain('plan.md')
    expect(out).not.toContain('secret') // 逐行脱敏（#9）
    expect(out).toContain('status=ok')
    const unavail = buildAppLogTail(null)
    expect(unavail).toContain('status=unavailable') // 不静默空文件
  })
})

describe('E29-β P1-A：README 回合作用域呈现', () => {
  it('红③：含 turnTrace 的快照 → README 含「回合作用域」节 + admitted 与送模型分列', () => {
    const snap = {
      meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion: '1.4.0', distMd5: { blackbox: null, idePanel: null } },
      processBus: [],
      chainLine: { pulseAgeMs: null, state: 'broken', T_path_ok_ms: 1500, asOfMs: T0 },
      sessionRing: { sessions: [], asOfMs: T0 },
      moduleMatrix: { cells: [], asOfMs: T0 },
      governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
      eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: T0 },
      turnTrace: { turns: [{ turnId: 'ses_x#1', sessionId: 'ses_x', promptAdmittedAtMs: T0, promptModelVisibleAtMs: T0 + 900, stepCount: 2 }], asOfMs: T0 },
      selfState: { blackboxOnline: true }
    } as unknown as BlackboxSnapshot
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('回合作用域')
    expect(readme).toContain('admitted=')
    expect(readme).toContain('送模型=')
  })
})

describe('E29-β P2-C：N5 apiPort/apiHost', () => {
  it('红④：getApiInfo 在场 → apiPort/apiHost 透传；缺省 → null 不伪造', () => {
    const h = makeN5Handler({ percentile: () => 1e6, reset: () => {} }, () => true, () => ({ port: 23334, host: '127.0.0.1' }))
    expect(h()).toMatchObject({ ok: true, data: { apiPort: 23334, apiHost: '127.0.0.1' } })
    const h2 = makeN5Handler({ percentile: () => 1e6, reset: () => {} }, () => false)
    expect(h2()).toMatchObject({ ok: true, data: { apiPort: null, apiHost: null } })
  })
})

describe('E29-β P1-C：makeWatcherHandler 贯通 rootsDiff（归一化后差集）', () => {
  it('红⑤：宿主已归一化 rootsDiff → detail 直接承载（不重复算）', () => {
    const snap: WatcherHostHealthSnapshot = {
      state: 'RUNNING',
      isHung: false,
      lastHeartbeatAtMs: Date.now(),
      lastHeartbeat: { seq: 1, rssBytes: 1, watchedRoots: ['d:/ws/a'], lastFrameSeq: 0 },
      desiredRoots: ['d:/ws/a', 'd:/sandbox'],
      rootsDiff: { missing: ['d:/sandbox'], extra: [] }
    }
    const detail = makeWatcherHandler(() => snap, 6000)() as { data?: { desiredRoots?: unknown; rootsDiff?: unknown } }
    expect(detail.data?.rootsDiff).toEqual({ missing: ['d:/sandbox'], extra: [] })
    expect(detail.data?.desiredRoots).toEqual(['d:/ws/a', 'd:/sandbox'])
  })
})

describe('E29-β T9-N6d #5：README 能力边界登记（仓外工具层 / 非版本控制依赖）', () => {
  const minimalSnap = {
    meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion: '1.5.0', distMd5: { blackbox: null, idePanel: null } },
    processBus: [],
    chainLine: { pulseAgeMs: null, state: 'broken', T_path_ok_ms: 1500, asOfMs: T0 },
    sessionRing: { sessions: [], asOfMs: T0 },
    moduleMatrix: { cells: [], asOfMs: T0 },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
    eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: T0 },
    selfState: { blackboxOnline: true }
  } as unknown as BlackboxSnapshot

  it('README 显式登记「仓外工具层 / 非版本控制依赖」不覆盖，且措辞准确（不笼统写「黑盒覆盖不到」）', () => {
    const readme = buildReadmeTxt(minimalSnap, new BringupRecorder(T0))
    expect(readme).toContain('能力边界')
    expect(readme).toContain('仓外工具层 / 非版本控制依赖') // 措辞纪律：显式指称仓外依赖层
    expect(readme).toContain('非本导出职能')
    expect(readme).not.toContain('黑盒覆盖不到') // 禁用笼统表述
  })
})
