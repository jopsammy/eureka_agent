/**
 * F21 R10 M3-B —— diff 认知增强（统计 / 导航 / 自动定位 / 差异感知选项）对抗测试（通道 A）。
 *
 * 变更档：.trae/documents/20261008_模块8_时间线下线与diff认知重造.md（模块8-20261008-05）。
 *
 * 判据来源（人类反馈 #2 + 受控 Monaco 复现诊断）：「只是把之前和之后的文件摆在面前，
 * 没有对比自动跟随，没有高亮」——根因 = 视口不跟随差异 + 无统计/导航/位置轨。本测钉：
 * - (a) 打开即自动定位第一处差异（onDidUpdateDiff 就绪后 revealFirstDiff 恰一次）；
 * - (b) 头部统计 `+a −b · k 处差异`（summarizeLineChanges 纯函数 + 数据属性机判）；
 * - (c) 上一处/下一处导航（goToDiff previous/next）+ i/k 位置计数（resolveChangeIndex）；
 * - (d) 差异感知选项：renderOverviewRuler=true + renderIndicators=true + diffAlgorithm=advanced；
 * - 零差异负向格：按钮 disabled、不触发 reveal。
 *
 * 红先证：改前 IdeDiffView 无工具栏/无 stats/无导出纯函数/选项 renderOverviewRuler=false
 * → 本文件全部判据失败（RED）；实施后 GREEN（证据
 * test_reports/f21/r10/m3_b_panel/red|green/red|green_m3b_diff.txt）。
 *
 * 器械设计（AGENTS.md §4.8 完整导出面 + 手法库 #5 契约驱动假身）：
 * - monaco 全域以 monacoLoader stub 提供假身（记录 options / 可触发 onDidUpdateDiff /
 *   getLineChanges fixture / revealFirstDiff & goToDiff 调用记录）；
 * - 新导出纯函数经 unknown-cast 可选访问（改前 collect 不炸，红来自行为断言）；
 * - i18n 空资源 → defaultValue 兜底（文案断言用中文子串）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- monaco 假身（vi.hoisted：mock 工厂提升安全） ----

const fake = vi.hoisted(() => {
  interface FakeChange {
    originalStartLineNumber: number
    originalEndLineNumber: number
    modifiedStartLineNumber: number
    modifiedEndLineNumber: number
  }
  const state = {
    options: null as Record<string, unknown> | null,
    updateCb: null as (() => void) | null,
    lineChanges: null as FakeChange[] | null,
    modifiedLine: 1 as number | null,
    nextLine: null as number | null,
    prevLine: null as number | null,
    revealFirstDiffCalls: 0,
    goToDiffCalls: [] as string[],
    createDiffEditorCalls: 0,
    disposed: 0
  }
  const editor = {
    setModel: () => undefined,
    onDidUpdateDiff: (cb: () => void) => {
      state.updateCb = cb
      return { dispose: () => undefined }
    },
    getLineChanges: () => state.lineChanges,
    revealFirstDiff: () => {
      state.revealFirstDiffCalls += 1
    },
    goToDiff: (direction: string) => {
      state.goToDiffCalls.push(direction)
      if (direction === 'next' && state.nextLine !== null) state.modifiedLine = state.nextLine
      if (direction === 'previous' && state.prevLine !== null) state.modifiedLine = state.prevLine
    },
    getModifiedEditor: () => ({ getPosition: () => (state.modifiedLine === null ? null : { lineNumber: state.modifiedLine }) }),
    getOriginalEditor: () => ({ getScrollTop: () => 0 }),
    dispose: () => {
      state.disposed += 1
    }
  }
  const monaco = {
    editor: {
      createDiffEditor: (_container: HTMLElement, options: Record<string, unknown>) => {
        state.createDiffEditorCalls += 1
        state.options = options
        return editor
      },
      createModel: (content: string) => ({ content, dispose: () => undefined })
    }
  }
  return { state, editor, monaco }
})

vi.mock('../monacoLoader', () => ({
  loadMonaco: () => Promise.resolve(fake.monaco),
  getMonacoLoadState: () => ({ status: 'ready', error: null, workerDegraded: false, attempts: 1 }),
  recoverMonacoByReload: () => undefined,
  subscribeMonacoLoadState: () => () => undefined
}))

import * as IdeDiffViewModule from '../IdeDiffView'

const IdeDiffView = IdeDiffViewModule.IdeDiffView

type LineChangeLike = {
  originalStartLineNumber: number
  originalEndLineNumber: number
  modifiedStartLineNumber: number
  modifiedEndLineNumber: number
}

const summarize = (IdeDiffViewModule as unknown as { summarizeLineChanges?: (c: LineChangeLike[] | null) => { insertions: number; deletions: number; changes: number } }).summarizeLineChanges
const resolveIndex = (IdeDiffViewModule as unknown as { resolveChangeIndex?: (c: LineChangeLike[] | null, line: number | null) => number }).resolveChangeIndex

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

afterAll(() => {
  /* no-op */
})

