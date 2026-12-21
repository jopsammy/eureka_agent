/**
 * F21 R9-3 —— 锁定/可编辑徽标入标题行（通道 A 对抗测试）。
 *
 * 变更文档：.trae/documents/20261007_模块8_锁定徽标入标题行.md（模块8-20261007-02）。
 * 人类裁决原话（2026-10-07）：「这个徽标直接放在『IDE面板』几个字右侧就行了，
 * 根本不值得直接占据一整行的视觉画面」——语义保留（R5 灯牌），落位 = 面板头部
 * 标题文本右侧内联；原独立行（IdeStatusBar 承载徽标期）移除。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/f21/r9/gatepos/red_module8.txt）——改前徽标渲染于 IdeStatusBar
 * 独立行内（IdeStatusBar.tsx:88-113），非头部子节点；无治理信号时状态条仍恒
 * 在场占行；PanelTitle 无 flex-shrink 防御。实施后转 GREEN（green_module8.txt）。
 * 测试 import 面只用既有导出（不 import IdeGateBadge——改前不存在，经全面板
 * 组合消费）⇒ 改前 collect 不炸，红全部来自「落位缺位」行为断言——红可归因。
 *
 * 注入设计（手法库 #5 契约驱动 stub + #7 变因对照；e2DefaultFace 同源 harness）：
 * - vi.mock 重子组件为锚点 stub（Monaco/xterm jsdom 不可挂载为既有工程事实），
 *   IdeStatusBar 保持真实（R9-B 断言其条件渲染面）；hostApi mock 走 window.api；
 * - 探头：DOM 公开面 data-testid（ide-panel-header / ide-panel-title /
 *   ide-panel-gate / ide-panel-status-bar）+ compareDocumentPosition 顺序断言
 *   （jsdom 无布局——「同行」以「同容器 + 文档序」结构钉住，视觉同行由 Wave3
 *   活测 rect 断言承接）+ CSSOM 规则匹配（styled-components 生成类命中）；
 * - 基线（对照格）：有治理信号 → 状态条在场且承载治理条目（信息不丢——证明
 *   R9-B 之红来自「独立行移除」而非治理信息删除）；徽标 nowrap/flex-shrink
 *   防御改前即绿（R5 已定）——title 防御为改前红。
 *
 * 窗口标定：flushAsync(12) = mount→render→effects→微任务链 ≈6 轮 × 2 安全系数
 * （e2DefaultFace 同源标定法）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest, type U6SignalBuckets } from '../deps'
import { IdePanel } from '../IdePanel'
import { idePanelContextBus } from '../idePanelContext'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 子组件 stub（data-testid 锚点；导出面完整——AGENTS.md §4.8，缺项即器械假红） ----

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
vi.mock('../IdeTerminal', () => ({
  IdeTerminal: () => <div data-testid="ide-panel-stub-terminal" />
}))
vi.mock('../IdeHumanTerminal', () => ({
  IdeHumanTerminal: () => <div data-testid="ide-panel-stub-human-terminal" />
}))
// monaco 主题跟随 effect 的加载面（mock 即 resolve——不触真实 chunk）
vi.mock('../monacoLoader', () => ({
  loadMonaco: () => Promise.resolve({ editor: { setTheme: () => undefined } })
}))

// ---- api mock（契约形全量——hostApi.ts IdePanelApi 接口面，e2DefaultFace 同款） ----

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

/** 测试用可突变 u6Signal 三桶（useU6SignalBuckets 每次渲染读取——r5/govVisual 同款）。 */
let buckets: U6SignalBuckets = { bySignalId: {}, governanceStatus: [], awaitingHuman: [] }

const ROOT_R9 = 'D:/ws/r9-root'

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => buckets,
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
  buckets = { bySignalId: {}, governanceStatus: [], awaitingHuman: [] }
})

let container: HTMLDivElement
let root: Root | null = null

async function mountPanel(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="a-r9" sessionId="s-r9" />)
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

/** 挂载 root（root 已挂载时锚定徽标态）。 */
function seedGate(locked: boolean): void {
  idePanelStore.addRoot(ROOT_R9)
  idePanelStore.setGate(ROOT_R9, {
    locked,
    reason: locked
      ? { kind: 'sessions', sessions: [{ session_id: 'ses-r9', agent: 'GN-004', status: 'awaiting_human' }] }
      : null
  })
}

/** 取元素命中的 styled-components 规则文本（生成类匹配——cssText 归一去空格）。 */
function rulesFor(el: Element): string {
  const classes = (el.getAttribute('class') ?? '').split(/\s+/).filter(Boolean)
  const chunks: string[] = []
  for (const style of Array.from(document.querySelectorAll('style'))) {
    const sheet = style.sheet
    if (!sheet) continue
    try {
      for (const rule of Array.from(sheet.cssRules)) {
        const selector = (rule as CSSStyleRule).selectorText ?? ''
        if (classes.some((c) => selector.includes(`.${c}`))) {
          chunks.push(rule.cssText.replace(/\s*:\s*/g, ':').replace(/\s*;\s*/g, ';'))
        }
      }
    } catch {
      /* jsdom 个别规则不可读时跳过——采集为尽力而为（govVisual 同款） */
    }
  }
  return chunks.join('\n')
}

const headerOf = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-header"]')
const titleOf = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-title"]')
const badgeOf = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-gate"], [data-testid="ide-panel-gate-unknown"]')

// ---------------------------------------------------------------------------

