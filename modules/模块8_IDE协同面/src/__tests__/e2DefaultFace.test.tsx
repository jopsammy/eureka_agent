/**
 * F21-E2 + M3-B —— monaco 默认面收敛（B3 按需浮现主 + B2 可折叠辅）对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261005_模块8_E2默认面收敛.md（模块8-20261005-02）+
 * .trae/documents/20261008_模块8_时间线下线与diff认知重造.md（模块8-20261008-05，M3-B）。
 *
 * M3-B 更新（人类阉掉时间线）：时间线区整体下线——
 * - 原「无 traces/health 不渲染」「有数据渲染」「折叠交互」时间线用例收敛为
 *   「任何数据面下均无时间线锚点」（改前红：有数据即渲染）；
 * - `IdeTraceTimeline` 组件已删除（本文件不再 mock 该模块——mock 不存在模块会炸）；
 * - FollowSelect 随「跟随=时间线过滤」一起下线 → `ide-panel-follow-select` 缺席（改前红）。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/f21/r10/m3_b_panel/red/red_e2_timeline.txt）——改前 IdePanel 渲染
 * 时间线折叠头 + FollowSelect ⇒ 缺席断言失败；实施后转 GREEN（green_e2_timeline.txt）。
 *
 * 注入设计（手法库 #5 契约驱动 stub + #7 变因对照；调研 C1 craft 复刻）：
 * - vi.mock 全部子组件为 data-testid 锚点 stub（不镜像实现——IdePanel 依赖
 *   Monaco/xterm 在 jsdom 不可挂载为既有工程事实，e12Zoom:18-21 头注）；
 *   mock 导出面完整（IDE_REVEAL_LINE_CLASS 等——AGENTS.md §4.8，缺项即器械假红）；
 * - 真实 deps/idePanelContextBus/idePanelStore/hostApi；api mock 走 window.api
 *   （hostApi.ts:44-49 消费面，e48 installApiMock 同款契约形）；
 * - 数据注入确定性：diff = publishEc7Context（真实总线 API）；时间线数据面 =
 *   addWatcherHealth（直通 setState 无批窗——idePanelStore.ts:259 刻意分叉）；
 *   traces 支 = addTraceEvent + fake timers 推进批窗（窗口常量 = store 既有
 *   BATCH_WINDOW_MS 200ms + 10ms 余量——标定依据即该常量，非拍脑袋）；
 * - 基线（对照格）：有数据 → diff 区渲染（改前即绿）——证明无数据格之红来自
 *   「B3 判据缺位」而非测试基建缺陷；maximized 生效以终端 stub 消失/回场自检
 *   （防「toggle 未生效 + 空区断言恒真」的器械假绿）。
 *
 * 窗口标定：flushAsync(12) = mount→render→effects（ctx/store 订阅）→微任务链
 * 实测 ≈6 轮 × 2 安全系数（e48/E25 同源标定法）。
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
import { BATCH_WINDOW_MS } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 子组件 stub（data-testid 锚点；导出面完整） ----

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
// M3-B：IdeTraceTimeline 组件已删除（时间线下线）——不再 mock 该模块。
// monaco 主题跟随 effect 的加载面（mock 即 resolve——不触真实 chunk）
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
  questionId: 'q-e2',
  summary: 'e2 probe',
  workspaceRoots: [],
  affectedFiles: [{ path: 'D:/ws21/a.ts', baseline: 'old', current: 'new' }],
  terminalFrames: []
}

const HEALTH_FRAME = { state: 'BACKOFF' as const, kind: 'state-change' as const, atMs: 1 }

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
    root!.render(<IdePanel agentId="a-e2" sessionId="s-e2" />)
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

const diffStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-diff"]')
// M3-B：时间线锚点断言面（改后任何数据面下都应缺席）
const timelineAnchor = (el: HTMLElement) =>
  el.querySelector('[data-testid="ide-panel-timeline"], [data-testid="ide-panel-timeline-collapse"], [data-testid="ide-panel-timeline-item"]')
const followSelectAnchor = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-follow-select"]')
const terminalStub = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-stub-terminal"]')
const diffHeader = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-collapse"]')

/** 最大化切换（结构性触发：stub editor 内按钮原生 click）。 */
async function toggleMaximize(el: HTMLElement): Promise<void> {
  await act(async () => {
    el.querySelector<HTMLButtonElement>('[data-testid="stub-editor-toggle-max"]')!.click()
  })
  await flushAsync(4)
}

// ---------------------------------------------------------------------------