let container: HTMLDivElement
let root: Root | null = null

async function flush(): Promise<void> {
  for (let i = 0; i < 8; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function mountDiff(original: string, modified: string): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeDiffView path="D:/ws/x.ts" original={original} modified={modified} />)
  })
  await flush()
  return container
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

async function emitDiff(changes: LineChangeLike[] | null, modifiedLine: number | null = null): Promise<void> {
  fake.state.lineChanges = changes
  if (modifiedLine !== null) fake.state.modifiedLine = modifiedLine
  await act(async () => {
    fake.state.updateCb?.()
  })
  await flush()
}

function resetFake(): void {
  fake.state.options = null
  fake.state.updateCb = null
  fake.state.lineChanges = null
  fake.state.modifiedLine = 1
  fake.state.nextLine = null
  fake.state.prevLine = null
  fake.state.revealFirstDiffCalls = 0
  fake.state.goToDiffCalls = []
  fake.state.createDiffEditorCalls = 0
  fake.state.disposed = 0
}

// 夹具（与受控 Monaco 探针同构）：替换 + 纯插入两处差异
const CHANGE_REPLACE: LineChangeLike = {
  originalStartLineNumber: 2,
  originalEndLineNumber: 2,
  modifiedStartLineNumber: 2,
  modifiedEndLineNumber: 2
}
const CHANGE_INSERT: LineChangeLike = {
  originalStartLineNumber: 4,
  originalEndLineNumber: 0,
  modifiedStartLineNumber: 8,
  modifiedEndLineNumber: 9
}

describe('M3-B diff：纯函数（汇总/序号反解）', () => {
  it('summarizeLineChanges：替换 1 行（+1 −1）+ 纯插入 2 行 → +3 −1 · 2 处', () => {
    expect(typeof summarize, '改前红：summarizeLineChanges 不存在').toBe('function')
    const stats = summarize!([CHANGE_REPLACE, CHANGE_INSERT])
    expect(stats).toEqual({ insertions: 3, deletions: 1, changes: 2 })
  })

  it('summarizeLineChanges：纯删除（modifiedEnd=0）→ +0 −n · 1 处', () => {
    const stats = summarize!([{ originalStartLineNumber: 5, originalEndLineNumber: 7, modifiedStartLineNumber: 5, modifiedEndLineNumber: 0 }])
    expect(stats).toEqual({ insertions: 0, deletions: 3, changes: 1 })
  })

  it('summarizeLineChanges：null/空 → 全零', () => {
    expect(summarize!(null)).toEqual({ insertions: 0, deletions: 0, changes: 0 })
    expect(summarize!([])).toEqual({ insertions: 0, deletions: 0, changes: 0 })
  })

  it('resolveChangeIndex：位置行 → 0-based 序号；行 1（首处之前）→ 0；无差异 → -1', () => {
    expect(typeof resolveIndex, '改前红：resolveChangeIndex 不存在').toBe('function')
    const changes = [CHANGE_REPLACE, CHANGE_INSERT]
    expect(resolveIndex!(changes, 2)).toBe(0)
    expect(resolveIndex!(changes, 8)).toBe(1)
    expect(resolveIndex!(changes, 1)).toBe(0)
    expect(resolveIndex!(changes, null)).toBe(-1)
    expect(resolveIndex!(null, 3)).toBe(-1)
  })
})

