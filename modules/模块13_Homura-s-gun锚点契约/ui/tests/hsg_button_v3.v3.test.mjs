/**
 * V3 · HsgButton 组件级验收 —— 直接消费 `dist/index.js`（Cherry alias 指向的同一产物）。
 *
 * 经 F40 唯一入口执行：
 *   python test_reports/_harness/test_entry_adapter.py \
 *     --script pnpm --script-arg test --script-arg -- --script-arg --config ... （见 REPORT）
 * 简化：pnpm exec vitest run --config tests/vitest.v3.config.mjs
 */

import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { ServerStyleSheet } from 'styled-components'
import { HsgButton } from '../dist/index.js'

const summary = {
  open: 11,
  unknown: 1,
  settled: 32,
  claims: 44,
  generated_at: '2026-11-18T11:49:09Z'
}

function render(props) {
  const sheet = new ServerStyleSheet()
  const html = renderToStaticMarkup(sheet.collectStyles(createElement(HsgButton, props)))
  const css = sheet.getStyleTags().replace(/\s+/g, ' ')
  sheet.seal()
  return { html, css }
}

describe('HsgButton V3.1 (dist)', () => {
  it('transparent orbit icon + attention count, no pill, no state tone', () => {
    const { html, css } = render({ summary, state: 'ready' })
    expect(html).toContain('data-hsg-trigger="true"')
    expect(html).toContain('data-hsg-count="true"')
    expect(html).toContain('>12<')
    expect(html).toContain('data-hsg-attention="12"')
    expect(html).not.toContain('data-hsg-tone')
    expect(html).toContain('打开全局进展锚点星轨图（待看 12）')
    expect(css).toMatch(/background:\s*transparent/)
    expect(css).not.toContain('rgba(16, 24, 48, 0.72)')
    expect(css).not.toContain('999px')
    expect(css).not.toContain('#fbbf24')
    expect(css).not.toContain('#e6ecff')
    expect(css).toMatch(/color:\s*inherit/)
    expect(css).toContain('color-mix(in srgb, currentColor')
    expect(css).toContain('var(--color-background-soft, #f7f1e5)')
    expect(css).toContain('var(--color-text-1, #2b2620)')
    expect(css).toMatch(/font-variant-numeric:\s*tabular-nums/)
  })

  it('tooltip has four lines with real counts', () => {
    const { html } = render({ summary, state: 'ready' })
    expect(html).toContain('全局进展锚点星轨图')
    expect(html).toContain('待看 12 · 未闭 11 · 不可判 1 · 已闭 32')
    expect(html).toContain('轨迹追踪时点')
    expect(html).toContain('点击查看')
  })

  it('unreachable renders no count and stays neutral', () => {
    const { html } = render({ state: 'unreachable', summary: null })
    expect(html).not.toContain('data-hsg-count')
    expect(html).toContain('data-hsg-state="unreachable"')
    expect(html).toContain('星轨页未启动')
  })

  it('all-closed uses the same neutral ink', () => {
    const { html } = render({ summary: { ...summary, open: 0, unknown: 0 }, state: 'ready' })
    expect(html).not.toContain('data-hsg-tone')
    expect(html).toContain('data-hsg-count="true"')
  })
})
