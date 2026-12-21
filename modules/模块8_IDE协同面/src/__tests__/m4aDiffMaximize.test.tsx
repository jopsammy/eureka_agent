/**
 * F21 M4-A —— diff 区全屏最大化（三轴最大化第三轴）组件 DOM 层对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261008_模块8_diff区全屏最大化.md（模块8-20261008-07）。
 * 人类实机追加需求（原话）：「对比（diff）页也应该有类似编辑器、终端那样完全放大到整个
 * ide的能力（有时候就想看改的地方，就无需全文重看）」。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/f21/r10/m4_a_diff_max/red/）——改前 diff 区无最大化按钮、BodySplit 无
 * data-diff-maximized、终端头行无 data-hidden 锚 ⇒ 机制缺位红；实施后转 GREEN。
 * 测试 import 面只用既有导出（无新增 API 依赖）⇒ collect 不炸，红全部来自断言——
 * 红可归因。
 *
 * 注入设计（手法库 #5 契约驱动 stub + #7 变因对照；R1-A/e2DefaultFace 同源模板）：
 * - vi.mock 全部子组件为 data-testid 锚点 stub（不镜像实现——IdePanel 依赖 Monaco/xterm
 *   在 jsdom 不可挂载为既有工程事实）；mock 导出面完整（AGENTS.md §4.8，缺项即器械假红）；
 * - 真实 deps/idePanelContextBus/idePanelStore/hostApi；api mock 走 window.api 契约形；
 * - 数据注入确定性：diff = publishEc7Context（真实总线 API）；
 * - 探头纪律：jsdom 无布局——受控属性迁移（data-*）为 DOM 快照波形（R1-A 先例）；
 *   编辑器/终端隐藏以「stub 仍在 DOM（保挂载）」+ data-hidden/data-folded 属性迁移双锚，
 *   不冒充布局断言。
 *
 * 窗口标定：flushAsync(12) = mount→render→effects 微任务链实测 ≈6 轮 × 2（R1-A/e2 同源）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus, type Ec7PanelContext } from '../idePanelContext'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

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

const CTX_WITH_DIFF: Ec7PanelContext = {
  questionId: 'q-m4a',
  summary: 'm4a probe',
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

async function mountPanel(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="a-m4a" sessionId="s-m4a" />)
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

// ---- 探针（DOM 快照锚——jsdom 无布局，受控属性迁移为唯一可靠波形） ----

const editorStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-editor"]')
const diffStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-diff"]')
const treeStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-tree"]')
/** 2026-12-07：树区改为 CSS 藏保挂载（不再卸树）——用 data-hidden 断言独占态。 */
const treeHiddenAttr = (el: HTMLElement) =>
  el.querySelector('[data-workspace-zone="tree"]')?.getAttribute('data-hidden') ?? null
const terminalStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-terminal"]')
const editorZone = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-zone"]')
const editorHiddenAttr = (el: HTMLElement) => editorZone(el)?.getAttribute('data-hidden') ?? null
const terminalHeader = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-header"]')
const foldBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-fold-body"]')
const diffFoldHeader = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-collapse"]')
const diffMaxButton = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-maximize"]')
const termMaxButton = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-maximize"]')
const editorMaxStubButton = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="stub-editor-toggle-max"]')
const bodySplitDiffAttr = (el: HTMLElement) =>
  el.querySelector('[data-diff-maximized]')?.getAttribute('data-diff-maximized') ?? null
const bodySplitEditorAttr = (el: HTMLElement) =>
  el.querySelector('[data-editor-maximized]')?.getAttribute('data-editor-maximized') ?? null
const bodySplitTerminalAttr = (el: HTMLElement) =>
  el.querySelector('[data-terminal-maximized]')?.getAttribute('data-terminal-maximized') ?? null

/** 点击 diff 最大化/还原按钮（结构性触发：原生 click）。 */
async function clickDiffMaximize(el: HTMLElement): Promise<void> {
  await act(async () => {
    diffMaxButton(el)!.click()
  })
  await flushAsync(4)
}

// ---------------------------------------------------------------------------

describe('M4A-I0：器械自检（观测动作发生性——锚点命中 0 时不得报产品红绿）', () => {
  it('无数据：面板容器/编辑器/终端 stub 命中 > 0，且 diff 最大化按钮缺席（无区即无钮——反向锚）', async () => {
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel"]'), '面板容器在场').not.toBeNull()
    expect(editorStub(el), '编辑器 stub 在场').not.toBeNull()
    expect(terminalStub(el), '终端 stub 在场').not.toBeNull()
    expect(diffMaxButton(el), '无 diff 数据 → 无 diff 区（含最大化按钮）').toBeNull()
    await unmount()
  })

  it('有数据：diff stub 与最大化按钮锚点命中 > 0', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffStub(el), 'diff stub 在场').not.toBeNull()
    expect(diffMaxButton(el), 'diff 最大化按钮在场').not.toBeNull()
    await unmount()
  })
})

