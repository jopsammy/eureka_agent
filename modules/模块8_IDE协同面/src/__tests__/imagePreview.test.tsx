/**
 * 模块8 —— IDE 编辑器「浏览图片」对抗测试（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_IDE浏览图片.md（模块8-20261205-02）。
 * 技术路线：复用 HTML 预览 file:// 路线（webSecurity:false 下 file:// 可加载，已实证）。
 *
 * 红先证（popper-sword-coding）：本文件只 import 既有导出（IdeEditorPane / deps / store），
 * 不 import 新模块 ⇒ 改前 collect 不炸，红全部来自「图片预览机制缺位」行为断言
 * （png 无 img / src 缺失 / 工具栏多按钮 / oversize 落空态），实现后转 GREEN。红可归因。
 *
 * 测试基建复刻 htmlPreview.test.tsx / e1MarkdownPreview.test.tsx：monaco 边界最小桩、
 * initIdePanelHost、mount/flushAsync、data-testid 探头。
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

// ---- monaco 模块边界 mock（最小桩——不镜像实现；htmlPreview 同款） ----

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

const PNG_FILE: IdePanelFileView = {
  path: 'D:/ws21/pic.png',
  content: '\uFFFD\uFFFDbinary',
  hash: 'hash-png-1',
  mtimeMs: 1,
  size: 1024
}

const SVG_FILE: IdePanelFileView = {
  path: 'D:/ws21/icon.svg',
  content: '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
  hash: 'hash-svg-1',
  mtimeMs: 1,
  size: 100
}

/** 大图：oversize:true，content 为空（readFile 2MB 限制）；路径保留即可渲染。 */
const OVERSIZE_PNG: IdePanelFileView = {
  path: 'D:/ws21/big.png',
  content: '',
  hash: 'hash-big',
  mtimeMs: 1,
  size: 5_000_000,
  oversize: true
}

/** 含空格 / 中文 / 反斜杠的路径——验证 toFileUrl 逐段编码。 */
const ENCODED_PATH_PNG: IdePanelFileView = {
  path: 'D:\\ws21\\中文 目录\\a b.png',
  content: '',
  hash: 'hash-enc',
  mtimeMs: 1,
  size: 10
}

const TS_FILE: IdePanelFileView = { path: 'D:/ws21/main.ts', content: 'const x = 1', hash: 'hash-ts', mtimeMs: 1, size: 1 }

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

