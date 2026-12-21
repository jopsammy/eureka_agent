/**
 * F21 R12 案 1 —— 会话改动结果更新**不得**触发文件树重渲（组件级，通道 A）。
 *
 * 变更档：.trae/documents/20261011_模块8_R12案1会话改动性能.md（模块8-20261011-01）。
 *
 * 红先证（改前红 → 修后绿）：
 * - 改前链：sessionDiff 结果更新 → `affectedPaths`（IdePanel.tsx:907-911 新 Set 引用）经
 *   props 下发 → MemoFileTree 重渲 → dataNodes 全量重建 → antd Tree 全树重渲。真实 dev
 *   实测（probe4 A/B）：树挂载时单次点击 ~3.0s 主线程阻断；树卸载时 0 长任务。
 * - 判据①（树 stub 渲染计数）：点击→结果更新后，树 stub 渲染次数不增
 *   （改前红：+1，affectedPaths 新引用破坏 memo）；
 * - 判据②（props 面）：任何一次树渲染的 props 均不含 `affectedPaths` 键
 *   （改前红：键在场）；
 * - 判据③（发布面）：affected 集经 `setTreeAffectedPaths` 发布且内容 = changed 路径
 *   （改前红：零发布）。
 *
 * 注入设计（r11gc2SessionDiffCache.test.tsx 同源）：树/编辑器/终端系 stub + 真实
 * IdePanel/store/context；api mock 经 window.api；首条条目取 deleted（auto-open 不触发
 * openFile → 排除 selectedFile 引起的等价重渲噪声，隔离「treeData 重建」单一变量）。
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

// ---- 树 stub：props 采集 + 发布采集（vi.hoisted——mock 工厂可引用） ----

const treeMock = vi.hoisted(() => ({
  renders: [] as Array<Record<string, unknown>>,
  publish: [] as Array<Set<string>>
}))

vi.mock('../IdeFileTree', () => ({
  IdeFileTree: (props: Record<string, unknown>) => {
    treeMock.renders.push({ ...props })
    return <div data-testid="ide-panel-stub-tree" />
  },
  setTreeAffectedPaths: (next: Set<string>) => {
    treeMock.publish.push(new Set(next))
  },
  IDE_REF_DRAG_MIME: 'application/x-ide-ref',
  treeNodesToDataNodes: () => []
}))

// ---- monaco 假身（全导出面——真实 IdeDiffView 入图） ----

const fakeMonaco = vi.hoisted(() => {
  const editor = {
    setModel: () => undefined,
    onDidUpdateDiff: () => ({ dispose: () => undefined }),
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

// ---- 重子树 stub（导出面完整） ----

vi.mock('../IdeEditorPane', () => ({
  IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
  IdeEditorPane: () => <div data-testid="ide-panel-stub-editor" />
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
}

const calls = {
  sessionDiff: [] as string[]
}

function installApiMock(opts: ApiMockOpts = {}): void {
  calls.sessionDiff.length = 0
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async () => ({ tree: [] }),
      readFile: async () => ({ content: 'CUR\n', stat: { mtimeMs: 2, size: 2 }, hash: 'hc' }),
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async (sessionId: string) => {
        calls.sessionDiff.push(sessionId)
        return { changed: opts.changed ?? [], baselineId: opts.baselineId ?? 'D:/base/s-r12a.snap' }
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
  treeMock.renders.length = 0
  treeMock.publish.length = 0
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

async function mountPanel(sessionId = 's-r12a'): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="a-r12a" sessionId={sessionId} />)
  })
  await flush()
  return container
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

describe('R12 案1：会话改动结果更新 → 文件树零重渲（affected 数据面外置）', () => {
  it('①树渲染计数稳定 + ②props 无 affectedPaths 键 + ③发布 changed 集（改前三判据全红）', async () => {
    installApiMock({
      changed: [E('D:/ws12a/gone.md', 'deleted', true)],
      baselineId: 'D:/base/s-r12a.snap'
    })
    const el = await mountPanel()
    const renderCountAtMount = treeMock.renders.length
    expect(renderCountAtMount, '树 stub 初始已挂载').toBeGreaterThan(0)
    expect(calls.sessionDiff, '挂载不冷预热').toHaveLength(0)
    const publishCountAtMount = treeMock.publish.length

    await clickSessionDiff(el)

    // 结果已到（清单在场）
    const list = el.querySelector('[data-testid="ide-panel-diff-list"]')
    expect(list, '清单在场').not.toBeNull()
    expect(list!.getAttribute('data-count')).toBe('1')

    // 判据①：结果更新后树 stub 渲染次数不增（改前红：affectedPaths 新引用 → +1）
    expect(
      treeMock.renders.length,
      '改前红：结果更新 → affectedPaths 新 Set（IdePanel.tsx:907-911）→ MemoFileTree 重渲 → dataNodes 全量重建'
    ).toBe(renderCountAtMount)

    // 判据②：props 面不得再现 affectedPaths（改前红：键在场）
    expect(
      treeMock.renders.some((r) => 'affectedPaths' in r),
      '改前红：affectedPaths 经 props 下发'
    ).toBe(false)

    // 判据③：发布面收到含 changed 路径的集合（改前红：零发布）
    expect(treeMock.publish.length, '改前红：无发布通道').toBeGreaterThan(publishCountAtMount)
    const last = treeMock.publish[treeMock.publish.length - 1]!
    expect(last.has('D:/ws12a/gone.md')).toBe(true)

    await unmount()
  })
})
