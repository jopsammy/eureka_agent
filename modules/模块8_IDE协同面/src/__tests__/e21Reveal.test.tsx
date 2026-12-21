/**
 * f13-infra-sweep T9-J J.2 —— E21 IDE 文件 reveal 接线 对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20260928_模块8_E21文件reveal接线.md（模块8-20260928-02）。
 * 权威判据：ledger/33 §五·补 E21（①树展开+高亮 ②已打开文件再 reveal 切 active
 * ③activeFile 单一真相源）。
 *
 * 红先证（I8）：本测试先对现码跑出 RED（test_reports/f13_t9j_e21_red.txt）——
 * 改前 IdeFileTree 不接 reveal/selectedFile（树 reveal 从未实现 + 本地 selectedPath
 * 双状态源）、IdePanel reveal effect 从不 setActiveFile（已在 files 的文件不切 active）。
 *
 * 注入设计（手法库 #5 契约驱动 mock + #7 改前行为快照对照）：
 * - 探头：DOM 快照（NodeTitle data-path 节点存在性 = 祖先链已展开才渲染；
 *   .ant-tree-node-content-wrapper 的 ant-tree-node-selected = antd 公开选中态）；
 * - listTree mock 由固定树数据表生成（契约形 IdePanelListTreeResult——非镜像实现）；
 * - 重子树（EditorPane/Terminal/DiffPanel/TraceTimeline/SearchBar/StatusBar/monacoLoader）
 *   模块边界 stub（不镜像任何逻辑——IdeFileTree 保持真组件）；
 * - 触发确定性：reveal prop 直注 nonce / requestJump 同步 setState；无 sleep 无轮询
 *   （异步链经 await act 微任务 flush，轮数 = 链深常数——非时间窗口，无标定需求）；
 * - 基线：① 改前行为（非受控展开/无 selectedFile 消费 → 深层节点不渲染/选中不跟随=红）；
 *   ② 模块8 suite 78p/0f 零劣化；③ 既有树点击 onOpenFile 行为保全（修后腿承证）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeFileTree } from '../IdeFileTree'
import { IdePanel } from '../IdePanel'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 重子树模块边界 stub（用例②渲染 IdePanel 本体；IdeFileTree 保持真组件） ----

vi.mock('../IdeEditorPane', async () => {
  const React = await import('react')
  return {
    IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
    // stub 仅把 file prop 落到 DOM（:204 早退收敛的传导观测面）——不镜像任何编辑器逻辑
    IdeEditorPane: (props: { file?: { path?: string } | null }) =>
      React.createElement('div', { 'data-testid': 'stub-editor', 'data-path': props.file?.path ?? '' })
  }
})
vi.mock('../IdeTerminal', async () => ({ IdeTerminal: () => null }))
vi.mock('../IdeHumanTerminal', async () => ({ IdeHumanTerminal: () => null }))
vi.mock('../IdeDiffPanel', async () => ({ IdeDiffPanel: () => null }))
vi.mock('../IdeSearchBar', async () => ({ IdeSearchBar: () => null }))
vi.mock('../IdeStatusBar', async () => ({ IdeStatusBar: () => null }))
vi.mock('../monacoLoader', async () => ({ loadMonaco: async () => ({ editor: { setTheme: () => undefined } }) }))

// ---- 固定树数据表（契约驱动：listTree(root) → 该目录直接子节点；'/' 分隔） ----

const WS = 'D:/ws'
const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

const childrenOf: Record<string, IdePanelTreeNode[]> = {
  [WS]: [DIR(`${WS}/src`), FILE(`${WS}/readme.md`)],
  [`${WS}/src`]: [DIR(`${WS}/src/inner`), FILE(`${WS}/src/app.ts`)],
  [`${WS}/src/inner`]: [FILE(`${WS}/src/inner/deep.ts`)]
}

const FILE_A = `${WS}/src/app.ts`
const FILE_B = `${WS}/readme.md`
const FILE_DEEP = `${WS}/src/inner/deep.ts`

// ---- OB-28（f13 T9-J 勘察批）：真实 treeList 深度语义夹具 ----
// 主进程 treeList.ts 的层级截断形态：depth 递减到 0 时子目录 children=[]（空数组，非 undefined）——
// 首载 listTree(root,3) 的第 3 层目录节点 children=[]（截断）。既有 childrenOf 表无 children 字段
// （undefined 形态）= 通道A 盲区根源（3/3 绿而 MDLT 活测红）；本表按真实语义生成。
const WS2 = 'D:/ws2'
const FS_PHYSICAL: Record<string, IdePanelTreeNode[]> = {
  [WS2]: [DIR(`${WS2}/l1`)],
  [`${WS2}/l1`]: [DIR(`${WS2}/l1/l2`)],
  [`${WS2}/l1/l2`]: [DIR(`${WS2}/l1/l2/l3`)],
  [`${WS2}/l1/l2/l3`]: [DIR(`${WS2}/l1/l2/l3/l4`)],
  [`${WS2}/l1/l2/l3/l4`]: [FILE(`${WS2}/l1/l2/l3/l4/deep2.txt`)]
}
const FILE_DEEP2 = `${WS2}/l1/l2/l3/l4/deep2.txt`

/** 按真实 treeList 深度语义生成子树：depthLeft<1 → []（treeList.ts:22 截断语义——首载
 * listTree(root,3) 的第 3 层目录 children=[] 而非继续枚举）；递归层 depthLeft-1。 */
