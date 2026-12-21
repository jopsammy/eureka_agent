/**
 * F14c SB7+ · E48 —— 资源树「展开即加载」+ 失败/降级可观测 对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261001_模块8_资源树展开加载与reveal结构前提.md（模块8-20261001-01）。
 * 对应缺陷：OB-49（U14）。
 *
 * 红先证（I8）：本测试对改前实现跑出 RED（evidence/SB7+/SA4_e48_e49/red_e48.txt）——
 * 改前 IdeFileTree.tsx:430 onExpand 只 setExpandedKeys 不触发 listTree；主进程
 * treeList.ts:22 depth<1 → return [] ⇒ 首载（depth 3）截断处目录 children 恒 []，
 * 用户展开深层目录无内容；errors state（:221 写入）渲染面从不读取；渲染层契约投影
 * types.ts:41-43 IdePanelListTreeResult 无 degraded 字段（主进程 idePanelIpc.ts:339-348
 * 生产的降级标记在类型层即不可见）。
 *
 * 注入设计（手法库 #5 契约驱动 mock + #7 变因对照）：
 * - mock 编码 listTree **契约语义**（depth 参数：depth 层内嵌套，耗尽处 children=[]），
 *   非镜像产品实现（无 ignore/sort 细节）——契约表 fixture 驱动；
 * - 探头：listTree 调用序列（root, depth 对）+ DOM 公开面（NodeTitle data-path /
 *   data-testid）；
 * - 基线（对照格）：已载目录（首载 depth 3 覆盖内）展开 → 改前即绿（不重复拉 + 子节点
 *   渲染）——证明深层格之红来自「截断无补载」缺陷而非测试基建缺陷；
 * - 触发确定性：antd switcher 结构性 click（非坐标/非概率）+ flushAsync 微任务轮推进。
 *
 * 窗口标定：flushAsync(12) = 展开→listTree IPC mock resolve→mergeTreeChildren→setState→
 * 重渲染 微任务链实测 ≈6 轮 × 2 安全系数（E25 先例 flushAsync(10) 同源标定法）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeFileTree } from '../IdeFileTree'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 契约表 fixture（树侧节点 key 恒为磁盘正斜杠形态——treeList.ts:28,36 生态） ----

const WS = 'D:/ws48'
const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

/** 磁盘真相表（每目录的直接子项——listTree(dir,1) 的契约返回）。 */
const TABLE: Record<string, IdePanelTreeNode[]> = {
  [WS]: [DIR(`${WS}/paper`), FILE(`${WS}/readme48.md`)],
  [`${WS}/paper`]: [DIR(`${WS}/paper/deep`), FILE(`${WS}/paper/p1.tex`)],
  [`${WS}/paper/deep`]: [FILE(`${WS}/paper/deep/x.tex`), DIR(`${WS}/paper/deep/deeper`)],
  [`${WS}/paper/deep/deeper`]: [FILE(`${WS}/paper/deep/deeper/leaf.md`)]
}

/** 契约驱动 mock 生成器：编码 ListTreeResponse 的 depth 语义（耗尽处 children=[]），非镜像实现。 */
function treeFor(root: string, depth: number): IdePanelTreeNode[] {
  const kids = TABLE[root] ?? []
  if (depth <= 1) return kids.map((k) => (k.type === 'directory' ? { ...k, children: [] } : { ...k }))
  return kids.map((k) => (k.type === 'directory' ? { ...k, children: treeFor(k.path, depth - 1) } : { ...k }))
}

// ---- api mock（契约形；listTree 记录调用序列 = 探头；故障/降级注入开关） ----

const listTreeCalls: Array<[string, number | undefined]> = []
const failRoots = new Set<string>()
const degradedRoots = new Set<string>()

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        if (failRoots.has(root)) throw new Error(`boom:${root}`)
        const tree = treeFor(root, depth ?? 3)
        // 契约：主进程 watchRoot 失败时返回 degraded（idePanelIpc.ts:339-348 语义）
        return degradedRoots.has(root) ? { tree, degraded: { capability: 'watch' as const, reason: 'watcher host unavailable (injected)' } } : { tree }
      },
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
  listTreeCalls.length = 0
  failRoots.clear()
  degradedRoots.clear()
})

afterEach(() => {
  vi.useRealTimers()
})

let container: HTMLDivElement
let root: Root | null = null

async function mountTree(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeFileTree roots={[WS]} />)
  })
  // 首载 flush（window=12 轮标定见文件头）
  for (let i = 0; i < 12; i += 1) {
    await act(async () => { await Promise.resolve() })
  }
  return container
}

/** 微任务链 flush（确定性：mock promise 逐层 resolve + 渲染跟进——非时间窗口）。 */
async function flushAsync(rounds = 12): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => { await Promise.resolve() })
  }
}

/** 目录节点的 antd switcher（结构性触发：switcher click = 展开，非概率/坐标）。 */
function switcherOf(el: HTMLElement, dirPath: string): HTMLElement {
  const title = el.querySelector(`[data-path="${dirPath}"]`)
  expect(title, `前置：目录节点 ${dirPath} 应已渲染（器械自检 I7）`).not.toBeNull()
  const wrapper = title!.closest('.ant-tree-node-content-wrapper')
  const row = wrapper?.parentElement
  const switcher = row?.querySelector('.ant-tree-switcher') as HTMLElement | null
  expect(switcher, `前置：${dirPath} 的展开箭头应在场（器械自检 I7）`).not.toBeNull()
  return switcher!
}

async function expand(el: HTMLElement, dirPath: string): Promise<void> {
  await act(async () => {
    switcherOf(el, dirPath).click()
  })
}

