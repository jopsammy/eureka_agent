/**
 * 资源树右键「新建文件 / 新建文件夹」组件测试（2026-12-05）。
 *
 * 变更档：.trae/documents/20261205_模块8_资源树新建文件与文件夹.md（模块8-20261205-01）。
 *
 * 注入设计（契约驱动 mock + 结构性触发）：mock `window.api.idePanel` 与 `window.api.file`
 * 的契约形；用磁盘表模型维护 listTree/get/move/mkdir/delete 的一致语义；用真实 antd Tree
 * （jsdom）+ contextmenu / 输入事件 / Enter/Esc 驱动，flush 微任务推进。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeFileTree } from '../IdeFileTree'
import { posixDirname } from '../newEntry'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const WS = 'D:/ws-new'
const SRC = `${WS}/src`

const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

// ---- 磁盘表模型（listTree/get/mkdir/move/delete 一致语义） --------------------------------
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

// ---- mock 探头与开关 ---------------------------------------------------------------------
const listTreeCalls: Array<[string, number | undefined]> = []
const saveFileCalls: Array<[string, string]> = []
const moveCalls: Array<[string, string]> = []
const moveDirCalls: Array<[string, string]> = []
const deleteFileCalls: string[] = []
const deleteDirCalls: string[] = []
const gateCalls: string[] = []
let gateLocked = false
let saveGateLocked = false
/** host.get 注入错误（P1：存在性查询失败的未处理 rejection 面）。 */
let getError: string | null = null

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        return { tree: treeFor(root, depth ?? 3) }
      },
      readFile: async (path: string) => ({ content: '', stat: { mtimeMs: 1, size: 0 }, hash: `h:${path}` }),
      saveFile: async (path: string, content: string) => {
        saveFileCalls.push([path, content])
        if (saveGateLocked) throw new Error("Error: [IDE_PANEL_GATE_LOCKED] 目录已锁定")
        if (!existing.has(path.toLowerCase())) addToDisk(path, FILE(path))
        return { hash: 'h' }
      },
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
      get: async (path: string) => {
        if (getError) throw new Error(getError)
        return existing.has(path.toLowerCase()) ? { path, name: path } : null
      },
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
      }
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
    logger: { warn: loggerWarn }
  })
})

afterAll(() => {
  resetIdePanelHostForTest()
  delete (window as unknown as { api?: unknown }).api
})

let container: HTMLDivElement
let root: Root | null = null
let onOpenFile: ReturnType<typeof vi.fn>
/** 宿主 logger.warn 探头（React 19 下 antd 静态 message 不在 jsdom 落地，改用宿主反馈通道取证）。 */
const loggerWarn = vi.fn()

beforeEach(() => {
  resetDisk()
  listTreeCalls.length = 0
  saveFileCalls.length = 0
  moveCalls.length = 0
  moveDirCalls.length = 0
  deleteFileCalls.length = 0
  deleteDirCalls.length = 0
  gateCalls.length = 0
  gateLocked = false
  saveGateLocked = false
  getError = null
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
  document.querySelectorAll('.ant-message').forEach((n) => n.remove())
})

async function flushAsync(rounds = 20): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountTree(activeRoot: string | null = WS): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeFileTree roots={[WS]} activeRoot={activeRoot} onOpenFile={onOpenFile} />)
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

describe('右键菜单：位置与父目录解析', () => {
  it('右击文件节点 → 菜单在场（fixed 坐标）且新建落在其父目录（兄弟）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`), 60, 80)
    const menu = getMenu()
    expect(menu, '右击文件节点应弹菜单').not.toBeNull()
    expect(menu!.style.left).toBe('60px')
    expect(menu!.style.top).toBe('80px')

    await clickMenuItem('ide-panel-tree-menu-new-file')
    expect(saveFileCalls.map(([p]) => p)).toContain(`${WS}/新建文件`)
    // 原位重命名输入框预填占位名
    const input = getNewEntryInput()
    expect(input, '新建后应进入原位重命名').not.toBeNull()
    expect(input!.value).toBe('新建文件')
  })

  it('右击目录节点 → 在目录内新建（listTree 刷新目录 + 占位在目录下）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${SRC}"]`))
    await clickMenuItem('ide-panel-tree-menu-new-folder')
    expect(listTreeCalls.some(([dir, depth]) => dir === SRC && depth === 1), '应刷新被新建目录的一层').toBe(true)
    const input = getNewEntryInput()
    expect(input).not.toBeNull()
    expect(input!.value).toBe('新建文件夹')
  })

  it('右击 root 标题 → 在 root 内新建', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector('[data-testid="ide-panel-tree-root"]'))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    expect(saveFileCalls.map(([p]) => p)).toContain(`${WS}/新建文件`)
  })

  it('右击空白区域 → 在 activeRoot 内新建', async () => {
    const el = await mountTree(WS)
    await rightClick(el.querySelector('[data-testid="ide-panel-tree"]'))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    expect(saveFileCalls.map(([p]) => p)).toContain(`${WS}/新建文件`)
  })

  it('菜单外 mousedown / Esc 关闭菜单', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    expect(getMenu()).not.toBeNull()
    await act(async () => {
      document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))
    })
    await flushAsync(4)
    expect(getMenu(), '外部 mousedown 应关闭菜单').toBeNull()

    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    expect(getMenu()).not.toBeNull()
    await act(async () => {
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    })
    await flushAsync(4)
    expect(getMenu(), 'Esc 应关闭菜单').toBeNull()
  })
})

