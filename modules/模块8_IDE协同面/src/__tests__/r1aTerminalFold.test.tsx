/**
 * F21 R1-A —— 终端区折叠 + 最大化 组件 DOM 层对抗测试（通道 A · DOM 层）。
 *
 * 变更文档：.trae/documents/20261006_模块8_终端区折叠与最大化.md（模块8-20261006-03）。
 * 人类批复（2026-10-05 F21 批）：「可折叠可最大化肯定是没问题的」；终端优先模式否决不做。
 *
 * ✅ 基建阻断已解除（2026-10-06 收口整备批，见 20261006_模块8_组件测试基建修复.md）：
 * 根因 = 启动 cwd 盘符大小写（小写 d:\ 入口下 react 双实例 → dispatcher 分叉 →
 * null.useState 全炸）；修复 = run_tests.py realpath 护栏统一入口。本文件断言已实测
 * 转绿（22 文件 / 182 测试全套件全绿）。以下原始登记保留为历史引文：
 * ⚠️ 基建阻断状态（2026-10-06 登记，当时不可判定——非产品红）：
 * 模块8 vitest 对 src/*.tsx 组件渲染当前全炸（`Cannot read properties of null
 * (reading 'useState')`——runner 解析层劣化，最小复现零依赖即炸；E2/R5/R6 既有
 * 套件同炸；R6 批 15:19 同套件绿实证劣化窗口 15:20-16:24）。详见
 * test_reports/f21/r1a/infrastructure_defect.md（Guardrail ⑤ 基建/产品归因分离）。
 * 本文件断言在本基建下**必红且红自基建**（面板容器 null 级联）——保留入库为永久
 * 回归资产：基建修复后自动恢复判力（产品实施已落地，修复后应直接转绿或暴露真实
 * 产品红）。纯逻辑层断言（store 字段/折叠判定矩阵——本批已跑红绿）在
 * r1aTerminalFold.logic.test.ts。
 *
 * 红先证（popper-sword-coding 手法库 #5 契约驱动 stub + #7 变因对照）：
 * 设计断言面向「R1-A 机制缺位」形态（改前无折叠头/无最大化按钮/BodySplit 无
 * data-terminal-maximized）；测试 import 面只用既有导出（新 API 经 unknown cast
 * 可选访问）⇒ collect 不炸，机制缺位红可归因（基建修复后有效）。
 *
 * 两条设计决策的断言锚（变更档 §二）：
 * - 决策 1（折叠保订阅只藏 UI，非 E2 卸载式）：折叠态断言终端 stub **仍在 DOM**
 *   （data-folded 属性迁移为 DOM 快照锚——jsdom 无布局，display 机判不可靠，
 *   e12Zoom data-maximized 同款探头）；且折叠态下 addTerminalFrame 经批窗 flush
 *   → store.terminalFrames 持续增长（订阅-数据流不断——保订阅证据）。
 * - 决策 2（与 editorMaximized 互斥，两布尔 + 切换清零）：terminalMaximized 时
 *   编辑器 stub 仍在 DOM（保挂载防 monaco dirty 缓冲丢失）但编辑区 data-hidden；
 *   树/diff/时间线卸载；editorMaximized 生效时终端折叠头不可达（E12 既有语义，
 *   e2-R5 已钉）——互斥的 UI 可达性由「对方隐藏」天然保证。
 *
 * 注入设计与窗口标定：同 e2DefaultFace.test.tsx 头注（flushAsync(12) = mount→
 * render→effects 微任务链实测 ≈6 轮 × 2；批窗 = store 既有 BATCH_WINDOW_MS 200ms
 * + 10ms 余量——标定依据即该常量）。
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

const termFrame = (event_id: string): IdePanelTerminalStreamEvent => ({
  session_id: 'ses-r1a',
  agent: 'main',
  command: `echo ${event_id}`,
  stream: 'stdout',
  ts: '2026-10-06T00:00:00Z',
  event_id
})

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
    root!.render(<IdePanel agentId="a-r1a" sessionId="s-r1a" />)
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

const terminalStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-terminal"]')
const editorStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-editor"]')
const treeStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-tree"]')
/** 2026-12-07：树区改为 CSS 藏保挂载（不再卸树）——用 data-hidden 断言独占态。 */
const treeHiddenAttr = (el: HTMLElement) =>
  el.querySelector('[data-workspace-zone="tree"]')?.getAttribute('data-hidden') ?? null
const diffStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-diff"]')
const foldHeader = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-collapse"]')
const foldBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-terminal-fold-body"]')
const maxButton = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-maximize"]')
const terminalMaxAttr = (el: HTMLElement) => el.querySelector('[data-terminal-maximized]')?.getAttribute('data-terminal-maximized')
const editorMaxAttr = (el: HTMLElement) => el.querySelector('[data-editor-maximized]')?.getAttribute('data-editor-maximized')

