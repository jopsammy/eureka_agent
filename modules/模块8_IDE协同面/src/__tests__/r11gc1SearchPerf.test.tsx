/**
 * F21 R11 G-C1——搜索面 memo 与自适应防抖测试（先红后绿；popper-sword-coding）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md。
 * 调研依据：test_reports/f21/r11/r11_perf_report.md 案1（M2 渲染层全量重渲 + P2/P3 设计）。
 *
 * 红锚（改前实读 IdeSearchBar.tsx 2026-10-10）：
 * - :67 导出未 memo——父（IdePanel.tsx:714-718，行内箭头 props）每次重渲全量传导；
 * - :151-174 结果项渲染内联于 bar 的 map——每次 bar 重渲 200 项全量重算
 *   （每项 new RegExp :55-65 + splitHighlight）；
 * - :116 防抖固定 300ms——截断/慢结果后不自适应（报告 P2：升至 600-800ms）。
 *
 * 注入设计：
 * - 渲染计数 = vi.mock('react-i18next') 计数 useTranslation 调用（项组件不调用该
 *   hook——文件名 chip 文案经 props 传入，计数即 bar 渲染次数，器械隔离）；
 * - 项级渲染工作计数 = hit 对象 text getter 读取计数（背景重渲不改 hits 时增量为 0
 *   ⇔ 项级 memo 命中；改前每键/每背景重渲 +2×N）；
 * - 防抖推进 fake timers 精确推进（f21R6/f21M3 先例）；乱序不回退 = 既有 seqRef
 *   语义回归钉（P2 保底：不引入新时序缺陷）。
 */
import { act, useReducer } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

const { useTranslationMock } = vi.hoisted(() => ({
  useTranslationMock: vi.fn(() => ({ t: (k: string) => k }))
}))

vi.mock('react-i18next', () => ({ useTranslation: useTranslationMock }))

import { IdeSearchBar } from '../IdeSearchBar'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const ROOT = 'D:/ws/main'
/** 模块级常量引用（模拟生产 roots 引用稳定先例——store spread 保留原引用）。 */
const ROOTS = [ROOT]

type Hit = { path: string; line: number; text: string }
type SearchFn = (root: string, pattern: string) => Promise<{ hits: Hit[]; truncated: boolean }>

const stableNoop = (): void => undefined

/** 项级渲染工作 proxy：text 每被读取一次计数一次（渲染期 isFilenameHit/高亮均读 text）。 */
let textReads = 0
const countingHit = (path: string, text: string): Hit => ({
  path,
  line: 3,
  get text() {
    textReads += 1
    return text
  }
})

let container: HTMLDivElement
let root: Root | null = null
let bumpParent: () => void

/** 父 harness：bumpParent 强制父重渲；unstableCallbacks = 生产形态（行内箭头 props）。 */
function Harness({ onSearch, unstableCallbacks }: { onSearch: SearchFn; unstableCallbacks?: boolean }) {
  const [, force] = useReducer((x: number) => x + 1, 0)
  bumpParent = force
  return (
    <IdeSearchBar
      roots={ROOTS}
      onSearch={unstableCallbacks ? (r, p) => onSearch(r, p) : onSearch}
      onJump={unstableCallbacks ? () => undefined : stableNoop}
    />
  )
}

async function mountHarness(onSearch: SearchFn, unstableCallbacks = false): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<Harness onSearch={onSearch} unstableCallbacks={unstableCallbacks} />)
  })
  return container
}

async function rerenderHarness(onSearch: SearchFn, unstableCallbacks = false): Promise<void> {
  await act(async () => {
    root!.render(<Harness onSearch={onSearch} unstableCallbacks={unstableCallbacks} />)
  })
}

async function bumpParentTimes(n: number): Promise<void> {
  for (let i = 0; i < n; i += 1) {
    await act(async () => {
      bumpParent()
    })
  }
}

function setInputOnly(el: HTMLElement, text: string): void {
  const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
  setter?.call(input, text)
  input.dispatchEvent(new Event('input', { bubbles: true }))
}

async function advance(ms: number): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms)
  })
}

