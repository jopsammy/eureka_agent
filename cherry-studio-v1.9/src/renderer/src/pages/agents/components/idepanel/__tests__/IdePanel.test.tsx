/**
 * IDE 面板 EC-7 四要素同屏冒烟（S4.5 T13 13.5 + T14 Batch 3 断言升级）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.3/§3.11 +
 * 20260902_模块0_T14Batch3渲染层落地.md（载体升级连带：FileDiff shadow DOM 断言
 * → Monaco DiffEditor DOM；gate 占位 → E17 真锁态；终端文本断言 → xterm DOM）。
 *
 * 覆盖（③-1 判据：diff + 文件树 + 终端三区域同屏有内容且与本次请示确实相关，
 * 非占位/陈旧；状态条 = 13.4 同屏第四要素）：
 * - mock EC-7 请示上下文注入（idePanelContextBus）→ 四要素同屏可见且内容
 *   与该请示相关（marker 断言）；
 * - 上下文切换 → 内容更新（非陈旧）；
 * - 空上下文 → 空态 + 状态条仅锁态未知位；
 * - awaiting_human / governance_status 信号（真 u6Signal reducer）驱动状态条；
 * - foldTerminalFrames 帧协议（E6.2：开始/增量/结束三形态折叠）纯函数；
 * - 截图证据落盘 test_reports/frontend_gate_T13 目录。
 *
 * 环境：renderer-browser（真 Chromium——styled-components/antd/Monaco/xterm
 * 真渲染）；mock 面 = useSession / useTheme / @renderer/store（真 u6Signal
 * reducer 组合）/ window.api.idePanel 全 13 端点（IPC 边界）。
 * jsdom（renderer 项目 glob 纳入本文件）不支持 Monaco/xterm——组件动态 import +
 * jsdom 判据整体 skip（浏览器能力判据：ResizeObserver）。
 */
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { useSyncExternalStore } from 'react'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import { foldAwaitingEntries } from '@renderer/pages/agents/components/u6/U6SignalPresenter'
import { foldTerminalFrames, idePanelContextBus, initIdePanelHost, type Ec7PanelContext, type U6SignalLike } from '@ide-panel'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStoreRef>,
  gateState: { locked: false, reason: null } as { locked: boolean; reason: unknown }
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer })
  })
}

// useAppSelector 用真 useSyncExternalStore 打到测试 store（U6SignalPresenter 惯例）
vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
    useAppSelector: (selector: (state: never) => unknown) =>
      selector(
        useSyncExternalStore(
          (onStoreChange: () => void) => mocks.store.subscribe(onStoreChange),
          () => mocks.store.getState()
        ) as never
      ),
    useAppStore: () => mocks.store,
    persistor: {},
    handleSaveData: vi.fn(),
    default: {}
  }
})

// T14.5：面板资产已迁出模块8（@eureka/ide-panel）——原 vi.mock cherry 内部模块
// （ThemeProvider/useSession）由模块8 宿主依赖注入面替代；u6Signal 三桶订阅沿用
// 上方 '@renderer/store' mock 打到的测试 store；foldAwaitingEntries 真源不变。
initIdePanelHost({
  useSession: (_agentId: string, _sessionId: string) => ({ session: null }),
  useTheme: () => ({ theme: 'dark' }),
  useU6SignalBuckets: () => {
    const state = useSyncExternalStore(
      (onStoreChange: () => void) => mocks.store.subscribe(onStoreChange),
      () => mocks.store.getState()
    ) as { u6Signal: { bySignalId: Record<string, U6SignalLike>; governanceStatus: string[]; awaitingHuman: string[] } }
    return state.u6Signal
  },
  foldAwaitingEntries: (awaitingHuman, bySignalId) =>
    foldAwaitingEntries(awaitingHuman, bySignalId as unknown as Record<string, U6Signal>),
  logger: { warn: () => {} }
})

