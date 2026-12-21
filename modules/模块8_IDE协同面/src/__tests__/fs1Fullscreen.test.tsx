/**
 * fs1 —— IDE 面板「全屏编辑器 / 全屏终端」组件 DOM 层对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261204_模块8_编辑器终端全屏按钮.md（模块8-20261204-01）。
 * 人类原话：「现在 IDE 对于编辑器、终端只有『最大化编辑器』『最大化终端』按钮。各增加一个
 * 按钮，使其『全屏编辑器』『全屏终端』，使得画面铺满整个 Electron。」
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/ide_panel_fullscreen/red_first/）——改前无 fullscreen 按钮、PanelContainer
 * 无 data-fullscreen、BodySplit 无 data-editor-fullscreen/data-terminal-fullscreen ⇒ 机制
 * 缺位红；测试 import 面只用既有导出（新增 prop 由 esbuild 转译忽略，不炸 collect）⇒ 红全部
 * 来自断言，可归因。
 *
 * 注入设计（手法库 #5 契约驱动 / #7 变因对照；m4aDiffMaximize 同源模板）：
 * - **不 mock IdeEditorPane**——只 mock 重型无 DOM 子件（diff/tree/search/statusbar/xterm/
 *   roundview）+ monacoLoader；由此编辑器全屏按钮走**真实** IdeEditorPane，闭合「真实按钮」
 *   覆盖；IdePanel 依赖 Monaco/xterm 在 jsdom 不可挂载为既有工程事实（monacoLoader mock 阻断
 *   真实 chunk；file=null 时 EditorBody 不挂载、实例不创建）。
 * - 真实 deps/idePanelContextBus/idePanelStore/hostApi；api mock 走 window.api 契约形。
 * - 探头纪律：jsdom 无布局——受控属性迁移（data-*）+ **inline style** 为 DOM 快照波形；
 *   不在 jsdom 断言真实 rect（live 归叶 D）。
 *
 * 窗口标定：flushAsync(12) = mount→render→effects 微任务链实测 ≈6 轮 × 2（m4a 同源）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus, type Ec7PanelContext } from '../idePanelContext'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 重型子件 stub（导出面完整——AGENTS.md §4.8；IdeEditorPane 保持真实，不 mock） ----

vi.mock('../IdeDiffPanel', () => ({
  IdeDiffPanel: () => <div data-testid="ide-panel-stub-diff" />
}))
vi.mock('../IdeFileTree', () => ({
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
vi.mock('../IdeDiffRoundView', () => ({
  IdeDiffRoundView: () => <div data-testid="ide-panel-stub-round" />
}))
vi.mock('../monacoLoader', () => ({
  MONACO_RETRY_COOLDOWN_MS: 2000,
  MONACO_L1_RETRY_DELAYS_MS: [1000, 3000],
  MONACO_RECOVERY_FLAG_PREFIX: 'ide-panel-monaco-recovery:',
  __setMonacoReloadHookForTest: () => undefined,
  getMonacoLoadState: () => ({ status: 'ready', error: null, workerDegraded: false }),
  subscribeMonacoLoadState: () => () => undefined,
  loadMonaco: () =>
    Promise.resolve({
      editor: { setTheme: () => undefined, create: () => ({}), createModel: () => ({ dispose() {} }) },
      KeyMod: {},
      KeyCode: {},
      Range: class {}
    }),
  retryMonacoLoad: () => Promise.resolve({}),
  recoverMonacoByReload: () => undefined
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

const CTX_WITH_DIFF: Ec7PanelContext = {
  questionId: 'q-fs1',
  summary: 'fs1 probe',
  workspaceRoots: [],
  affectedFiles: [{ path: 'D:/ws21/a.ts', baseline: 'old', current: 'new' }],
  terminalFrames: []
}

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

async function mountNode(node: React.ReactElement): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
  })
  for (let i = 0; i < 12; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
  return container
}

async function rerenderNode(node: React.ReactElement): Promise<void> {
  await act(async () => {
    root!.render(node)
  })
  for (let i = 0; i < 4; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

function mountPanel(): Promise<HTMLElement> {
  return mountNode(<IdePanel agentId="a-fs1" sessionId="s-fs1" />)
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

async function flushAsync(rounds = 4): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

// ---- 探针（DOM 快照锚——jsdom 无布局，受控属性 + inline style 为唯一可靠波形） ----

const panel = (el: HTMLElement) => el.querySelector<HTMLElement>('[data-testid="ide-panel"]')
const panelFullscreen = (el: HTMLElement) => panel(el)?.getAttribute('data-fullscreen') ?? null
const editorFullBtn = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-fullscreen"]')
const terminalFullBtn = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-fullscreen"]')
const editorMaxBtn = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-maximize"]')
const terminalMaxBtn = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-maximize"]')
const diffMaxBtn = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-maximize"]')
const editorZone = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-zone"]')
const editorHiddenAttr = (el: HTMLElement) => editorZone(el)?.getAttribute('data-hidden') ?? null
const treeStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-tree"]')
/** 2026-12-07：树区改为 CSS 藏保挂载（不再卸树）——用 data-hidden 断言独占态。 */
const treeHiddenAttr = (el: HTMLElement) =>
  el.querySelector('[data-workspace-zone="tree"]')?.getAttribute('data-hidden') ?? null
const diffStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-diff"]')
const terminalStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-terminal"]')
const foldBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-fold-body"]')
const terminalHeader = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-header"]')
const bodyAttr = (el: HTMLElement, name: string) =>
  el.querySelector(`[${name}]`)?.getAttribute(name) ?? null

async function clickBtn(el: HTMLElement, getter: (el: HTMLElement) => HTMLButtonElement | null): Promise<void> {
  await act(async () => {
    getter(el)!.click()
  })
  await flushAsync(4)
}

// ---------------------------------------------------------------------------

describe('FS1-I0：器械自检（观测动作发生性——锚点命中 0 时不得报产品红绿）', () => {
  it('默认：面板/编辑器/终端在场，编辑器与终端全屏按钮锚点命中 > 0', async () => {
    const el = await mountPanel()
    expect(panel(el), '面板容器在场').not.toBeNull()
    expect(editorZone(el), '编辑器区在场').not.toBeNull()
    expect(terminalStub(el), '终端 stub 在场').not.toBeNull()
    expect(editorFullBtn(el), '改前红：编辑器全屏按钮缺位').not.toBeNull()
    expect(terminalFullBtn(el), '改前红：终端全屏按钮缺位').not.toBeNull()
    expect(editorMaxBtn(el), '既有编辑器最大化按钮在场（对照）').not.toBeNull()
    expect(terminalMaxBtn(el), '既有终端最大化按钮在场（对照）').not.toBeNull()
    await unmount()
  })

  it('有 diff 数据：diff 最大化按钮锚点命中 > 0（互斥测试前置）', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffStub(el), 'diff stub 在场').not.toBeNull()
    expect(diffMaxBtn(el), 'diff 最大化按钮在场').not.toBeNull()
    await unmount()
  })
})

describe('FS1-D：默认全布局态', () => {
  it('全屏按钮 data-fullscreen=false；PanelContainer data-fullscreen=none；BodySplit 两全屏属性=false；非 fixed', async () => {
    const el = await mountPanel()
    expect(editorFullBtn(el)!.getAttribute('data-fullscreen'), '编辑器全屏默认 false').toBe('false')
    expect(terminalFullBtn(el)!.getAttribute('data-fullscreen'), '终端全屏默认 false').toBe('false')
    expect(panelFullscreen(el), '改前红：PanelContainer 无 data-fullscreen').toBe('none')
    expect(bodyAttr(el, 'data-editor-fullscreen'), '改前红：BodySplit 无 data-editor-fullscreen').toBe('false')
    expect(bodyAttr(el, 'data-terminal-fullscreen'), '改前红：BodySplit 无 data-terminal-fullscreen').toBe('false')
    expect(panel(el)!.style.position, '默认非 fixed').not.toBe('fixed')
    expect(editorHiddenAttr(el), '默认编辑器不隐藏').toBe('false')
    expect(treeStub(el), '默认树在场').not.toBeNull()
    await unmount()
  })
})

