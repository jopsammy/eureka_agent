/**
 * F21 R10 W4 —— 会话改动 → 点击条目 → 内容级 diff（通道 A · DOM 层，红先证）。
 *
 * 变更档：.trae/documents/20261008_模块8_会话改动diff修复与FollowSelect.md（模块8-20261008-01）。
 * F21 R14D（2026-10-11，变更档 20261011_模块8_R14D_diff按轮快照.md）：源序升级为**轮快照优先**
 * （B2「该轮净变化」）—— 本文件用例同步更新为改后语义：
 * - added 无轮快照（本会话首现）：停自动打开（不再弹「vs 空」无意义全绿）+ 点击仅打开当前版本；
 * - modified：轮快照缺 → 基线快照回退；deleted：轮快照缺 → 基线快照回退（前态 ↔ 空）。
 * 连带更新论证（popper Guardrail ⑥）：旧「added → 空 baseline」是 B2 人类裁决明令替换的语义，
 * 非放宽——new 断言在轮快照档位下更强（钉轮起点内容）。
 *
 * 红先证：本文件最初对改前实现跑 RED（改前条目点击只 handleOpenFile/全绿，`ide-panel-stub-diff`
 * 永不渲染或 baseline 恒 ''）——R14D 批次对改后实现为 GREEN 回归面。
 *
 * 注入设计（e2DefaultFace.test.tsx 同源）：子组件 stub + 真实 IdePanel/store/context；
 * api mock 经 window.api（hostApi.ts 消费面），readFile 按「轮快照 / 基线快照 / 当前」三路路由
 * （轮快照缺省 = NOT_FOUND 抛出——缺省即无该档素材）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus } from '../idePanelContext'
import { resetIdePanelStoreForTest } from '../idePanelStore'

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

// ---- api mock ----

interface ApiMockOpts {
  changed: Array<{ path: string; kind: 'modified' | 'added' | 'deleted' }>
  baselineId: string
  currentContent: string | (() => Promise<never>)
  snapshotContent?: string | (() => Promise<never>)
  /** F21 R14D：轮快照内容（缺省 = 轮快照不存在——readFile 抛出；路由按 `.round.snap` 优先）。 */
  roundContent?: string | (() => Promise<never>)
}

function installApiMock(opts: ApiMockOpts): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async () => ({ tree: [] }),
      readFile: async (path: string) => {
        if (path.includes('.round.snap')) {
          if (typeof opts.roundContent === 'function') return opts.roundContent()
          if (opts.roundContent === undefined) throw new Error(`[IDE_PANEL_NOT_FOUND] 轮快照不存在: ${path}`)
          return { content: opts.roundContent, stat: { mtimeMs: 1, size: 1 }, hash: 'hr' }
        }
        if (path.includes('.snap')) {
          if (typeof opts.snapshotContent === 'function') return opts.snapshotContent()
          return { content: opts.snapshotContent ?? '', stat: { mtimeMs: 1, size: 1 }, hash: 'hs' }
        }
        if (typeof opts.currentContent === 'function') return opts.currentContent()
        return { content: opts.currentContent, stat: { mtimeMs: 2, size: 2 }, hash: 'hc' }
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
    root!.render(<IdePanel agentId="a-w4" sessionId="s-w4" />)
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

describe('W4 会话改动 —— 点击条目出内容级 diff', () => {
  it('added 无轮快照（本会话首现）：自动打开空前态 → 全新增 diff（GUI-116 反转 R14D 停 diff 默认）', async () => {
    installApiMock({
      changed: [{ path: 'D:/ws/w4_probe_note.md', kind: 'added' }],
      baselineId: 'D:/base/s-w4.snap',
      currentContent: 'W4-LINE-1\nW4-LINE-2\n'
    })
    const el = await mountPanel()

    const diffBtn = el.querySelector('[data-testid="ide-panel-session-diff"]')
    expect(diffBtn).not.toBeNull()
    await act(async () => {
      clickEl(diffBtn!)
    })
    await flush()

    const list = el.querySelector('[data-testid="ide-panel-diff-list"]')
    expect(list).not.toBeNull()
    const diffView = el.querySelector('[data-testid="ide-panel-stub-diff"]')
    expect(diffView, 'added 无轮快照 → 空前态全新增 diff（一键即见改动）').not.toBeNull()
    const files = JSON.parse(diffView!.getAttribute('data-files') ?? '[]')
    expect(files[0]?.path).toBe('D:/ws/w4_probe_note.md')
    expect(files[0]?.baseline, '空前态 = 全新增').toBe('')
    expect(files[0]?.current).toBe('W4-LINE-1\nW4-LINE-2\n')
    await unmount()
  })

  it('modified：轮快照缺 → 基线快照回退（源序第 2 档；经 baselineId 回指读快照）', async () => {
    installApiMock({
      changed: [{ path: 'D:/ws/mod.ts', kind: 'modified' }],
      baselineId: 'D:/base/s-w4.snap',
      snapshotContent: 'OLD-CONTENT\n',
      currentContent: 'NEW-CONTENT\n'
    })
    const el = await mountPanel()

    await act(async () => {
      clickEl(el.querySelector('[data-testid="ide-panel-session-diff"]')!)
    })
    await flush()
    const item = el.querySelector('[data-testid="ide-panel-diff-list"] [data-kind]')
    expect(item).not.toBeNull()
    await act(async () => {
      clickEl(item!)
    })
    await flush()

    const diffView = el.querySelector('[data-testid="ide-panel-stub-diff"]')
    expect(diffView).not.toBeNull()
    const files = JSON.parse(diffView!.getAttribute('data-files') ?? '[]')
    expect(files[0]?.path).toBe('D:/ws/mod.ts')
    expect(files[0]?.baseline).toBe('OLD-CONTENT\n')
    expect(files[0]?.current).toBe('NEW-CONTENT\n')
    await unmount()
  })

  it('快照缺失（旧基线）：不伪造 diff（无 diff 视图渲染）', async () => {
    installApiMock({
      changed: [{ path: 'D:/ws/legacy.ts', kind: 'modified' }],
      baselineId: 'session_legacy_id',
      snapshotContent: async () => {
        throw new Error('[IDE_PANEL_NOT_FOUND] x')
      },
      currentContent: 'CUR\n'
    })
    const el = await mountPanel()
    await act(async () => {
      clickEl(el.querySelector('[data-testid="ide-panel-session-diff"]')!)
    })
    await flush()
    const item = el.querySelector('[data-testid="ide-panel-diff-list"] [data-kind]')
    expect(item).not.toBeNull()
    await act(async () => {
      clickEl(item!)
    })
    await flush()

    expect(el.querySelector('[data-testid="ide-panel-stub-diff"]')).toBeNull()
    await unmount()
  })

  it('0 条目：清单内联空态提示（改前空白框 = 「无法从 UI 分辨」观感来源）', async () => {
    installApiMock({
      changed: [],
      baselineId: 'D:/base/s-w4.snap',
      currentContent: 'x'
    })
    const el = await mountPanel()
    await act(async () => {
      clickEl(el.querySelector('[data-testid="ide-panel-session-diff"]')!)
    })
    await flush()

    const list = el.querySelector('[data-testid="ide-panel-diff-list"]')
    expect(list).not.toBeNull()
    expect(list!.getAttribute('data-count')).toBe('0')
    const hint = el.querySelector('[data-testid="ide-panel-diff-empty-hint"]')
    expect(hint).not.toBeNull()
    expect(hint!.textContent).toContain('未检测到改动')
    await unmount()
  })
})
