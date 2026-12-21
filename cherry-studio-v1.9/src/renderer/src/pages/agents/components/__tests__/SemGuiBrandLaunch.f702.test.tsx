/**
 * S1-GUI 补测叶 · GUI-029 EurekaMarkMini + GUI-035 LaunchTuiButton（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义：
 * - EurekaMarkMini：品牌 mark 几何（4 rect + 1 circle）+ 尺寸 props（默认 14 / 自定义）。
 * - LaunchTuiButton：单击直接拉起 module16 TUI（window.api.eurekaTui.spawn）＝人类起源；
 *   进行中去重（latch）、三段式短 toast；dev 门控（dev=false 不渲染）。
 *
 * 红先证（反事实）：把「点击必须调 spawn」的期望指向未接线的空实现 → fireEvent.click 后
 * spawn 零调用，断言失败（见回报的红证据）；正向跑在真组件上必绿。
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import EurekaMarkMini from '@renderer/components/Eureka/EurekaMarkMini'
import LaunchTuiButton from '@renderer/pages/agents/components/LaunchTuiButton'
import { spawnLatch } from '@renderer/pages/agents/components/eurekaSpawnLatch'

// 2026-12-17 BK 最小适配：LaunchTuiButton 新增读取当前活动会话工程仓根 hooks；本用例只验既有
// 点击/失败/latch/门控语义，故桩为空数据（无活动会话 → 不传 workspaceRoot，既有断言不变）。
vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeAgentId: null, activeSessionIdMap: {} } }),
  modelGenerating: () => Promise.resolve()
}))
vi.mock('@renderer/hooks/agents/useSession', () => ({
  useSession: () => ({ session: null })
}))
vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: null })
}))

const spawn = vi.fn()
const toast = { info: vi.fn(), success: vi.fn(), error: vi.fn(), warning: vi.fn() }

beforeEach(() => {
  spawn.mockReset()
  toast.info.mockReset()
  toast.success.mockReset()
  toast.error.mockReset()
  spawnLatch.end()
  vi.stubGlobal('api', { eurekaTui: { spawn } })
  vi.stubGlobal('toast', toast)
})

afterEach(() => {
  spawnLatch.end()
  cleanup()
})

describe('GUI-029 EurekaMarkMini 品牌 mini mark', () => {
  it('默认渲染 96 viewBox 的 4 rect + accent 圆，尺寸 14 且 aria-hidden', () => {
    const { container } = render(<EurekaMarkMini />)
    const svg = container.querySelector('svg')
    expect(svg).not.toBeNull()
    expect(svg!.getAttribute('viewBox')).toBe('0 0 96 96')
    expect(svg!.getAttribute('width')).toBe('14')
    expect(svg!.getAttribute('height')).toBe('14')
    expect(svg!.getAttribute('aria-hidden')).toBe('true')
    expect(svg!.querySelectorAll('rect').length).toBe(4)
    expect(svg!.querySelectorAll('circle').length).toBe(1)
  })

  it('size prop 透传到宽高', () => {
    const { container } = render(<EurekaMarkMini size={20} />)
    const svg = container.querySelector('svg')!
    expect(svg.getAttribute('width')).toBe('20')
    expect(svg.getAttribute('height')).toBe('20')
  })
})

describe('GUI-035 LaunchTuiButton 一键拉起 TUI（人类起源）', () => {
  it('单击 -> window.api.eurekaTui.spawn 被调用一次，落地成功 toast 带 pid', async () => {
    spawn.mockResolvedValueOnce({ success: true, data: { pid: 4321 } })
    render(<LaunchTuiButton dev />)
    const btn = screen.getByRole('button', { name: '新建 TUI' })
    fireEvent.click(btn)
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(1))
    await waitFor(() => expect(toast.success).toHaveBeenCalledTimes(1))
    expect(toast.success.mock.calls[0][0]).toMatchObject({ title: '已新建 TUI', description: 'pid 4321' })
    // info 为「拉起中…」相位
    expect(toast.info.mock.calls[0][0]).toMatchObject({ title: '拉起中…' })
  })

  it('连续点击两次 -> spawn 各调用一次（每点击一次新建一个 TUI）', async () => {
    spawn.mockResolvedValue({ success: true, data: { pid: 5001 } })
    render(<LaunchTuiButton dev />)
    const btn = screen.getByRole('button', { name: '新建 TUI' })
    fireEvent.click(btn)
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(1))
    // 首轮 latch 释放后再点第二次（跨组件 latch 串行化点击，非阻止多开）。
    await waitFor(() => expect(spawnLatch.getState().active).toBe(false))
    fireEvent.click(btn)
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(2))
  })

  it('进行中（latch.active）再点不重复 spawn，给「正在拉起」提示', () => {
    spawnLatch.begin()
    render(<LaunchTuiButton dev />)
    fireEvent.click(screen.getByRole('button', { name: '新建 TUI' }))
    expect(spawn).not.toHaveBeenCalled()
    expect(toast.info).toHaveBeenCalledWith('正在拉起，请稍候')
  })

  it('spawn 失败如实报错（不假成功）', async () => {
    spawn.mockResolvedValueOnce({ success: false, error: 'binary missing' })
    render(<LaunchTuiButton dev />)
    fireEvent.click(screen.getByRole('button', { name: '新建 TUI' }))
    await waitFor(() => expect(toast.error).toHaveBeenCalledTimes(1))
    expect(toast.success).not.toHaveBeenCalled()
    expect(toast.error.mock.calls[0][0]).toMatchObject({ title: '拉起失败' })
  })

  it('dev=false 不渲染（打包形态门控）', () => {
    const { container } = render(<LaunchTuiButton dev={false} />)
    expect(container.querySelector('[data-eureka="tui-launch-button"]')).toBeNull()
  })
})
