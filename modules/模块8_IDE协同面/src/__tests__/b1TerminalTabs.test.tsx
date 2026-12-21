/**
 * F21 B1 —— 多终端「标签页」UI 组件对抗测试（通道 A · DOM 层）。
 *
 * 变更文档：.trae/documents/20261006_模块8_多终端标签页与invocation契约.md（模块8-20261006-07）。
 * 人类终裁（2026-10-06）：「B1 会话分组+调用级 tab ✓；否决分屏；每个终端有最大化按钮，
 * 覆盖整个 IDE，类似编辑器全屏」。
 *
 * 红先证（popper-sword-coding 两跑制）：
 * - RED = 改前实现跑出断言失败（tab 容器/条目/分组/未标注锚点全缺位——机制缺位红，
 *   证据 red_tabs_ui.txt）；GREEN = 实施后全绿（green_tabs_ui.txt）。
 * - 测试 import 面只用既有导出（新 UI 经 DOM 锚点访问）⇒ 改前 collect 不炸，红可归因。
 *
 * 探针（DOM 快照锚——jsdom 无布局，受控属性迁移为唯一可靠波形，r1a 同款纪律）：
 * - tabs 容器 data-count / 组 data-session-id / tab data-key|data-active|data-finished|
 *   data-exit|data-unlabeled / BodySplit data-terminal-maximized|data-editor-maximized /
 *   折叠体 data-folded（最大化互斥与折叠协同复用 R1-A 已钉锚点）。
 *
 * 注入设计与窗口标定：同 r1aTerminalFold.test.tsx 头注（flushAsync(12) = mount→render→
 * effects 微任务链；批窗 = store 既有 BATCH_WINDOW_MS 200ms + 10ms 余量——标定依据即该常量）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus } from '../idePanelContext'
import { idePanelStore, resetIdePanelStoreForTest, BATCH_WINDOW_MS } from '../idePanelStore'
import type { IdePanelTerminalStreamEvent } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 子组件 stub（data-testid 锚点；导出面完整——AGENTS.md §4.8） ----

vi.mock('../IdeEditorPane', () => ({
  IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
  IdeEditorPane: (props: { onToggleMaximize?: () => void }) => (
    <div data-testid="ide-panel-stub-editor">
      <button data-testid="stub-editor-toggle-max" onClick={props.onToggleMaximize} />
    </div>
  )
}))
vi.mock('../IdeDiffPanel', () => ({
  IdeDiffPanel: () => <div data-testid="ide-panel-stub-diff" />
}))
vi.mock('../IdeFileTree', () => ({
  // F21 R12 案1：IdePanel 新导入面 setTreeAffectedPaths——mock 导出面补齐（AGENTS.md §4.8 规1）
  setTreeAffectedPaths: () => undefined,
  IdeFileTree: () => <div data-testid="ide-panel-stub-tree" />
}))
vi.mock('../IdeSearchBar', () => ({
  IdeSearchBar: () => <div data-testid="ide-panel-stub-search" />
}))
vi.mock('../IdeStatusBar', () => ({
  IdeStatusBar: () => <div data-testid="ide-panel-stub-statusbar" />
}))
vi.mock('../IdeTerminal', () => ({
  IdeTerminal: () => <div data-testid="ide-panel-stub-terminal" />
}))
vi.mock('../IdeHumanTerminal', () => ({
  IdeHumanTerminal: () => <div data-testid="ide-panel-stub-human-terminal" />
}))
vi.mock('../monacoLoader', () => ({
  loadMonaco: () => Promise.resolve({ editor: { setTheme: () => undefined } })
}))

// ---- api mock（契约形全量——hostApi.ts IdePanelApi 接口面） ----

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async () => ({ tree: [] }),
      readFile: async (path: string) => ({ content: `c:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: 'h' }),
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: [], baselineId: 'b' }),
      reveal: async () => ({ status: 'ok', opened: true }),
      getGateState: async () => ({ locked: false, reason: null }),
      onFsEvent: () => () => undefined,
      onGateChange: () => () => undefined,
      onTraceEvent: () => () => undefined,
      onTerminalEvent: () => () => undefined,
      onWatcherHealth: () => () => undefined,
      onHumanTerminalEvent: () => () => undefined,
      humanTerminalSpawn: async () => ({ terminal_id: 'ht-mock-1', pid: 1, cols: 80, rows: 24, shell: 'powershell.exe' }),
      humanTerminalWrite: async () => ({ applied: true }),
      humanTerminalResize: async () => ({ applied: true }),
      humanTerminalKill: async () => ({ killed: true })
    }
  }
}

// ---- fixtures ----

const frame = (over: Record<string, unknown>): IdePanelTerminalStreamEvent =>
  ({
    session_id: 'ses-a',
    agent: 'main',
    command: 'npm test',
    stream: 'stdout',
    ts: '2026-10-06T00:00:00Z',
    event_id: 'e-x',
    ...over
  }) as IdePanelTerminalStreamEvent

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined }
  })
})

afterAll(() => {
  resetIdePanelHostForTest()
  delete (window as unknown as { api?: unknown }).api
})

beforeEach(() => {
  installApiMock()
  resetIdePanelStoreForTest()
  idePanelContextBus.publishEc7Context(null)
})

afterEach(() => {
  vi.useRealTimers()
})

let container: HTMLDivElement
let root: Root | null = null

async function mountPanel(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="a-b1" sessionId="s-b1" />)
  })
  for (let i = 0; i < 12; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
  return container
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

async function flushAsync(rounds = 12): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

// ---- 探针（DOM 快照锚） ----

const terminalStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-terminal"]')
const editorStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-editor"]')
const treeStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-tree"]')
/** 2026-12-07：树区改为 CSS 藏保挂载（不再卸树）——用 data-hidden 断言独占态。 */
const treeHiddenAttr = (el: HTMLElement) =>
  el.querySelector('[data-workspace-zone="tree"]')?.getAttribute('data-hidden') ?? null
