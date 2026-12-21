/**
 * EurekaProjectInitPerformance 真实渲染测试（renderer-browser，真 Chromium；AGENTS §4.8）。
 *
 * 白屏红先证资产：旧组件在 phase='lighting' 下把 styled-components keyframes 对象插进未标记
 * 模板字符串 → keyframes.toString() 抛 errors.md#12 → renderer 崩溃白屏。本测试先钉旧组件
 * 必红（见变更档 .trae/documents/20261214_模块0_初始化白屏修复与真实进度演出.md），重写后转绿。
 *
 * 消费方语义断言（只看机判锚，不读实现内部）：
 * - lighting 渲染已揭示真实步骤行（pair 名 / 状态 / `+N 文件` / `Nms`），不抛错、不白屏；
 * - 只渲染传入的已揭示 steps，不预铺 pending 行；
 * - done 显示真实摘要数字；error 显示失败原因且绝不显示「初始化完成」；
 * - 跳过按钮仅在进行中相位显示且点击回调 onSkip。
 */
import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import EurekaProjectInitPerformance from '../EurekaProjectInitPerformance'

const step = (
  key: string,
  outcome: 'created' | 'present' | 'failed',
  durationMs: number,
  files?: { created: number; refreshed: number; skipped: number; failed: number },
  reason?: string
) => ({
  step: key,
  outcome,
  durationMs,
  elapsedMs: durationMs,
  ...(files ? { files } : {}),
  ...(reason ? { reason } : {})
})

const outcome = (ok: boolean) => ({
  ok,
  root: 'D:/proj',
  created: ok ? ['a', 'b'] : [],
  refreshed: ok ? ['c'] : [],
  skipped: ok ? ['d', 'e', 'f'] : [],
  failed: ok ? [] : [{ path: 'D:/proj/.eureka/rules', reason: 'EACCES' }]
})

const asProps = (props: Record<string, unknown>) => props as unknown as Parameters<typeof EurekaProjectInitPerformance>[0]
void asProps

afterEach(() => {
  cleanup()
})

