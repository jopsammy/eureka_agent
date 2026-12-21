/**
 * 资源树文件操作组件测试（2026-12-05）：复制 / 粘贴 / 重命名现有条目 / 在资源管理器中显示。
 *
 * 变更档：.trae/documents/20261205_模块8_IDE文件复制粘贴重命名.md §2.3。
 *
 * 注入设计（契约驱动 mock + 结构性触发，仿 fileTreeCreateEntry.test.tsx 器械）：
 * - mock `window.api.idePanel`（含 copyEntries：按磁盘表模型把 source 复制到 destDir，
 *   冲突加 ` - 副本`）与 `window.api.file`（含 showInFolder 记录 + get/move/moveDir 等）；
 * - 真实 antd Tree（jsdom）+ contextmenu / 输入 / Enter / Esc / 键盘快捷键驱动；
 * - 内部剪贴板经 resetFileClipboardForTest 隔离。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { getFileClipboard, resetFileClipboardForTest } from '../fileClipboard'
import { IdeFileTree, mergeTreeChildren } from '../IdeFileTree'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { posixDirname } from '../newEntry'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const WS = 'D:/ws-ops'
const SRC = `${WS}/src`

const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

// ---- 磁盘表模型 ---------------------------------------------------------------------------
let disk: Record<string, IdePanelTreeNode[]> = {}
let existing: Set<string> = new Set()

function addToDisk(path: string, node: IdePanelTreeNode): void {
  const parent = posixDirname(path)
  ;(disk[parent] ??= []).push(node)
  existing.add(path.toLowerCase())
}

function removeFromDisk(path: string): void {
  const parent = posixDirname(path)
  disk[parent] = (disk[parent] ?? []).filter((n) => n.path.toLowerCase() !== path.toLowerCase())
  existing.delete(path.toLowerCase())
}

function moveInDisk(from: string, to: string): void {
  const parent = posixDirname(from)
  const node = (disk[parent] ?? []).find((n) => n.path.toLowerCase() === from.toLowerCase())
  if (!node) return
  removeFromDisk(from)
  addToDisk(to, { ...node, path: to, name: to.split('/').pop() ?? to })
}

function findNode(path: string): IdePanelTreeNode | undefined {
  for (const children of Object.values(disk)) {
    const hit = children.find((n) => n.path.toLowerCase() === path.toLowerCase())
    if (hit) return hit
  }
  return undefined
}

function treeFor(root: string, depth: number): IdePanelTreeNode[] {
  const kids = disk[root] ?? []
  if (depth <= 1) return kids.map((k) => (k.type === 'directory' ? { ...k, children: [] } : { ...k }))
  return kids.map((k) => (k.type === 'directory' ? { ...k, children: treeFor(k.path, depth - 1) } : { ...k }))
}

function resetDisk(): void {
  disk = {}
  existing = new Set()
  disk[WS] = [DIR(SRC), FILE(`${WS}/a.ts`)]
  disk[SRC] = [FILE(`${SRC}/b.ts`)]
  for (const children of Object.values(disk)) {
    for (const node of children) existing.add(node.path.toLowerCase())
  }
}

// ---- mock 探头 ----------------------------------------------------------------------------
const listTreeCalls: Array<[string, number | undefined]> = []
const moveCalls: Array<[string, string]> = []
const moveDirCalls: Array<[string, string]> = []
const deleteFileCalls: string[] = []
const deleteDirCalls: string[] = []
const copyCalls: Array<[string[], string]> = []
const showInFolderCalls: string[] = []
const gateCalls: string[] = []
let gateLocked = false

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        return { tree: treeFor(root, depth ?? 3) }
      },
      copyEntries: async (sources: string[], destDir: string) => {
        copyCalls.push([sources, destDir])
        const copied: Array<{ source: string; dest: string }> = []
        for (const src of sources) {
          const node = findNode(src)
          if (!node) throw new Error('[IDE_PANEL_NOT_FOUND] 源不存在')
          let destPath = `${destDir}/${node.name}`
          if (existing.has(destPath.toLowerCase())) {
            destPath = `${destDir}/${node.name} - 副本`
            let i = 2
            while (existing.has(destPath.toLowerCase())) {
              destPath = `${destDir}/${node.name} - 副本 (${i})`
              i += 1
            }
          }
          addToDisk(destPath, { ...node, path: destPath, name: destPath.split('/').pop() ?? node.name })
          copied.push({ source: src, dest: destPath })
        }
        return { copied }
      },
      readFile: async (path: string) => ({ content: '', stat: { mtimeMs: 1, size: 0 }, hash: `h:${path}` }),
      saveFile: async () => ({ hash: 'h' }),
      getGateState: async (root: string) => {
        gateCalls.push(root)
        return { locked: gateLocked, reason: null }
      },
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: [], baseline: null }),
      reveal: async () => ({ status: 'ok', opened: true }),
      onFsEvent: () => () => undefined,
      onGateChange: () => () => undefined,
      onTraceEvent: () => () => undefined,
      onTerminalEvent: () => () => undefined,
      onWatcherHealth: () => () => undefined,
      onHumanTerminalEvent: () => () => undefined,
      humanTerminalSpawn: async () => ({ terminal_id: 'ht-1', pid: 1, cols: 80, rows: 24, shell: 'powershell.exe' }),
      humanTerminalWrite: async () => ({ applied: true }),
      humanTerminalResize: async () => ({ applied: true }),
      humanTerminalKill: async () => ({ killed: true })
    },
    file: {
      mkdir: async (path: string) => {
        if (!existing.has(path.toLowerCase())) addToDisk(path, { ...DIR(path), children: [] })
        return path
      },
      get: async (path: string) => (existing.has(path.toLowerCase()) ? { path, name: path } : null),
      move: async (from: string, to: string) => {
        moveCalls.push([from, to])
        moveInDisk(from, to)
      },
      moveDir: async (from: string, to: string) => {
        moveDirCalls.push([from, to])
        moveInDisk(from, to)
      },
      deleteExternalFile: async (path: string) => {
        deleteFileCalls.push(path)
        removeFromDisk(path)
        return true
      },
      deleteExternalDir: async (path: string) => {
        deleteDirCalls.push(path)
        removeFromDisk(path)
        return true
      },
      showInFolder: async (path: string) => {
        showInFolderCalls.push(path)
      }
    }
  }
}

let container: HTMLDivElement
let root: Root | null = null
let onOpenFile: ReturnType<typeof vi.fn>
const loggerWarn = vi.fn()

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: loggerWarn }
  })
})

afterAll(() => {
  resetIdePanelHostForTest()
  delete (window as unknown as { api?: unknown }).api
})

beforeEach(() => {
  resetDisk()
  resetFileClipboardForTest()
  resetIdePanelStoreForTest()
  listTreeCalls.length = 0
  moveCalls.length = 0
  moveDirCalls.length = 0
  deleteFileCalls.length = 0
  deleteDirCalls.length = 0
  copyCalls.length = 0
  showInFolderCalls.length = 0
  gateCalls.length = 0
  gateLocked = false
  onOpenFile = vi.fn()
  loggerWarn.mockClear()
  installApiMock()
})

afterEach(async () => {
  if (root) {
    await act(async () => {
      root?.unmount()
    })
    root = null
  }
  container?.remove()
  document.querySelectorAll('[data-testid="ide-panel-tree-context-menu"]').forEach((n) => n.remove())
})

async function flushAsync(rounds = 20): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountTree(activeRoot: string | null = WS, selectedFile: string | null = null): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(
      <IdeFileTree roots={[WS]} activeRoot={activeRoot} selectedFile={selectedFile} onOpenFile={onOpenFile} />
    )
  })
  await flushAsync(12)
  return container
}

function getMenu(): HTMLElement | null {
  return document.querySelector('[data-testid="ide-panel-tree-context-menu"]') as HTMLElement | null
}

async function rightClick(target: Element | null, x = 60, y = 80): Promise<void> {
  expect(target, '器械自检：右击目标应在场').not.toBeNull()
  await act(async () => {
    target!.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: x, clientY: y }))
  })
  await flushAsync(4)
}

async function clickMenuItem(testid: string): Promise<void> {
  const item = document.querySelector(`[data-testid="${testid}"]`) as HTMLElement | null
  expect(item, `器械自检：菜单项 ${testid} 应在场`).not.toBeNull()
  await act(async () => {
    item!.click()
  })
  await flushAsync(20)
}

function getNewEntryInput(): HTMLInputElement | null {
  return document.querySelector('[data-testid="ide-panel-tree-new-entry-input"]') as HTMLInputElement | null
}

async function typeInto(input: HTMLInputElement, value: string): Promise<void> {
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
    setter?.call(input, value)
    input.dispatchEvent(new window.Event('input', { bubbles: true }))
  })
}

async function pressKey(input: HTMLInputElement, key: string): Promise<void> {
  await act(async () => {
    input.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  })
  await flushAsync(20)
}

async function keyDown(el: Element, key: string, opts: KeyboardEventInit = {}): Promise<void> {
  await act(async () => {
    el.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...opts }))
  })
  await flushAsync(10)
}

/** 展开树节点（点击 antd switcher——驱动 onExpand）。 */
async function expandNode(container: HTMLElement, path: string): Promise<void> {
  const nodeTitle = container.querySelector(`[data-path="${path}"]`)
  expect(nodeTitle, `器械自检：可展开节点 ${path} 应在场`).not.toBeNull()
  const treenode = nodeTitle!.closest('.ant-tree-treenode')
  const switcher = treenode?.querySelector('.ant-tree-switcher') as HTMLElement | null
  expect(switcher, `器械自检：${path} 的展开开关应在场`).not.toBeNull()
  await act(async () => {
    switcher!.click()
  })
  await flushAsync(12)
}

