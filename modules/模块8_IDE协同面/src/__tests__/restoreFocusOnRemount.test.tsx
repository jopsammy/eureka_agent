/**
 * 模块8 · 最大化/全屏还原后定位选中文件（通道 A）。
 *
 * 变更文档：.trae/documents/20261207_模块8_还原定位选中文件.md（模块8-20261207-01）。
 *
 * 人类活测缺陷：选中（深层）文件 → 最大化/全屏 → 还原，资源树重挂后 expandedKeys 复位
 * 为 roots 顶层，选中文件被折叠隐藏、无法追溯定位（不符合人类认知流）。
 *
 * 红先证（I8）：改前（无挂载还原 effect）以下用例 RED——卸载后重挂，深层节点不在场。
 *
 * 注入设计（手法库 #5 契约驱动 mock）：listTree mock 由固定树数据表生成；卸载 = 模拟
 * 最大化/全屏条件渲染卸载树区；重挂 = 新建 root + 同一 props。无 sleep、无轮询，异步链
 * 经 await act 微任务 flush。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeFileTree, scrollNodeIntoTreeContainer } from '../IdeFileTree'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const WS = 'D:/ws'
const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

const childrenOf: Record<string, IdePanelTreeNode[]> = {
  [WS]: [DIR(`${WS}/src`), FILE(`${WS}/readme.md`)],
  [`${WS}/src`]: [DIR(`${WS}/src/inner`), FILE(`${WS}/src/app.ts`)],
  [`${WS}/src/inner`]: [FILE(`${WS}/src/inner/deep.ts`)]
}

const FILE_B = `${WS}/readme.md`
const FILE_DEEP = `${WS}/src/inner/deep.ts`

const listTreeCalls: Array<[string, number | undefined]> = []

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        return { tree: childrenOf[root] ?? [] }
      },
      readFile: async (path: string) => ({ content: `c:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `h:${path}` }),
      reveal: async () => ({ status: 'ok', opened: true }),
      saveFile: async () => ({ hash: 'h' }),
      search: async () => ({ hits: [] }),
      sessionDiff: async () => ({ changed: [], baseline: null }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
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
  resetIdePanelStoreForTest()
  listTreeCalls.length = 0
  installApiMock()
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: React.ReactElement) {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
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

async function rerender(node: React.ReactElement) {
  await act(async () => {
    root!.render(node)
  })
}

async function flushAsync(rounds = 8) {
  for (let i = 0; i < rounds; i++) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

function isSelected(el: Element): boolean {
  const wrapper = el.closest('.ant-tree-node-content-wrapper')
  return Boolean(wrapper?.classList.contains('ant-tree-node-selected'))
}

describe('2026-12-07 还原定位选中文件（树重挂后回到选中文件）', () => {
  it('选中深层文件 → 卸载（最大化/全屏卸树）→ 重挂（reveal=null）→ 深层文件展开在场且选中', async () => {
    let el = await mount(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} />)
    await flushAsync(6)
    const first = el.querySelector(`[data-path="${FILE_DEEP}"]`)
    expect(first, '前置：首挂后选中文件应可见（挂载还原生效）').not.toBeNull()

    // 模拟进入最大化/全屏：树区被条件渲染卸载
    await unmount()
    // 模拟还原：树区重挂（同一 props；reveal 仍为 null——点击文件不更新 reveal）
    el = await mount(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} />)
    await flushAsync(10)

    const restored = el.querySelector(`[data-path="${FILE_DEEP}"]`)
    expect(restored, '还原后祖先链应展开：深层选中文件渲染在场（改前红：重挂后完全折叠）').not.toBeNull()
    expect(isSelected(restored!), '还原后深层文件应保持选中态').toBe(true)
    await unmount()
  })

  it('陈旧 reveal（指向旧文件）→ 重挂后按 selectedFile 定位，而非被陈旧 reveal 带偏', async () => {
    await mount(
      <IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={{ path: FILE_B, nonce: 1 }} />
    )
    await flushAsync(10)
    await unmount()

    // 重挂：陈旧 reveal 仍指向 FILE_B，但选中文件是 FILE_DEEP
    const el = await mount(
      <IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={{ path: FILE_B, nonce: 1 }} />
    )
    await flushAsync(10)

    const deep = el.querySelector(`[data-path="${FILE_DEEP}"]`)
    expect(deep, '陈旧 reveal 不得让树带偏：应按 selectedFile 展开定位').not.toBeNull()
    expect(isSelected(deep!), '按 selectedFile 定位后深层文件处于选中态').toBe(true)
    await unmount()
  })

  it('重挂后视觉滚动：树滚动容器 scrollTop/scrollLeft 被置到选中节点', async () => {
    const orig = Element.prototype.getBoundingClientRect
    // 模拟真实溢出几何：容器在 (100,50) 视口内 200x300；选中节点在其右下方 (600,800)
    Element.prototype.getBoundingClientRect = function (this: Element) {
      const el = this as HTMLElement
      if (el.getAttribute?.('data-path') === FILE_DEEP) {
        return { top: 800, left: 600, height: 20, width: 120 } as DOMRect
      }
      if (el.getAttribute?.('data-testid') === 'ide-panel-tree') {
        return { top: 100, left: 50, height: 300, width: 200 } as DOMRect
      }
      return orig.call(this)
    }
    try {
      await mount(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} />)
      await flushAsync(8)
      await unmount()
      const el = await mount(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} />)
      await flushAsync(12)

      const treeContainer = el.querySelector('[data-testid="ide-panel-tree"]') as HTMLElement
      expect(treeContainer, '树滚动容器应在场').not.toBeNull()
      expect(treeContainer.scrollTop, '纵向应滚到选中节点（改前红：停在 top=0）').toBeGreaterThan(0)
      expect(treeContainer.scrollLeft, '横向应把深缩进节点滚入（改前红：停在 left=0）').toBeGreaterThan(0)
      await unmount()
    } finally {
      Element.prototype.getBoundingClientRect = orig
    }
  })

  it('编辑器打开文件（selectedFile 变化）→ 树自动展开并选中该文件（不依赖 reveal nonce）', async () => {
    const el = await mount(<IdeFileTree roots={[WS]} selectedFile={null} reveal={null} />)
    await flushAsync(6)
    // 编辑器打开/跳转到深层文件——只更新 selectedFile（reveal 不变）
    await rerender(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} />)
    await flushAsync(10)

    const deep = el.querySelector(`[data-path="${FILE_DEEP}"]`)
    expect(deep, '编辑器显示的文件应被树定位：祖先链展开后节点渲染在场').not.toBeNull()
    expect(isSelected(deep!), '编辑器显示的文件应在树中被选中').toBe(true)
    await unmount()
  })

  it('树由隐藏恢复可见（active false→true）→ 按 selectedFile 重新定位', async () => {
    const el = await mount(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} active={false} />)
    await flushAsync(8)
    // 隐藏期间不定位（祖先未展开，深层节点不在场）
    expect(el.querySelector(`[data-path="${FILE_DEEP}"]`), '前置：隐藏态不定位').toBeNull()

    await rerender(<IdeFileTree roots={[WS]} selectedFile={FILE_DEEP} reveal={null} active={true} />)
    await flushAsync(10)
    const deep = el.querySelector(`[data-path="${FILE_DEEP}"]`)
    expect(deep, '恢复可见后应按 activeFile 定位：深层节点渲染在场').not.toBeNull()
    expect(isSelected(deep!), '恢复可见后编辑器显示的文件应在树中被选中').toBe(true)
    await unmount()
  })

  it('滚动定位助手：按树滚动容器做纵向+横向居中（scrollTop/scrollLeft 都更新）', () => {
    const container = {
      scrollTop: 0,
      scrollLeft: 0,
      clientHeight: 300,
      clientWidth: 200,
      getBoundingClientRect: () => ({ top: 100, left: 50, height: 300, width: 200 }) as DOMRect
    }
    // 目标在容器右下方（纵向越界 + 横向因深缩进越界）
    const target = {
      getBoundingClientRect: () => ({ top: 500, left: 400, height: 20, width: 120 }) as DOMRect
    }
    scrollNodeIntoTreeContainer(
      container as unknown as HTMLElement,
      target as unknown as HTMLElement
    )
    // 纵向：(500-100) - (300-20)/2 = 260 → scrollTop=260
    expect(container.scrollTop, '纵向应滚到容器中部').toBe(260)
    // 横向：(400-50) - (200-120)/2 = 310 → scrollLeft=310
    expect(container.scrollLeft, '横向应把深缩进的节点滚入视野').toBe(310)
  })
})
