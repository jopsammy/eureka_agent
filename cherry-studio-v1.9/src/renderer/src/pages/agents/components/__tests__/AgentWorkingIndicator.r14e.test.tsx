/**
 * F21 R14 E（案2）——工作态演出组件红绿锚（AgentWorkingIndicator）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14E_工作态演出与运行标识.md
 * 依据：test_reports/f21/r14/l4/DESIGN_DETAIL.md §1.5（组件草案 + 测试判据）。
 *
 * 红先证（两跑制）：① 修前红跑 = 组件不存在（collect 失败，red_prefix 留痕）；
 * ② 每案内嵌反事实红锚（故意断言错期望、捕获 AssertionError——证明判据有区分力、非恒真）。
 * 器械自检：每案先断言观测锚 `[data-agent-working]` 命中数 > 0（观测动作发生性）。
 */
import { act, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import AgentWorkingIndicator, { WORKING_PHRASES } from '../AgentWorkingIndicator'

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

const phraseOf = (container: HTMLElement): string | null =>
  container.querySelector('[data-agent-working-phrase]')?.getAttribute('data-agent-working-phrase') ?? null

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

describe('R14E 案2 AgentWorkingIndicator（呼吸三点 + 文案轮播 + 降级）', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    mockMatchMedia(false)
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('A1 锚与无障碍语义：data-agent-working + role=status + aria-live=polite + 三点 + 首条文案', () => {
    const { container } = render(<AgentWorkingIndicator />)
    const root = container.querySelector('[data-agent-working="true"]')
    expect(root, '器械自检：工作态锚命中 > 0').not.toBeNull()
    expect(root?.getAttribute('role')).toBe('status')
    expect(root?.getAttribute('aria-live')).toBe('polite')
    expect(container.querySelectorAll('[data-agent-working-dot]'), '呼吸三点').toHaveLength(3)
    expect(phraseOf(container), '首条 = 文案池[0]').toBe(WORKING_PHRASES[0])

    // 反事实红锚：无锚场景必须能判无（翻转为「断言在场」必炸）
    const red = captureCounterfactualError(() => {
      expect(container.querySelector('[data-agent-working]')).toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R14E 红锚] A1 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('A2 轮播：2.2s 递进一条；恰一周期回卷；卸载清理定时器', () => {
    const timerBaseline = vi.getTimerCount()
    const { container, unmount } = render(<AgentWorkingIndicator />)
    expect(vi.getTimerCount(), '挂载后定时器在场').toBeGreaterThan(timerBaseline)
    expect(phraseOf(container)).toBe(WORKING_PHRASES[0])

    act(() => {
      vi.advanceTimersByTime(2200)
    })
    expect(phraseOf(container), '2.2s/条 递进').toBe(WORKING_PHRASES[1])

    act(() => {
      vi.advanceTimersByTime(2200 * (WORKING_PHRASES.length - 1))
    })
    expect(phraseOf(container), '恰一周期回卷首条').toBe(WORKING_PHRASES[0])

    // 反事实红锚：轮播发生后断言「仍停留首条」必须炸（判据非恒真）
    act(() => {
      vi.advanceTimersByTime(2200)
    })
    const red = captureCounterfactualError(() => {
      expect(phraseOf(container)).toBe(WORKING_PHRASES[0])
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R14E 红锚] A2 反事实:', red instanceof Error ? red.message : String(red))

    unmount()
    expect(vi.getTimerCount(), '卸载后定时器清零（无泄漏）').toBe(timerBaseline)
  })

  it('A3 reduced-motion 降级：动画停（computed none）+ 固定第 1 条', () => {
    vi.restoreAllMocks()
    mockMatchMedia(true)
    const { container } = render(<AgentWorkingIndicator />)
    expect(container.querySelector('[data-agent-working]'), '器械自检：锚在场').not.toBeNull()
    expect(phraseOf(container)).toBe(WORKING_PHRASES[0])

    act(() => {
      vi.advanceTimersByTime(2200 * 3)
    })
    expect(phraseOf(container), '降级固定第 1 条（不轮播）').toBe(WORKING_PHRASES[0])
    const dot = container.querySelector('[data-agent-working-dot]') as HTMLElement
    expect(getComputedStyle(dot).animationName, '降级动画关闭').toBe('none')

    // 反事实红锚：降级态断言「轮播发生（≠首条）」必须炸
    const red = captureCounterfactualError(() => {
      expect(phraseOf(container)).not.toBe(WORKING_PHRASES[0])
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R14E 红锚] A3 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('A4 非降级态对照：动画在场（computed animationName 非 none）', () => {
    const { container } = render(<AgentWorkingIndicator />)
    const dot = container.querySelector('[data-agent-working-dot]') as HTMLElement
    expect(getComputedStyle(dot).animationName, '常态动画在场').not.toBe('none')
  })
})
