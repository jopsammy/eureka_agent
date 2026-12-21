/**
 * E7 对抗用例 browser 层（S4.5 T14 · Batch 4，设计书 v2 E7.3 验收①④ + 活测 ④-5 场景① UI 面）。
 *
 * 变更文档：.trae/documents/20260903_模块0_T14Batch4对抗与三重闸门.md。
 *
 * 定位（双层防线的 UI 半边——主进程 IPC 半边在 e7Adversarial.test.ts）：
 * - A-UI 锁全路径拒（编辑中锁切换）：解锁窗打开文件 → 真键盘输入驱动 dirty →
 *   保存按钮出现 → gate-change 锁定推送（agent 启动）→ 锁 tag 出现 + 保存按钮
 *   消失 + saveFile IPC 零调用（UI 防线）；「IPC 直调绕过 UI」的对抗由主进程
 *   A 组承接（browser 层 window.api 为 mock，主进程双闸门已在 main 项目实证）；
 * - C-UI 重放零副作用（渲染面）：同 event_id 帧双发 → 时间线单条目 + 终端单块。
 *
 * 截图证据落盘 test_reports/frontend_gate_T14_20260903/（s0402 证据链）。
 * 环境：renderer-browser（Monaco/xterm 真渲染）；jsdom 下整体 skip（同惯例）。
 */
import { render, screen, waitFor } from '@testing-library/react'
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
  saveFileMock: null as unknown as ReturnType<typeof vi.fn>,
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
const SHOT_DIR = 'd:/eureka_agent/test_reports/frontend_gate_T14_20260903'

