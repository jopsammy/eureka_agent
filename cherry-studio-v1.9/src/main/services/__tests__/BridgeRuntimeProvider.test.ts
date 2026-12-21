/**
 * f43 P2b · BridgeRuntimeProvider 通道 A 单测（不启真实桥 / 不依赖网络）。
 *
 * 红先证目标：
 * - 假就绪：sidecar ready 但 /healthz 非 200 或 pid 不一致 → 不得 attach/ok；
 * - 双起：并发 ensure 单飞 + sidecar/PID 防重，只 spawn 一次；
 * - 共享桥只 attach 不 kill（disposeOwned 不得 stop）；只清 spawned owned PID；
 * - packaged 运行时缺失 → blocked(packaged_runtime_missing)；
 * - EUREKA_BRIDGE_EXTERNAL=1 外部不健康 → failed，且不得自行 spawn。
 */
import { describe, expect, it } from 'vitest'

import type { RuntimeStepProgress, StepContext } from '../EurekaRuntimeManager'
import {
  createBridgeRuntimeProvider,
  DEFAULT_BRIDGE_DEADLINE_MS,
  resolveBridgeDeadlineMs,
  resolveBridgePollMs,
  type BridgeProviderSidecar,
  type BridgeRuntimeProviderDeps,
  type BridgeSidecarLike
} from '../BridgeRuntimeProvider'

function ctx(overrides: Partial<StepContext> = {}): StepContext {
  return {
    operationId: 'op-p2b',
    trigger: 'click',
    priority: 'foreground',
    appInstanceId: 'app-p2b',
    configFingerprint: 'fp-p2b',
    signal: new AbortController().signal,
    handles: {},
    ...overrides
  }
}

function response(status: number, body?: unknown): { status: number; json: () => Promise<unknown> } {
  return { status, json: async () => body }
}

const silentLogger = { info: () => {}, warn: () => {}, error: () => {} }

function baseDeps(overrides: BridgeRuntimeProviderDeps = {}): BridgeRuntimeProviderDeps {
  return {
    env: () => ({}),
    now: () => 1_000,
    sleep: async () => {},
    pollMs: 1,
    deadlineMs: 500,
    healthTimeoutMs: 10,
    fetch: async () => response(503),
    readSidecar: () => null,
    isPidAlive: () => true,
    spawn: () => true,
    waitSidecarPort: async () => null,
    stopOwned: () => {},
    getOwnedPid: () => null,
    writeSidecar: () => {},
    logger: silentLogger,
    ...overrides
  }
}

describe('BridgeRuntimeProvider · attach / 健康核验', () => {
  it('sidecar ready + /healthz 200 + pid 一致 → attach（不 spawn），dispose 不 kill 共享桥', async () => {
    let spawnCalls = 0
    let stopCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 123, bridgePort: 8770, bridgeHost: '127.0.0.1' }),
        isPidAlive: (pid) => pid === 123,
        fetch: async () => response(200, { pid: 123, startedAt: 1, version: 'test' }),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        stopOwned: () => {
          stopCalls += 1
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:8770')
    expect(spawnCalls).toBe(0)

    await provider.disposeOwned?.()
    expect(stopCalls).toBe(0)
  })

  it('假就绪：sidecar ready 但 /healthz 503 且 pid 存活 → failed，不 spawn（防双起）', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 123, bridgePort: 8770 }),
        isPidAlive: () => true,
        fetch: async () => response(503),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('bridge_unhealthy')
    expect(spawnCalls).toBe(0)
  })

  it('假就绪：/healthz 200 但 pid 与 sidecar 不一致 → failed（身份不可信）', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 123, bridgePort: 8770 }),
        isPidAlive: () => true,
        fetch: async () => response(200, { pid: 999, startedAt: 1, version: 'other' }),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(spawnCalls).toBe(0)
  })

  it('sidecar 陈旧（pid 已死 + 健康失败）→ 允许 spawn，等 sidecar 后返回实际口', async () => {
    let spawnCalls = 0
    let sidecar!: BridgeProviderSidecar
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: (): BridgeSidecarLike => ({ ready: true, pid: 123, bridgePort: 8770 }),
        isPidAlive: (pid) => pid === 456,
        fetch: async (url) => (url.includes(':8770') ? response(503) : response(200, { pid: 456, startedAt: 2 })),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        waitSidecarPort: async () => 8771,
        getOwnedPid: () => 456,
        writeSidecar: (_path, payload) => {
          sidecar = payload
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:8771')
    expect(spawnCalls).toBe(1)
    expect(sidecar?.source).toBe('spawned')
    expect(sidecar?.pid).toBe(456)
  })
})

