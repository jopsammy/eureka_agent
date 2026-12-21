/**
 * F21 R10 M4-S —— 会话改动清单：diffable 缺快照预判 / 降噪排序 / 自动打开修正（通道 A）。
 *
 * 变更档：.trae/documents/20261009_模块8_缺快照预判与清单降噪.md（模块8-20261009-01）。
 * F21 R14D（2026-10-11，变更档 20261011_模块8_R14D_diff按轮快照.md）：自动打开判据升级为
 * 「首个可产出**非空** diff 的条目（轮快照优先；added 无轮快照跳过）」——本文件 DOM 用例同步；
 * 其余（排序/置灰/计数/diffable 语义）不变。
 *
 * 判据（任务书 ② + 契约 MINOR diffable〔F21:M4:contract-minor-01，落盘归 Geass〕）：
 * - 排序（切片前）：diffable 优先 → 噪声（保守集）降权 → kind（modified<added<deleted）→ 路径升序；同键保序；
 * - diffable===false 条目置灰（data-diffable='false'）+ 不可点直开（点击走既有回退：提示 + 打开当前版本）；
 * - diffable===undefined（旧响应）= 旧行为回退（仍尝试快照读取）；
 * - 自动打开（R14D） = 排序首个「可产出非空 diff」条目（轮快照优先；added 无轮快照 → 跳过）；
 *   全无命中 → 不自动打开 + 内联提示（不静默）；
 * - 列表头计数：携带 diffable 元信息时「可对比 X / 共 Y」；旧响应保持「本次会话改动（Y）」。
 *
 * 红先证（M4-S 批次）：改前 IdePanel 无 orderDiffEntries/isDiffNoisePath 导出、无 diffable 消费
 * （条目无 data-diffable、自动打开开首条不辨 diffable、头部无拆分计数）→ 本文件断言失败（RED）；
 * 新纯函数经 unknown-cast 可选访问（改前 collect 不炸，红来自行为断言）。实施后 GREEN
 * （证据 test_reports/f21/r10/m4_s/）。R14D 批次更新 2 用例语义（轮快照档位，见上注释）。
 *
 * 注入设计（w4SessionDiffPreview.test.tsx 同源）：子组件 stub + 真实 IdePanel/store/context；
 * api mock 经 window.api（hostApi.ts 消费面），readFile 记录调用路径（区分轮/基线快照/当前读取）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import * as IdePanelModule from '../IdePanel'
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

// ---- 新导出（M4-S）：改前不存在 → unknown-cast 可选访问（红来自行为断言，非 collect 炸） ----

type DiffEntry = { path: string; kind: 'modified' | 'added' | 'deleted'; diffable?: boolean }

const orderDiffEntries = (
  IdePanelModule as unknown as { orderDiffEntries?: (entries: DiffEntry[]) => DiffEntry[] }
).orderDiffEntries
const isDiffNoisePath = (IdePanelModule as unknown as { isDiffNoisePath?: (path: string) => boolean }).isDiffNoisePath

// ---- api mock ----

interface DiffApiOpts {
  changed: DiffEntry[]
  baselineId: string
  snapshotContent?: string | (() => Promise<never>)
  currentContent?: string
  /** F21 R14D：轮快照内容（缺省 = 轮快照不存在——readFile 抛出；路由按 `.round.snap` 优先）。 */
  roundContent?: string | (() => Promise<never>)
}

const readCalls: string[] = []

