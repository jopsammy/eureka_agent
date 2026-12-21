/**
 * f39 W3 / T2：单终止按钮（activity-scoped）组件测试。
 *
 * 判据：单弹层 `[data-terminate-entry]`=1、`[data-terminate-scope]`=0；文案含「及其下级」；
 * 全静默 ⇒ 入口禁用 + 提示；activityUnknown ⇒ fail-closed 可终止并有提示。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { terminationPreview, TerminationModal, type TerminationModalProps } from '../view/TerminationModal'

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
})

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

const props = (over: Partial<TerminationModalProps> = {}): TerminationModalProps => ({
  nodeId: 'n1',
  title: '子代理',
  open: true,
  subtreeActive: true,
  subtreeActivityUnknown: false,
  runningDescendantCount: 2,
  preset: 'none',
  onPresetChange: vi.fn(),
  note: '',
  onNoteChange: vi.fn(),
  descendantCount: 2,
  busy: false,
  error: null,
  onConfirm: vi.fn(),
  onCancel: vi.fn(),
  ...over
})

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

describe('TerminationModal：单按钮 / 活动门', () => {
  it('单弹层恰一个终止入口、零 scope 控件；文案含「及其下级」+ 运行下级计数', () => {
    render(<TerminationModal {...props()} />)
    expect(qa('[data-terminate-modal="true"]').length, '自检：弹层命中 > 0').toBe(1)
    expect(qa('[data-terminate-entry]').length).toBe(1)
    expect(qa('[data-terminate-scope]').length).toBe(0)
    expect(q('[data-terminate-modal]')?.textContent).toContain('及其下级')
    expect(q('[data-terminate-preview]')?.textContent).toBe('将终止该节点及 2 个仍在运行的下级')
    expect(q('[data-terminate-confirm]')?.hasAttribute('disabled')).toBe(false)

    mustThrowAssertion(() => expect(qa('[data-terminate-scope]').length).toBe(1))
  })

  it('全静默 ⇒ 入口禁用 + 提示（不伪造可终止）', () => {
    render(<TerminationModal {...props({ subtreeActive: false })} />)
    const entry = q('[data-terminate-entry]') as HTMLButtonElement
    expect(entry.disabled, '全静默 ⇒ 禁用').toBe(true)
    expect(entry.getAttribute('data-terminate-disabled')).toBe('true')
    expect(q('[data-terminate-hint="all-silent"]')).not.toBeNull()
    expect(q('[data-terminate-preview]')?.textContent).toBe('将终止该节点及其仍在运行的下级')

    mustThrowAssertion(() => expect(entry.disabled).toBe(false))
  })

  it('activityUnknown ⇒ fail-closed（仍可终止）+ unknown 提示', () => {
    render(<TerminationModal {...props({ subtreeActivityUnknown: true })} />)
    const entry = q('[data-terminate-entry]') as HTMLButtonElement
    expect(entry.disabled).toBe(false)
    expect(q('[data-terminate-hint="activity-unknown"]')).not.toBeNull()
    expect(q('[data-terminate-modal]')?.getAttribute('data-terminate-activity-unknown')).toBe('true')
  })

  it('terminationPreview 纯函数：N 计数不虚报', () => {
    expect(terminationPreview(0)).toBe('将终止该节点及其仍在运行的下级')
    expect(terminationPreview(3)).toBe('将终止该节点及 3 个仍在运行的下级')
    expect(terminationPreview(-1)).toBe('将终止该节点及其仍在运行的下级')
  })
})