describe('BridgeRuntimeProvider · /healthz pid 信封契约（f43 P5）', () => {
  const envelope = (pid: number, extra: Record<string, unknown> = {}): unknown => ({
    data: { pid, uptimeMs: 1, version: 'EurekaU0Bridge/1.0', startedAt: 1, ...extra }
  })

  it('真实桥信封 {data:{pid}} + sidecar pid 一致 → attach（不 spawn）', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 26840, bridgePort: 8770, bridgeHost: '127.0.0.1' }),
        isPidAlive: (pid) => pid === 26840,
        fetch: async () => response(200, envelope(26840)),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:8770')
    expect(spawnCalls).toBe(0)
  })

  it('旧格式顶层 {pid} 仍可 attach（向后兼容）', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 123, bridgePort: 8770 }),
        isPidAlive: (pid) => pid === 123,
        fetch: async () => response(200, { pid: 123, startedAt: 1 }),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(spawnCalls).toBe(0)
  })

  it('信封 pid 与 sidecar 不一致（即使 b7.pid 命中）→ failed，不误采 data.b7.pid', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 26840, bridgePort: 8770 }),
        isPidAlive: () => true,
        // data.pid=1（桥身≠sidecar），b7.pid=26840（worker）——若误采 b7.pid 会假 attach。
        fetch: async () => response(200, envelope(1, { b7: { pid: 26840 } })),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('bridge_unhealthy')
    expect(spawnCalls).toBe(0)
  })

  it('信封只有 data.b7.pid、无 data.pid/top pid → 不健康（不深入 b7）', async () => {
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => ({ ready: true, pid: 26840, bridgePort: 8770 }),
        isPidAlive: () => true,
        fetch: async () => response(200, { data: { b7: { pid: 26840 } } }),
        spawn: () => false
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('bridge_unhealthy')
  })
})

describe('BridgeRuntimeProvider · external / shared 附着', () => {
  it('EUREKA_BRIDGE_EXTERNAL=1 + 外部健康 → attach，不 spawn', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_BRIDGE_EXTERNAL: '1', EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:9000' }),
        fetch: async () => response(200, { pid: 9, startedAt: 1 }),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:9000')
    expect(spawnCalls).toBe(0)
  })

  it('EUREKA_BRIDGE_EXTERNAL=1 + 外部不健康 → failed，不得自行 spawn', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_BRIDGE_EXTERNAL: '1', EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:9000' }),
        fetch: async () => response(503),
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('bridge_external_unhealthy')
    expect(spawnCalls).toBe(0)
  })

  it('未声明 external 但 env base 已有健康桥 → 只 attach 共享桥，不 spawn', async () => {
    let spawnCalls = 0
    let stopCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:9001' }),
        fetch: async () => response(200, { pid: 77, startedAt: 3 }),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        stopOwned: () => {
          stopCalls += 1
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(spawnCalls).toBe(0)
    await provider.disposeOwned?.()
    expect(stopCalls).toBe(0)
  })
})