describe('M3-B diff：组件行为（loader 假身）', () => {
  it('(d) 差异感知选项：renderOverviewRuler=true + renderIndicators=true + diffAlgorithm=advanced + 只读保持', async () => {
    resetFake()
    await mountDiff('a\n', 'b\n')
    const options = fake.state.options
    expect(options, '改前红：未创建 diff editor（器械自检）').not.toBeNull()
    expect(options!.renderOverviewRuler, '改前红：false（无变动位置轨）').toBe(true)
    expect(options!.renderIndicators).toBe(true)
    expect(options!.diffAlgorithm).toBe('advanced')
    expect(options!.readOnly).toBe(true)
    await unmount()
  })

  it('(a) 打开即自动定位第一处差异：差异就绪 → revealFirstDiff 恰一次；重复 update 不重复 reveal', async () => {
    resetFake()
    await mountDiff('a\nb\nc\nd\n', 'a\nB2\nc\nd\nE5\n')
    await emitDiff([CHANGE_REPLACE, CHANGE_INSERT], 2)
    expect(fake.state.revealFirstDiffCalls, '改前红：无自动定位').toBe(1)
    await emitDiff([CHANGE_REPLACE, CHANGE_INSERT], 2)
    expect(fake.state.revealFirstDiffCalls, '重复 update（同内容身份）不重复定位').toBe(1)
    await unmount()
  })

  it('(b)(c) 统计与位置：+3 −1 · 2 处差异 + 1/2 计数；导航按钮驱动 goToDiff 并更新序号', async () => {
    resetFake()
    const el = await mountDiff('a\nb\nc\nd\n', 'a\nB2\nc\nd\nE5\n')
    await emitDiff([CHANGE_REPLACE, CHANGE_INSERT], 2)

    const stats = el.querySelector('[data-testid="ide-panel-diff-stats"]')
    expect(stats, '改前红：无统计头').not.toBeNull()
    expect(stats!.getAttribute('data-insertions')).toBe('3')
    expect(stats!.getAttribute('data-deletions')).toBe('1')
    expect(stats!.getAttribute('data-changes')).toBe('2')
    expect(stats!.textContent).toContain('+3')
    expect(stats!.textContent).toContain('−1')
    expect(stats!.textContent).toContain('2 处差异')

    const position = el.querySelector('[data-testid="ide-panel-diff-position"]')
    expect(position, '改前红：无位置计数').not.toBeNull()
    expect(position!.textContent).toBe('1/2')

    const next = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-next"]')
    const prev = el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-prev"]')
    expect(next, '改前红：无下一处按钮').not.toBeNull()
    expect(prev, '改前红：无上一处按钮').not.toBeNull()

    fake.state.nextLine = 8
    await act(async () => {
      next!.click()
    })
    await flush()
    expect(fake.state.goToDiffCalls).toEqual(['next'])
    expect(el.querySelector('[data-testid="ide-panel-diff-position"]')!.textContent).toBe('2/2')

    fake.state.prevLine = 2
    await act(async () => {
      prev!.click()
    })
    await flush()
    expect(fake.state.goToDiffCalls).toEqual(['next', 'previous'])
    expect(el.querySelector('[data-testid="ide-panel-diff-position"]')!.textContent).toBe('1/2')
    await unmount()
  })

  it('零差异负向格：k=0 → +0 −0 · 0 处差异 + 按钮 disabled + 不 reveal', async () => {
    resetFake()
    const el = await mountDiff('same\n', 'same\n')
    await emitDiff([], 1)
    const stats = el.querySelector('[data-testid="ide-panel-diff-stats"]')!
    expect(stats.getAttribute('data-changes')).toBe('0')
    expect(stats.textContent).toContain('0 处差异')
    expect(el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-next"]')!.disabled).toBe(true)
    expect(el.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-prev"]')!.disabled).toBe(true)
    expect(fake.state.revealFirstDiffCalls).toBe(0)
    await unmount()
  })
})