if (!i18n.isInitialized) {
  void i18n.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: zhCn } }
  })
}

const WS_ROOT = 'D:/eureka-agent-ws/sub'

const EC7_MARKER_ADDED = 'EC7_MARKER_ADDED_LINE'
const EC7_MARKER_OLD = 'line-b-old'
const EC7_CMD = 'python -m pytest tests/test_ec7_gate.py -q'
const EC7_OUTPUT = '3 passed in 0.42s'

function buildEc7Context(questionId: string): Ec7PanelContext {
  return {
    questionId,
    summary: `${questionId} 治理请示上下文`,
    workspaceRoots: [WS_ROOT],
    affectedFiles: [
      {
        path: `${WS_ROOT}/app.py`,
        baseline: `line-a\n${EC7_MARKER_OLD}\nline-c\n`,
        current: `line-a\nline-b-new\nline-c\n${EC7_MARKER_ADDED}\n`
      }
    ],
    terminalFrames: [
      { session_id: 'ses-ec7', agent: 'main', command: EC7_CMD, stream: 'stdout', ts: '2026-09-02T04:00:00+08:00', event_id: 'e1' },
      { session_id: 'ses-ec7', agent: 'main', command: EC7_CMD, chunk: `${EC7_OUTPUT}\n`, stream: 'stdout', ts: '2026-09-02T04:00:01+08:00', event_id: 'e2' },
      { session_id: 'ses-ec7', agent: 'main', command: EC7_CMD, stream: 'stdout', exit_code: 0, ts: '2026-09-02T04:00:02+08:00', event_id: 'e3' }
    ]
  }
}

const awaitingSignal = (signalId: string, submissionId: string, reason: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'awaiting_human',
  level: 'L2',
  session_id: 'ses-ec7',
  parent_session_id: null,
  created_at: '2026-09-02T04:00:00+08:00',
  payload: { state: 'enter', submission_id: submissionId, reason }
})

const governanceSignal = (signalId: string, status: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'governance_status',
  level: 'L1',
  session_id: 'ses-ec7',
  parent_session_id: null,
  created_at: '2026-09-02T04:00:00+08:00',
  payload: { status, detail: 't13-smoke' }
})

/** idePanelStore 复位（组件动态导入后调用）。 */
async function resetStore() {
  const { resetIdePanelStoreForTest } = await import('@ide-panel')
  resetIdePanelStoreForTest()
}

function mockIdePanelApi() {
  ;(window as unknown as { api: Record<string, unknown> }).api = {
    ...((window as unknown as { api: Record<string, unknown> }).api ?? {}),
    idePanel: {
      readFile: vi.fn(async (path: string) => {
        if (path.endsWith('app.py')) {
          return { content: `line-a\nline-b-new\nline-c\n${EC7_MARKER_ADDED}\n`, stat: { mtimeMs: 1, size: 40 }, hash: 'h-app' }
        }
        return { content: '', stat: { mtimeMs: 0, size: 0 }, hash: 'h' }
      }),
      listTree: vi.fn(async () => ({
        tree: [
          { path: `${WS_ROOT}/app.py`, name: 'app.py', type: 'file' },
          { path: `${WS_ROOT}/notes.md`, name: 'notes.md', type: 'file' },
          { path: `${WS_ROOT}/pkg`, name: 'pkg', type: 'directory', children: [{ path: `${WS_ROOT}/pkg/util.py`, name: 'util.py', type: 'file' }] }
        ]
      })),
      saveFile: vi.fn(async () => ({ hash: 'h' })),
      search: vi.fn(async () => ({ hits: [], truncated: false })),
      reveal: vi.fn(async () => ({ status: 'ok', opened: false })),
      getGateState: vi.fn(async () => mocks.gateState),
      sessionDiff: vi.fn(async () => ({ changed: [], baselineId: 'b1' })),
      watchRoots: vi.fn(async () => ({ watching: [] })),
      unwatchRoots: vi.fn(async () => ({ watching: [] })),
      onFsEvent: vi.fn(() => () => {}),
      onGateChange: vi.fn(() => () => {}),
      onTraceEvent: vi.fn(() => () => {}),
      onTerminalEvent: vi.fn(() => () => {}),
      onHumanTerminalEvent: vi.fn(() => () => {}),
      onWatcherHealth: vi.fn(() => () => {})
    }
  }
}

