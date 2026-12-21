/**
 * S1-GUI 补测叶 · GUI-030 模块12 BrandMark 品牌标（renderer-browser 真 Chromium）。
 *
 * BrandMark 未从 module12 公共 index 导出（仅内部 ClusterTreeHudTopBar 消费），按叶补测
 * 直连相对路径导入。断言钉消费方可见语义：mono-ember 品牌标记 data-attr、currentColor 填充、
 * 尺寸 props（默认 18 / 自定义）、几何（4 rect + 1 circle）。
 *
 * 红先证（反事实）：断言不存在的 brand 形态（如 fill=#fff）→ 必败，证明断言有区分力。
 */
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { BrandMark } from '../../../../../../../../modules/模块12_集群树可视化/src/view/BrandMark'

afterEach(() => cleanup())

describe('GUI-030 module12 BrandMark', () => {
  it('默认 18 尺寸、mono-ember data-attr、currentColor、4 rect + 1 circle', () => {
    const { container } = render(<BrandMark />)
    const svg = container.querySelector('svg')!
    expect(svg).not.toBeNull()
    expect(svg.getAttribute('data-cluster-brand-mark')).toBe('mono-ember')
    expect(svg.getAttribute('fill')).toBe('currentColor')
    expect(svg.getAttribute('aria-hidden')).toBe('true')
    expect(svg.getAttribute('width')).toBe('18')
    expect(svg.getAttribute('height')).toBe('18')
    expect(svg.getAttribute('viewBox')).toBe('0 0 96 96')
    expect(svg.querySelectorAll('rect').length).toBe(4)
    expect(svg.querySelectorAll('circle').length).toBe(1)
  })

  it('size prop 透传宽高', () => {
    const { container } = render(<BrandMark size={24} />)
    const svg = container.querySelector('svg')!
    expect(svg.getAttribute('width')).toBe('24')
    expect(svg.getAttribute('height')).toBe('24')
  })
})