describe('E2-I7：器械自检（观测动作发生性——锚点命中 0 时不得报产品红绿）', () => {
  it('面板容器 + stub-editor + stub-statusbar + stub-terminal 锚点命中 > 0', async () => {
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel"]'), '面板容器在场').not.toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-stub-editor"]'), '编辑器 stub 在场').not.toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-stub-statusbar"]'), '状态条 stub 在场').not.toBeNull()
    expect(terminalStub(el), '终端 stub 在场（非最大化恒渲染——E3 域不治理）').not.toBeNull()
    await unmount()
  })
})

describe('E2-R1：B3 diff 区按需浮现（改前红：无数据仍无条件渲染）', () => {
  it('无 diff 数据（ctx=null）+ 非最大化 → diff 区不渲染', async () => {
    const el = await mountPanel()
    expect(diffStub(el), '改前红：IdePanel:430-443 无数据面判据 → 空 diff 占位').toBeNull()
    await unmount()
  })

  it('ctx 在场但 affectedFiles=[] → 同样不渲染（ctx.terminalFrames 空帧不旁通）', async () => {
    idePanelContextBus.publishEc7Context({ ...CTX_WITH_DIFF, affectedFiles: [] })
    const el = await mountPanel()
    expect(diffStub(el), 'affectedFiles 空数组 → 判据 (length ?? 0) > 0 = false').toBeNull()
    await unmount()
  })
})

describe('E2-R2（M3-B 更新）：时间线区已下线——任何数据面下均无时间线锚点/FollowSelect', () => {
  it('无数据：时间线锚点缺席（改后恒真；改前无数据本就不渲染——非判别格）', async () => {
    const el = await mountPanel()
    expect(timelineAnchor(el), '时间线锚点缺席').toBeNull()
    await unmount()
  })

  it('注入 watcherHealth 降级帧 → 面板内仍无时间线锚点（改前红：health 支驱动渲染）', async () => {
    const el = await mountPanel()
    await act(async () => {
      idePanelStore.addWatcherHealth(HEALTH_FRAME)
    })
    await flushAsync()
    expect(timelineAnchor(el), '改前红：watcherHealth 数据面驱动时间线渲染').toBeNull()
    await unmount()
  })

  it('注入 traces（批窗 flush）→ 面板内仍无时间线锚点（改前红：traces 支驱动渲染）', async () => {
    vi.useFakeTimers()
    const el = await mountPanel()
    act(() => {
      idePanelStore.addTraceEvent({
        kind: 'bash',
        agent: 'main',
        session_id: 'ses-e2',
        summary: 'probe',
        exit_code: 0,
        ts: '2026-10-05T00:00:00Z',
        event_id: 'evt-e2-1'
      })
    })
    // 窗口标定：BATCH_WINDOW_MS（store 既有常量 200ms）+ 10ms 余量
    await act(async () => {
      vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
    })
    await flushAsync()
    expect(timelineAnchor(el), '改前红：traces 经批窗 flush 后驱动时间线渲染').toBeNull()
    await unmount()
  })

  it('FollowSelect 随「跟随=时间线过滤」下线 → 锚点缺席（改前红：ToolbarRow 恒渲染）', async () => {
    const el = await mountPanel()
    expect(followSelectAnchor(el), '改前红：FollowSelect 恒在场').toBeNull()
    await unmount()
  })
})

describe('E2-R3：有数据浮现（改前即绿——对照基线；折叠头为改前红）', () => {
  it('publishEc7Context 带 affectedFiles → diff stub 渲染（改前即绿）', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffStub(el), '有数据 → 面板本体渲染（B3 只治理无数据占位）').not.toBeNull()
    await unmount()
  })

  it('有 diff 数据 → 折叠头在场且默认展开（data-collapsed=false）（改前红：无折叠头）', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    const header = diffHeader(el)
    expect(header, '改前红：B2 未实施 → 无折叠头').not.toBeNull()
    expect(header!.getAttribute('data-collapsed'), '默认展开（CP2 定稿）').toBe('false')
    await unmount()
  })
})

