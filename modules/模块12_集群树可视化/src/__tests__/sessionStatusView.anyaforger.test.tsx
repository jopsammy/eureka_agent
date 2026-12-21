/**
 * 模块17 #8 · UI 双态显式徽标（生命周期 × 传输标签）—— 先红后绿。
 *
 * 契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
 *   §七 UI 双态、§二 2.3 双轴联合显示、§二 B1 transport-never-terminal。
 *
 * 红先证（RED，实现前跑）：
 *   - 传输断开被渲染为 failed / 终态 ⇒ 本组断言失败；
 *   - 断开文案不得出现「失败 / 死 / 重来」；生命周期徽标保持非终态。
 * 绿（GREEN，实现后跑）：断开 ⇒ 「连接断开，重连中…」+ 生命周期非终态 + 恢复无感续。
 *
 * popper-sword-coding 纪律：纯函数 + 组件两跑；窗口化断言；不得把 rc/空值当通过。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  aggregateTransportHealth,
  computeSessionStatusView,
  mapCommStateToTransport,
  type TransportHealth
} from '../domain/sessionStatusView'
import { SessionStatusStrip } from '../view/SessionStatusStrip'

// ---------- 领域纯函数：comm 四态 → TransportHealth 四值 ----------
describe('INV-A1：comm 四态确定性映射（unknown≠dead）', () => {
  it('healthy→normal / slow→reconnecting / unknown→abnormal / dead→disconnected_confirmed', () => {
    expect(mapCommStateToTransport('healthy')).toBe('normal')
    expect(mapCommStateToTransport('slow')).toBe('reconnecting')
    expect(mapCommStateToTransport('unknown')).toBe('abnormal')
    expect(mapCommStateToTransport('dead')).toBe('disconnected_confirmed')
  })

  it('越域/缺席输入保守归 abnormal，绝不归 disconnected_confirmed', () => {
    for (const bad of ['', 'garbage', null, undefined, 42, {}]) {
      expect(mapCommStateToTransport(bad as unknown)).toBe('abnormal')
    }
  })
})

describe('INV-A1：会话主通道聚合（缺席 ≠ 确认断开）', () => {
  it('bridge_to_kernel dead + cherry healthy ⇒ disconnected_confirmed', () => {
    const t = aggregateTransportHealth({
      cherry_to_bridge: { state: 'healthy' },
      bridge_to_kernel: { state: 'dead' }
    })
    expect(t).toBe('disconnected_confirmed')
  })

  it('慢优先展示为 reconnecting（不因单通道慢就判死）', () => {
    const t = aggregateTransportHealth({
      cherry_to_bridge: { state: 'healthy' },
      bridge_to_kernel: { state: 'slow' }
    })
    expect(t).toBe('reconnecting')
  })

  it('无任何通道样本 ⇒ abnormal（不可观测，不判死）', () => {
    expect(aggregateTransportHealth({})).toBe('abnormal')
    expect(aggregateTransportHealth(undefined)).toBe('abnormal')
  })

  it('缺席通道被跳过，不把未接线通道误判为 abnormal', () => {
    const t = aggregateTransportHealth({ cherry_to_bridge: { state: 'healthy' } })
    expect(t).toBe('normal')
  })
})

// ---------- 双轴联合显示（§二 2.3） ----------
describe('INV-3：transport-never-terminal（传输永不写生命周期终态）', () => {
  it('running + disconnected_confirmed ⇒ 生命周期仍为 running（非终态），并显示「断开，重连中…」', () => {
    const v = computeSessionStatusView({ lifecycle: 'running', transport: 'disconnected_confirmed' })
    expect(v.lifecycleKind).toBe('running')
    expect(v.lifecycleTerminal).toBe(false)
    expect(v.lifecycleLabel).not.toContain('失败')
    expect(v.banner).toBe('连接断开，重连中…')
  })

  it.each<TransportHealth>(['normal', 'reconnecting', 'abnormal', 'disconnected_confirmed'])(
    '非终态生命周期 × transport=%s ⇒ 绝不产出 completed/failed/interrupted 徽标',
    (transport) => {
      for (const lifecycle of ['starting', 'running', 'abnormal'] as const) {
        const v = computeSessionStatusView({ lifecycle, transport })
        expect(v.lifecycleTerminal).toBe(false)
        expect(v.lifecycleKind).not.toBe('completed')
        expect(v.lifecycleKind).not.toBe('failed')
        expect(v.lifecycleKind).not.toBe('interrupted')
      }
    }
  )

  it('reconnecting ⇒ 「连接波动，正在重连…」；abnormal ⇒ 「连接异常，正在恢复…」', () => {
    expect(computeSessionStatusView({ lifecycle: 'running', transport: 'reconnecting' }).banner).toBe(
      '连接波动，正在重连…'
    )
    expect(computeSessionStatusView({ lifecycle: 'running', transport: 'abnormal' }).banner).toBe(
      '连接异常，正在恢复…'
    )
  })

  it('生命周期 abnormal + transport normal ⇒ 「不可观测，恢复中…」非终态', () => {
    const v = computeSessionStatusView({ lifecycle: 'abnormal', transport: 'normal' })
    expect(v.banner).toBe('不可观测，恢复中…')
    expect(v.lifecycleTerminal).toBe(false)
  })

  it('终态仅来自 run 事件：completed + disconnected_confirmed ⇒ 完成徽标且无传输横幅', () => {
    const v = computeSessionStatusView({ lifecycle: 'completed', transport: 'disconnected_confirmed' })
    expect(v.lifecycleKind).toBe('completed')
    expect(v.lifecycleTerminal).toBe(true)
    expect(v.lifecycleLabel).toBe('完成')
    expect(v.banner).toBeNull()
  })

  it('中断可续：interrupted + resumable=true ⇒ 「中断（可续）」可续入口', () => {
    const v = computeSessionStatusView({ lifecycle: 'interrupted', resumable: true, transport: 'normal' })
    expect(v.lifecycleLabel).toBe('中断（可续）')
    expect(v.canResume).toBe(true)
    expect(v.lifecycleTerminal).toBe(true)
  })

  it('中断不可续/未知：resumable=false|null 不伪造可续', () => {
    expect(
      computeSessionStatusView({ lifecycle: 'interrupted', resumable: false, transport: 'normal' }).canResume
    ).toBe(false)
    const unknown = computeSessionStatusView({ lifecycle: 'interrupted', resumable: null, transport: 'normal' })
    expect(unknown.canResume).toBe(false)
    expect(unknown.lifecycleLabel).toBe('中断')
  })
})

// ---------- 组件层：断开不得渲染 failed/终态/「重来」 ----------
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

describe('组件：SessionStatusStrip', () => {
  it('RED→GREEN 核心：running + 确认断开 ⇒ 显示「连接断开，重连中…」且无 failed/失败/死/重来', () => {
    render(<SessionStatusStrip lifecycle="running" transport="disconnected_confirmed" />)
    const strip = document.querySelector('[data-session-status]') as HTMLElement | null
    expect(strip, '双态徽标容器在场').not.toBeNull()
    expect(strip!.getAttribute('data-lifecycle')).toBe('running')
    expect(strip!.getAttribute('data-transport')).toBe('disconnected_confirmed')

    const banner = document.querySelector('[data-session-status-banner]') as HTMLElement | null
    expect(banner?.textContent).toContain('连接断开，重连中…')

    const text = strip!.textContent ?? ''
    expect(text).not.toContain('失败')
    expect(text).not.toContain('已死')
    expect(text).not.toContain('重来')
    expect(text).not.toContain('重新开始')
  })

  it('恢复后无感续：reconnecting ⇒ 横幅「连接波动，正在重连…」且不出现「重来」按钮', () => {
    render(<SessionStatusStrip lifecycle="running" transport="reconnecting" />)
    const banner = document.querySelector('[data-session-status-banner]') as HTMLElement | null
    expect(banner?.textContent).toContain('连接波动，正在重连…')
    expect(document.querySelector('[data-session-resume]')).toBeNull()
    expect(document.body.textContent ?? '').not.toContain('重来')
  })

  it('中断可续徽标显式可见 + 续跑入口（提供 onResume 时）', () => {
    const onResume = vi.fn()
    render(<SessionStatusStrip lifecycle="interrupted" resumable transport="normal" onResume={onResume} />)
    const chip = document.querySelector('[data-session-lifecycle]') as HTMLElement | null
    expect(chip?.textContent).toContain('中断（可续）')
    const btn = document.querySelector('[data-session-resume]') as HTMLButtonElement | null
    expect(btn, '可续入口在场').not.toBeNull()
    act(() => btn!.click())
    expect(onResume).toHaveBeenCalledTimes(1)
  })

  it('无可续后端时不伪造按钮，仅显徽标', () => {
    render(<SessionStatusStrip lifecycle="interrupted" resumable transport="normal" />)
    expect(document.querySelector('[data-session-resume]')).toBeNull()
    expect(document.querySelector('[data-session-lifecycle]')?.textContent).toContain('中断（可续）')
  })
})

// ---------- 器械自检（红先证两跑制：判据不得恒真） ----------
describe('器械自检：判据非恒真', () => {
  it('反事实：若把「传输断开」渲染成 failed，则「生命周期非终态」断言必须失败', () => {
    const buggy = { lifecycleKind: 'failed' as 'failed' }
    expect(() => expect(buggy.lifecycleKind).toBe('running')).toThrow()
  })

  it('正向：真实实现对 running+disconnected_confirmed 不产出 failed', () => {
    const v = computeSessionStatusView({ lifecycle: 'running', transport: 'disconnected_confirmed' })
    expect(v.lifecycleKind).not.toBe('failed')
    expect(v.lifecycleKind).toBe('running')
  })
})