describe('BridgeRuntimeProvider · 双起 / packaged / owned 清理', () => {
  it('双起防护：并发 ensure 单飞，只 spawn 一次', async () => {
    let spawnCalls = 0
    let resolveWait: (port: number | null) => void = () => {}
    const waitPromise = new Promise<number | null>((resolve) => {
      resolveWait = resolve
    })
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => null,
        fetch: async () => response(200, { pid: 777, startedAt: 1 }),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        waitSidecarPort: () => waitPromise,
        getOwnedPid: () => 777
      })
    )

    const p1 = provider.ensure(ctx())
    const p2 = provider.ensure(ctx())
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(spawnCalls).toBe(1)

    resolveWait(8772)
    const [a, b] = await Promise.all([p1, p2])
    expect(a.status).toBe('ok')
    expect(b.status).toBe('ok')
    expect(spawnCalls).toBe(1)
  })

  it('packaged 运行时缺失 → failed(packaged_runtime_missing)，不 spawn', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        isPackaged: () => true,
        packagedRuntimeCheck: () => ({ available: false, detail: 'missing bundled python/modules' }),
        readSidecar: () => null,
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('packaged_runtime_missing')
    expect(spawnCalls).toBe(0)
  })

  it('spawned owned 桥：dispose 只停一次；attach 桥不停', async () => {
    let stopCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => null,
        fetch: async () => response(200, { pid: 777, startedAt: 1 }),
        spawn: () => true,
        waitSidecarPort: async () => 8773,
        getOwnedPid: () => 777,
        stopOwned: () => {
          stopCalls += 1
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    await provider.disposeOwned?.()
    await provider.disposeOwned?.()
    expect(stopCalls).toBe(1)
  })
})

describe('BridgeRuntimeProvider · f43 robustness4 陈旧 sidecar（死 pid 同口）', () => {
  it('死 pid sidecar 与新桥同口（pid 26840 死 + 8770）→ 不报 bridge_pid_mismatch，spawn ok 且 sidecar 刷新为新 pid', async () => {
    let spawnCalls = 0
    let sidecar!: BridgeProviderSidecar
    const stale: BridgeSidecarLike = { ready: true, pid: 26840, bridgePort: 8770, bridgeHost: '127.0.0.1' }
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => stale,
        // 26840 已死；新桥 32348 活
        isPidAlive: (pid) => pid === 32348,
        // 初始健康检查（expectedPid 26840）返回新桥 32348 → pid 不符 → 失败(stale)；
        // spawn 后 waitHealth(expectedPid 32348) → 命中 → ok。
        fetch: async () => response(200, { data: { pid: 32348 } }),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        waitSidecarPort: async () => 8770,
        getOwnedPid: () => 32348,
        writeSidecar: (_path, payload) => {
          sidecar = payload
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.errorCode).toBeUndefined()
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:8770')
    expect(spawnCalls).toBe(1)
    expect(sidecar?.source).toBe('spawned')
    expect(sidecar?.pid).toBe(32348)
  })

  it('spawn 后 sidecar 指向**活的**不同 pid（占同口）→ bridge_pid_mismatch，清理自有 spawn 不杀共享', async () => {
    let spawnCalls = 0
    let stopCalls = 0
    let reads = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        // 第 1 次（初始）= 死 pid 陈旧；第 2 次（spawn 后）= 活的不同 pid 占同口
        readSidecar: (): BridgeSidecarLike => {
          reads += 1
          return reads === 1
            ? { ready: true, pid: 26840, bridgePort: 8770 }
            : { ready: true, pid: 90001, bridgePort: 8770 }
        },
        isPidAlive: (pid) => pid === 90001 || pid === 32348,
        fetch: async () => response(503),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        waitSidecarPort: async () => 8770,
        getOwnedPid: () => 32348,
        stopOwned: () => {
          stopCalls += 1
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('bridge_pid_mismatch')
    expect(spawnCalls).toBe(1)
    expect(stopCalls).toBe(1) // 只清理自有 spawn，不触碰共享桥
  })

  it('owned 桥 dispose 后失效 module sidecar（仅当 sidecar pid==owned）', async () => {
    const invalidations: Array<{ pid: number; sc: Record<string, unknown> }> = []
    let reads = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: (): BridgeSidecarLike => {
          reads += 1
          return reads === 1
            ? { ready: true, pid: 26840, bridgePort: 8770 } // 初始陈旧死 pid → spawn
            : { ready: true, pid: 32348, bridgePort: 8770 } // 新桥写出自己 pid
        },
        readProviderSidecar: () => null,
        isPidAlive: (pid) => pid === 32348,
        fetch: async () => response(200, { data: { pid: 32348 } }),
        spawn: () => true,
        waitSidecarPort: async () => 8770,
        getOwnedPid: () => 32348,
        stopOwned: () => {},
        invalidateModuleSidecar: (pid, sc) => {
          invalidations.push({ pid, sc })
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    await provider.disposeOwned?.()
    expect(invalidations[0]?.pid).toBe(32348)
  })
})

describe('BridgeRuntimeProvider · f43 robustness3 allowColdStart 门', () => {
  it('无健康桥 + ctx.allowColdStart=false → failed(provider_unavailable)，不 spawn', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => null,
        spawn: () => {
          spawnCalls += 1
          return true
        }
      })
    )

    const outcome = await provider.ensure(ctx({ allowColdStart: false }))
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('provider_unavailable')
    expect(spawnCalls).toBe(0)
  })

  it('ctx.allowColdStart=true 覆盖 deps=false → 冷启 spawn', async () => {
    let spawnCalls = 0
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: () => null,
        allowColdStart: () => false,
        fetch: async () => response(200, { pid: 777, startedAt: 1 }),
        spawn: () => {
          spawnCalls += 1
          return true
        },
        waitSidecarPort: async () => 8775,
        getOwnedPid: () => 777
      })
    )

    const outcome = await provider.ensure(ctx({ allowColdStart: true }))
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:8775')
    expect(spawnCalls).toBe(1)
  })
})


