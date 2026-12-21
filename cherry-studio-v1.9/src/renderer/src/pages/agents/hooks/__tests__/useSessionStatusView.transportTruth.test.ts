/**
 * 模块17 #8 · useSessionStatusView 传输真值 / 未观测态（2026-12-16 T2 红先证→绿）。
 *
 * 判据：
 * - comm `/healthz.comm` 成功读到 `bridge_to_kernel: healthy` 时，即使 kernel `axes.transport`
 *   是合成 `no_transport_sample` / `channel_id=unknown` / 缺 `transport_health`，也应为 `normal`；
 * - comm 真实 `unknown`/`abnormal` 仍按冻结映射为 `abnormal`（不得吞真异常）；
 * - 初始未取得任何传输观测 / 读失败：`transportObserved=false`（UI 不得显示「连接异常」）；
 * - 真实 axes `transport_health` 非 `no_transport_sample` 时仍可覆盖 comm 聚合值。
 */
import { act, cleanup, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useSessionStatusView } from '../useSessionStatusView'

type Ok = { ok: true; data: Record<string, unknown> }
type Fail = { ok: false; error: string; code?: string }
type StreamApi = {
  getTransportHealth?: () => Promise<Ok | Fail>
  getKernelSessionState?: (sessionId: string) => Promise<Ok | Fail>
  getKernelRunningState?: (sessionId: string) => Promise<{
    running: boolean
    kernelSessionId?: string
    source: 'mirror' | 'http' | 'no-mapping' | 'unknown'
  }>
}

const originalApi = (window as unknown as { api?: unknown }).api

const installApi = (stream: StreamApi): void => {
  ;(window as unknown as { api?: unknown }).api = { agentSessionStream: stream }
}

const commHealthy = (): Ok => ({
  ok: true,
  data: { comm: { channels: { bridge_to_kernel: { channel_id: 'bridge_to_kernel', state: 'healthy' } } } }
})

const kernelState = (axes: Record<string, unknown>): Ok => ({
  ok: true,
  data: { run_id: 'rs1', axes }
})

const syntheticAxes = (overrides: Record<string, unknown> = {}): Record<string, unknown> => ({
  lifecycle: 'running',
  liveness: 'active',
  transport: 'abnormal',
  transport_health: {
    channel_id: 'unknown',
    state: 'abnormal',
    reason: 'no_transport_sample',
    channels: {}
  },
  ...overrides
})

const flush = async (): Promise<void> => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
    await Promise.resolve()
  })
}

const renderHookWith = (
  stream: StreamApi,
  intervalMs = 100000
): ReturnType<typeof renderHook<ReturnType<typeof useSessionStatusView>, unknown>> => {
  installApi(stream)
  return renderHook(() => useSessionStatusView('session-main', { intervalMs }))
}

beforeEach(() => {
  installApi({})
})

afterEach(() => {
  cleanup()
  ;(window as unknown as { api?: unknown }).api = originalApi
})

