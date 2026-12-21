/**
 * F21 R14 Lane C / 案4：useStickToBottom 吸底自动跟随控制器——通道 A 单测（红先证两跑）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14C_自动跟随下拉.md
 * 调查依据：test_reports/f21/r14/l5/（现状红证 / 侦测面实证 / 策略与挂点）。
 *
 * 红先证两跑制（AGENTS §4.13）：每条判据 = 反事实断言（故意断言错的期望，期望
 * AssertionError 抛出，证明判据有区分力、非恒真）+ 正向断言（期望通过）两跑。
 * 窗口常量标定（可复算）：
 * - 增长→锚底等待：RO 回调 + rAF 合并，80ms ≈ 单帧 16.7ms × 4 + 余量；
 * - 恢复安定窗等待：SETTLE_DELAYS_MS max=200ms + 60ms 余量 = 260ms；
 * - 释放抑制窗：CONTENT_SETTLE_SUPPRESS_MS=160ms → 测试等待 400ms（+240ms 余量）。
 *
 * 环境：renderer-browser（真实 Chromium 布局/RO/wheel/pointer 事件链）；jsdom 无布局
 * 与 RO 语义，不覆盖本判据（AGENTS §4.8）。
 */
/// <reference types="@vitest/browser/context" />
import { act, render, waitFor } from '@testing-library/react'
import { useRef } from 'react'
import { describe, expect, it } from 'vitest'

import { type StickToBottomController, useStickToBottom } from '../useStickToBottom'

const VIEW_H = 200
const BASE_H = 300
const MAX_AT_700 = 500 // 700 - 200
const MAX_AT_900 = 700 // 900 - 200
const MAX_AT_940 = 740 // 940 - 200

// jsdom project（无布局语义：scrollHeight 恒 0、RO 为 no-op 桩）不收本判据——
// 本文件唯一权威执行面 = renderer-browser（既有 browser 文件同族红噪的收敛护栏）。
const isJsdom = typeof navigator !== 'undefined' && /jsdom/i.test(navigator.userAgent)

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

const setContentH = (h: number) => {
  const content = document.getElementById('stick-content')
  if (content) content.style.height = `${h}px`
}

type HarnessExports = { stick: StickToBottomController; el: () => HTMLElement }

let current: HarnessExports | null = null

const Harness = ({ initialH = BASE_H }: { initialH?: number }) => {
  const containerRef = useRef<HTMLDivElement>(null)
  const contentRef = useRef<HTMLDivElement>(null)
  const stick = useStickToBottom(containerRef, contentRef)
  current = { stick, el: () => containerRef.current as HTMLElement }
  return (
    <div id="stick-scroller" ref={containerRef} style={{ height: VIEW_H, overflowY: 'auto', width: 320 }}>
      <div id="stick-content" ref={contentRef} style={{ height: initialH }} />
    </div>
  )
}

const mount = (initialH = BASE_H) => {
  const utils = render(<Harness initialH={initialH} />)
  const el = document.getElementById('stick-scroller') as HTMLElement
  return { ...utils, el, api: () => current!.stick }
}

const grow = async (h: number) => {
  await act(async () => {
    setContentH(h)
    await sleep(80)
  })
}

const wheelUp = async (el: HTMLElement) => {
  await act(async () => {
    el.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, bubbles: true }))
    await sleep(30)
  })
}

const atBottomOf = (el: HTMLElement) => el.scrollHeight - el.clientHeight

