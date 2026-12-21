/**
 * F21-E1 —— IDE 编辑器 markdown 预览/原始切换 对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261005_模块8_E1markdown渲染与开关.md（模块8-20261005-01）。
 * 口径：CP2 定稿（2026-10-05）——默认预览态 + 明显按钮切回 Monaco 原始态；
 * 开关状态持久 idePanelStore（纯 UI 态，不入 public 契约）。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/f21/e1/impl/red_module8.txt）——改前 IdeEditorPane 无预览分支
 * （:283-299 仅 error/EditorBody/empty 三分支）、无切换按钮、store 无 markdownPreview
 * 字段、monacoLoader 无 markdown 语言注册；修复后转 GREEN（green_module8.txt）。
 * 测试 import 面只用既有导出（新 API 经可选链/未定义容忍访问）⇒ 改前 collect 不炸，
 * 红全部来自「机制缺位」行为断言（非测试基建缺陷）——红可归因。
 *
 * 注入设计（手法库 #5 契约驱动 stub + #7 变因对照）：
 * - stub MarkdownPreview 仅编码注入契约（{content:string} → 渲染标记 + content 透传），
 *   不镜像实现；monaco editor.api 最小桩（e12Zoom 同款 + languages 面——loader 注册步消费）；
 * - 探头：DOM 公开面（data-testid：preview 容器 / 切换按钮 / EditorBody）+ store 字段；
 * - 基线：非 .md 文件 / 未注入组件 → 改前即绿（Monaco 态照常——向后兼容对照格），
 *   证明预览态之红来自「预览机制缺位」而非测试基建缺陷；
 * - 触发确定性：jsdom 原生 .click()（结构性，非概率）。
 *
 * 窗口标定：flushAsync(6) = mount→render→effect→loadMonaco(mock 即 resolve)→
 * then 链微任务 ≈3 轮 × 2 安全系数（e48 同源标定法）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { idePanelStore, resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'
import { loadMonaco, __setMonacoReloadHookForTest } from '../monacoLoader'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- monaco 模块边界 mock（最小桩——不镜像实现；e12Zoom 同款 + languages 面） ----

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
    // 真实 _.contribution.js registerLanguage 消费面（0.56 API；调研 P-C 静态证据）——
    // mock 导出面必须完整（AGENTS.md §4.8），缺项 = 器械假红（首跑实证）。
    onLanguageEncountered: () => undefined,
    getEncodedLanguageId: () => 1
  }
}))

vi.mock('../monacoEditorWorker?worker&inline', () => ({
  default: class FakeWorker {}
}))

// ---- fixtures ----

const MD_FILE: IdePanelFileView = {
  path: 'D:/ws21/readme.md',
  content: '# Title\n\n**bold** text\n\n```mermaid\ngraph TD\n  A --> B\n```\n',
  hash: 'hash-md',
  mtimeMs: 1,
  size: 1
}

const TS_FILE: IdePanelFileView = { path: 'D:/ws21/main.ts', content: 'const x = 1', hash: 'hash-ts', mtimeMs: 1, size: 1 }

/** 契约驱动 stub：编码注入契约（{content} → 渲染标记 + content 透传），非镜像实现。 */
const StubPreview = ({ content }: { content: string }) => (
  <div data-testid="e1-stub-preview" data-stub-content={content} />
)

function injectHostDeps(withPreview: boolean): void {
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined },
    // 改前 IdePanelHostDeps 无此字段（TS 层面多余属性；vitest/esbuild 不做类型检查，
    // 运行时整体存入 deps——改后类型补齐即合规。红先证依赖此运行时行为）。
    MarkdownPreview: withPreview ? StubPreview : undefined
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

