/**
 * F21-R5 —— 锁定状态条三问题对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261006_模块8_锁定状态条精简修复.md（模块8-20261006-05）。
 * 人类裁决原话（f21 note 审查记录 R5 条）：文案几个字说完 / 二重渲染两条一模一样 /
 * 不值得占据一栏、找个地方放指示灯牌就够了。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/f21/r5/red_module8.txt）——改前 IdeStatusBar:50-53 per-root
 * 渲染 N 条锁条（:70-94）+ 常驻 CauseText 长串（:81）+ i18n key 空资源长文案；
 * IdeEditorPane:293 文字 tag 二重。修复后转 GREEN（green_module8.txt）。
 * R9-3（2026-10-07）：灯牌自 IdeStatusBar 迁出为 IdeGateBadge（头部内联），
 * 本文件渲染面随之改为 IdeGateBadge——全部断言（锚/语义属性/文案）不变。
 *
 * 注入设计（手法库 #5 契约驱动 stub + #7 变因对照）：
 * - monaco editor.api 最小桩（e1MarkdownPreview 同款——mock 导出面完整，缺项 =
 *   器械假红）；host deps 注入（govVisual 同款三桶）；
 * - 探头：DOM 公开面 data-testid（ide-panel-gate / gate-unknown / editor-locked）
 *   + 语义属性（data-locked / data-root / data-cause）+ textContent；
 * - 基线：锁定灯牌信息不丢对照格（data-cause/title 承载 cause——改前即绿，
 *   证明 R5 红来自「呈现形态缺陷」而非信息删除）；
 * - 触发确定性：jsdom 直渲染 + store setGate（结构性，非概率）。
 *
 * 窗口标定：flushAsync(6) = mount→render→effect→（编辑器面）loadMonaco(mock
 * 即 resolve)→then 链微任务 ≈3 轮 × 2 安全系数（e1/e48 同源标定法）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest, type U6SignalBuckets } from '../deps'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeEditorPane } from '../IdeEditorPane'
import { IdeGateBadge } from '../IdeGateBadge'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- monaco 模块边界 mock（最小桩——e1MarkdownPreview 同款，导出面完整） ----

vi.mock('monaco-editor/editor/editor.api.js', () => ({
  editor: {
    create: () => ({
      updateOptions: () => undefined,
      onDidChangeCursorSelection: () => ({ dispose: () => undefined }),
      onDidChangeModelContent: () => ({ dispose: () => undefined }),
      addCommand: () => undefined,
      layout: () => undefined,
      setModel: () => undefined,
      getValue: () => '',
      dispose: () => undefined
    }),
    createModel: () => ({ getValue: () => '', setValue: () => undefined, dispose() {} }),
    setTheme: () => {}
  },
  KeyMod: { CtrlCmd: 0 },
  KeyCode: { KeyS: 0 },
  Range: class {},
  languages: {
    getLanguages: () => [],
    register: () => undefined,
    registerTokensProviderFactory: () => undefined,
    setMonarchTokensProvider: () => undefined,
    setLanguageConfiguration: () => undefined,
    onLanguageEncountered: () => undefined,
    getEncodedLanguageId: () => 1
  }
}))

vi.mock('../monacoEditorWorker?worker&inline', () => ({
  default: class FakeWorker {}
}))

// ---- fixtures ----

let buckets: U6SignalBuckets = { bySignalId: {}, governanceStatus: [], awaitingHuman: [] }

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

beforeEach(() => {
  resetIdePanelStoreForTest()
  buckets = { bySignalId: {}, governanceStatus: [], awaitingHuman: [] }
})

afterAll(() => {
  resetIdePanelHostForTest()
})

/** 微任务轮推进（e1/e48 同源标定法：≈3 轮实测 × 2 安全系数）。 */
async function flushAsync(rounds = 6): Promise<void> {
  for (let i = 0; i < rounds; i++) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0))
    })
  }
}

let container: HTMLDivElement
let root: Root | null = null

async function render(element: React.ReactElement): Promise<HTMLDivElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(element)
  })
  return container
}

