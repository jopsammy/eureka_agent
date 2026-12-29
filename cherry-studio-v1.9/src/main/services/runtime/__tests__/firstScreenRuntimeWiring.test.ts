/**
 * H4：首屏降级不留空 providers —— ready/timeout、prewarm 开/关都 setProviders；
 * 仅 ready 且 prewarm=true 做背景 prewarm；timeout 不伪造 chatbox_ready/window_visible。
 */
import { describe, expect, it, vi } from 'vitest'

import {
  FIRST_SCREEN_SNAPSHOT_SCRIPT,
  installEurekaRuntimeProviders,
  startFirstScreenWatcher,
  type FirstScreenWatcherDeps
} from '../firstScreenRuntimeWiring'
import type { RuntimeFlags, RuntimeState } from '../../EurekaRuntimeManager'

function flags(over: Partial<RuntimeFlags> = {}): RuntimeFlags {
  return { lazy: true, target: 'full', prewarm: true, bridgeOnDemand: true, kernelOnDemand: true, ...over }
}

/** 构造 prewarm handle（state 受 RuntimeState 约束；steps 可注入 bridge 步状态）。 */
function mockHandle(state: RuntimeState, steps: Record<string, { status?: string } | undefined> = {}) {
  return {
    operationId: 'op-1',
    state,
    steps: steps as any,
    handles: {},
    timings: {}
  }
}

function makeManager() {
  const setProviders = vi.fn()
  const ensureEurekaRuntime = vi.fn(async (_opts?: any) => mockHandle('ready'))
  const identity = vi.fn(() => ({ appInstanceId: 'app-1', configFingerprint: 'cfg-1' }))
  const recordChatboxReady = vi.fn()
  const recordWindowVisible = vi.fn()
  return {
    setProviders,
    ensureEurekaRuntime,
    identity,
    recordChatboxReady,
    recordWindowVisible
  }
}

function makeWatcher(over: Partial<FirstScreenWatcherDeps> = {}) {
  let tick: (() => void) | null = null
  let now = 0
  const manager = makeManager()
  const wireProviders = vi.fn()
  const runDeferred = vi.fn()
  const logger = { info: vi.fn(), warn: vi.fn() }
  const executeJavaScript = vi.fn(async () =>
    over.isPackaged === false
      ? { ready: true, reason: 'first-screen-interactive', hasInput: true }
      : { ready: true, reason: 'home-shell-interactive', hasInput: true }
  )
  const show = vi.fn()
  const focus = vi.fn()
  const deps: FirstScreenWatcherDeps = {
    isPackaged: true,
    flags: flags(),
    runtimeManager: manager as any,
    window: { isDestroyed: () => false, show, focus, webContents: { executeJavaScript } },
    wireProviders,
    runDeferredRuntimeServices: runDeferred,
    logger,
    pollMs: 250,
    timeoutMs: 60_000,
    now: () => now,
    setIntervalFn: (cb) => {
      tick = cb
      return 1
    },
    clearIntervalFn: vi.fn(),
    ...over
  }
  const handle = startFirstScreenWatcher(deps)
  return {
    handle,
    manager,
    wireProviders,
    runDeferred,
    logger,
    executeJavaScript,
    show,
    focus,
    advance: (ms: number) => {
      now += ms
    },
    tick: () => tick?.()
  }
}

