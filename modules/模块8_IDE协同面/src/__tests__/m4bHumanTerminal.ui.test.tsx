/**
 * F21 M4-B2 —— 人类终端 UI 对抗测试（通道 A · jsdom；xterm 模块边界桩）。
 *
 * 变更文档：.trae/documents/20261009_模块8_人类终端实现.md（模块8-20261009-02）。
 *
 * 覆盖判据：
 * - U0：IdeTerminalTabs human 组置顶（kind='human' 首组）；
 * - U1：+ 按钮（在场 / 点击 → humanTerminalSpawn(cwd=activeRoot) → 建桶 + tab + 终端体挂载 /
 *   达上限 8 置灰 + title）；无 activeRoot 时不带 cwd 字段；
 * - U2：human 终端体（data-testid/terminal_id 锚）——onData → write IPC 且不本地 echo；
 *   onResize（防抖）→ resize IPC；帧重放经 writeTerminalFrame 管线（chunk → write，
 *   exit → writeln）；关闭 tab → 先 kill IPC 再移除桶。
 *
 * 红先证：受控回摆（swing）——IdPanel 分支/按钮回摆 → U1/U2 红；恢复 → 绿；
 * 证据 test_reports/f21/r10/m4_b2/。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { HUMAN_TERMINAL_LIMIT, idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeTerminalTabs } from '../IdeTerminalTabs'
import { IdePanel } from '../IdePanel'
import type { IdeTerminalBucket } from '../idePanelStore'

// ---- xterm 模块边界桩（e3TerminalFit 同范式：最小 API 面 + 注册表） ----

const registry = vi.hoisted(() => ({ terms: [] as unknown[] }))

vi.mock('@xterm/xterm', () => {
  class TermStub {
    options: Record<string, unknown>
    element!: HTMLElement
    viewport!: HTMLElement
    dataCbs: Array<(d: string) => void> = []
    resizeCbs: Array<(s: { cols: number; rows: number }) => void> = []
    writes: string[] = []
    writelns: string[] = []
    constructor(options: Record<string, unknown>) {
      this.options = options
      registry.terms.push(this)
    }
    open(el: HTMLElement) {
      this.element = document.createElement('div')
      this.viewport = document.createElement('div')
      this.viewport.className = 'xterm-viewport'
      this.element.appendChild(this.viewport)
      el.appendChild(this.element)
    }
    loadAddon(_addon: unknown) {}
    onData(cb: (d: string) => void) {
      this.dataCbs.push(cb)
      return { dispose: () => undefined }
    }
    onResize(cb: (s: { cols: number; rows: number }) => void) {
      this.resizeCbs.push(cb)
      return { dispose: () => undefined }
    }
    write(d: string) {
      this.writes.push(d)
    }
    writeln(d: string) {
      this.writelns.push(d)
    }
    dispose() {}
    reset() {
      this.writes = []
      this.writelns = []
    }
  }
  return { Terminal: TermStub }
})

vi.mock('@xterm/addon-fit', () => {
  class FitStub {
    fit() {}
    activate() {}
    dispose() {}
    proposeDimensions() {
      return undefined
    }
  }
  return { FitAddon: FitStub }
})

// ---- jsdom 环境补件（e3TerminalFit 先例） ----

;((globalThis as Record<string, unknown>)).IS_REACT_ACT_ENVIRONMENT = true

class FakeResizeObserver {
  constructor(public cb: () => void) {}
  observe(_target: Element) {}
  disconnect() {}
}
;(globalThis as Record<string, unknown>).ResizeObserver = FakeResizeObserver

// ---- 重子树桩（m4aDiffMaximize 同范式——只关心终端面真实渲染） ----

vi.mock('../IdeEditorPane', () => ({ IDE_REVEAL_LINE_CLASS: 'x', IdeEditorPane: () => <div data-testid="stub-editor" /> }))
vi.mock('../IdeDiffPanel', () => ({ IdeDiffPanel: () => <div data-testid="stub-diff" /> }))
vi.mock('../IdeFileTree', () => ({
  // F21 R12 案1：IdePanel 新导入面 setTreeAffectedPaths——mock 导出面补齐（AGENTS.md §4.8 规1）
  setTreeAffectedPaths: () => undefined,
IdeFileTree: () => <div data-testid="stub-tree" /> }))
vi.mock('../IdeSearchBar', () => ({ IdeSearchBar: () => <div data-testid="stub-search" /> }))
vi.mock('../IdeStatusBar', () => ({ IdeStatusBar: () => <div data-testid="stub-status" /> }))
vi.mock('../IdeTerminal', () => ({
  IdeTerminal: () => <div data-testid="stub-agent-terminal" />,
  writeTerminalFrame: (term: { write: (d: string) => void; writeln: (d: string) => void }, frame: { chunk?: string; exit_code?: number }) => {
    if (typeof frame.exit_code === 'number') term.writeln(`[exit ${frame.exit_code}]`)
    else if (typeof frame.chunk === 'string' && frame.chunk.length > 0) term.write(frame.chunk)
  }
}))
vi.mock('../monacoLoader', () => ({ loadMonaco: () => Promise.resolve({ editor: { setTheme: () => undefined } }) }))

// 注意：**不 mock '../IdeHumanTerminal'**——U2 经真实组件 + xterm 桩验证交互面。
// （IdeHumanTerminal 从 '../IdeTerminal' import writeTerminalFrame——上方 mock 已同步提供该导出。）

// ---- api mock（契约形全量；human 面为 spy） ----

let spawnSpy: ReturnType<typeof vi.fn>
let writeSpy: ReturnType<typeof vi.fn>
let resizeSpy: ReturnType<typeof vi.fn>
let killSpy: ReturnType<typeof vi.fn>

function installApiMock(): void {
  spawnSpy = vi.fn(async () => ({ terminal_id: 'ht-spawn-1', pid: 999, cols: 80, rows: 24, shell: 'powershell.exe' }))
  writeSpy = vi.fn(async () => ({ applied: true }))
  resizeSpy = vi.fn(async () => ({ applied: true }))
  killSpy = vi.fn(async () => ({ killed: true }))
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
      humanTerminalSpawn: spawnSpy,
      humanTerminalWrite: writeSpy,
      humanTerminalResize: resizeSpy,
      humanTerminalKill: killSpy
    }
  }
}

// ---- 生命周期 ----

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: React.ReactElement): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
  })
  for (let i = 0; i < 14; i += 1) {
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
  registry.terms.length = 0
})

afterEach(async () => {
  await unmount()
})

const newHumanButton = (el: HTMLElement) =>
  el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-new-human"]')
const humanTerminal = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-human-terminal"]')
const tabOf = (el: HTMLElement, key: string) =>
  el.querySelector(`[data-testid="ide-panel-terminal-tab"][data-key="${key}"]`)

const aliveSpawn = (id: string) => ({ terminal_id: id, pid: 100, cols: 80, rows: 24, shell: 'powershell.exe' })

async function flushAsync(rounds = 10): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

describe('M4B2-U0：IdeTerminalTabs human 组置顶', () => {
  it('混合桶（agent + human）→ human 组为首组（data-kind=human），human 不入其他组', async () => {
    const agentBucket: IdeTerminalBucket = {
      key: 'ses-a::c1',
      base_key: 'ses-a::c1',
      session_id: 'ses-a',
      agent: 'main',
      invocation_id: 'c1',
      command: 'echo hi',
      seq: 1,
      frames: [],
      finished: false,
      exitCode: null
    }
    const humanBucket: IdeTerminalBucket = {
      key: '__human__::ht-1',
      base_key: '__human__::ht-1',
      session_id: '__human__',
      agent: 'human',
      invocation_id: 'ht-1',
      command: '人终端 1',
      seq: 2,
      frames: [],
      finished: false,
      exitCode: null,
      source: 'human',
      terminal_id: 'ht-1'
    }
    const el = await mount(
      <IdeTerminalTabs
        buckets={[agentBucket, humanBucket]}
        activeKey={humanBucket.key}
        terminalMaximized={false}
        scope={null}
        onSelect={() => undefined}
        onClose={() => undefined}
        onMaximize={() => undefined}
        onRestore={() => undefined}
      />
    )
    const groups = el.querySelectorAll('[data-testid="ide-panel-terminal-group"]')
    expect(groups.length).toBe(2)
    expect(groups[0].getAttribute('data-kind'), 'human 组置顶').toBe('human')
    expect(groups[0].getAttribute('data-session-id')).toBe('__human__')
    expect(groups[1].getAttribute('data-kind')).toBe('unknown')
  })
})

describe('M4B2-U1：+ 按钮（spawn 接线）', () => {
  it('+ 按钮在场；点击 → humanTerminalSpawn(cwd=activeRoot) → 建桶 + tab + 终端体挂载', async () => {
    idePanelStore.addRoot('D:/ws21')
    const el = await mount(<IdePanel agentId="a-m4b2" sessionId="s-m4b2" />)
    const btn = newHumanButton(el)
    expect(btn, '+ 按钮在场（data-testid）').not.toBeNull()
    expect(btn!.disabled).toBe(false)

    await act(async () => {
      btn!.click()
    })
    await flushAsync()

    expect(spawnSpy).toHaveBeenCalledTimes(1)
    const arg = spawnSpy.mock.calls[0][0] as { cols: number; rows: number; cwd?: string }
    expect(arg.cwd, 'cwd = 面板 activeRoot（renderer 传入）').toBe('D:/ws21')
    expect(arg.cols).toBe(80)
    expect(arg.rows).toBe(24)

    const key = '__human__::ht-spawn-1'
    expect(tabOf(el, key), 'human tab 出现').not.toBeNull()
    expect(humanTerminal(el), 'human 终端体挂载').not.toBeNull()
    expect(humanTerminal(el)!.getAttribute('data-terminal-id')).toBe('ht-spawn-1')
  })

  it('无 activeRoot → spawn 载荷不带 cwd 字段（主进程兜底 homedir）', async () => {
    const el = await mount(<IdePanel agentId="a-m4b2" sessionId="s-m4b2" />)
    await act(async () => {
      newHumanButton(el)!.click()
    })
    await flushAsync()
    expect(spawnSpy).toHaveBeenCalledTimes(1)
    expect('cwd' in (spawnSpy.mock.calls[0][0] as object)).toBe(false)
  })

  it('存活 8 个 → 按钮置灰 + title 上限说明（点击不触发 spawn）', async () => {
    for (let i = 0; i < HUMAN_TERMINAL_LIMIT; i += 1) {
      idePanelStore.addHumanTerminal(aliveSpawn(`ht-pre-${i}`))
    }
    const el = await mount(<IdePanel agentId="a-m4b2" sessionId="s-m4b2" />)
    const btn = newHumanButton(el)!
    expect(btn.disabled, '达上限置灰').toBe(true)
    expect(btn.title).toContain(String(HUMAN_TERMINAL_LIMIT))
    await act(async () => {
      btn.click()
    })
    await flushAsync()
    expect(spawnSpy, '置灰点击不触发 spawn').not.toHaveBeenCalled()
  })
})

describe('M4B2-U2：human 终端体（交互 + 关闭）', () => {
  it('onData → write IPC（不本地 echo）；onResize 防抖 → resize IPC', async () => {
    idePanelStore.addHumanTerminal(aliveSpawn('ht-1'))
    const el = await mount(<IdePanel agentId="a-m4b2" sessionId="s-m4b2" />)
    expect(humanTerminal(el)).not.toBeNull()
    const term = registry.terms[0] as { writes: string[]; dataCbs: Array<(d: string) => void>; resizeCbs: Array<(s: { cols: number; rows: number }) => void>; options: Record<string, unknown> }

    expect(term.options.disableStdin, 'stdin 模式（人类交互）').toBe(false)
    expect(term.options.cursorBlink).toBe(true)

    const writesBefore = term.writes.length
    await act(async () => {
      term.dataCbs[0]('echo M4B2_中文\r')
    })
    await flushAsync()
    expect(writeSpy).toHaveBeenCalledWith('ht-1', 'echo M4B2_中文\r')
    expect(term.writes.length, '不本地 echo（PTY 回显是真相源）').toBe(writesBefore)

    await act(async () => {
      term.resizeCbs[0]({ cols: 120, rows: 40 })
    })
    expect(resizeSpy, '防抖窗内不即发').not.toHaveBeenCalled()
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 220))
    })
    expect(resizeSpy).toHaveBeenCalledWith('ht-1', 120, 40)
  })

  it('帧重放经 writeTerminalFrame 管线（chunk → write；exit → writeln + finished 徽标）', async () => {
    idePanelStore.addHumanTerminal(aliveSpawn('ht-1'))
    idePanelStore.addHumanTerminalEvent({ terminal_id: 'ht-1', data: 'replayed-out\n', event_id: 'e1' })
    idePanelStore.addHumanTerminalEvent({ terminal_id: 'ht-1', exit_code: 7, event_id: 'e2' })
    // 批窗（真实计时器）：等待入库
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 240))
    })
    const el = await mount(<IdePanel agentId="a-m4b2" sessionId="s-m4b2" />)
    const term = registry.terms[0] as { writes: string[]; writelns: string[] }
    expect(term.writes).toContain('replayed-out\n')
    expect(term.writelns.some((l) => l.includes('[exit 7]')), 'exit 帧经管线落尾行').toBe(true)
    expect(
      el.querySelector('[data-testid="ide-panel-human-terminal"]')!.getAttribute('data-finished'),
      'finished 标注'
    ).toBe('true')
  })

  it('关闭 human tab → 先 kill IPC 再移除桶（tab 消失）', async () => {
    idePanelStore.addHumanTerminal(aliveSpawn('ht-1'))
    const el = await mount(<IdePanel agentId="a-m4b2" sessionId="s-m4b2" />)
    const key = '__human__::ht-1'
    const closeBtn = tabOf(el, key)!.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-tab-close"]')!
    await act(async () => {
      closeBtn.click()
    })
    await flushAsync()
    expect(killSpy).toHaveBeenCalledWith('ht-1')
    expect(idePanelStore.getState().terminalBuckets).toHaveLength(0)
    expect(tabOf(el, key)).toBeNull()
  })
})
