/**
 * 模块8 · 资源树「文件类型图标」增强（通道 A）。
 *
 * 变更文档：.trae/documents/20261205_模块8_资源树文件类型图标.md（模块8-20261205-01）。
 *
 * 需求：资源树文件节点在文件名前方渲染一个按后缀区分的 icon（颜色/形状不同），
 * 使人类一眼分辨代码/样式/数据/图片/配置/文档等性质；目录节点不渲染类型图标。
 *
 * 红先证（先写测试、实现前跑 RED）：改前 IdeFileTree.treeNodesToDataNodes 的 NodeTitle
 * 只有 NodeAffectedDot → NodeName → RefButton，无任何图标元素 ⇒ 本测试对改前实现
 * 在「每个文件节点恰好一个图标」断言处 RED（找不到 [data-testid="ide-panel-tree-file-icon"]）。
 *
 * 注入设计：复用 e48LoadOnExpand.test.tsx 的 mount harness（window.api.idePanel.listTree
 * 契约 mock + createRoot + act + flushAsync 微任务轮推进）；fixture 覆盖 code/style/data/
 * markdown/image/shell/archive/未知扩展/无扩展名 + 一个目录（目录无图标对照格）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { resolveFileTypeIcon } from '../fileTreeIcons'
import { IdeFileTree } from '../IdeFileTree'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 契约表 fixture（树侧节点 key 恒为磁盘正斜杠形态） ----

const WS = 'D:/wsft'
const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

/** 被测文件清单（并列于同一 root；覆盖全部目标分类 + 未知后缀 + 无扩展名）。 */
const FILES = [
  'a.ts', // code
  'b.css', // style
  'c.json', // data
  'd.md', // markdown
  'e.png', // image
  'f.ps1', // shell
  'g.zip', // archive
  'h.unknownext', // fallback
  'LICENSE' // fallback（无扩展名）
]

/** 期望 kind（与需求分类表一致）。 */
const EXPECTED_KIND: Record<string, string> = {
  'a.ts': 'code',
  'b.css': 'style',
  'c.json': 'data',
  'd.md': 'markdown',
  'e.png': 'image',
  'f.ps1': 'shell',
  'g.zip': 'archive',
  'h.unknownext': 'file',
  LICENSE: 'file'
}

/** 磁盘真相表（root 直接子项：全部被测文件 + 一个目录对照格）。 */
const TABLE: Record<string, IdePanelTreeNode[]> = {
  [WS]: [...FILES.map((name) => FILE(`${WS}/${name}`)), DIR(`${WS}/sub`)]
}

