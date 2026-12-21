/**
 * F21 R13 案 2 —— IDE 编辑器陈旧缓存（改动后点开文件显示改动前画面）对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20261011_模块8_R13B_编辑器陈旧缓存.md（模块8-20261011-02）。
 *
 * 红先证（改前红 → 修后绿）：
 * - 用例①（打开重读）：缓存命中即 setActiveFile 不重读（IdePanel.tsx:369-373）→ 磁盘改后点回仍显示旧内容（红）；
 * - 用例②（fs 帧非 active）：onFsEvent 仅刷新 activeFile（IdePanel.tsx:299-307）→ 非 active 已打开文件帧被丢（红）；
 * - 用例③（键大小写分裂）：openFile 键不做变体合并 → `D:/` 与 `d:/` 双键并存/内容分叉（红——live 实锤
 *   toolbarPath 大写 D:/ 显示初版、树小写 d:/ 显示中二版）；
 * - 用例④（reveal 陈旧回放）：reveal 缓存命中不重读 → 点消息区文件引用显示旧内容（红——人类路径）。
 *
 * 注入设计（e21Reveal.test.tsx / r12a 同源）：契约驱动 api mock（window.api 按 hostApi 消费面）+
 * 真组件 IdePanel/IdeFileTree；fs 帧 = 捕获订阅回调直调（确定性，无 sleep）；重子树模块边界 stub。
 * 负向对照（用例⑤）：fs 帧路径不在缓存 → 不误建键（防过度修复；非恒真守卫）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdePanel } from '../IdePanel'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- 重子树模块边界 stub（用例渲染 IdePanel 本体；IdeFileTree 保持真组件） ----

vi.mock('../IdeEditorPane', async () => {
  const React = await import('react')
  return {
    IDE_REVEAL_LINE_CLASS: 'ide-reveal-line',
    IdeEditorPane: (props: { file?: { path?: string; content?: string } | null }) =>
      React.createElement('div', {
        'data-testid': 'stub-editor',
        'data-path': props.file?.path ?? '',
        'data-content': props.file?.content ?? ''
      })
  }
})
vi.mock('../IdeTerminal', async () => ({ IdeTerminal: () => null }))
vi.mock('../IdeHumanTerminal', async () => ({ IdeHumanTerminal: () => null }))
vi.mock('../IdeDiffPanel', async () => ({ IdeDiffPanel: () => null }))
vi.mock('../IdeSearchBar', async () => ({ IdeSearchBar: () => null }))
vi.mock('../IdeStatusBar', async () => ({ IdeStatusBar: () => null }))
vi.mock('../monacoLoader', async () => ({ loadMonaco: async () => ({ editor: { setTheme: () => undefined } }) }))

// ---- 磁盘真相表（不敏感查找——Windows 语义；readFile 记录调用面） ----

const WS = 'D:/ws13b'
const FILE_A = `${WS}/relativity.md`
const FILE_B = `${WS}/other.md`

const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

let disk: Map<string, string>
const readFileCalls: string[] = []

function diskGet(path: string): string | undefined {
  return disk.get(path.toLowerCase())
}

function diskSet(path: string, content: string): void {
  disk.set(path.toLowerCase(), content)
}

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string) => ({ tree: root.toLowerCase() === WS.toLowerCase() ? [FILE(FILE_A), FILE(FILE_B)] : [] }),
      readFile: async (path: string) => {
        readFileCalls.push(path)
        const content = diskGet(path)
        if (content === undefined) throw new Error('[IDE_PANEL_NOT_FOUND]')
        return { content, stat: { mtimeMs: 1, size: content.length }, hash: `hash:${content.length}:${content.slice(0, 8)}` }
      },
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: [], baselineId: 'b' }),
      reveal: async () => ({ status: 'ok', opened: true }),
      getGateState: async () => ({ locked: false, reason: null }),
      onFsEvent: (cb: (frame: unknown) => void) => {
        fsListeners.push(cb)
        return () => {
          const i = fsListeners.indexOf(cb)
          if (i >= 0) fsListeners.splice(i, 1)
        }
      },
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

const fsListeners: Array<(frame: unknown) => void> = []

/** fs 帧注入（确定性：直调订阅回调——非时间窗口）。 */
async function emitFsFrame(frame: { path: string; content?: string; hash?: string; kind?: string; root?: string }): Promise<void> {
  await act(async () => {
    for (const cb of [...fsListeners]) cb({ kind: 'change', root: WS, ...frame })
  })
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
  readFileCalls.length = 0
  fsListeners.length = 0
  disk = new Map()
  installApiMock()
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: React.ReactElement): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
  })
  return container
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