describe('BridgeRuntimeProvider · 暖机 deadline / 握手换口（2026-12-07）', () => {
  it('deadline/poll 可配置：默认 120s，env 可覆盖', () => {
    expect(DEFAULT_BRIDGE_DEADLINE_MS).toBe(120_000)
    expect(resolveBridgeDeadlineMs({})).toBe(120_000)
    expect(resolveBridgeDeadlineMs({ EUREKA_RUNTIME_BRIDGE_DEADLINE_MS: '90000' })).toBe(90_000)
    expect(resolveBridgePollMs({})).toBe(500)
    expect(resolveBridgePollMs({ EUREKA_RUNTIME_BRIDGE_POLL_MS: '120' })).toBe(120)
  })

  it('spawn 后首次 sidecar 指向已死口 8770，supervisor 重启写出新 pid/口 8771 → 跟随新口 ok', async () => {
    let clock = 1_000
    let reads = 0
    const progresses: RuntimeStepProgress[] = []
    const provider = createBridgeRuntimeProvider(
      baseDeps({
        readSidecar: (): BridgeSidecarLike | null => {
          reads += 1
          if (reads <= 1) return null // 初始：无健康 sidecar → spawn
          if (reads <= 4) return { ready: true, pid: 500, bridgePort: 8770 } // 死 pid，死口
          return { ready: true, pid: 501, bridgePort: 8771 } // supervisor 重启后的新桥
        },
        isPidAlive: (pid) => pid === 501,
        now: () => clock,
        sleep: async (ms) => {
          clock += ms
        },
        deadlineMs: 5_000,
        pollMs: 50,
        fetch: async (url) => {
          if (url.includes(':8771')) return response(200, { data: { pid: 501 } })
          throw new Error('fetch failed')
        },
        spawn: () => true,
        waitSidecarPort: async () => 8770,
        getOwnedPid: () => 501
      })
    )

    const outcome = await provider.ensure(ctx({ onProgress: (p) => progresses.push(p) }))
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.bridgeBaseUrl).toBe('http://127.0.0.1:8771')
    expect(progresses.some((p) => p.phase === 'warming')).toBe(true)
  })
})
