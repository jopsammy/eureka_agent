/**
 * F21 R10 W3 —— 终端会话归属分区 UI 组件对抗测试（通道 A · DOM 层）。
 *
 * 变更文档：.trae/documents/20261008_模块8_终端聚合会话隔离与收纳.md（模块8-20261008-01）。
 *
 * 红先证（popper-sword-coding 两跑制）：
 * - RED = 改前实现跑出断言失败（分区/归属/折叠/色标锚点全缺位——机制缺位红）；
 * - GREEN = 实施后全绿。
 * 本文件仅经 DOM 锚点访问新行为（不 import 新 API）⇒ 改前 collect 不炸，红可归因。
 *
 * 探针（DOM 快照锚——jsdom 无布局，受控属性迁移为唯一可靠波形）：
 * - 分区：[data-testid="ide-panel-terminal-section"][data-kind=self|others]
 * - 组：ide-panel-terminal-group [data-kind|data-collapsed|data-color|data-count]
 * - 组头：ide-panel-terminal-group-header（可点击折叠）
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

vi.mock('../IdeEditorPane', () => ({
  IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
  IdeEditorPane: () => <div data-testid="ide-panel-stub-editor" />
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

const frame = (over: Record<string, unknown>): IdePanelTerminalStreamEvent =>
  ({
    session_id: 'ses-root',
    agent: '会话甲',
    command: 'npm test',
    stream: 'stdout',
    ts: '2026-10-08T00:00:00Z',
    event_id: 'e-x',
    ...over
  }) as IdePanelTerminalStreamEvent

/** 宿主注入：本会话核 id + 子会话链（W3 新增消费面）。 */
function installHostWithScope(): void {
  initIdePanelHost({
    useSession: () => ({
      session: { agent_session_id: 'ses-root', name: '会话甲', accessible_paths: [] }
    }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined },
    useChildSessions: () => ({
      childSessions: [
        {
          id: 'cherry-child-1',
          name: '子任务A',
          agent_session_id: 'ses-child',
          parent_session_id: 's-b1',
          source: 'delegation'
        }
      ],
      reload: async () => undefined
    })
  })
}

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

afterAll(() => {
  resetIdePanelHostForTest()
  delete (window as unknown as { api?: unknown }).api
})

