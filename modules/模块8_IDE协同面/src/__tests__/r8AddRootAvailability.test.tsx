/**
 * F21 R8-4 —— IDE 文件树「添加外部 root」可达性/可用性 对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261007_模块8_IDE添加root可达性修复.md（模块8-20261007-01）。
 * 人类反馈（2026-10-07 原话保真）：「ide内明显不能添加其他的root；这导致我也无法实际试用」。
 *
 * 红先证（改前红锚，证据 test_reports/f21/r8/impl/ide-root/red_prefix_run.txt）：
 * ① 硬闸门缺陷：改前 IdePanel.tsx:372-382 `handleAddRoot` 以 `watchRoots` 为硬闸门
 *    （成功才 addRoot）；watcher 宿主不可用（人类 dev-100 实证：watch-roots handler
 *    三连败，`start_dev_dev-100.log` 01:21:19 / 01:22:14 / 01:22:20）→ 添加 root
 *    100% 失败，且 listTree 同实例可降级为可读（E48）——不对称缺陷。
 * ② 失败反馈：catch 吞错只发通用文案（IdePanel.tsx:378），原因不可辨。
 * ③ 入口位置：有 root 时仅树列底部一处（IdeFileTree.tsx:588），区头无入口。
 * ④ 输入体验：Modal 仅裸 Input（:482-496），无浏览、无空/相对路径校验；
 *    归一化只在 store 层（入口把畸形形态直送 watchRoots——E49 已登记的 watchedRoots 分叉源）。
 *
 * 注入设计（popper-sword-coding 手法库 #5 契约驱动 mock + #7 变因对照 + 真实环境形态复刻）：
 * - 探头：DOM 公开面（header 锚 / Modal 输入 / inline 错误 / 降级条 / roots store）+ listTree /
 *   watchRoots 调用序列；
 * - 基线（对照格）：watchRoots 正常 + 路径合法 → 改前即绿；watch 故障格（人类 dev-100 形态）
 *   = 改前红；
 * - 触发确定性：结构性 click（antd 按钮）+ 受控输入（原型 setter + input 事件）+ flushAsync
 *   微任务轮（E48/E49 同源标定法），无 sleep 撞概率。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdePanel } from '../IdePanel'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 重子树模块边界 stub（与 e49 先例同款；IdeFileTree 保持真组件——被测面） ----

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

const WS_ROOT = 'D:/ws-root'
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

/** 磁盘真相表（listTree 契约返回——新 root 返回一个小树）。 */
const TABLE: Record<string, IdePanelTreeNode[]> = {
  [WS_ROOT]: [FILE(`${WS_ROOT}/readme.md`)]
}

function treeFor(root: string): IdePanelTreeNode[] {
  return TABLE[root] ?? [FILE(`${root}/picked.md`)]
}

// ---- api mock（契约形；listTree/watchRoots 调用序列 = 探头；故障/降级注入开关） ----

const listTreeCalls: Array<[string, number | undefined]> = []
const watchRootsCalls: string[][] = []
const notFoundRoots = new Set<string>()
const degradedRoots = new Set<string>()
let watchRootsFails = false
let browsePick: string | null = null
let hasFileApi = false

/** 人类 dev-100 实证形态：watcher 宿主 fork 入口缺失 → watchRoots IPC reject（原文形态）。 */
const WATCHER_HOST_ERROR =
  "Error invoking remote method 'ide-panel:watchRoots': Error: [watcherHost] fork 入口缺失（tried: d:\\eureka_agent\\cherry-studio-v1.9\\out-offset-100\\modules\\模块9_IDE监视宿主\\dist\\host\\watcherHost.js）——G-1b R-A 红锚形态，禁止假就绪"