const tabsBox = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-tabs"]')
const tabItems = (el: HTMLElement) => Array.from(el.querySelectorAll('[data-testid="ide-panel-terminal-tab"]'))
const tabOf = (el: HTMLElement, key: string) =>
  el.querySelector(`[data-testid="ide-panel-terminal-tab"][data-key="${key}"]`)
const groups = (el: HTMLElement) => Array.from(el.querySelectorAll('[data-testid="ide-panel-terminal-group"]'))
const selectBtnOf = (el: HTMLElement, key: string) =>
  tabOf(el, key)?.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-tab-select"]')
const maxBtnOf = (el: HTMLElement, key: string) =>
  tabOf(el, key)?.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-tab-maximize"]')
const closeBtnOf = (el: HTMLElement, key: string) =>
  tabOf(el, key)?.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-tab-close"]')
const foldHeader = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-collapse"]')
const foldBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-fold-body"]')
const terminalMaxAttr = (el: HTMLElement) => el.querySelector('[data-terminal-maximized]')?.getAttribute('data-terminal-maximized')
const editorMaxAttr = (el: HTMLElement) => el.querySelector('[data-editor-maximized]')?.getAttribute('data-editor-maximized')

/** 注入终端帧并推进批窗（BATCH_WINDOW_MS + 10ms 余量——store 既有常量标定）。 */
async function pushFrames(...frames: IdePanelTerminalStreamEvent[]): Promise<void> {
  vi.useFakeTimers()
  act(() => {
    for (const f of frames) idePanelStore.addTerminalFrame(f)
  })
  await act(async () => {
    vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
  })
  vi.useRealTimers()
  await flushAsync(4)
}

// ---------------------------------------------------------------------------

describe('B1-I0：器械自检（观测动作发生性——锚点命中 0 时不得报产品红绿）', () => {
  it('面板 + 终端 stub 在场；空态 tab 容器在场（data-count=0 + 空态提示锚）', async () => {
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel"]'), '面板容器在场').not.toBeNull()
    expect(terminalStub(el), '终端 stub 在场（器械自检：观测面可达）').not.toBeNull()
    const box = tabsBox(el)
    expect(box, '改前红：B1 tab 容器缺位（机制缺位）').not.toBeNull()
    expect(box!.getAttribute('data-count'), '空态计数 0').toBe('0')
    expect(el.querySelector('[data-testid="ide-panel-terminal-tabs-empty"]'), '改前红：空态提示锚缺位').not.toBeNull()
    await unmount()
  })
})