function installApiMock(opts: DiffApiOpts): void {
  readCalls.length = 0
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async () => ({ tree: [] }),
      readFile: async (path: string) => {
        readCalls.push(path)
        if (path.includes('.round.snap')) {
          if (typeof opts.roundContent === 'function') return opts.roundContent()
          if (opts.roundContent === undefined) throw new Error(`[IDE_PANEL_NOT_FOUND] 轮快照不存在: ${path}`)
          return { content: opts.roundContent, stat: { mtimeMs: 1, size: 1 }, hash: 'hr' }
        }
        if (path.includes('.snap')) {
          if (typeof opts.snapshotContent === 'function') return opts.snapshotContent()
          return { content: opts.snapshotContent ?? '', stat: { mtimeMs: 1, size: 1 }, hash: 'hs' }
        }
        if (typeof opts.currentContent === 'function') return (opts.currentContent as () => never)()
        return { content: opts.currentContent ?? 'CUR\n', stat: { mtimeMs: 2, size: 2 }, hash: 'hc' }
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

async function flush(times = 12): Promise<void> {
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
    root!.render(<IdePanel agentId="a-m4s" sessionId="s-m4s" />)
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

const E = (path: string, kind: DiffEntry['kind'], diffable?: boolean): DiffEntry =>
  diffable === undefined ? { path, kind } : { path, kind, diffable }

describe('M4-S orderDiffEntries / 噪声判定（纯函数）', () => {
  it('键序：diffable 优先 → 噪声降权 → kind（modified<added<deleted）→ 路径升序', () => {
    expect(typeof orderDiffEntries, '改前红：orderDiffEntries 不存在').toBe('function')
    const out = orderDiffEntries!([
      E('D:/ws/zz.log', 'modified', true),
      E('D:/ws/b.ts', 'modified', true),
      E('D:/ws/keep.ts', 'modified', false),
      E('D:/ws/a.json', 'modified', true),
      E('D:/ws/e.ts', 'added', true),
      E('D:/ws/f.ts', 'deleted', true)
    ])
    expect(out.map((e) => e.path)).toEqual([
      'D:/ws/a.json',
      'D:/ws/b.ts',
      'D:/ws/e.ts',
      'D:/ws/f.ts',
      'D:/ws/zz.log',
      'D:/ws/keep.ts'
    ])
  })

  it('同键保序（稳定排序）：完全同键条目保持输入相对序（对象身份直钉）', () => {
    expect(typeof orderDiffEntries, '改前红：orderDiffEntries 不存在').toBe('function')
    const first = E('D:/ws/same.ts', 'modified', true)
    const second = E('D:/ws/same.ts', 'modified', true)
    const out = orderDiffEntries!([first, second])
    expect(out[0]).toBe(first)
    expect(out[1]).toBe(second)
    const reversed = orderDiffEntries!([second, first])
    expect(reversed[0]).toBe(second)
    expect(reversed[1]).toBe(first)
  })

  it('噪声集保守性：.log/.jsonl/.tmp/.dbg/.cache/.pyc/.pyo/.zip 与 __pycache__ 命中；证据 .json/源码不命中', () => {
    expect(typeof isDiffNoisePath, '改前红：isDiffNoisePath 不存在').toBe('function')
    for (const p of [
      'D:/w/x.log',
      'D:/w/x.jsonl',
      'D:/w/x.tmp',
      'D:/w/x.dbg',
      'D:/w/x.cache',
      'D:/w/x.PYC',
      'D:/w/x.pyo',
      'D:/w/x.zip',
      'D:/w/__pycache__/x.bin'
    ]) {
      expect(isDiffNoisePath!(p), p).toBe(true)
    }
    for (const p of ['D:/w/evidence.json', 'D:/w/src.ts', 'D:/w/README.md', 'D:/w/noext', 'D:/w/art.zipx']) {
      expect(isDiffNoisePath!(p), p).toBe(false)
    }
  })
})

describe('M4-S 会话改动清单（DOM 行为）', () => {
  it('旧响应（diffable 缺省 undefined）：旧行为回退——自动打开首条走基线快照读取；data-diffable=unknown', async () => {
    installApiMock({
      changed: [E('D:/ws/leg.ts', 'modified')],
      baselineId: 'D:/base/s-m4s.snap',
      snapshotContent: 'OLD\n',
      currentContent: 'NEW\n'
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const diffView = el.querySelector('[data-testid="ide-panel-stub-diff"]')
    expect(diffView, '旧响应=旧行为：自动打开首条并尝试快照读取').not.toBeNull()
    const files = JSON.parse(diffView!.getAttribute('data-files') ?? '[]')
    expect(files[0]?.baseline).toBe('OLD\n')
    expect(files[0]?.current).toBe('NEW\n')
    expect(readCalls.some((p) => p.includes('.snap'))).toBe(true)
    const item = el.querySelector('[data-testid="ide-panel-diff-list"] [data-kind]')
    expect(item!.getAttribute('data-diffable')).toBe('unknown')
    await unmount()
  })

  it('自动打开 = 排序首个可对比条目：added 有轮快照（先建后改）→ 轮 diff；后续条目不再探测', async () => {
    installApiMock({
      changed: [E('D:/ws/no_snap.ts', 'modified', false), E('D:/ws/probe_note.md', 'added', true)],
      baselineId: 'D:/base/s-m4s.snap',
      currentContent: 'CUR\n',
      roundContent: 'ROUND-V1\n'
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const diffView = el.querySelector('[data-testid="ide-panel-stub-diff"]')
    expect(diffView, '自动打开应命中 diffable 条目（added 有轮快照 → 轮 diff）').not.toBeNull()
    const files = JSON.parse(diffView!.getAttribute('data-files') ?? '[]')
    expect(files[0]?.path).toBe('D:/ws/probe_note.md')
    expect(files[0]?.baseline, '轮起点内容（R14D：added 先建后改）').toBe('ROUND-V1\n')

    const items = el.querySelectorAll('[data-testid="ide-panel-diff-list"] [data-diffable]')
    expect(items.length).toBe(2)
    expect(items[0]!.textContent).toContain('probe_note.md')
    expect(items[0]!.getAttribute('data-diffable')).toBe('true')
    expect(items[1]!.getAttribute('data-diffable')).toBe('false')
    expect(
      readCalls.some((p) => p.includes('.round.snap') && p.includes('no_snap')),
      '排序首条命中即止——后续（diffable=false）条目不进入轮快照探测'
    ).toBe(false)
    await unmount()
  })

  it('全无 diffable（新响应）：不自动打开 + 内联提示（不静默）；点击条目走既有回退（提示 + 打开当前版本，不伪造 diff）', async () => {
    installApiMock({
      changed: [E('D:/ws/no_snap.ts', 'modified', false)],
      baselineId: 'D:/base/s-m4s.snap',
      currentContent: 'CUR\n'
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    expect(el.querySelector('[data-testid="ide-panel-stub-diff"]'), '全无 diffable → 不自动打开').toBeNull()
    const hint = el.querySelector('[data-testid="ide-panel-diff-nodiff-hint"]')
    expect(hint, '不静默：内联提示').not.toBeNull()
    expect(hint!.textContent).toContain('无基线快照')

    const item = el.querySelector('[data-testid="ide-panel-diff-list"] [data-kind]')!
    expect(item.getAttribute('data-diffable')).toBe('false')
    expect(item.getAttribute('title')).toContain('无基线快照')

    await act(async () => {
      clickEl(item)
    })
    await flush()
    expect(el.querySelector('[data-testid="ide-panel-stub-diff"]'), '不伪造 diff').toBeNull()
    expect(
      readCalls.some((p) => p.startsWith('D:/base/s-m4s.snap/')),
      'R14D：轮快照探测（.round.snap）之后不盲试基线快照读取'
    ).toBe(false)
    expect(idePanelStore.getState().files['D:/ws/no_snap.ts'], '回退打开当前版本').toBeTruthy()
    await unmount()
  })

  it('列表头计数拆分：携带 diffable 元信息 → 「可对比 X / 共 Y」', async () => {
    installApiMock({
      changed: [E('D:/ws/a.ts', 'modified', true), E('D:/ws/b.ts', 'modified', false), E('D:/ws/c.ts', 'added', true)],
      baselineId: 'D:/base/s-m4s.snap',
      snapshotContent: 'OLD\n',
      currentContent: 'CUR\n'
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const title = el.querySelector('[data-testid="ide-panel-diff-list-title"]')
    expect(title).not.toBeNull()
    expect(title!.textContent).toContain('可对比 2')
    expect(title!.textContent).toContain('共 3')
    await unmount()
  })

  it('列表头旧响应保持原文案「本次会话改动（Y）」', async () => {
    installApiMock({
      changed: [E('D:/ws/leg.ts', 'modified')],
      baselineId: 'D:/base/s-m4s.snap',
      snapshotContent: 'OLD\n',
      currentContent: 'NEW\n'
    })
    const el = await mountPanel()
    await clickSessionDiff(el)

    const title = el.querySelector('[data-testid="ide-panel-diff-list-title"]')
    expect(title!.textContent).toContain('本次会话改动')
    await unmount()
  })
})
