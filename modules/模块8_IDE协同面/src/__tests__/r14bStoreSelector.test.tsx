/**
 * F21 R14 Lane B —— idePanelStore selector 变体（热点③）对抗测试（通道 A）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md（模块8-20261011-05）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：`idePanelStore.ts:1135` 仅全量 `useIdePanelStore`（无 selector 变体）。
 *   本文件经命名空间软访问（缺导出即降级全量订阅）⇒ 改前**行为面断言直接红**
 *   （无关 store 变化下收窄消费者被全量订阅拖入重渲——计数断言 AssertionError，
 *   非 collect/TypeError 红）；
 * - 修后：选择等价复用旧引用（useSyncExternalStore 快照恒等 → 零重渲）；
 *   目标字段变化 → 重渲；全量订阅对照格同样变化下仍重渲（区分力证明——非恒真）。
 *
 * 探头：组件体渲染计数（每次函数体执行即 +1）+ DOM 文本。
 * 基线：全量订阅（现状行为）作对照通道；`shallowEqualSelection` 未导出时对象探针
 * 降级无自定义比较（对象引用恒不等 → 恒重渲）——同为改前红形态。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { IdePanelPanelTraceEvent } from '../types'

import * as storeModule from '../idePanelStore'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

type IdePanelStateShape = ReturnType<typeof idePanelStore.getState>
type SelectorHook = <T>(selector: (s: IdePanelStateShape) => T, isEqual?: (a: T, b: T) => boolean) => T

/** 软访问（改前缺导出 → undefined → 降级全量订阅；修后为真导出）。 */
const selectorHook = (storeModule as unknown as { useIdePanelStoreSelector?: SelectorHook }).useIdePanelStoreSelector
const shallowEqualImpl = (
  storeModule as unknown as {
    shallowEqualSelection?: <T extends Record<string, unknown>>(a: T, b: T) => boolean
  }
).shallowEqualSelection

function useMaybeSelector<T>(selector: (s: IdePanelStateShape) => T, isEqual?: (a: T, b: T) => boolean): T {
  const { useIdePanelStore } = storeModule
  if (!selectorHook) {
    // 改前降级：全量订阅（行为面即热点③原形态——任何 setState 全量重渲）
    return useIdePanelStore() as unknown as T
  }
  return selectorHook(selector, isEqual)
}

const counts = { narrowed: 0, objectSel: 0, full: 0 }

function NarrowedProbe(): ReactElement {
  counts.narrowed += 1
  const mp = useMaybeSelector((s) => s.markdownPreview)
  return <i data-testid="narrowed">{typeof mp === 'boolean' ? String(mp) : 'fallback'}</i>
}

function ObjectProbe(): ReactElement {
  counts.objectSel += 1
  const sel = useMaybeSelector((s) => ({ open: s.open, diff: s.diffCollapsed }), shallowEqualImpl)
  return (
    <i data-testid="object">
      {String(sel.open)}:{String(sel.diff)}
    </i>
  )
}

function FullProbe(): ReactElement {
  counts.full += 1
  const state = storeModule.useIdePanelStore()
  return <i data-testid="full">{state.traces.length}</i>
}

let container: HTMLDivElement | null = null
let root: Root | null = null

async function mountAll(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(
      <>
        <NarrowedProbe />
        <ObjectProbe />
        <FullProbe />
      </>
    )
  })
  return container
}

async function unmountAll(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
  container = null
}

const traceEvt = (id: string): IdePanelPanelTraceEvent => ({
  kind: 'edit',
  path: `D:/ws/${id}.py`,
  agent: 'main',
  session_id: 'ses-1',
  summary: `edit ${id}`,
  ts: '2026-10-11T00:00:00Z',
  event_id: id
})

describe('R14B（热点③）：useIdePanelStoreSelector 细粒度订阅', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    resetIdePanelStoreForTest()
    counts.narrowed = 0
    counts.objectSel = 0
    counts.full = 0
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('无关变更（trace 批/gate 噪声）→ 收窄消费者零重渲；全量订阅对照仍重渲（区分力）', async () => {
    const el = await mountAll()
    // 器械自检：三个探针锚点全部在场（观测动作确实发生）
    expect(el.querySelectorAll('[data-testid="narrowed"]').length).toBe(1)
    expect(el.querySelectorAll('[data-testid="object"]').length).toBe(1)
    expect(el.querySelectorAll('[data-testid="full"]').length).toBe(1)
    expect([counts.narrowed, counts.objectSel, counts.full]).toEqual([1, 1, 1])

    // 无关变更 1：trace 批（噪声源本体形态——200ms 批窗 flush）
    await act(async () => {
      idePanelStore.addTraceEvent(traceEvt('e-1'))
      vi.advanceTimersByTime(250)
    })
    // 无关变更 2：gate（per-root 独立——与本三探针选择面无关）
    await act(async () => {
      idePanelStore.setGate('D:/ws/other', { locked: true, reason: null })
    })

    expect(counts.narrowed, '改前红：全量订阅下 trace/gate 噪声即重渲（selector 收窄后应零重渲）').toBe(1)
    expect(counts.objectSel, '改前红：对象选择器浅比较缺位/未收窄 → 噪声重渲').toBe(1)
    expect(counts.full, '对照格：全量订阅在同类变更下必须重渲（证明变更确有通知——判据非恒真）').toBe(3)

    await unmountAll()
  })

  it('目标字段变化 → 收窄消费者重渲且值跟随（正向对照）', async () => {
    const el = await mountAll()

    await act(async () => {
      idePanelStore.setMarkdownPreview(false)
    })
    expect(counts.narrowed, '目标字段变化必须重渲（selector 不得吞真实变化）').toBe(2)
    expect(el.querySelector('[data-testid="narrowed"]')?.textContent).toBe('false')

    await act(async () => {
      idePanelStore.setDiffCollapsed(true)
    })
    expect(counts.objectSel, '对象选择器命中字段变化 → 重渲').toBe(2)
    expect(el.querySelector('[data-testid="object"]')?.textContent).toBe('false:true')

    await unmountAll()
  })
})
