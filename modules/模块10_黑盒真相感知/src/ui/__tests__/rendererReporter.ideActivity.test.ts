/**
 * P0-B（f13 T9-N6b）：渲染层上报帧携带 IDE 活动面五指标（红先证，I8）。
 *
 * 假闭合风险 = 「埋点是否真的接到渲染层上报链」——本测试钉住上报器一侧：
 * readIdeActivity 注入面在场时，组帧必须携带五字段真值（而非只定义计数器不接线）。
 * 独立观测（真值随真实 reveal 变化）由通道 B 活测承载（本测试仅覆盖上报帧契约面）。
 *
 * 红先证：改前 rendererReporter 无 readIdeActivity dep → 组帧无五字段（undefined）→ 断言红。
 */
import { describe, expect, it } from 'vitest'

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

describe('P0-B：rendererReporter 上报帧携带 IDE 活动面五指标', () => {
  it('红：readIdeActivity dep 在场 → 组帧含五指标真值（改前无 dep → 五字段 undefined → 红）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        // 改前 createRendererReporter 不识此 dep（TS 类型外，运行时被忽略）→ report 无五字段
        readIdeActivity: () => ({
          revealRequests: 3,
          treeNodesLoaded: 42,
          editorOpenCount: 2,
          lastRevealPathTail: 'e25b2_probe.md',
          lastRevealSource: 'chat_ref'
        })
      })
    )
    const report = reporter.report()
    expect(report.revealRequests).toBe(3) // 改前 undefined → AssertionError 红
    expect(report.treeNodesLoaded).toBe(42)
    expect(report.editorOpenCount).toBe(2)
    expect(report.lastRevealPathTail).toBe('e25b2_probe.md') // #9：只留末段
    expect(report.lastRevealSource).toBe('chat_ref')
  })

  it('降级容忍：readIdeActivity 缺席 → 五字段不写键（optional 缺席即诚实，不伪造 null）', () => {
    const reporter = createRendererReporter(baseDeps())
    const report = reporter.report()
    expect('revealRequests' in report).toBe(false)
    expect('lastRevealSource' in report).toBe(false)
  })

  it('降级容忍：readIdeActivity 返回 null（IDE 面缺席）→ 五字段不写键', () => {
    const reporter = createRendererReporter(baseDeps({ readIdeActivity: () => null }))
    const report = reporter.report()
    expect('revealRequests' in report).toBe(false)
  })

  it('IDE 活动面随节拍刷新（onBeat 组帧复用同一 readIdeActivity 读数路径）', () => {
    let sent: unknown = null
    const reporter = createRendererReporter(
      baseDeps({
        send: (r) => {
          sent = r
        },
        throttleMs: 0,
        readIdeActivity: () => ({
          revealRequests: 1,
          treeNodesLoaded: 5,
          editorOpenCount: 1,
          lastRevealPathTail: 'a.md',
          lastRevealSource: 'search'
        })
      })
    )
    reporter.onBeat()
    expect((sent as { revealRequests?: number } | null)?.revealRequests).toBe(1)
    expect((sent as { lastRevealSource?: string } | null)?.lastRevealSource).toBe('search')
  })
})
