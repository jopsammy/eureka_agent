/**
 * F21 R15 Lane E（E 案/A1）——子会话首击「正在加载委派代理」演出组件红绿锚。
 *
 * 变更档：.trae/documents/20261011_模块8_R15E_子会话首击加载优化.md
 * 依据：test_reports/f21/r15/m4/REPORT.md §五（动画设计方案：呼吸三点 + 文案轮播 +
 *   reduced-motion 降级 + `data-subagent-loading` 锚 + 文案池）。
 *
 * 红先证（两跑制）：① 修前红跑 = 组件不存在（collect 失败，red_pre 留痕）；
 * ② 每案内嵌反事实红锚（故意断言错期望、捕获 AssertionError——证明判据有区分力、非恒真）。
 * 器械自检：每案先断言观测锚 `[data-subagent-loading]` 命中数 > 0（观测动作发生性）。
 */
import { act, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import SubagentLoadingIndicator, { SUBAGENT_LOADING_PHRASES } from '../SubagentLoadingIndicator'

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

const phraseOf = (container: HTMLElement): string | null =>
  container.querySelector('[data-subagent-loading-phrase]')?.getAttribute('data-subagent-loading-phrase') ?? null

const mockMatchMedia = (reduced: boolean) => {
  vi.spyOn(window, 'matchMedia').mockImplementation(
    (query: string) =>
      ({
        matches: reduced && query.includes('prefers-reduced-motion'),
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(() => false)
      }) as unknown as MediaQueryList
  )
}

describe('R15E A1 SubagentLoadingIndicator（呼吸三点 + 文案轮播 + 降级）', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    mockMatchMedia(false)
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('A1 锚与无障碍语义：data-subagent-loading + role=status + aria-live=polite + 三点 + 首条文案', () => {
    const { container } = render(<SubagentLoadingIndicator />)
    const root = container.querySelector('[data-subagent-loading="true"]')
    expect(root, '器械自检：加载演出锚命中 > 0').not.toBeNull()
    expect(root?.getAttribute('role')).toBe('status')
    expect(root?.getAttribute('aria-live')).toBe('polite')
    expect(root?.getAttribute('data-subagent-loading-motion')).toBe('full')
    expect(container.querySelectorAll('[data-subagent-loading-dot]'), '呼吸三点').toHaveLength(3)
    expect(phraseOf(container), '首条 = 文案池[0]（正在加载委派代理…）').toBe(SUBAGENT_LOADING_PHRASES[0])
    expect(SUBAGENT_LOADING_PHRASES[0]).toBe('正在加载委派代理…')

    // 反事实红锚：无锚场景必须能判无（翻转为「断言在场」必炸）
    const red = captureCounterfactualError(() => {
      expect(container.querySelector('[data-subagent-loading]')).toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R15E 红锚] A1 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('A2 轮播：2.2s 递进一条；恰一周期回卷；卸载清理定时器', () => {
    const timerBaseline = vi.getTimerCount()
    const { container, unmount } = render(<SubagentLoadingIndicator />)
    expect(vi.getTimerCount(), '挂载后定时器在场').toBeGreaterThan(timerBaseline)
    expect(phraseOf(container)).toBe(SUBAGENT_LOADING_PHRASES[0])

    act(() => {
      vi.advanceTimersByTime(2200)
    })
    expect(phraseOf(container), '2.2s/条 递进').toBe(SUBAGENT_LOADING_PHRASES[1])

    act(() => {
      vi.advanceTimersByTime(2200 * (SUBAGENT_LOADING_PHRASES.length - 1))
    })
    expect(phraseOf(container), '恰一周期回卷首条').toBe(SUBAGENT_LOADING_PHRASES[0])

    // 反事实红锚：轮播发生后断言「仍停留首条」必须炸（判据非恒真）
    act(() => {
      vi.advanceTimersByTime(2200)
    })
    const red = captureCounterfactualError(() => {
      expect(phraseOf(container)).toBe(SUBAGENT_LOADING_PHRASES[0])
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R15E 红锚] A2 反事实:', red instanceof Error ? red.message : String(red))

    unmount()
    expect(vi.getTimerCount(), '卸载后定时器清零（无泄漏）').toBe(timerBaseline)
  })

  it('A3 reduced-motion 降级：动画停（computed none）+ 固定第 1 条 + motion=reduced', () => {
    vi.restoreAllMocks()
    mockMatchMedia(true)
    const { container } = render(<SubagentLoadingIndicator />)
    const root = container.querySelector('[data-subagent-loading]')
    expect(root, '器械自检：锚在场').not.toBeNull()
    expect(root?.getAttribute('data-subagent-loading-motion')).toBe('reduced')
    expect(phraseOf(container)).toBe(SUBAGENT_LOADING_PHRASES[0])

    act(() => {
      vi.advanceTimersByTime(2200 * 3)
    })
    expect(phraseOf(container), '降级固定第 1 条（不轮播）').toBe(SUBAGENT_LOADING_PHRASES[0])
    const dot = container.querySelector('[data-subagent-loading-dot]') as HTMLElement
    expect(getComputedStyle(dot).animationName, '降级动画关闭').toBe('none')

    // 反事实红锚：降级态断言「轮播发生（≠首条）」必须炸
    const red = captureCounterfactualError(() => {
      expect(phraseOf(container)).not.toBe(SUBAGENT_LOADING_PHRASES[0])
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R15E 红锚] A3 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('A4 非降级态对照：动画在场（computed animationName 非 none）', () => {
    const { container } = render(<SubagentLoadingIndicator />)
    const dot = container.querySelector('[data-subagent-loading-dot]') as HTMLElement
    expect(getComputedStyle(dot).animationName, '常态动画在场').not.toBe('none')
  })
})