/** 注入一帧终端数据并推进批窗（BATCH_WINDOW_MS + 10ms 余量——store 既有常量标定）。 */
async function pushTerminalFrame(event_id: string): Promise<void> {
  vi.useFakeTimers()
  act(() => {
    idePanelStore.addTerminalFrame(termFrame(event_id))
  })
  await act(async () => {
    vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
  })
  vi.useRealTimers()
  await flushAsync(4)
}

// ---------------------------------------------------------------------------

describe('R1A-I0：器械自检（观测动作发生性——锚点命中 0 时不得报产品红绿）', () => {
  it('面板容器 + 编辑器/终端/树 stub 锚点命中 > 0', async () => {
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel"]'), '面板容器在场').not.toBeNull()
    expect(editorStub(el), '编辑器 stub 在场').not.toBeNull()
    expect(terminalStub(el), '终端 stub 在场').not.toBeNull()
    expect(treeStub(el), '树 stub 在场').not.toBeNull()
    await unmount()
  })
})

describe('R1A-R1：折叠头机制在场（改前红：终端区仅裸 ZoneLabel）', () => {
  it('折叠头在场且默认展开（data-collapsed=false）（改前红：无折叠头）', async () => {
    const el = await mountPanel()
    const header = foldHeader(el)
    expect(header, '改前红：R1-A 未实施 → 终端区无折叠头').not.toBeNull()
    expect(header!.getAttribute('data-collapsed'), '默认展开').toBe('false')
    await unmount()
  })

  it('有帧数据 → 折叠头携带计数（data-count>0 + 计数锚点在场）（改前红：无计数）', async () => {
    const el = await mountPanel()
    await pushTerminalFrame('evt-r1a-1')
    const header = foldHeader(el)
    expect(header, '器械自检：折叠头在场').not.toBeNull()
    expect(Number(header!.getAttribute('data-count')), '改前红：无 data-count 属性').toBeGreaterThan(0)
    expect(el.querySelector('[data-testid="ide-panel-terminal-count"]'), '改前红：计数锚点不在场').not.toBeNull()
    await unmount()
  })

  it('store 字段：terminalCollapsed 默认 false + setter 翻转（改前红：undefined）', () => {
    const s0 = idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }
    expect(s0.terminalCollapsed, '改前红：字段不存在（undefined ≠ false）').toBe(false)
    const store = idePanelStore as unknown as { setTerminalCollapsed?(v: boolean): void }
    expect(store.setTerminalCollapsed, '改前红：setter 不存在').toBeTypeOf('function')
    store.setTerminalCollapsed!(true)
    expect((idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }).terminalCollapsed).toBe(true)
    store.setTerminalCollapsed!(false)
    expect((idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }).terminalCollapsed).toBe(false)
  })
})

describe('R1A-R2：折叠交互 = 保订阅只藏 UI（决策 1；改前红：无折叠机制）', () => {
  it('点击折叠 → data-collapsed=true + 折叠体 data-folded=true + 终端 stub 仍在 DOM（非卸载式）', async () => {
    const el = await mountPanel()
    expect(terminalStub(el), '前置：展开态终端 stub 在场（器械自检）').not.toBeNull()
    expect(foldHeader(el), '改前红：无折叠头（机制缺位）').not.toBeNull()
    expect(foldBody(el), '改前红：无折叠体容器').not.toBeNull()
    expect(foldBody(el)!.getAttribute('data-folded'), '前置：默认 data-folded=false').toBe('false')
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldHeader(el), '折叠头常驻（可再展开）').not.toBeNull()
    expect(foldHeader(el)!.getAttribute('data-collapsed')).toBe('true')
    expect(foldBody(el)!.getAttribute('data-folded'), '折叠体 data-folded=true（CSS 藏）').toBe('true')
    expect(terminalStub(el), '决策 1 锚：终端 stub 仍在 DOM（保挂载——与 E2 卸载式的关键差异）').not.toBeNull()
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldHeader(el)!.getAttribute('data-collapsed'), '再点回展开').toBe('false')
    expect(foldBody(el)!.getAttribute('data-folded')).toBe('false')
    await unmount()
  })

  it('折叠态保订阅：折叠中 addTerminalFrame → 批窗 flush → store.terminalFrames 持续增长', async () => {
    const el = await mountPanel()
    await pushTerminalFrame('evt-r1a-a')
    expect(idePanelStore.getState().terminalFrames.length, '前置：1 帧在场').toBe(1)
    expect(foldHeader(el), '改前红：无折叠头（机制缺位）').not.toBeNull()
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldHeader(el)!.getAttribute('data-collapsed'), '前置：已折叠').toBe('true')
    await pushTerminalFrame('evt-r1a-b')
    expect(idePanelStore.getState().terminalFrames.length, '折叠态帧仍入 store（订阅-数据流不断）').toBe(2)
    expect(foldHeader(el)!.getAttribute('data-count'), '折叠头计数跟随增长').toBe('2')
    await unmount()
  })

  it('折叠持久：折叠 → unmount → remount（无 reset）→ 仍折叠（store 单例承载）', async () => {
    const el = await mountPanel()
    expect(foldHeader(el), '改前红：无折叠头（机制缺位）').not.toBeNull()
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldHeader(el)!.getAttribute('data-collapsed')).toBe('true')
    await unmount()
    const el2 = await mountPanel() // 无 resetForTest——store 单例存活即「重开面板」语义
    expect(foldHeader(el2)!.getAttribute('data-collapsed'), '重开后保持折叠').toBe('true')
    expect(foldBody(el2)!.getAttribute('data-folded')).toBe('true')
    expect(terminalStub(el2), '重开后 stub 仍在 DOM（保挂载持续）').not.toBeNull()
    await unmount()
  })
})

