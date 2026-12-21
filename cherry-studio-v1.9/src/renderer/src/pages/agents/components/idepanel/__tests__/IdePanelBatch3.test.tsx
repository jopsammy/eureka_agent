/**
 * IDE 面板 Batch 3 组件级测试（S4.5 T14 · E5/E6/E17/E19/E14/E3 链路机械化）。
 *
 * 设计书验收口径映射：
 * - E17.3/E8/E9：gate 真锁态消费（首拉 getGateState + gate-change 电平推送；
 *   锁条原因显式呈现；E9 锁即归属——编辑器锁 tag）；
 * - E14：添加外部 root 交互（Modal → watchRoots IPC → 树 root 节点）；
 * - E19：搜索防抖 300ms → 结果列表 → 点击命中走 E5 同链路（reveal）；
 * - E5.3：跳转三态（ok 打开定位 / missing toast+保留当前视图 / clamped）；
 * - E6.3：trace/terminal 推送 → 时间线（agent 标签 + follow 高亮）+ xterm 文本；
 * - E3/E4：publishRef → 面板 pendingChips + 输入框 RefChipsBar chip（#L10-20）。
 *
 * 环境：renderer-browser（Monaco/xterm/antd 真渲染）；jsdom 下整体 skip
 * （ResizeObserver 能力判据——同 IdePanel.test.tsx 惯例）。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { useSyncExternalStore } from 'react'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6SignalReducer from '@renderer/store/u6Signal'
import { foldAwaitingEntries } from '@renderer/pages/agents/components/u6/U6SignalPresenter'
import { initIdePanelHost, type U6SignalLike } from '@ide-panel'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStoreRef>,
  gateState: { locked: false, reason: null } as { locked: boolean; reason: unknown },
  api: {
    revealResult: { status: 'ok', opened: false } as { status: string; opened: boolean },
    searchResult: { hits: [] as Array<{ path: string; line: number; text: string }>, truncated: false }
  },
  push: {
    gate: null as ((frame: unknown) => void) | null,
    trace: null as ((event: unknown) => void) | null,
    terminal: null as ((event: unknown) => void) | null,
    fs: null as ((frame: unknown) => void) | null
  }
}))

function buildStoreRef() {
  return configureStore({ reducer: combineReducers({ u6Signal: u6SignalReducer }) })
}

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
const APP = `${WS_ROOT}/app.py`

function mockIdePanelApi() {
  ;(window as unknown as { api: Record<string, unknown> }).api = {
    ...((window as unknown as { api: Record<string, unknown> }).api ?? {}),
    idePanel: {
      readFile: vi.fn(async (path: string) => ({
        content: `line-1\nline-2\nline-3\n`,
        stat: { mtimeMs: 1, size: 24 },
        hash: `h-${path}`
      })),
      listTree: vi.fn(async (root: string) => ({
        tree: [
          { path: `${root}/app.py`, name: 'app.py', type: 'file' },
          { path: `${root}/notes.md`, name: 'notes.md', type: 'file' }
        ]
      })),
      saveFile: vi.fn(async () => ({ hash: 'h' })),
      search: vi.fn(async () => mocks.api.searchResult),
      reveal: vi.fn(async () => mocks.api.revealResult),
      getGateState: vi.fn(async () => mocks.gateState),
      sessionDiff: vi.fn(async () => ({ changed: [], baselineId: 'b1' })),
      watchRoots: vi.fn(async () => ({ watching: [] })),
      unwatchRoots: vi.fn(async () => ({ watching: [] })),
      onFsEvent: vi.fn((cb: (frame: unknown) => void) => {
        mocks.push.fs = cb
        return () => {}
      }),
      onGateChange: vi.fn((cb: (frame: unknown) => void) => {
        mocks.push.gate = cb
        return () => {}
      }),
      onTraceEvent: vi.fn((cb: (event: unknown) => void) => {
        mocks.push.trace = cb
        return () => {}
      }),
      onTerminalEvent: vi.fn((cb: (event: unknown) => void) => {
        mocks.push.terminal = cb
        return () => {}
      }),
      onHumanTerminalEvent: vi.fn(() => () => {}),
      onWatcherHealth: vi.fn(() => () => {})
    }
  }
}

async function resetStore() {
  const { resetIdePanelStoreForTest } = await import('@ide-panel')
  resetIdePanelStoreForTest()
}

async function renderPanel() {
  const { IdePanel } = await import('@ide-panel')
  return render(
    <I18nextProvider i18n={i18n}>
      <div style={{ width: 900, height: 760, display: 'flex' }}>
        <IdePanel agentId="agent-1" sessionId="session-1" />
      </div>
    </I18nextProvider>
  )
}

async function openPanelWithRoot() {
  const { idePanelStore } = await import('@ide-panel')
  idePanelStore.addRoot(WS_ROOT)
  await renderPanel()
}

beforeAll(() => {
  mocks.store = buildStoreRef()
})

beforeEach(async () => {
  mocks.store = buildStoreRef()
  mocks.gateState = { locked: false, reason: null }
  mocks.api.revealResult = { status: 'ok', opened: false }
  mocks.api.searchResult = { hits: [], truncated: false }
  mocks.push.gate = null
  mocks.push.trace = null
  mocks.push.terminal = null
  mocks.push.fs = null
  mockIdePanelApi()
  await resetStore()
})

const jsdomSkip = typeof navigator !== 'undefined' && navigator.userAgent.includes('jsdom')

describe.skipIf(jsdomSkip)('E17/E8/E9 锁态真值消费', () => {
  it('getGateState locked（sessions 原因）→ 锁条 data-locked=true + 原因呈现 + 编辑器锁 tag（E9 锁即归属）', async () => {
    mocks.gateState = {
      locked: true,
      reason: { kind: 'sessions', sessions: [{ session_id: 'ses-1', agent: 'main', status: 'running' }] }
    }
    await openPanelWithRoot()

    await waitFor(() => {
      const gate = screen.getByTestId('ide-panel-gate')
      expect(gate).toHaveAttribute('data-root', WS_ROOT)
      expect(gate).toHaveAttribute('data-locked', 'true')
    })
    expect(screen.getByTestId('ide-panel-gate').getAttribute('data-cause')).toContain('main:running')
    // E9：锁定 → 编辑器面呈现锁 tag（agent 所有）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-locked')).toBeInTheDocument()
    })
  }, 30000)

  it('gate-change 电平推送（false→true）→ 状态条锁态翻转（推送丢失自愈由主进程轮询兜底承载）', async () => {
    await openPanelWithRoot()
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-gate')).toHaveAttribute('data-locked', 'false')
    })

    expect(mocks.push.gate).toBeTruthy()
    mocks.push.gate!({ root: WS_ROOT, locked: true, reason: { kind: 'sessions', sessions: [{ session_id: 'ses-2', agent: 'GN-004', status: 'awaiting_human' }] } })

    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-gate')).toHaveAttribute('data-locked', 'true')
    })
    expect(screen.getByTestId('ide-panel-gate').getAttribute('data-cause')).toContain('GN-004:awaiting_human')
  }, 30000)
})

describe.skipIf(jsdomSkip)('E14 多 root 交互', () => {
  it('添加外部 root：Modal 输入 → watchRoots IPC → 树新增 root 节点（多 root 并列）', async () => {
    await openPanelWithRoot()
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-tree')).toBeInTheDocument()
    })

    fireEvent.click(screen.getByTestId('ide-panel-add-root'))
    const input = await screen.findByTestId('ide-panel-add-root-input')
    fireEvent.change(input.querySelector('input') ?? input, { target: { value: 'D:/external-readonly' } })
    // antd Modal 确认按钮（okText = 添加）
    const okButton = await screen.findByRole('button', { name: '添 加' })
    fireEvent.click(okButton)

    const api = (window as unknown as { api: { idePanel: { watchRoots: ReturnType<typeof vi.fn> } } }).api.idePanel
    await waitFor(() => {
      const rootsArg = api.watchRoots.mock.calls.at(-1)?.[0] as string[]
      expect(rootsArg).toContain('D:/external-readonly')
    })
    // 树 root 节点并列出现（新 root 挂载）
    await waitFor(() => {
      const rootNodes = screen.getAllByTestId('ide-panel-tree-root')
      expect(rootNodes.some((n) => n.getAttribute('data-root') === 'D:/external-readonly')).toBe(true)
    })
  }, 30000)
})

describe.skipIf(jsdomSkip)('E19 全局搜索', () => {
  it('输入 → 防抖 300ms → search IPC → 结果列表 → 点击命中走 E5 reveal 同链路', async () => {
    mocks.api.searchResult = {
      hits: [{ path: APP, line: 2, text: 'line-2 has TARGET_TOKEN' }],
      truncated: false
    }
    await openPanelWithRoot()

    const input = screen.getByTestId('ide-panel-search-input')
    fireEvent.change(input, { target: { value: 'TARGET_TOKEN' } })

    const api = (window as unknown as { api: { idePanel: { search: ReturnType<typeof vi.fn>; reveal: ReturnType<typeof vi.fn> } } }).api.idePanel
    await waitFor(() => {
      expect(api.search).toHaveBeenCalledWith(WS_ROOT, 'TARGET_TOKEN', expect.anything())
    }, { timeout: 5000 })
    const hit = await screen.findByTestId('ide-panel-search-hit')
    expect(hit.textContent).toContain('TARGET_TOKEN')

    fireEvent.click(hit)
    await waitFor(() => {
      expect(api.reveal).toHaveBeenCalledWith(APP, 2, undefined)
    })
  }, 30000)

  it('truncated=true → 截断标注可见（不静默）', async () => {
    mocks.api.searchResult = { hits: [{ path: APP, line: 1, text: 'x' }], truncated: true }
    await openPanelWithRoot()

    fireEvent.change(screen.getByTestId('ide-panel-search-input'), { target: { value: 'x' } })
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-search-truncated')).toBeInTheDocument()
    }, { timeout: 5000 })
  }, 30000)
})

describe.skipIf(jsdomSkip)('E5 跳转三态（jumpToRef）', () => {
  it('ok：requestJump → reveal ok → readFile 打开 → 编辑器工具条 path + Monaco 真渲染', async () => {
    mocks.api.revealResult = { status: 'ok', opened: false }
    await openPanelWithRoot()
    const { idePanelStore } = await import('@ide-panel')
    idePanelStore.requestJump({ path: APP, line: 2, source: 'chat_ref' })

    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-toolbar')).toHaveAttribute('data-path', APP)
    })
    // Monaco 真渲染（.monaco-editor DOM + 内容行）
    await waitFor(() => {
      const editorBody = screen.getByTestId('ide-panel-editor-body')
      expect(editorBody.querySelector('.monaco-editor')).toBeTruthy()
    }, { timeout: 15000 })
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-body').textContent ?? '').toContain('line-2')
    }, { timeout: 15000 })
  }, 45000)

  it('missing：降级不静默（reveal missing 响应）+ 保留当前视图（不切文件零读取）', async () => {
    mocks.api.revealResult = { status: 'missing', opened: false }
    await openPanelWithRoot()
    const { idePanelStore } = await import('@ide-panel')
    idePanelStore.requestJump({ path: APP, line: 1, source: 'chat_ref' })

    // E5.1 降级语义：missing 是响应态——reveal 被调用且返回 missing；当前视图
    // 保留（编辑器不切文件、readFile 不触发——视图状态不变）
    const api = (window as unknown as { api: { idePanel: { reveal: ReturnType<typeof vi.fn>; readFile: ReturnType<typeof vi.fn> } } }).api.idePanel
    await waitFor(() => {
      expect(api.reveal).toHaveBeenCalledWith(APP, 1, undefined)
    })
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-toolbar')).toHaveAttribute('data-path', '')
    })
    expect(api.readFile).not.toHaveBeenCalled()
  }, 30000)

  it('clamped：仍打开文件（clamp 至末行由 Monaco reveal 承载）', async () => {
    mocks.api.revealResult = { status: 'clamped', opened: false }
    await openPanelWithRoot()
    const { idePanelStore } = await import('@ide-panel')
    idePanelStore.requestJump({ path: APP, line: 99, source: 'chat_ref' })

    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-toolbar')).toHaveAttribute('data-path', APP)
    })
    const api = (window as unknown as { api: { idePanel: { readFile: ReturnType<typeof vi.fn> } } }).api.idePanel
    expect(api.readFile).toHaveBeenCalledWith(APP)
  }, 30000)
})

// f13 D-B6-B 红锚（2026-09-24）：面板空态挂载（file=null → EditorEmpty 分支，
// containerRef 未挂载）→ loadMonaco resolve 后创建 effect 早退且 deps=[] 永不重跑
// → 「面板先开、文件后到」常规路径 Monaco 永不创建（β 证据 evidence/B6/
// case39_line_ref/verdict_evidence.json：editorBodyHtmlLen=0 + monacoEnv=object）。
// 既有「E5 ok」用例 openPanel 后立即 requestJump（mock IPC 快于 Monaco chunk
// 加载）侥幸绿——本用例构造确定性生产时序（先等 loadMonaco 收尾再打开文件）。
describe.skipIf(jsdomSkip)('D-B6-B 编辑器面挂载时序（面板先开、文件后开）', () => {
  it('空态挂载 → loadMonaco 完成早退后 requestJump → Monaco 必须创建（editor-body .monaco-editor ≥1）', async () => {
    mocks.api.revealResult = { status: 'ok', opened: false }
    await openPanelWithRoot()

    // ① 空态稳定：EditorBody 分支未渲染（条件渲染事实——归因锚 state_snapshot）
    expect(screen.getByTestId('ide-panel-editor-empty')).toBeInTheDocument()
    expect(document.querySelectorAll('[data-testid="ide-panel-editor-body"]').length).toBe(0)

    // ② 等 loadMonaco 收尾：MonacoEnvironment 由 loadMonaco 设置（monacoEnv=object
    // 与 β 证据同锚——证明 resolve 已发生 → 旧代码 effect 早退已确定性执行）
    await waitFor(() => {
      expect((window as unknown as { MonacoEnvironment?: unknown }).MonacoEnvironment).toBeTruthy()
    }, { timeout: 15000 })
    // 窗口 600ms = 底噪（optimizeDeps 预打包下动态 import resolve 实测 ~100ms 级，
    // 同文件 E5 ok 用例 15s waitFor 内即完成）× 6 安全系数——确保 .then 链收尾
    await new Promise((r) => setTimeout(r, 600))

    // ③ 文件后到（生产常规路径）：requestJump → reveal ok → readFile → file 到达
    const { idePanelStore } = await import('@ide-panel')
    idePanelStore.requestJump({ path: APP, line: 2, source: 'chat_ref' })
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-toolbar')).toHaveAttribute('data-path', APP)
    })
    // ④ 判据：Monaco 编辑器必须创建（旧代码此处 15s 超时红——editorRef 恒 null）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-body').querySelector('.monaco-editor')).toBeTruthy()
    }, { timeout: 15000 })
  }, 45000)
})

describe.skipIf(jsdomSkip)('E6 追踪（时间线/终端/follow）', () => {
  it('trace 推送（双 agent）→ 时间线双条目（agent 标签）+ follow 默认主线程', async () => {
    await openPanelWithRoot()
    await waitFor(() => {
      expect(mocks.push.trace).toBeTruthy()
    })

    mocks.push.trace!({
      kind: 'edit',
      path: APP,
      agent: 'main',
      session_id: 'ses-main',
      summary: 'edit app.py',
      ts: '2026-09-02T10:00:02Z',
      event_id: 't1'
    })
    mocks.push.trace!({
      kind: 'bash',
      agent: 'GN-004',
      session_id: 'ses-sub',
      summary: '完成: pytest',
      exit_code: 0,
      ts: '2026-09-02T10:00:01Z',
      event_id: 't2'
    })

    // 批窗 200ms flush 后 store 双条目（全 agent 流）——M3-B 时间线/FollowSelect 下线，判据落数据面
    const { idePanelStore } = await import('@ide-panel')
    await waitFor(() => {
      const ids = idePanelStore.getState().traces.filter((t) => t.event_id === 't1' || t.event_id === 't2')
      expect(ids).toHaveLength(2)
    }, { timeout: 5000 })
    const traces = idePanelStore.getState().traces
    expect(traces.some((t) => t.agent === 'main' && t.event_id === 't1')).toBe(true)
    expect(traces.some((t) => t.agent === 'GN-004' && t.event_id === 't2')).toBe(true)
    // follow 默认主线程（无选定 + main 在场）——数据面（followSessionId）
    await waitFor(() => {
      expect(idePanelStore.getState().followSessionId).toBe('ses-main')
    }, { timeout: 5000 })
  }, 30000)

  it('terminal 推送 → xterm 命令回显 + 输出增量 + 退出码 badge', async () => {
    await openPanelWithRoot()
    await waitFor(() => {
      expect(mocks.push.terminal).toBeTruthy()
    })

    mocks.push.terminal!({ session_id: 's', agent: 'main', command: 'echo B3_TERM_OUT', stream: 'stdout', ts: '', event_id: 'x1' })
    mocks.push.terminal!({ session_id: 's', agent: 'main', command: 'echo B3_TERM_OUT', chunk: 'streamed-output\n', stream: 'stdout', ts: '', event_id: 'x2' })
    mocks.push.terminal!({ session_id: 's', agent: 'main', command: 'echo B3_TERM_OUT', stream: 'stdout', exit_code: 0, ts: '', event_id: 'x3' })

    await waitFor(() => {
      // F21 R10 W3 归因修正（2026-10-08）：B1 起 MemoTerminal `key=resolvedTerminalKey`
      // 在首帧到达时强制重挂载（增量游标不跨桶复用）——挂载前捕获的旧节点成脱离节点，
      // textContent 恒停空态（本用例 2026-09-24 后一直未随 B1 更新 ⇒ 陈旧引用假红）。
      // 每次轮询重新取节点（本用例与 W3 产品面无因果，纯测试引用修正）。
      const text = screen.getByTestId('ide-panel-terminal').textContent ?? ''
      expect(text).toContain('B3_TERM_OUT')
      expect(text).toContain('streamed-output')
    }, { timeout: 5000 })
    expect(screen.getByTestId('ide-panel-terminal-exit').getAttribute('data-exit')).toBe('0')
  }, 30000)

  it('fs-event 内容帧（activeFile）→ store 文件视图实时刷写（E6 流式档数据面）', async () => {
    mocks.api.revealResult = { status: 'ok', opened: false }
    await openPanelWithRoot()
    const { idePanelStore } = await import('@ide-panel')
    idePanelStore.requestJump({ path: APP, line: 1, source: 'chat_ref' })
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-editor-toolbar')).toHaveAttribute('data-path', APP)
    })
    await waitFor(() => {
      expect(idePanelStore.getState().files[APP]?.content).toContain('line-2')
    }, { timeout: 15000 })

    mocks.push.fs!({ root: WS_ROOT, path: APP, kind: 'change', content: 'line-1\nSTREAMED_NEW_CONTENT\n', hash: 'h2' })

    // 流式档数据面：onFsEvent → openFile 内容更新（视图不切、hash 同步）；
    // Monaco 渲染路径由 E5 ok 用例锁定（同 file effect 管线）
    await waitFor(() => {
      expect(idePanelStore.getState().files[APP]?.content).toContain('STREAMED_NEW_CONTENT')
      expect(idePanelStore.getState().files[APP]?.hash).toBe('h2')
    }, { timeout: 15000 })
    expect(idePanelStore.getState().activeFile).toBe(APP)
  }, 60000)
})

describe.skipIf(jsdomSkip)('E3/E4 引用 chip 链路', () => {
  it('树引用（面板侧）→ pendingChips 计数；RefChipsBar 消费 → 输入框 chip（#L10-20 行引用形态）', async () => {
    await openPanelWithRoot()
    const { idePanelStore } = await import('@ide-panel')
    const { buildLineRef } = await import('@ide-panel')

    // E4 编辑器引用等价路径（handleQuote 即 buildLineRef → publishRef）
    const ref = buildLineRef(APP, 'line-1\nline-2\nline-3\n', 2, 3)
    expect(ref).toBeTruthy()
    idePanelStore.publishRef(ref!)

    // 面板侧 pendingChips 计数（待发送引用）
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-pending-chips')).toHaveAttribute('data-count', '1')
    })

    // 输入框侧：RefChipsBar 消费 pendingRefs → chip 渲染（行引用 label #L2-3）
    const { useIdeRefChips } = await import('@ide-panel')
    function ChipHost() {
      const chips = useIdeRefChips()
      return <>{chips.ChipsBar}</>
    }
    // 独立渲染 chip 宿主（与面板同 store——pendingRefs 未被面板消费）
    render(
      <I18nextProvider i18n={i18n}>
        <ChipHost />
      </I18nextProvider>
    )
    const chip = await screen.findByTestId('ide-ref-chip')
    expect(chip.textContent).toContain('#L2-3')
    // 消费后面板计数清零（RefChipsBar consumeRefs）
    await waitFor(() => {
      expect(screen.queryByTestId('ide-panel-pending-chips')).not.toBeInTheDocument()
    })
    // chip 移除交互
    fireEvent.click(screen.getByTestId('ide-ref-chip-remove'))
    await waitFor(() => {
      expect(screen.queryByTestId('ide-ref-chip')).not.toBeInTheDocument()
    })
  }, 30000)
})
