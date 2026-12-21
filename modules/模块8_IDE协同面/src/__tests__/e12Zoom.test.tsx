/**
 * f13-infra-sweep T9-F.2 —— E12 monaco 最大化/缩放控件 对抗测试（通道 A）。
 *
 * 变更文档：.trae/documents/20260928_模块8_E12monaco缩放.md（模块8-20260928-01）。
 *
 * 红先证（I8）：本测试先对现码跑出 RED（证据 evidence/T9F/e12_a_red.txt）——
 * 改前工具栏无最大化按钮、Dock 无档位按钮、IDE_PANEL_WIDTH_STAGES 未导出；
 * 修复后转 GREEN（e12_a_green.txt）。
 *
 * 注入设计（手法库 #5 可控 mock 变体 + 控件点击确定性注入）：
 * - 探头：工具栏控件存在性 + data-maximized / data-stage 属性迁移（DOM 快照）；
 * - 触发：jsdom 原生 .click()（确定性，非概率手段）；
 * - monaco-editor 动态 import 走模块边界 mock（file=null 时 EditorBody 不渲染、
 *   编辑器实例不创建——mock 仅阻断真实 chunk 加载，不镜像任何实现逻辑）；
 * - 基线：① 改前行为（无控件 → 红）；② 模块8 suite 7 文件 69p/0f 零劣化；
 *   ③ 默认档 = 旧硬钉值 min(40vw, 640px)（独立反查锚，防默认行为漂移）。
 *
 * IdePanel 布局切换（兄弟 zone 隐藏）在 jsdom 不可机械化（IdePanel 依赖
 * Monaco/xterm，jsdom 不渲染——既有工程事实，见 govVisual.test.tsx 头注），
 * 归通道 B（批5c T9-F.4 统一 dev 窗口）真实 DOM 断言钉定，不在此冒充覆盖。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeEditorPane } from '../IdeEditorPane'
import { IdePanelDock, IDE_PANEL_WIDTH_STAGES } from '../IdePanelDock'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

/** monaco 模块边界 mock：最小桩（create 不被调用——file=null 时 EditorBody 不挂载）。 */
vi.mock('monaco-editor/editor/editor.api.js', () => ({
  editor: {
    create: () => ({}),
    createModel: () => ({ dispose() {} }),
    setTheme: () => {}
  },
  KeyMod: { CtrlCmd: 0 },
  KeyCode: { KeyS: 0 },
  Range: class {}
}))

vi.mock('../monacoEditorWorker?worker&inline', () => ({
  default: class FakeWorker {}
}))

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

beforeEach(() => {
  resetIdePanelStoreForTest()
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

describe('E12 编辑器级最大化/还原（IdeEditorPane）', () => {
  it('工具栏存在最大化按钮，点击一次触发一次 onToggleMaximize（注入=控件点击）', async () => {
    const spy = vi.fn()
    const el = await mount(
      <IdeEditorPane file={null} gateLocked={false} reveal={null} onToggleMaximize={spy} />
    )
    const btn = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-editor-maximize"]')
    expect(btn, '改前红：工具栏仅 5 件（Path/Oversize/Quote/Save/Lock），无最大化按钮').not.toBeNull()
    expect(btn!.getAttribute('data-maximized')).toBe('false')
    await act(async () => {
      btn!.click()
    })
    expect(spy).toHaveBeenCalledTimes(1)
    await act(async () => {
      btn!.click()
    })
    expect(spy).toHaveBeenCalledTimes(2)
    await unmount()
  })

  it('EditorPaneContainer 携带 data-maximized 并随 prop 迁移（false→true→false 往返幂等锚）', async () => {
    const spy = vi.fn()
    const el = await mount(
      <IdeEditorPane file={null} gateLocked={false} reveal={null} maximized={false} onToggleMaximize={spy} />
    )
    const pane = el.querySelector('[data-testid="ide-panel-editor"]')!
    expect(pane.getAttribute('data-maximized')).toBe('false')
    await rerender(<IdeEditorPane file={null} gateLocked={false} reveal={null} maximized={true} onToggleMaximize={spy} />)
    expect(pane.getAttribute('data-maximized')).toBe('true')
    await rerender(<IdeEditorPane file={null} gateLocked={false} reveal={null} maximized={false} onToggleMaximize={spy} />)
    expect(pane.getAttribute('data-maximized')).toBe('false')
    await unmount()
  })

  it('宿主未接 onToggleMaximize 时按钮不渲染（向后兼容——cherry dist 未重建期零变化）', async () => {
    const el = await mount(<IdeEditorPane file={null} gateLocked={false} reveal={null} />)
    expect(el.querySelector('[data-testid="ide-panel-editor-maximize"]')).toBeNull()
    await unmount()
  })
})

describe('E12 面板级宽度档位（IdePanelDock）', () => {
  it('宽度档位常量契约：三档互异、默认档 [1] = 旧硬钉值 min(40vw, 640px)（零行为变更锚）', () => {
    expect(IDE_PANEL_WIDTH_STAGES, '改前红：IdePanelDock 未导出 IDE_PANEL_WIDTH_STAGES').toBeDefined()
    expect(IDE_PANEL_WIDTH_STAGES).toHaveLength(3)
    expect(new Set(IDE_PANEL_WIDTH_STAGES).size).toBe(3)
    expect(IDE_PANEL_WIDTH_STAGES[1]).toBe('min(40vw, 640px)')
  })

  it('Dock 存在档位按钮且默认 data-stage=1；连续点击循环迁移 1→2→0→1（幂等往返）', async () => {
    const el = await mount(<IdePanelDock agentId="a1" sessionId="s1" />)
    const btn = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-width-stage"]')
    expect(btn, '改前红：ToggleRail 仅开关按钮，无宽度档位按钮').not.toBeNull()
    expect(btn!.getAttribute('data-stage')).toBe('1')
    await act(async () => {
      btn!.click()
    })
    expect(btn!.getAttribute('data-stage')).toBe('2')
    await act(async () => {
      btn!.click()
    })
    expect(btn!.getAttribute('data-stage')).toBe('0')
    await act(async () => {
      btn!.click()
    })
    expect(btn!.getAttribute('data-stage')).toBe('1')
    await unmount()
  })
})
