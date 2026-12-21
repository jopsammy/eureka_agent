/**
 * F21 R14D —— diff 按轮快照（B2：轮起点 vs 轮终点 = 该轮净变化）渲染层语义测试（通道 A · 红先证）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14D_diff按轮快照.md（模块8-20261011-03）。
 *
 * 判据：
 * - 源序：轮快照（baselineId 推导同级轮根 + 同构镜像，零契约）> 基线快照 > 回退打开
 *   —— modified/deleted 轮快照读到即用（该轮净变化）；
 * - added 有轮快照（先建后改）→ 自动打开轮 diff；
 * - added 无轮快照（本会话首现）→ 不自动打开（不再弹无意义全绿，工程默认）、点击仅提示 +
 *   打开当前版本（无 diff）；
 * - 自动打开非空判据：轮起点内容 == 当前内容（本轮无净变化）→ 跳过该条命中下一条。
 *
 * 红先证：本文件对改前实现跑 RED——改前「added → baseline='' 全绿自动打开」「modified 只读
 * 基线快照」，轮快照路径（…round.snap）永不读取 ⇒ 相关断言失败（见各 it 红锚）。
 * import 面只用既有导出，改前 collect 不炸。
 *
 * 注入设计（w4SessionDiffPreview.test.tsx 同源）：子组件 stub + 真实 IdePanel/store/context；
 * api mock 经 window.api；readFile 按「轮快照 / 基线快照 / 当前文件」三路精确路由
 * （轮快照与基线快照缺省 = NOT_FOUND 抛出——缺省即无该档素材）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus } from '../idePanelContext'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 子组件 stub（data-testid 锚点；导出面完整——AGENTS.md §4.8） ----

vi.mock('../IdeEditorPane', () => ({
  IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
  IdeEditorPane: () => <div data-testid="ide-panel-stub-editor" />
}))
vi.mock('../IdeDiffPanel', () => ({
  IdeDiffPanel: (props: { files?: Array<{ path: string; baseline: string; current: string }> }) => (
    <div data-testid="ide-panel-stub-diff" data-files={JSON.stringify(props.files ?? [])} />
  )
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
vi.mock('../monacoLoader', () => ({
  loadMonaco: () => Promise.resolve({ editor: { setTheme: () => undefined } })
}))

// ---- api mock ----

interface DiffEntry {
  path: string
  kind: 'modified' | 'added' | 'deleted'
  diffable?: boolean
}

interface ApiMockOpts {
  changed: DiffEntry[]
  baselineId: string
  /** 轮快照路径 → 内容（缺省 = 文件不存在，readFile 抛出）。 */
  roundByPath?: Record<string, string>
  /** 基线快照路径 → 内容（缺省 = 文件不存在，readFile 抛出）。 */
  snapshotByPath?: Record<string, string>
  /** 当前文件路径 → 内容（缺省 'CUR\n'）。 */
  currentByPath?: Record<string, string>
}

const readCalls: string[] = []

/** 轮根推导（与实现同构：`…/<sessionId>.snap` → `…/<sessionId>.round.snap`）＋镜像公式。 */
function roundPathOf(baselineId: string, filePath: string): string {
  const norm = baselineId.replaceAll('\\', '/')
  const root = `${norm.slice(0, -'.snap'.length)}.round.snap`
  return `${root}/${filePath.replaceAll('\\', '/').replaceAll(':', '')}`
}

/** 基线快照条目路径（`baselineId + '/' + 去 ':' 路径`）。 */
function snapshotPathOf(baselineId: string, filePath: string): string {
  return `${baselineId.replaceAll('\\', '/')}/${filePath.replaceAll('\\', '/').replaceAll(':', '')}`
}

function installApiMock(opts: ApiMockOpts): void {
  readCalls.length = 0
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async () => ({ tree: [] }),
      readFile: async (path: string) => {
        readCalls.push(path)
        if (path.includes('.round.snap')) {
          const content = opts.roundByPath?.[path]
          if (content === undefined) throw new Error(`[IDE_PANEL_NOT_FOUND] 轮快照不存在: ${path}`)
          return { content, stat: { mtimeMs: 1, size: content.length }, hash: 'hr' }
        }
        if (path.includes('.snap')) {
          const content = opts.snapshotByPath?.[path]
          if (content === undefined) throw new Error(`[IDE_PANEL_NOT_FOUND] 基线快照不存在: ${path}`)
          return { content, stat: { mtimeMs: 1, size: content.length }, hash: 'hs' }
        }
        const content = opts.currentByPath?.[path] ?? 'CUR\n'
        return { content, stat: { mtimeMs: 2, size: content.length }, hash: 'hc' }
      },
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: opts.changed, baselineId: opts.baselineId }),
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

let container: HTMLDivElement
let root: Root | null = null

