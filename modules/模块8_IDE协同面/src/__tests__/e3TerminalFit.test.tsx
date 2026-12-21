/**
 * F21 E3 终端可读性 —— FitAddon 精确 fit + fontSize 12（通道 A · 先红后绿）。
 *
 * 变更文档：.trae/documents/20261005_模块8_E3终端fit与12px.md（模块8-20261005-01）。
 *
 * 定位（jsdom 可机械化面；fit() 数值精确性归真实 Chromium 探针
 * test_reports/f21/e3/impl/probe_fit_browser.mjs——jsdom 无真实布局/字体度量，
 * 既有工程事实见 e12Zoom.test.tsx 头注，此处不冒充）：
 * - 探头：模块边界桩注册表（Terminal 构造参数 / loadAddon / fit 调用计数 /
 *   直接 resize 调用序列）——最小 API 面，非镜像实现（e12 monaco 桩同范式）；
 * - 基线：① 改前行为（fontSize 11 + 近似 resize [111,21] ⇒ RED）；② 修复后
 *   fontSize 12 + fit 接线 ⇒ GREEN；③ 回放三态/缩短重置/仅底部自动滚语义零变更。
 * - 触发：FakeResizeObserver 手动回调（确定性）+ viewport scroll 事件注入。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import type { IdePanelTerminalStreamEvent } from '../types'
import { IdeTerminal } from '../IdeTerminal'

/** 模块边界桩共享注册表（vi.hoisted：vi.mock 工厂仅可访问提升变量）。 */
const registry = vi.hoisted(() => ({ terms: [] as unknown[], fits: [] as unknown[] }))

interface TermStub {
  options: Record<string, unknown>
  element: HTMLElement
  viewport: HTMLElement
  addons: unknown[]
  resizes: Array<[number, number]>
  write: ReturnType<typeof vi.fn>
  writeln: ReturnType<typeof vi.fn>
  reset: ReturnType<typeof vi.fn>
  scrollToBottom: ReturnType<typeof vi.fn>
  dispose: ReturnType<typeof vi.fn>
}

interface FitStub {
  fitCalls: number
}

vi.mock('@xterm/xterm', () => {
  class TermStub {
    options: Record<string, unknown>
    element!: HTMLElement
    viewport!: HTMLElement
    addons: unknown[] = []
    resizes: Array<[number, number]> = []
    write = vi.fn()
    writeln = vi.fn()
    reset = vi.fn()
    scrollToBottom = vi.fn()
    dispose = vi.fn()
    constructor(options: Record<string, unknown>) {
      this.options = options
      registry.terms.push(this)
    }
    open(_el: HTMLElement) {
      this.element = document.createElement('div')
      this.viewport = document.createElement('div')
      this.viewport.className = 'xterm-viewport'
      this.element.appendChild(this.viewport)
    }
    loadAddon(addon: unknown) {
      this.addons.push(addon)
    }
    resize(cols: number, rows: number) {
      this.resizes.push([cols, rows])
    }
  }
  return { Terminal: TermStub }
})

vi.mock('@xterm/addon-fit', () => {
  class FitStub {
    fitCalls = 0
    constructor() {
      registry.fits.push(this)
    }
    activate() {}
    dispose() {}
    fit() {
      this.fitCalls += 1
    }
    proposeDimensions() {
      return undefined
    }
  }
  return { FitAddon: FitStub }
})

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

/** FakeResizeObserver：捕获实例，测试手动触发回调（确定性，非概率）。 */
class FakeResizeObserver {
  static instances: FakeResizeObserver[] = []
  constructor(public cb: () => void) {
    FakeResizeObserver.instances.push(this)
  }
  observe(_target: Element) {}
  disconnect() {}
}

const frame = (overrides: Partial<IdePanelTerminalStreamEvent>): IdePanelTerminalStreamEvent => ({
  session_id: 'ses-main',
  agent: 'main',
  command: 'pytest -q',
  stream: 'stdout',
  ts: '2026-10-05T10:00:00Z',
  event_id: 'e3-1',
  ...overrides
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: React.ReactElement) {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
  })
  return container
}

async function rerender(node: React.ReactElement) {
  await act(async () => {
    root!.render(node)
  })
}