describe('M4A-R1：最大化按钮与属性在场（改前红：无按钮/无属性）', () => {
  it('有数据 → 按钮可见面在场、data-maximized=false；BodySplit data-diff-maximized=false；初始全布局', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    const btn = diffMaxButton(el)
    expect(btn, '改前红：M4-A 未实施 → diff 区无最大化按钮').not.toBeNull()
    expect(btn!.getAttribute('data-maximized'), '默认还原态').toBe('false')
    expect(bodySplitDiffAttr(el), '改前红：BodySplit 无 data-diff-maximized 属性').toBe('false')
    // 初始布局面：编辑器不隐藏 / 终端头行不隐藏 / 折叠体不折叠 / 树在场
    expect(editorHiddenAttr(el), '初始：编辑器区不隐藏').toBe('false')
    expect(terminalHeader(el), '初始：终端头行在场（改前红：无 data-testid 锚）').not.toBeNull()
    expect(terminalHeader(el)!.getAttribute('data-hidden'), '初始：终端头行不隐藏').toBe('false')
    expect(foldBody(el)!.getAttribute('data-folded'), '初始：终端折叠体不折叠').toBe('false')
    expect(treeStub(el), '初始：树在场').not.toBeNull()
    await unmount()
  })
})

describe('M4A-R2：点击最大化 → diff 独占面板内容区', () => {
  it('编辑器保挂载但隐藏 / 树卸载 / 终端保挂载但隐藏 / diff 区在场', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), 'data-diff-maximized=true').toBe('true')
    expect(diffMaxButton(el)!.getAttribute('data-maximized'), '按钮态迁移').toBe('true')
    // 决策 1：编辑器 CSS 藏保挂载（monaco 实例 + dirty 缓冲不可丢——E12 理由）
    expect(editorStub(el), '编辑器 stub 仍在 DOM（保挂载）').not.toBeNull()
    expect(editorHiddenAttr(el), '编辑器区 data-hidden=true（CSS 藏）').toBe('true')
    // 决策 2：终端隐藏但保挂载（滚动/buffer 连续性）
    expect(terminalStub(el), '终端 stub 仍在 DOM（保挂载——与 E12 卸载/重放处置不同）').not.toBeNull()
    expect(terminalHeader(el)!.getAttribute('data-hidden'), '终端头行隐藏').toBe('true')
    expect(foldBody(el)!.getAttribute('data-folded'), '终端折叠体 data-folded=true（隐藏）').toBe('true')
    // 决策 3：树区 CSS 藏保挂载（2026-12-07 起不再卸树——保留展开/滚动位置）
    expect(treeHiddenAttr(el), '树区藏保挂载（data-hidden=true）').toBe('true')
    // diff 区在场（独占）
    expect(diffStub(el), 'diff 区在场（独占）').not.toBeNull()
    await unmount()
  })
})

describe('M4A-R3：再点还原 → 全布局回场（幂等往返）', () => {
  it('最大化 → 还原 → 属性回场、树/终端头行恢复、折叠体恢复', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '前置：最大化已生效').toBe('true')
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '还原').toBe('false')
    expect(diffMaxButton(el)!.getAttribute('data-maximized'), '按钮态回场').toBe('false')
    expect(editorHiddenAttr(el), '编辑器区回场（不隐藏）').toBe('false')
    expect(treeStub(el), '树回场').not.toBeNull()
    expect(terminalHeader(el)!.getAttribute('data-hidden'), '终端头行回场').toBe('false')
    expect(foldBody(el)!.getAttribute('data-folded'), '终端折叠体回场（未折叠）').toBe('false')
    expect(diffStub(el), 'diff 区回场').not.toBeNull()
    await unmount()
  })
})