describe('FS1-E：编辑器全屏进入', () => {
  it('点击 → PanelContainer data-fullscreen=editor + fixed 覆盖 + BodySplit editor-fullscreen=true；树/终端/diff 不渲染；按钮态迁移', async () => {
    const el = await mountPanel()
    expect(editorFullBtn(el), '改前红：编辑器全屏按钮缺位（机制缺位）').not.toBeNull()
    await clickBtn(el, editorFullBtn)

    expect(panelFullscreen(el), 'PanelContainer data-fullscreen=editor').toBe('editor')
    expect(bodyAttr(el, 'data-editor-fullscreen'), 'BodySplit data-editor-fullscreen=true').toBe('true')
    expect(bodyAttr(el, 'data-terminal-fullscreen'), '终端全屏=false').toBe('false')
    expect(editorFullBtn(el)!.getAttribute('data-fullscreen'), '按钮态迁移 true').toBe('true')
    expect(editorFullBtn(el)!.getAttribute('title'), 'title 切退出').toBe('退出全屏编辑器')
    expect(editorFullBtn(el)!.getAttribute('aria-label'), 'aria 切退出').toBe('退出全屏编辑器')
    // 全屏 = 应用内 overlay：PanelContainer fixed 覆盖（inline style 双锚）
    expect(panel(el)!.style.position, 'position=fixed').toBe('fixed')
    expect(panel(el)!.style.zIndex, 'z-index>=1000（建议 1200）').toBe('1200')
    expect(panel(el)!.style.width, 'width=100vw').toBe('100vw')
    expect(panel(el)!.style.height, 'height=100vh').toBe('100vh')
    // 编辑器独占：树卸载、终端/diff 按 editorMaximized 既有语义不渲染
    expect(editorHiddenAttr(el), '编辑器区可见（不隐藏）').toBe('false')
    expect(treeHiddenAttr(el), '树区藏保挂载（data-hidden=true；2026-12-07 不再卸树）').toBe('true')
    expect(terminalStub(el), '编辑器全屏：终端不渲染（沿用 editorMaximized）').toBeNull()
    expect(diffStub(el), '编辑器全屏：diff 不渲染').toBeNull()
    await unmount()
  })
})

describe('FS1-E2：退出编辑器全屏 → 回普通全布局', () => {
  it('再点全屏按钮 → data-fullscreen=none、BodySplit 两属性=false、fixed 撤销、树回场、maximize=false', async () => {
    const el = await mountPanel()
    // 2026-12-07：树区改 CSS 藏保挂载——记下节点身份，退出后必须是同一 DOM 节点（未卸载）。
    const treeBefore = treeStub(el)
    expect(treeBefore, '前置：树在场').not.toBeNull()
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '前置：已进入编辑器全屏').toBe('editor')
    expect(treeHiddenAttr(el), '全屏中：树藏保挂载（data-hidden=true）').toBe('true')
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '退出：none').toBe('none')
    expect(bodyAttr(el, 'data-editor-fullscreen'), '退出：editor-fullscreen=false').toBe('false')
    expect(panel(el)!.style.position, '退出：fixed 撤销').not.toBe('fixed')
    expect(editorFullBtn(el)!.getAttribute('data-fullscreen'), '退出：按钮态 false').toBe('false')
    expect(editorFullBtn(el)!.getAttribute('title'), '退出：title 回进入').toBe('全屏编辑器')
    expect(editorHiddenAttr(el), '退出：编辑器回场').toBe('false')
    expect(treeStub(el), '退出：树回场').not.toBeNull()
    expect(treeStub(el), '退出后树是同一 DOM 节点（未卸载→滚动/展开位置原样保留）').toBe(treeBefore)
    expect(treeHiddenAttr(el), '退出：树 data-hidden=false').toBe('false')
    expect(editorMaxBtn(el)!.getAttribute('data-maximized'), '退出：maximized=false（无脏组合）').toBe('false')
    await unmount()
  })
})

