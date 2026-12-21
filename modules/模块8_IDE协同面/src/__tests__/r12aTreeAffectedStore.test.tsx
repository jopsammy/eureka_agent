/**
 * F21 R12 案 1 —— 文件树受影响徽标数据面外置订阅（真树 + 真快照，组件级，通道 A）。
 *
 * 变更档：.trae/documents/20261011_模块8_R12案1会话改动性能.md（模块8-20261011-01）。
 *
 * 红先证（改前红 → 修后绿）：
 * - 改前：affectedPaths 为 IdeFileTree props（{affected && <AffectedDot/>} 内联于
 *   treeNodesToDataNodes/title）——无 `setTreeAffectedPaths` 导出（collect 红：模块无此导出）；
 * - 修后：模块级快照 + useSyncExternalStore 订阅小件（NodeAffectedDot/RootAffectedDot），
 *   `setTreeAffectedPaths(集合)` 发布 → 目标节点/根徽标在场；清空/未命中 → 不在场。
 *
 * 注入设计（e48LoadOnExpand.test.tsx 同源）：契约驱动 listTree mock + 真实 IdeFileTree。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeFileTree, resetTreeAffectedPathsForTest, setTreeAffectedPaths } from '../IdeFileTree'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const WS = 'D:/ws12t'
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

/** 磁盘真相表（首载 depth=3 覆盖：readme12.md 在根直下）。 */
const TABLE: Record<string, IdePanelTreeNode[]> = {
  [WS]: [FILE(`${WS}/readme12.md`)]
}

function treeFor(root: string, depth: number): IdePanelTreeNode[] {
  void depth
  return (TABLE[root] ?? []).map((k) => ({ ...k }))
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
      sessionDiff: async () => ({ changed: [], baselineId: 'b' }),
      reveal: async () => ({ status: 'ok', opened: true }),
      getGateState: async () => ({ locked: false, reason: null }),
      onFsEvent: () => () => undefined,
      onGateChange: () => () => undefined,
      onTraceEvent: () => () => undefined,
      onTerminalEvent: () => () => undefined,
      onWatcherHealth: () => () => undefined,
      onHumanTerminalEvent: () => () => undefined,
      humanTerminalSpawn: async () => ({ terminal_id: 'ht-1', pid: 1, cols: 80, rows: 24, shell: 'sh' }),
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
  resetTreeAffectedPathsForTest()
})

afterEach(() => {
  resetTreeAffectedPathsForTest()
})

let container: HTMLDivElement
let root: Root | null = null

async function flush(times = 8): Promise<void> {
  for (let i = 0; i < times; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountTree(): Promise<void> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeFileTree roots={[WS]} />)
  })
  for (let i = 0; i < 12; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function unmountTree(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

function dotIn(el: Element | null): Element | null {
  return el ? el.querySelector('[data-testid="ide-panel-tree-affected-dot"]') : null
}

describe('R12 案1：affected 快照订阅（徽标行为保留 + 数据面外置）', () => {
  it('发布命中路径 → 节点徽标 + 根徽标在场；清空 → 消失（改前红：无发布通道/无订阅件）', async () => {
    await mountTree()
    const node = container.querySelector(`[data-path="${WS}/readme12.md"]`)
    const rootTitle = container.querySelector('[data-testid="ide-panel-tree-root"]')
    expect(node, '文件节点在场').not.toBeNull()
    expect(rootTitle, 'root 标题在场').not.toBeNull()
    expect(dotIn(node), '发布前：无徽标').toBeNull()

    await act(async () => {
      setTreeAffectedPaths(new Set([`${WS}/readme12.md`]))
    })
    await flush(4)

    expect(dotIn(node), '改前红：无 setTreeAffectedPaths 导出/订阅件').not.toBeNull()
    expect(dotIn(rootTitle), 'root 徽标（路径在 root 下）').not.toBeNull()

    await act(async () => {
      resetTreeAffectedPathsForTest()
    })
    await flush(4)
    expect(dotIn(node), '清空后消失').toBeNull()
    expect(dotIn(rootTitle), 'root 徽标消失').toBeNull()

    await unmountTree()
  })

  it('未命中路径（root 外）→ 不亮任何徽标（负向对照——非恒真）', async () => {
    await mountTree()
    await act(async () => {
      setTreeAffectedPaths(new Set(['D:/elsewhere/other.ts']))
    })
    await flush(4)
    expect(container.querySelectorAll('[data-testid="ide-panel-tree-affected-dot"]').length).toBe(0)
    await unmountTree()
  })
})