describe('useSessionStatusView · 合成 axes 不得覆盖 comm 真值', () => {
  it('comm bridge_to_kernel=healthy + kernel axes no_transport_sample ⇒ normal（旧逻辑被覆盖为 abnormal）', async () => {
    const kernelSessionState = vi.fn(async () => kernelState(syntheticAxes()))
    const { result } = renderHookWith({
      getTransportHealth: vi.fn(async () => commHealthy()),
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })

    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()

    expect(result.current.transport).toBe('normal')
    expect(result.current.transportObserved).toBe(true)
    // 反事实：旧逻辑 = abnormal（不得回到该值）。
    expect(result.current.transport).not.toBe('abnormal')
  })

  it.each([
    ['channel_id=unknown + 空 channels（任意 reason）', syntheticAxes({
      transport_health: { channel_id: 'unknown', state: 'abnormal', reason: 'no_sample', channels: {} }
    })],
    ['缺 transport_health 的只读 axes', { lifecycle: 'running', liveness: 'active', transport: 'abnormal' }]
  ])('comm healthy + %s ⇒ 不覆盖（保持 normal）', async (_label, axes) => {
    const kernelSessionState = vi.fn(async () => kernelState(axes as Record<string, unknown>))
    const { result } = renderHookWith({
      getTransportHealth: vi.fn(async () => commHealthy()),
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })

    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()

    expect(result.current.transport).toBe('normal')
    expect(result.current.transportObserved).toBe(true)
  })

  it('comm 真实 unknown ⇒ 仍按冻结映射为 abnormal（不吞真异常）+ observed=true', async () => {
    const kernelSessionState = vi.fn(async () => kernelState(syntheticAxes()))
    const { result } = renderHookWith({
      getTransportHealth: vi.fn(async (): Promise<Ok> => ({
        ok: true,
        data: {
          comm: {
            channels: { bridge_to_kernel: { channel_id: 'bridge_to_kernel', state: 'unknown' } }
          }
        }
      })),
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })

    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()

    expect(result.current.transport).toBe('abnormal')
    expect(result.current.transportObserved).toBe(true)
  })

  it('comm 真实 dead ⇒ disconnected_confirmed（冻结映射不变）', async () => {
    const { result } = renderHookWith({
      getTransportHealth: vi.fn(async (): Promise<Ok> => ({
        ok: true,
        data: {
          comm: {
            channels: { bridge_to_kernel: { channel_id: 'bridge_to_kernel', state: 'dead' } }
          }
        }
      }))
    })

    await waitFor(() => expect(result.current.transportObserved).toBe(true))
    expect(result.current.transport).toBe('disconnected_confirmed')
  })
})

describe('useSessionStatusView · 真实 axes transport 观测仍可覆盖', () => {
  it('comm dead + kernel axes 真实 transport_health(normal) ⇒ normal + observed=true', async () => {
    const kernelSessionState = vi.fn(async () =>
      kernelState({
        lifecycle: 'running',
        liveness: 'active',
        transport: 'normal',
        transport_health: {
          channel_id: 'bridge_to_kernel',
          state: 'normal',
          reason: 'rtt_sample_ok',
          channels: { bridge_to_kernel: 'normal' }
        }
      })
    )
    const { result } = renderHookWith({
      getTransportHealth: vi.fn(async (): Promise<Ok> => ({
        ok: true,
        data: {
          comm: {
            channels: { bridge_to_kernel: { channel_id: 'bridge_to_kernel', state: 'dead' } }
          }
        }
      })),
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })

    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()

    expect(result.current.transport).toBe('normal')
    expect(result.current.transportObserved).toBe(true)
  })

  it('comm healthy + kernel axes 真实 transport_health(reconnecting) ⇒ reconnecting（真实异常不被吞）', async () => {
    const kernelSessionState = vi.fn(async () =>
      kernelState({
        lifecycle: 'running',
        liveness: 'active',
        transport: 'reconnecting',
        transport_health: {
          channel_id: 'bridge_to_kernel',
          state: 'reconnecting',
          reason: 'slow_rtt',
          channels: { bridge_to_kernel: 'slow' }
        }
      })
    )
    const { result } = renderHookWith({
      getTransportHealth: vi.fn(async () => commHealthy()),
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })

    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()

    expect(result.current.transport).toBe('reconnecting')
    expect(result.current.transportObserved).toBe(true)
  })
})