describe('M4A-R4：三区互斥（diff/editor/terminal）', () => {
  it('互斥 a：diff 最大化中 → 激活终端最大化（隐藏按钮仍可点）→ diff 清零、终端独占', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '前置：diff 最大化').toBe('true')
    await act(async () => {
      termMaxButton(el)!.click()
    })
    await flushAsync(4)
    expect(bodySplitTerminalAttr(el), '终端最大化生效').toBe('true')
    expect(bodySplitDiffAttr(el), '互斥：diff 最大化被清零（防御性一致）').toBe('false')
    expect(bodySplitEditorAttr(el), '编辑器最大化保持 false').toBe('false')
    expect(editorHiddenAttr(el), '终端语义：编辑器藏保挂载').toBe('true')
    expect(terminalHeader(el)!.getAttribute('data-hidden'), '终端头行回场（非 diff 隐藏）').toBe('false')
    expect(diffStub(el), '终端最大化 → diff 区卸载（R1-A 既有语义）').toBeNull()
    await unmount()
  })

  it('互斥 b：diff 最大化中 → 激活编辑器最大化（隐藏 stub 按钮仍可点）→ diff 清零、编辑器独占', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '前置：diff 最大化').toBe('true')
    await act(async () => {
      editorMaxStubButton(el)!.click()
    })
    await flushAsync(4)
    expect(bodySplitEditorAttr(el), '编辑器最大化生效').toBe('true')
    expect(bodySplitDiffAttr(el), '互斥：diff 最大化被清零').toBe('false')
    expect(bodySplitTerminalAttr(el), '终端最大化保持 false').toBe('false')
    expect(terminalStub(el), 'E12 既有语义：编辑器最大化时终端卸载').toBeNull()
    expect(diffStub(el), 'E12 既有语义：编辑器最大化时 diff 卸载').toBeNull()
    await unmount()
  })

  it('互斥 c：终端最大化 → 还原 → diff 最大化 → 三轴只剩 diff（编辑器/终端清零）', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(termMaxButton(el), '器械自检：终端最大化按钮在场').not.toBeNull()
    await act(async () => {
      termMaxButton(el)!.click()
    })
    await flushAsync(4)
    expect(bodySplitTerminalAttr(el), '前置：终端最大化').toBe('true')
    await act(async () => {
      termMaxButton(el)!.click()
    })
    await flushAsync(4)
    expect(bodySplitTerminalAttr(el), '前置：终端还原').toBe('false')
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), 'diff 最大化生效').toBe('true')
    expect(bodySplitEditorAttr(el), '互斥：编辑器最大化清零').toBe('false')
    expect(bodySplitTerminalAttr(el), '互斥：终端最大化清零').toBe('false')
    expect(editorHiddenAttr(el), 'diff 语义：编辑器藏保挂载').toBe('true')
    await unmount()
  })
})

describe('M4A-R5：折叠联动（maximized 优先于折叠记忆）', () => {
  it('折叠态点最大化 → diff 体强制显示（折叠记忆位保持）；还原后折叠记忆恢复', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffFoldHeader(el), '改前红：无折叠头（前置缺位）').not.toBeNull()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await act(async () => {
      diffFoldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(diffFoldHeader(el)!.getAttribute('data-collapsed'), '前置：已折叠').toBe('true')
    expect(diffStub(el), '前置：折叠 → diff 体不渲染（E2 卸载式）').toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '最大化生效').toBe('true')
    expect(diffFoldHeader(el)!.getAttribute('data-collapsed'), '折叠记忆位保持（store 态不变）').toBe('true')
    expect(diffStub(el), 'maximized 优先 → diff 体强制显示').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '还原').toBe('false')
    expect(diffFoldHeader(el)!.getAttribute('data-collapsed'), '还原后折叠记忆仍保持').toBe('true')
    expect(diffStub(el), '还原后折叠记忆生效（回折叠）').toBeNull()
    await unmount()
  })
})

describe('M4A-R6：纯本地视图态（不入 store——E12 先例）', () => {
  it('最大化 → unmount → remount（无 reset）→ 回默认态；store 无 diffMaximized 字段', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '前置：最大化生效').toBe('true')
    expect(
      Object.prototype.hasOwnProperty.call(idePanelStore.getState(), 'diffMaximized'),
      '纯本地视图态——不入 store（E12 先例）'
    ).toBe(false)
    await unmount()
    const el2 = await mountPanel() // 无 resetForTest——store 单例存活即「重开面板」语义
    expect(bodySplitDiffAttr(el2), 'remount 后本地态复位（非 store 承载）').toBe('false')
    expect(diffMaxButton(el2), '重开后按钮回默认还原态').not.toBeNull()
    expect(diffMaxButton(el2)!.getAttribute('data-maximized')).toBe('false')
    await unmount()
  })
})

describe('M4A-R7：防御性分支——最大化态下数据面瞬时消失仍保持还原入口', () => {
  it('最大化 → publishEc7Context(null) → diff 区保持在场（stub/按钮可达）、编辑器持续隐藏', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffMaxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await clickDiffMaximize(el)
    expect(bodySplitDiffAttr(el), '前置：最大化生效').toBe('true')
    await act(async () => {
      idePanelContextBus.publishEc7Context(null)
    })
    await flushAsync(4)
    expect(diffStub(el), '数据面消失 → diff 区仍保持在场（防御：还原入口可达）').not.toBeNull()
    expect(diffMaxButton(el), '还原按钮可达（不落三区全隐藏死角）').not.toBeNull()
    expect(bodySplitDiffAttr(el), '最大化态保持').toBe('true')
    expect(editorHiddenAttr(el), '编辑器持续藏保挂载').toBe('true')
    await unmount()
  })
})