describe.skipIf(isJsdom)('useStickToBottom（R14C 案4 吸底跟随 / 红先证两跑）', () => {
  it('G1 吸底跟随：内容增高 ⇒ rAF 合并锚底（RED 反事实「未跟随」+ GREEN）', { timeout: 20000 }, async () => {
    const { el, api } = mount()
    // 挂载恢复：初始内容 300 > 视口 200 ⇒ 直接到底（max=100）
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(98))
    await grow(700)
    // 同步到挂载安定窗终点（MOUNT_SETTLE_SUPPRESS_MS=200 之后的补锚已完成，防测试时序竞态）
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_700 - 3))
    // RED：反事实断言「视口未移动（仍在初始位）」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(Math.abs(el.scrollTop - 100)).toBeLessThan(5)).toThrow()
    // GREEN：已锚到新底（500）
    expect(el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_700 - 3)
    expect(api().isFollowing()).toBe(true)
    expect(api().isAtBottom()).toBe(true)
  })

  it('G2 wheel 上滚立即释放：释放后内容增高不再锚底（RED 反事实「仍跟随」+ GREEN 冻结）', { timeout: 20000 }, async () => {
    const { el, api } = mount()
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(98))
    await grow(700)
    // 同步到挂载安定窗终点（同 G1；保证 wheel 释放前已处于跟随锚底态）
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_700 - 3))
    const anchoredAt = el.scrollTop
    await wheelUp(el)
    expect(api().isFollowing()).toBe(false)
    await grow(900)
    await sleep(120)
    // RED：反事实断言「wheel-up 后仍跟随（仍贴底）」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_900 - 3)).toThrow()
    // GREEN：视口冻结在上滚位置（不因内容增长移动）
    expect(Math.abs(el.scrollTop - anchoredAt)).toBeLessThan(3)
  })

  it('G3 程序性滚动不误释放：markProgrammatic 窗内 scrollTop 下降保持跟随（RED 反事实「被误释放」+ GREEN）', { timeout: 20000 }, async () => {
    const { el, api } = mount()
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(98))
    await grow(700)
    // 模拟程序性滚动（位置恢复 / 补位路径）：先标窗，窗内改 scrollTop（与用户滚动同链，L5 D4）
    await act(async () => {
      api().markProgrammatic(400)
      el.scrollTop = 120
      await sleep(80)
    })
    // RED：反事实断言「程序性滚动被误判为用户释放」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(api().isFollowing()).toBe(false)).toThrow()
    // GREEN：跟随态保持，且后续增长重新锚底（follow 语义未损）
    expect(api().isFollowing()).toBe(true)
    await grow(800)
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(atBottomOf(el) - 3))
  })

  it('G4 兜底释放：内容安静期未标记的 scrollTop 下降 ⇒ 释放（RED 反事实「未释放」+ GREEN）', { timeout: 20000 }, async () => {
    const { el, api } = mount()
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(98))
    await grow(700)
    await sleep(400) // 越过 CONTENT_SETTLE_SUPPRESS_MS=160（+240ms 余量）
    await act(async () => {
      el.scrollTop = 150
      await sleep(80)
    })
    // RED：反事实断言「未标记下降之后仍处跟随态」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(api().isFollowing()).toBe(true)).toThrow()
    // GREEN：已释放
    expect(api().isFollowing()).toBe(false)
  })

  it('G5 滚动条拖拽兜底：pointerdown 命中滚动条带释放 / 内容区不释放（RED 反事实「拖拽后仍跟随」+ GREEN）', { timeout: 20000 }, async () => {
    const { el, api } = mount()
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(98))
    const rect = el.getBoundingClientRect()
    // 负对照：内容区 pointerdown 不释放
    await act(async () => {
      el.dispatchEvent(
        new PointerEvent('pointerdown', { clientX: rect.left + 10, clientY: rect.top + 10, button: 0, bubbles: true })
      )
      await sleep(30)
    })
    expect(api().isFollowing()).toBe(true)
    // 正侧：滚动条带（x >= left + clientWidth）
    await act(async () => {
      el.dispatchEvent(
        new PointerEvent('pointerdown', {
          clientX: rect.left + el.clientWidth,
          clientY: rect.top + 40,
          button: 0,
          bubbles: true
        })
      )
      await sleep(30)
    })
    // RED：反事实断言「拖拽滚动条后仍跟随」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(api().isFollowing()).toBe(true)).toThrow()
    // GREEN：已释放
    expect(api().isFollowing()).toBe(false)
  })

  it('G6 恢复①：释放后 recoverToBottom ⇒ 直接回底并恢复跟随（RED 反事实「释放态判为跟随」+ GREEN）', { timeout: 20000 }, async () => {
    const { el, api } = mount()
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(98))
    await grow(700)
    await wheelUp(el)
    // RED：反事实断言「释放态仍跟随」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(api().isFollowing()).toBe(true)).toThrow()
    expect(api().isFollowing()).toBe(false)
    await act(async () => {
      api().recoverToBottom()
      await sleep(250) // 覆盖安定窗（SETTLE_DELAYS_MS max=160 + 90 余量）
    })
    // GREEN：回底 + 跟随恢复（后续增长继续锚底）
    expect(api().isFollowing()).toBe(true)
    expect(el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_700 - 3)
    await grow(940)
    await waitFor(() => expect(el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_940 - 3))
  })

  it('G7 恢复②：remount（切换会话语义）⇒ 挂载直接到底（RED 反事实「停留原初」+ GREEN）', { timeout: 20000 }, async () => {
    const first = mount()
    await waitFor(() => expect(first.el.scrollTop).toBeGreaterThanOrEqual(98))
    await grow(700)
    await wheelUp(first.el)
    expect(first.api().isFollowing()).toBe(false)
    first.unmount()
    // 重新挂载 = 切换会话 / 视图切换（AgentChat 以 key=sessionId 重挂载，L5 F8）
    const second = mount(900)
    await waitFor(() => expect(second.el.scrollTop).toBeGreaterThanOrEqual(MAX_AT_900 - 3), { timeout: 2000 })
    // RED：反事实断言「重挂载后停留顶部」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(second.el.scrollTop).toBeLessThan(10)).toThrow()
    // GREEN：挂载即到底 + 跟随态
    expect(second.api().isFollowing()).toBe(true)
  })
})
