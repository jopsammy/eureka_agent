/**
 * E31（T9-O / OB-30 残留①）：渲染层上报帧携带 prompt 提交意图/结果三值（红先证，I8）。
 *
 * 假闭合风险 = 「promptSubmit 面是否真接到渲染层上报链」——本测试钉住上报器一侧：
 * readPromptSubmit dep 注入面在场时，组帧必须携带三值真值（而非只定义不接线）。
 * 真实提交/失败/未提交的独立观测由通道 B 活测承载（本测试仅覆盖上报帧契约面）。
 *
 * 三值判读（契约 1.6.0 rendererProbe.promptSubmit）：
 * - 未提交 = 键缺席（dep 缺席/返回 null——观测面诚实降级，不伪造「已提交」）；
 * - 提交成功 = { intent:true, accepted:true, error:null }；
 * - 提交失败 = { intent:false|true, accepted:false, error:<类别词> }；
 * - 在途 = accepted:null（已发出、结果未回——诚实中间态，I3）。
 *
 * 红先证：改前 rendererReporter 无 readPromptSubmit dep → 组帧无 promptSubmit（undefined）
 * → 本文件「dep 在场」用例红；「降级容忍」用例改前绿（证明测试基建正常，红只来自缺失面）。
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

describe('E31：promptSubmit 三值面（上报帧契约）', () => {
  it('红：readPromptSubmit dep 在场 → 组帧含 promptSubmit 成功态真值（改前 undefined → 红）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readPromptSubmit: () => ({ intent: true, accepted: true, error: null, atMs: 999_000, submitCount: 1, failCount: 0 })
      })
    )
    expect(reporter.report().promptSubmit).toEqual({
      intent: true,
      accepted: true,
      error: null,
      atMs: 999_000,
      submitCount: 1,
      failCount: 0
    })
  })

  it('红：提交失败态（accepted=false + 错误类别词）可观测（负例B 判读面）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readPromptSubmit: () => ({
          intent: true,
          accepted: false,
          error: 'http_500',
          atMs: 999_100,
          submitCount: 2,
          failCount: 1
        })
      })
    )
    const ps = reporter.report().promptSubmit
    expect(ps?.accepted).toBe(false)
    expect(ps?.error).toBe('http_500') // 类别词（#9：无内容）
    expect(ps?.failCount).toBe(1)
  })

  it('红：在途态 accepted=null 保留（诚实中间态，不伪造成败）', () => {
    const reporter = createRendererReporter(
      baseDeps({
        readPromptSubmit: () => ({ intent: true, accepted: null, error: null, atMs: 999_200, submitCount: 3, failCount: 1 })
      })
    )
    const ps = reporter.report().promptSubmit
    expect(ps?.accepted).toBeNull()
  })

  it('负例A（未提交）：readPromptSubmit 缺席 → promptSubmit 不写键（观测面缺席即诚实，不伪造已提交）', () => {
    const report = createRendererReporter(baseDeps()).report()
    expect('promptSubmit' in report).toBe(false)
  })

  it('降级容忍：readPromptSubmit 返回 null（probe 无记录）→ 不写键', () => {
    const report = createRendererReporter(baseDeps({ readPromptSubmit: () => null })).report()
    expect('promptSubmit' in report).toBe(false)
  })

  it('promptSubmit 随节拍上报（onBeat 组帧复用同一读数路径）', () => {
    let sent: unknown = null
    const reporter = createRendererReporter(
      baseDeps({
        send: (r) => {
          sent = r
        },
        throttleMs: 0,
        readPromptSubmit: () => ({ intent: true, accepted: true, error: null, atMs: 1, submitCount: 1, failCount: 0 })
      })
    )
    reporter.onBeat()
    expect((sent as { promptSubmit?: { accepted?: boolean } } | null)?.promptSubmit?.accepted).toBe(true)
  })
})