describe('新建文件：占位 + 重命名（move 不改后缀） + 打开', () => {
  it('输入完整文件名（含后缀）Enter → move 到最终路径并打开（非 .md）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    expect(input.value).toBe('新建文件')

    const placeholder = `${WS}/新建文件`
    await typeInto(input, 'foo.ts')
    await pressKey(input, 'Enter')

    const finalPath = `${WS}/foo.ts`
    expect(moveCalls, '重命名应使用 move（原生 fs.rename，不追加 .md）').toContainEqual([placeholder, finalPath])
    expect(onOpenFile, '新建文件成功后应打开最终文件').toHaveBeenCalledWith(finalPath)
    expect(getNewEntryInput(), '提交后应退出重命名态').toBeNull()
    // 树节点路径更新（重新命名后节点在场）
    expect(el.querySelector(`[data-path="${finalPath}"]`), '树节点应更新为新路径').not.toBeNull()
  })

  it('直接 Enter（不改名）→ 成功且不调用 move', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await pressKey(input, 'Enter')
    expect(moveCalls.length).toBe(0)
    expect(onOpenFile).toHaveBeenCalledWith(`${WS}/新建文件`)
    expect(getNewEntryInput()).toBeNull()
  })
})

describe('新建文件夹：门控预检 + moveDir', () => {
  it('文件夹创建前查门控 + mkdir；改名用 moveDir', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${SRC}"]`))
    await clickMenuItem('ide-panel-tree-menu-new-folder')
    expect(gateCalls, '文件夹创建前应查 root 门控').toContain(WS)
    const placeholder = `${SRC}/新建文件夹`
    const input = getNewEntryInput()!
    await typeInto(input, 'sub')
    await pressKey(input, 'Enter')
    const finalPath = `${SRC}/sub`
    expect(moveDirCalls).toContainEqual([placeholder, finalPath])
    expect(el.querySelector(`[data-path="${finalPath}"]`), '目录节点应更新为新路径').not.toBeNull()
  })

  it('门控锁定 → 不 mkdir、不进入重命名', async () => {
    gateLocked = true
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${SRC}"]`))
    await clickMenuItem('ide-panel-tree-menu-new-folder')
    expect(getNewEntryInput(), '门控锁定时不得进入新建').toBeNull()
    expect(existing.has(`${SRC}/新建文件夹`.toLowerCase()), '门控锁定不得落盘').toBe(false)
  })
})

describe('取消 / 非法名 / 同名 / 文件门控', () => {
  it('空名 Enter → 删除占位物（deleteExternalFile）+ 移除节点（最终无残留）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const placeholder = `${WS}/新建文件`
    expect(existing.has(placeholder.toLowerCase())).toBe(true)
    const input = getNewEntryInput()!
    await typeInto(input, '   ')
    await pressKey(input, 'Enter')
    expect(deleteFileCalls).toContain(placeholder)
    expect(existing.has(placeholder.toLowerCase()), '取消后占位物应删除').toBe(false)
    expect(getNewEntryInput(), '取消后退出重命名态').toBeNull()
    expect(el.querySelector(`[data-path="${placeholder}"]`), '取消后本地节点应移除').toBeNull()
  })

  it('Esc → 取消并删除占位物', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await typeInto(input, 'will-cancel')
    await pressKey(input, 'Escape')
    expect(deleteFileCalls).toContain(`${WS}/新建文件`)
    expect(moveCalls.length).toBe(0)
    expect(getNewEntryInput()).toBeNull()
  })

  it('非法名 → 内联错误、保持输入态、不 move', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await typeInto(input, 'bad/name')
    await pressKey(input, 'Enter')
    expect(document.querySelector('[data-testid="ide-panel-tree-new-entry-error"]'), '非法名应有内联错误').not.toBeNull()
    expect(getNewEntryInput(), '非法名应保持输入态').not.toBeNull()
    expect(moveCalls.length).toBe(0)
  })

  it('同名已存在 → 内联错误、不 move', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await typeInto(input, 'a.ts') // 已存在于 WS
    await pressKey(input, 'Enter')
    expect(document.querySelector('[data-testid="ide-panel-tree-new-entry-error"]'), '同名应有内联错误').not.toBeNull()
    expect(moveCalls.length).toBe(0)
    expect(getNewEntryInput()).not.toBeNull()
  })

  it('文件门控锁定（saveFile GATE_LOCKED）→ 不进入重命名、不插树', async () => {
    saveGateLocked = true
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    expect(saveFileCalls.length).toBe(1)
    expect(getNewEntryInput(), '文件门控锁定不得进入新建').toBeNull()
    expect(el.querySelector(`[data-path="${WS}/新建文件"]`), '门控锁定不得插树').toBeNull()
  })
})

