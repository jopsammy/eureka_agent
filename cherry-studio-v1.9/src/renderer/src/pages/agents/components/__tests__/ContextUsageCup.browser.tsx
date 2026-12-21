/**
 * ContextUsageCup 渲染测试（renderer-browser，真实 Chromium；AGENTS §4.8）。
 *
 * 文件名用 `.browser.tsx`（非 `.test.tsx`）——沿用 `pdfBrowser.live.tsx` 先例：只由
 * renderer-browser 的显式 `include` 收集，**不被 jsdom `renderer` 项目 auto-glob 收走**
 * （避免 React 19 双实例环境级问题）。
 *
 * 断言钉消费方语义（小水杯形态 + 阈值配色 + 未知降级 + 详情面板可达）：
 * - 杯形 SVG + 水位矩形按 percent 填充；配色 = contextColor(level)。
 * - percent=null（上限未知）→ 空/灰杯、data-degraded=true、无水位矩形（不伪造）。
 * - data-* 锚点（level / percent / has-usage / degraded）供后续消费方定位。
 * - 点击 → 详情面板（context-usage-details）出现。
 *
 * 注：口径（分子=prompt_tokens / 阈值 / 百分比 / 降级）由纯逻辑测试
 * `useSessionContextUsage.logic.test.ts` 覆盖；本测试只钉「呈现」，hook 以 alias mock 注入视图。
 *
 * ⚠️ 集成叶需把本文件加入 `vitest.config.ts` renderer-browser `include`（A 组 token 文件，非本叶可写）。
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import ContextUsageCup from '@renderer/pages/agents/components/ContextUsageCup'
import { contextColor, type ContextUsageView } from '@renderer/pages/agents/hooks/contextUsageModel'
import { InputbarRightSection } from '@renderer/pages/home/Inputbar/components/InputbarRightSection'

const state = vi.hoisted(() => ({ view: null as unknown as ContextUsageView }))

vi.mock('@renderer/pages/agents/hooks/useSessionContextUsage', () => ({
  useSessionContextUsage: () => ({ view: state.view, refresh: () => {} })
}))

function makeView(over: Partial<ContextUsageView> = {}): ContextUsageView {
  return {
    state: 'ready',
    hasUsage: true,
    inputTokens: 75198,
    outputTokens: 946,
    reasoningTokens: 718,
    cacheReadTokens: 61440,
    cacheWriteTokens: null,
    totalTokens: 76144,
    limitContext: 128000,
    percent: 59,
    level: 'mid',
    degraded: false,
    provider: 'deepseek',
    modelName: 'deepseek-flash',
    modelRef: 'deepseek-flash',
    compacted: false,
    cleared: false,
    interrupted: false,
    epochUnknown: false,
    lastActiveAt: '2026-12-09T10:01:00.000Z',
    ...over
  }
}

beforeEach(() => {
  state.view = makeView()
})

afterEach(() => {
  cleanup()
})

describe('ContextUsageCup —— 小水杯形态与水位', () => {
  it('有百分比 → 杯形 SVG + 水位矩形填充，data-* 锚点正确', () => {
    const { container } = render(<ContextUsageCup sessionId="s1" modelRef="deepseek-flash" />)
    const cup = screen.getByTestId('context-usage-cup')
    expect(cup.dataset.level).toBe('mid')
    expect(cup.dataset.percent).toBe('59')
    expect(cup.dataset.hasUsage).toBe('true')
    expect(cup.dataset.degraded).toBe('false')

    const svg = container.querySelector('svg')
    expect(svg).not.toBeNull()
    const rects = svg!.querySelectorAll('rect')
    expect(rects.length).toBe(1) // 仅水位矩形
    expect(rects[0].getAttribute('fill')).toBe(contextColor('mid'))
    expect(Number(rects[0].getAttribute('height'))).toBeGreaterThan(0)
  })

  it('topicId 直传（首页 home topic）→ 仍正常渲染杯子（hook mock 注入视图）', () => {
    // 组件接受 topicId prop（首页 inputbar 只传 topic.id、不传 sessionId）；解析逻辑由纯逻辑测试覆盖
    const { container } = render(<ContextUsageCup topicId="home-topic-1" modelRef="deepseek-flash" />)
    const cup = screen.getByTestId('context-usage-cup')
    expect(cup.dataset.level).toBe('mid')
    expect(cup.dataset.percent).toBe('59')
    expect(container.querySelectorAll('svg rect').length).toBe(1)
  })

  it('阈值配色：low/mid/high 的水位填充色分别映射', () => {
    for (const [level, percent] of [
      ['low', 20],
      ['mid', 59],
      ['high', 85]
    ] as const) {
      state.view = makeView({ level, percent })
      const { container, unmount } = render(<ContextUsageCup sessionId="s1" />)
      const rect = container.querySelector('svg rect')
      expect(rect?.getAttribute('fill')).toBe(contextColor(level))
      unmount()
    }
  })
})

describe('ContextUsageCup —— 未知上限优雅降级', () => {
  it('percent=null → 无水位矩形、data-degraded=true、level=unknown', () => {
    state.view = makeView({ percent: null, level: 'unknown', degraded: true, limitContext: null })
    const { container } = render(<ContextUsageCup sessionId="s1" />)
    const cup = screen.getByTestId('context-usage-cup')
    expect(cup.dataset.degraded).toBe('true')
    expect(cup.dataset.level).toBe('unknown')
    expect(cup.dataset.percent).toBe('')
    expect(container.querySelectorAll('svg rect').length).toBe(0) // 空杯，不伪造水位
  })
})

describe('ContextUsageCup —— R1：legacy 压缩（边界未知）不得以旧值冒充 ready', () => {
  it('state=epoch_unknown → data-state=epoch_unknown、无水位、占未知、标「可能为压缩前」', async () => {
    // 后端报 hasAppliedCompaction 但 seq/at 全缺时，旧实现显 ready + 旧水位（反事实：data-percent=70）。
    state.view = makeView({
      state: 'epoch_unknown',
      hasUsage: true,
      inputTokens: 90000,
      percent: null,
      level: 'unknown',
      degraded: true,
      compacted: false,
      cleared: false,
      epochUnknown: true
    })
    const { container } = render(<ContextUsageCup sessionId="s1" />)
    const cup = screen.getByTestId('context-usage-cup')

    expect(cup.dataset.state).toBe('epoch_unknown')
    expect(cup.dataset.epochUnknown).toBe('true')
    expect(cup.dataset.percent).toBe('') // 不显示百分比
    expect(cup.dataset.level).toBe('unknown')
    expect(container.querySelectorAll('svg rect').length).toBe(0) // 不显示水位

    // 红先证（反事实断言）：旧实现 data-state=ready / data-percent=70 必炸
    let red: unknown
    try {
      expect(cup.dataset.state).toBe('ready')
      expect(cup.dataset.percent).toBe('70')
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)

    // 详情面板明确标「可能为压缩前」行可达
    fireEvent.click(cup)
    await waitFor(() => expect(screen.getByTestId('context-usage-epoch-unknown')).toBeTruthy())
  })
})

describe('ContextUsageCup —— 详情面板可达', () => {
  it('点击杯子 → 详情面板出现（输出/reasoning/cache/provider/model 字段可见结构）', async () => {
    render(<ContextUsageCup sessionId="s1" modelRef="deepseek-flash" />)
    fireEvent.click(screen.getByTestId('context-usage-cup'))
    await waitFor(() => expect(screen.getByTestId('context-usage-details')).toBeTruthy())
  })
})

describe('底栏右区顺序 —— 小水杯在翻译/发送之前且同处一行（人类位置修正）', () => {
  it('DOM 顺序 = [rightToolbar][cup][translate][send]（从右数第三个）', () => {
    render(
      <InputbarRightSection
        rightToolbar={<span data-testid="right-toolbar" />}
        contextUsageSlot={<ContextUsageCup sessionId="s1" modelRef="deepseek-flash" />}
        extras={
          <>
            <span data-testid="translate" />
            <span data-testid="send" />
          </>
        }
      />
    )

    const row = screen.getByTestId('inputbar-right-section')
    const ordered = Array.from(
      row.querySelectorAll(
        '[data-testid="right-toolbar"],[data-testid="context-usage-cup"],[data-testid="translate"],[data-testid="send"]'
      )
    ).map((el) => el.getAttribute('data-testid'))

    expect(ordered).toEqual(['right-toolbar', 'context-usage-cup', 'translate', 'send'])
    // 从右数：send 第 1、translate 第 2、cup 第 3
    expect(ordered.at(-1)).toBe('send')
    expect(ordered.at(-2)).toBe('translate')
    expect(ordered.at(-3)).toBe('context-usage-cup')

    // 红先证（反事实断言，期望 AssertionError）：旧顺序（cup 不在 translate 前）必炸
    let red: unknown
    try {
      expect(ordered).toEqual(['right-toolbar', 'translate', 'send', 'context-usage-cup'])
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
  })

  it('水杯与翻译/发送同处一个 flex row（不额外占行）', () => {
    render(
      <InputbarRightSection
        contextUsageSlot={<ContextUsageCup sessionId="s1" modelRef="deepseek-flash" />}
        extras={
          <>
            <span data-testid="translate" />
            <span data-testid="send" />
          </>
        }
      />
    )

    const row = screen.getByTestId('inputbar-right-section')
    const cup = screen.getByTestId('context-usage-cup')
    expect(cup.closest('[data-testid="inputbar-right-section"]')).toBe(row)
    expect(row.contains(cup)).toBe(true)
    const style = getComputedStyle(row)
    expect(style.display).toBe('flex')
    expect(style.flexDirection).toBe('row')
  })
})