describe('右键菜单：新增四个文件操作项', () => {
  it('右击文件节点 → 复制/粘贴/重命名/显示四项在场；粘贴初始禁用', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    expect(getMenu()).not.toBeNull()
    expect(document.querySelector('[data-testid="ide-panel-tree-menu-copy"]')).not.toBeNull()
    expect(document.querySelector('[data-testid="ide-panel-tree-menu-paste"]')).not.toBeNull()
    expect(document.querySelector('[data-testid="ide-panel-tree-menu-rename"]')).not.toBeNull()
    expect(document.querySelector('[data-testid="ide-panel-tree-menu-reveal"]')).not.toBeNull()
    const paste = document.querySelector('[data-testid="ide-panel-tree-menu-paste"]') as HTMLButtonElement
    expect(paste.disabled, '剪贴板空时粘贴应禁用').toBe(true)
  })

  it('右击根标题 → 复制/重命名/显示禁用（仅 file/directory 可用）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector('[data-testid="ide-panel-tree-root"]'))
    const copy = document.querySelector('[data-testid="ide-panel-tree-menu-copy"]') as HTMLButtonElement
    const rename = document.querySelector('[data-testid="ide-panel-tree-menu-rename"]') as HTMLButtonElement
    expect(copy.disabled).toBe(true)
    expect(rename.disabled).toBe(true)
  })
})

