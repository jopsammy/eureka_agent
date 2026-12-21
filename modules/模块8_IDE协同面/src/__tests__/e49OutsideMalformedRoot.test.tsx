/**
 * F14c SB7+ · E49 —— reveal 结构前提（roots 归一 / roots 外 / 畸形根）对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261001_模块8_资源树展开加载与reveal结构前提.md（模块8-20261001-01）。
 * 对应缺陷：OB-50（U15；OB-31/E21→E25 第 3 次复发——E25 四层修复完好前提下的结构残面）。
 *
 * 红先证（I8）：本测试对改前实现跑出 RED（evidence/SB7+/SA4_e48_e49/red_e49.txt）——
 * 改前 ideTreeAncestorChain（IdeFileTree.tsx:80-97）在 findIdeTreeRoot 未命中时返回 []
 * → reveal effect（:264-265）静默早退 → 树零反馈；而编辑器链路（IdePanel.tsx:150-192）
 * 走主进程 fs 不依赖 roots ⇒ 「编辑器显示、树不动」不对称。触发面：
 * ① 目标不在任何 root 下（roots 外——合法输入无结构交代）；
 * ② root 形态畸形（如 d:sandbox 缺斜杠，SA0 实证 watchedRoots 分叉源）——
 *    E11 normalizeIdeRootPath（idePanelStore.ts:77-79）只做 `\`→`/`+去尾斜杠，无盘符
 *    缺斜杠归一 → findIdeTreeRoot（IdeFileTree.tsx:66-69）前缀匹配恒不命中。
 *
 * 注入设计（手法库 #5 契约驱动 mock + #7 变因对照 + #2 await 窗口注入〔C3 重放格〕）：
 * - 探头：DOM 公开面（outside 提示条 testid / 树 NodeTitle data-path / antd 选中态）+
 *   store roots / reveal.path + listTree 调用序列；
 * - 基线：E25 已修三形态（posix/win32/caseDrive）为对照格（改前即绿）；畸形根/roots 外
 *   为变体格（改前红）；
 * - I9 四维：入口（chat_ref/搜索/trace/编辑器联动）× 形态（posix/win32/caseDrive 对照 +
 *   outside/malformed 变体）× 深度（1/2/3+ 纯函数层全积）× 并行度（1/2 组件层）；
 * - 触发确定性：fake timers 精确推进（防抖 350ms = 300+50 / 批窗 250ms = 200+50——
 *   产品常量+余量）+ flushAsync 微任务轮（E25 同源标定法）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { idePanelStore, normalizeIdeRefPath, normalizeIdeRootPath, resetIdePanelStoreForTest } from '../idePanelStore'
import { ideTreeAncestorChain } from '../IdeFileTree'
import { IdePanel } from '../IdePanel'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 重子树模块边界 stub（不镜像任何逻辑；IdeSearchBar 保持真组件——本测入口面；
//      M3-B：IdeTraceTimeline 已删除，不再作为入口） ----

vi.mock('../IdeEditorPane', async () => {
  const React = await import('react')
  return {
    IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
    IdeEditorPane: (props: { file?: { path?: string } | null }) =>
      React.createElement('div', { 'data-testid': 'stub-editor', 'data-path': props.file?.path ?? '' })
  }
})
vi.mock('../IdeTerminal', async () => ({ IdeTerminal: () => null }))
vi.mock('../IdeHumanTerminal', async () => ({ IdeHumanTerminal: () => null }))
vi.mock('../IdeDiffPanel', async () => ({ IdeDiffPanel: () => null }))
vi.mock('../IdeStatusBar', async () => ({ IdeStatusBar: () => null }))
vi.mock('../monacoLoader', async () => ({ loadMonaco: async () => ({ editor: { setTheme: () => undefined } }) }))

// ---- 契约表 fixture ----

const SB = 'd:/sandbox' // 树侧磁盘形态（归一后）
const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

const TABLE: Record<string, IdePanelTreeNode[]> = {
  [SB]: [DIR(`${SB}/paper`), FILE(`${SB}/root.md`)],
  [`${SB}/paper`]: [FILE(`${SB}/paper/main.tex`), DIR(`${SB}/paper/figs`)],
  [`${SB}/paper/figs`]: [FILE(`${SB}/paper/figs/f1.pdf`)],
  // C3 重放格：roots 后到的外部目录（磁盘真相——mock 契约表须完备，勿缺条目）
  'e:/elsewhere': [FILE('e:/elsewhere/out.md')]
}

/** 归一后 reveal 落点（树侧磁盘形态 key）。 */
const TARGET = `${SB}/paper/main.tex`
/** roots 外目标（合法输入：会话工作区之外）。 */
const OUTSIDE = 'e:/elsewhere/out.md'