function mockIdePanelApi() {
  const saveFile = vi.fn(async () => ({ hash: 'h-saved' }))
  mocks.saveFileMock = saveFile
  ;(window as unknown as { api: Record<string, unknown> }).api = {
    ...((window as unknown as { api: Record<string, unknown> }).api ?? {}),
    idePanel: {
      readFile: vi.fn(async (path: string) => ({
        content: 'line-1\nline-2\nline-3\n',
        stat: { mtimeMs: 1, size: 24 },
        hash: `h-${path}`
      })),
      listTree: vi.fn(async (root: string) => ({
        tree: [
          { path: `${root}/app.py`, name: 'app.py', type: 'file' },
          { path: `${root}/notes.md`, name: 'notes.md', type: 'file' }
        ]
      })),
      saveFile,
      search: vi.fn(async () => ({ hits: [], truncated: false })),
      reveal: vi.fn(async () => ({ status: 'ok', opened: false })),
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

async function openPanelWithRootAndFile() {
  const { idePanelStore } = await import('@ide-panel')
  idePanelStore.addRoot(WS_ROOT)
  await renderPanel()
  idePanelStore.requestJump({ path: APP, line: 1, source: 'chat_ref' })
  await waitFor(() => {
    expect(screen.getByTestId('ide-panel-editor-toolbar')).toHaveAttribute('data-path', APP)
  })
}

beforeAll(() => {
  mocks.store = buildStoreRef()
})

beforeEach(async () => {
  mocks.store = buildStoreRef()
  mocks.gateState = { locked: false, reason: null }
  mocks.push.gate = null
  mocks.push.trace = null
  mocks.push.terminal = null
  mocks.push.fs = null
  mockIdePanelApi()
  await resetStore()
})

const jsdomSkip = typeof navigator !== 'undefined' && navigator.userAgent.includes('jsdom')

describe.skipIf(jsdomSkip)('E7-A-UI 编辑中锁切换（活测 ④-5 场景① UI 面：运行中尝试编辑三处之编辑器/保存）', () => {
  it('解锁输入 dirty → gate 锁定推送 → 锁 tag + 保存按钮消失 + saveFile 零调用', async () => {
    await openPanelWithRootAndFile()
    await waitFor(() => {
      expect(mocks.push.gate).toBeTruthy()
    })

    // ① 解锁窗：真实浏览器键盘输入驱动 Monaco dirty → 保存按钮出现（人类可编辑态）。
    // 经 @vitest/browser/context 的 userEvent（playwright CDP 真实输入路径——
    // vitest page 封装无 keyboard 面；Monaco 隐藏 textarea pointer-events:none
    // 但键盘路径可直达：type 聚焦 textarea 后逐键驱动 onDidChangeContent）
    // 注：userEvent 曾随 page 一并解构但从未使用（G.4 OB-22 清零移除，注释保留上文语义）
    const { page } = await import('@vitest/browser/context')
    // Monaco 懒加载就绪等待（monacoLoader 动态加载——DOM 就绪后才可交互）
    const editorBody = screen.getByTestId('ide-panel-editor-body')
    await waitFor(
      () => {
        expect(editorBody.querySelector('.monaco-editor textarea')).toBeTruthy()
      },
      { timeout: 15000 }
    )
    const monacoTextarea = editorBody.querySelector('.monaco-editor textarea') as HTMLTextAreaElement
    expect(monacoTextarea).toBeTruthy()
    // dirty 驱动走 Monaco model 层（setValue → onDidChangeModelContent → setDirty
    // ——组件 dirty 的真实数据链）。用户态键盘输入在 vitest iframe 下不可达：
    // Monaco 0.56 最小面 updateOptions 不同步 textarea DOM readonly 属性（初始
    // true 拦截一切 isTrusted 键入），CDP/坐标点击焦点链亦不稳定——model 层
    // 为「人类编辑」的等效驱动，对抗焦点（锁切换→保存防线）不受影响
    const { loadMonaco } = await import('@ide-panel')
    const monaco = await loadMonaco()
    const model = monaco.editor.getModels().at(-1)
    expect(model).toBeTruthy()
    model!.setValue('E7_TYPED_DIRTY\nline-2\nline-3\n')
    await waitFor(
      () => {
        expect(screen.getByTestId('ide-panel-editor-save')).toBeInTheDocument()
      },
      { timeout: 8000 }
    )
    expect(mocks.saveFileMock).not.toHaveBeenCalled()

    // ② agent 启动（会话非终态出现）→ gate-change 锁定推送（E17 电平帧）
    mocks.push.gate!({
      root: WS_ROOT,
      locked: true,
      reason: { kind: 'sessions', sessions: [{ session_id: 'ses-1', agent: 'main', status: 'running' }] }
    })

    // ③ 锁定三断言：锁条 locked=true + 编辑器锁 tag（E9）+ dirty 存在下保存按钮消失
    await waitFor(
      () => {
        expect(screen.getByTestId('ide-panel-editor-locked')).toBeInTheDocument()
      },
      { timeout: 8000 }
    )
    await waitFor(() => {
      expect(screen.getByTestId('ide-panel-gate')).toHaveAttribute('data-locked', 'true')
    })
    expect(screen.queryByTestId('ide-panel-editor-save')).toBeNull()
    // 保存入口消失即 UI 防线生效：锁定窗口全程 saveFile IPC 零调用
    expect(mocks.saveFileMock).not.toHaveBeenCalled()

    // ④ 证据截图：锁 tag + 状态条 + 编辑器同屏
    await page.screenshot({ path: `${SHOT_DIR}/e7_gate_locked_editor.png` })
  }, 30000)
})

describe.skipIf(jsdomSkip)('E7-C-UI 重放零副作用（渲染面：同 event_id 双发 → 单次消费）', () => {
  it('trace 帧同 event_id 双发 → store 单条目（M3-B 时间线已下线，判据落数据面）', async () => {
    await openPanelWithRootAndFile()
    await waitFor(() => {
      expect(mocks.push.trace).toBeTruthy()
    })

    const frame = {
      kind: 'edit',
      path: APP,
      agent: 'main',
      session_id: 'ses-main',
      summary: 'E7_REPLAY_TRACE',
      ts: '2026-09-03T10:00:02Z',
      event_id: 't-replay-1'
    } as const
    mocks.push.trace!(frame)
    mocks.push.trace!(frame) // 同帧双发（推送重放形态）

    // M3-B（2026-10-08）时间线组件下线、traces 数据面保留——去重判据迁至 store
    const { idePanelStore } = await import('@ide-panel')
    await waitFor(
      () => {
        expect(
          idePanelStore.getState().traces.filter((t) => t.event_id === 't-replay-1')
        ).toHaveLength(1)
      },
      { timeout: 5000 }
    )
    const item = idePanelStore.getState().traces.find((t) => t.event_id === 't-replay-1')
    expect(item?.summary).toContain('E7_REPLAY_TRACE')

    // 证据截图：面板全局面板态
    const { page } = await import('@vitest/browser/context')
    await page.screenshot({ path: `${SHOT_DIR}/e7_trace_replay_once.png` })
  }, 30000)

  it('terminal 帧同 event_id 双发 → 终端单命令块（文本恰好一次）', async () => {
    await openPanelWithRootAndFile()
    await waitFor(() => {
      expect(mocks.push.terminal).toBeTruthy()
    })

    const frame = {
      session_id: 'ses-main',
      agent: 'main',
      command: 'E7_REPLAY_TERM_ONCE',
      stream: 'stdout',
      ts: '2026-09-03T10:00:00Z',
      event_id: 'term-replay-1'
    } as const
    mocks.push.terminal!(frame)
    mocks.push.terminal!(frame)

    const terminal = await waitFor(() => {
      const el = screen.getByTestId('ide-panel-terminal')
      expect(el.textContent).toContain('E7_REPLAY_TERM_ONCE')
      return el
    }, { timeout: 5000 })
    const occurrences = (terminal.textContent ?? '').split('E7_REPLAY_TERM_ONCE').length - 1
    expect(occurrences).toBe(1)
  }, 30000)
})