describe('复制 + 粘贴', () => {
  it('复制 → 剪贴板非空；再次打开菜单粘贴启用', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-copy')
    expect(getFileClipboard()).toEqual({ path: `${WS}/a.ts`, type: 'file' })
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    const paste = document.querySelector('[data-testid="ide-panel-tree-menu-paste"]') as HTMLButtonElement
    expect(paste.disabled, '剪贴板非空时粘贴应启用').toBe(false)
  })

  it('粘贴到目录节点 → copyEntries([源], 该目录) + 刷新目录 + 新节点出现', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-copy')
    await rightClick(el.querySelector(`[data-path="${SRC}"]`))
    await clickMenuItem('ide-panel-tree-menu-paste')
    expect(copyCalls).toContainEqual([[`${WS}/a.ts`], SRC])
    expect(listTreeCalls.some(([d, dep]) => d === SRC && dep === 1), '粘贴后应刷新目标目录').toBe(true)
    expect(el.querySelector(`[data-path="${SRC}/a.ts"]`), '复制出的节点应出现在目标目录').not.toBeNull()
  })

  it('粘贴到文件节点 → 目标为其父目录', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-copy')
    // 复制自身后粘到自身（文件）→ 父目录 = WS，冲突改名
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-paste')
    expect(copyCalls).toContainEqual([[`${WS}/a.ts`], WS])
    expect(el.querySelector(`[data-path="${WS}/a.ts - 副本"]`), '冲突应改名为 - 副本').not.toBeNull()
  })

  it('粘贴到空白区域 → 目标为 activeRoot', async () => {
    const el = await mountTree(WS)
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-copy')
    await rightClick(el.querySelector('[data-testid="ide-panel-tree"]'))
    await clickMenuItem('ide-panel-tree-menu-paste')
    expect(copyCalls).toContainEqual([[`${WS}/a.ts`], WS])
  })
})