describe('R1A-R3：终端最大化机制（决策 2；改前红：无对称件）', () => {
  it('最大化按钮在场且默认 data-maximized=false；BodySplit 携带 data-terminal-maximized（改前红）', async () => {
    const el = await mountPanel()
    const btn = maxButton(el)
    expect(btn, '改前红：终端区无最大化按钮').not.toBeNull()
    expect(btn!.getAttribute('data-maximized'), '默认还原态').toBe('false')
    expect(terminalMaxAttr(el), '改前红：BodySplit 无 data-terminal-maximized 属性').toBe('false')
    await unmount()
  })

  it('点击最大化 → 终端独占：编辑器保挂载但隐藏 / 树·diff·时间线卸载 / 终端在场撑满', async () => {
    const el = await mountPanel()
    expect(maxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el), 'data-terminal-maximized=true').toBe('true')
    expect(maxButton(el)!.getAttribute('data-maximized'), '按钮态迁移').toBe('true')
    expect(editorStub(el), '决策 2 锚：编辑器 stub 仍在 DOM（保挂载防 monaco dirty 缓冲丢失）').not.toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-editor-zone"]')!.getAttribute('data-hidden'), '编辑区 data-hidden=true（CSS 藏）').toBe('true')
    expect(treeHiddenAttr(el), '树区藏保挂载（data-hidden=true；2026-12-07 不再卸树）').toBe('true')
    expect(diffStub(el), 'diff 区卸载').toBeNull()
    expect(terminalStub(el), '终端在场（独占）').not.toBeNull()
    expect(foldBody(el)!.getAttribute('data-folded'), '最大化优先于折叠（未折叠时仍 false）').toBe('false')
    await unmount()
  })

  it('再点还原 → 全布局回场（幂等往返）', async () => {
    const el = await mountPanel()
    expect(maxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el)).toBe('true')
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el), '还原').toBe('false')
    expect(el.querySelector('[data-testid="ide-panel-editor-zone"]')!.getAttribute('data-hidden'), '编辑区回场').toBe('false')
    expect(treeStub(el), '树回场').not.toBeNull()
    expect(terminalStub(el), '终端回场（非独占态仍显示）').not.toBeNull()
    await unmount()
  })

  it('折叠态点最大化 → 终端强制显示（maximized 优先）；还原后折叠记忆保持', async () => {
    const el = await mountPanel()
    expect(foldHeader(el), '改前红：无折叠头（机制缺位）').not.toBeNull()
    expect(maxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await act(async () => {
      foldHeader(el)!.click()
    })
    await flushAsync(4)
    expect(foldBody(el)!.getAttribute('data-folded'), '前置：已折叠').toBe('true')
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(foldBody(el)!.getAttribute('data-folded'), 'maximized 优先 → 折叠体强制显示').toBe('false')
    expect(foldHeader(el)!.getAttribute('data-collapsed'), '折叠记忆位保持（store 态不变）').toBe('true')
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(foldBody(el)!.getAttribute('data-folded'), '还原后折叠记忆生效（回折叠）').toBe('true')
    await unmount()
  })
})

describe('R1A-R4：与 editorMaximized 互斥（决策 2）', () => {
  it('终端最大化 → 还原 → 编辑器最大化 → data-editor-maximized=true + data-terminal-maximized=false + 终端卸载（E12 语义不变）', async () => {
    const el = await mountPanel()
    expect(maxButton(el), '改前红：无最大化按钮（机制缺位）').not.toBeNull()
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el)).toBe('true')
    expect(editorStub(el), '器械自检：终端最大化时编辑器隐藏但仍挂载').not.toBeNull()
    await act(async () => {
      maxButton(el)!.click()
    })
    await flushAsync(4)
    expect(terminalMaxAttr(el), '还原').toBe('false')
    // 编辑器最大化（stub 内按钮——E12 通道）
    await act(async () => {
      el.querySelector<HTMLButtonElement>('[data-testid="stub-editor-toggle-max"]')!.click()
    })
    await flushAsync(4)
    expect(editorMaxAttr(el), 'E12 语义：编辑器最大化生效').toBe('true')
    expect(terminalMaxAttr(el), '互斥：终端最大化被清零').toBe('false')
    expect(terminalStub(el), 'E12 既有行为：编辑器最大化时终端卸载').toBeNull()
    expect(foldHeader(el), 'E12 既有行为：终端折叠头随之卸载').toBeNull()
    await unmount()
  })
})