describe('useSessionStatusView · 合成 unwired/无样本占位通道归未观测', () => {
  it.each([
    [
      '桥 _fill 原始形态（unwired + sampled_at_ms=null）',
      { state: 'unknown', reason: 'kernel_channel:up;unwired', sampled_at_ms: null }
    ],
    [
      'transportHealthz 归一后（仅 state/reason，unwired）',
      { state: 'unknown', reason: 'kernel_channel:up;unwired' }
    ],
    ['已注册但首样本前 no_sample_yet（归一后）', { state: 'unknown', reason: 'no_sample_yet' }],
    ['no_sample_yet + sampled_at_ms=null', { state: 'unknown', reason: 'no_sample_yet', sampled_at_ms: null }],
    [
      'no_transport_sample 合成占位',
      { state: 'unknown', reason: 'no_transport_sample', sampled_at_ms: null }
    ]
  ])('%s ⇒ transportObserved=false（不显示连接异常）', async (_label, channel) => {
    const read = vi.fn(async (): Promise<Ok> => ({
      ok: true,
      data: { comm: { channels: { bridge_to_kernel: channel } } }
    }))
    const { result } = renderHookWith({ getTransportHealth: read })

    await waitFor(() => expect(read).toHaveBeenCalled())
    await flush()

    expect(result.current.transportObserved).toBe(false)
  })

  it('真实 unknown（有样本、无 unwired 标记）仍为已观测 abnormal', async () => {
    const read = vi.fn(async (): Promise<Ok> => ({
      ok: true,
      data: {
        comm: {
          channels: {
            bridge_to_kernel: {
              channel_id: 'bridge_to_kernel',
              state: 'unknown',
              reason: 'no_success_in_window',
              sampled_at_ms: 1700000000000
            }
          }
        }
      }
    }))
    const { result } = renderHookWith({ getTransportHealth: read })

    await waitFor(() => expect(read).toHaveBeenCalled())
    await flush()

    expect(result.current.transportObserved).toBe(true)
    expect(result.current.transport).toBe('abnormal')
  })

  it('mixed：cherry_to_bridge 真实 healthy + bridge_to_kernel unwired 占位 ⇒ 仅聚合真实通道（normal）', async () => {
    const read = vi.fn(async (): Promise<Ok> => ({
      ok: true,
      data: {
        comm: {
          channels: {
            cherry_to_bridge: { state: 'healthy', reason: 'ok' },
            bridge_to_kernel: { state: 'unknown', reason: 'kernel_channel:up;unwired', sampled_at_ms: null }
          }
        }
      }
    }))
    const { result } = renderHookWith({ getTransportHealth: read })

    await waitFor(() => expect(read).toHaveBeenCalled())
    await flush()

    expect(result.current.transportObserved).toBe(true)
    expect(result.current.transport).toBe('normal')
  })
})

describe('useSessionStatusView · sessionId 变化重置', () => {
  it('sessionId 切换（hook 不重挂载）⇒ 立即重置未观测，不继承上一会话 observed/normal', async () => {
    const kernelSessionState = vi.fn(async () => kernelState(syntheticAxes()))
    installApi({
      getTransportHealth: vi.fn(async () => commHealthy()),
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })
    const { result, rerender } = renderHook(
      ({ id }: { id: string }) => useSessionStatusView(id, { intervalMs: 100000 }),
      { initialProps: { id: 'session-a' } }
    )

    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()
    expect(result.current.transportObserved).toBe(true)
    expect(result.current.transport).toBe('normal')

    installApi({
      getTransportHealth: () => new Promise<Ok | Fail>(() => {}),
      getKernelSessionState: () => new Promise<Ok | Fail>(() => {}),
      getKernelRunningState: () => new Promise(() => {})
    })
    rerender({ id: 'session-b' })
    await flush()

    expect(result.current.transportObserved).toBe(false)
    expect(result.current.lifecycle).toBe('starting')
  })
})

describe('useSessionStatusView · 初始未观测 / 读失败不制造首屏异常', () => {
  it('初始未取得任何观测 ⇒ transportObserved=false（旧逻辑无观测态）', () => {
    const { result } = renderHookWith({
      getTransportHealth: () => new Promise<Ok | Fail>(() => {}),
      getKernelSessionState: () => new Promise<Ok | Fail>(() => {}),
      getKernelRunningState: () => new Promise(() => {})
    })

    expect(result.current.transportObserved).toBe(false)
  })

  it('transport 与 kernel 读取均失败 ⇒ 保持未观测（observed=false，不因失败翻成已观测异常）', async () => {
    const transportRead = vi.fn(async (): Promise<Fail> => ({ ok: false, error: 'timeout', code: 'timeout' }))
    const kernelSessionState = vi.fn(async (): Promise<Fail> => ({ ok: false, error: 'unreachable' }))
    const { result } = renderHookWith({
      getTransportHealth: transportRead,
      getKernelSessionState: kernelSessionState,
      getKernelRunningState: vi.fn(async () => ({
        running: true,
        kernelSessionId: 'kernel-1',
        source: 'http' as const
      }))
    })

    await waitFor(() => expect(transportRead).toHaveBeenCalled())
    await waitFor(() => expect(kernelSessionState).toHaveBeenCalled())
    await flush()

    expect(result.current.transportObserved).toBe(false)
  })
})