afterEach(() => {
  vi.useRealTimers()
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

/** 微任务链 flush（loadMonaco mock 即 resolve；标定见文件头）。 */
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

// ---------------------------------------------------------------------------

describe('E1-R1：.md 文件默认预览态（改前红：无预览分支）', () => {
  it('注入在场 + .md 文件 → 预览容器渲染 stub（content 透传）且 EditorBody 不挂载', async () => {
    const el = await mount(<IdeEditorPane file={MD_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    // 器械自检：编辑器面容器在场（观测动作确实发生）
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()
    // 改前红①：预览容器不存在
    expect(previewBody(el), '改前红：IdeEditorPane 无预览分支 → 预览容器永不在场').not.toBeNull()
    // 改前红②：stub 未渲染（content 契约透传）
    const stub = el.querySelector('[data-testid="e1-stub-preview"]')
    expect(stub, '改前红：注入组件不被消费').not.toBeNull()
    expect(stub!.getAttribute('data-stub-content')).toBe(MD_FILE.content)
    // 预览态下 Monaco 容器不占位
    expect(editorBody(el), '预览态 EditorBody 不挂载').toBeNull()
    await unmount()
  })

  it('store.markdownPreview 默认 true（改前红：字段 undefined）；setter 翻转生效', async () => {
    // store 实例直读（非 hook——测试体直调 hook = Invalid hook call 器械红，首跑实证）
    // 改前红：state 无 markdownPreview 字段 → undefined !== true
    expect(idePanelStore.getState().markdownPreview).toBe(true)
    const setter = (idePanelStore as unknown as { setMarkdownPreview?: (v: boolean) => void }).setMarkdownPreview
    expect(setter, '改前红：setMarkdownPreview 不存在').toBeTypeOf('function')
    // 直接经实例调用（解构调用丢 this——首跑实证器械红）
    ;(idePanelStore as unknown as { setMarkdownPreview(v: boolean): void }).setMarkdownPreview(false)
    expect(idePanelStore.getState().markdownPreview).toBe(false)
    ;(idePanelStore as unknown as { setMarkdownPreview(v: boolean): void }).setMarkdownPreview(true)
    expect(idePanelStore.getState().markdownPreview).toBe(true)
  })
})

describe('E1-R2：切换按钮（改前红：工具栏无此按钮）', () => {
  it('按钮在场且 data-preview=true；点击 → 原始态（EditorBody 挂载 + 预览卸载）；再点 → 回预览态', async () => {
    const el = await mount(<IdeEditorPane file={MD_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    const btn = toggleBtn(el)
    // 改前红：切换按钮不存在
    expect(btn, '改前红：工具栏无预览/原始切换按钮').not.toBeNull()
    expect(btn!.getAttribute('data-preview')).toBe('true')

    await act(async () => {
      btn!.click()
    })
    await flushAsync()
    expect(toggleBtn(el)!.getAttribute('data-preview'), '切换后 data-preview=false').toBe('false')
    expect(editorBody(el), '原始态 EditorBody 挂载').not.toBeNull()
    expect(previewBody(el), '原始态预览卸载').toBeNull()

    await act(async () => {
      toggleBtn(el)!.click()
    })
    await flushAsync()
    expect(toggleBtn(el)!.getAttribute('data-preview'), '再点回预览态').toBe('true')
    expect(previewBody(el), '预览容器恢复').not.toBeNull()
    expect(editorBody(el), 'EditorBody 再卸载').toBeNull()
    await unmount()
  })
})

describe('E1-R3：开关状态持久（改前红：无状态承载）', () => {
  it('切到原始态 → unmount → 重 mount → 仍原始态（store 单例承载，面板重开可复现）', async () => {
    const el = await mount(<IdeEditorPane file={MD_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    await act(async () => {
      toggleBtn(el)!.click()
    })
    await flushAsync()
    expect(editorBody(el)).not.toBeNull()
    await unmount()

    // 重挂载（无 resetForTest——store 单例存活即「重开面板」语义）
    const el2 = await mount(<IdeEditorPane file={MD_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    // 改前红：改前按钮不存在（前置 it 已红）；机制在场后本格锚定持久语义
    expect(toggleBtn(el2)!.getAttribute('data-preview'), '重开后保持原始态').toBe('false')
    expect(editorBody(el2), '重开后仍 Monaco 源码态').not.toBeNull()
    expect(previewBody(el2)).toBeNull()
    await unmount()
  })
})

describe('E1-C1 对照格：非 .md 文件（改前即绿——向后兼容基线）', () => {
  it('.ts 文件 → 按钮不渲染 + EditorBody 挂载（即便 store.markdownPreview=true）', async () => {
    const el = await mount(<IdeEditorPane file={TS_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()
    expect(toggleBtn(el), '非 markdown 文件无切换入口').toBeNull()
    expect(editorBody(el), 'Monaco 源码态照常').not.toBeNull()
    expect(previewBody(el)).toBeNull()
    await unmount()
  })

  it('空文件（file=null）→ 无按钮、空态照常（预览机制不侵入空态）', async () => {
    const el = await mount(<IdeEditorPane file={null} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(toggleBtn(el)).toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-editor-empty"]')).not.toBeNull()
    await unmount()
  })
})

describe('E1-C2 对照格：未注入 MarkdownPreview（改前即绿——降级兼容基线）', () => {
  it('deps 无 MarkdownPreview → .md 文件仍 Monaco 源码态、无按钮（旧挂点/旧 dist 兼容）', async () => {
    injectHostDeps(false)
    const el = await mount(<IdeEditorPane file={MD_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()
    expect(toggleBtn(el), '未注入 → 无切换入口').toBeNull()
    expect(editorBody(el), '未注入 → Monaco 态照常（向后兼容）').not.toBeNull()
    await unmount()
  })
})

describe('E1-R4：monacoLoader markdown-only 语言注册（改前红：无注册步）', () => {
  // doMock + resetModules 逐测试重注册（monacoLoader.test.ts 纪律：mock 工厂成功结果
  // 跨 resetModules 缓存——不可用顶层 mock 开关复用）。
  const probe = vi.hoisted(() => ({ registerLoaded: false }))

  afterEach(() => {
    __setMonacoReloadHookForTest(null)
  })

  it('loadMonaco 成功后 register.js 被加载（副作用注册）', async () => {
    probe.registerLoaded = false
    vi.resetModules()
    vi.doMock('monaco-editor/languages/definitions/markdown/register.js', () => {
      probe.registerLoaded = true
      return {}
    })
    const { loadMonaco: freshLoad } = await import('../monacoLoader')
    await freshLoad()
    // 改前红：loader 无注册步 → register.js 永不加载
    expect(probe.registerLoaded, '改前红：monacoLoader 不 import markdown register.js').toBe(true)
  })

  it('幂等：languages 已含 markdown → register.js 不再加载', async () => {
    probe.registerLoaded = false
    vi.resetModules()
    vi.doMock('monaco-editor/editor/editor.api.js', () => ({
      editor: { create: () => ({}), createModel: () => ({ dispose() {} }), setTheme: () => {} },
      KeyMod: { CtrlCmd: 0 },
      KeyCode: { KeyS: 0 },
      Range: class {},
      languages: { getLanguages: () => [{ id: 'markdown' }], register: () => undefined, onLanguageEncountered: () => undefined }
    }))
    vi.doMock('monaco-editor/languages/definitions/markdown/register.js', () => {
      probe.registerLoaded = true
      return {}
    })
    const { loadMonaco: freshLoad } = await import('../monacoLoader')
    await freshLoad()
    expect(probe.registerLoaded, '已注册则短路（幂等——防重复注册）').toBe(false)
  })

  it('register.js 加载失败 → monaco 照常 ready（失败关闭降级：高亮缺失不炸加载）', async () => {
    vi.resetModules()
    vi.doMock('monaco-editor/languages/definitions/markdown/register.js', () => {
      throw new Error('[TEST_INJECT] register chunk ENOENT')
    })
    const { loadMonaco: freshLoad, getMonacoLoadState: freshState } = await import('../monacoLoader')
    const monaco = await freshLoad()
    expect(monaco).toBeTruthy()
    expect(freshState().status, 'register 失败不阻断 monaco ready').toBe('ready')
  })
})