afterEach(() => {
  vi.useRealTimers()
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

async function rerender(node: ReactElement): Promise<void> {
  await act(async () => {
    root!.render(node)
  })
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

const imageBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-image-preview-body"]')
const imageEl = (el: HTMLElement) => el.querySelector<HTMLImageElement>('[data-testid="ide-panel-image-preview"]')
const imageError = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-image-preview-error"]')
const editorBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-body"]')
const toggleBtn = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-preview-toggle"]')
const quoteBtn = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-quote-selection"]')
const saveBtn = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-save"]')

// ---------------------------------------------------------------------------

describe('IMG-R1：png → 直接渲染 img（改前红：无图片分支）', () => {
  it('img 在场；src=file:///D:/ws21/pic.png；Monaco 不挂载；无 toggle/quote/save', async () => {
    const el = await mount(<IdeEditorPane file={PNG_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()

    expect(el.querySelector('[data-testid="ide-panel-editor"]'), '器械自检：编辑器面容器在场').not.toBeNull()

    const img = imageEl(el)
    expect(img, '改前红：png 无图片预览分支').not.toBeNull()
    expect(imageBody(el), '图片体容器在场').not.toBeNull()
    expect(img!.getAttribute('src')).toBe('file:///D:/ws21/pic.png')
    expect(img!.getAttribute('alt')).toBe('pic.png')

    expect(editorBody(el), '图片态 Monaco 不挂载').toBeNull()
    expect(toggleBtn(el), '图片无预览/原始切换').toBeNull()
    expect(quoteBtn(el), '图片无引用按钮').toBeNull()
    expect(saveBtn(el), '图片无保存按钮').toBeNull()
    await unmount()
  })
})

describe('IMG-R2：oversize 大图仍渲染（改前红：落「文件过大」空态）', () => {
  it('oversize:true + content:"" → 渲染 img（不是空态）', async () => {
    const el = await mount(<IdeEditorPane file={OVERSIZE_PNG} gateLocked={false} reveal={null} />)
    await flushAsync()

    expect(imageEl(el), '大图也应渲染 img（oversize 只约束文本 readFile）').not.toBeNull()
    expect(imageEl(el)!.getAttribute('src')).toBe('file:///D:/ws21/big.png')
    expect(el.querySelector('[data-testid="ide-panel-editor-empty"]'), '不得落「文件过大」空态').toBeNull()
    expect(editorBody(el)).toBeNull()
    // oversize tag 对图片不显示：工具栏内不得出现 oversize 文案 key（i18n 空资源时 t() 回退为 key 原文）。
    const toolbar = el.querySelector('[data-testid="ide-panel-editor-toolbar"]')
    expect(toolbar, '工具栏在场').not.toBeNull()
    expect(toolbar!.textContent ?? '', '图片工具栏不显示 oversize tag').not.toContain('agent.idePanel.editorOversize')
    await unmount()
  })
})

describe('IMG-R3：svg → 渲染 img', () => {
  it('.svg 文件 → img 在场，src 为 file://', async () => {
    const el = await mount(<IdeEditorPane file={SVG_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(imageEl(el)).not.toBeNull()
    expect(imageEl(el)!.getAttribute('src')).toBe('file:///D:/ws21/icon.svg')
    expect(editorBody(el)).toBeNull()
    await unmount()
  })
})

describe('IMG-R4：路径编码（反斜杠 / 空格 / 中文）', () => {
  it('Windows 路径 → file:///D:/ws21/%.../a%20b.png（盘符不编码）', async () => {
    const el = await mount(<IdeEditorPane file={ENCODED_PATH_PNG} gateLocked={false} reveal={null} />)
    await flushAsync()
    const src = imageEl(el)!.getAttribute('src')
    expect(src).toBe('file:///D:/ws21/%E4%B8%AD%E6%96%87%20%E7%9B%AE%E5%BD%95/a%20b.png')
    await unmount()
  })
})

describe('IMG-R5：img error → 中文降级提示（不白屏）', () => {
  it('触发 error 事件 → 错误提示出现', async () => {
    const el = await mount(<IdeEditorPane file={PNG_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()

    const img = imageEl(el)!
    expect(img).not.toBeNull()
    await act(async () => {
      img.dispatchEvent(new Event('error'))
    })
    await flushAsync()

    expect(imageError(el), 'img 加载失败应渲染降级提示').not.toBeNull()
    expect(imageEl(el), '错误态 img 卸载').toBeNull()
    await unmount()
  })
})

describe('IMG-R6：hash 变化 → img 重挂载（key 语义）', () => {
  it('同路径 hash 变化 → 旧 img DOM 节点被替换', async () => {
    const el = await mount(<IdeEditorPane file={PNG_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    const first = imageEl(el)
    expect(first).not.toBeNull()

    await rerender(<IdeEditorPane file={{ ...PNG_FILE, hash: 'hash-png-2' }} gateLocked={false} reveal={null} />)
    await flushAsync()

    const second = imageEl(el)
    expect(second, 'hash 变化后 img 仍应存在').not.toBeNull()
    expect(second, 'hash 变化应触发 img 重挂载（DOM 节点替换）').not.toBe(first)
    await unmount()
  })
})

describe('IMG-C1 对照格：非图片文件不误触（改前即绿——向后兼容基线）', () => {
  it('.ts 文件 → 无 img、Monaco 照常', async () => {
    const el = await mount(<IdeEditorPane file={TS_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()
    expect(imageEl(el), '非图片不应出现 img').toBeNull()
    expect(imageBody(el), '非图片无图片体').toBeNull()
    expect(editorBody(el), 'Monaco 源码态照常').not.toBeNull()
    await unmount()
  })

  it('空文件（file=null）→ 无 img，空态照常', async () => {
    const el = await mount(<IdeEditorPane file={null} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(imageEl(el)).toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-editor-empty"]')).not.toBeNull()
    await unmount()
  })
})