describe('重命名现有条目', () => {
  it('输入新名 Enter → move（不追加 .md）+ 树更新 + store.renameTreePath 生效 + 不删除原文件', async () => {
    idePanelStore.openFile({ path: `${WS}/a.ts`, content: 'x', hash: 'h', mtimeMs: 1, size: 1 })
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-rename')
    const input = getNewEntryInput()
    expect(input, '重命名现有条目应进入原位输入').not.toBeNull()
    expect(input!.value).toBe('a.ts')
    await typeInto(input!, 'renamed.ts')
    await pressKey(input!, 'Enter')

    expect(moveCalls).toContainEqual([`${WS}/a.ts`, `${WS}/renamed.ts`])
    expect(deleteFileCalls, '重命名不得删除原文件').not.toContain(`${WS}/a.ts`)
    expect(el.querySelector(`[data-path="${WS}/renamed.ts"]`), '树节点应更新为新名').not.toBeNull()

    const state = idePanelStore.getState()
    expect(state.activeFile?.toLowerCase()).toBe(`${WS}/renamed.ts`.toLowerCase())
    expect(Object.keys(state.files).map((k) => k.toLowerCase())).toContain(`${WS}/renamed.ts`.toLowerCase())
  })

  it('Esc 取消 → 不删除原文件、退出输入态', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-rename')
    const input = getNewEntryInput()!
    await typeInto(input, 'whatever.ts')
    await pressKey(input, 'Escape')
    expect(deleteFileCalls, 'existing 取消不得删除原文件').not.toContain(`${WS}/a.ts`)
    expect(existing.has(`${WS}/a.ts`.toLowerCase()), '原文件应仍在').toBe(true)
    expect(getNewEntryInput(), '取消后退出输入态').toBeNull()
    expect(moveCalls.length).toBe(0)
  })

  it('目录已锁定 → 不 move、保持输入态并显示内联错误', async () => {
    gateLocked = true
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-rename')
    const input = getNewEntryInput()!
    await typeInto(input, 'locked.ts')
    await pressKey(input, 'Enter')
    expect(gateCalls, '应做门控预检').toContain(WS)
    expect(moveCalls.length, '锁定不得 move').toBe(0)
    expect(document.querySelector('[data-testid="ide-panel-tree-new-entry-error"]'), '应显示内联错误').not.toBeNull()
  })
})

describe('在文件资源管理器中显示', () => {
  it('右击文件 → 显示 → 调 host showInFolder(该路径)', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-reveal')
    expect(showInFolderCalls).toContain(`${WS}/a.ts`)
  })
})