async function renderPanel() {
  const { IdePanel } = await import('@ide-panel')
  return render(
    <I18nextProvider i18n={i18n}>
      <div style={{ width: 900, height: 700, display: 'flex' }}>
        <IdePanel agentId="agent-1" sessionId="session-1" />
      </div>
    </I18nextProvider>
  )
}

beforeAll(() => {
  mocks.store = buildStoreRef()
})

// T14.5 迁移后噪音处置（归因见 .trae/documents/20260903_模块8_IDE协同面资产收敛.md）：
// monaco diff editor 模型更换/卸载竞态——prev 模型 dispose 后挂起的 computeDiff 到达
// worker 因镜像已移除返回 null，monaco 内部抛 unhandled「no diff result available」
// （上游行为，断言零影响；迁移前 worker 加载形态时序恰好躲过）。capture 阶段拦截
// 先于 vitest error-catcher（bubble 注册）执行，stopImmediatePropagation 精准抑制
// 此一条，其余 unhandled rejection 照常上报失败。
if (typeof window !== 'undefined') {
  window.addEventListener(
    'unhandledrejection',
    (event) => {
      if ((event.reason as Error | null)?.message === 'no diff result available') {
        event.stopImmediatePropagation()
        event.preventDefault()
      }
    },
    true
  )
}

beforeEach(async () => {
  mocks.store = buildStoreRef()
  mocks.gateState = { locked: false, reason: null }
  mockIdePanelApi()
  idePanelContextBus.publishEc7Context(null)
  await resetStore()
})

// jsdom（renderer 项目全 glob 纳入本文件）不支持 Monaco/xterm（无布局度量，
// ResizeObserver 可能被 setup polyfill——判据用 userAgent）——仅 renderer-browser
// 项目（白名单）真执行，jsdom 下整体 skip
const jsdomSkip = typeof navigator !== 'undefined' && navigator.userAgent.includes('jsdom')

describe.skipIf(jsdomSkip)('foldTerminalFrames（E6.2 帧协议折叠，纯函数）', () => {
  const base = { session_id: 's1', agent: 'main', command: 'echo hi', stream: 'stdout' as const, ts: '', event_id: '' }

  it('开始帧（chunk 缺省）建块 + 增量帧追加 + 结束帧收口退出码', () => {
    const blocks = foldTerminalFrames([
      { ...base, event_id: 'a' },
      { ...base, event_id: 'b', chunk: 'hello\n' },
      { ...base, event_id: 'c', chunk: 'world\n' },
      { ...base, event_id: 'd', exit_code: 0 }
    ])
    expect(blocks).toHaveLength(1)
    expect(blocks[0].command).toBe('echo hi')
    expect(blocks[0].output).toBe('hello\nworld\n')
    expect(blocks[0].exitCode).toBe(0)
    expect(blocks[0].finished).toBe(true)
  })

  it('不同命令各自成块；未收口块 finished=false', () => {
    const blocks = foldTerminalFrames([
      { ...base, event_id: 'a' },
      { ...base, event_id: 'b', command: 'ls -la' },
      { ...base, event_id: 'c', command: 'ls -la', chunk: 'x' }
    ])
    expect(blocks).toHaveLength(2)
    expect(blocks[0].finished).toBe(false)
    expect(blocks[1].output).toBe('x')
  })
})

