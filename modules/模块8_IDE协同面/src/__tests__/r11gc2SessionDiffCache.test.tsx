/**
 * F21 R11 G-C2 —— #7 会话改动 loading + 双层缓存 + #8 轮次分组 UI（组件级，通道 A）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md（模块8-20261010-02）。
 * 调研依据：../r11_perf_report.md 案2（IdePanel.tsx:179 本地 diffResult × IdePanelDock.tsx:48
 * 折叠卸载 ⇒ 回来重等；idePanelIpc.ts:500 无缓存直调）。
 *
 * 红先证判据（改前红 → 修后绿）：
 * - a) 二次打开同会话清单：卸载重挂后清单仍在（store 缓存命中）且 sessionDiff 调用数=1
 *      （改前：diffResult 本地态，重挂即丢 → 清单缺席 = 红）；
 * - b) loading 态在场：点击后（结果未回）清单区立即出现 loading 锚点；在飞期间重复点击
 *      不重发 IPC（改前：无 loading、二次点击=2 笔 = 红）；
 * - c) sessionId 切换：旧会话清单不残留（改前：残留 = 红，调研 §2.2-3 登记）；
 * - d) 陈旧缓存重挂 → 后台 revalidate（30s 门槛；改前无预取 = 调用数不增 = 红）；
 * - e) 轮分组：3 文件 mtime 跨 2 轮 + 1 deleted → 2 轮组头 + 未知尾组头；最新轮默认展开、
 *      旧轮默认折叠可点开（改前：无分组 = 红）；
 * - f) 整轮合并看：组头入口 → 轮模式视图在场（data-file-count=2 + 「第 1/2 文件」指示）
 *      （改前：无入口 = 红）。
 *
 * 注入设计（m4sDiffableList.test.tsx 同源）：子组件 stub（Editor/Tree/Terminal 系）+ 真实
 * IdePanel/store/context + 真实 IdeDiffView/IdeDiffRoundView（monacoLoader 全导出面假身）；
 * api mock 经 window.api（hostApi 消费面），readFile 按路径返回可配 mtimeMs。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus } from '../idePanelContext'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- monaco 假身（全导出面——AGENTS.md §4.8 规1：真实 IdeDiffView 经 IdeDiffRoundView 入图） ----

const fakeMonaco = vi.hoisted(() => {
  const editor = {
    setModel: () => undefined,
    onDidUpdateDiff: (cb: () => void) => {
      ;(globalThis as Record<string, unknown>).__r11gc2DiffCb = cb
      return { dispose: () => undefined }
    },
    getLineChanges: () => null,
    revealFirstDiff: () => undefined,
    goToDiff: () => undefined,
    getModifiedEditor: () => ({ getPosition: () => ({ lineNumber: 1 }) }),
    dispose: () => undefined
  }
  return {
    editor: {
      setTheme: () => undefined,
      createDiffEditor: () => editor,
      createModel: () => ({ dispose: () => undefined })
    }
  }
})

vi.mock('../monacoLoader', () => ({
  loadMonaco: () => Promise.resolve(fakeMonaco),
  getMonacoLoadState: () => ({ status: 'ready', error: null, workerDegraded: false, attempts: 1 }),
  recoverMonacoByReload: () => undefined,
  subscribeMonacoLoadState: () => () => undefined
}))

// ---- 子组件 stub（重子树隔离；导出面完整） ----

vi.mock('../IdeEditorPane', () => ({
  IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
  IdeEditorPane: () => <div data-testid="ide-panel-stub-editor" />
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

// ---- api mock ----

interface ApiMockOpts {
  changed?: Array<{ path: string; kind: 'modified' | 'added' | 'deleted'; diffable?: boolean }>
  baselineId?: string
  /** 路径 → mtimeMs（分组数据源；readFile stat 面）。 */
  mtimeByPath?: Record<string, number>
  /** 路径 → 当前内容（缺省 'CUR\n'）。 */
  contentByPath?: Record<string, string>
}

const calls = {
  sessionDiff: [] as string[],
  readFile: [] as string[]
}

/** 可控延迟：非空时 sessionDiff 挂起至 resolve。 */
let gate: { resolve: () => void } | null = null