function treeFor(root: string, depth: number): IdePanelTreeNode[] {
  const kids = TABLE[root] ?? []
  if (depth <= 1) return kids.map((k) => (k.type === 'directory' ? { ...k, children: [] } : { ...k }))
  return kids.map((k) => (k.type === 'directory' ? { ...k, children: treeFor(k.path, depth - 1) } : { ...k }))
}

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => ({ tree: treeFor(root, depth ?? 3) }),
      readFile: async (path: string) => ({ content: `content:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `hash:${path}` }),
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: [], baseline: null }),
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
  installApiMock()
})

afterEach(() => {
  vi.useRealTimers()
})

const FILE_ICON_SELECTOR = '[data-testid="ide-panel-tree-file-icon"]'

let container: HTMLDivElement
let root: Root | null = null

async function mountTree(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeFileTree roots={[WS]} />)
  })
  for (let i = 0; i < 12; i += 1) {
    await act(async () => { await Promise.resolve() })
  }
  return container
}

async function unmount(): Promise<void> {
  await act(async () => { root?.unmount() })
  container.remove()
}

function titleOf(el: HTMLElement, path: string): HTMLElement {
  const title = el.querySelector(`[data-path="${path}"]`) as HTMLElement | null
  expect(title, `前置器械自检：节点 ${path} 应已渲染`).not.toBeNull()
  return title!
}

function nameNodeOf(title: HTMLElement, fileName: string): HTMLElement {
  const span = Array.from(title.querySelectorAll('span')).find((s) => s.textContent === fileName)
  expect(span, `前置器械自检：文件名 ${fileName} 的文本节点应在场`).toBeTruthy()
  return span as HTMLElement
}

describe('资源树文件类型图标 · 覆盖与分类', () => {
  it('每个文件节点恰好一个类型图标，且 data-icon-kind 符合后缀分类', async () => {
    const el = await mountTree()

    for (const name of FILES) {
      const title = titleOf(el, `${WS}/${name}`)
      const icons = title.querySelectorAll(FILE_ICON_SELECTOR)
      expect(icons.length, `文件 ${name} 应恰好一个类型图标`).toBe(1)
      const icon = icons[0] as HTMLElement
      expect(icon.getAttribute('data-icon-kind'), `文件 ${name} 的图标分类`).toBe(EXPECTED_KIND[name])
      // data-ext 反映取到的后缀（无扩展名档案为空串）
      expect(icon.hasAttribute('data-ext'), '图标应带 data-ext 观测锚').toBe(true)
    }

    await unmount()
  })

  it('目录节点不渲染类型图标（保持现状）', async () => {
    const el = await mountTree()
    const dirTitle = titleOf(el, `${WS}/sub`)
    expect(dirTitle.querySelector(FILE_ICON_SELECTOR), '目录节点不得有文件类型图标').toBeNull()
    await unmount()
  })

  it('code/style/data/image/markdown/shell/archive 分类互不相同', async () => {
    const el = await mountTree()
    const kinds = ['a.ts', 'b.css', 'c.json', 'e.png', 'd.md', 'f.ps1', 'g.zip'].map((name) => {
      const icon = titleOf(el, `${WS}/${name}`).querySelector(FILE_ICON_SELECTOR) as HTMLElement
      return icon.getAttribute('data-icon-kind')
    })
    expect(new Set(kinds).size, '七类核心分类应彼此不同').toBe(7)
    await unmount()
  })

  it('未知后缀与无扩展名均归为 fallback（kind=file）', async () => {
    const el = await mountTree()
    for (const name of ['h.unknownext', 'LICENSE']) {
      const icon = titleOf(el, `${WS}/${name}`).querySelector(FILE_ICON_SELECTOR) as HTMLElement
      expect(icon.getAttribute('data-icon-kind'), `${name} 应回落 file`).toBe('file')
    }
    await unmount()
  })
})

describe('资源树文件类型图标 · 真实渲染视觉面（颜色/形状互异）', () => {
  // 七类核心对照（markdown 与 doc 共用 FileText 形状属已知，不在本对照内）。
  const CORE = ['a.ts', 'b.css', 'c.json', 'e.png', 'd.md', 'f.ps1', 'g.zip']

  function svgOf(el: HTMLElement, file: string): SVGElement {
    const icon = titleOf(el, `${WS}/${file}`).querySelector(FILE_ICON_SELECTOR) as HTMLElement
    expect(icon, `${file} 图标应在场`).not.toBeNull()
    const svg = icon.querySelector('svg') as SVGElement | null
    expect(svg, `${file} 图标应渲染 <svg>`).not.toBeNull()
    return svg!
  }

  it('七类图标 svg 的实际着色（stroke/color）互异', async () => {
    const el = await mountTree()
    const strokes = CORE.map((file) => {
      const svg = svgOf(el, file)
      // lucide-react 以 stroke={color} 着色；兼容 color 属性 / inline style 形态。
      const stroke =
        svg.getAttribute('stroke') ||
        svg.getAttribute('color') ||
        svg.style.stroke ||
        svg.style.color
      expect(stroke, `${file} 图标应有实色着色（非空）`).toBeTruthy()
      expect(stroke, `${file} 图标着色不应是 currentColor`).not.toBe('currentColor')
      return stroke
    })
    expect(new Set(strokes).size, '七类图标着色应互不相同').toBe(7)
    await unmount()
  })

  it('七类图标 svg 的实际形状（path 数据）互异', async () => {
    const el = await mountTree()
    const shapes = CORE.map((file) => {
      const svg = svgOf(el, file)
      const shape = svg.innerHTML.trim()
      expect(shape.length, `${file} 图标应有形状子元素`).toBeGreaterThan(0)
      return shape
    })
    expect(new Set(shapes).size, '七类图标形状应互不相同').toBe(7)
    await unmount()
  })
})

describe('资源树文件类型图标 · 位置', () => {
  it('图标在文件名前方（DOM 文档序）', async () => {
    const el = await mountTree()
    for (const name of FILES) {
      const title = titleOf(el, `${WS}/${name}`)
      const icon = title.querySelector(FILE_ICON_SELECTOR) as HTMLElement
      expect(icon, `文件 ${name} 图标应在场`).not.toBeNull()
      const nameNode = nameNodeOf(title, name)
      // Node.DOCUMENT_POSITION_FOLLOWING = 4：nameNode 位于 icon 之后
      const rel = icon.compareDocumentPosition(nameNode)
      expect(rel & 4, `文件 ${name} 的图标应位于文件名前方`).toBe(4)
    }
    await unmount()
  })
})

describe('资源树文件类型图标 · 特殊文件名与纯函数', () => {
  it('特殊文件名优先于通用后缀（package.json/Dockerfile/.gitignore/README.md）', () => {
    expect(resolveFileTypeIcon('package.json').kind).toBe('config')
    expect(resolveFileTypeIcon('tsconfig.build.json').kind).toBe('config')
    expect(resolveFileTypeIcon('Dockerfile').kind).toBe('shell')
    expect(resolveFileTypeIcon('Makefile').kind).toBe('shell')
    expect(resolveFileTypeIcon('.gitignore').kind).toBe('config')
    expect(resolveFileTypeIcon('.gitattributes').kind).toBe('config')
    expect(resolveFileTypeIcon('README.md').kind).toBe('markdown')
    expect(resolveFileTypeIcon('README.zh.md').kind).toBe('markdown')
  })

  it('后缀大小写不敏感且取最后一个点之后', () => {
    expect(resolveFileTypeIcon('A.TS').kind).toBe('code')
    expect(resolveFileTypeIcon('archive.tar.gz').kind).toBe('archive')
    expect(resolveFileTypeIcon('archive.tar.gz').ext).toBe('gz')
    expect(resolveFileTypeIcon('LICENSE').kind).toBe('file')
    expect(resolveFileTypeIcon('LICENSE').ext).toBe('')
  })
})