/** 微任务链 flush（mock promise 逐层 resolve——非时间窗口）。 */
async function flushAsync(rounds = 8): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountPanel(): Promise<HTMLElement> {
  idePanelStore.addRoot(WS)
  const el = await mount(<IdePanel agentId="ag" sessionId="ses" />)
  await flushAsync(6)
  return el
}

async function clickTreeNode(el: HTMLElement, path: string): Promise<void> {
  const node = el.querySelector(`[data-workspace-zone="tree"] [data-path="${path}"]`)
  expect(node, `树节点在场: ${path}`).not.toBeNull()
  const wrapper = node!.closest('.ant-tree-node-content-wrapper') as HTMLElement
  await act(async () => {
    wrapper.click()
  })
  await flushAsync(6)
}

// ---------------------------------------------------------------------------
// 用例①：打开路径重读（磁盘改后点回 → 显示改动后内容）
// 改前红：handleOpenFile 缓存命中即 setActiveFile（不重读）→ 仍旧内容 + readFile 无第二次调用。
// ---------------------------------------------------------------------------

describe('R13B 案2 判据①：打开路径磁盘核对（缓存命中仍重读）', () => {
  it('打开 A(v1) → 磁盘改 v2 → 再点开 A → 编辑器内容 = v2（改前红：缓存命中不重读）', async () => {
    diskSet(FILE_A, 'v1')
    const el = await mountPanel()

    await clickTreeNode(el, FILE_A)
    expect(idePanelStore.getState().files[FILE_A]?.content, '首开 = 磁盘 v1').toBe('v1')
    const callsAfterFirst = readFileCalls.length

    // 磁盘被外部改写（子代理覆盖语义）
    diskSet(FILE_A, 'v2-changed')
    await clickTreeNode(el, FILE_A)

    expect(
      readFileCalls.length,
      '改前红：缓存命中即返回，readFile 无第二次调用（不重读磁盘）'
    ).toBeGreaterThan(callsAfterFirst)
    expect(
      idePanelStore.getState().files[FILE_A]?.content,
      '改前红：再点开仍回放缓存 v1（「改动前画面」）'
    ).toBe('v2-changed')
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例②：fs 事件刷新已打开非 active 文件
// 改前红：onFsEvent 仅 path === activeFile 时刷新 → 非 active 帧被丢弃。
// ---------------------------------------------------------------------------

describe('R13B 案2 判据②：fs 帧驱动已打开文件刷新（非 active 也刷）', () => {
  it('A/B 均打开（active=B）→ fs 帧(A,v2) → files[A]=v2 且 activeFile 仍 B', async () => {
    diskSet(FILE_A, 'v1')
    diskSet(FILE_B, 'b1')
    const el = await mountPanel()
    await clickTreeNode(el, FILE_A)
    await clickTreeNode(el, FILE_B)
    expect(idePanelStore.getState().activeFile, '前置：active=B').toBe(FILE_B)

    await emitFsFrame({ path: FILE_A, content: 'v2-fs', hash: 'h-v2' })

    expect(
      idePanelStore.getState().files[FILE_A]?.content,
      '改前红：非 active 帧被丢弃 → 缓存停留 v1'
    ).toBe('v2-fs')
    expect(idePanelStore.getState().activeFile, '刷新不得抢占 activeFile').toBe(FILE_B)
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例③：大小写变体键合并（live 双键分裂：D:/ 显示初版 vs d:/ 显示中二版）
// 改前红：无合并 → 两键并存、内容分叉；fs 帧（小写形态）命中不了大写键。
// ---------------------------------------------------------------------------

describe('R13B 案2 判据③：同文件大小写变体键合并', () => {
  it('openFile(D:/…/x) 后 openFile(d:/…/x) → 单键（无分叉）；fs 帧不敏感命中刷新', async () => {
    const upper = 'D:/ws13b/other.md'
    const lower = 'd:/ws13b/other.md'
    idePanelStore.openFile({ path: upper, content: 'upper-old', hash: 'h1', mtimeMs: 1, size: 1 })
    idePanelStore.openFile({ path: lower, content: 'lower-new', hash: 'h2', mtimeMs: 2, size: 2 })

    const keys = Object.keys(idePanelStore.getState().files)
    expect(
      keys.filter((k) => k.toLowerCase() === upper.toLowerCase()).length,
      '改前红：D:/ 与 d:/ 双键并存（同文件两份内容分叉——live 实锤）'
    ).toBe(1)
    expect(idePanelStore.getState().files[keys[0]]?.content).toBe('lower-new')
    expect(new Set(idePanelStore.getState().fileOrder).size, 'fileOrder 无重复文件').toBe(idePanelStore.getState().fileOrder.length)

    // fs 帧（小写形态）→ 不敏感命中已存在键刷新（store 刷新入口直调——组件订阅面见用例②）
    idePanelStore.refreshFileContent(lower, 'fs-latest', 'h3')
    expect(idePanelStore.getState().files[keys[0]]?.content, '不敏感命中：大写键亦被刷新').toBe('fs-latest')
  })
})

// ---------------------------------------------------------------------------
// 用例④：reveal 缓存命中重读 + 键对齐（人类路径：消息区文件引用点击）
// 改前红：reveal 命中缓存不重读（显示旧内容）；键形态不对齐（D:/ 请求 vs d:/ 缓存）→ 双键。
// ---------------------------------------------------------------------------

describe('R13B 案2 判据④：reveal 已打开文件重读（人类路径不回放陈旧）', () => {
  it('预置大写键 D:/ (v1) → 磁盘改 v2 → requestJump(同形态) → 内容=v2 且 reveal.path 对齐已存在键', async () => {
    const upper = 'D:/ws13b/relativity.md'
    idePanelStore.openFile({ path: upper, content: 'v1', hash: 'h1', mtimeMs: 1, size: 1 })
    diskSet(upper, 'v2-reveal')
    const el = await mountPanel()

    await act(async () => {
      idePanelStore.requestJump({ path: upper, source: 'chat_ref' })
    })
    await flushAsync(8)

    const state = idePanelStore.getState()
    expect(state.reveal?.path, '入口键对齐：reveal.path 收敛为已存在键形态').toBe(upper)
    expect(
      state.files[upper]?.content,
      '改前红：reveal 命中缓存不重读 → 显示改动前画面 v1'
    ).toBe('v2-reveal')
    expect(state.activeFile).toBe(upper)
    await unmount()
  })

  it('键对齐（变体收敛）：缓存为小写键 d:/ → requestJump 大写请求 → reveal.path 收敛小写键且不新建大写键', async () => {
    const upper = 'D:/ws13b/relativity.md'
    const lower = 'd:/ws13b/relativity.md'
    idePanelStore.openFile({ path: lower, content: 'v1', hash: 'h1', mtimeMs: 1, size: 1 })
    diskSet(lower, 'v2')
    const el = await mountPanel()

    await act(async () => {
      idePanelStore.requestJump({ path: upper, source: 'chat_ref' })
    })
    await flushAsync(8)

    const state = idePanelStore.getState()
    expect(state.reveal?.path, '改前红：reveal.path 保持大写请求形态（与缓存键分裂）').toBe(lower)
    expect(
      Object.keys(state.files).filter((k) => k.toLowerCase() === upper.toLowerCase()).length,
      '改前红：双键分支（大写新建键）'
    ).toBe(1)
    await unmount()
  })
})

// ---------------------------------------------------------------------------
// 用例⑤（负向对照·非恒真守卫）：fs 帧路径不在缓存 → 不误建缓存条目。
// ---------------------------------------------------------------------------

describe('R13B 案2 判据⑤：fs 帧不误建缓存（防过度修复）', () => {
  it('fs 帧(C, 未打开) → files 不新增条目（未打开文件不产生视图缓存）', async () => {
    diskSet(FILE_A, 'v1')
    const el = await mountPanel()
    await clickTreeNode(el, FILE_A)
    const before = Object.keys(idePanelStore.getState().files).length

    await emitFsFrame({ path: `${WS}/not-opened.md`, content: 'x', hash: 'h' })

    expect(Object.keys(idePanelStore.getState().files).length, '未打开文件不因帧误建缓存').toBe(before)
    expect(idePanelStore.getState().files[`${WS}/not-opened.md`]).toBeUndefined()
    await unmount()
  })
})
