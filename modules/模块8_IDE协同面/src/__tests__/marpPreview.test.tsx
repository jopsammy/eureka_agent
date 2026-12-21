/**
 * 模块8 —— Marp 幻灯片预览组件（通道 A，真实 marp-core）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 红先证：改前无 `MarpPreview` 模块 ⇒ import 失败（RED）；实现后 GREEN。
 * 真实 marp-core 渲染；jsdom 下 `attachShadow` 可用，故直接断言 Shadow DOM 内 section。
 */
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'

import type { IdePanelFileView } from '../idePanelStore'
import { MarpPreview } from '../MarpPreview'
import { __resetMarpLoaderForTest, renderMarp } from '../marpLoader'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const DECK: IdePanelFileView = {
  path: 'D:/ws/slides/deck.marp.md',
  content:
    '---\nmarp: true\n---\n\n# Page 1\n\n![a](pic/a.png)\n\n---\n\n# Page 2\n\n---\n\n# Page 3',
  hash: 'hash-marp-1',
  mtimeMs: 1,
  size: 10
}

const EMPTY: IdePanelFileView = {
  path: 'D:/ws/slides/empty.marp.md',
  content: '   \n',
  hash: 'hash-empty',
  mtimeMs: 1,
  size: 0
}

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

async function waitFor(predicate: () => boolean, timeoutMs = 15000): Promise<void> {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    if (predicate()) return
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 10))
    })
  }
  throw new Error('waitFor timeout')
}

const indicatorText = (el: HTMLElement): string =>
  el.querySelector('[data-testid="ide-panel-marp-page-indicator"]')?.textContent ?? ''
const rootEl = (el: HTMLElement) => el.querySelector<HTMLElement>('[data-testid="ide-panel-marp-preview"]')
const viewport = (el: HTMLElement) => el.querySelector<HTMLElement>('[data-testid="ide-panel-marp-viewport"]')
const btn = (el: HTMLElement, id: string) => el.querySelector<HTMLButtonElement>(`[data-testid="${id}"]`)

async function click(el: HTMLElement, id: string): Promise<void> {
  const b = btn(el, id)
  expect(b, `按钮 ${id} 必须存在`).not.toBeNull()
  await act(async () => {
    b!.click()
  })
}

beforeAll(async () => {
  // 预热动态 import（真实 marp-core）——避免首测超时。
  await renderMarp('# warm-up')
}, 60000)

afterAll(() => {
  __resetMarpLoaderForTest()
})

describe('MP-R1：真实 marp-core 渲染 + Shadow DOM', () => {
  it('加载后 3 页、页码 1/3、Shadow DOM 内当前页 section 正确、script 已剥离', async () => {
    const el = await mount(<MarpPreview file={DECK} />)
    await waitFor(() => indicatorText(el).includes('/ 3'))

    expect(rootEl(el), 'Marp 预览根在场').not.toBeNull()
    expect(indicatorText(el)).toBe('第 1 / 3 页')
    expect(rootEl(el)!.getAttribute('data-num-pages')).toBe('3')
    expect(rootEl(el)!.getAttribute('data-page')).toBe('1')

    const vp = viewport(el)!
    expect(vp.shadowRoot, 'Shadow DOM 已挂载').not.toBeNull()
    const section = vp.shadowRoot!.querySelector('section')
    expect(section, '当前页 section 在 Shadow DOM 内').not.toBeNull()
    expect(section!.textContent ?? '').toContain('Page 1')
    expect(vp.shadowRoot!.querySelector('script'), 'marp auto-scaling script 必须被剥离').toBeNull()
    await unmount()
  })

  it('相对路径图片解析为 file URL（按 Marp 文件目录）', async () => {
    const el = await mount(<MarpPreview file={DECK} />)
    await waitFor(() => indicatorText(el).includes('/ 3'))
    const img = viewport(el)!.shadowRoot!.querySelector('img')
    expect(img, '第 1 页含图片').not.toBeNull()
    expect(img!.getAttribute('src')).toBe('file:///D:/ws/slides/pic/a.png')
    await unmount()
  })
})

describe('MP-R2：翻页与 clamp', () => {
  it('next 递增、末页 clamp；prev 递减、首页 clamp', async () => {
    const el = await mount(<MarpPreview file={DECK} />)
    await waitFor(() => indicatorText(el).includes('/ 3'))

    await click(el, 'ide-panel-marp-next')
    expect(indicatorText(el)).toBe('第 2 / 3 页')
    await click(el, 'ide-panel-marp-next')
    expect(indicatorText(el)).toBe('第 3 / 3 页')
    await click(el, 'ide-panel-marp-next')
    expect(indicatorText(el), '末页不得越界').toBe('第 3 / 3 页')

    await click(el, 'ide-panel-marp-prev')
    expect(indicatorText(el)).toBe('第 2 / 3 页')
    await click(el, 'ide-panel-marp-prev')
    expect(indicatorText(el)).toBe('第 1 / 3 页')
    await click(el, 'ide-panel-marp-prev')
    expect(indicatorText(el), '首页不得低于 1').toBe('第 1 / 3 页')
    await unmount()
  })

  it('键盘 ArrowRight / ArrowLeft / PageDown 翻页', async () => {
    const el = await mount(<MarpPreview file={DECK} />)
    await waitFor(() => indicatorText(el).includes('/ 3'))
    const vp = viewport(el)!

    const press = async (key: string): Promise<void> => {
      await act(async () => {
        vp.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true }))
      })
    }

    await press('ArrowRight')
    expect(indicatorText(el)).toBe('第 2 / 3 页')
    await press('PageDown')
    expect(indicatorText(el)).toBe('第 3 / 3 页')
    await press('ArrowLeft')
    expect(indicatorText(el)).toBe('第 2 / 3 页')
    await press('PageUp')
    expect(indicatorText(el)).toBe('第 1 / 3 页')
    await unmount()
  })
})

describe('MP-R3：空内容明确提示', () => {
  it('空内容 → 空提示 + 页码 0/0', async () => {
    const el = await mount(<MarpPreview file={EMPTY} />)
    await waitFor(() => el.querySelector('[data-testid="ide-panel-marp-empty"]') !== null)
    expect(el.querySelector('[data-testid="ide-panel-marp-empty"]')).not.toBeNull()
    expect(indicatorText(el)).toBe('第 0 / 0 页')
    await unmount()
  })
})
