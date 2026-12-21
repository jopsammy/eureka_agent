/**
 * f37 H-13b · Homura-s-gun 薄挂点（通道 A · renderer-browser 真实 Chromium）。
 *
 * 被测面：
 * - `HsgEntry` 薄包装读 `settings.madokaEnabled`；true → `[data-hsg-trigger]` 出现，false → 不出现；
 * - 点击 trigger → 应用内 `[data-hsg-overlay]`（不调用 `window.open`）；
 * - Esc / `[data-hsg-close]` 关闭 → overlay 消失且焦点归还 trigger；
 * - 全局入口：组件不依赖 activeAgent / activeSession（本文件不提供任何 agent/session 上下文）。
 *
 * 红先证（反事实断言）：每条关键判据旁附一条故意错误的期望，证明断言有区分力、非恒真。
 * 器械自检：见“自检”用例——证明观测动作（点击 / overlay 出现 / 焦点移动）确实发生。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import HsgEntry from '../HsgEntry'

const storeState = vi.hoisted(() => ({
  madokaEnabled: true,
  repoRoot: '' as string
}))

// 只替换 store 读取面；不让真实 cherry store（databases / IPC）进入浏览器测试图。
vi.mock('@renderer/store', () => ({
  useAppSelector: (selector: (state: unknown) => unknown) =>
    selector({ settings: { madokaEnabled: storeState.madokaEnabled } })
}))

// 活动会话只读面（repoRoot = accessible_paths[0]）。
vi.mock('@renderer/hooks/agents/useActiveSession', () => ({
  useActiveSession: () => ({
    session: storeState.repoRoot ? { accessible_paths: [storeState.repoRoot] } : null
  })
}))

const TRIGGER = '[data-hsg-trigger]'
const OVERLAY = '[data-hsg-overlay]'
const CLOSE = '[data-hsg-close]'

beforeEach(() => {
  storeState.madokaEnabled = true
  storeState.repoRoot = ''
  delete (window as unknown as { api?: unknown }).api
})

afterEach(() => {
  cleanup()
  delete (window as unknown as { api?: unknown }).api
})

describe('HsgEntry 薄挂点（madoka 门控）', () => {
  it('madokaEnabled=true → 全局出现 [data-hsg-trigger]（无 agent/session 依赖）', () => {
    const { container } = render(<HsgEntry />)
    expect(container.querySelector(TRIGGER)).not.toBeNull()

    // 红先证：反向期望必须抛错（判据非恒真）
    expect(() => expect(container.querySelector(TRIGGER)).toBeNull()).toThrow()
  })

  it('madokaEnabled=false → 不出现 [data-hsg-trigger]', () => {
    storeState.madokaEnabled = false
    const { container } = render(<HsgEntry />)
    expect(container.querySelector(TRIGGER)).toBeNull()

    expect(() => expect(container.querySelector(TRIGGER)).not.toBeNull()).toThrow()
  })

  it('点击 trigger → 应用内打开 [data-hsg-overlay]，不调用 window.open', async () => {
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null)
    try {
      const { container } = render(<HsgEntry />)
      fireEvent.click(container.querySelector(TRIGGER) as HTMLElement)

      await waitFor(() => expect(document.querySelector(OVERLAY)).not.toBeNull())
      expect(openSpy).not.toHaveBeenCalled()

      // 红先证：overlay 已存在时“不存在”断言必须抛错
      expect(() => expect(document.querySelector(OVERLAY)).toBeNull()).toThrow()
    } finally {
      openSpy.mockRestore()
    }
  })

  it('Esc 关闭 overlay 且焦点归还 trigger', async () => {
    const { container } = render(<HsgEntry />)
    const trigger = container.querySelector(TRIGGER) as HTMLButtonElement
    trigger.focus()
    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector(OVERLAY)).not.toBeNull())

    fireEvent.keyDown(window, { key: 'Escape' })

    await waitFor(() => expect(document.querySelector(OVERLAY)).toBeNull())
    expect(document.activeElement).toBe(trigger)
  })

  it('[data-hsg-close] 关闭 overlay 且焦点归还 trigger', async () => {
    const { container } = render(<HsgEntry />)
    const trigger = container.querySelector(TRIGGER) as HTMLButtonElement
    trigger.focus()
    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector(OVERLAY)).not.toBeNull())

    const close = document.querySelector(CLOSE) as HTMLElement | null
    expect(close).not.toBeNull()
    fireEvent.click(close as HTMLElement)

    await waitFor(() => expect(document.querySelector(OVERLAY)).toBeNull())
    expect(document.activeElement).toBe(trigger)
  })

  it('把活动会话仓库与 eurekaHsg baseUrl 传入星轨（iframe 携带 repo 参数）', async () => {
    storeState.repoRoot = 'D:/workspace/repo-a'
    ;(window as unknown as { api?: unknown }).api = {
      eurekaHsg: {
        getInfo: vi.fn(async () => ({ baseUrl: 'http://127.0.0.1:8786', port: 8786 }))
      }
    }
    const { container } = render(<HsgEntry />)
    fireEvent.click(container.querySelector(TRIGGER) as HTMLElement)
    await waitFor(() => expect(document.querySelector(OVERLAY)).not.toBeNull())
    const frame = document.querySelector(OVERLAY)?.querySelector('iframe') as HTMLIFrameElement
    const expected = `http://127.0.0.1:8786/?repo=${encodeURIComponent('D:/workspace/repo-a')}`
    await waitFor(() => expect(frame.getAttribute('src')).toBe(expected))
  })

  it('自检：观测动作确实发生（trigger 可点 → overlay 出现 → 焦点移动）', async () => {
    const { container } = render(<HsgEntry />)
    const trigger = container.querySelector(TRIGGER) as HTMLButtonElement
    expect(trigger).not.toBeNull()

    trigger.focus()
    expect(document.activeElement).toBe(trigger)

    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector(OVERLAY)).not.toBeNull())

    // overlay 初始焦点在关闭钮（库行为），证明焦点动作确实发生
    await waitFor(() => {
      const close = document.querySelector(CLOSE) as HTMLElement | null
      expect(close).not.toBeNull()
      expect(document.activeElement).toBe(close)
    })

    fireEvent.keyDown(window, { key: 'Escape' })
    await waitFor(() => expect(document.activeElement).toBe(trigger))
  })
})
