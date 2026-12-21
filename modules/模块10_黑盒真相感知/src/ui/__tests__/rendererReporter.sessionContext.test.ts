/**
 * E29-β T9-N6d（#1/#4）：渲染层上报帧携带会话上下文 + 历史不可用 banner 位 + U6 卡态（红先证，I8）。
 *
 * 假闭合风险 = 「新观测面是否真接到渲染层上报链」——本测试钉住上报器一侧：
 * 三可选 dep 注入面在场时，组帧必须携带对应字段真值（而非只定义不接线）。
 * 独立观测（真值随真实新会话/U6 卡变化）由通道 B 活测承载（本测试仅覆盖上报帧契约面）。
 *
 * 红先证：改前 rendererReporter 无 readSessionContext/probeHistoryUnavailableBanner/readU6Card dep
 * → 组帧无三字段（undefined）→ 断言红。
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

describe('#1 补面：渲染层会话上下文 + 历史不可用 banner 位', () => {
  it('红：readSessionContext/probeHistoryUnavailableBanner dep 在场 → 组帧含 activeSessionId/messageCount + banner 位（改前 undefined → 红）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readSessionContext: () => ({ activeSessionId: 'session_abc', messageCount: 7 }),
        probeHistoryUnavailableBanner: () => false
      })
    )
    const report = reporter.report()
    expect(report.activeSessionId).toBe('session_abc')
    expect(report.messageCount).toBe(7)
    expect(report.historyUnavailableBannerPresent).toBe(false) // 新会话：不误报
  })

  it('红：真丢失场景 banner=true 可观测（两态可分）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readSessionContext: () => ({ activeSessionId: 'session_x', messageCount: 0 }),
        probeHistoryUnavailableBanner: () => true
      })
    )
    const report = reporter.report()
    expect(report.activeSessionId).toBe('session_x')
    expect(report.historyUnavailableBannerPresent).toBe(true) // 真丢失：提示条在场
  })

  it('降级容忍：三 dep 缺席 → 三字段不写键（optional 缺席即诚实，不伪造）', () => {
    const report = createRendererReporter(baseDeps()).report()
    expect('activeSessionId' in report).toBe(false)
    expect('messageCount' in report).toBe(false)
    expect('historyUnavailableBannerPresent' in report).toBe(false)
  })

  it('降级容忍：readSessionContext 返回 null → 不写键；probeHistoryUnavailableBanner 返回 null → 不写键', () => {
    const report = createRendererReporter(
      baseDeps({ readSessionContext: () => null, probeHistoryUnavailableBanner: () => null })
    ).report()
    expect('activeSessionId' in report).toBe(false)
    expect('historyUnavailableBannerPresent' in report).toBe(false)
  })
})

describe('#4 补面：U6 裁决卡卡态', () => {
  it('红：readU6Card dep 在场 → 组帧含 u6Card 真值（改前 undefined → 红）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readU6Card: () => ({ present: true, sessionId: 'session_u6', level: 'panel', hidden: false, pendingCount: 2 })
      })
    )
    expect(reporter.report().u6Card).toEqual({
      present: true,
      sessionId: 'session_u6',
      level: 'panel',
      hidden: false,
      pendingCount: 2
    })
  })

  it('红：hidden 态（最小化）可观测', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readU6Card: () => ({ present: true, sessionId: 's1', level: 'hidden', hidden: true, pendingCount: 1 })
      })
    )
    const card = reporter.report().u6Card
    expect(card?.present).toBe(true)
    expect(card?.hidden).toBe(true)
    expect(card?.level).toBe('hidden')
  })

  it('降级容忍：readU6Card 缺席 → u6Card 不写键', () => {
    expect('u6Card' in createRendererReporter(baseDeps()).report()).toBe(false)
  })

  it('降级容忍：readU6Card 返回 null（卡态不可读）→ u6Card 不写键', () => {
    expect('u6Card' in createRendererReporter(baseDeps({ readU6Card: () => null })).report()).toBe(false)
  })

  it('u6Card 随节拍刷新（onBeat 组帧复用同一 readU6Card 读数路径）', () => {
    let sent: unknown = null
    const reporter = createRendererReporter(
      baseDeps({
        send: (r) => {
          sent = r
        },
        throttleMs: 0,
        readU6Card: () => ({ present: false, sessionId: null, level: null, hidden: false, pendingCount: 0 })
      })
    )
    reporter.onBeat()
    expect((sent as { u6Card?: { present?: boolean } } | null)?.u6Card?.present).toBe(false)
  })
})