function installApiMock(opts: ApiMockOpts = {}): void {
  calls.sessionDiff.length = 0
  calls.readFile.length = 0
  gate = null
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async () => ({ tree: [] }),
      readFile: async (path: string) => {
        calls.readFile.push(path)
        if (path.includes('.snap')) {
          return { content: 'SNAP\n', stat: { mtimeMs: 1, size: 1 }, hash: 'hs' }
        }
        if (opts.mtimeByPath && path in opts.mtimeByPath) {
          return {
            content: opts.contentByPath?.[path] ?? 'CUR\n',
            stat: { mtimeMs: opts.mtimeByPath[path], size: 2 },
            hash: 'hc'
          }
        }
        return { content: opts.contentByPath?.[path] ?? 'CUR\n', stat: { mtimeMs: 2, size: 2 }, hash: 'hc' }
      },
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async (sessionId: string) => {
        calls.sessionDiff.push(sessionId)
        if (gate) await new Promise<void>((r) => gate!.resolve = r)
        return { changed: opts.changed ?? [], baselineId: opts.baselineId ?? 'D:/base/s-r11.snap' }
      },
      reveal: async () => ({ status: 'ok', opened: true }),
      getGateState: async () => ({ locked: false, reason: null }),
      onFsEvent: () => () => undefined,
      onGateChange: () => () => undefined,
      onTraceEvent: () => () => undefined,
      onTerminalEvent: () => () => undefined,
      onWatcherHealth: () => () => undefined,
      onHumanTerminalEvent: () => () => undefined,
      humanTerminalSpawn: async () => ({ terminal_id: 'ht-1', pid: 1, cols: 80, rows: 24, shell: 'sh' }),
      humanTerminalWrite: async () => ({ applied: true }),
      humanTerminalResize: async () => ({ applied: true }),
      humanTerminalKill: async () => ({ killed: true })
    }
  }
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
  resetIdePanelStoreForTest()
  idePanelContextBus.publishEc7Context(null)
})

afterEach(() => {
  vi.useRealTimers()
})

let container: HTMLDivElement
let root: Root | null = null

async function flush(times = 14): Promise<void> {
  for (let i = 0; i < times; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountPanel(sessionId = 's-r11'): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="a-r11" sessionId={sessionId} />)
  })
  await flush()
  return container
}

