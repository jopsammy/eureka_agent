/**
 * F21 M3-A——搜索条稳定性与清空态测试（模块8 jsdom，先红后绿）。
 *
 * 变更档：.trae/documents/20261008_模块8_搜索性能取消与预算.md（模块8-20261008-01）。
 *
 * 红锚（改前实读 IdeSearchBar.tsx 2026-10-08）：
 * - :112 effect deps 含 onSearch，而父组件 IdePanel.tsx:563 以行内箭头传入（每次渲染
 *   新函数身份）⇒ 父重渲染会清理并重排 300ms 防抖（本测：250ms 处重渲染 → 旧码把
 *   搜索推迟到 550ms，300ms 到点不触发）；
 * - 清空输入不递进 seqRef（:72）→ 在飞旧搜索 resolve 后把结果回填到已清空的面板
 *   （陈旧渲染；searching 亦被旧响应覆盖）。
 *
 * 注入设计：真组件 + 契约形 mock（onSearch 返回 SearchHit[] 契约载荷非镜像实现）；
 * 防抖推进 350ms = 产品常量 300ms + 50 余量（fake timers 精确推进，f21R6/e25 先例）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { IdeSearchBar } from '../IdeSearchBar'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const ROOT = 'D:/ws/main'

type Hit = { path: string; line: number; text: string }
type SearchFn = (root: string, pattern: string) => Promise<{ hits: Hit[]; truncated: boolean }>

let container: HTMLDivElement
let root: Root | null = null

async function mount(onSearch: SearchFn): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeSearchBar roots={[ROOT]} onSearch={onSearch} onJump={() => undefined} />)
  })
  return container
}

/** 父重渲染（同型同位置 → 组件状态保留；仅 props 身份变化）。 */
async function rerender(onSearch: SearchFn): Promise<void> {
  await act(async () => {
    root!.render(<IdeSearchBar roots={[ROOT]} onSearch={onSearch} onJump={() => undefined} />)
  })
}

function setInput(el: HTMLElement, text: string): void {
  const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
  setter?.call(input, text)
  input.dispatchEvent(new Event('input', { bubbles: true }))
}

async function flushMicrotasks(turns = 8): Promise<void> {
  for (let i = 0; i < turns; i += 1) {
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

function deferred<T>(): { promise: Promise<T>; resolve: (value: T) => void } {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((res) => {
    resolve = res
  })
  return { promise, resolve }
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

describe('F21 M3-A：搜索条稳定性与清空态（父重渲染 / 陈旧回填）', () => {
  it('防抖不被父重渲染重置：250ms 处换 onSearch 身份，300ms 到点按最新 onSearch 触发一次（改前红）', async () => {
    const onA = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    const onB = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    const el = await mount(onA)

    await act(async () => {
      setInput(el, 'probe')
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(250)
    })
    await rerender(onB)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(150)
    })
    await flushMicrotasks()

    expect(onA, '旧身份不得被调用（最新 onSearch 经 ref 收口）').not.toHaveBeenCalled()
    expect(onB, '改前红：父重渲染重置防抖 → 300ms 到点未触发（须按 ref 收口后触发 1 次）').toHaveBeenCalledTimes(1)
    await unmount()
  })

  it('清空输入：在飞旧搜索不悬挂、结果不回填（改前红：陈旧结果回填已清空面板）', async () => {
    const d = deferred<{ hits: Hit[]; truncated: boolean }>()
    const onSearch = vi.fn<SearchFn>(() => d.promise)
    const el = await mount(onSearch)

    await act(async () => {
      setInput(el, 'probe')
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(350)
    })
    await flushMicrotasks()
    expect(onSearch, '搜索已触发（在飞）').toHaveBeenCalledTimes(1)

    // 在飞期间清空输入
    await act(async () => {
      setInput(el, '')
    })
    // 旧搜索此后才返回——不得回填
    await act(async () => {
      d.resolve({ hits: [{ path: `${ROOT}/probe_note.md`, line: 1, text: '' }], truncated: false })
      await Promise.resolve()
    })
    await flushMicrotasks()

    expect(el.querySelector('[data-testid="ide-panel-search-results"]'), '改前红：清空后在飞旧结果回填（陈旧渲染）').toBeNull()
    expect(el.textContent ?? '', 'searching 状态不悬挂').not.toContain('agent.idePanel.searching')
    await unmount()
  })
})