function childrenWithDepth(dir: string, depthLeft: number): IdePanelTreeNode[] {
  if (depthLeft < 1) return []
  return (FS_PHYSICAL[dir] ?? []).map((n) =>
    n.type === 'directory' ? { ...n, children: childrenWithDepth(n.path, depthLeft - 1) } : n
  )
}


/** listTree 调用序列记录（探头：逐级加载路径断言）。 */
const listTreeCalls: Array<[string, number | undefined]> = []
/** unwatchRoots 调用记录（探头：OB-28② 回收断言——walk 后非 roots 链目录须回收）。 */
const unwatchCalls: string[][] = []

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        // 双夹具分派（契约驱动）：WS 域 = 通道A 旧表（目录节点无 children 字段——undefined
        // 形态，保既有用例①②③）；WS2 域（含其子目录——walk 逐级 listTree 的实参就是目录
        // 路径）= 真实 treeList 深度截断语义（depth<1 → 子目录 children=[]）——用例④⑤
        // （OB-28 勘察批）。
        const tree = root === WS2 || root.startsWith(`${WS2}/`)
          ? childrenWithDepth(root, depth ?? 3)
          : (childrenOf[root] ?? [])
        return { tree }
      },
      readFile: async (path: string) => ({ content: `content:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `hash:${path}` }),
      reveal: async () => ({ status: 'ok', opened: true }),
      saveFile: async () => ({ hash: 'h' }),
      search: async () => ({ hits: [] }),
      sessionDiff: async () => ({ changed: [], baseline: null }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async (roots: string[]) => {
        unwatchCalls.push([...roots])
        return { watching: [] }
      },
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
  unwatchCalls.length = 0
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

async function rerender(node: React.ReactElement) {
  await act(async () => {
    root!.render(node)
  })
}

async function unmount() {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

/** 微任务链 flush（确定性：mock promise 逐层 resolve + 渲染跟进——非时间窗口）。 */
async function flushAsync(rounds = 6) {
  for (let i = 0; i < rounds; i++) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

/** 节点选中态断言助手（antd 公开 CSS 面：content-wrapper + ant-tree-node-selected）。 */
function isSelected(el: Element): boolean {
  const wrapper = el.closest('.ant-tree-node-content-wrapper')
  return Boolean(wrapper?.classList.contains('ant-tree-node-selected'))
}

// ---------------------------------------------------------------------------
// 用例①：reveal 时树展开到目标路径（expandedKeys 含祖先链）+ selectedKeys=目标
// 改前红形态：defaultExpandedKeys 非受控仅 root 层 + 不接 reveal → 深层节点永不渲染。
// ---------------------------------------------------------------------------

describe('E21 判据①：reveal 展开链 + 高亮（IdeFileTree 受控接线）', () => {
  it('reveal(nonce) → 深层目标节点渲染在场（祖先链展开）+ 处于选中态 + 缺失目录逐级 listTree 加载', async () => {
    const el = await mount(
      <IdeFileTree
        roots={[WS]}
        selectedFile={FILE_DEEP}
        reveal={{ path: FILE_DEEP, nonce: 1 }}
      />
    )
    await flushAsync(8)

    const deep = el.querySelector(`[data-path="${FILE_DEEP}"]`)
    // 红锚①：改前树非受控（defaultExpandedKeys 仅 root::）且不消费 reveal → src/inner 未展开 → deep.ts 不渲染
    expect(deep, '改前红：reveal 到达后树不展开到目标（expandedKeys 非受控 + 无 reveal 消费）').not.toBeNull()

    // 高亮：selectedKeys 由 selectedFile（=store.activeFile）派生
    expect(isSelected(deep!), '改前红：selectedKeys 只认本地 selectedPath，外部激活不派生').toBe(true)

    // 逐级加载序列：src 与 inner 的 children 均不在首载数据 → 须增量 listTree 补载
    const calledRoots = listTreeCalls.map(([r]) => r)
    expect(calledRoots, '改前红：无逐级加载——深层 reveal 链数据缺失无人补载').toContain(`${WS}/src`)
    expect(calledRoots).toContain(`${WS}/src/inner`)
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例②：已在 files 中的文件 reveal → activeFile 切换（IdePanel reveal effect）
// 改前红形态：:163 仅「不在 files」才 openFile（自带 active），已在 files 整块跳过 → 恒不切。
// ---------------------------------------------------------------------------

describe('E21 判据②：已打开文件再 reveal 切回 active（IdePanel reveal effect）', () => {
  it('files 预置 A/B（active=B）→ requestJump(A) → store.activeFile=A + EditorPane file prop 到位（:204 早退收敛传导）', async () => {
    idePanelStore.openFile({ path: FILE_A, content: 'a', hash: 'a', mtimeMs: 1, size: 1 })
    idePanelStore.openFile({ path: FILE_B, content: 'b', hash: 'b', mtimeMs: 2, size: 2 })
    expect(idePanelStore.getState().activeFile).toBe(FILE_B)

    const el = await mount(<IdePanel agentId="ag" sessionId="ses" />)
    await flushAsync(3)

    await act(async () => {
      idePanelStore.requestJump({ path: FILE_A, line: 2, source: 'chat_ref' })
    })
    await flushAsync(6)

    const active = idePanelStore.getState().activeFile
    expect(active, '改前红：reveal effect 仅文件不在 files 时 openFile，从不 setActiveFile → activeFile 恒 B').toBe(FILE_A)

    // 传导锚：EditorPane 的 file prop 由 activeFile 派生 → 到位后 :204 路径早退自然收敛（行高亮重放前提）
    const stub = el.querySelector('[data-testid="stub-editor"]')
    expect(stub?.getAttribute('data-path'), '改前红：file prop 不切 → IdeEditorPane reveal.path !== file.path 早退恒真').toBe(FILE_A)
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例③：树选中态由 store.activeFile 派生（单一真相源）+ 树点击行为保全
// 改前红形态：selectedKeys 只认本地 selectedPath → 外部激活（reveal/其他面）树不跟随（双源漂移）。
// ---------------------------------------------------------------------------

describe('E21 判据③：selectedKeys 单一真相源（store.activeFile 派生）', () => {
  it('selectedFile prop（=store.activeFile）变化 → 树选中态跟随；点击节点仍触发 onOpenFile（行为保全）', async () => {
    const onOpenFile = vi.fn()
    const el = await mount(
      <IdeFileTree roots={[WS]} selectedFile={null} reveal={null} onOpenFile={onOpenFile} />
    )
    await flushAsync(4)

    const readme = el.querySelector(`[data-path="${FILE_B}"]`)
    expect(readme, '首层节点应在场（首载 listTree 已 resolve）').not.toBeNull()
    expect(isSelected(readme!), '初始无激活文件 → 不选中').toBe(false)

    // 单一真相源：外部激活（如 reveal 链 setActiveFile）→ selectedFile 变化 → 树选中态跟随
    await rerender(
      <IdeFileTree roots={[WS]} selectedFile={FILE_B} reveal={null} onOpenFile={onOpenFile} />
    )
    expect(
      isSelected(readme!),
      '改前红：selectedKeys 只认本地 selectedPath——store.activeFile 派生不跟随（双状态源漂移）'
    ).toBe(true)

    // 行为保全：点击文件节点 → onOpenFile（既有 E5 入口，修复不得破坏）
    const wrapper = readme!.closest('.ant-tree-node-content-wrapper') as HTMLElement
    await act(async () => {
      wrapper.click()
    })
    expect(onOpenFile).toHaveBeenCalledWith(FILE_B)
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例④（OB-28①·T9-J.4）：真实 treeList 深度截断语义下深链 reveal 数据进场。
// 改前红形态：dirChildrenLoaded 把首载第 3 层目录 children=[]（treeList.ts:22 深度耗尽
// 截断）误判「已加载」→ walk 跳过该层 → 深层节点 mergeTreeChildren 对缺席节点 no-op
// → depth≥4 目标节点永不渲染（live 红锚：f13_t9j4_e21_red.json LEGA/LEGB）。
// ---------------------------------------------------------------------------

describe('E21 判据①（OB-28 修复）：真实截断语义（children=[]）下深链 reveal 进场', () => {
  it('首载提交后 reveal（live 世界线形态——LEG-A/B 同构）→ deep2 节点渲染在场 + 选中 + 截断层逐级补载', async () => {
    // 触发形态对齐活测：挂载期 reveal=null（首载提交），再以 nonce 变化注入 reveal——
    // 挂载时刻同帧 reveal 属首载竞态（变更档 5.3-③ 已登记：再次 reveal 自愈），不混入本判据
    const el = await mount(
      <IdeFileTree roots={[WS2]} selectedFile={null} reveal={null} />
    )
    await flushAsync(4)
    expect(listTreeCalls.map(([r]) => r), '前置：首载 listTree(WS2,3) 已提交').toContain(WS2)

    await rerender(
      <IdeFileTree roots={[WS2]} selectedFile={FILE_DEEP2} reveal={{ path: FILE_DEEP2, nonce: 1 }} />
    )
    await flushAsync(8)

    const deep2 = el.querySelector(`[data-path="${FILE_DEEP2}"]`)
    // 红锚④：改前 l3 的 children=[]（截断）被判已加载 → 跳过补载 → l4/deep2 缺席
    expect(deep2, '改前红：截断语义下深层 reveal 链数据不进场（children=[] 误判已加载）').not.toBeNull()
    expect(isSelected(deep2!), '深链目标选中态（selectedKeys 派生）').toBe(true)

    // 截断层逐级补载：l3（children=[] 截断）与 l4（补载后仍空需再验证）都必须被 listTree
    const calledRoots = listTreeCalls.map(([r]) => r)
    expect(calledRoots, '改前红：截断层 l3 不补载——children=[] 误判已加载').toContain(`${WS2}/l1/l2/l3`)
    expect(calledRoots).toContain(`${WS2}/l1/l2/l3/l4`)
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例⑤（OB-28②·T9-J.4）：walk 触发的非 roots 目录 watcher 回收。
// 改前红形态：walk 的 listTree(dir,1) 在主进程 idePanelIpc.ts:341 无条件 watchRoot(dir)
// → reveal 链目录（非 roots 成员）chokidar 挂载 + gateEvaluator.trackRoot 门控登记永久
// 累积（live 锚：LEG-B 窗口 'ide-panel root watcher started' +3 行）。修复 = walk 结束后
// 对补载目录（非 roots 成员）调 unwatchRoots 回收。
// ---------------------------------------------------------------------------

describe('E21 OB-28②：walk 后非 roots 链目录 watcher 回收', () => {
  it('深链 reveal → 补载目录经 unwatchRoots 回收（不触碰 roots 成员）', async () => {
    // 同用例④的 live 世界线形态：首载提交后注入 reveal
    const el = await mount(
      <IdeFileTree roots={[WS2]} selectedFile={null} reveal={null} />
    )
    await flushAsync(4)
    await rerender(
      <IdeFileTree roots={[WS2]} selectedFile={FILE_DEEP2} reveal={{ path: FILE_DEEP2, nonce: 1 }} />
    )
    await flushAsync(10)

    // 改前红：walk 从不调用 unwatchRoots → unwatchCalls 空
    expect(unwatchCalls.length, '改前红：walk 触发的 watcher 挂载无回收').toBeGreaterThan(0)
    const recycled = unwatchCalls.flat()
    expect(recycled, '补载的非 roots 目录必须被回收（l3/l4 均非 roots 成员）').toContain(`${WS2}/l1/l2/l3`)
    expect(recycled).toContain(`${WS2}/l1/l2/l3/l4`)
    expect(recycled, '不得回收 roots 成员（watchRoots 域——面板挂载期管理）').not.toContain(WS2)
    await unmount()
  })
})