async function rerenderPanel(sessionId: string): Promise<void> {
  await act(async () => {
    root!.render(<IdePanel agentId="a-r11" sessionId={sessionId} />)
  })
  await flush()
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

function clickEl(el: Element): void {
  for (const ty of ['mousedown', 'mouseup', 'click']) {
    el.dispatchEvent(new MouseEvent(ty, { bubbles: true, cancelable: true }))
  }
}

async function clickSessionDiff(el: HTMLElement): Promise<void> {
  await act(async () => {
    clickEl(el.querySelector('[data-testid="ide-panel-session-diff"]')!)
  })
  await flush()
}

const E = (path: string, kind: 'modified' | 'added' | 'deleted', diffable?: boolean) =>
  diffable === undefined ? { path, kind } : { path, kind, diffable }

const T0 = new Date('2026-10-10T10:00:00').getTime()

describe('R11 G-C2 #7：loading 态 + 渲染层会话缓存', () => {
  it('b) loading 在场：点击后结果未回 → 清单区立即 loading 锚点；在飞重复点击不重发；结果回 → 清单替代 loading', async () => {
    installApiMock({ changed: [E('D:/ws/a.ts', 'modified', true)], baselineId: 'D:/base/s-r11.snap' })
    // 挂起门：sessionDiff 不回
    gate = { resolve: () => undefined }
    const el = await mountPanel()
    await act(async () => {
      clickEl(el.querySelector('[data-testid="ide-panel-session-diff"]')!)
    })
    await flush()
    expect(el.querySelector('[data-testid="ide-panel-diff-loading"]'), '改前红：无 loading 态').not.toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-diff-loading"]')!.textContent).toContain('正在比对')
    // 在飞重复点击 → 不重发（渲染层在飞去重）
    await act(async () => {
      clickEl(el.querySelector('[data-testid="ide-panel-session-diff"]')!)
    })
    await flush()
    expect(calls.sessionDiff, '在飞去重：仍 1 笔').toHaveLength(1)
    // 放行 → 清单出现、loading 消失
    await act(async () => {
      gate!.resolve()
    })
    await flush()
    expect(el.querySelector('[data-testid="ide-panel-diff-loading"]')).toBeNull()
    const list = el.querySelector('[data-testid="ide-panel-diff-list"]')
    expect(list, '清单在场').not.toBeNull()
    expect(list!.getAttribute('data-count')).toBe('1')
    await unmount()
  })

  it('a) 二次打开同会话清单：卸载重挂 → 清单即时在场（store 缓存）且 sessionDiff 调用数=1（改前红：重挂清单丢）', async () => {
    installApiMock({ changed: [E('D:/ws/a.ts', 'modified', true), E('D:/ws/b.ts', 'added', true)] })
    const el = await mountPanel()
    await clickSessionDiff(el)
    expect(el.querySelector('[data-testid="ide-panel-diff-list"]')).not.toBeNull()
    expect(calls.sessionDiff).toHaveLength(1)
    await unmount()

    // 重挂（面板折叠再展开 / 换文件回来的组件级变体）
    const el2 = await mountPanel()
    const list2 = el2.querySelector('[data-testid="ide-panel-diff-list"]')
    expect(list2, '改前红：diffResult 本地态随卸载丢失 → 清单缺席').not.toBeNull()
    expect(list2!.getAttribute('data-count')).toBe('2')
    expect(calls.sessionDiff, '缓存命中：零再取（调用数仍=1）').toHaveLength(1)
    const state = idePanelStore.getState() as unknown as {
      sessionDiffCache?: Record<string, { result: { changed: unknown[] } }>
    }
    expect(state.sessionDiffCache?.['s-r11']?.result.changed, 'store 缓存写入（改前红：字段不存在）').toBeTruthy()
    await unmount()
  })

  it('c) sessionId 切换：旧会话清单不残留（改前红：本地 diffResult 残留展示）', async () => {
    installApiMock({ changed: [E('D:/ws/a.ts', 'modified', true)] })
    const el = await mountPanel('s-A')
    await clickSessionDiff(el)
    expect(el.querySelector('[data-testid="ide-panel-diff-list"]')).not.toBeNull()
    await rerenderPanel('s-B')
    expect(el.querySelector('[data-testid="ide-panel-diff-list"]'), '改前红：旧会话清单残留').toBeNull()
    await unmount()
  })

  it('d) 陈旧缓存重挂 → 后台 revalidate（30s 门槛；新鲜缓存不重取）', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    installApiMock({ changed: [E('D:/ws/a.ts', 'modified', true)] })
    const el = await mountPanel()
    await clickSessionDiff(el)
    expect(calls.sessionDiff).toHaveLength(1)
    await unmount()

    // 新鲜缓存（<30s）重挂 → 零再取
    vi.setSystemTime(Date.now() + 5_000)
    await mountPanel()
    await flush()
    expect(calls.sessionDiff, '新鲜缓存：零 IPC').toHaveLength(1)
    await unmount()

    // 陈旧缓存（>30s）重挂 → 后台 revalidate 一笔
    vi.setSystemTime(Date.now() + 31_000)
    await mountPanel()
    await flush()
    expect(calls.sessionDiff, '改前红：无预取代码 → 调用数不增').toHaveLength(2)
    await unmount()
  })
})