describe('H4 startFirstScreenWatcher · ready 分支', () => {
  it('ready + EUREKA_PREWARM=0：仍 wireProviders(chatbox-ready)，但不做 background prewarm', async () => {
    const h = makeWatcher({ flags: flags({ prewarm: false }) })
    h.tick()
    await vi.waitFor(() => expect(h.wireProviders).toHaveBeenCalled())
    expect(h.wireProviders).toHaveBeenCalledWith('chatbox-ready')
    expect(h.manager.recordChatboxReady).toHaveBeenCalledTimes(1)
    expect(h.manager.recordWindowVisible).toHaveBeenCalledTimes(1)
    expect(h.show).toHaveBeenCalledTimes(1)
    expect(h.focus).toHaveBeenCalledTimes(1)
    expect(h.runDeferred).toHaveBeenCalledWith('chatbox-ready')
    expect(h.manager.ensureEurekaRuntime).not.toHaveBeenCalled()
    expect(h.executeJavaScript).toHaveBeenCalledWith(FIRST_SCREEN_SNAPSHOT_SCRIPT)
    h.handle.stop()
  })

  it('ready + prewarm=true：wireProviders(chatbox-ready) + ensureEurekaRuntime(prewarm)', async () => {
    const h = makeWatcher({ flags: flags({ prewarm: true }) })
    h.tick()
    await vi.waitFor(() => expect(h.manager.ensureEurekaRuntime).toHaveBeenCalled())
    expect(h.wireProviders).toHaveBeenCalledWith('chatbox-ready')
    expect(h.manager.recordChatboxReady).toHaveBeenCalledTimes(1)
    expect(h.manager.ensureEurekaRuntime).toHaveBeenCalledTimes(1)
    const opts = h.manager.ensureEurekaRuntime.mock.calls[0][0]
    expect(opts).toMatchObject({
      trigger: 'prewarm',
      appInstanceId: 'app-1',
      configFingerprint: 'cfg-1',
      priority: 'background',
      allowColdStart: true
    })
    h.handle.stop()
  })

  it.each(['prewarmed', 'degraded', 'ready'] as const)(
    'prewarm settled（%s，无 steps）→ 补一次 ensureEurekaAux(prewarm-settled)',
    async (state) => {
      const ensureEurekaAux = vi.fn()
      const h = makeWatcher({ flags: flags({ prewarm: true }), ensureEurekaAux })
      h.manager.ensureEurekaRuntime.mockResolvedValueOnce(mockHandle(state))
      h.tick()
      await vi.waitFor(() => expect(ensureEurekaAux).toHaveBeenCalledTimes(1))
      expect(ensureEurekaAux).toHaveBeenCalledWith('prewarm-settled')
      expect(ensureEurekaAux).toHaveBeenCalledTimes(1)
      h.handle.stop()
    }
  )

  it.each(['blocked', 'failed', 'cancelled'] as const)(
    'prewarm settled（%s，无 steps）→ 不补 ensureEurekaAux（桥大概率不在）',
    async (state) => {
      const ensureEurekaAux = vi.fn()
      const h = makeWatcher({ flags: flags({ prewarm: true }), ensureEurekaAux })
      h.manager.ensureEurekaRuntime.mockResolvedValueOnce(mockHandle(state))
      h.tick()
      await vi.waitFor(() => expect(h.manager.ensureEurekaRuntime).toHaveBeenCalled())
      await Promise.resolve().then(() => Promise.resolve()).then(() => Promise.resolve())
      expect(ensureEurekaAux).not.toHaveBeenCalled()
      h.handle.stop()
    }
  )

  it('blocked 但 steps.bridge.status === ok → 仍补 ensureEurekaAux（kernel 单边阻断 / 共享桥已活等）', async () => {
    const ensureEurekaAux = vi.fn()
    const h = makeWatcher({ flags: flags({ prewarm: true }), ensureEurekaAux })
    h.manager.ensureEurekaRuntime.mockResolvedValueOnce(mockHandle('blocked', { bridge: { status: 'ok' } }))
    h.tick()
    await vi.waitFor(() => expect(ensureEurekaAux).toHaveBeenCalledTimes(1))
    expect(ensureEurekaAux).toHaveBeenCalledWith('prewarm-settled')
    h.handle.stop()
  })

  it('prewarmed 但 steps.bridge.status 非 ok → 不补（以 bridge 步为准）', async () => {
    const ensureEurekaAux = vi.fn()
    const h = makeWatcher({ flags: flags({ prewarm: true }), ensureEurekaAux })
    h.manager.ensureEurekaRuntime.mockResolvedValueOnce(mockHandle('prewarmed', { bridge: { status: 'failed' } }))
    h.tick()
    await vi.waitFor(() => expect(h.manager.ensureEurekaRuntime).toHaveBeenCalled())
    await Promise.resolve().then(() => Promise.resolve()).then(() => Promise.resolve())
    expect(ensureEurekaAux).not.toHaveBeenCalled()
    h.handle.stop()
  })

  it('hook 同步抛错 → 不记为 prewarm failed，且另一 hook 仍执行', async () => {
    const ensureEurekaAux = vi.fn()
    const h = makeWatcher({
      flags: flags({ prewarm: true }),
      ensureEurekaAux,
      onPrewarmSettled: () => {
        throw new Error('hook boom')
      }
    })
    h.manager.ensureEurekaRuntime.mockResolvedValueOnce(mockHandle('prewarmed'))
    h.tick()
    await vi.waitFor(() => expect(ensureEurekaAux).toHaveBeenCalledTimes(1))
    expect(
      h.logger.warn.mock.calls.some((call) => String(call[0]).includes('onPrewarmSettled hook failed'))
    ).toBe(true)
    expect(h.logger.warn.mock.calls.some((call) => String(call[0]).includes('prewarm failed'))).toBe(false)
    h.handle.stop()
  })

  it('ensureEurekaAux 同步抛错 → 记 warn（不冒成 prewarm failed）', async () => {
    const ensureEurekaAux = vi.fn(() => {
      throw new Error('aux boom')
    })
    const h = makeWatcher({ flags: flags({ prewarm: true }), ensureEurekaAux })
    h.manager.ensureEurekaRuntime.mockResolvedValueOnce(mockHandle('prewarmed'))
    h.tick()
    await vi.waitFor(() =>
      expect(h.logger.warn.mock.calls.some((call) => String(call[0]).includes('ensureEurekaAux hook failed'))).toBe(true)
    )
    expect(h.logger.warn.mock.calls.some((call) => String(call[0]).includes('prewarm failed'))).toBe(false)
    h.handle.stop()
  })

  it('prewarm=false → 不调 ensureEurekaRuntime，也不调 ensureEurekaAux', async () => {
    const ensureEurekaAux = vi.fn()
    const h = makeWatcher({ flags: flags({ prewarm: false }), ensureEurekaAux })
    h.tick()
    await vi.waitFor(() => expect(h.wireProviders).toHaveBeenCalled())
    await Promise.resolve().then(() => Promise.resolve()).then(() => Promise.resolve())
    expect(h.manager.ensureEurekaRuntime).not.toHaveBeenCalled()
    expect(ensureEurekaAux).not.toHaveBeenCalled()
    h.handle.stop()
  })
})