beforeEach(() => {
  installApiMock()
  resetIdePanelStoreForTest()
  idePanelContextBus.publishEc7Context(null)
  installHostWithScope()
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
    root!.render(<IdePanel agentId="a-w3" sessionId="s-b1" />)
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

async function pushFrames(...frames: IdePanelTerminalStreamEvent[]): Promise<void> {
  vi.useFakeTimers()
  act(() => {
    for (const f of frames) idePanelStore.addTerminalFrame(f)
  })
  await act(async () => {
    vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
  })
  vi.useRealTimers()
  await flushAsync(4)
}

const sections = (el: HTMLElement) => Array.from(el.querySelectorAll('[data-testid="ide-panel-terminal-section"]'))
const sectionOf = (el: HTMLElement, kind: string) =>
  el.querySelector(`[data-testid="ide-panel-terminal-section"][data-kind="${kind}"]`)
const groupOf = (el: HTMLElement, sid: string) =>
  el.querySelector(`[data-testid="ide-panel-terminal-group"][data-session-id="${sid}"]`)
const groupHeaderOf = (el: HTMLElement, sid: string) =>
  groupOf(el, sid)?.querySelector<HTMLButtonElement>('[data-testid="ide-panel-terminal-group-header"]')
const tabsIn = (el: HTMLElement, sid: string) =>
  Array.from(groupOf(el, sid)?.querySelectorAll('[data-testid="ide-panel-terminal-tab"]') ?? [])

// ---------------------------------------------------------------------------

describe('W3-U0：器械自检（观测动作发生性）', () => {
  it('面板 + tab 容器在场；三会话帧入桶后 tab 容器 data-count=3（观测面可达）', async () => {
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel"]'), '面板在场').not.toBeNull()
    await pushFrames(
      frame({ session_id: 'ses-root', invocation_id: 'r1', event_id: 'e1' }),
      frame({ session_id: 'ses-child', agent: '子任务A', invocation_id: 'c1', event_id: 'e2' }),
      frame({ session_id: 'ses-other', agent: '隔壁乙', invocation_id: 'o1', event_id: 'e3' })
    )
    const box = el.querySelector('[data-testid="ide-panel-terminal-tabs"]')
    expect(box, 'tab 容器在场').not.toBeNull()
    expect(box!.getAttribute('data-count')).toBe('3')
    await unmount()
  })
})

describe('W3-U1：归属分区（本会话链展开 / 其他会话折叠隔离）', () => {
  it('self 分区含根+子组（默认展开）；other 组默认折叠 + 色标 + 计数；组头含会话名', async () => {
    const el = await mountPanel()
    await pushFrames(
      frame({ session_id: 'ses-other', agent: '隔壁乙', invocation_id: 'o1', event_id: 'e1' }),
      frame({ session_id: 'ses-child', agent: '子任务A', invocation_id: 'c1', event_id: 'e2' }),
      frame({ session_id: 'ses-root', agent: '会话甲', invocation_id: 'r1', event_id: 'e3' })
    )
    expect(sections(el), '改前红：分区锚缺位（机制缺位）').toHaveLength(2)
    const selfSec = sectionOf(el, 'self')
    const othersSec = sectionOf(el, 'others')
    expect(selfSec, '改前红：self 分区缺位').not.toBeNull()
    expect(othersSec, '改前红：others 分区缺位').not.toBeNull()
    expect(selfSec!.getAttribute('data-count')).toBe('2')
    expect(othersSec!.getAttribute('data-count')).toBe('1')

    const rootG = groupOf(el, 'ses-root')
    const childG = groupOf(el, 'ses-child')
    const otherG = groupOf(el, 'ses-other')
    expect(rootG!.getAttribute('data-kind'), '根组归类 self').toBe('self')
    expect(childG!.getAttribute('data-kind'), '子组归类 child').toBe('child')
    expect(otherG!.getAttribute('data-kind'), '其它组归类 other').toBe('other')
    expect(rootG!.getAttribute('data-collapsed'), 'self 默认展开').toBe('false')
    expect(childG!.getAttribute('data-collapsed'), 'child 默认展开').toBe('false')
    expect(otherG!.getAttribute('data-collapsed'), 'other 默认折叠').toBe('true')
    expect(otherG!.getAttribute('data-color'), 'other 组有色标').toMatch(/^#[0-9a-fA-F]{6}$/)
    expect(otherG!.getAttribute('data-count'), 'other 组计数').toBe('1')
    // 折叠 → tab 行不渲染；self/child tab 在场
    expect(tabsIn(el, 'ses-other'), '折叠组 tab 不渲染（收纳）').toHaveLength(0)
    expect(tabsIn(el, 'ses-root')).toHaveLength(1)
    expect(tabsIn(el, 'ses-child')).toHaveLength(1)
    // 组头文本含会话名（归属可读）
    expect(groupHeaderOf(el, 'ses-other')!.textContent).toContain('隔壁乙')
    expect(groupHeaderOf(el, 'ses-root')!.textContent).toContain('会话甲')
    await unmount()
  })

  it('激活回退优先本会话链：other 更晚开桶，active 仍为 root 最新桶', async () => {
    const el = await mountPanel()
    await pushFrames(
      frame({ session_id: 'ses-root', invocation_id: 'r1', event_id: 'e1' }),
      frame({ session_id: 'ses-other', agent: '隔壁乙', invocation_id: 'o1', event_id: 'e2' })
    )
    const rootTab = el.querySelector('[data-testid="ide-panel-terminal-tab"][data-key="ses-root::r1"]')
    expect(rootTab!.getAttribute('data-active'), '本会话链优先').toBe('true')
    // other 默认折叠（隔离收纳）——展开后核验其 tab 非 active（不抢占终端体）
    expect(tabsIn(el, 'ses-other'), '折叠态 tab 不可见（隔离）').toHaveLength(0)
    await act(async () => {
      groupHeaderOf(el, 'ses-other')!.click()
    })
    await flushAsync(4)
    const otherTab = el.querySelector('[data-testid="ide-panel-terminal-tab"][data-key="ses-other::o1"]')
    expect(otherTab, '展开后 other tab 在场').not.toBeNull()
    expect(otherTab!.getAttribute('data-active'), 'other 不抢占 active').toBe('false')
    await unmount()
  })
})

describe('W3-U2：折叠交互与记忆（other 组头点击往返幂等 + store 记忆）', () => {
  it('点击 other 组头 → 展开（tab 出现）；再点 → 折叠；store 记录覆盖', async () => {
    const el = await mountPanel()
    await pushFrames(
      frame({ session_id: 'ses-root', invocation_id: 'r1', event_id: 'e1' }),
      frame({ session_id: 'ses-other', agent: '隔壁乙', invocation_id: 'o1', event_id: 'e2' })
    )
    expect(groupHeaderOf(el, 'ses-other'), '改前红：组头锚缺位').not.toBeNull()
    await act(async () => {
      groupHeaderOf(el, 'ses-other')!.click()
    })
    await flushAsync(4)
    expect(groupOf(el, 'ses-other')!.getAttribute('data-collapsed'), '展开').toBe('false')
    expect(tabsIn(el, 'ses-other')).toHaveLength(1)
    expect(
      (idePanelStore.getState() as unknown as { terminalGroupCollapsed?: Record<string, boolean> })
        .terminalGroupCollapsed?.['ses-other'],
      '折叠偏好入 store（跨面板开合记忆）'
    ).toBe(false)
    await act(async () => {
      groupHeaderOf(el, 'ses-other')!.click()
    })
    await flushAsync(4)
    expect(groupOf(el, 'ses-other')!.getAttribute('data-collapsed'), '再次折叠').toBe('true')
    expect(tabsIn(el, 'ses-other')).toHaveLength(0)
    await unmount()
  })

  it('self 组头也可折叠（显式覆盖优先于默认展开）', async () => {
    const el = await mountPanel()
    await pushFrames(frame({ session_id: 'ses-root', invocation_id: 'r1', event_id: 'e1' }))
    await act(async () => {
      groupHeaderOf(el, 'ses-root')!.click()
    })
    await flushAsync(4)
    expect(groupOf(el, 'ses-root')!.getAttribute('data-collapsed')).toBe('true')
    expect(tabsIn(el, 'ses-root')).toHaveLength(0)
    await unmount()
  })
})

describe('W3-U3：无 scope 降级（旧宿主/旧行为保持）', () => {
  it('宿主未注入 useChildSessions 且会话无核 id → 平铺（无分区锚、原组结构）', async () => {
    initIdePanelHost({
      useSession: () => ({ session: null }),
      useTheme: () => ({ theme: 'dark' }),
      useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
      foldAwaitingEntries: () => [],
      logger: { warn: () => undefined }
    })
    const el = await mountPanel()
    await pushFrames(frame({ session_id: 'ses-a', invocation_id: 'a1', event_id: 'e1' }))
    expect(sections(el), '无 scope → 不渲染分区').toHaveLength(0)
    expect(groupOf(el, 'ses-a'), '平铺组仍在（B1 兼容）').not.toBeNull()
    expect(groupOf(el, 'ses-a')!.getAttribute('data-collapsed')).toBe('false')
    await unmount()
  })
})
