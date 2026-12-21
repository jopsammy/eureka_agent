/**
 * C3（2026-12-09）AgentWorkingIndicator 运行相位呈现红绿锚。
 *
 * 变更档：.trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md §二 C3。
 *
 * 契约：
 *   - 传入 phase/tools/startedAtMs ⇒ 渲染真实运行条（而非仅轮播占位）：
 *     `模型正在生成工具调用：write（已 Ns）`（tools 非空）/ `仍在运行 · 已 Ns · 暂无可见输出`；
 *   - 机判锚 `data-agent-phase` + `data-agent-working-phase`；保留 role=status / aria-live=polite；
 *   - 无 phase ⇒ 维持原呼吸三点 + 文案轮播（既有行为不回归）。
 *
 * 红先证：修前组件忽略 props，不渲染 `data-agent-phase` ⇒ 首案红。
 */
import { render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import AgentWorkingIndicator, { WORKING_PHRASES } from '../AgentWorkingIndicator'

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

const phaseTextOf = (container: HTMLElement): string | null =>
  container.querySelector('[data-agent-working-phase]')?.getAttribute('data-agent-working-phase') ?? null

describe('C3 AgentWorkingIndicator 运行相位', () => {
  beforeEach(() => {
    mockMatchMedia(false)
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('有 phase + tools ⇒ 真实运行条「模型正在生成工具调用：write（已 Ns）」', () => {
    const { container } = render(
      <AgentWorkingIndicator phase="tool_call" tools={['write']} startedAtMs={Date.now() - 3000} />
    )
    const root = container.querySelector('[data-agent-phase="tool_call"]')
    expect(root, '器械自检：data-agent-phase 命中 > 0').not.toBeNull()
    expect(root?.getAttribute('role')).toBe('status')
    expect(root?.getAttribute('aria-live')).toBe('polite')
    const text = phaseTextOf(container) ?? ''
    expect(text).toContain('模型正在生成工具调用')
    expect(text).toContain('write')
    expect(text).toMatch(/已 \d+s/)
  })

  it('有 phase 但无 tools ⇒ 「仍在运行 · 已 Ns · 暂无可见输出」', () => {
    const { container } = render(<AgentWorkingIndicator phase="tool_call" tools={[]} startedAtMs={Date.now() - 5000} />)
    expect(container.querySelector('[data-agent-phase="tool_call"]')).not.toBeNull()
    const text = phaseTextOf(container) ?? ''
    expect(text).toContain('仍在运行')
    expect(text).toContain('暂无可见输出')
    expect(text).toMatch(/已 \d+s/)
  })

  it('无 phase ⇒ 维持原呼吸三点/轮播（不出现 data-agent-phase）', () => {
    const { container } = render(<AgentWorkingIndicator />)
    expect(container.querySelector('[data-agent-working="true"]')).not.toBeNull()
    expect(container.querySelector('[data-agent-phase]'), '无相位不得渲染相位锚').toBeNull()
    const phrase = container.querySelector('[data-agent-working-phrase]')?.getAttribute('data-agent-working-phrase')
    expect(phrase).toBe(WORKING_PHRASES[0])
  })
})
