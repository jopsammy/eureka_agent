/**
 * F21 R14 Lane B —— 点击乐观选中（热点⑤）对抗测试（通道 A：store 面 + 真树点击面）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md（模块8-20261011-05）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：无 `optimisticActivateFile`；树点击只转发 `onOpenFile`（activeFile 依赖
 *   `handleOpenFile` IPC 回执后置位）⇒ 点击后 `store.activeFile` 恒 null（断言红）、
 *   选中高亮不回。
 * - 修后：树 onSelect 先乐观置 activeFile（键收口）再转发 onOpenFile —— 点击即选中；
 *   内容经 openFile 同键后到补齐（无跳变）；`setActiveFile` 严格不变式保留
 *   （未打开键 no-op——两种语义分离，负向对照）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeFileTree, resetTreeAffectedPathsForTest } from '../IdeFileTree'
import { idePanelStore, resetIdePanelStoreForTest, useIdePanelStore } from '../idePanelStore'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

/** 乐观激活软访问（改前缺方法 → TypeError 红；修后为真方法）。 */
function optimistic(path: string): void {
  ;(idePanelStore as unknown as { optimisticActivateFile: (p: string) => void }).optimisticActivateFile(path)
}

const fileView = (path: string): Parameters<typeof idePanelStore.openFile>[0] => ({
  path,
  content: `content:${path}`,
  hash: `hash:${path}`,
  mtimeMs: 1,
  size: 1
})

describe('R14B（热点⑤·store 面）：optimisticActivateFile（点击乐观选中数据面）', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
  })

  it('未打开文件也即时置 active（改前红：方法缺位——点击依赖 IPC 回执）', () => {
    const fn = (idePanelStore as unknown as { optimisticActivateFile?: unknown }).optimisticActivateFile
    expect(fn, '改前红：乐观激活方法不存在').toBeTypeOf('function')
    optimistic('D:/ws14b/new.md')
    expect(idePanelStore.getState().activeFile).toBe('D:/ws14b/new.md')
  })

  it('负向对照（非恒真）：严格 setActiveFile 对未打开键仍 no-op（语义分离，不放开不变式）', () => {
    idePanelStore.setActiveFile('D:/ws14b/unknown.md')
    expect(idePanelStore.getState().activeFile, 'setActiveFile 严格语义保留').toBeNull()
    idePanelStore.openFile(fileView('D:/ws14b/opened.md'))
    idePanelStore.setActiveFile('D:/ws14b/unknown.md')
    expect(idePanelStore.getState().activeFile).toBe('D:/ws14b/opened.md')
  })

  it('键收口：大小写变体乐观激活命中既有键（无键分裂——R13B 案2 语义延续）', () => {
    idePanelStore.openFile(fileView('d:/ws14b/Note.md'))
    idePanelStore.openFile(fileView('d:/ws14b/other.md'))
    expect(idePanelStore.getState().activeFile).toBe('d:/ws14b/other.md')
    optimistic('D:/WS14B/NOTE.md')
    expect(idePanelStore.getState().activeFile).toBe('d:/ws14b/Note.md')
  })

  it('内容后到补齐：乐观置位后 openFile 同键写入 → activeFile 不跳变且内容在场', () => {
    optimistic('D:/ws14b/late.md')
    expect(idePanelStore.getState().activeFile).toBe('D:/ws14b/late.md')
    idePanelStore.openFile(fileView('D:/ws14b/late.md'))
    expect(idePanelStore.getState().activeFile, '同键回执不跳变').toBe('D:/ws14b/late.md')
    expect(idePanelStore.getState().files['D:/ws14b/late.md']?.content).toBe('content:D:/ws14b/late.md')
  })
})

// ---------------------------------------------------------------------------
// 真树点击面（IdeFileTree + 生产同形宿主：store.activeFile → selectedFile 派生）
// ---------------------------------------------------------------------------

const WS = 'D:/ws14b-tree'
const CLICK_FILE = `${WS}/click-me.md`

const TABLE: Record<string, IdePanelTreeNode[]> = {
  [WS]: [{ path: CLICK_FILE, name: 'click-me.md', type: 'file' }]
}

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        void depth
        return { tree: (TABLE[root] ?? []).map((k) => ({ ...k })) }
      },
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

afterEach(() => {
  resetTreeAffectedPathsForTest()
})

let container: HTMLDivElement | null = null
let root: Root | null = null

async function flush(rounds = 10): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

function isSelected(el: Element | null): boolean {
  const wrapper = el?.closest('.ant-tree-node-content-wrapper')
  return Boolean(wrapper?.classList.contains('ant-tree-node-selected'))
}

/** 生产同形宿主（真实 store 订阅——IdePanel 链路的等价最小形）：activeFile → selectedFile。 */
function TreeHarness({ onOpenFile }: { onOpenFile: (path: string) => void }): React.ReactElement {
  const activeFile = useIdePanelStore().activeFile
  return <IdeFileTree roots={[WS]} selectedFile={activeFile} onOpenFile={onOpenFile} />
}

async function mountTree(onOpenFile: (path: string) => void): Promise<void> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<TreeHarness onOpenFile={onOpenFile} />)
  })
  await flush(12)
}

async function unmountTree(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
  container = null
}

describe('R14B（热点⑤·树点击面）：点击即选中（不等 IPC 回执）', () => {
  beforeEach(() => {
    installApiMock()
    resetIdePanelStoreForTest()
  })

  it('树点击 → store.activeFile 即时=点击路径 + 选中高亮即时（改前红：依赖 IPC 回执）', async () => {
    const onOpenFile = vi.fn()
    await mountTree(onOpenFile)

    const node = container!.querySelector(`[data-path="${CLICK_FILE}"]`)
    expect(node, '器械自检：目标文件节点在场').not.toBeNull()
    expect(isSelected(node!), '前置：初始未选中').toBe(false)

    const wrapper = node!.closest('.ant-tree-node-content-wrapper') as HTMLElement
    await act(async () => {
      wrapper.click()
    })
    await flush(6)

    expect(onOpenFile, '行为保全：onOpenFile 转发不破坏').toHaveBeenCalledWith(CLICK_FILE)
    expect(
      idePanelStore.getState().activeFile,
      '改前红：点击不同步置 active（等待 IPC 回执）——乐观选中应即时'
    ).toBe(CLICK_FILE)
    expect(
      isSelected(container!.querySelector(`[data-path="${CLICK_FILE}"]`)),
      '改前红：点击后无即时高亮（activeFile 未置位 → selectedKeys 空）'
    ).toBe(true)

    await unmountTree()
  })
})