describe('P0 键盘：输入框事件不冒泡 + IME 组合期不提交/取消', () => {
  it('输入框内方向键不冒泡到文档级监听（防 rc-tree 键盘导航 / 全局快捷键）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    const seen: string[] = []
    const spy = (ev: KeyboardEvent) => seen.push(ev.key)
    document.addEventListener('keydown', spy)
    try {
      await act(async () => {
        for (const key of ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']) {
          input.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
        }
      })
      await flushAsync(4)
    } finally {
      document.removeEventListener('keydown', spy)
    }
    expect(seen, '输入框按键应被 stopPropagation 拦截，不得冒泡到文档级监听').toEqual([])
    expect(getNewEntryInput(), '方向键不应触发提交/取消，仍处输入态').not.toBeNull()
  })

  it('IME 组合期（isComposing）回车不提交、Esc 不取消', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await typeInto(input, 'ni')
    await act(async () => {
      const ev = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })
      Object.defineProperty(ev, 'isComposing', { value: true })
      input.dispatchEvent(ev)
    })
    await flushAsync(20)
    expect(moveCalls.length, 'IME 组合回车不得提交（不 move）').toBe(0)
    expect(deleteFileCalls.length, 'IME 组合回车不得取消（不删除占位物）').toBe(0)
    expect(getNewEntryInput(), '组合期后应仍处输入态').not.toBeNull()

    await act(async () => {
      const ev = new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })
      Object.defineProperty(ev, 'isComposing', { value: true })
      input.dispatchEvent(ev)
    })
    await flushAsync(20)
    expect(deleteFileCalls.length, 'IME 组合期 Esc 不得取消').toBe(0)
    expect(getNewEntryInput(), 'IME 组合期 Esc 后仍处输入态').not.toBeNull()
  })
})

describe('P1 健壮性：host.get 失败 + root 盘符大小写漂移', () => {
  it('占位名存在性查询（host.get）抛错 → 中止、不落盘、给出可见反馈、不进入重命名', async () => {
    getError = 'EACCES: permission denied'
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    await act(async () => {
      await new Promise((r) => setTimeout(r, 30))
    })
    await flushAsync(20)
    expect(saveFileCalls.length, 'host.get 抛错不得继续 saveFile').toBe(0)
    expect(getNewEntryInput(), 'host.get 抛错不得进入重命名').toBeNull()
    expect(el.querySelector(`[data-path="${WS}/新建文件"]`), '不得插树').toBeNull()
    // 反馈路径：catch 内先 logger.warn（React 19 下 antd 静态 message 不在 jsdom 落地）
    expect(
      loggerWarn.mock.calls.some((c) => String(c[0]).includes('存在性查询失败')),
      '应走 catch 反馈路径（logger.warn）'
    ).toBe(true)
  })

  it('activeRoot 与 roots 盘符大小写不一致（d:/ vs D:/）→ root 内新建仍插入并显示输入框', async () => {
    const el = await mountTree('d:/ws-new')
    await rightClick(el.querySelector('[data-testid="ide-panel-tree"]'))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    expect(getNewEntryInput(), '大小写漂移下仍应进入重命名（占位物不丢）').not.toBeNull()
    // 占位节点进入重命名态——title 被输入框替换，data-path 不在场；以输入框在场为证
    expect(saveFileCalls.map(([p]) => p.toLowerCase()), '占位物应落在 root 下').toContain('d:/ws-new/新建文件')
  })
})