describe('E2-R4：B2 折叠交互与持久（改前红：无折叠头/无字段）', () => {
  it('点击 diff 折叠头 → data-collapsed=true + stub 消失 + 折叠头仍在场；再点回展开', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    expect(diffStub(el), '前置：展开态 stub 在场（器械自检）').not.toBeNull()
    await act(async () => {
      diffHeader(el)!.click()
    })
    await flushAsync(4)
    expect(diffHeader(el), '折叠头常驻（可再展开）').not.toBeNull()
    expect(diffHeader(el)!.getAttribute('data-collapsed')).toBe('true')
    expect(diffStub(el), '折叠 → 面板本体不渲染').toBeNull()
    await act(async () => {
      diffHeader(el)!.click()
    })
    await flushAsync(4)
    expect(diffHeader(el)!.getAttribute('data-collapsed'), '再点回展开').toBe('false')
    expect(diffStub(el), '展开 → stub 恢复').not.toBeNull()
    await unmount()
  })

  it('折叠 → unmount → remount → 仍折叠（store 单例承载——重开面板保持）', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    await act(async () => {
      diffHeader(el)!.click()
    })
    await flushAsync(4)
    expect(diffHeader(el)!.getAttribute('data-collapsed')).toBe('true')
    await unmount()

    const el2 = await mountPanel() // 无 resetForTest——store 单例存活即「重开面板」语义
    expect(diffHeader(el2)!.getAttribute('data-collapsed'), '重开后保持折叠').toBe('true')
    expect(diffStub(el2), '重开后 stub 仍不渲染（折叠记忆）').toBeNull()
    await unmount()
  })

  it('store 字段：diffCollapsed/timelineCollapsed 默认 false + setter 翻转（改前红：undefined）', async () => {
    const s0 = idePanelStore.getState()
    expect((s0 as unknown as { diffCollapsed?: boolean }).diffCollapsed, '改前红：字段不存在').toBe(false)
    expect((s0 as unknown as { timelineCollapsed?: boolean }).timelineCollapsed, '改前红：字段不存在').toBe(false)
    const store = idePanelStore as unknown as {
      setDiffCollapsed?(v: boolean): void
      setTimelineCollapsed?(v: boolean): void
    }
    expect(store.setDiffCollapsed, '改前红：setter 不存在').toBeTypeOf('function')
    expect(store.setTimelineCollapsed, '改前红：setter 不存在').toBeTypeOf('function')
    store.setDiffCollapsed!(true)
    store.setTimelineCollapsed!(true)
    expect((idePanelStore.getState() as unknown as { diffCollapsed?: boolean }).diffCollapsed).toBe(true)
    expect((idePanelStore.getState() as unknown as { timelineCollapsed?: boolean }).timelineCollapsed).toBe(true)
    store.setDiffCollapsed!(false)
    store.setTimelineCollapsed!(false)
    expect((idePanelStore.getState() as unknown as { diffCollapsed?: boolean }).diffCollapsed).toBe(false)
    expect((idePanelStore.getState() as unknown as { timelineCollapsed?: boolean }).timelineCollapsed).toBe(false)
  })
})

describe('E2-R5：与 editorMaximized 幂等（判据只加 !maximized 内部——天然正交）', () => {
  it('maximized=true → 终端/diff 不在场 + 时间线锚点仍缺席（改前即绿——外层既有条件 + M3-B 恒缺席）', async () => {
    const el = await mountPanel()
    await toggleMaximize(el)
    expect(terminalStub(el), '器械自检：终端 stub 消失 = maximized 已生效').toBeNull()
    expect(diffStub(el)).toBeNull()
    expect(timelineAnchor(el)).toBeNull()
    await unmount()
  })

  it('maximize → 还原（无数据）→ 仍不渲染（改前红：改前还原后空区回场）', async () => {
    const el = await mountPanel()
    await toggleMaximize(el)
    expect(terminalStub(el), '器械自检：最大化生效').toBeNull()
    await toggleMaximize(el)
    expect(terminalStub(el), '器械自检：还原生效（终端回场）').not.toBeNull()
    expect(diffStub(el), '改前红：还原后空 diff 回场 → 收敛后应仍不渲染').toBeNull()
    await unmount()
  })

  it('有数据 + 折叠 + maximize 往返 → 还原后折叠记忆保持（stub 仍不渲染）', async () => {
    idePanelContextBus.publishEc7Context(CTX_WITH_DIFF)
    const el = await mountPanel()
    await act(async () => {
      diffHeader(el)!.click()
    })
    await flushAsync(4)
    expect(diffHeader(el)!.getAttribute('data-collapsed'), '前置：已折叠').toBe('true')

    await toggleMaximize(el)
    expect(terminalStub(el), '器械自检：最大化生效').toBeNull()
    expect(diffHeader(el), '最大化时折叠头随区隐藏').toBeNull()
    await toggleMaximize(el)
    expect(terminalStub(el), '器械自检：还原生效').not.toBeNull()
    expect(diffHeader(el)!.getAttribute('data-collapsed'), '还原后折叠记忆保持（store 承载）').toBe('true')
    expect(diffStub(el), '折叠中 → stub 仍不渲染').toBeNull()
    await unmount()
  })
})
