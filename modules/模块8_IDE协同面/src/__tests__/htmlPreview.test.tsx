/**
 * 模块8 —— IDE 编辑器 HTML 预览 对抗测试（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_HTML预览.md（模块8-20261205-01）。
 * 口径（人类裁决 2026-12-05）：①内容源 = 磁盘 file:// 绝对路径（仅已保存内容）；
 * ②打开 .html/.htm 默认渲染预览，工具栏可切回 Monaco 源码态；③允许脚本但沙箱隔离。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED——改前 IdeEditorPane 预览分支
 * 仅认 `.md`（/\.(md|markdown)$/i）+ 注入 MarkdownPreview，store 无 htmlPreview 字段，
 * 无 html iframe 渲染。测试 import 面只用既有导出 ⇒ 改前 collect 不炸，红全部来自
 * 「HTML 预览机制缺位」行为断言（.html 默认态无 iframe / 无切换按钮 / store 字段 undefined），
 * 改后转 GREEN。红可归因，非测试基建缺陷。
 *
 * 测试基建复刻 e1MarkdownPreview.test.tsx：monaco 边界最小桩（不镜像实现）、
 * initIdePanelHost、mount/flushAsync、data-testid 探头。
 * 关键：本文件注入**不含** MarkdownPreview——证明 HTML 预览不依赖 markdown 注入组件。
 */