describe('R11 G-C2 #8：轮次分组 UI（mtime 聚类 → 轮组折叠）', () => {
  it('e) 3 文件跨 2 轮 + 1 deleted → 2 轮组头 + 未知尾组；最新轮默认展开、旧轮折叠可点开', async () => {
    installApiMock({
      changed: [
        E('D:/ws/r1a.ts', 'modified', true),
        E('D:/ws/r1b.ts', 'added', true),
        E('D:/ws/r2c.ts', 'modified', true),
        E('D:/ws/gone.ts', 'deleted', true)
      ],
      mtimeByPath: {
        'D:/ws/r1a.ts': T0,
        'D:/ws/r1b.ts': T0 + 60_000,
        'D:/ws/r2c.ts': T0 + 30 * 60_000
      }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const headers = el.querySelectorAll('[data-testid="ide-panel-diff-round-group"]')
    expect(headers.length, '改前红：无轮分组（平铺单列）').toBe(3)
    // 新轮在前（最新优先）：round 2 / round 1 / unknown
    expect(headers[0]!.getAttribute('data-round')).toBe('2')
    expect(headers[1]!.getAttribute('data-round')).toBe('1')
    expect(headers[2]!.getAttribute('data-round')).toBe('unknown')
    // 组头元信息：k 文件 + 新增徽标
    expect(headers[0]!.textContent).toContain('r2c.ts'.length > 0 ? '文件' : '')
    expect(headers[1]!.getAttribute('data-count')).toBe('2')
    expect(headers[1]!.getAttribute('data-added')).toBe('1')
    // 最新轮默认展开（条目行在场）；旧轮默认折叠（条目行缺席）
    const visibleRows = el.querySelectorAll('[data-testid="ide-panel-diff-list"] [data-kind]')
    const visiblePaths = Array.from(visibleRows).map((r) => r.getAttribute('data-path') ?? r.textContent ?? '')
    expect(visiblePaths.some((p) => p.includes('r2c.ts'))).toBe(true)
    expect(visiblePaths.some((p) => p.includes('r1a.ts')), '旧轮默认折叠').toBe(false)
    // 点旧轮组头（折叠切换头）→ 展开
    await act(async () => {
      clickEl(headers[1]!.querySelector('[data-testid="ide-panel-diff-round-toggle"]')!)
    })
    await flush()
    const rowsAfter = Array.from(el.querySelectorAll('[data-testid="ide-panel-diff-list"] [data-kind]')).map((r) => r.textContent)
    expect(rowsAfter.some((t) => t!.includes('r1a.ts')), '点组头展开').toBe(true)
    await unmount()
  })

  it('f) 整轮合并看：组头入口 → 轮模式视图在场（data-file-count + 「第 1/2 文件」指示）', async () => {
    installApiMock({
      changed: [
        E('D:/ws/r1a.ts', 'modified', true),
        E('D:/ws/r1b.ts', 'added', true),
        E('D:/ws/r2c.ts', 'modified', true)
      ],
      mtimeByPath: {
        'D:/ws/r1a.ts': T0,
        'D:/ws/r1b.ts': T0 + 60_000,
        'D:/ws/r2c.ts': T0 + 30 * 60_000
      }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    // 最新轮（round 2）默认展开 → 其组头带合并入口
    const mergeBtn = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-round-merge"]')
    expect(mergeBtn, '改前红：无「整轮合并看」入口').not.toBeNull()
    await act(async () => {
      mergeBtn!.click()
    })
    await flush()
    const roundView = el.querySelector('[data-testid="ide-panel-diff-round-view"]')
    expect(roundView, '改前红：轮模式视图不存在').not.toBeNull()
    // 最新轮仅 1 文件 → 单文件轮无跨文件流转（file-count=1）；改用旧轮（2 文件）断言指示
    expect(roundView!.getAttribute('data-file-count')).toBe('1')
    // 展开旧轮 → 其合并入口 → 2 文件轮 + 文件指示
    const headers = el.querySelectorAll('[data-testid="ide-panel-diff-round-group"]')
    await act(async () => {
      clickEl(headers[1]!)
    })
    await flush()
    const mergeBtns = el.querySelectorAll<HTMLButtonElement>('[data-testid="ide-panel-diff-round-merge"][data-round="1"]')
    expect(mergeBtns.length, '旧轮合并入口在场').toBeGreaterThan(0)
    await act(async () => {
      mergeBtns[0]!.click()
    })
    await flush()
    const roundView2 = el.querySelector('[data-testid="ide-panel-diff-round-view"]')
    expect(roundView2).not.toBeNull()
    expect(roundView2!.getAttribute('data-file-count')).toBe('2')
    const indicator = roundView2!.querySelector('[data-testid="ide-panel-diff-position"]')
    expect(indicator!.textContent, '「第 i/N 文件」指示').toContain('第 1/2 文件')
    await unmount()
  })
})