async function unmount() {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

/** 灯牌常驻文本（去空白——icon 无文本节点，短字为唯一常驻文案）。 */
function visibleText(el: Element | null): string {
  return (el?.textContent ?? '').replace(/\s+/g, '')
}

const ROOT_A = 'D:/ws/root-a'
const ROOT_B = 'D:/ws/root-b'
const ROOT_C = 'D:/ws/root-c'
const CAUSE = 'GN-004:awaiting_human-long-cause'

function lockAllRoots(): void {
  for (const rootPath of [ROOT_A, ROOT_B, ROOT_C]) {
    idePanelStore.setGate(rootPath, {
      locked: true,
      reason: { kind: 'sessions', sessions: [{ session_id: 'ses-x', agent: 'GN-004', status: 'awaiting_human-long-cause' }] }
    })
  }
}

describe('F21-R5 锁定状态灯牌化（IdeGateBadge——R9-3 起自 IdeStatusBar 迁出，断言面不变）', () => {
  it('R5-A 单一性（改前红：per-root 多条）：多 root 全锁定 → 锁定状态节点恰好 1 个', async () => {
    idePanelStore.addRoot(ROOT_A)
    idePanelStore.addRoot(ROOT_B)
    idePanelStore.addRoot(ROOT_C)
    lockAllRoots()
    const el = await render(<IdeGateBadge />)
    expect(el.querySelectorAll('[data-testid="ide-panel-gate"]')).toHaveLength(1)
    await unmount()
  })

  it('R5-B 短文案（改前红：长文案+常驻 cause）：锁定灯牌常驻文本 ≤6 字符', async () => {
    idePanelStore.addRoot(ROOT_A)
    lockAllRoots()
    const el = await render(<IdeGateBadge />)
    const badge = el.querySelector('[data-testid="ide-panel-gate"]')!
    expect(badge).not.toBeNull()
    expect(visibleText(badge).length).toBeLessThanOrEqual(6)
    await unmount()
  })

  it('R5-B′ 解锁灯牌常驻文本 ≤6 字符（改前红：i18n key 长串）', async () => {
    idePanelStore.addRoot(ROOT_A)
    idePanelStore.setGate(ROOT_A, { locked: false, reason: null })
    const el = await render(<IdeGateBadge />)
    const badge = el.querySelector('[data-testid="ide-panel-gate"]')!
    expect(visibleText(badge).length).toBeLessThanOrEqual(6)
    await unmount()
  })

  it('R5-C cause 不常驻（改前红：CauseText 常驻渲染）：灯牌文本不含 cause 串；信息不丢对照格（data-cause 承载，改前即绿）', async () => {
    idePanelStore.addRoot(ROOT_A)
    lockAllRoots()
    const el = await render(<IdeGateBadge />)
    const badge = el.querySelector('[data-testid="ide-panel-gate"]')!
    // 红侧：常驻文本不含 cause（改前常驻渲染 → 红）
    expect(visibleText(badge)).not.toContain('awaiting_human-long-cause')
    // 绿保持：信息不丢——语义属性承载（改前即绿，防「信息被删」的对照格）
    expect(badge.getAttribute('data-cause')).toContain('GN-004:awaiting_human-long-cause')
    await unmount()
  })

  it('R5-D activeRoot 优先：多 root 混合锁态 → 恰 1 灯牌反映 activeRoot 锁态', async () => {
    idePanelStore.addRoot(ROOT_A)
    idePanelStore.addRoot(ROOT_B)
    lockAllRoots()
    idePanelStore.setGate(ROOT_B, { locked: false, reason: null })
    idePanelStore.setActiveRoot(ROOT_B)
    const el = await render(<IdeGateBadge />)
    const badges = el.querySelectorAll('[data-testid="ide-panel-gate"]')
    expect(badges).toHaveLength(1)
    expect(badges[0].getAttribute('data-locked')).toBe('false')
    expect(badges[0].getAttribute('data-root')).toBe(ROOT_B)
    await unmount()
  })

  it('R5-E 未挂载态（改前红：gateNoRoot 长文案）：恰 1 个未知节点 + 常驻文本 ≤6 字符', async () => {
    const el = await render(<IdeGateBadge />)
    const unknown = el.querySelector('[data-testid="ide-panel-gate-unknown"]')!
    expect(unknown).not.toBeNull()
    expect(el.querySelectorAll('[data-testid="ide-panel-gate-unknown"]')).toHaveLength(1)
    expect(visibleText(unknown).length).toBeLessThanOrEqual(6)
    await unmount()
  })
})

describe('F21-R5 编辑器锁定 tag 去文字化（IdeEditorPane）', () => {
  it('R5-F（改前红：文字 tag「agent 运行中」/i18n key 长串）：LockTag icon-only——常驻文本为空', async () => {
    const el = await render(<IdeEditorPane file={null} gateLocked reveal={null} />)
    await flushAsync()
    const tag = el.querySelector('[data-testid="ide-panel-editor-locked"]')!
    expect(tag).not.toBeNull()
    expect(visibleText(tag)).toBe('')
    // 信息不丢对照格：title 承载语义（改前即绿）
    expect((tag.getAttribute('title') ?? '').length).toBeGreaterThan(0)
    await unmount()
  })
})
