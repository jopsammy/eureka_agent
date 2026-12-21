/**
 * F21 R6——搜索结果展示改善测试（模块8 jsdom，先红后绿）。
 *
 * 变更文档：.trae/documents/20261006_模块8_工作区搜索缺陷修复.md（模块8-20261006-01）。
 *
 * 改前红锚（实读组件 IdeSearchBar.tsx 2026-10-06）：
 * - :91 只显裸 basename（split('/').pop()）——同名命中无目录上下文不可辨认；
 * - 无命中统计头；无关键词高亮；:81 hits.length>0 才渲染 → 0 命中静默无反馈。
 *
 * 注入设计：真组件 + 契约形 mock（onSearch 返回 SearchHit[] 契约载荷，非镜像实现）；
 * 防抖推进 350ms = IdeSearchBar 产品常量 300ms + 50 余量（fake timers 精确推进，
 * e25 先例）；触发确定性：setState 同步链 + 微任务 flush，无 sleep 无轮询。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { IdeSearchBar } from '../IdeSearchBar'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const ROOT = 'D:/eureka_agent'

/** 契约形命中载荷（含文件名命中 text='' 与内容命中两类）。 */
const HITS = [
  { path: 'D:/eureka_agent/README.md', line: 1, text: '' },
  { path: 'D:/eureka_agent/modules/模块8_IDE协同面/src/app.ts', line: 3, text: 'const needle = 1 // README.md ref' }
]

let container: HTMLDivElement
let root: Root | null = null

async function mountBar(onSearch: () => Promise<{ hits: typeof HITS; truncated: boolean }>): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeSearchBar roots={[ROOT]} onSearch={onSearch} onJump={() => undefined} />)
  })
  return container
}

/** 输入注入（受控 textarea 原生 setter 同族——input 原生 value setter + input 事件）。 */
async function typePattern(el: HTMLElement, text: string): Promise<void> {
  const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
    setter?.call(input, text)
    input.dispatchEvent(new Event('input', { bubbles: true }))
  })
  // 防抖推进 350ms = 产品常量 300ms + 50 余量（fake timers 精确推进）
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

describe('F21 R6：搜索结果展示（路径上下文/统计/文件名 chip/高亮/空反馈）', () => {
  it('结果行显示 root 相对路径（目录上下文）而非裸 basename + 文件名命中 chip', async () => {
    const onSearch = vi.fn().mockResolvedValue({ hits: HITS, truncated: false })
    const el = await mountBar(onSearch)
    await typePattern(el, 'README.md')

    const list = el.querySelector('[data-testid="ide-panel-search-results"]')
    expect(list, '结果列表应在场').not.toBeNull()
    // 改前红锚：裸 basename（'app.ts'）无 'modules/' 目录上下文
    expect(list!.textContent, '改前红：须含相对路径目录段（modules/…）').toContain('modules/')
    // 文件名命中 chip（text='' → 文件名匹配标识）
    expect(el.querySelector('[data-testid="ide-panel-search-hit-filename"]'), '改前红：文件名命中无标识 chip').not.toBeNull()
    await unmount()
  })

  it('统计头：文件数 + 命中数 + 截断标注', async () => {
    const onSearch = vi.fn().mockResolvedValue({ hits: HITS, truncated: true })
    const el = await mountBar(onSearch)
    await typePattern(el, 'README.md')

    const count = el.querySelector('[data-testid="ide-panel-search-count"]')
    expect(count, '改前红：无统计头').not.toBeNull()
    expect(count!.getAttribute('data-files'), '文件数（2 个文件——HITS 两路径）').toBe('2')
    expect(count!.getAttribute('data-count'), '命中数（2 条）').toBe('2')
    expect(count!.getAttribute('data-truncated'), '截断标注可见（truncated 契约面）').toBe('true')
    await unmount()
  })

  it('关键词高亮：命中行文本中 pattern 匹配段有高亮标记', async () => {
    const onSearch = vi.fn().mockResolvedValue({ hits: HITS, truncated: false })
    const el = await mountBar(onSearch)
    await typePattern(el, 'needle')

    expect(el.querySelector('[data-testid="ide-panel-search-highlight"]'), '改前红：无关键词高亮').not.toBeNull()
    await unmount()
  })

  it('0 命中显式反馈：搜索完成后显示无命中（不再静默空白）', async () => {
    const onSearch = vi.fn().mockResolvedValue({ hits: [], truncated: false })
    const el = await mountBar(onSearch)
    await typePattern(el, 'ZZZ_NO_SUCH')

    expect(el.querySelector('[data-testid="ide-panel-search-empty"]'), '改前红：0 命中静默无反馈').not.toBeNull()
    await unmount()
  })
})