// ---------------------------------------------------------------------------

describe('E48 对照格：已载目录展开（改前即绿——变因对照基线）', () => {
  it('展开首载深度内目录 → 子节点渲染 且 不重复拉取（children 已验证非空即不补载）', async () => {
    installApiMock()
    const el = await mountTree()
    // 器械自检：首载已发生（listTree(WS,3) 调用计数 ≥1 = 动作确实发生）
    expect(listTreeCalls.length, 'I7：首载 listTree 调用确实发生').toBeGreaterThanOrEqual(1)
    const before = listTreeCalls.length

    await expand(el, `${WS}/paper`) // paper 的 children 在首载 depth3 内已载
    await flushAsync(6)
    // 子节点渲染（paper/deep 已在场 = 首载数据）
    expect(el.querySelector(`[data-path="${WS}/paper/p1.tex"]`), '已载子文件应在场').not.toBeNull()
    // 不重复拉（对照格核心：已验证非空的目录不触发补载）
    expect(listTreeCalls.length, '已载目录不得重复拉取（对照格）').toBe(before)
    await act(async () => { root?.unmount() })
    container.remove()
  })
})

describe('E48-R1：深层目录「展开即加载」（改前红：onExpand 只 setExpandedKeys）', () => {
  it('展开 depth-3 截断目录（deeper，children=[]）→ 深层子项到场（改前：listTree(dir) 永不被调 + 子节点永不渲染）', async () => {
    installApiMock()
    const el = await mountTree()
    await expand(el, `${WS}/paper`)
    await flushAsync(4)
    await expand(el, `${WS}/paper/deep`)
    await flushAsync(4)
    // 前置器械自检：第 3 层文件 x.tex 在首载 depth3 契约内（已载——展开即渲染）；
    // 真正的截断处 = 第 3 层目录 deeper（children=[]——treeList depth<1 契约），
    // 其子项 leaf.md 只能经「展开即加载」补载进场。
    expect(el.querySelector(`[data-path="${WS}/paper/deep/x.tex"]`), '前置：depth3 内文件已载渲染').not.toBeNull()
    expect(el.querySelector(`[data-path="${WS}/paper/deep/deeper/leaf.md"]`), '前置：第 4 层文件不在场（截断+折叠）').toBeNull()

    await expand(el, `${WS}/paper/deep/deeper`)
    await flushAsync(12)

    // 红断言①：展开截断目录必须触发补载（改前：调用序列无 [deeper, 1] —— onExpand 无加载）
    const calledDirs = listTreeCalls.map(([r]) => r)
    expect(calledDirs, '改前红①：onExpand 不触发 listTree → 截断目录无人补载').toContain(`${WS}/paper/deep/deeper`)
    // 红断言②：第 4 层文件 DOM 到场（改前：恒空）
    expect(el.querySelector(`[data-path="${WS}/paper/deep/deeper/leaf.md"]`), '改前红②：第 4 层文件永不渲染').not.toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('连续两层懒加载：deep → deeper（depth 4+ 也能逐层到场）', async () => {
    installApiMock()
    const el = await mountTree()
    await expand(el, `${WS}/paper`)
    await expand(el, `${WS}/paper/deep`)
    await flushAsync(12)
    expect(el.querySelector(`[data-path="${WS}/paper/deep/deeper"]`), '补载后 deeper 目录应渲染').not.toBeNull()
    await expand(el, `${WS}/paper/deep/deeper`)
    await flushAsync(12)
    expect(el.querySelector(`[data-path="${WS}/paper/deep/deeper/leaf.md"]`), '改前红：第 4 层文件永不渲染').not.toBeNull()
    expect(listTreeCalls.map(([r]) => r)).toContain(`${WS}/paper/deep/deeper`)
    await act(async () => { root?.unmount() })
    container.remove()
  })
})

describe('E48-R3①：首载/补载失败可见（改前红：errors state 渲染面从不读取）', () => {
  it('listTree reject → 错误条在场（含 root 与错误消息），非静默', async () => {
    failRoots.add(WS)
    installApiMock()
    const el = await mountTree()
    await flushAsync(12)

    const banner = el.querySelector('[data-testid="ide-panel-tree-error"]')
    expect(banner, '改前红：loadRoot 失败 setErrors 后无任何渲染消费 → 静默').not.toBeNull()
    expect(banner!.textContent, '错误条须含 root 路径').toContain(WS)
    expect(banner!.textContent, '错误条须含错误消息').toContain(`boom:${WS}`)
    // 树本体不炸（失败关闭：显式失败，资源不泄漏——树容器仍在）
    expect(el.querySelector('[data-testid="ide-panel-tree"]'), '失败不炸树（可见性优先）').not.toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })
})

describe('E48-R3②：degraded 消费（改前红：契约投影无 degraded 字段 → 类型层不可见）', () => {
  it('listTree 返回 degraded → 降级条在场（watch 降级 = 无自动刷新提示）', async () => {
    degradedRoots.add(WS)
    installApiMock()
    const el = await mountTree()
    await flushAsync(12)

    const tag = el.querySelector('[data-testid="ide-panel-tree-degraded"]')
    expect(tag, '改前红：result.degraded 不被读取 → 降级静默').not.toBeNull()
    expect(tag!.textContent, '降级条须含降级目录').toContain(WS)
    // 降级 ≠ 失败：树照常渲染（W4 韧性语义——降级为可读）
    expect(el.querySelector(`[data-path="${WS}/paper"]`), '降级下树照常渲染').not.toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })
})