describe.skipIf(jsdomSkip)('IdePanel EC-7 四要素同屏冒烟（③-1 判据机械化）', () => {
  it('mock EC-7 上下文注入 → diff/文件树/终端/状态条同屏可见且内容与请示相关', async () => {
    // 状态条数据源：真 u6Signal reducer（awaiting + governance 双信号）
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub-1', 'EC-7 请示 q-ec7-1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceSignal('sig-g1', 'running')))

    await renderPanel()
    idePanelContextBus.publishEc7Context(buildEc7Context('q-ec7-1'))

    // ① 文件树：目标文件节点可见（EC-7 root → 面板 roots）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-tree')).toBeInTheDocument()
    })
    expect(await screen.findByText('app.py')).toBeInTheDocument()

    // ② diff（Monaco DiffEditor 升级承载）：path 关联 + 双侧文本渲染（真 DOM）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-diff')).toBeInTheDocument()
    })
    expect(screen.getByTestId('ide-panel-diff')).toHaveAttribute('data-path', `${WS_ROOT}/app.py`)
    await waitFor(
      () => {
        const diffText = screen.getByTestId('ide-panel-diff').textContent ?? ''
        expect(diffText).toContain(EC7_MARKER_ADDED)
        expect(diffText).toContain(EC7_MARKER_OLD)
      },
      { timeout: 15000 }
    )

    // ③ 终端（xterm 升级承载）：命令回显 + 输出 + 退出码 badge（E6.2 三形态帧）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-terminal')).toBeInTheDocument()
    })
    const terminal = screen.getByTestId('ide-panel-terminal')
    await waitFor(() => {
      const text = terminal.textContent ?? ''
      expect(text).toContain(EC7_CMD)
      expect(text).toContain(EC7_OUTPUT)
    })
    expect(screen.getByTestId('ide-panel-terminal-exit').textContent).toContain('0')

    // ④ 锁定徽标 + 状态条（R9-3 cherry 侧适配，20261007_模块8_锁定徽标入标题行.md §四）：
    //    徽标已迁入面板标题行（ide-panel-header 内联，不再居状态条）；状态条仅承载治理信号
    //    （本用例已 seed awaiting + governance 双信号 → 条件在场）。
    const gate = screen.getByTestId('ide-panel-gate')
    expect(gate).toHaveAttribute('data-root', WS_ROOT)
    expect(gate).toHaveAttribute('data-locked', 'false')
    // 落位断言（新结构锚）：徽标为 header 子节点
    expect(screen.getByTestId('ide-panel-header').contains(gate)).toBe(true)
    const statusBar = screen.getByTestId('ide-panel-status-bar')
    const awaiting = within(statusBar).getByTestId('ide-panel-awaiting-human')
    expect(awaiting).toHaveAttribute('data-count', '1')
    expect(awaiting.textContent).toContain('q-ec7-1')
    expect(within(statusBar).getByTestId('ide-panel-governance-status')).toHaveAttribute('data-status', 'running')

    // ⑤ 面板头部：请示 id 关联（内容相关性的面板级锚）
    expect(screen.getByTestId('ide-panel')).toHaveAttribute('data-question-id', 'q-ec7-1')

    // ⑥ 截图证据落盘（四要素同屏帧——③-1 截屏级证据的机械化等价）
    const { page } = await import('@vitest/browser/context')
    await page.screenshot({
      path: 'd:/eureka_agent/.trae/documents/test_reports/frontend_gate_T13_0414/ec7_panel_smoke.png'
    })
  }, 30000)

  it('上下文切换 → 内容更新（非陈旧）', async () => {
    await renderPanel()
    idePanelContextBus.publishEc7Context(buildEc7Context('q-ec7-1'))
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-diff')).toHaveAttribute('data-path', `${WS_ROOT}/app.py`)
    })

    // 第二个请示：不同文件与命令
    const ctx2 = buildEc7Context('q-ec7-2')
    ctx2.affectedFiles = [
      {
        path: `${WS_ROOT}/other.py`,
        baseline: 'old-line\n',
        current: 'old-line\nEC7_SECOND_MARKER\n'
      }
    ]
    ctx2.terminalFrames = [
      { session_id: 'ses-ec7', agent: 'main', command: 'rg EC7_SECOND', stream: 'stderr', ts: '', event_id: 'f1', exit_code: 1 }
    ]
    idePanelContextBus.publishEc7Context(ctx2)

    // diff 数据源切换到新文件（Monaco DOM 内新 marker）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-diff')).toHaveAttribute('data-path', `${WS_ROOT}/other.py`)
    })
    await waitFor(
      () => {
        expect(screen.getByTestId('ide-panel-diff').textContent ?? '').toContain('EC7_SECOND_MARKER')
      },
      { timeout: 15000 }
    )
    expect(screen.getByTestId('ide-panel')).toHaveAttribute('data-question-id', 'q-ec7-2')
    // stderr 命令块 + 非零退出码（批窗 200ms 后 flush——waitFor 轮询）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-terminal-exit').textContent).toContain('1')
    })
  }, 30000)

  it('空上下文 → diff 区按需缺席 + 终端空态 + 状态条整行缺席（R9-3 条件在场）+ 锁态徽标恒在标题行', async () => {
    await renderPanel()
    idePanelContextBus.publishEc7Context(null)

    // 终端空态（容器结构恒定——空帧时 EmptyOverlay 在场）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-terminal-empty')).toBeInTheDocument()
    })
    // diff 区按需缺席（F21-E2 B3：affectedFiles 为空 → 整区不浮现，空态占位同随缺席；
    // 本用例原「diff-empty 在场」断言系 B3 前旧结构——cherry 侧随模块8 结构对齐）
    expect(screen.queryByTestId('ide-panel-diff')).not.toBeInTheDocument()
    expect(screen.queryByTestId('ide-panel-diff-empty')).not.toBeInTheDocument()
    expect(screen.queryByTestId('ide-panel-diff-collapse')).not.toBeInTheDocument()
    // 编辑器区在场（内容面主体——空文件态由 EditorPane 承载）
    expect(screen.getByTestId('ide-panel-editor-zone')).toBeInTheDocument()
    // R9-3 cherry 侧适配（语义断言变更，理由：模块8 已把 IdeStatusBar 收敛为条件在场——
    // 无治理状态且无 awaiting → return null，原「状态条在场 + within 查缺席」结构假设失效）：
    // 无信号期断言状态条整行缺席；awaiting/governance 同随条缺席。
    expect(screen.queryByTestId('ide-panel-status-bar')).not.toBeInTheDocument()
    expect(screen.queryByTestId('ide-panel-awaiting-human')).not.toBeInTheDocument()
    expect(screen.queryByTestId('ide-panel-governance-status')).not.toBeInTheDocument()
    // 器械自检（新自检锚，R9-3 §四清单 #3）：锁态徽标恒在场（标题行；空 root → unknown 形态）
    const gateAny = document.querySelector('[data-testid="ide-panel-gate"], [data-testid="ide-panel-gate-unknown"]')
    expect(gateAny, '锁态锚（gate/gate-unknown）应恒在场').not.toBeNull()
  }, 30000)

  it('awaiting clear 后状态条提醒消散（呈现态透传不滞留）', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub-1', '等待理由')))
    await renderPanel()
    idePanelContextBus.publishEc7Context(buildEc7Context('q-ec7-1'))

    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-awaiting-human')).toBeInTheDocument()
    })
    // 裁决到达：clear 帧（state=clear 消散该 submission）
    mocks.store.dispatch(
      u6SignalActions.signalReceived({
        ...awaitingSignal('sig-a2', 'sub-1', ''),
        payload: { state: 'clear', submission_id: 'sub-1', reason: '' }
      })
    )

    await waitFor(() => {
      expect(screen.queryByTestId('ide-panel-awaiting-human')).not.toBeInTheDocument()
    })
  }, 30000)

  it('T15 治理视觉区隔：状态条（治理）vs 工作区 zone（树/编辑器/diff/终端）标记与 computed 色域可区分 + 截图', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub-1', 'EC-7 请示 q-ec7-1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceSignal('sig-g1', 'running')))

    await renderPanel()
    idePanelContextBus.publishEc7Context(buildEc7Context('q-ec7-1'))
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-tree')).toBeInTheDocument()
    })

    // ① 治理语义标记：状态条携带 gov-block class + data-gov-block="ide-status-bar"
    const statusBar = screen.getByTestId('ide-panel-status-bar')
    expect(statusBar).toHaveAttribute('data-gov-block', 'ide-status-bar')
    expect(statusBar.className).toContain('gov-block')

    // ② 工作区语义标记在场 + 负向：不携治理标记
    const treeZone = document.querySelector('[data-workspace-zone="tree"]')!
    const contentZone = document.querySelector('[data-workspace-zone="editor-diff-terminal"]')!
    expect(treeZone.getAttribute('data-gov-block')).toBeNull()
    expect(contentZone.getAttribute('data-gov-block')).toBeNull()
    expect(treeZone.className).not.toContain('gov-block')

    // ③ computed 色域（真浏览器级联）：治理条 = GOV_VISUAL 琥珀金系；工作区 zone ≠ 治理色
    const govBg = getComputedStyle(statusBar).backgroundColor
    expect(govBg).toContain('212, 160, 23')
    expect(getComputedStyle(statusBar).borderLeftColor).toBe('rgb(212, 160, 23)')
    expect(getComputedStyle(treeZone).backgroundColor).not.toContain('212, 160, 23')
    expect(getComputedStyle(contentZone).backgroundColor).not.toContain('212, 160, 23')

    // ④ 截图证据（模块8 载体：治理状态条与编辑器/树/终端同屏可区分帧）
    const { page } = await import('@vitest/browser/context')
    await page.screenshot({
      path: 'd:/eureka_agent/test_reports/frontend_gate_T15_20260903/governance_vs_workspace_idepanel.png'
    })
  }, 30000)

  // E37（f13 T9-P，人类裁定 H）：资源树移至面板最右——设计意图 = 中央恒为内容面
  // （会话流 / IDE 编辑器·终端 / 放大聚焦的编辑器），树不得占据中央。
  // 红先证（I8）：对旧 dist（树在左）判据①②必红——文档序反转 + border 方向不符。
  it('E37 树 zone 文档序在内容 zone 之后（贴面板最右）+ 树侧分隔线在左缘 + 最大化后树 zone 消失再还原', async () => {
    await renderPanel()
    idePanelContextBus.publishEc7Context(buildEc7Context('q-e37-1'))
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-tree')).toBeInTheDocument()
    })

    // ① 文档序：内容 zone 在前、树 zone 在后（树贴面板最右）
    const treeZone = document.querySelector('[data-workspace-zone="tree"]')!
    const contentZone = document.querySelector('[data-workspace-zone="editor-diff-terminal"]')!
    expect(treeZone).not.toBeNull()
    expect(contentZone).not.toBeNull()
    expect(
      contentZone.compareDocumentPosition(treeZone) & Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy()

    // ② 树侧分隔线方向：树在右 → border-left 非零（线落内容面与树之间）。
    //    styled 声明带 var(--color-border)——测试环境未定义变量时整条声明无效
    //    （computed=0px），故先注入变量再取真 computed（保持真渲染断言强度）。
    document.documentElement.style.setProperty('--color-border', 'rgba(128,128,128,0.35)')
    expect(parseFloat(getComputedStyle(treeZone).borderLeftWidth)).toBeGreaterThan(0)
    document.documentElement.style.removeProperty('--color-border')

    // ③ 最大化（E12 叠加）：树 zone 消失，中央 = 编辑器独占；还原后树恢复且仍在最右
    fireEvent.click(screen.getByTestId('ide-panel-editor-maximize'))
    await waitFor(() => {
      expect(document.querySelector('[data-workspace-zone="tree"]')).toBeNull()
    })
    expect(document.querySelector('[data-workspace-zone="editor-diff-terminal"]')).not.toBeNull()

    fireEvent.click(screen.getByTestId('ide-panel-editor-maximize'))
    await waitFor(() => {
      expect(document.querySelector('[data-workspace-zone="tree"]')).not.toBeNull()
    })
    const treeRestored = document.querySelector('[data-workspace-zone="tree"]')!
    const contentRestored = document.querySelector('[data-workspace-zone="editor-diff-terminal"]')!
    expect(
      contentRestored.compareDocumentPosition(treeRestored) & Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy()
  }, 30000)
})

