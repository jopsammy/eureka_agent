/**
 * 模块8 —— IdeEditorPane 的 Marp 分支接线（通道 A）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 说明：MarpPreview 真实渲染由 marpPreview.test.tsx（真实 marp-core）覆盖；本文件聚焦
 * IdeEditorPane 的类型分派 / 默认预览 / toggle 回源码 / store 字段。为隔离重依赖，
 * `../MarpPreview` 以契约 stub 替换（只编码 {file.path} 透传，不镜像实现）。
 *
 * 红先证：改前无 Marp 分支 / 无 marpPreview 字段 / toggle 不认 Marp ⇒ 行为断言 RED。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { idePanelStore, resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// Marp 预览组件 stub（契约：{file.path} 透传 → data-path）。
vi.mock('../MarpPreview', async () => {
  const React = await import('react')
  return {
    MarpPreview: (props: { file: { path: string } }) =>
      React.createElement('div', { 'data-testid': 'stub-marp', 'data-path': props.file.path })
  }
})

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

const MARP_BY_PATH: IdePanelFileView = {
  path: 'D:/ws/slides/deck.marp.md',
  content: '# Slide 1\n\n---\n\n# Slide 2',
  hash: 'hash-marp-path',
  mtimeMs: 1,
  size: 10
}

const MARP_BY_FRONTMATTER: IdePanelFileView = {
  path: 'D:/ws/slides/deck.md',
  content: '---\nmarp: true\n---\n\n# Slide 1',
  hash: 'hash-marp-fm',
  mtimeMs: 1,
  size: 10
}

const PLAIN_MD: IdePanelFileView = {
  path: 'D:/ws/slides/readme.md',
  content: '# Plain markdown',
  hash: 'hash-md',
  mtimeMs: 1,
  size: 10
}

const OVERSIZE_MARP: IdePanelFileView = {
  path: 'D:/ws/slides/huge.marp.md',
  content: '',
  hash: 'hash-huge',
  mtimeMs: 1,
  size: 3_000_000,
  oversize: true
}

const StubMarkdown = ({ content }: { content: string }) => (
  <div data-testid="stub-markdown" data-stub-content={content} />
)

function injectHostDeps(withMarkdown: boolean): void {
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined },
    MarkdownPreview: withMarkdown ? StubMarkdown : undefined
  } as Parameters<typeof initIdePanelHost>[0])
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
  injectHostDeps(true)
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: React.ReactElement): Promise<HTMLElement> {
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

const marpStub = (el: HTMLElement) => el.querySelector('[data-testid="stub-marp"]')
const markdownStub = (el: HTMLElement) => el.querySelector('[data-testid="stub-markdown"]')
const editorBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-body"]')
const toggleBtn = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-preview-toggle"]')

describe('MEP-R1：.marp.md 默认预览（改前红：无 Marp 分支）', () => {
  it('默认渲染 MarpPreview；Monaco 不挂载；切换按钮 data-preview=true', async () => {
    const el = await mount(<IdeEditorPane file={MARP_BY_PATH} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(el.querySelector('[data-testid="ide-panel-editor"]'), '器械自检：编辑器面在场').not.toBeNull()
    expect(marpStub(el), '改前红：.marp.md 无 Marp 预览分支').not.toBeNull()
    expect(marpStub(el)!.getAttribute('data-path')).toBe(MARP_BY_PATH.path)
    expect(editorBody(el), 'Marp 预览态 Monaco 不挂载').toBeNull()
    expect(toggleBtn(el)!.getAttribute('data-preview')).toBe('true')
    await unmount()
  })

  it('toggle → 源码态（Monaco 挂载、Marp 卸载）；再 toggle → 回预览', async () => {
    const el = await mount(<IdeEditorPane file={MARP_BY_PATH} gateLocked={false} reveal={null} />)
    await flushAsync()

    await act(async () => toggleBtn(el)!.click())
    await flushAsync()
    expect(toggleBtn(el)!.getAttribute('data-preview'), '源码态 data-preview=false').toBe('false')
    expect(editorBody(el), '源码态 Monaco 挂载').not.toBeNull()
    expect(marpStub(el), '源码态 Marp 卸载').toBeNull()

    await act(async () => toggleBtn(el)!.click())
    await flushAsync()
    expect(toggleBtn(el)!.getAttribute('data-preview'), '再切回预览').toBe('true')
    expect(marpStub(el), 'Marp 预览恢复').not.toBeNull()
    expect(editorBody(el), 'Monaco 再卸载').toBeNull()
    await unmount()
  })
})

describe('MEP-R2：front-matter marp:true 同样默认预览', () => {
  it('.md + marp:true → MarpPreview（不是普通 markdown 预览）', async () => {
    const el = await mount(<IdeEditorPane file={MARP_BY_FRONTMATTER} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(marpStub(el), 'front-matter marp:true 应走 Marp 分支').not.toBeNull()
    expect(markdownStub(el), '不应落入普通 markdown 分支').toBeNull()
    expect(editorBody(el)).toBeNull()
    await unmount()
  })
})

describe('MEP-R3：store.marpPreview 状态承载', () => {
  it('默认 true；setMarpPreview 翻转；reset 复位 true', async () => {
    expect(idePanelStore.getState().marpPreview).toBe(true)
    const setter = (idePanelStore as unknown as { setMarpPreview?: (v: boolean) => void }).setMarpPreview
    expect(setter, '改前红：setMarpPreview 不存在').toBeTypeOf('function')
    ;(idePanelStore as unknown as { setMarpPreview(v: boolean): void }).setMarpPreview(false)
    expect(idePanelStore.getState().marpPreview).toBe(false)
    ;(idePanelStore as unknown as { setMarpPreview(v: boolean): void }).setMarpPreview(true)
    expect(idePanelStore.getState().marpPreview).toBe(true)
    resetIdePanelStoreForTest()
    expect(idePanelStore.getState().marpPreview, 'reset 后默认 true').toBe(true)
  })
})

describe('MEP-C1 对照格：普通 .md 不受影响', () => {
  it('普通 .md → markdown 预览（非 Marp）；无 Marp stub', async () => {
    const el = await mount(<IdeEditorPane file={PLAIN_MD} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(marpStub(el), '普通 .md 不应出现 Marp 分支').toBeNull()
    expect(markdownStub(el), '普通 .md 走注入的 markdown 预览').not.toBeNull()
    expect(editorBody(el)).toBeNull()
    await unmount()
  })
})

describe('MEP-C2 对照格：oversize marp 不预览', () => {
  it('oversize .marp.md → 无 Marp 预览、降级空态', async () => {
    const el = await mount(<IdeEditorPane file={OVERSIZE_MARP} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(marpStub(el), 'oversize 不渲染 Marp').toBeNull()
    expect(toggleBtn(el), 'oversize 无预览入口').toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-editor-empty"]'), '降级空态').not.toBeNull()
    await unmount()
  })
})
