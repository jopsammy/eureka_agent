/**
 * F21 R15 Lane A —— md 首开解析延后（R15A）对抗测试（通道 A · browser mode）。
 *
 * 变更档：.trae/documents/20261011_模块8_R15A_卡顿主犯修复.md（模块8-20261011-06）。
 * 立案：test_reports/f21/r15/m1/REPORT.md —— md 首开全量解析 246–297ms 阻塞点击任务
 * （R14B 的 memo+内容键缓存只防「同内容重复解析」，防不了「首次打开/换文件」）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：挂载即全量 ReactMarkdown 同步解析（解析替身调用数 = 1，无中间态）。
 * - 修后：首开先出「可读中间态（源码原文）」（data-testid=ide-md-preview-fallback），
 *   requestIdleCallback 到点后在独立任务内解析并替换；同文件流式刷新保持旧快照
 *   （不回落原文闪烁）；换文件回落新文件原文；替换后滚动锚点（scrollTop）保持。
 *
 * 器械纪律：解析替身（react-markdown stub）记录每次「解析执行」调用与 children——
 * 「解析是否发生在挂载任务内」的机判代理；idle 调度以受控桩捕获（逐条可按序刷仓），
 * 保证「延后发生在挂载之后」可红先证、非恒真。mock 仅三刀（与 r14b/f21e1 同款，
 * 仅本文件作用域）。
 */