describe('R9-I7：器械自检（观测动作发生性——锚点命中 0 时不得报产品红绿）', () => {
  it('面板容器 + header + title 锚点命中 > 0；seed 后徽标锚点命中 = 1', async () => {
    seedGate(true)
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel"]'), '面板容器在场').not.toBeNull()
    expect(headerOf(el), '头部锚点在场').not.toBeNull()
    expect(titleOf(el), '标题锚点在场').not.toBeNull()
    expect(el.querySelectorAll('[data-testid="ide-panel-gate"], [data-testid="ide-panel-gate-unknown"]')).toHaveLength(1)
    await unmount()
  })
})

describe('R9-A：徽标入标题行（改前红：徽标在 IdeStatusBar 独立行内）', () => {
  it('锁定徽标是头部子节点，且文档序在标题之后（标题右侧内联）', async () => {
    seedGate(true)
    const el = await mountPanel()
    const header = headerOf(el)!
    const title = titleOf(el)!
    const badge = badgeOf(el)!
    expect(header.contains(badge), '改前红：徽标渲染于 IdeStatusBar 行内，非头部子节点').toBe(true)
    expect(
      title.compareDocumentPosition(badge) & Node.DOCUMENT_POSITION_FOLLOWING,
      '徽标位于标题之后（右侧）'
    ).toBeTruthy()
    await unmount()
  })

  it('可编辑徽标同位；ctx summary 在场时顺序 = 标题 → 徽标 → summary（吸收器殿后）', async () => {
    seedGate(false)
    idePanelContextBus.publishEc7Context({
      questionId: 'q-r9',
      summary: 'r9 probe summary',
      workspaceRoots: [],
      affectedFiles: [],
      terminalFrames: []
    })
    const el = await mountPanel()
    const header = headerOf(el)!
    const badge = el.querySelector('[data-testid="ide-panel-gate"]')!
    const summary = header.querySelector('span[title="r9 probe summary"]')
    expect(badge.getAttribute('data-locked')).toBe('false')
    expect(header.contains(badge)).toBe(true)
    expect(summary, 'summary 在场（ctx 发布）').not.toBeNull()
    expect(badge.compareDocumentPosition(summary!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    await unmount()
  })
})

describe('R9-B：原独立行移除（改前红：状态条恒在场且承载徽标）', () => {
  it('无治理信号 + 无 awaiting → 状态条整行不渲染', async () => {
    seedGate(true)
    const el = await mountPanel()
    expect(el.querySelector('[data-testid="ide-panel-status-bar"]'), '改前红：无信号时状态条仍恒在场占行').toBeNull()
    // 信息不丢对照格：徽标本体仍在（头部），治理条目面由下一 case 承载
    expect(badgeOf(el), '对照格：徽标本体仍在场（移的是行，不是语义）').not.toBeNull()
    await unmount()
  })

  it('有治理信号 → 状态条在场承载治理条目，但不再承载徽标', async () => {
    seedGate(true)
    buckets = {
      bySignalId: { 'sig-g': { session_id: 's-r9', payload: { status: 'running', detail: 'r9' } } },
      governanceStatus: ['sig-g'],
      awaitingHuman: []
    }
    const el = await mountPanel()
    const bar = el.querySelector('[data-testid="ide-panel-status-bar"]')!
    expect(bar, '对照格：有信号 → 状态条在场（治理信息不丢）').not.toBeNull()
    expect(
      bar.querySelector('[data-testid="ide-panel-gate"], [data-testid="ide-panel-gate-unknown"]'),
      '改前红：徽标仍在状态条内'
    ).toBeNull()
    expect(bar.querySelector('[data-testid="ide-panel-governance-status"]')).not.toBeNull()
    await unmount()
  })
})

describe('R9-C：窄空间布局防御（结构钉住——同行不换行、徽标不收缩、summary 吸收）', () => {
  it('头部单行（无 flex-wrap:wrap）；徽标 nowrap+flex-shrink:0（改前即绿——R5 已定）；标题 nowrap+flex-shrink:0（改前红：无收缩防御）；summary ellipsis（改前即绿）', async () => {
    seedGate(true)
    const el = await mountPanel()
    const header = headerOf(el)!
    const title = titleOf(el)!
    const badge = badgeOf(el)!
    // 头部：单行 flex（不显式 wrap）
    expect(rulesFor(header)).not.toContain('flex-wrap:wrap')
    // 徽标：不换行不收缩（R5 已定防御——本处钉住防回退）
    const badgeCss = rulesFor(badge)
    expect(badgeCss).toContain('white-space:nowrap')
    expect(badgeCss).toContain('flex-shrink:0')
    // 标题：不换行不收缩（改前红：white-space 有、flex-shrink 缺位 → 窄空间可被压缩破相）
    const titleCss = rulesFor(title)
    expect(titleCss).toContain('white-space:nowrap')
    expect(titleCss, '改前红：标题无 flex-shrink 防御').toContain('flex-shrink:0')
    await unmount()
  })

  it('summary 吸收器：text-overflow ellipsis 在场（ctx 在场时兜底吸收窄空间）', async () => {
    seedGate(true)
    idePanelContextBus.publishEc7Context({
      questionId: 'q-r9c',
      summary: 'r9 narrow-space absorber probe',
      workspaceRoots: [],
      affectedFiles: [],
      terminalFrames: []
    })
    const el = await mountPanel()
    const summary = headerOf(el)!.querySelector('span[title="r9 narrow-space absorber probe"]')!
    const css = rulesFor(summary)
    expect(css).toContain('text-overflow:ellipsis')
    expect(css).toContain('min-width:0')
    await unmount()
  })
})
