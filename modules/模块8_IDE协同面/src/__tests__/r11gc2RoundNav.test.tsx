/**
 * F21 R11 G-C2 —— #8 跨文件顺序导航（IdeDiffView 边界移交 + IdeDiffRoundView 文件流转）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md（模块8-20261010-02）。
 * 人类裁决形态（登记档 §六-4）：「轮次折叠 + 顺序导航——单文件可点 + 整轮跨文件连续导航」。
 *
 * 判据：
 * - 单文件模式（无 onNavOverflow）行为不变：边界 next/prev 仍走 monaco goToDiff（现状保持）；
 * - 轮模式（onNavOverflow 在场）：文件内最后一处按 next → 移交父级（不调 monaco goToDiff）；
 *   首处按 prev → 移交父级；文件内中部 → 正常 goToDiff；
 * - fileIndicator 渲染：位置计数前缀「第 i/N 文件」（data-file-indicator）；
 * - IdeDiffRoundView：2 文件轮——overflow next → activeIndex 0→1（第二个文件挂载、指示更新）；
 *   末文件 overflow next → 环回第 1 文件；onExit 回调（退出整轮）。
 *
 * 红先证：改前 IdeDiffView 无 onNavOverflow/fileIndicator（边界点击恒走 goToDiff → 移交断言
 * 红）；IdeDiffRoundView 不存在（动态 import 失败 → 红）。
 */
import i18n from 'i18next'
import { act, useState as useStateHook } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- monaco 假身（m3bDiffCognition.test.tsx 同源——记录 goToDiff/位置驱动） ----

