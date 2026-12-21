/**
 * SOFT-2 回归（GN-004 复核）：oversize PDF 应显示「文件过大」空态，而非渲染 PdfViewer。
 *
 * 背景：FILE_TOO_LARGE 走 openFile({oversize:true})，但 IdeEditorPane 的 pdf 分支未排除
 * oversize → 渲染 PdfViewer（缺 base64 → 「无法加载 PDF（缺少文件数据）」），且 OversizeTag
 * 被 !isPdfFile 抑制 → 文案误导 + 重试无效。修法：pdf 分支加 !file.oversize；OversizeTag
 * 条件去掉 pdf 排除。
 *
 * 红先证：改前 oversize pdf → 渲染 PdfViewer（testid 在场）+ 无 oversize 标签 → 断言 RED；
 * 改后 GREEN。
 */
import i18n from 'i18next'
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// monaco 边界最小桩（同 htmlPreview.test.tsx / e1MarkdownPreview.test.tsx 先例）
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

// 让 IdeEditorPane → PdfViewer → pdfjsLoader 的 worker 入口在 jsdom 下可解析（不构造真实 worker）。
vi.mock('../pdfWorkerEntry?worker&inline', () => ({
  default: class FakePdfWorker {}
}))

const OVERSIZE_PDF: IdePanelFileView = {
  path: 'D:/ws/pdf/giant.pdf',
  content: '',
  hash: '',
  mtimeMs: 0,
  size: 70 * 1024 * 1024,
  oversize: true
}

function injectHostDeps(): void {
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined }
  })
}

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

afterAll(() => {
  resetIdePanelHostForTest()
})

beforeEach(() => {
  resetIdePanelStoreForTest()
  injectHostDeps()
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: ReactElement): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
  })
  return container
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

async function flushAsync(rounds = 6): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

afterEach(async () => {
  await unmount()
})

describe('SOFT-2：oversize PDF 显示「文件过大」空态', () => {
  it('oversize pdf → 有 oversize 标签、不渲染 PdfViewer、显示 oversize 空态', async () => {
    const el = await mount(<IdeEditorPane file={OVERSIZE_PDF} gateLocked={false} reveal={null} />)
    await flushAsync()

    // 器械自检：编辑器面容器在场
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()

    expect(
      el.querySelector('[data-testid="ide-panel-pdf-viewer"]'),
      'oversize pdf 不应渲染 PdfViewer（缺 base64 会误导为「无法加载」）'
    ).toBeNull()
    expect(
      el.querySelector('[data-testid="ide-panel-editor-oversize-tag"]'),
      'oversize pdf 应显示 oversize 标签'
    ).not.toBeNull()
    expect(
      el.querySelector('[data-testid="ide-panel-editor-empty"]'),
      'oversize pdf 应落 oversize 空态'
    ).not.toBeNull()
  })
})