describe.skipIf(jsdomSkip)('IdePanelDock — 入口存在性与开合（F6 回归资产补钉）', () => {
  /**
   * F6（④-c r5 活测「IDE 面板零入口」）勘察结论：切换按钮三源在场（模块8 src /
   * dist L1773 / AgentChat 未 mock 渲染链绿）——「缺按钮」旧标注证伪。本 describe
   * 把入口的存在性 + 视觉可见性（computed 尺寸/视口内）+ 开合可交互性钉进回归资产
   * （此前 ide-panel-toggle 零测试断言——入口裸奔态，任何改动丢失都不会红）。
   * r5「零入口」成因（可发现性/运行时不可见/预期落差）无活体不可裁决，登记
   * 「当前不可判定，待 ④-d 活体」——见 20260905_模块8_IDE面板入口回归资产补钉.md。
   */
  async function renderDock() {
    const { IdePanelDock } = await import('@ide-panel')
    return render(
      <I18nextProvider i18n={i18n}>
        {/* 模拟 AgentChat Container 行布局：主区 flex-1 + Dock 右缘 */}
        <div style={{ width: 900, height: 700, display: 'flex' }}>
          <div style={{ flex: 1, minWidth: 0 }} />
          <IdePanelDock agentId="agent-1" sessionId="session-1" />
        </div>
      </I18nextProvider>
    )
  }

  it('折叠态入口按钮常驻在场且视觉可见：尺寸 > 0、在布局容器内', async () => {
    const view = await renderDock()
    const toggle = screen.getByTestId('ide-panel-toggle')
    // 视觉可见性判据（真 Chromium 布局度量——防 display:none / 0×0 / 布局挤出回归）。
    // bounds 以 render 容器为参照（测试视口宽 ~415px 小于模拟布局 900px——与
    // window.innerWidth 比较是测试假设错误，产品语义是「不溢出其布局容器」）
    const rect = toggle.getBoundingClientRect()
    const containerRect = view.container.firstElementChild!.getBoundingClientRect()
    expect(rect.width).toBeGreaterThan(0)
    expect(rect.height).toBeGreaterThan(0)
    expect(rect.right).toBeLessThanOrEqual(containerRect.right + 1)
    expect(rect.bottom).toBeLessThanOrEqual(containerRect.bottom + 1)
    // 折叠态面板本体不在场
    expect(screen.queryByTestId('ide-panel')).not.toBeInTheDocument()
  })

  it('点击入口展开面板（lazy Monaco 真渲染）→ 再点击收纳', async () => {
    await renderDock()
    expect(screen.queryByTestId('ide-panel')).not.toBeInTheDocument()

    fireEvent.click(screen.getByTestId('ide-panel-toggle'))
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel')).toBeInTheDocument()
    })

    fireEvent.click(screen.getByTestId('ide-panel-toggle'))
    // AnimatePresence exit 动画 0.25s——waitFor 轮询跨过动画窗口
    await waitFor(() => {
      expect(screen.queryByTestId('ide-panel')).not.toBeInTheDocument()
    })
  }, 30000)
})
