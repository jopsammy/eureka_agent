/**
 * f13-infra-sweep T9-N3 · E25 —— reveal 入口×形态 正交矩阵对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20260929_模块8_E25reveal入口归一化.md（模块8-20260929-03）。
 * 权威判据：本档 §1.2/§1.3——前次假闭合归因 = 入口覆盖偏差（E21 fixture 全正斜杠，
 * 「形态」维从未进矩阵；人类真实入口 chat_ref 是唯一无归一化入口）。
 *
 * 红先证（I8）：本测试先对改前实现跑出 RED（test_reports/f13_t9n_e25_red.txt）——
 * 改前 requestJump 原样入态（idePanelStore.ts:277-283）+ ideTreeAncestorChain 前斜杠
 * 严格 startsWith（IdeFileTree.tsx:63）→ 反斜杠/盘符大小写形态 root 不命中 → 链空
 * （ideTreeAncestorChain 返回 []）→ reveal effect :203 早退 → 树不定位/不展开/无高亮。
 *
 * 注入设计（手法库 #5 契约驱动 mock + #7 变因对照）：
 * - 探头：DOM 快照（树侧磁盘形态 key 的 NodeTitle 在场 = 祖先链已展开才渲染；antd
 *   ant-tree-node-selected = 公开选中态）+ listTree 调用序列（逐级补载）+ store
 *   reveal.path（入口归一化收口观测面）；
 * - 基线（posix 格）：改前行为快照——同链路同断言下 posix 形态改前即绿（对照通道：
 *   证明变体格之红来自形态缺陷而非测试基建缺陷）；
 * - 入口真实性：搜索格经真组件（IdeSearchBar 防抖→点击 hit）注入；chat_ref 格
 *   requestJump 直调 = ClickableFilePath.tsx:41-43 的等价载荷（组件层人类入口由通道 B
 *   活测覆盖——payload 形态是本测目标）；**M3-B 更新：trace 入口（时间线条目）随
 *   时间线下线退役**——矩阵收敛为 chat_ref×search 入口，另加「时间线入口退役」断言格；
 * - 触发确定性：fake timers 精确推进（advanceTimersByTimeAsync——产品常量定时器必到期，
 *   非概率等待）：防抖推进 350ms = IdeSearchBar 产品常量 300ms + 50 余量；批窗推进
 *   250ms = BATCH_WINDOW_MS 产品常量 200ms + 50 余量；flushAsync(10) 轮 = walk 两级
 *   listTree 逐级 merge/setState/render 微任务链深（≈5 轮实测）× 2 安全系数。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { ideTreeAncestorChain } from '../IdeFileTree'
import { IdePanel } from '../IdePanel'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 重子树模块边界 stub（不镜像任何逻辑；IdeSearchBar 保持真组件——本测入口面） ----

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

// ---- 固定树数据表（契约驱动：树侧节点 key 恒为磁盘正斜杠形态——treeList.ts:28,36 生态） ----

const WS3 = 'D:/ws3'
const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

const childrenOf: Record<string, IdePanelTreeNode[]> = {
  [WS3]: [DIR(`${WS3}/src`), FILE(`${WS3}/readme3.md`)],
  [`${WS3}/src`]: [DIR(`${WS3}/src/inner`), FILE(`${WS3}/src/app3.ts`)],
  [`${WS3}/src/inner`]: [FILE(`${WS3}/src/inner/deep3.ts`)]
}

/** 树侧磁盘形态目标 key（断言一律用树形态——入口形态 ≠ 树形态正是本测要害）。 */
const DEEP3 = `${WS3}/src/inner/deep3.ts`

/** 入口形态变体（人类世界线 payload 形态——agent 工具输出）：
 *  posix=正斜杠（基线格） / win32=反斜杠（人类真实格） / caseDrive=盘符大小写漂移格。 */
const VARIANTS = {
  posix: 'D:/ws3/src/inner/deep3.ts',
  win32: 'D:\\ws3\\src\\inner\\deep3.ts',
  caseDrive: 'd:/ws3/src/inner/deep3.ts'
} as const
type VariantName = keyof typeof VARIANTS

// ---- api mock（契约形；search/reveal/readFile/listTree 记录调用序列 = 探头） ----

const listTreeCalls: Array<[string, number | undefined]> = []