import i18n from 'i18next'
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { idePanelStore, resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- monaco 模块边界 mock（最小桩——不镜像实现；e1MarkdownPreview 同款） ----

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

const HTML_FILE: IdePanelFileView = {
  path: 'D:/ws21/page.html',
  content: '<h1>Hello</h1><script>window.__x = 1</script>',
  hash: 'hash-html-1',
  mtimeMs: 1,
  size: 10
}

const HTM_FILE: IdePanelFileView = {
  path: 'D:/ws21/page.htm',
  content: '<h1>Hello htm</h1>',
  hash: 'hash-htm-1',
  mtimeMs: 1,
  size: 10
}

const TS_FILE: IdePanelFileView = { path: 'D:/ws21/main.ts', content: 'const x = 1', hash: 'hash-ts', mtimeMs: 1, size: 1 }

const OVERSIZE_HTML: IdePanelFileView = {
  path: 'D:/ws21/big.html',
  content: '',
  hash: 'hash-big',
  mtimeMs: 1,
  size: 3_000_000,
  oversize: true
}

/** 注入 host deps——**不注入** MarkdownPreview（HTML 预览不依赖注入组件）。 */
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

/** 微任务链 flush（monaco mock 即 resolve；e1 同款标定）。 */
async function flushAsync(rounds = 6): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

const previewBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-preview"]')
const editorBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-body"]')
const toggleBtn = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-preview-toggle"]')
const htmlFrame = (el: HTMLElement) => el.querySelector<HTMLIFrameElement>('[data-testid="ide-panel-html-preview-frame"]')

// ---------------------------------------------------------------------------

describe('HTML-R1：.html 默认渲染 iframe（改前红：无 HTML 预览分支）', () => {
  it('.html 文件 → iframe 在场；src 为合法 file:// URL；sandbox 含四项且不含 allow-same-origin；Monaco 不挂载', async () => {
    const el = await mount(<IdeEditorPane file={HTML_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()

    // 器械自检：编辑器面容器在场（观测动作确实发生）
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()

    const frame = htmlFrame(el)
    expect(frame, '改前红：.html 无 HTML 预览 iframe').not.toBeNull()
    expect(previewBody(el), '预览容器复用 PreviewBody testid').not.toBeNull()

    // src = file:///D:/ws21/page.html（盘符不编码）
    expect(frame!.getAttribute('src')).toBe('file:///D:/ws21/page.html')

    // sandbox 安全口径：允许脚本/表单/弹窗/模态，但绝不含 allow-same-origin
    const sandbox = frame!.getAttribute('sandbox') ?? ''
    expect(frame!.hasAttribute('sandbox')).toBe(true)
    expect(sandbox).toContain('allow-scripts')
    expect(sandbox).toContain('allow-forms')
    expect(sandbox).toContain('allow-modals')
    expect(sandbox).toContain('allow-popups')
    expect(sandbox, '安全关键：不得含 allow-same-origin（否则沙箱逃逸到宿主/本机文件域）').not.toContain(
      'allow-same-origin'
    )

    // 预览态下 Monaco 源码容器不挂载
    expect(editorBody(el), 'HTML 预览态 EditorBody 不挂载').toBeNull()
    await unmount()
  })
})

describe('HTML-R2：切换按钮（改前红：工具栏无 HTML 预览切换）', () => {
  it('默认 data-preview=true → 点击切源码态（EditorBody 挂载 + iframe 卸载）→ 再点回预览态', async () => {
    const el = await mount(<IdeEditorPane file={HTML_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()

    const btn = toggleBtn(el)
    expect(btn, '改前红：.html 文件无预览/原始切换按钮').not.toBeNull()
    expect(btn!.getAttribute('data-preview')).toBe('true')
    expect(btn!.getAttribute('title')).toBe('查看原始文本')

    await act(async () => {
      btn!.click()
    })
    await flushAsync()
    expect(toggleBtn(el)!.getAttribute('data-preview'), '源码态 data-preview=false').toBe('false')
    expect(editorBody(el), '源码态 EditorBody 挂载').not.toBeNull()
    expect(htmlFrame(el), '源码态 iframe 卸载').toBeNull()

    await act(async () => {
      toggleBtn(el)!.click()
    })
    await flushAsync()
    expect(toggleBtn(el)!.getAttribute('data-preview'), '再点回预览态').toBe('true')
    expect(htmlFrame(el), '预览 iframe 恢复').not.toBeNull()
    expect(editorBody(el), 'EditorBody 再卸载').toBeNull()
    await unmount()
  })
})

describe('HTML-R3：store.htmlPreview 状态承载（改前红：字段 undefined）', () => {
  it('默认 true；setHtmlPreview 翻转生效；reset 复位 true', async () => {
    // 改前红：state 无 htmlPreview 字段 → undefined !== true
    expect(idePanelStore.getState().htmlPreview).toBe(true)
    const setter = (idePanelStore as unknown as { setHtmlPreview?: (v: boolean) => void }).setHtmlPreview
    expect(setter, '改前红：setHtmlPreview 不存在').toBeTypeOf('function')
    ;(idePanelStore as unknown as { setHtmlPreview(v: boolean): void }).setHtmlPreview(false)
    expect(idePanelStore.getState().htmlPreview).toBe(false)
    ;(idePanelStore as unknown as { setHtmlPreview(v: boolean): void }).setHtmlPreview(true)
    expect(idePanelStore.getState().htmlPreview).toBe(true)
    // reset 默认应为 true
    resetIdePanelStoreForTest()
    expect(idePanelStore.getState().htmlPreview, 'reset 后 htmlPreview 默认 true').toBe(true)
  })
})

describe('HTML-R4：.htm 同样识别', () => {
  it('.htm 文件 → iframe 在场（默认预览）', async () => {
    const el = await mount(<IdeEditorPane file={HTM_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    const frame = htmlFrame(el)
    expect(frame, '.htm 应识别为 HTML 预览').not.toBeNull()
    expect(frame!.getAttribute('src')).toBe('file:///D:/ws21/page.htm')
    expect(editorBody(el)).toBeNull()
    await unmount()
  })
})

describe('HTML-C1 对照格：非 html 文件不误触 HTML 分支', () => {
  it('.ts 文件 → 无 html iframe、无切换按钮、Monaco 照常', async () => {
    const el = await mount(<IdeEditorPane file={TS_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()
    expect(htmlFrame(el), '非 html 不应出现 html iframe').toBeNull()
    expect(toggleBtn(el), '非 html 无预览切换入口').toBeNull()
    expect(editorBody(el), 'Monaco 源码态照常').not.toBeNull()
    await unmount()
  })
})

describe('HTML-C2 对照格：oversize html 不预览', () => {
  it('oversize .html → 无 iframe（降级空态，不加载巨型文件）', async () => {
    const el = await mount(<IdeEditorPane file={OVERSIZE_HTML} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(htmlFrame(el), 'oversize 文件不应渲染 iframe').toBeNull()
    expect(toggleBtn(el), 'oversize 无预览入口').toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-editor-empty"]'), 'oversize 降级空态').not.toBeNull()
    await unmount()
  })
})

describe('HTML-R5：file.hash 变化 → iframe 重挂载（key 语义）', () => {
  it('同路径 hash 变化 → 旧 iframe DOM 节点被替换（保存后重载）', async () => {
    const el = await mount(<IdeEditorPane file={HTML_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    const first = htmlFrame(el)
    expect(first).not.toBeNull()

    // 内容保存回写：同 path、hash 变化
    await rerender(
      <IdeEditorPane file={{ ...HTML_FILE, hash: 'hash-html-2', content: '<h1>Changed</h1>' }} gateLocked={false} reveal={null} />
    )
    await flushAsync()
    const second = htmlFrame(el)
    expect(second, 'hash 变化后 iframe 仍应存在').not.toBeNull()
    // key 变化 → React 卸载旧节点、挂载新节点 → DOM 节点身份变化
    expect(second, 'hash 变化应触发 iframe 重挂载（DOM 节点替换）').not.toBe(first)
    await unmount()
  })
})