import { act, cleanup, render, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mdRenders = vi.hoisted(() => ({ list: [] as string[] }))

// 探查桩：每次调用即一次「解析执行」（不镜像实现——只记录调用与 children 透传）。
vi.mock('react-markdown', () => ({
  default: ({ children }: { children: string }) => {
    mdRenders.list.push(children)
    return <div data-testid="md-stub">{children}</div>
  }
}))

// 刀 1：ThemeProvider（导出面完整——mock 缺命名导出 = collect 期 SyntaxError）
vi.mock('@renderer/context/ThemeProvider', () => ({
  ThemeProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

// 刀 2：ImagePreviewLayout（TDZ 断环 stub；f21e1 同款）
vi.mock('@renderer/components/Preview/ImagePreviewLayout', () => ({
  default: ({ children }: any) => <div className="image-preview-layout">{children}</div>
}))

import MarkdownPreview, { MD_PREVIEW_DEFER_THRESHOLD } from '@renderer/pages/agents/components/idepanel/MarkdownPreview'

afterEach(cleanup)

/** 受控 idle 桩：捕获回调（可按序刷仓）；cancel 真移除（防陈旧回调串扰）。 */
const idlePending = new Map<number, () => void>()
let idleNextId = 1
let origRic: typeof window.requestIdleCallback | undefined
let origCic: typeof window.cancelIdleCallback | undefined

beforeEach(() => {
  mdRenders.list.length = 0
  idlePending.clear()
  idleNextId = 1
  origRic = window.requestIdleCallback
  origCic = window.cancelIdleCallback
  ;(window as unknown as Record<string, unknown>).requestIdleCallback = (cb: IdleRequestCallback) => {
    const id = idleNextId++
    idlePending.set(id, () => cb({ didTimeout: false, timeRemaining: () => 50 } as IdleDeadline))
    return id
  }
  ;(window as unknown as Record<string, unknown>).cancelIdleCallback = (id: number) => {
    idlePending.delete(id)
  }
})

afterEach(() => {
  if (origRic) (window as unknown as Record<string, unknown>).requestIdleCallback = origRic
  if (origCic) (window as unknown as Record<string, unknown>).cancelIdleCallback = origCic
  idlePending.clear()
})

/** 生成超过延后阈值的 md 内容（多行形态，滚动/替换高度真实）。
 * 注意：RED 跑（修前组件）时 `MD_PREVIEW_DEFER_THRESHOLD` 尚未导出 ⇒ 本地兜底 20_000，
 * 保证两跑的内容形态一致（判据不被夹具退化影响）。 */
const THRESHOLD = typeof MD_PREVIEW_DEFER_THRESHOLD === 'number' ? MD_PREVIEW_DEFER_THRESHOLD : 20_000

function bigContent(tag: string): string {
  const lines = [`# Big Title ${tag}`, '']
  while (lines.join('\n').length <= THRESHOLD + 2000) {
    lines.push(`- line-${lines.length} ${tag} content content content`)
  }
  return lines.join('\n')
}

async function flushIdle(): Promise<void> {
  await act(async () => {
    const cbs = [...idlePending.values()]
    idlePending.clear()
    for (const cb of cbs) cb()
  })
}

describe('R15A：md 首开解析延后（idle + 可读中间态）', () => {
  it('大 md 首开：挂载任务内零解析 + 中间态可读先行 + idle 后解析替换（改前红）', async () => {
    const BIG = bigContent('A')
    const { container } = render(<MarkdownPreview content={BIG} filePath="a.md" />)
    // 器械自检：容器锚点在场（否则后续断言无对象）
    expect(container.querySelectorAll('[data-testid="ide-md-preview"]').length).toBeGreaterThan(0)
    // 改前红：挂载即全量解析（=1）；修复后挂载任务内零解析（延后）
    expect(mdRenders.list.length, '大 md 首开不得在挂载任务内同步解析（点击任务外移）').toBe(0)
    const fb = container.querySelector('[data-testid="ide-md-preview-fallback"]')
    expect(fb, '可读中间态（源码原文）先行').not.toBeNull()
    expect((fb?.textContent ?? '').length, '中间态即可读内容（非空骨架）').toBeGreaterThan(THRESHOLD)
    expect(idlePending.size, '延后调度已挂（idle 单发）').toBe(1)

    await flushIdle()
    expect(mdRenders.list.length, 'idle 到点后解析一次').toBe(1)
    expect(container.querySelector('[data-testid="ide-md-preview-fallback"]'), '解析态替换中间态').toBeNull()
    expect(within(container).getByTestId('md-stub').textContent).toBe(BIG)
  })

  it('负向对照：小 md 不延后（立即解析、无中间态；防过度延后）', () => {
    const { container } = render(<MarkdownPreview content="# Small Title" filePath="s.md" />)
    expect(mdRenders.list.length, '小内容解析 <20ms 级——立即解析').toBe(1)
    expect(container.querySelector('[data-testid="ide-md-preview-fallback"]')).toBeNull()
    expect(idlePending.size, '小内容不得挂 idle 延后').toBe(0)
  })

  it('流式档（同文件内容刷新）：保持旧快照不回落原文（无闪烁），idle 后无缝替换', async () => {
    const A = bigContent('STREAM-A')
    const B = bigContent('STREAM-B')
    const { container, rerender } = render(<MarkdownPreview content={A} filePath="a.md" />)
    await flushIdle()
    expect(mdRenders.list.length).toBe(1)

    rerender(<MarkdownPreview content={B} filePath="a.md" />)
    expect(
      container.querySelector('[data-testid="ide-md-preview-fallback"]'),
      '同文件刷新不得回落原文（防逐帧闪烁）'
    ).toBeNull()
    expect(mdRenders.list.length, '新内容解析同样延后（未刷 idle 前不解析）').toBe(1)
    expect(within(container).getByTestId('md-stub').textContent, '替换前保持旧快照').toBe(A)
    expect(idlePending.size).toBe(1)

    await flushIdle()
    expect(mdRenders.list.length).toBe(2)
    expect(within(container).getByTestId('md-stub').textContent).toBe(B)
  })

  it('换文件（filePath 变化）：回落新文件原文中间态（不得显示旧文件残留）', async () => {
    const A = bigContent('FILE-A')
    const B = bigContent('FILE-B')
    const { container, rerender } = render(<MarkdownPreview content={A} filePath="a.md" />)
    await flushIdle()

    rerender(<MarkdownPreview content={B} filePath="b.md" />)
    const fb = container.querySelector('[data-testid="ide-md-preview-fallback"]')
    expect(fb, '换文件 → 新文件原文先行').not.toBeNull()
    expect((fb?.textContent ?? '').includes('Big Title FILE-B'), '中间态 = 新文件原文（非旧文件残留）').toBe(true)

    await flushIdle()
    expect(within(container).getByTestId('md-stub').textContent).toBe(B)
  })

  it('滚动锚点：中间态→解析态替换后 scrollTop 保持（防错位）', async () => {
    const BIG = bigContent('SCROLL')
    const { container, getByTestId } = render(
      <div data-testid="scroll-wrap" style={{ height: 200, overflowY: 'auto' }}>
        <MarkdownPreview content={BIG} filePath="scroll.md" />
      </div>
    )
    const wrap = getByTestId('scroll-wrap')
    wrap.scrollTop = 321
    // 器械自检：中间态确实可滚动（内容高 > 视口）——否则 scrollTop 断言无区分力
    const stub = container.querySelector('[data-testid="md-stub"]') as HTMLElement | null
    const cs = stub ? getComputedStyle(stub) : null
    expect(
      wrap.scrollTop,
      `器械自检：中间态可滚动（scrollHeight=${wrap.scrollHeight} clientHeight=${wrap.clientHeight} ` +
        `scrollWidth=${wrap.scrollWidth} stubH=${stub?.scrollHeight} stubWS=${cs?.whiteSpace} stubTxt=${(stub?.textContent ?? '').length}）`
    ).toBeGreaterThan(0)

    await flushIdle()
    expect(container.querySelector('[data-testid="ide-md-preview-fallback"]')).toBeNull()
    expect(Math.abs(wrap.scrollTop - 321), '替换后滚动位置保持（±2px）').toBeLessThanOrEqual(2)
  })
})