function installApiMock(searchPath: string): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        return { tree: childrenOf[root] ?? [] }
      },
      readFile: async (path: string) => ({ content: `content:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `hash:${path}` }),
      reveal: async () => ({ status: 'ok', opened: true }),
      saveFile: async () => ({ hash: 'h' }),
      search: async () => ({ hits: [{ path: searchPath, line: 1, text: 'hit-deep3' }], truncated: false }),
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
  // 仅 fake 这两个定时器面（防抖 300ms / 批窗 200ms）——Date/rAF 保真，antd 渲染不受扰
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

/** 微任务链 flush（确定性：mock promise 逐层 resolve + 渲染跟进——非时间窗口）。 */
async function flushAsync(rounds = 10) {
  for (let i = 0; i < rounds; i++) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

/** 节点选中态断言助手（antd 公开 CSS 面）。 */
function isSelected(el: Element): boolean {
  const wrapper = el.closest('.ant-tree-node-content-wrapper')
  return Boolean(wrapper?.classList.contains('ant-tree-node-selected'))
}

/** 矩阵格统一断言（四证据）：
 *  a) store reveal.path 已归一为树形态（入口收口观测面）；
 *  b) 树侧磁盘形态目标节点 DOM 在场（祖先链展开后才渲染）；
 *  c) 目标节点选中态（高亮）；
 *  d) walk 逐级补载序列（深层目录数据进场）。 */
async function assertRevealLanded(el: HTMLElement): Promise<void> {
  await flushAsync(10)
  const revealPath = idePanelStore.getState().reveal?.path
  // a) 入口归一化收口 = 反斜杠消除 + 与树形态大小写不敏感等值（大小写对齐由树侧匹配
  //    兜底——见 b/c/d；入口层不强制盘符大小写，roots 形态由生产者决定不可单侧对齐）
  expect(revealPath, 'a) 入口归一化收口：reveal.path 不得残留反斜杠').not.toContain('\\')
  expect(revealPath?.toLowerCase(), 'a) reveal.path 与树侧目标大小写不敏感等值').toBe(DEEP3.toLowerCase())
  // E37 限定树 zone 内查询：ContentZone 先渲染后，stub-editor（IdeEditorPane 测试替身）
  // 也携带 [data-path=activeFile]——裸 [data-path] 查询按文档序命中 stub-editor 而非
  // 树节点（caseDrive 格因盘符大小写字面不等而幸免）。收窄到树 zone 恢复唯一锚。
  const deep3 = el.querySelector(`[data-workspace-zone="tree"] [data-path="${DEEP3}"]`)
  expect(deep3, 'b) 改前红：反斜杠/大小写形态 root 不命中 → 链空 → 深层节点永不渲染').not.toBeNull()
  expect(isSelected(deep3!), 'c) 改前红：selectedKeys 精确匹配树形态 → 入口形态不命中 → 无高亮').toBe(true)
  const called = listTreeCalls.map(([r]) => r)
  expect(called, 'd) 改前红：链空早退 → 缺失目录无人补载').toContain(`${WS3}/src`)
  expect(called).toContain(`${WS3}/src/inner`)
}

/** 面板挂载（roots 预置 = 人类常态：Dock 常驻、roots 先就绪）。 */
async function mountPanel(): Promise<HTMLElement> {
  idePanelStore.addRoot(WS3)
  const el = await mount(<IdePanel agentId="ag" sessionId="ses" />)
  await flushAsync(6)
  return el
}

/** 搜索入口注入（真组件链路：输入 → 防抖 300ms → hits → 点击 → onJump → requestJump）。 */
async function jumpViaSearch(el: HTMLElement): Promise<void> {
  const input = el.querySelector('[data-testid="ide-panel-search-input"]') as HTMLInputElement
  expect(input, '搜索输入框应在场（真组件）').not.toBeNull()
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
    setter?.call(input, 'deep3')
    input.dispatchEvent(new Event('input', { bubbles: true }))
  })
  // 防抖推进 350ms = IdeSearchBar 产品常量 300ms + 50 余量（fake timers 精确推进，非概率等待）
  await act(async () => {
    await vi.advanceTimersByTimeAsync(350)
  })
  const hit = await (async () => {
    let node: Element | null = null
    for (let i = 0; i < 10 && !node; i += 1) {
      node = el.querySelector('[data-testid="ide-panel-search-hit"]')
      if (!node) await act(async () => { await Promise.resolve() })
    }
    return node
  })()
  expect(hit, '防抖到期后搜索命中应在场').not.toBeNull()
  await act(async () => {
    ;(hit as HTMLElement).click()
  })
}

/** trace 入口退役断言注入（M3-B：addTraceEvent → 批窗 flush → 时间线锚点必须缺席）。 */
async function expectTraceEntryRetired(el: HTMLElement, path: string): Promise<void> {
  idePanelStore.addTraceEvent({
    kind: 'edit',
    path,
    agent: 'main',
    session_id: 'ses-trace',
    summary: 'edit deep3',
    ts: '2026-09-29T00:00:00.000Z',
    event_id: `evt-${path}`
  })
  // 批窗推进 250ms = BATCH_WINDOW_MS 产品常量 200ms + 50 余量
  await act(async () => {
    await vi.advanceTimersByTimeAsync(250)
  })
  await flushAsync(4)
  expect(
    el.querySelector('[data-testid="ide-panel-timeline-item"], [data-testid="ide-panel-timeline"]'),
    '改前红：时间线在场（trace 条目驱动渲染）——M3-B 后必须缺席'
  ).toBeNull()
}

// ---------------------------------------------------------------------------
// 纯函数归因锚（第一证据——不依赖组件渲染，改前直接红）
// ---------------------------------------------------------------------------

describe('E25 纯函数：ideTreeAncestorChain 形态覆盖（改前红锚）', () => {
  it('反斜杠形态 → 祖先链非空（改前返回 [] = 树不定位的直接机理）', () => {
    const chain = ideTreeAncestorChain(VARIANTS.win32, [WS3])
    expect(chain, '改前红：path.startsWith(`${r}/`) 对反斜杠恒 false → 链空').toEqual([`root::${WS3}`, `${WS3}/src`, `${WS3}/src/inner`])
  })

  it('盘符大小写漂移形态 → 祖先链非空（改前返回 []）', () => {
    const chain = ideTreeAncestorChain(VARIANTS.caseDrive, [WS3])
    expect(chain, '改前红：大小写敏感 startsWith 对 d:/ vs D:/ 恒 false → 链空').toEqual([`root::${WS3}`, `${WS3}/src`, `${WS3}/src/inner`])
  })

  it('正斜杠形态 → 链不变（对照格：证明变体格之红非测试基建缺陷）', () => {
    expect(ideTreeAncestorChain(VARIANTS.posix, [WS3])).toEqual([`root::${WS3}`, `${WS3}/src`, `${WS3}/src/inner`])
  })
})

// ---------------------------------------------------------------------------
// 矩阵本体：入口（chat_ref / search / trace）× 形态（posix / win32 / caseDrive）
// ---------------------------------------------------------------------------

describe.each([
  ['chat_ref（对话流·人类真实入口 = ClickableFilePath:41-43 等价载荷）', 'chat_ref'],
  ['search（搜索命中·真组件链路）', 'search']
] as const)('E25 矩阵·%s', (_label, entry) => {

  it.each([
    ['posix 正斜杠（基线对照格——改前应绿）', 'posix'],
    ['win32 反斜杠（人类真实格——改前红）', 'win32'],
    ['caseDrive 盘符大小写（改前红）', 'caseDrive']
  ] as const)('形态 %s', async (_vLabel, variant: VariantName) => {
    installApiMock(VARIANTS[variant])
    const el = await mountPanel()

    if (entry === 'chat_ref') {
      await act(async () => {
        idePanelStore.requestJump({ path: VARIANTS[variant], line: 1, source: 'chat_ref' })
      })
    } else {
      await jumpViaSearch(el)
    }

    await assertRevealLanded(el)
    await act(async () => {
      root?.unmount()
    })
    container.remove()
  })
})

describe('E25 M3-B：trace 入口退役（时间线下线）', () => {
  it('addTraceEvent + 批窗 flush → 时间线锚点缺席（不再作为 reveal 入口；改前红）', async () => {
    installApiMock(VARIANTS.posix)
    const el = await mountPanel()
    await expectTraceEntryRetired(el, VARIANTS.posix)
    await act(async () => {
      root?.unmount()
    })
    container.remove()
  })
})

// ---------------------------------------------------------------------------
// C3：reveal 早于 roots 就绪（悬挂格——nonce 驱动不重放 → reveal 静默丢失）
// ---------------------------------------------------------------------------

describe('E25 C3：reveal 先于 roots 到达（悬挂格）', () => {
  it('requestJump(反斜杠) 先行 → roots 后进场 → reveal 必须落地（改前红：链空早退后永不重放）', async () => {
    installApiMock(VARIANTS.win32)
    const el = await mount(<IdePanel agentId="ag" sessionId="ses" />)
    await flushAsync(4)
    expect(el.querySelector('[data-testid="ide-panel-tree-empty"]'), '前置：roots 未就绪 → 树空态').not.toBeNull()

    await act(async () => {
      idePanelStore.requestJump({ path: VARIANTS.win32, line: 1, source: 'chat_ref' })
    })
    await flushAsync(4)

    // roots 后到（面板首开窗口：session.accessible_paths 同步）
    await act(async () => {
      idePanelStore.addRoot(WS3)
    })
    await assertRevealLanded(el)
    await act(async () => {
      root?.unmount()
    })
    container.remove()
  })
})