async function flush(times = 14): Promise<void> {
  for (let i = 0; i < times; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountPanel(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="a-r14d" sessionId="s-r14d" />)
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

function diffFiles(el: HTMLElement): Array<{ path: string; baseline: string; current: string }> | null {
  const view = el.querySelector('[data-testid="ide-panel-stub-diff"]')
  if (!view) return null
  return JSON.parse(view.getAttribute('data-files') ?? '[]')
}

const BASE = 'D:/base/s-r14d.snap'

describe('R14D 按轮快照 diff（轮起点 vs 轮终点）', () => {
  it('modified：轮快照优先（该轮净变化）——RED 红锚：改前只读基线快照', async () => {
    const doc = 'D:/ws/doc.md'
    installApiMock({
      changed: [{ path: doc, kind: 'modified', diffable: true }],
      baselineId: BASE,
      roundByPath: { [roundPathOf(BASE, doc)]: 'CH1\nCH2\nCH3-round1-OLD\n' },
      snapshotByPath: { [snapshotPathOf(BASE, doc)]: 'CH1-BASE\nCH2-BASE\nCH3-BASE\n' },
      currentByPath: { [doc]: 'CH1\nCH2\nCH3-round2-NEW\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const files = diffFiles(el)
    expect(files, '自动打开（轮快照净变化非空）').not.toBeNull()
    expect(files![0]?.path).toBe(doc)
    expect(files![0]?.baseline, 'RED 红锚：original = 轮起点内容（改前 = 基线快照内容）').toBe(
      'CH1\nCH2\nCH3-round1-OLD\n'
    )
    expect(files![0]?.current).toBe('CH1\nCH2\nCH3-round2-NEW\n')
    await unmount()
  })

  it('added 有轮快照（先建后改）→ 自动打开轮 diff——RED 红锚：改前 baseline=空串全绿', async () => {
    const doc = 'D:/ws/capital.md'
    installApiMock({
      changed: [{ path: doc, kind: 'added' }],
      baselineId: BASE,
      roundByPath: { [roundPathOf(BASE, doc)]: 'ONLY-CH1-CH2-WRITTEN-LAST-ROUND\n' },
      currentByPath: { [doc]: 'ONLY-CH1-CH2-WRITTEN-LAST-ROUND\nCH3-EDITED-THIS-ROUND\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const files = diffFiles(el)
    expect(files, 'added 有轮快照 → 自动打开').not.toBeNull()
    expect(files![0]?.path).toBe(doc)
    expect(files![0]?.baseline, 'RED 红锚：= 轮起点内容（改前 = 空串）').toBe('ONLY-CH1-CH2-WRITTEN-LAST-ROUND\n')
    await unmount()
  })

  it('added 无轮快照（本会话首现）→ 自动打开空前态全新增 diff（GUI-116 反转 R14D 停 diff 默认）', async () => {
    const doc = 'D:/ws/fresh.md'
    installApiMock({
      changed: [{ path: doc, kind: 'added' }],
      baselineId: BASE,
      currentByPath: { [doc]: 'FULL-CONTENT\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const files = diffFiles(el)
    expect(files, 'added 无轮快照 → 空前态全新增 diff（不再停 diff）').not.toBeNull()
    expect(files![0]?.path).toBe(doc)
    expect(files![0]?.baseline, '空前态').toBe('')
    expect(files![0]?.current).toBe('FULL-CONTENT\n')
    await unmount()
  })

  it('modified：轮快照缺（旧会话/超预算）→ 基线快照回退（源序第 2 档）', async () => {
    const doc = 'D:/ws/legacy.ts'
    installApiMock({
      changed: [{ path: doc, kind: 'modified', diffable: true }],
      baselineId: BASE,
      snapshotByPath: { [snapshotPathOf(BASE, doc)]: 'BASE-OLD\n' },
      currentByPath: { [doc]: 'NEW\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const files = diffFiles(el)
    expect(files).not.toBeNull()
    expect(files![0]?.baseline).toBe('BASE-OLD\n')
    await unmount()
  })

  it('deleted：轮快照优先（前态 = 轮起点内容 ↔ 空）', async () => {
    const doc = 'D:/ws/gone.md'
    installApiMock({
      changed: [{ path: doc, kind: 'deleted' }],
      baselineId: BASE,
      roundByPath: { [roundPathOf(BASE, doc)]: 'GONE-CONTENT-AT-ROUND-START\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const files = diffFiles(el)
    expect(files).not.toBeNull()
    expect(files![0]?.baseline).toBe('GONE-CONTENT-AT-ROUND-START\n')
    expect(files![0]?.current).toBe('')
    await unmount()
  })

  it('自动打开跳过「本轮无净变化」条目（轮快照 == 当前）→ 命中下一条', async () => {
    const a = 'D:/ws/a.ts'
    const b = 'D:/ws/b.ts'
    installApiMock({
      changed: [
        { path: a, kind: 'modified', diffable: true },
        { path: b, kind: 'modified', diffable: true }
      ],
      baselineId: BASE,
      roundByPath: {
        [roundPathOf(BASE, a)]: 'SAME\n',
        [roundPathOf(BASE, b)]: 'OLD-B\n'
      },
      snapshotByPath: {
        [snapshotPathOf(BASE, a)]: 'A-BASE\n',
        [snapshotPathOf(BASE, b)]: 'B-BASE\n'
      },
      currentByPath: { [a]: 'SAME\n', [b]: 'NEW-B\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const files = diffFiles(el)
    expect(files, 'a 本轮无净变化被跳过；RED 红锚：改前自动打开 a（基线快照）').not.toBeNull()
    expect(files![0]?.path).toBe(b)
    expect(files![0]?.baseline).toBe('OLD-B\n')
    await unmount()
  })

  it('零契约轮根推导护栏：存量基线（无路径分隔符）不走轮读取，走既有基线回退', async () => {
    const doc = 'D:/ws/legacy2.ts'
    installApiMock({
      changed: [{ path: doc, kind: 'modified' }],
      baselineId: 'session_legacy_fixture',
      currentByPath: { [doc]: 'NEW\n' }
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    expect(readCalls.some((p) => p.includes('.round.snap')), '存量基线无轮根——不得尝试轮读取').toBe(false)
    await unmount()
  })
})