async function unmount() {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

function lastTerm(): TermStub {
  const t = registry.terms.at(-1) as TermStub | undefined
  if (!t) throw new Error('器械自检失败：Terminal 实例未创建（观测动作未发生）')
  return t
}

function lastFit(): FitStub {
  const f = registry.fits.at(-1) as FitStub | undefined
  if (!f) throw new Error('器械自检失败：FitAddon 实例未创建')
  return f
}

function terminalBody(): HTMLElement {
  const el = container.querySelector('[data-testid="ide-panel-terminal"]')?.firstElementChild
  if (!el) throw new Error('器械自检失败：TerminalBody 容器未挂载')
  return el as HTMLElement
}

function setViewportMetrics(v: HTMLElement, scrollTop: number, clientHeight: number, scrollHeight: number) {
  Object.defineProperty(v, 'clientHeight', { value: clientHeight, configurable: true })
  Object.defineProperty(v, 'scrollHeight', { value: scrollHeight, configurable: true })
  v.scrollTop = scrollTop
  v.dispatchEvent(new Event('scroll'))
}

beforeAll(async () => {
  ;(globalThis as Record<string, unknown>).ResizeObserver = FakeResizeObserver
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

beforeEach(() => {
  registry.terms.length = 0
  registry.fits.length = 0
  FakeResizeObserver.instances.length = 0
})

afterEach(async () => {
  await unmount()
})

describe('E3 终端配置与 fit 接线（fontSize 12 + FitAddon）', () => {
  it('RED→GREEN 锚：fontSize 必须为 12（CP2 样张裁决；改前 = 11 必红）', async () => {
    await mount(<IdeTerminal frames={[]} />)
    expect(lastTerm().options.fontSize).toBe(12)
  })

  it('FitAddon 实例化并 loadAddon；mount 后立即 fit 一次（初始列宽精确）', async () => {
    await mount(<IdeTerminal frames={[]} />)
    expect(registry.fits.length, '改前红：无 fit addon 依赖').toBeGreaterThanOrEqual(1)
    expect(lastTerm().addons.length).toBe(1)
    expect(lastFit().fitCalls).toBeGreaterThanOrEqual(1)
  })

  it('容器 resize → fit() 被调用且组件不再以近似公式直接 term.resize（公式退役锚）', async () => {
    await mount(<IdeTerminal frames={[]} />)
    terminalBody().getBoundingClientRect = () =>
      ({ width: 800, height: 300, top: 0, left: 0, bottom: 300, right: 800, x: 0, y: 0, toJSON: () => ({}) }) as DOMRect
    await act(async () => {
      FakeResizeObserver.instances.at(-1)!.cb()
    })
    expect(
      lastTerm().resizes,
      '改前红：近似度量直接 resize——800px 实给 [111,21]（11px 精确值应为 119 列，调研表 B）；修复后量测职责移交 fit()，直接 resize 必须为 0'
    ).toHaveLength(0)
    expect(lastFit().fitCalls).toBeGreaterThanOrEqual(1)
  })

  it('红数字锚（缺陷算术存档，两相位恒真）：近似 111 ≠ 精确 119@11px；12px 精确 109（调研表 B）', () => {
    const approx = Math.max(20, Math.floor(800 / 7.2))
    expect(approx).toBe(111)
    expect(approx).not.toBe(119) // 11px 真实精确值——近似每行少 8 列（≈6.7%）
    expect(Math.floor((800 - 14) / 7.2)).toBe(109) // 12px：fit() 应给 109（探针交叉核对）
  })
})

describe('E3 语义零变更护栏（回放三态 + 缩短重置 + 仅底部自动滚）', () => {
  it('三态帧写入语义不变：开始=回显 writeln / chunk=原样 write / exit=彩色行 + 徽标', async () => {
    await mount(<IdeTerminal frames={[]} />)
    const term = lastTerm()
    await rerender(<IdeTerminal frames={[frame({ event_id: 'e3-a' })]} />)
    expect(term.writeln).toHaveBeenCalledTimes(1) // 开始帧命令回显
    await rerender(
      <IdeTerminal
        frames={[frame({ event_id: 'e3-a' }), frame({ event_id: 'e3-b', chunk: 'out\r\n' })]}
      />
    )
    expect(term.write).toHaveBeenCalledWith('out\r\n') // ANSI 保真原样写入
    await rerender(
      <IdeTerminal
        frames={[
          frame({ event_id: 'e3-a' }),
          frame({ event_id: 'e3-b', chunk: 'out\r\n' }),
          frame({ event_id: 'e3-c', exit_code: 0 })
        ]}
      />
    )
    expect(term.writeln).toHaveBeenCalledTimes(2) // + [exit 0] 行
    const badge = container.querySelector('[data-testid="ide-panel-terminal-exit"]')
    expect(badge?.getAttribute('data-exit')).toBe('0')
  })

  it('序列缩短 ⇒ term.reset + 全量重放（回放逻辑 :124-142 不变）', async () => {
    await mount(
      <IdeTerminal
        frames={[frame({ event_id: 'e3-a' }), frame({ event_id: 'e3-b', chunk: 'x' })]}
      />
    )
    const term = lastTerm()
    term.writeln.mockClear()
    term.write.mockClear()
    await rerender(<IdeTerminal frames={[frame({ event_id: 'e3-a' })]} />)
    expect(term.reset).toHaveBeenCalledTimes(1)
    expect(term.writeln).toHaveBeenCalledTimes(1) // 全量重放（开始帧）
    expect(term.write).not.toHaveBeenCalled()
  })

  it('仅停留底部才自动滚：底部→scrollToBottom；离底→不滚（:63-69,103 语义保留）', async () => {
    await mount(<IdeTerminal frames={[]} />)
    const term = lastTerm()
    term.scrollToBottom.mockClear() // mount 时 [frames] effect 空帧也会滚底一次——清零后计数
    // 初始 atBottomRef=true：首帧到达应滚底
    await rerender(<IdeTerminal frames={[frame({ event_id: 'e3-a' })]} />)
    expect(term.scrollToBottom).toHaveBeenCalledTimes(1)
    // 拉离底部（scrollTop 50 + client 100 < scrollHeight 200-4）
    setViewportMetrics(term.viewport, 50, 100, 200)
    await rerender(
      <IdeTerminal frames={[frame({ event_id: 'e3-a' }), frame({ event_id: 'e3-b', chunk: 'y' })]} />
    )
    expect(term.scrollToBottom).toHaveBeenCalledTimes(1) // 离底不滚
    // 回到底部（scrollTop 100 + client 100 ≥ 196）
    setViewportMetrics(term.viewport, 100, 100, 200)
    await rerender(
      <IdeTerminal
        frames={[frame({ event_id: 'e3-a' }), frame({ event_id: 'e3-b', chunk: 'y' }), frame({ event_id: 'e3-c' })]}
      />
    )
    expect(term.scrollToBottom).toHaveBeenCalledTimes(2) // 回底部恢复自动滚
  })
})