describe('FS1-T：终端全屏进入 / 退出', () => {
  it('点击终端全屏 → data-fullscreen=terminal + terminal-maximized=true；终端体非折叠、tabs 保留；编辑器藏保挂载；树卸载', async () => {
    const el = await mountPanel()
    expect(terminalFullBtn(el), '改前红：终端全屏按钮缺位（机制缺位）').not.toBeNull()
    await clickBtn(el, terminalFullBtn)

    expect(panelFullscreen(el), 'PanelContainer data-fullscreen=terminal').toBe('terminal')
    expect(bodyAttr(el, 'data-terminal-fullscreen'), 'BodySplit data-terminal-fullscreen=true').toBe('true')
    expect(bodyAttr(el, 'data-terminal-maximized'), '终端全屏复用 terminalMaximized=true').toBe('true')
    expect(terminalFullBtn(el)!.getAttribute('data-fullscreen'), '按钮态迁移 true').toBe('true')
    expect(terminalFullBtn(el)!.getAttribute('title'), 'title 切退出').toBe('退出全屏终端')
    expect(panel(el)!.style.position, 'position=fixed').toBe('fixed')
    expect(terminalHeader(el), '终端头行保留（退出按钮可达）').not.toBeNull()
    expect(terminalHeader(el)!.getAttribute('data-hidden'), '终端头行不隐藏').toBe('false')
    expect(foldBody(el)!.getAttribute('data-folded'), '终端体非折叠（maximized 优先于折叠记忆）').toBe('false')
    expect(terminalStub(el), '终端体在场').not.toBeNull()
    // 编辑器 CSS 藏保挂载（monaco + dirty 缓冲不丢）
    expect(editorZone(el), '编辑器区仍在 DOM（保挂载）').not.toBeNull()
    expect(editorHiddenAttr(el), '编辑器区 data-hidden=true（CSS 藏）').toBe('true')
    expect(treeHiddenAttr(el), '树区藏保挂载（data-hidden=true；2026-12-07 不再卸树）').toBe('true')
    expect(diffStub(el), '终端全屏：diff 不渲染（沿用 terminalMaximized）').toBeNull()
    await unmount()
  })

  it('再点终端全屏 → 回全布局：none、terminal-fullscreen=false、terminal-maximized=false、编辑器回场、树回场', async () => {
    const el = await mountPanel()
    await clickBtn(el, terminalFullBtn)
    expect(panelFullscreen(el), '前置：终端全屏').toBe('terminal')
    await clickBtn(el, terminalFullBtn)
    expect(panelFullscreen(el), '退出：none').toBe('none')
    expect(bodyAttr(el, 'data-terminal-fullscreen'), '退出：terminal-fullscreen=false').toBe('false')
    expect(bodyAttr(el, 'data-terminal-maximized'), '退出：terminal-maximized=false').toBe('false')
    expect(panel(el)!.style.position, '退出：fixed 撤销').not.toBe('fixed')
    expect(editorHiddenAttr(el), '退出：编辑器回场').toBe('false')
    expect(treeStub(el), '退出：树回场').not.toBeNull()
    await unmount()
  })
})

describe('FS1-X：五轴互斥（editor/terminal/diff maximize × fullscreen）', () => {
  it('diff 最大化中 → 激活编辑器全屏（编辑器保挂载可点）→ diff 清零、全屏独占', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    await clickBtn(el, diffMaxBtn)
    expect(bodyAttr(el, 'data-diff-maximized'), '前置：diff 最大化').toBe('true')
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '编辑器全屏生效').toBe('editor')
    expect(bodyAttr(el, 'data-diff-maximized'), '互斥：diff 最大化被清零').toBe('false')
    expect(editorHiddenAttr(el), '编辑器全屏：编辑器可见').toBe('false')
    await unmount()
  })

  it('终端全屏中 → 点终端最大化（还原）→ 无脏组合：fullscreen=none 且 maximized=false', async () => {
    const el = await mountPanel()
    await clickBtn(el, terminalFullBtn)
    expect(panelFullscreen(el), '前置：终端全屏').toBe('terminal')
    await clickBtn(el, terminalMaxBtn)
    expect(panelFullscreen(el), '无脏组合：fullscreen=none').toBe('none')
    expect(bodyAttr(el, 'data-terminal-maximized'), '无脏组合：terminal-maximized=false').toBe('false')
    expect(bodyAttr(el, 'data-terminal-fullscreen'), '无脏组合：terminal-fullscreen=false').toBe('false')
    await unmount()
  })

  it('编辑器全屏中 → 点编辑器最大化（还原）→ 无脏组合：fullscreen=none 且 maximized=false', async () => {
    const el = await mountPanel()
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '前置：编辑器全屏').toBe('editor')
    await clickBtn(el, editorMaxBtn)
    expect(panelFullscreen(el), '无脏组合：fullscreen=none').toBe('none')
    expect(bodyAttr(el, 'data-editor-maximized'), '无脏组合：editor-maximized=false').toBe('false')
    expect(bodyAttr(el, 'data-editor-fullscreen'), '无脏组合：editor-fullscreen=false').toBe('false')
    await unmount()
  })

  it('普通编辑器最大化 → 点编辑器全屏 → 全屏生效且 maximized 保持 true（全屏=独占+maximized）', async () => {
    const el = await mountPanel()
    await clickBtn(el, editorMaxBtn)
    expect(bodyAttr(el, 'data-editor-maximized'), '前置：编辑器最大化').toBe('true')
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '编辑器全屏生效').toBe('editor')
    expect(bodyAttr(el, 'data-editor-maximized'), '全屏下 maximized=true').toBe('true')
    expect(bodyAttr(el, 'data-editor-fullscreen'), 'editor-fullscreen=true').toBe('true')
    await unmount()
  })

  it('编辑器全屏中 → 退出 → 点终端最大化 → 终端独占；再点编辑器全屏 → 终端清零、编辑器全屏', async () => {
    const el = await mountPanel()
    await clickBtn(el, editorFullBtn)
    await clickBtn(el, editorFullBtn)
    await clickBtn(el, terminalMaxBtn)
    expect(bodyAttr(el, 'data-terminal-maximized'), '终端最大化生效').toBe('true')
    // 终端最大化下编辑器仍保挂载（可点编辑器全屏按钮）
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '编辑器全屏生效').toBe('editor')
    expect(bodyAttr(el, 'data-terminal-maximized'), '互斥：终端最大化被清零').toBe('false')
    expect(bodyAttr(el, 'data-terminal-fullscreen'), '互斥：终端全屏=false').toBe('false')
    await unmount()
  })
})