describe('快捷键（树容器聚焦）', () => {
  it('Ctrl+C 复制选中文件、Ctrl+V 粘贴到其父目录、F2 进入重命名', async () => {
    const el = await mountTree(WS, `${WS}/a.ts`)
    const tree = el.querySelector('[data-testid="ide-panel-tree"]')!
    await keyDown(tree, 'c', { ctrlKey: true })
    expect(getFileClipboard()).toEqual({ path: `${WS}/a.ts`, type: 'file' })

    await keyDown(tree, 'v', { ctrlKey: true })
    expect(copyCalls).toContainEqual([[`${WS}/a.ts`], WS])

    await keyDown(tree, 'F2')
    const input = getNewEntryInput()
    expect(input, 'F2 应进入重命名现有条目').not.toBeNull()
    expect(input!.value).toBe('a.ts')
  })
})

describe('目录重命名（expandedKeys 迁移 + store 迁移）', () => {
  it('右击目录改名 → moveDir + 后代路径重写 + 父目录刷新 + store/展开态迁移', async () => {
    const DIRPATH = `${WS}/dir`
    const NEWDIR = `${WS}/newdir`
    disk[WS] = [DIR(DIRPATH), FILE(`${WS}/a.ts`)]
    disk[DIRPATH] = [FILE(`${DIRPATH}/child.ts`)]
    existing = new Set()
    for (const children of Object.values(disk)) {
      for (const node of children) existing.add(node.path.toLowerCase())
    }

    // 模拟打开中文件（store 迁移断言前置）
    idePanelStore.openFile({ path: `${DIRPATH}/child.ts`, content: 'x', hash: 'h', mtimeMs: 1, size: 1 })

    const el = await mountTree()
    await expandNode(el, DIRPATH)
    expect(el.querySelector(`[data-path="${DIRPATH}/child.ts"]`), '展开后子文件应在场').not.toBeNull()

    await rightClick(el.querySelector(`[data-path="${DIRPATH}"]`))
    await clickMenuItem('ide-panel-tree-menu-rename')
    const input = getNewEntryInput()
    expect(input, '重命名应进入原位输入').not.toBeNull()
    expect(input!.value).toBe('dir')
    await typeInto(input!, 'newdir')
    await pressKey(input!, 'Enter')

    expect(moveDirCalls, '目录重命名应调 moveDir').toContainEqual([DIRPATH, NEWDIR])
    expect(el.querySelector(`[data-path="${NEWDIR}/child.ts"]`), '树后代路径应重写').not.toBeNull()
    expect(listTreeCalls.some(([d, dep]) => d === WS && dep === 1), '应刷新父目录一层').toBe(true)

    const state = idePanelStore.getState()
    expect(Object.keys(state.files).map((k) => k.toLowerCase())).toContain(`${NEWDIR}/child.ts`.toLowerCase())
    expect(state.activeFile?.toLowerCase(), 'activeFile 应迁移到新路径').toBe(`${NEWDIR}/child.ts`.toLowerCase())
    // expandedKeys 迁移行为：若未迁移，目录折叠 → child 不渲染、不在 DOM
    expect(el.querySelector(`[data-path="${NEWDIR}/child.ts"]`), 'expandedKeys 迁移后目录仍展开').not.toBeNull()
  })

  it('纯函数 mergeTreeChildren：大小写不敏感命中目录节点并合并（大小写漂移）', () => {
    const nodes: IdePanelTreeNode[] = [{ path: 'D:/ws/dir', name: 'dir', type: 'directory', children: [] }]
    const merged = mergeTreeChildren(nodes, 'D:/WS/DIR', [
      { path: 'D:/ws/dir/child.ts', name: 'child.ts', type: 'file' }
    ])
    expect(merged).toHaveLength(1)
    expect(merged[0].children).toHaveLength(1)
    expect(merged[0].children![0].path).toBe('D:/ws/dir/child.ts')
  })
})
