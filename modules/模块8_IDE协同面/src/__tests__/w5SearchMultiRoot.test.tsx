/**
 * F21 R10-W5——多 root 联合搜索（模块8 jsdom，先红后绿）。
 *
 * 变更文档：.trae/documents/20261008_模块8_工作区搜索修复.md（模块8-20261008-01）。
 *
 * 红锚（改前实读 2026-10-08）：IdeSearchBar props = 单 root（root: string|null）；
 * IdePanel 传 root={activeRoot ?? roots[0]}——多 root 会话（[工作目录, sandbox]）中目标
 * 文件位于非 active root 时搜索 0 命中（人类 dev-100 实测：sandbox/eureka_probe_note.md
 * 已写入，搜 probe_note 永远未命中）。
 *
 * 新判据：roots: string[] 全量 fan-out + 合并（跨 root 文件名命中置首 / truncated 聚合 /
 * 空 roots 禁用）。判据含 path 精确断言（防恒真）。
 *
 * 注入设计：真组件 + 契约形 mock（onSearch 返回 SearchHit[] 契约载荷非镜像实现）；
 * 防抖推进 350ms（产品常量 300ms + 50 余量，f21R6/e25 先例）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { IdeSearchBar } from '../IdeSearchBar'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const R1 = 'D:/ws/main'
const R2 = 'D:/ws/sandbox'
const HIT_R2 = { path: 'D:/ws/sandbox/eureka_probe_note.md', line: 1, text: '' }
const HIT_R1 = { path: 'D:/ws/main/a.ts', line: 5, text: 'const probe_note = 1' }

type Hit = { path: string; line: number; text: string }
type SearchFn = (root: string, pattern: string) => Promise<{ hits: Hit[]; truncated: boolean }>

let container: HTMLDivElement
let root: Root | null = null

async function mountBar(roots: string[], onSearch: SearchFn): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeSearchBar roots={roots} onSearch={onSearch} onJump={() => undefined} />)
  })
  return container
}

async function typePattern(el: HTMLElement, text: string): Promise<void> {
  const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
    setter?.call(input, text)
    input.dispatchEvent(new Event('input', { bubbles: true }))
  })
  await act(async () => {
    await vi.advanceTimersByTimeAsync(350)
  })
  for (let i = 0; i < 8; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

beforeAll(async () => {
  vi.useFakeTimers()
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

afterAll(() => {
  vi.useRealTimers()
})

describe('F21 R10-W5：多 root 联合搜索（fan-out/合并/置首/聚合/禁用）', () => {
  it('多 root 联合：两 root 均被搜索，非 active root（sandbox）命中可见（改前红：单 root 只搜 roots[0]）', async () => {
    const onSearch = vi.fn<SearchFn>(async (r) => {
      if (r === R2) return { hits: [HIT_R2], truncated: false }
      return { hits: [], truncated: false }
    })
    const el = await mountBar([R1, R2], onSearch)
    await typePattern(el, 'probe_note')

    const list = el.querySelector('[data-testid="ide-panel-search-results"]')
    expect(list, '改前红：单 root 组件（roots prop 未消费）搜索不触发/无结果列表').not.toBeNull()
    expect(list!.textContent, 'sandbox 的 eureka_probe_note.md 必须命中（path 精确）').toContain('eureka_probe_note.md')
    expect(list!.getAttribute('data-count'), '合并计数=1').toBe('1')
    expect(onSearch).toHaveBeenCalledTimes(2)
    expect(onSearch.mock.calls.map((c) => c[0]).sort()).toEqual([R1, R2].sort())
    await unmount()
  })

  it('跨 root 合并顺序：文件名命中置首（R1 内容命中在前、R2 文件名命中在后 → 合并后置首）', async () => {
    const onSearch = vi.fn<SearchFn>(async (r) => {
      if (r === R1) return { hits: [HIT_R1], truncated: false }
      if (r === R2) return { hits: [HIT_R2], truncated: false }
      return { hits: [], truncated: false }
    })
    const el = await mountBar([R1, R2], onSearch)
    await typePattern(el, 'probe_note')

    const rows = el.querySelectorAll('[data-testid="ide-panel-search-hit"]')
    expect(rows.length, '两 root 命中各一条合并=2').toBe(2)
    expect(rows[0]?.getAttribute('data-filename-hit'), '改前红：无跨 root 文件名置首（首行应为文件名匹配）').toBe('true')
    expect(rows[0]?.textContent ?? '', '首行含 sandbox 文件').toContain('eureka_probe_note.md')
    expect(rows[1]?.getAttribute('data-filename-hit'), '次行为内容命中').toBe('false')
    await unmount()
  })

  it('truncated 聚合：任一 root 截断 → 统计头 data-truncated=true', async () => {
    const onSearch = vi.fn<SearchFn>(async (r) => {
      if (r === R1) return { hits: [HIT_R1], truncated: true }
      return { hits: [HIT_R2], truncated: false }
    })
    const el = await mountBar([R1, R2], onSearch)
    await typePattern(el, 'probe_note')

    const count = el.querySelector('[data-testid="ide-panel-search-count"]')
    expect(count, '统计头应在场').not.toBeNull()
    expect(count!.getAttribute('data-truncated'), 'truncated 聚合（R1 截断 → 合并截断）').toBe('true')
    await unmount()
  })

  it('空 roots：输入禁用 + 不触发 onSearch（边界）', async () => {
    const onSearch = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    const el = await mountBar([], onSearch)
    const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
    expect(input.disabled, '空 roots → 输入禁用').toBe(true)

    await typePattern(el, 'probe_note')
    expect(onSearch, '禁用态不得触发搜索').not.toHaveBeenCalled()
    await unmount()
  })

  it('单 root 回归：roots=[R1] 正常搜索（接口迁移后单 root 行为不劣化）', async () => {
    const onSearch = vi.fn<SearchFn>(async () => ({ hits: [HIT_R1], truncated: false }))
    const el = await mountBar([R1], onSearch)
    await typePattern(el, 'probe_note')

    const list = el.querySelector('[data-testid="ide-panel-search-results"]')
    expect(list).not.toBeNull()
    expect(onSearch).toHaveBeenCalledTimes(1)
    expect(onSearch.mock.calls[0][0]).toBe(R1)
    expect(list!.textContent, '相对路径展示（R1 下 a.ts）').toContain('a.ts')
    await unmount()
  })
})