const fake = vi.hoisted(() => {
  interface FakeChange {
    originalStartLineNumber: number
    originalEndLineNumber: number
    modifiedStartLineNumber: number
    modifiedEndLineNumber: number
  }
  const state = {
    updateCb: null as (() => void) | null,
    lineChanges: null as FakeChange[] | null,
    modifiedLine: 1 as number | null,
    nextLine: null as number | null,
    prevLine: null as number | null,
    goToDiffCalls: [] as string[],
    createDiffEditorCalls: 0,
    modelSets: [] as string[]
  }
  const editor = {
    setModel: (m: { original: { content: string }; modified: { content: string } }) => {
      state.modelSets.push(m.modified.content)
    },
    onDidUpdateDiff: (cb: () => void) => {
      state.updateCb = cb
      return { dispose: () => undefined }
    },
    getLineChanges: () => state.lineChanges,
    revealFirstDiff: () => undefined,
    goToDiff: (direction: string) => {
      state.goToDiffCalls.push(direction)
      if (direction === 'next' && state.nextLine !== null) state.modifiedLine = state.nextLine
      if (direction === 'previous' && state.prevLine !== null) state.modifiedLine = state.prevLine
    },
    getModifiedEditor: () => ({ getPosition: () => (state.modifiedLine === null ? null : { lineNumber: state.modifiedLine }) }),
    dispose: () => undefined
  }
  const monaco = {
    editor: {
      createDiffEditor: () => {
        state.createDiffEditorCalls += 1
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

import { IdeDiffView } from '../IdeDiffView'

type IdeDiffRoundModule = typeof import('../IdeDiffRoundView')

let roundMod: IdeDiffRoundModule | null = null

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  roundMod = (await import('../IdeDiffRoundView').catch(() => null)) as IdeDiffRoundModule | null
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

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

async function emitDiff(changes: Array<{ originalStartLineNumber: number; originalEndLineNumber: number; modifiedStartLineNumber: number; modifiedEndLineNumber: number }> | null, modifiedLine: number | null = null): Promise<void> {
  fake.state.lineChanges = changes
  if (modifiedLine !== null) fake.state.modifiedLine = modifiedLine
  await act(async () => {
    fake.state.updateCb?.()
  })
  await flush()
}

function resetFake(): void {
  fake.state.updateCb = null
  fake.state.lineChanges = null
  fake.state.modifiedLine = 1
  fake.state.nextLine = null
  fake.state.prevLine = null
  fake.state.goToDiffCalls = []
  fake.state.createDiffEditorCalls = 0
  fake.state.modelSets = []
}

/** 两处差异夹具：modified 行 2（替换）与行 8-9（纯插入）。 */
const CHANGES = [
  { originalStartLineNumber: 2, originalEndLineNumber: 2, modifiedStartLineNumber: 2, modifiedEndLineNumber: 2 },
  { originalStartLineNumber: 4, originalEndLineNumber: 0, modifiedStartLineNumber: 8, modifiedEndLineNumber: 9 }
]

describe('R11 G-C2：IdeDiffView 边界移交（onNavOverflow）', () => {
  it('单文件模式（无 onNavOverflow）现状保持：末处 next 仍走 monaco goToDiff（轮内 wrap 行为不变）', async () => {
    resetFake()
    container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
    await act(async () => {
      root!.render(<IdeDiffView path="D:/ws/x.ts" original={'a\nb\n'} modified={'a\nB2\n'} />)
    })
    await flush()
    await emitDiff(CHANGES, 8) // 末处（index 1/2）
    const next = container.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-next"]')!
    await act(async () => {
      next.click()
    })
    await flush()
    expect(fake.state.goToDiffCalls, '现状保持：边界 next 走 monaco').toEqual(['next'])
    await unmount()
  })

  it('轮模式：末处 next → 移交父级（不调 monaco）；首处 prev → 移交；中部 next → 正常 goToDiff', async () => {
    resetFake()
    const overflow = vi.fn()
    container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
    await act(async () => {
      root!.render(
        <IdeDiffView path="D:/ws/x.ts" original={'a\nb\n'} modified={'a\nB2\n'} onNavOverflow={overflow} fileIndicator="第 1/2 文件" />
      )
    })
    await flush()
    await emitDiff(CHANGES, 8) // 末处
    const next = container.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-next"]')!
    const prev = container.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-prev"]')!
    await act(async () => {
      next.click()
    })
    await flush()
    expect(overflow, '改前红：无移交（goToDiff 照走）').toHaveBeenCalledWith('next')
    expect(fake.state.goToDiffCalls, '移交时不得调 monaco goToDiff').toEqual([])

    await emitDiff(CHANGES, 2) // 首处
    await act(async () => {
      prev.click()
    })
    await flush()
    expect(overflow).toHaveBeenCalledWith('previous')
    expect(fake.state.goToDiffCalls).toEqual([])

    // 中部（index 0 → next）：正常文件内导航
    fake.state.nextLine = 8
    await act(async () => {
      next.click()
    })
    await flush()
    expect(fake.state.goToDiffCalls, '中部正常 goToDiff').toEqual(['next'])
    expect(overflow).toHaveBeenCalledTimes(2)
    await unmount()
  })

  it('fileIndicator 渲染：位置计数前缀「第 1/2 文件 · 1/2」（data-file-indicator）', async () => {
    resetFake()
    container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
    await act(async () => {
      root!.render(<IdeDiffView path="D:/ws/x.ts" original={'a\nb\n'} modified={'a\nB2\n'} fileIndicator="第 1/2 文件" />)
    })
    await flush()
    await emitDiff(CHANGES, 2)
    const position = container.querySelector('[data-testid="ide-panel-diff-position"]')!
    expect(position.getAttribute('data-file-indicator')).toBe('第 1/2 文件')
    expect(position.textContent).toBe('第 1/2 文件 · 1/2')
    await unmount()
  })
})

describe('R11 G-C2：IdeDiffRoundView（轮模式跨文件流转）', () => {
  it('模块存在（改前红：IdeDiffRoundView 不存在）', () => {
    expect(roundMod, '改前红：模块缺失').not.toBeNull()
  })

  it('2 文件轮：overflow next → 第 2 文件挂载 + 指示更新；末文件 next → 环回第 1 文件；onExit', async () => {
    expect(roundMod, '器械自检：模块在场').not.toBeNull()
    resetFake()
    const files = [
      { path: 'D:/ws/r1a.ts', baseline: 'A0\n', current: 'A1\n' },
      { path: 'D:/ws/r1b.ts', baseline: 'B0\n', current: 'B1\n' }
    ]
    const indices: number[] = []
    const onExit = vi.fn()
    const RoundView = roundMod!.IdeDiffRoundView
    // 受控挂载（生产同构：IdePanel 持 activeIndex 状态，回调驱动流转）
    function Harness() {
      const [idx, setIdx] = useStateHook(0)
      return (
        <RoundView
          files={files}
          activeIndex={idx}
          onActiveIndexChange={(i) => {
            indices.push(i)
            setIdx(i)
          }}
          onExit={onExit}
        />
      )
    }
    container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
    await act(async () => {
      root!.render(<Harness />)
    })
    await flush()
    expect(container.querySelector('[data-testid="ide-panel-diff-round-view"]')).not.toBeNull()
    expect(container.querySelector('[data-testid="ide-panel-diff-round-view"]')!.getAttribute('data-file-count')).toBe('2')
    expect(fake.state.modelSets.at(-1), '首文件内容挂载').toBe('A1\n')

    await emitDiff(CHANGES, 8) // 首文件末处
    const next = container.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-next"]')!
    await act(async () => {
      next.click()
    })
    await flush()
    expect(indices, '改前红：无跨文件流转（overflow 不被调用）').toContain(1)
    // 第二文件挂载（key=path 重挂）+ 指示更新
    expect(fake.state.modelSets.at(-1)).toBe('B1\n')
    await emitDiff(CHANGES, 2)
    const position = container.querySelector('[data-testid="ide-panel-diff-position"]')!
    expect(position.textContent).toContain('第 2/2 文件')

    // 末文件首处 prev → 环回第 1 文件（index 1 → 0）
    const prev = container.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-prev"]')!
    await act(async () => {
      prev.click()
    })
    await flush()
    expect(indices.at(-1)).toBe(0)
    expect(fake.state.modelSets.at(-1)).toBe('A1\n')

    // 退出整轮
    const exit = container.querySelector<HTMLButtonElement>('[data-testid="ide-panel-diff-round-exit"]')!
    await act(async () => {
      exit.click()
    })
    await flush()
    expect(onExit).toHaveBeenCalledTimes(1)
    await unmount()
  })
})