describe('EurekaProjectInitPerformance · 白屏修复 + 真实进度演出', () => {
  it("phase='lighting' 渲染已揭示真实步骤行（不抛 styled-components #12）", () => {
    const steps = [
      step('rules', 'created', 12, { created: 19, refreshed: 0, skipped: 0, failed: 0 }),
      step('skills', 'present', 3, { created: 0, refreshed: 0, skipped: 2, failed: 0 })
    ]
    render(
      <EurekaProjectInitPerformance
        phase="lighting"
        root="D:/proj"
        steps={steps as never}
        initResult={outcome(true) as never}
        elapsedMs={15}
      />
    )

    const host = document.querySelector('[data-eureka-init-performance]') as HTMLElement
    expect(host).not.toBeNull()
    expect(host.getAttribute('data-eureka-init-phase')).toBe('lighting')
    expect(document.querySelector('[data-eureka-init-root]')?.textContent).toContain('D:/proj')

    const rows = Array.from(document.querySelectorAll('[data-eureka-init-pair]'))
    expect(rows.length).toBe(2)

    const rules = document.querySelector('[data-eureka-init-pair="rules"]') as HTMLElement
    expect(rules).not.toBeNull()
    expect(rules.getAttribute('data-eureka-init-step-status')).toBe('created')
    expect(rules.getAttribute('data-eureka-init-step-ms')).toBe('12')
    expect(rules.textContent).toContain('rules')
    expect(rules.textContent).toContain('新建')
    expect(rules.textContent).toContain('+19 文件')
    expect(rules.textContent).toContain('12ms')

    const skills = document.querySelector('[data-eureka-init-pair="skills"]') as HTMLElement
    expect(skills.getAttribute('data-eureka-init-step-status')).toBe('present')
    expect(skills.textContent).toContain('已存在')
    expect(skills.textContent).toContain('跳过 2')
    expect(skills.textContent).toContain('3ms')
  })

  it('只渲染传入的已揭示 steps（不预铺 pending 行，固定空间序）', () => {
    const steps = [step('config', 'created', 1), step('rules', 'created', 2)]
    render(
      <EurekaProjectInitPerformance phase="lighting" root="D:/proj" steps={steps as never} initResult={null} elapsedMs={null} />
    )
    const rows = Array.from(document.querySelectorAll('[data-eureka-init-pair]'))
    expect(rows.length).toBe(2)
    expect(rows.map((row) => row.getAttribute('data-eureka-init-pair'))).toEqual(['rules', 'config'])
    expect(document.querySelector('[data-eureka-init-pair="skills"]')).toBeNull()
    expect(document.querySelector('[data-eureka-init-pair="documents"]')).toBeNull()
  })

  it("phase='done' 显示摘要真实数字（取 initResult 数组长度与 elapsedMs）", () => {
    const steps = [step('rules', 'created', 12), step('skills', 'present', 3)]
    render(
      <EurekaProjectInitPerformance
        phase="done"
        root="D:/proj"
        steps={steps as never}
        initResult={outcome(true) as never}
        elapsedMs={42}
      />
    )
    const summary = document.querySelector('[data-eureka-init-summary]') as HTMLElement
    expect(summary).not.toBeNull()
    expect(summary.textContent).toContain('初始化完成')
    expect(summary.textContent).toContain('新建 2 项')
    expect(summary.textContent).toContain('刷新 1 项')
    expect(summary.textContent).toContain('跳过 3 项')
    expect(summary.textContent).toContain('用时 42 ms')
    expect(document.querySelector('[data-eureka-init-skip]')).toBeNull()
  })

  it("phase='error' 显示失败原因且不显示「初始化完成」", () => {
    const steps = [step('rules', 'failed', 7, undefined, 'EACCES: permission denied')]
    render(
      <EurekaProjectInitPerformance
        phase="error"
        root="D:/proj"
        steps={steps as never}
        initResult={outcome(false) as never}
        elapsedMs={7}
        error="EACCES: permission denied"
      />
    )
    const failedRow = document.querySelector('[data-eureka-init-pair="rules"]') as HTMLElement
    expect(failedRow.getAttribute('data-eureka-init-step-status')).toBe('failed')
    expect(failedRow.textContent).toContain('EACCES: permission denied')

    const summary = document.querySelector('[data-eureka-init-summary]') as HTMLElement
    expect(summary).not.toBeNull()
    expect(summary.textContent).toContain('初始化失败')
    expect(summary.textContent).toContain('EACCES: permission denied')
    expect(document.body.textContent ?? '').not.toContain('初始化完成')
    expect(document.querySelector('[data-eureka-init-skip]')).toBeNull()
  })

  it("phase='error' 且无失败步骤行时：不显示「等待第一步落定…」，仍显示失败摘要", () => {
    render(
      <EurekaProjectInitPerformance
        phase="error"
        root="D:/proj"
        steps={[]}
        initResult={outcome(false) as never}
        elapsedMs={0}
        error="EACCES: permission denied"
      />
    )
    expect(document.body.textContent ?? '').not.toContain('等待第一步落定')
    expect(document.body.textContent ?? '').not.toContain('初始化完成')
    const summary = document.querySelector('[data-eureka-init-summary]') as HTMLElement
    expect(summary).not.toBeNull()
    expect(summary.textContent).toContain('初始化失败')
    expect(summary.textContent).toContain('EACCES: permission denied')
  })

  it('跳过按钮在进行中相位存在且点击回调 onSkip', () => {
    const onSkip = vi.fn()
    for (const phase of ['scanning', 'lighting', 'assembling'] as const) {
      render(
        <EurekaProjectInitPerformance phase={phase} root="D:/proj" steps={[]} initResult={null} elapsedMs={null} onSkip={onSkip} />
      )
      const btn = document.querySelector('[data-eureka-init-skip]') as HTMLElement
      expect(btn).not.toBeNull()
      fireEvent.click(btn)
      cleanup()
    }
    expect(onSkip).toHaveBeenCalledTimes(3)
  })

  it('reduced-motion 偏好下不崩且保留状态与文本', () => {
    const original = window.matchMedia
    try {
      window.matchMedia = ((query: string) => ({
        matches: query.includes('prefers-reduced-motion'),
        media: query,
        onchange: null,
        addListener: () => undefined,
        removeListener: () => undefined,
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
        dispatchEvent: () => false
      })) as unknown as typeof window.matchMedia
      const steps = [step('rules', 'created', 9, { created: 1, refreshed: 0, skipped: 0, failed: 0 })]
      render(
        <EurekaProjectInitPerformance
          phase="lighting"
          root="D:/proj"
          steps={steps as never}
          initResult={outcome(true) as never}
          elapsedMs={9}
        />
      )
      expect(document.querySelector('[data-eureka-init-pair="rules"]')?.textContent).toContain('+1 文件')
    } finally {
      window.matchMedia = original
    }
  })
})
