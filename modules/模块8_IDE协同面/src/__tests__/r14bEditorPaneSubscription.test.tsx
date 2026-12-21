/**
 * F21 R14 Lane B —— IdeEditorPane 订阅收窄（热点②）对抗测试（通道 A）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md（模块8-20261011-05）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：`IdeEditorPane.tsx:78` `useIdePanelStore()`（全量订阅）——store 任一 setState
 *   （trace 批/gate/fs 噪声）都重渲编辑器面（经热点①触发预览重解析）。
 * - 修后：`useIdePanelStoreSelector((s) => s.markdownPreview)`（唯一消费字段）——
 *   无关噪声零重渲；markdownPreview 变化仍重渲（selector 不得装死）。
 *
 * 探头：React `<Profiler>`（子树 commit 计数——重渲即 onRender 触发）；
 * 基线：改前行为 = 无关变化 +1 commit（RED）；对照：目标字段变化两态都必须 +1 commit。
 * mock 纪律：monaco 边界最小桩（e1 同款，导出面完整）。
 */
import { act, Profiler } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { idePanelStore, resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

vi.mock('monaco-editor/editor/editor.api.js', () => ({
  editor: {
    create: () => ({
      updateOptions: () => undefined,
      onDidChangeCursorSelection: () => ({ dispose: () => undefined }),
      onDidChangeModelContent: () => ({ dispose: () => undefined }),
      addCommand: () => undefined,
      layout: () => undefined,
      setModel: () => undefined,
      getValue: () => '',
      dispose: () => undefined
    }),
    createModel: () => ({ getValue: () => '', setValue: () => undefined, dispose() {} }),
    setTheme: () => {}
  },
  KeyMod: { CtrlCmd: 0 },
  KeyCode: { KeyS: 0 },
  Range: class {},
  languages: {
    getLanguages: () => [],
    register: () => undefined,
    registerTokensProviderFactory: () => undefined,
    setMonarchTokensProvider: () => undefined,
    setLanguageConfiguration: () => undefined,
    onLanguageEncountered: () => undefined,
    getEncodedLanguageId: () => 1
  }
}))

vi.mock('../monacoEditorWorker?worker&inline', () => ({
  default: class FakeWorker {}
}))

const TS_FILE: IdePanelFileView = { path: 'D:/ws14b/main.ts', content: 'const x = 1', hash: 'h', mtimeMs: 1, size: 1 }

let container: HTMLDivElement | null = null
let root: Root | null = null
let commits = 0

async function flushAsync(rounds = 8): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountPane(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(
      <Profiler
        id="r14b-pane"
        onRender={() => {
          commits += 1
        }}>
        <IdeEditorPane file={TS_FILE} gateLocked={false} reveal={null} />
      </Profiler>
    )
  })
  await flushAsync()
  return container
}

async function unmountPane(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
  container = null
}

describe('R14B（热点②）：IdeEditorPane 订阅收窄（无关噪声零重渲）', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
    resetIdePanelHostForTest()
    commits = 0
  })

  it('trace 批/gate 噪声 → 编辑器面子树零 commit；markdownPreview 变化 → commit（正向）', async () => {
    const el = await mountPane()
    // 器械自检：编辑器面容器在场（观测动作确实发生）
    expect(el.querySelector('[data-testid="ide-panel-editor"]')).not.toBeNull()
    // 落定窗（monaco 异步链的 setDirty/加载状态提交在此收尾——不得混入噪声判据）
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 300))
    })
    const baseline = commits
    expect(baseline).toBeGreaterThanOrEqual(1)
    // 静默窗自检：无操作期间零 commit（观测器械已稳定——否则本判据不可判）
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 120))
    })
    expect(commits, '静默窗稳定自检（落定后无残留提交）').toBe(baseline)

    await act(async () => {
      idePanelStore.addTraceEvent({
        kind: 'edit',
        path: 'D:/ws14b/noise.py',
        agent: 'main',
        session_id: 'ses-1',
        summary: 'noise',
        ts: '2026-10-11T00:00:00Z',
        event_id: 'noise-1'
      })
    })
    // 批窗（BATCH_WINDOW_MS=200）实钟等待——不引入 fake timers（防调度器跨 teardown 残留）
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 260))
    })
    await act(async () => {
      idePanelStore.setGate('D:/ws14b/root', { locked: true, reason: null })
    })

    expect(commits, '改前红：全量订阅下 trace/gate 噪声触发编辑器面重渲').toBe(baseline)

    // 正向：订阅字段真实变化 → 必须重渲
    await act(async () => {
      idePanelStore.setMarkdownPreview(false)
    })
    expect(commits, 'markdownPreview 变化必须重渲（selector 不得装死）').toBe(baseline + 1)

    await unmountPane()
  })
})