describe('H4 startFirstScreenWatcher · timeout 兜底分支', () => {
  it('60s 超时：wireProviders(timeout-fallback) + deferred services + 明确 WARN；不伪造 chatbox_ready/window_visible，不 prewarm', async () => {
    const h = makeWatcher()
    h.advance(61_000)
    // 让本轮 tick 走超时分支
    h.tick()
    expect(h.wireProviders).toHaveBeenCalledWith('timeout-fallback')
    expect(h.runDeferred).toHaveBeenCalledWith('timeout-fallback')
    expect(h.manager.recordChatboxReady).not.toHaveBeenCalled()
    expect(h.manager.recordWindowVisible).not.toHaveBeenCalled()
    expect(h.show).not.toHaveBeenCalled()
    expect(h.manager.ensureEurekaRuntime).not.toHaveBeenCalled()
    expect(h.executeJavaScript).not.toHaveBeenCalled()
    expect(
      h.logger.warn.mock.calls.some((call) => String(call[0]).includes('no fake chatbox_ready'))
    ).toBe(true)
    h.handle.stop()
  })
})

describe('H4 installEurekaRuntimeProviders', () => {
  function makeWiringDeps(over: Record<string, unknown> = {}) {
    const manager = makeManager()
    const deferredServiceProvider = vi.fn((id: string) => ({ id, ensure: async () => ({ status: 'ok' as const }) }))
    const deps = {
      env: { EUREKA_RUNTIME_ROOT: 'C:\\bundle', PATH: 'C:\\Windows' },
      isPackaged: true,
      getProjectRoot: () => 'C:\\proj',
      runtimeManager: manager,
      deferredServiceProvider,
      apiServerRunning: () => false,
      agentsTotal: async () => 0,
      probe: {
        probeGovernanceHandshake: async () => ({ ok: false }),
        probeFirstPrompt: async () => ({ accepted: false })
      },
      ensureEurekaAux: vi.fn(),
      resolveEurekaAgentForActivation: async () => ({ detail: 'none' }),
      runDeferredRuntimeServices: async () => {},
      exists: () => true,
      logger: { info: vi.fn(), warn: vi.fn() },
      flags: flags(),
      ...over
    }
    return { deps, manager }
  }

  it('注入 api/models/agent/activation/governance + 按需 kernel/bridge 并调用 setProviders', () => {
    const { deps, manager } = makeWiringDeps()
    const result = installEurekaRuntimeProviders(deps as any)
    expect(result.installed).toBe(true)
    expect(manager.setProviders).toHaveBeenCalledTimes(1)
    const injections = manager.setProviders.mock.calls[0][0]
    for (const key of ['api', 'models', 'agent', 'activation', 'governance', 'kernel', 'bridge']) {
      expect(injections[key]).toBeDefined()
    }
    expect(result.injected.sort()).toEqual(
      ['activation', 'agent', 'api', 'bridge', 'governance', 'kernel', 'models'].sort()
    )
  })

  it('on-demand 关闭：不注入 kernel/bridge，但其余 provider 仍注入', () => {
    const { deps, manager } = makeWiringDeps({
      flags: flags({ kernelOnDemand: false, bridgeOnDemand: false })
    })
    const result = installEurekaRuntimeProviders(deps as any)
    expect(result.installed).toBe(true)
    const injections = manager.setProviders.mock.calls[0][0]
    expect(injections.kernel).toBeUndefined()
    expect(injections.bridge).toBeUndefined()
    expect(injections.api).toBeDefined()
    expect(injections.governance).toBeDefined()
  })

  it('setProviders 抛错 → installed=false（显式 warn，不假成功）', () => {
    const { deps, manager } = makeWiringDeps()
    manager.setProviders.mockImplementation(() => {
      throw new Error('boom')
    })
    const result = installEurekaRuntimeProviders(deps as any)
    expect(result.installed).toBe(false)
    expect(deps.logger.warn).toHaveBeenCalledWith(
      '[f43] provider wiring failed',
      expect.objectContaining({ error: 'boom' })
    )
  })
})