describe('B1-R1：tab 开桶与分组（called 帧自动开 tab；会话分组）', () => {
  it('单帧 → 1 tab；两会话 → 2 组（组头 data-session-id）且 tab 归组正确', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ invocation_id: 'a1', event_id: 'e1' }))
    const box = tabsBox(el)
    expect(box!.getAttribute('data-count')).toBe('1')
    expect(tabItems(el)).toHaveLength(1)
    await pushFrames(frame({ session_id: 'ses-b', agent: 'GN-004', invocation_id: 'b1', event_id: 'e2' }))
    expect(groups(el), '改前红：分组锚缺位').toHaveLength(2)
    expect(
      groups(el).map((g) => g.getAttribute('data-session-id')),
      '组序 = 首见序'
    ).toEqual(['ses-a', 'ses-b'])
    expect(groups(el)[0].querySelectorAll('[data-testid="ide-panel-terminal-tab"]')).toHaveLength(1)
    expect(groups(el)[1].querySelectorAll('[data-testid="ide-panel-terminal-tab"]')).toHaveLength(1)
    await unmount()
  })

  it('契约核心价值：同会话同命令两次调用（不同 invocation_id）→ 两个独立 tab', async () => {
    const el = await mountPanel()
    await pushFrames(
      frame({ invocation_id: 'c1', event_id: 'e1', command: 'npm test -- --run' }),
      frame({ invocation_id: 'c2', event_id: 'e2', command: 'npm test -- --run' })
    )
    expect(tabItems(el), '改前红：R1 前单流无 tab（同命令折叠）').toHaveLength(2)
    expect(tabItems(el)[0].textContent, 'tab 标题=命令截断').toContain('npm test')
    await unmount()
  })
})

describe('B1-R2：完成态与关闭（exit 不关闭 / 手动关 ×）', () => {
  it('exit 帧 → tab data-finished=true + data-exit 且不关闭', async () => {
    const el = await mountPanel()
    await pushFrames(
      frame({ invocation_id: 'c1', event_id: 'e1' }),
      frame({ invocation_id: 'c1', event_id: 'e2', chunk: 'ok\n' }),
      frame({ invocation_id: 'c1', event_id: 'e3', exit_code: 0 })
    )
    const tab = tabOf(el, 'ses-a::c1')
    expect(tab, '完成态不关闭（tab 保留）').not.toBeNull()
    expect(tab!.getAttribute('data-finished')).toBe('true')
    expect(tab!.getAttribute('data-exit')).toBe('0')
    await unmount()
  })

  it('手动关（×）→ tab 移除 + 其余 tab 保留', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ invocation_id: 'c1', event_id: 'e1' }), frame({ invocation_id: 'c2', event_id: 'e2' }))
    expect(closeBtnOf(el, 'ses-a::c1'), '改前红：关闭钮缺位').not.toBeNull()
    await act(async () => {
      closeBtnOf(el, 'ses-a::c1')!.click()
    })
    await flushAsync(4)
    expect(tabOf(el, 'ses-a::c1'), '已关闭').toBeNull()
    expect(tabItems(el)).toHaveLength(1)
    await unmount()
  })
})

describe('B1-R3：tab 切换（单视图；active 迁移 + store 选定）', () => {
  it('默认 active = 最新桶；点击切换 → data-active 迁移 + store.activeTerminalKey 更新', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ invocation_id: 'c1', event_id: 'e1' }), frame({ invocation_id: 'c2', event_id: 'e2' }))
    expect(tabOf(el, 'ses-a::c2')!.getAttribute('data-active'), '默认最新桶（派生回退）').toBe('true')
    expect(selectBtnOf(el, 'ses-a::c1'), '改前红：tab 选择钮缺位').not.toBeNull()
    await act(async () => {
      selectBtnOf(el, 'ses-a::c1')!.click()
    })
    await flushAsync(4)
    expect(tabOf(el, 'ses-a::c1')!.getAttribute('data-active')).toBe('true')
    expect(tabOf(el, 'ses-a::c2')!.getAttribute('data-active')).toBe('false')
    const s = idePanelStore.getState() as unknown as { activeTerminalKey?: string | null }
    expect(s.activeTerminalKey).toBe('ses-a::c1')
    await unmount()
  })
})

