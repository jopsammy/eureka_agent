/**
 * 模块17 叶2 · SessionStatusStrip 四轴（liveness / suspend_kind / terminal_resumable）呈现 —— 红先证。
 *
 * 契约：`.trae/documents/20261213_模块17_状态机联动点与接线改造.md` §三要害2/3、§四路2叶2；
 *       `.trae/documents/20261213_模块17_三套状态词汇映射基线.md` §二2.2 与 §三「UI 必须消费」。
 *
 * 判据（红先证两跑制）：
 * - RED（实现前）：`SessionStatusStrip` 无 `liveness` / `suspendKind` props ⇒ 传入被忽略，
 *   不渲染「等待中」/「无进展」横幅、无 `data-session-liveness` 轴属性 ⇒ 下列断言失败。
 * - GREEN（实现后）：suspended(task) 显式「等待中…同步等待子任务」；stalled 显式「无进展…」；
 *   interrupted + resumable=false ⇒「中断（不可续）」；resumable=true ⇒「中断（可续）」。
 *   全程无「重来」入口、不渲染 failed（红线不变）。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { SessionStatusStrip } from '../view/SessionStatusStrip'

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

const strip = (): HTMLElement => {
  const el = document.querySelector('[data-session-status]') as HTMLElement | null
  expect(el, '双态徽标容器在场').not.toBeNull()
  return el as HTMLElement
}

describe('四轴呈现：liveness / suspend_kind / terminal_resumable（叶2）', () => {
  it('suspended(task) ⇒ 显式「等待中」+ 同步等待子任务，并暴露 liveness / suspend_kind 轴', () => {
    render(
      <SessionStatusStrip lifecycle="running" transport="normal" liveness="suspended" suspendKind="task" />
    )
    const el = strip()
    expect(el.getAttribute('data-session-liveness')).toBe('suspended')
    expect(el.getAttribute('data-session-suspend-kind')).toBe('task')
    const banner = document.querySelector('[data-session-status-banner]') as HTMLElement | null
    expect(banner, '等待中横幅在场').not.toBeNull()
    expect(banner!.textContent).toContain('等待中')
    expect(banner!.textContent).toContain('同步等待子任务')
    // 合法等待不得被渲染为失败/终态（INV-3 / suspended≠stalled≠terminal）。
    expect(el.getAttribute('data-lifecycle')).toBe('running')
    expect(el.textContent ?? '').not.toContain('失败')
  })

  it('stalled ⇒ 显式「无进展，即将收口为中断」，不伪造终态', () => {
    render(<SessionStatusStrip lifecycle="running" transport="normal" liveness="stalled" />)
    const el = strip()
    expect(el.getAttribute('data-session-liveness')).toBe('stalled')
    const banner = document.querySelector('[data-session-status-banner]') as HTMLElement | null
    expect(banner?.textContent).toContain('无进展')
    expect(el.getAttribute('data-lifecycle')).toBe('running')
  })

  it('interrupted + resumable=false ⇒「中断（不可续）」且无续跑入口', () => {
    render(<SessionStatusStrip lifecycle="interrupted" resumable={false} transport="normal" />)
    const chip = document.querySelector('[data-session-lifecycle]') as HTMLElement | null
    expect(chip?.textContent).toContain('中断（不可续）')
    expect(document.querySelector('[data-session-resume]')).toBeNull()
  })

  it('interrupted + resumable=true ⇒「中断（可续）」且无「重来」入口（红线）', () => {
    render(<SessionStatusStrip lifecycle="interrupted" resumable={true} transport="normal" />)
    const chip = document.querySelector('[data-session-lifecycle]') as HTMLElement | null
    expect(chip?.textContent).toContain('中断（可续）')
    expect(document.body.textContent ?? '').not.toContain('重来')
    expect(document.body.textContent ?? '').not.toContain('重新开始')
  })

  it('active ⇒ 无进度横幅（进度子轴 active 不新增进度文案）', () => {
    render(<SessionStatusStrip lifecycle="running" transport="normal" liveness="active" />)
    const el = strip()
    expect(el.getAttribute('data-session-liveness')).toBe('active')
    expect(document.querySelector('[data-session-status-banner]')).toBeNull()
  })
})