async function flushMicrotasks(turns = 8): Promise<void> {
  for (let i = 0; i < turns; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

/** 输入 + 防抖推进（350ms = 产品基础常量 300ms + 50 余量，f21R6 先例）。 */
async function typePattern(el: HTMLElement, text: string): Promise<void> {
  await act(async () => {
    setInputOnly(el, text)
  })
  await advance(350)
  await flushMicrotasks()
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

beforeAll(() => {
  vi.useFakeTimers()
})

afterAll(() => {
  vi.useRealTimers()
})

describe('F21 R11 G-C1：搜索面 memo（P3）', () => {
  it('组件 memo：稳定 props 下父重渲 ×5 → bar 渲染次数零新增（改前红：全量跟随）', async () => {
    const onSearch = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    await mountHarness(onSearch)
    const before = useTranslationMock.mock.calls.length
    await bumpParentTimes(5)
    expect(
      useTranslationMock.mock.calls.length,
      '改前红：父重渲 5 次全量传导到 IdeSearchBar（memo 后须零新增）'
    ).toBe(before)
    await unmount()
  })

  it('项级 memo：行内箭头 props（IdePanel 生产形态）父重渲 ×5 → 结果项 text 读取零新增（改前红）', async () => {
    textReads = 0
    const hits = Array.from({ length: 50 }, (_, i) => countingHit(`${ROOT}/f${i}.ts`, `line with needle ${i}`))
    const onSearch = vi.fn<SearchFn>(async () => ({ hits, truncated: false }))
    const el = await mountHarness(onSearch, true)
    await typePattern(el, 'needle')
    const list = el.querySelector('[data-testid="ide-panel-search-results"]')
    expect(list, '结果列表在场（50 命中）').not.toBeNull()
    expect(list!.getAttribute('data-count')).toBe('50')
    const before = textReads
    await bumpParentTimes(5)
    expect(
      textReads,
      '改前红：行内箭头 → bar 重渲 → 50 项全量重算 text（项级 memo 后须零新增）'
    ).toBe(before)
    await unmount()
  })
})

describe('F21 R11 G-C1：自适应防抖（P2）', () => {
  it('截断结果后下一次搜索防抖升至 800ms（改前红：固定 300ms）', async () => {
    const onSearch = vi.fn<SearchFn>(async () => ({ hits: [countingHit(`${ROOT}/n1.ts`, 'needle hit')], truncated: true }))
    const el = await mountHarness(onSearch)
    // 首搜（300ms 基础档）→ 结果 truncated=true（重负载信号）
    await typePattern(el, 'needle')
    expect(onSearch).toHaveBeenCalledTimes(1)
    // 修订词：改前 300ms 即触发第二笔；自适应后 800ms 内不得触发
    await act(async () => {
      setInputOnly(el, 'needles')
    })
    await advance(350)
    expect(
      onSearch.mock.calls.length,
      '改前红：截断后防抖仍固定 300ms（自适应后 350ms 处不得触发）'
    ).toBe(1)
    await advance(500)
    await flushMicrotasks()
    expect(onSearch.mock.calls.length, '800ms 到点须触发第二笔').toBe(2)
    await unmount()
  })

  it('干净结果不升档：非截断结果后防抖保持 300ms 基础档（门槛不误伤常规节奏）', async () => {
    const onSearch = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    const el = await mountHarness(onSearch)
    await typePattern(el, 'alpha')
    expect(onSearch).toHaveBeenCalledTimes(1)
    await act(async () => {
      setInputOnly(el, 'alphabet')
    })
    await advance(350)
    await flushMicrotasks()
    expect(onSearch.mock.calls.length, '干净结果 → 350ms 内已触发（基础档 300ms 保持）').toBe(2)
    await unmount()
  })

  it('时序保底（回归钉）：新搜索先返回、旧搜索后返回 → 结果不回退到旧 pattern（乱序不回退语义）', async () => {
    const d1 = deferred<{ hits: Hit[]; truncated: boolean }>()
    const onSearch = vi.fn<SearchFn>((_r, pattern) => {
      if (pattern === 'ab') return d1.promise
      return Promise.resolve({ hits: [{ path: `${ROOT}/new-hit.ts`, line: 1, text: '' }], truncated: false })
    })
    const el = await mountHarness(onSearch)
    // 首搜 'ab' 在飞（deferred 未决）
    await act(async () => {
      setInputOnly(el, 'ab')
    })
    await advance(350)
    await flushMicrotasks()
    expect(onSearch).toHaveBeenCalledTimes(1)
    // 修订 'abc'：第二笔立即返回；旧 'ab' 此后才返回——结果不得回退
    await act(async () => {
      setInputOnly(el, 'abc')
    })
    await advance(850)
    await flushMicrotasks()
    expect(onSearch).toHaveBeenCalledTimes(2)
    await act(async () => {
      d1.resolve({ hits: [{ path: `${ROOT}/old-hit.ts`, line: 1, text: '' }], truncated: false })
      await Promise.resolve()
    })
    await flushMicrotasks()
    const list = el.querySelector('[data-testid="ide-panel-search-results"]')
    expect(list, '结果列表在场').not.toBeNull()
    expect(list!.textContent, '新结果在场').toContain('new-hit.ts')
    expect(list!.textContent, '旧搜索后返回不得回填（seq 乱序不回退）').not.toContain('old-hit.ts')
    await unmount()
  })
})

describe('F21 R11 G-C1：既有语义回归（ref 收口 / fan-out 面）', () => {
  it('父换 onSearch 身份（root.render 重挂）：防抖不被重置、按最新 onSearch 触发一次', async () => {
    const onA = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    const onB = vi.fn<SearchFn>(async () => ({ hits: [], truncated: false }))
    const el = await mountHarness(onA)
    await act(async () => {
      setInputOnly(el, 'probe')
    })
    await advance(250)
    await rerenderHarness(onB)
    await advance(150)
    await flushMicrotasks()
    expect(onA, '旧身份不得被调用').not.toHaveBeenCalled()
    expect(onB, 'ref 收口语义保持（300ms 到点触发 1 次）').toHaveBeenCalledTimes(1)
    await unmount()
  })
})