describe('B1-R4：每终端最大化（覆盖整个 IDE；与 editorMaximized 互斥；不做分屏）', () => {
  it('tab 最大化钮 → 终端独占（data-terminal-maximized=true / 编辑器保挂载隐藏 / 树卸载）+ tab 条保留；再点还原', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ invocation_id: 'c1', event_id: 'e1' }), frame({ invocation_id: 'c2', event_id: 'e2' }))
    expect(maxBtnOf(el, 'ses-a::c1'), '改前红：每终端最大化钮缺位').not.toBeNull()
    await act(async () => {
      maxBtnOf(el, 'ses-a::c1')!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el), '终端独占面板').toBe('true')
    expect(tabOf(el, 'ses-a::c1')!.getAttribute('data-active'), '最大化目标成为 active').toBe('true')
    const s = idePanelStore.getState() as unknown as { activeTerminalKey?: string | null }
    expect(s.activeTerminalKey).toBe('ses-a::c1')
    expect(editorStub(el), '编辑器保挂载（monaco dirty 缓冲不丢——R1-A 语义）').not.toBeNull()
    expect(
      el.querySelector('[data-testid="ide-panel-editor-zone"]')!.getAttribute('data-hidden'),
      '编辑区 data-hidden'
    ).toBe('true')
    expect(treeHiddenAttr(el), '树区藏保挂载（data-hidden=true；2026-12-07 不再卸树）').toBe('true')
    expect(tabsBox(el), '最大化时 tab 条保留（V2 §5.4 交点①——否则无法切换实例）').not.toBeNull()
    expect(tabItems(el)).toHaveLength(2)
    // 再点该 tab 最大化钮（此时为还原）→ 回 tab 布局
    await act(async () => {
      maxBtnOf(el, 'ses-a::c1')!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el)).toBe('false')
    expect(treeStub(el), '树回场').not.toBeNull()
    expect(tabsBox(el)).not.toBeNull()
    await unmount()
  })

  it('与 editorMaximized 互斥（复用 R1-A 互斥清零；编辑器最大化时终端区含 tab 条卸载）', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ invocation_id: 'c1', event_id: 'e1' }))
    await act(async () => {
      maxBtnOf(el, 'ses-a::c1')!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el)).toBe('true')
    // 还原
    await act(async () => {
      maxBtnOf(el, 'ses-a::c1')!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el)).toBe('false')
    // 编辑器最大化（stub 内按钮——E12 通道）
    await act(async () => {
      el.querySelector<HTMLButtonElement>('[data-testid="stub-editor-toggle-max"]')!.click()
    })
    await flushAsync(4)
    expect(editorMaxAttr(el), 'E12 语义：编辑器最大化生效').toBe('true')
    expect(terminalMaxAttr(el), '互斥：终端最大化被清零').toBe('false')
    expect(tabsBox(el), 'E12 既有行为：编辑器最大化时终端区（含 tab 条）卸载').toBeNull()
    await unmount()
  })
})

describe('B1-R5：折叠协同与未标注兼容桶', () => {
  it('折叠 → 全区藏（tab 条随折叠体保挂载）；展开回场', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ invocation_id: 'c1', event_id: 'e1' }))
    expect(tabsBox(el), '前置：tab 条在场').not.toBeNull()
    expect(foldHeader(el), 'R1-A 折叠头在场（协同前置）').not.toBeNull()
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldBody(el)!.getAttribute('data-folded'), '折叠=保挂载藏 UI（区级语义不变）').toBe('true')
    expect(tabsBox(el), 'tab 条仍在 DOM（随折叠体 display 隐藏）').not.toBeNull()
    expect(terminalStub(el), '终端 stub 仍在 DOM（R1-A 保挂载不回退）').not.toBeNull()
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldBody(el)!.getAttribute('data-folded')).toBe('false')
    await unmount()
  })

  it('未标注兼容桶：无 invocation_id 旧帧 → 「未标注」tab（data-unlabeled=true）', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ event_id: 'e1' }), frame({ event_id: 'e2' }))
    expect(tabItems(el), '改前红：旧帧兼容桶缺位').toHaveLength(1)
    expect(tabItems(el)[0].getAttribute('data-unlabeled')).toBe('true')
    expect(tabItems(el)[0].getAttribute('data-key')).toBe('ses-a::__unlabeled__')
    await unmount()
  })
})