// ---- api mock（契约形；listTree 记录调用序列 = 探头） ----

const listTreeCalls: Array<[string, number | undefined]> = []

/**
 * 契约保真：Windows fs 大小写不敏感 + treeList `${root}/` 前缀拼接——
 * TABLE 查找大小写不敏感，返回节点 path 前缀按**传入 root 形态**重写
 * （真实主进程 readdir('D:/sandbox') = readdir('d:/sandbox')，节点 path 用调用形态拼接）。
 */
function tableFor(root: string): IdePanelTreeNode[] {
  const hit = Object.keys(TABLE).find((k) => k.toLowerCase() === root.toLowerCase())
  if (!hit || hit === root) return TABLE[root] ?? []
  const rel = TABLE[hit].map(function rewrite(node): IdePanelTreeNode {
    const path = node.path.replace(hit, root)
    return { ...node, path, children: node.children?.map(rewrite) }
  })
  return rel
}

function installApiMock(searchPath: string = TARGET): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        return { tree: tableFor(root) }
      },
      readFile: async (path: string) => ({ content: `content:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `hash:${path}` }),
      reveal: async () => ({ status: 'ok', opened: true }),
      saveFile: async () => ({ hash: 'h' }),
      search: async () => ({ hits: [{ path: searchPath, line: 1, text: 'hit' }], truncated: false }),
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
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
})

afterEach(() => {
  vi.useRealTimers()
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

async function flushAsync(rounds = 10): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => { await Promise.resolve() })
  }
}

function isSelected(el: Element): boolean {
  const wrapper = el.closest('.ant-tree-node-content-wrapper')
  return Boolean(wrapper?.classList.contains('ant-tree-node-selected'))
}

/** 面板挂载（roots 形态可注入——畸形/正常）。 */
async function mountPanel(rootInput: string): Promise<HTMLElement> {
  idePanelStore.addRoot(rootInput)
  const el = await mount(<IdePanel agentId="ag" sessionId="ses" />)
  await flushAsync(6)
  return el
}

/** reveal 落地断言（树形态目标 key）：节点在场 + 高亮 + 补载发生。 */
async function assertLanded(el: HTMLElement, treeKey: string): Promise<void> {
  await flushAsync(10)
  const node = el.querySelector(`[data-workspace-zone="tree"] [data-path="${treeKey}"]`)
  expect(node, `目标节点 ${treeKey} 应渲染（祖先链展开后）`).not.toBeNull()
  expect(isSelected(node!), '目标节点应高亮').toBe(true)
}

// ---------------------------------------------------------------------------
// 纯函数归因锚（第一证据——不依赖组件渲染，改前直接红）
// ---------------------------------------------------------------------------

describe('E49 纯函数：畸形根归一（改前红锚）', () => {
  it('normalizeIdeRootPath(d:sandbox) → 补盘符斜杠（改前原样透传 = 畸形根存活机理）', () => {
    expect(normalizeIdeRootPath('d:sandbox'), '改前红：无盘符缺斜杠归一').toBe('d:/sandbox')
    expect(normalizeIdeRootPath('D:\\sandbox\\'), '反斜杠+尾斜杠混合形态幂等归一').toBe('D:/sandbox')
    expect(normalizeIdeRootPath('d:/sandbox'), '已归一形态幂等').toBe('d:/sandbox')
    expect(normalizeIdeRootPath('C:/'), '盘根归一稳定').toBe('C:/')
    expect(normalizeIdeRootPath('/srv/share'), '非盘符路径不受扰').toBe('/srv/share')
  })

  it('normalizeIdeRefPath(d:sandbox\\paper\\x.md) → 盘符斜杠 + 正斜杠双归一（改前仅反斜杠归一）', () => {
    expect(normalizeIdeRefPath('d:sandbox\\paper\\x.md'), '改前红：目标畸形形态残留 d: 无斜杠').toBe('d:/sandbox/paper/x.md')
    expect(normalizeIdeRefPath('d:\\sandbox\\x.md'), 'E25 已修形态不回归').toBe('d:/sandbox/x.md')
  })

  it('ideTreeAncestorChain：畸形 root 输入 + 正常形态目标 → 链非空（改前 [] = R4 早退机理）', () => {
    expect(ideTreeAncestorChain('d:/sandbox/paper/x.md', ['d:sandbox']), '改前红：root 畸形 → 前缀匹配恒不命中 → 链空')
      .toEqual([`root::${SB}`, `${SB}/paper`])
  })

  it('ideTreeAncestorChain：畸形目标输入 + 正常 root → 链非空（改前 []）', () => {
    expect(ideTreeAncestorChain('d:sandbox/paper/x.md', [SB]), '改前红：目标 d: 无斜杠不命中 root::d:/sandbox')
      .toEqual([`root::${SB}`, `${SB}/paper`])
  })

  it('深度维度全积：链长 = 祖先目录数（depth 1 / 2 / 3）', () => {
    // depth 1：root 直下文件 → 链只含 root 键
    expect(ideTreeAncestorChain('d:/sandbox/root.md', [SB])).toEqual([`root::${SB}`])
    // depth 2
    expect(ideTreeAncestorChain('d:/sandbox/paper/main.tex', [SB])).toEqual([`root::${SB}`, `${SB}/paper`])
    // depth 3
    expect(ideTreeAncestorChain('d:/sandbox/paper/figs/f1.pdf', [SB])).toEqual([`root::${SB}`, `${SB}/paper`, `${SB}/paper/figs`])
  })
})

// ---------------------------------------------------------------------------
// 组件层：入口 × 形态 × 深度 × 并行度（I9 矩阵格；完整表落 evidence I9_matrix.md）
// ---------------------------------------------------------------------------

describe('E49 组件：畸形根（chat_ref × malformedRoot × depth2 × 并行1 = 人类真实格）', () => {
  it('addRoot(d:sandbox) → roots 归一 + reveal 落地（改前红：链空早退，树零反馈）', async () => {
    installApiMock()
    const el = await mountPanel('d:sandbox')
    // roots 归一断言（store 层——watchedRoots 分叉根因收敛）
    expect(idePanelStore.getState().roots, '改前红：addRoot 原样透传畸形形态').toEqual([SB])

    await act(async () => {
      idePanelStore.requestJump({ path: 'D:/sandbox/paper/main.tex', line: 1, source: 'chat_ref' })
    })
    await assertLanded(el, TARGET)
    // 补载确实发生（I7：动作确实发生）
    expect(listTreeCalls.map(([r]) => r)).toContain(`${SB}/paper`)
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('畸形目标（d:sandbox 反斜杠混合）× 正常 root → 落地（入口归一 + root 侧双保险）', async () => {
    installApiMock()
    const el = await mountPanel('D:\\sandbox\\')
    // E11 归一保留生产者大小写（E25：大小写对齐由树侧匹配兜底，不折叠形态）
    expect(idePanelStore.getState().roots).toEqual(['D:/sandbox'])
    await act(async () => {
      idePanelStore.requestJump({ path: 'd:sandbox\\paper\\main.tex', line: 1, source: 'chat_ref' })
    })
    // 树侧 key = root 实际形态（D:）前缀拼接（treeList `${root}/` 契约——mock 前缀重写保真）
    await assertLanded(el, 'D:/sandbox/paper/main.tex')
    await act(async () => { root?.unmount() })
    container.remove()
  })
})

describe('E49 组件：roots 外显式交代（改前红：链空静默早退）', () => {
  it('chat_ref × outside × depth2 × 并行1 → outside 提示条在场 + 编辑器照常（不对称收敛）', async () => {
    installApiMock()
    const el = await mountPanel(SB)
    await act(async () => {
      idePanelStore.requestJump({ path: OUTSIDE, line: 1, source: 'chat_ref' })
    })
    await flushAsync(10)

    // 红断言：树侧必须有结构交代（改前：reveal effect :265 直接 return，零反馈）
    const banner = el.querySelector('[data-testid="ide-panel-tree-reveal-outside"]')
    expect(banner, '改前红：目标不在 roots 下 → 链空 → 静默早退，无任何可观测面').not.toBeNull()
    expect(banner!.textContent, '提示条须含目标尾段').toContain('out.md')
    // 编辑器照常打开（既有行为——不对称的另一侧）
    expect(el.querySelector('[data-testid="stub-editor"]')?.getAttribute('data-path'), '编辑器链路不依赖 roots，照常打开').toBe(OUTSIDE)
    // 不自动扩张 watcher 面（挂载须人类显式动作——按钮存在但未自动触发）
    expect(listTreeCalls.map(([r]) => r), '不得自动拉取 roots 外目录').not.toContain('e:/elsewhere')
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('outside 提示条「挂载为根」按钮 → onAddRoot 人类显式动作接线（E14 复用）', async () => {
    installApiMock()
    const el = await mountPanel(SB)
    await act(async () => {
      idePanelStore.requestJump({ path: OUTSIDE, line: 1, source: 'chat_ref' })
    })
    await flushAsync(10)
    const btn = el.querySelector('[data-testid="ide-panel-tree-outside-mount"]') as HTMLElement | null
    expect(btn, '挂载按钮应在场（人类显式扩张入口）').not.toBeNull()
    await act(async () => {
      btn!.click()
    })
    await flushAsync(6)
    // watchRoots/addRoot 链路接通（handleAddRoot → addRoot → roots 扩张）
    expect(idePanelStore.getState().roots, '挂载后 roots 收编外部目录').toContain('e:/elsewhere')
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('search × outside（入口正交格）→ 提示条在场', async () => {
    installApiMock(OUTSIDE)
    const el = await mountPanel(SB)
    const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
    expect(input, '搜索输入框应在场（真组件·I7）').not.toBeNull()
    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
      setter?.call(input, 'out')
      input.dispatchEvent(new Event('input', { bubbles: true }))
    })
    await act(async () => { await vi.advanceTimersByTimeAsync(350) }) // 防抖 300+50（产品常量+余量）
    const hit = await (async () => {
      let node: Element | null = null
      for (let i = 0; i < 10 && !node; i += 1) {
        node = el.querySelector('[data-testid="ide-panel-search-hit"]')
        if (!node) await act(async () => { await Promise.resolve() })
      }
      return node
    })()
    expect(hit, '搜索命中应在场（I7）').not.toBeNull()
    await act(async () => { (hit as HTMLElement).click() })
    await flushAsync(10)
    expect(el.querySelector('[data-testid="ide-panel-tree-reveal-outside"]'), '改前红：搜索入口 roots 外同样静默').not.toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('trace 入口退役（M3-B 时间线下线）→ addTraceEvent 后时间线锚点缺席（改前红）', async () => {
    installApiMock()
    const el = await mountPanel('d:sandbox')
    idePanelStore.addTraceEvent({
      kind: 'edit',
      path: 'D:/sandbox/paper/main.tex',
      agent: 'main',
      session_id: 'ses-e49',
      summary: 'edit',
      ts: '2026-10-01T00:00:00.000Z',
      event_id: 'evt-e49'
    })
    await act(async () => { await vi.advanceTimersByTimeAsync(250) }) // 批窗 200+50
    await flushAsync(4)
    expect(
      el.querySelector('[data-testid="ide-panel-timeline-item"], [data-testid="ide-panel-timeline"]'),
      '改前红：trace 条目在场（时间线渲染）；M3-B 后必须缺席'
    ).toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })
})

describe('E49 组件：并行度与重放', () => {
  it('并行度 2：双 jump 连发 → 最终态唯一（后发落地 + 无 outside 误报 + 无中间态残留）', async () => {
    installApiMock()
    const el = await mountPanel(SB)
    await act(async () => {
      idePanelStore.requestJump({ path: 'd:/sandbox/root.md', line: 1, source: 'chat_ref' })
      idePanelStore.requestJump({ path: 'D:/sandbox/paper/main.tex', line: 3, source: 'chat_ref' })
    })
    await flushAsync(12)
    // 后发 nonce 生效（最终态唯一确定）
    expect(idePanelStore.getState().reveal?.path?.toLowerCase()).toBe(TARGET.toLowerCase())
    await assertLanded(el, TARGET)
    // 连发不产生 outside 误报（两目标均在 root 下）
    expect(el.querySelector('[data-testid="ide-panel-tree-reveal-outside"]'), '连发不得误报 roots 外').toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('C3 重放格：reveal 先于 roots 到达（roots 空 → 不误报 outside；roots 后到 → 落地且误报清除）', async () => {
    installApiMock()
    const el = await mount(<IdePanel agentId="ag" sessionId="ses" />)
    await flushAsync(4)
    expect(el.querySelector('[data-testid="ide-panel-tree-empty"]'), '前置：roots 未就绪 → 树空态').not.toBeNull()

    await act(async () => {
      idePanelStore.requestJump({ path: OUTSIDE, line: 1, source: 'chat_ref' })
    })
    await flushAsync(6)
    // roots 空 = E25 C3 悬挂格（结构前提缺失 ≠ 目标在范围外）——不提示防误报闪烁
    expect(el.querySelector('[data-testid="ide-panel-tree-reveal-outside"]'), 'roots 空窗口不得误报 outside').toBeNull()

    await act(async () => {
      idePanelStore.addRoot('e:/elsewhere') // 目标所在 root 后到（E25 C3 悬挂格语义）
    })
    await flushAsync(10)
    // roots 后到重放 → 落地（E25 C3 语义保持）
    await assertLanded(el, OUTSIDE)
    expect(el.querySelector('[data-testid="ide-panel-tree-reveal-outside"]'), '落地后误报清除').toBeNull()
    await act(async () => { root?.unmount() })
    container.remove()
  })

  it('编辑器联动入口：树节点点击 → 编辑器打开 + 树高亮派生（malformed root 下回归格）', async () => {
    installApiMock()
    const el = await mountPanel('d:sandbox')
    await flushAsync(4)
    // 展开第一层（paper 在首载 depth3 内已载）
    const title = el.querySelector(`[data-workspace-zone="tree"] [data-path="${SB}/root.md"]`)
    expect(title, '前置：root 直下文件在场（I7）').not.toBeNull()
    await act(async () => { (title as HTMLElement).click() })
    await flushAsync(6)
    // 编辑器联动：点击 → onOpenFile → activeFile（编辑器侧显示）
    expect(el.querySelector('[data-testid="stub-editor"]')?.getAttribute('data-path')).toBe(`${SB}/root.md`)
    // 树高亮派生（selectedFile ← activeFile 单一真相源）
    const node = el.querySelector(`[data-workspace-zone="tree"] [data-path="${SB}/root.md"]`)!
    expect(isSelected(node), '编辑器联动入口：树侧高亮派生').toBe(true)
    await act(async () => { root?.unmount() })
    container.remove()
  })
})