function installApiMock(): void {
  const fileApi = hasFileApi
    ? {
        selectFolder: vi.fn(async () => browsePick)
      }
    : undefined
  ;(window as unknown as { api?: unknown }).api = {
    ...(fileApi ? { file: fileApi } : {}),
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        listTreeCalls.push([root, depth])
        if (notFoundRoots.has(root)) {
          throw new Error(
            `Error invoking remote method 'ide-panel:listTree': Error: [IDE_PANEL_NOT_FOUND] root 不可枚举: ${root}`
          )
        }
        if (degradedRoots.has(root)) {
          return { tree: treeFor(root), degraded: { capability: 'watch' as const, reason: 'watcher host unavailable (injected)' } }
        }
        return { tree: treeFor(root) }
      },
      readFile: async (path: string) => ({ content: `content:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `hash:${path}` }),
      saveFile: async () => ({ hash: 'h' }),
      reveal: async () => ({ status: 'ok', opened: true }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: [], baseline: null }),
      watchRoots: async (roots: string[]) => {
        watchRootsCalls.push([...roots])
        if (watchRootsFails) throw new Error(WATCHER_HOST_ERROR)
        return { watching: [...roots] }
      },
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
  watchRootsCalls.length = 0
  notFoundRoots.clear()
  degradedRoots.clear()
  watchRootsFails = false
  browsePick = null
  hasFileApi = false
})

afterEach(async () => {
  if (root) {
    await act(async () => { root?.unmount() })
    root = null
  }
  container?.remove()
  document.querySelectorAll('.ant-modal-root').forEach((n) => n.remove())
})

let container: HTMLDivElement
let root: Root | null = null

async function flushAsync(rounds = 12): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => { await Promise.resolve() })
  }
}

/** 面板挂载（roots 形态注入）。 */
async function mountPanel(roots: string[]): Promise<HTMLElement> {
  for (const r of roots) idePanelStore.addRoot(r)
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdePanel agentId="ag" sessionId="ses" />)
  })
  await flushAsync(8)
  return container
}

function addRootEntry(el: HTMLElement): HTMLElement | null {
  return el.querySelector('[data-testid="ide-panel-add-root"]') as HTMLElement | null
}

async function openAddModal(el: HTMLElement): Promise<void> {
  const btn = addRootEntry(el)
  expect(btn, '器械自检：添加 root 入口应在场（观测动作发生性）').not.toBeNull()
  await act(async () => { btn!.click() })
  await flushAsync(8)
  const input = document.querySelector('[data-testid="ide-panel-add-root-input"]')
  expect(input, '器械自检：Modal 输入框应在场（观测动作发生性）').not.toBeNull()
}

async function typePath(value: string): Promise<void> {
  const host = document.querySelector('[data-testid="ide-panel-add-root-input"]') as HTMLElement
  const input = (host.querySelector('input') ?? host) as HTMLInputElement
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
    setter?.call(input, value)
    input.dispatchEvent(new window.Event('input', { bubbles: true }))
  })
}

async function clickModalOk(): Promise<void> {
  const ok = document.querySelector('.ant-modal-footer .ant-btn-primary') as HTMLElement | null
  expect(ok, '器械自检：Modal 确认按钮应在场').not.toBeNull()
  await act(async () => { ok!.click() })
  await flushAsync(14)
}

function inputValue(): string {
  const host = document.querySelector('[data-testid="ide-panel-add-root-input"]') as HTMLElement | null
  if (!host) return ''
  const input = (host.querySelector('input') ?? host) as HTMLInputElement
  return input.value
}

// ---------------------------------------------------------------------------
// R8-4-① 入口可达性（改前红：有 root 时区头无入口，仅树列底部一处）
// ---------------------------------------------------------------------------

describe('R8-4-① 入口可达性', () => {
  it('有 root 时：树区头部常驻「添加 root」入口在场（改前红：仅底部一处）', async () => {
    installApiMock()
    const el = await mountPanel([WS_ROOT])
    const header = el.querySelector('[data-testid="ide-panel-tree-header"]')
    expect(header, '改前红：树区头部无容器锚（入口仅在树列底部）').not.toBeNull()
    const headerEntry = el.querySelector('[data-testid="ide-panel-tree-header"] [data-testid="ide-panel-add-root"]')
    expect(headerEntry, '改前红：区头入口不在场').not.toBeNull()
    // 入口可打开 Modal（可达性闭环——非只渲染不可用）
    await openAddModal(el)
  })

  it('空态：CTA 保留 + 可打开 Modal（回归锁）', async () => {
    installApiMock()
    const el = await mountPanel([])
    expect(addRootEntry(el), '空态 CTA 应在场').not.toBeNull()
    await openAddModal(el)
  })
})

// ---------------------------------------------------------------------------
// R8-4-② watch 故障不阻断添加（核心缺陷：改前硬闸门 → 人类 dev-100 无法添加）
// ---------------------------------------------------------------------------

describe('R8-4-② watch 宿主不可用（人类 dev-100 形态）不阻断添加', () => {
  it('watchRoots reject（fork 入口缺失）+ 路径可读 → root 照常添加 + 降级条呈现（改前红：硬闸门丢弃）', async () => {
    watchRootsFails = true
    degradedRoots.add('D:/ws-ext')
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    await typePath('D:\\ws-ext')
    await clickModalOk()

    // 核心红断言：路径可读即应添加（改前：watchRoots 失败 → addRoot 不被调用 → roots 不含）
    expect(idePanelStore.getState().roots, '改前红：watch 故障被当硬闸门 → root 永不添加').toContain('D:/ws-ext')
    // 降级显式呈现（E48 降级条——watcher 不可用 = 可读但无自动刷新）
    const banner = el.querySelector('[data-testid="ide-panel-tree-degraded"]')
    expect(banner, '降级条应在场（watch 不可用不静默）').not.toBeNull()
    expect(banner!.textContent, '降级条须含降级目录').toContain('D:/ws-ext')
  })

  it('watchRoots reject + 路径可读无降级 → 仍添加成功（watch 面故障不得阻断树面）', async () => {
    watchRootsFails = true
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    await typePath('D:/ws-ok')
    await clickModalOk()

    expect(idePanelStore.getState().roots, '改前红：watch 面故障阻断树面添加').toContain('D:/ws-ok')
    expect(listTreeCalls.map(([r]) => r), '校验/首载 listTree 确实发生（观测动作发生性）').toContain('D:/ws-ok')
  })
})

// ---------------------------------------------------------------------------
// R8-4-③ 失败原因透出（改前红：通用文案吞原因）
// ---------------------------------------------------------------------------

describe('R8-4-③ 失败原因透出（路径问题 vs watch 问题可辨）', () => {
  it('路径不存在（NOT_FOUND）→ 失败原因含路径 + root 不添加 + Modal 保持打开（改前红：静默收编/无原因）', async () => {
    notFoundRoots.add('D:/nope')
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    await typePath('D:/nope')
    await clickModalOk()

    const err = document.querySelector('[data-testid="ide-panel-add-root-error"]')
    expect(err, '改前红：失败无原因面（通用 toast 后 Modal 直接关闭）').not.toBeNull()
    expect(err!.textContent, '失败原因须含具体路径（区分哪条路径失败）').toContain('D:/nope')
    expect(idePanelStore.getState().roots, '非法路径不得收编').not.toContain('D:/nope')
    // Modal 保持打开（人类可修正后重试——非关闭重开）
    expect(document.querySelector('[data-testid="ide-panel-add-root-input"]'), 'Modal 应保持打开').not.toBeNull()
  })
})

// ---------------------------------------------------------------------------
// R8-4-④ 路径归一与校验（改前红：畸形形态直送 watchRoots / 相对路径静默收编）
// ---------------------------------------------------------------------------

describe('R8-4-④ 路径归一与校验', () => {
  it('畸形盘符（d:sandbox）→ 归一后才进链路（改前红：原样直送 watchRoots——E49 watchedRoots 分叉源）', async () => {
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    await typePath('d:sandbox')
    await clickModalOk()

    expect(idePanelStore.getState().roots, '归一形态入 store（基线）').toContain('d:/sandbox')
    expect(
      watchRootsCalls.some((call) => call.includes('d:sandbox')),
      '改前红：畸形形态直送 watchRoots（分叉源）'
    ).toBe(false)
  })

  it('相对路径（sandbox）→ 拒绝 + inline 错误（改前红：watch 成功即静默收编相对路径）', async () => {
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    await typePath('sandbox')
    await clickModalOk()

    expect(idePanelStore.getState().roots, '改前红：相对路径被静默收编').not.toContain('sandbox')
    const err = document.querySelector('[data-testid="ide-panel-add-root-error"]')
    expect(err, '相对路径须有 inline 错误提示').not.toBeNull()
  })

  it('空输入 → 拒绝 + inline 错误（改前红：静默关闭 Modal）', async () => {
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    await clickModalOk()

    const err = document.querySelector('[data-testid="ide-panel-add-root-error"]')
    expect(err, '改前红：空输入静默关闭（无任何提示）').not.toBeNull()
  })
})

// ---------------------------------------------------------------------------
// R8-4-⑤ 浏览…（cherry preload 既有 selectFolder——零新增 IPC；无 API 时 fail-soft）
// ---------------------------------------------------------------------------

describe('R8-4-⑤ 浏览目录接线（宿主 selectFolder 既有通道）', () => {
  it('宿主提供 selectFolder → 浏览按钮在场，选中回填归一形态（改前红：无浏览面）', async () => {
    hasFileApi = true
    browsePick = 'D:\\picked\\folder'
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    const browse = document.querySelector('[data-testid="ide-panel-add-root-browse"]') as HTMLElement | null
    expect(browse, '改前红：Modal 无浏览入口（裸输入）').not.toBeNull()
    await act(async () => { browse!.click() })
    await flushAsync(6)
    expect(inputValue(), '选中目录回填归一形态').toBe('D:/picked/folder')
  })

  it('宿主无 selectFolder → 浏览按钮隐藏（fail-soft，不炸 Modal）', async () => {
    installApiMock()
    const el = await mountPanel([WS_ROOT])

    await openAddModal(el)
    expect(document.querySelector('[data-testid="ide-panel-add-root-browse"]'), '无宿主 API 时不得渲染浏览按钮').toBeNull()
    // 裸输入路径仍可用（降级为手工输入）
    await typePath('D:/manual')
    await clickModalOk()
    expect(idePanelStore.getState().roots).toContain('D:/manual')
  })
})
