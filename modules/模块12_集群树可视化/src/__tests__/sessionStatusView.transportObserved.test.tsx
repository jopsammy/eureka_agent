/**
 * 模块17 #8 · 传输未观测态（transportObserved）呈现 —— 2026-12-16 T2 红先证→绿。
 *
 * 判据：
 * - `transportObserved=false`（首屏/读失败）时：纯投影无传输横幅、不因传输置 degraded；
 *   组件中性显示「检测中…」，不显示「连接异常」，也不伪造「连接正常」/不输出 abnormal；
 * - 冻结契约不变：`mapCommStateToTransport('unknown')==='abnormal'`、`transportLabel('abnormal')==='连接异常'`；
 * - 缺省/true（已观测）旧呈现完全保持。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  computeSessionStatusView,
  mapCommStateToTransport,
  transportLabel
} from '../domain/sessionStatusView'
import { SessionStatusStrip } from '../view/SessionStatusStrip'

describe('未观测态纯投影（computeSessionStatusView + transportObserved）', () => {
  it('transportObserved=false ⇒ 不显示连接异常横幅、不因传输置 degraded、保留四值枚举字段', () => {
    const v = computeSessionStatusView({
      lifecycle: 'running',
      transport: 'abnormal',
      transportObserved: false
    })
    expect(v.transportObserved).toBe(false)
    expect(v.banner).toBeNull()
    expect(v.degraded).toBe(false)
    // 四值枚举/领域字段保持不变（未观测不由领域层伪造 normal）。
    expect(v.transportKind).toBe('abnormal')
  })

  it('缺省 observed（旧调用）⇒ 保持原行为（abnormal 横幅/降级）', () => {
    const v = computeSessionStatusView({ lifecycle: 'running', transport: 'abnormal' })
    expect(v.transportObserved).toBe(true)
    expect(v.banner).toBe('连接异常，正在恢复…')
    expect(v.degraded).toBe(true)
  })

  it('冻结映射不变：unknown⇒abnormal、transportLabel(abnormal)=连接异常', () => {
    expect(mapCommStateToTransport('unknown')).toBe('abnormal')
    expect(transportLabel('abnormal')).toBe('连接异常')
    expect(transportLabel('normal')).toBe('连接正常')
  })
})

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

describe('SessionStatusStrip · 未观测态呈现', () => {
  it('首屏未观测：不显示「连接异常」，中性显示检测中，不伪造「连接正常」', () => {
    render(<SessionStatusStrip lifecycle="running" transport="abnormal" transportObserved={false} />)
    const strip = document.querySelector('[data-session-status]') as HTMLElement | null
    expect(strip).not.toBeNull()
    expect(strip!.getAttribute('data-transport-observed')).toBe('false')
    expect(strip!.getAttribute('data-transport')).toBe('pending')
    const text = strip!.textContent ?? ''
    expect(text).not.toContain('连接异常')
    expect(text).not.toContain('连接正常')
    expect(text).toContain('检测中')
    expect(document.querySelector('[data-session-status-banner]')).toBeNull()
    // 生命周期徽标不受影响。
    expect(strip!.getAttribute('data-lifecycle')).toBe('running')
  })

  it('已观测 abnormal 仍显示「连接异常」及横幅（不吞真实异常）', () => {
    render(<SessionStatusStrip lifecycle="running" transport="abnormal" transportObserved />)
    const strip = document.querySelector('[data-session-status]') as HTMLElement | null
    expect(strip!.getAttribute('data-transport')).toBe('abnormal')
    expect(strip!.textContent ?? '').toContain('连接异常')
    const banner = document.querySelector('[data-session-status-banner]') as HTMLElement | null
    expect(banner?.textContent).toContain('连接异常，正在恢复…')
  })

  it('已观测 normal 显示「连接正常」无横幅', () => {
    render(<SessionStatusStrip lifecycle="running" transport="normal" />)
    const strip = document.querySelector('[data-session-status]') as HTMLElement | null
    expect(strip!.getAttribute('data-transport')).toBe('normal')
    expect(strip!.textContent ?? '').toContain('连接正常')
    expect(document.querySelector('[data-session-status-banner]')).toBeNull()
  })
})