describe('FS1-R：纯本地视图态（remount 复位）', () => {
  it('进入编辑器全屏 → unmount → remount（无 reset）→ 回默认 none；store 无全屏字段', async () => {
    const el = await mountPanel()
    await clickBtn(el, editorFullBtn)
    expect(panelFullscreen(el), '前置：编辑器全屏').toBe('editor')
    expect(
      Object.prototype.hasOwnProperty.call(idePanelStore.getState(), 'editorFullscreen'),
      '纯本地视图态——不入 store（E12 先例）'
    ).toBe(false)
    expect(
      Object.prototype.hasOwnProperty.call(idePanelStore.getState(), 'terminalFullscreen'),
      '纯本地视图态——不入 store（E12 先例）'
    ).toBe(false)
    await unmount()
    const el2 = await mountPanel()
    expect(panelFullscreen(el2), 'remount 后本地态复位 none').toBe('none')
    expect(bodyAttr(el2, 'data-editor-fullscreen'), 'remount 后 editor-fullscreen=false').toBe('false')
    await unmount()
  })
})

describe('FS1-P：IdeEditorPane 按钮契约 / 向后兼容（真实组件，宿主未传回调不渲染）', () => {
  it('宿主未传 onToggleFullscreen → 按钮不渲染（向后兼容，沿用 maximize 先例）', async () => {
    const el = await mountNode(<IdeEditorPane file={null} gateLocked={false} reveal={null} />)
    expect(el.querySelector('[data-testid="ide-panel-editor-fullscreen"]'), '无回调 → 无全屏按钮').toBeNull()
    await unmount()
  })

  it('传入回调 → 按钮 data-fullscreen=false，点击触发一次；rerender fullscreen=true → 态迁移 + title 切退出', async () => {
    const spy = vi.fn()
    const el = await mountNode(
      <IdeEditorPane file={null} gateLocked={false} reveal={null} fullscreen={false} onToggleFullscreen={spy} />
    )
    const btn = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-fullscreen"]')
    expect(btn, '改前红：工具栏无全屏按钮').not.toBeNull()
    expect(btn!.getAttribute('data-fullscreen')).toBe('false')
    expect(btn!.getAttribute('title')).toBe('全屏编辑器')
    await act(async () => {
      btn!.click()
    })
    expect(spy, '点击触发一次').toHaveBeenCalledTimes(1)
    await rerenderNode(
      <IdeEditorPane file={null} gateLocked={false} reveal={null} fullscreen={true} onToggleFullscreen={spy} />
    )
    const btn2 = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-fullscreen"]')!
    expect(btn2.getAttribute('data-fullscreen'), 'fullscreen=true 迁移').toBe('true')
    expect(btn2.getAttribute('title'), 'title 切退出').toBe('退出全屏编辑器')
    expect(btn2.getAttribute('aria-label'), 'aria 切退出').toBe('退出全屏编辑器')
    await unmount()
  })
})