describe('P2 语义面：截断目录 / 嵌套文件 / 文件夹空名 / blur / root 级创建', () => {
  it('深度截断目录（children=[]）新建后其余既有子项一并出场（非仅占位物）', async () => {
    // 构造：WS/src/deep/deeper/{inner1,inner2}。listTree(WS,3) 使 deeper.children=[]（截断）。
    const DEEPER = `${SRC}/deep/deeper`
    disk[WS] = [DIR(SRC), FILE(`${WS}/a.ts`)]
    disk[SRC] = [DIR(`${SRC}/deep`), FILE(`${SRC}/b.ts`)]
    disk[`${SRC}/deep`] = [DIR(DEEPER)]
    disk[DEEPER] = [FILE(`${DEEPER}/inner1.ts`), FILE(`${DEEPER}/inner2.ts`)]
    for (const arr of Object.values(disk)) for (const n of arr) existing.add(n.path.toLowerCase())

    const el = await mountTree()
    await expandNode(el, SRC)
    await expandNode(el, `${SRC}/deep`)
    const deeperEl = el.querySelector(`[data-path="${DEEPER}"]`)
    expect(deeperEl, '截断目录节点应在场').not.toBeNull()

    await rightClick(deeperEl)
    await clickMenuItem('ide-panel-tree-menu-new-file')

    expect(listTreeCalls.some(([d, dep]) => d === DEEPER && dep === 1), '应刷新被新建目录的一层').toBe(true)
    expect(el.querySelector(`[data-path="${DEEPER}/inner1.ts"]`), '既有 inner1 应随刷新补载').not.toBeNull()
    expect(el.querySelector(`[data-path="${DEEPER}/inner2.ts"]`), '既有 inner2 应随刷新补载').not.toBeNull()
    // 占位节点进入重命名态——其 title 已被输入框替换（data-path 不在场），以输入框在场为证
    expect(getNewEntryInput(), '占位物已插入并进入原位重命名').not.toBeNull()
  })

  it('嵌套文件右击 → 新建落在其父目录（非 root）', async () => {
    disk[WS] = [DIR(`${WS}/deep`)]
    disk[`${WS}/deep`] = [FILE(`${WS}/deep/file.ts`)]
    for (const arr of Object.values(disk)) for (const n of arr) existing.add(n.path.toLowerCase())

    const el = await mountTree()
    await expandNode(el, `${WS}/deep`)
    const fileEl = el.querySelector(`[data-path="${WS}/deep/file.ts"]`)
    expect(fileEl, '嵌套文件节点应在场').not.toBeNull()

    await rightClick(fileEl)
    await clickMenuItem('ide-panel-tree-menu-new-file')

    expect(saveFileCalls.map(([p]) => p)).toContain(`${WS}/deep/新建文件`)
    expect(saveFileCalls.map(([p]) => p)).not.toContain(`${WS}/新建文件`)
  })

  it('新建文件夹空名取消 → deleteExternalDir + 移除节点（无残留）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${SRC}"]`))
    await clickMenuItem('ide-panel-tree-menu-new-folder')
    const placeholder = `${SRC}/新建文件夹`
    expect(existing.has(placeholder.toLowerCase()), '占位目录应已落盘').toBe(true)
    const input = getNewEntryInput()!
    await typeInto(input, '   ')
    await pressKey(input, 'Enter')
    expect(deleteDirCalls).toContain(placeholder)
    expect(existing.has(placeholder.toLowerCase()), '取消后占位目录应删除').toBe(false)
    expect(getNewEntryInput(), '取消后退出重命名态').toBeNull()
    expect(el.querySelector(`[data-path="${placeholder}"]`), '取消后本地节点应移除').toBeNull()
  })

  it('非空 blur → 提交（move）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await typeInto(input, 'blur-name.ts')
    input.focus()
    await act(async () => {
      input.blur()
    })
    await flushAsync(20)
    expect(moveCalls).toContainEqual([`${WS}/新建文件`, `${WS}/blur-name.ts`])
    expect(getNewEntryInput(), '提交后退出重命名态').toBeNull()
  })

  it('空名 blur → 取消（删除占位物）', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector(`[data-path="${WS}/a.ts"]`))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    const input = getNewEntryInput()!
    await typeInto(input, '')
    input.focus()
    await act(async () => {
      input.blur()
    })
    await flushAsync(20)
    expect(deleteFileCalls).toContain(`${WS}/新建文件`)
    expect(getNewEntryInput(), '取消后退出重命名态').toBeNull()
  })

  it('右击 root 新建 → 输入框出现、既有子项仍在、占位节点在树中', async () => {
    const el = await mountTree()
    await rightClick(el.querySelector('[data-testid="ide-panel-tree-root"]'))
    await clickMenuItem('ide-panel-tree-menu-new-file')
    expect(getNewEntryInput(), '应进入原位重命名').not.toBeNull()
    expect(el.querySelector(`[data-path="${WS}/a.ts"]`), '既有子项应仍在').not.toBeNull()
    // 占位节点进入重命名态——title 被输入框替换，data-path 不在场；以输入框在场为证
    expect(getNewEntryInput()!.value, '占位名预填').toBe('新建文件')
  })
})
