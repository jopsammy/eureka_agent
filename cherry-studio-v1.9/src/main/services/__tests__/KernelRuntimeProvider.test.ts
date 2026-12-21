/**
 * f43 P2a · KernelRuntimeProvider 通道 A 单测（不启真实核 / 不依赖网络）。
 *
 * 红先证目标：
 * - 端口监听 ≠ 健康（/healthz + /api/health 均非 200 时不得 attach/ok）；
 * - 不得用 prokaryon skip 当启动（无 lease/无显式 base 且禁止冷启动 → failed，不 ok）；
 * - 冷启动仅经同一 u0_kernel_standalone 模块入口（hidden + deadline），失败 fail-closed 不回落 4096；
 * - 双起：并发 ensure 单飞，只 spawn 一次；
 * - packaged 运行时缺失 → blocked 语义（packaged_runtime_missing）。
 */
import { win32 } from 'node:path'

import { describe, expect, it } from 'vitest'

import type { RuntimeStepProgress, StepContext } from '../EurekaRuntimeManager'
import {
  createKernelRuntimeProvider,
  DEFAULT_KERNEL_DEADLINE_MS,
  resolveKernelDeadlineMs,
  resolveKernelPollMs,
  type KernelProviderSidecar,
  type KernelRuntimeProviderDeps
} from '../KernelRuntimeProvider'

function ctx(overrides: Partial<StepContext> = {}): StepContext {
  return {
    operationId: 'op-p2a',
    trigger: 'click',
    priority: 'foreground',
    appInstanceId: 'app-p2a',
    configFingerprint: 'fp-p2a',
    signal: new AbortController().signal,
    handles: {},
    ...overrides
  }
}

function response(status: number, body?: unknown): { status: number; json: () => Promise<unknown> } {
  return { status, json: async () => body }
}

const silentLogger = { info: () => {}, warn: () => {}, error: () => {} }

function baseDeps(overrides: KernelRuntimeProviderDeps = {}): KernelRuntimeProviderDeps {
  return {
    env: () => ({}),
    now: () => 1_000,
    sleep: async () => {},
    pollMs: 1,
    deadlineMs: 500,
    healthTimeoutMs: 10,
    fetch: async () => response(503),
    exists: () => true,
    isPidAlive: () => true,
    readLease: () => null,
    writeSidecar: () => {},
    spawn: () => ({ pid: 10 }),
    logger: silentLogger,
    ...overrides
  }
}

describe('KernelRuntimeProvider · attach 与健康核验', () => {
  it('显式 base 健康 → attach（不 spawn），返回 kernelBaseUrl 并写 provider sidecar', async () => {
    const spawned: unknown[] = []
    let sidecar!: KernelProviderSidecar
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:5300/' }),
        fetch: async (url) => response(url.endsWith('/healthz') ? 200 : 404),
        spawn: (...args) => {
          spawned.push(args)
          return { pid: 1 }
        },
        writeSidecar: (_path, payload) => {
          sidecar = payload
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.kernelBaseUrl).toBe('http://127.0.0.1:5300')
    expect(spawned.length).toBe(0)
    expect(sidecar?.source).toBe('attached-external')
    expect(sidecar?.baseUrl).toBe('http://127.0.0.1:5300')
  })

  it('无显式 base 时 lease(ready+pid alive+健康) → attach（不 spawn）', async () => {
    const spawned: unknown[] = []
    const provider = createKernelRuntimeProvider(
      baseDeps({
        readLease: () => ({ kind: 'kernel_lease', state: 'ready', pid: 42, actualPort: 5301 }),
        isPidAlive: (pid) => pid === 42,
        fetch: async (url) => response(url.endsWith('/healthz') ? 200 : 404),
        spawn: (...args) => {
          spawned.push(args)
          return { pid: 1 }
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.kernelBaseUrl).toBe('http://127.0.0.1:5301')
    expect(spawned.length).toBe(0)
  })

  it('端口监听但健康非 200（/healthz 与 /api/health 均 503）→ failed，不得假 ready', async () => {
    const spawned: unknown[] = []
    const provider = createKernelRuntimeProvider(
      baseDeps({
        readLease: () => ({ kind: 'kernel_lease', state: 'ready', pid: 42, actualPort: 5301 }),
        isPidAlive: () => true,
        fetch: async () => response(503),
        allowColdStart: () => false,
        spawn: (...args) => {
          spawned.push(args)
          return { pid: 1 }
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('provider_unavailable')
    expect(spawned.length).toBe(0)
  })

  it('无 lease / 无显式 base / 禁止冷启动 → failed（不以 skip 当启动），不探测 4096', async () => {
    const urls: string[] = []
    const spawned: unknown[] = []
    const provider = createKernelRuntimeProvider(
      baseDeps({
        allowColdStart: () => false,
        fetch: async (url) => {
          urls.push(url)
          return response(200)
        },
        spawn: (...args) => {
          spawned.push(args)
          return { pid: 1 }
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('provider_unavailable')
    expect(spawned.length).toBe(0)
    expect(urls.some((url) => url.includes(':4096'))).toBe(false)
  })
})

describe('KernelRuntimeProvider · 冷启动（同源 helper）', () => {
  it('lease 缺失且允许冷启动 → 经 u0_kernel_standalone 模块入口 hidden 启动，等 lease+健康后 ok', async () => {
    const spawned: Array<{ command: string; args: string[]; options: Record<string, unknown> }> = []
    let leaseReads = 0
    let sidecar!: KernelProviderSidecar
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ PYTHON: 'python', EUREKA_PROJECT_ROOT: 'D:\\eureka_agent' }),
        readLease: () => {
          leaseReads += 1
          return leaseReads >= 2
            ? { kind: 'kernel_lease', state: 'ready', pid: 43, actualPort: 5302 }
            : null
        },
        isPidAlive: (pid) => pid === 43,
        fetch: async (url) => response(url.includes(':5302') ? 200 : 503),
        spawn: (command, args, options) => {
          spawned.push({ command, args, options })
          return { pid: 11 }
        },
        allowColdStart: () => true,
        writeSidecar: (_path, payload) => {
          sidecar = payload
        }
      })
    )

    const outcome = await provider.ensure(ctx({ trigger: 'prewarm' }))
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.kernelBaseUrl).toBe('http://127.0.0.1:5302')
    expect(spawned.length).toBe(1)
    expect(spawned[0].args).toEqual(['-m', '模块0_核适配层.u0_kernel_standalone'])
    expect(spawned[0].args).not.toContain('--replace-stale-policy')
    expect(spawned[0].options.windowsHide).toBe(true)
    const spawnEnv = spawned[0].options.env as Record<string, string>
    expect(spawnEnv.PYTHONPATH).toContain('modules')
    expect(sidecar?.source).toBe('cold-start')
    expect(sidecar?.baseUrl).toBe('http://127.0.0.1:5302')
  })

  it('双起防护：并发 ensure 单飞，只 spawn 一次', async () => {
    let spawnCalls = 0
    let leaseReady = false
    const provider = createKernelRuntimeProvider(
      baseDeps({
        readLease: () =>
          leaseReady ? { kind: 'kernel_lease', state: 'ready', pid: 44, actualPort: 5303 } : null,
        isPidAlive: (pid) => pid === 44,
        fetch: async (url) => response(url.includes(':5303') ? 200 : 503),
        spawn: () => {
          spawnCalls += 1
          leaseReady = true
          return { pid: 12 }
        },
        allowColdStart: () => true
      })
    )

    const [a, b] = await Promise.all([provider.ensure(ctx()), provider.ensure(ctx())])
    expect(a.status).toBe('ok')
    expect(b.status).toBe('ok')
    expect(spawnCalls).toBe(1)
  })

  it('packaged 冷启：bundled python + runtime modules + PATH 前置 + PYTHONNOUSERSITE + 有效 projectRoot cwd', async () => {
    const spawned: Array<{ command: string; args: string[]; options: Record<string, unknown> }> = []
    let leaseReads = 0
    const runtimeRoot = 'C:\\bundle'
    const projectRoot = 'C:\\Users\\u\\Documents\\EurekaProjects'
    const provider = createKernelRuntimeProvider(
      baseDeps({
        isPackaged: () => true,
        env: () => ({
          EUREKA_IS_PACKAGED: '1',
          EUREKA_RUNTIME_ROOT: runtimeRoot,
          EUREKA_PROJECT_ROOT: projectRoot,
          PATH: 'C:\\Windows'
        }),
        readLease: () => {
          leaseReads += 1
          return leaseReads >= 2
            ? { kind: 'kernel_lease', state: 'ready', pid: 43, actualPort: 5302 }
            : null
        },
        isPidAlive: (pid) => pid === 43,
        fetch: async (url) => response(url.includes(':5302') ? 200 : 503),
        spawn: (command, args, options) => {
          spawned.push({ command, args, options })
          return { pid: 11 }
        },
        allowColdStart: () => true
      })
    )

    const outcome = await provider.ensure(ctx({ trigger: 'prewarm' }))
    expect(outcome.status).toBe('ok')
    expect(spawned.length).toBe(1)
    const expectedPython = win32.join(
      runtimeRoot,
      'python',
      process.platform === 'win32' ? 'python.exe' : win32.join('bin', 'python3')
    )
    expect(spawned[0].command).toBe(expectedPython)
    expect(spawned[0].options.cwd).toBe(projectRoot)
    expect(String(spawned[0].options.cwd)).not.toContain(runtimeRoot)
    const spawnEnv = spawned[0].options.env as Record<string, string>
    const parts = spawnEnv.PATH.split(';')
    expect(parts[0]).toBe(win32.join(runtimeRoot, 'python'))
    expect(parts).toContain(win32.join(runtimeRoot, 'node'))
    expect(parts).toContain(win32.join(runtimeRoot, 'git', 'cmd'))
    expect(parts).toContain(win32.join(runtimeRoot, 'llama', 'cpu'))
    expect(parts).toContain('C:\\Windows')
    expect(spawnEnv.PYTHONNOUSERSITE).toBe('1')
    expect(spawnEnv.PYTHONDONTWRITEBYTECODE).toBe('1')
    expect(spawnEnv.PYTHONPATH).toContain(win32.join(runtimeRoot, 'modules'))
    expect(spawnEnv.EUREKA_PROJECT_ROOT).toBe(projectRoot)
  })

  it('packaged 冷启（无 target 最小 argv）追加 --replace-stale-policy', async () => {
    const spawned: Array<{ args: string[] }> = []
    let leaseReads = 0
    const provider = createKernelRuntimeProvider(
      baseDeps({
        isPackaged: () => true,
        env: () => ({
          EUREKA_IS_PACKAGED: '1',
          EUREKA_RUNTIME_ROOT: 'C:\\bundle',
          EUREKA_PROJECT_ROOT: 'C:\\Users\\u\\Documents\\EurekaProjects'
        }),
        readLease: () => {
          leaseReads += 1
          return leaseReads >= 2
            ? { kind: 'kernel_lease', state: 'ready', pid: 43, actualPort: 5302 }
            : null
        },
        isPidAlive: (pid) => pid === 43,
        fetch: async (url) => response(url.includes(':5302') ? 200 : 503),
        spawn: (_command, args) => {
          spawned.push({ args })
          return { pid: 11 }
        },
        allowColdStart: () => true
      })
    )

    const outcome = await provider.ensure(ctx({ trigger: 'prewarm' }))
    expect(outcome.status).toBe('ok')
    expect(spawned.length).toBe(1)
    expect(spawned[0].args).toEqual(['-m', '模块0_核适配层.u0_kernel_standalone', '--replace-stale-policy'])
  })

  it('packaged 冷启（有 target 定向 argv）同样追加 --replace-stale-policy', async () => {
    const spawned: Array<{ args: string[] }> = []
    let up = false
    const provider = createKernelRuntimeProvider(
      baseDeps({
        isPackaged: () => true,
        env: () => ({
          EUREKA_IS_PACKAGED: '1',
          EUREKA_RUNTIME_ROOT: 'C:\\bundle',
          EUREKA_PROJECT_ROOT: 'C:\\Users\\u\\Documents\\EurekaProjects',
          EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336',
          EUREKA_KERNEL_BACKEND: 'prokaryon',
          EUREKA_KERNEL_PYTHON: 'python'
        }),
        readLease: () => null,
        fetch: async () => response(up ? 200 : 503),
        spawn: (_command, args) => {
          spawned.push({ args })
          up = true
          return { pid: 12 }
        },
        readGuardPid: () => 4242,
        writeSidecar: () => {}
      })
    )

    const outcome = await provider.ensure(ctx({ trigger: 'prewarm', allowColdStart: true }))
    expect(outcome.status).toBe('ok')
    expect(spawned.length).toBe(1)
    const args = spawned[0].args
    expect(args).toContain('--replace-stale-policy')
    expect(args).toContain('--backend')
    expect(args).toContain('prokaryon')
    expect(args).toContain('--port')
    expect(args).toContain('23336')
  })

  it('packaged 运行时缺失 → 拒绝冷启动并返回 packaged_runtime_missing', async () => {
    const spawned: unknown[] = []
    const provider = createKernelRuntimeProvider(
      baseDeps({
        isPackaged: () => true,
        exists: () => false,
        readLease: () => null,
        allowColdStart: () => true,
        spawn: (...args) => {
          spawned.push(args)
          return { pid: 13 }
        }
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('packaged_runtime_missing')
    expect(spawned.length).toBe(0)
  })
})

describe('KernelRuntimeProvider · f43 robustness3 显式 base 冷启', () => {
  it('显式 base 不健康 + allowColdStart → 定向冷启（--backend prokaryon --port 23336），等目标口健康后 ok', async () => {
    const spawned: Array<{ command: string; args: string[]; options: Record<string, unknown> }> = []
    let up = false
    let sidecar!: KernelProviderSidecar
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({
          EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336',
          EUREKA_KERNEL_BACKEND: 'prokaryon',
          EUREKA_PROJECT_ROOT: 'D:\\eureka_agent',
          PYTHON: 'python'
        }),
        readLease: () => null,
        fetch: async () => response(up ? 200 : 503),
        spawn: (command, args, options) => {
          spawned.push({ command, args, options })
          up = true
          return { pid: 20 }
        },
        readGuardPid: () => 4242,
        writeSidecar: (_path, payload) => {
          sidecar = payload
        }
      })
    )

    const outcome = await provider.ensure(ctx({ trigger: 'prewarm', allowColdStart: true }))
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.kernelBaseUrl).toBe('http://127.0.0.1:23336')
    expect(spawned.length).toBe(1)
    expect(spawned[0].args).toContain('--backend')
    expect(spawned[0].args).toContain('prokaryon')
    expect(spawned[0].args).toContain('--port')
    expect(spawned[0].args).toContain('23336')
    expect(spawned[0].options.windowsHide).toBe(true)
    expect(sidecar?.source).toBe('cold-start')
    expect(sidecar?.baseUrl).toBe('http://127.0.0.1:23336')
  })

  it('显式 base 不健康 + allowColdStart=false → failed(provider_unavailable)，不 spawn', async () => {
    const spawned: unknown[] = []
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336' }),
        readLease: () => null,
        fetch: async () => response(503),
        spawn: (...args) => {
          spawned.push(args)
          return { pid: 1 }
        }
      })
    )

    const outcome = await provider.ensure(ctx({ allowColdStart: false }))
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('provider_unavailable')
    expect(spawned.length).toBe(0)
  })

  it('owned 冷启 dispose 精确 stop 一次；attach 不 stop', async () => {
    let stopCalls = 0
    let up = false
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336', PYTHON: 'python' }),
        readLease: () => null,
        fetch: async () => response(up ? 200 : 503),
        spawn: () => {
          up = true
          return { pid: 21 }
        },
        readGuardPid: () => 4242,
        stopOwned: () => {
          stopCalls += 1
        }
      })
    )
    const ok = await provider.ensure(ctx({ allowColdStart: true }))
    expect(ok.status).toBe('ok')
    provider.disposeOwned?.()
    expect(stopCalls).toBe(1)
    provider.disposeOwned?.()
    expect(stopCalls).toBe(1) // 幂等

    let attachStop = 0
    const attachProvider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336' }),
        fetch: async () => response(200),
        stopOwned: () => {
          attachStop += 1
        }
      })
    )
    await attachProvider.ensure(ctx())
    attachProvider.disposeOwned?.()
    expect(attachStop).toBe(0)
  })
})

describe('KernelRuntimeProvider · W3 guardian 泄漏修复（--guard-path/--lease 同源）', () => {
  // 背景：u0_kernel_standalone 的 sanitize_guard_env 会剔除 EUREKA_KERNEL_STANDALONE_GUARD_PATH /
  // EUREKA_KERNEL_LEASE_PATH。若冷启 argv 不显式下发，guard 子进程回退 DEFAULT root guard/lease 路径
  // ⇒ 全隔离实例写 root，start_dev --stop 读实例路径清不到 → guardian 存活并 respawn（污染测量）。
  // 判据：定向冷启 argv 必须显式带 --guard-path（== provider guardRecordPath）/ --lease（== resolveLeasePath）。
  it('定向冷启 argv 显式透传 --guard-path/--lease（与 guardRecordPath / leasePath 同源）', async () => {
    // 注意：env 里**不**设 EUREKA_KERNEL_STANDALONE_GUARD_PATH——guardRecordPath 经 deps 显式给值，
    // 以此证明 --guard-path 取自同一 guardRecordPath 字段，而非另读 env。
    const guardPath = 'D:/inst/dev-99/kernel/kernel_standalone_guard.json'
    const leasePath = 'D:/inst/dev-99/kernel/kernel_instance.json'
    const spawned: Array<{ args: string[]; options: Record<string, unknown> }> = []
    let up = false
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({
          EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:24336',
          EUREKA_KERNEL_BACKEND: 'prokaryon',
          EUREKA_KERNEL_LEASE_PATH: leasePath,
          EUREKA_PROJECT_ROOT: 'D:\\eureka_agent',
          PYTHON: 'python'
        }),
        guardRecordPath: guardPath,
        readLease: () => null,
        fetch: async () => response(up ? 200 : 503),
        spawn: (_command, args, options) => {
          spawned.push({ args, options })
          up = true
          return { pid: 20 }
        },
        readGuardPid: () => 4242,
        writeSidecar: () => {}
      })
    )

    const outcome = await provider.ensure(ctx({ trigger: 'prewarm', allowColdStart: true }))
    expect(outcome.status).toBe('ok')
    const args = spawned[0].args
    const gi = args.indexOf('--guard-path')
    const li = args.indexOf('--lease')
    expect(gi).toBeGreaterThanOrEqual(0)
    expect(args[gi + 1]).toBe(guardPath)
    expect(li).toBeGreaterThanOrEqual(0)
    expect(args[li + 1]).toBe(leasePath)
    // 隔离纪律：定向冷启仍带 --backend prokaryon / --port，且 hidden。
    expect(args).toContain('--backend')
    expect(args).toContain('prokaryon')
    expect(args).toContain('--port')
    expect(args).toContain('24336')
    expect(spawned[0].options.windowsHide).toBe(true)
  })

  it('env 提供实例 guard/lease 路径时冷启 argv 同值（与 defaultStopOwned --stop 同源）', async () => {
    // 全隔离实例 env：EUREKA_KERNEL_STANDALONE_GUARD_PATH / EUREKA_KERNEL_LEASE_PATH 均指向实例目录。
    // defaultStopOwned（--stop）也读这两个 env；冷启 argv 显式透传同值 ⇒ guard 写/stop 读同一路径。
    const guardPath = 'D:/inst/dev-99/kernel/kernel_standalone_guard.json'
    const leasePath = 'D:/inst/dev-99/kernel/kernel_instance.json'
    const spawnedArgs: string[][] = []
    let up = false
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({
          EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:24337',
          EUREKA_KERNEL_STANDALONE_GUARD_PATH: guardPath,
          EUREKA_KERNEL_LEASE_PATH: leasePath,
          EUREKA_PROJECT_ROOT: 'D:\\eureka_agent',
          PYTHON: 'python'
        }),
        readLease: () => null,
        fetch: async () => response(up ? 200 : 503),
        spawn: (_command, args) => {
          spawnedArgs.push(args)
          up = true
          return { pid: 21 }
        },
        readGuardPid: () => 7777,
        stopOwned: () => {}
      })
    )

    const outcome = await provider.ensure(ctx({ allowColdStart: true }))
    expect(outcome.status).toBe('ok')
    const args = spawnedArgs[0]
    const gi = args.indexOf('--guard-path')
    const li = args.indexOf('--lease')
    expect(gi).toBeGreaterThanOrEqual(0)
    expect(args[gi + 1]).toBe(guardPath)
    expect(li).toBeGreaterThanOrEqual(0)
    expect(args[li + 1]).toBe(leasePath)
  })
})


describe('KernelRuntimeProvider · 暖机 deadline / warming（2026-12-07）', () => {
  it('deadline/poll 可配置：默认 120s，env 可覆盖，非法值回落默认', () => {
    expect(DEFAULT_KERNEL_DEADLINE_MS).toBe(120_000)
    expect(resolveKernelDeadlineMs({})).toBe(120_000)
    expect(resolveKernelDeadlineMs({ EUREKA_RUNTIME_KERNEL_DEADLINE_MS: '180000' })).toBe(180_000)
    expect(resolveKernelDeadlineMs({ EUREKA_RUNTIME_KERNEL_DEADLINE_MS: 'abc' })).toBe(120_000)
    expect(resolveKernelPollMs({})).toBe(500)
    expect(resolveKernelPollMs({ EUREKA_RUNTIME_KERNEL_POLL_MS: '100' })).toBe(100)
  })

  it('显式 base 503 暖机（pool 未就绪）→ 上报 warming、不重复 spawn、随后 200 → ok', async () => {
    let clock = 1_000
    let polls = 0
    let up = false
    let spawnCalls = 0
    const progresses: RuntimeStepProgress[] = []
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:24001' }),
        readLease: () => null,
        now: () => clock,
        sleep: async (ms) => {
          clock += ms
          polls += 1
          if (polls >= 2) up = true
        },
        deadlineMs: 5_000,
        pollMs: 100,
        fetch: async (url) => {
          if (!url.endsWith('/healthz')) return response(404)
          return up
            ? response(200, { ok: true, ready: true, pool: { n_current: 7, n_target: 7 } })
            : response(503, { ok: false, code: 'EUREKA_NOT_READY', ready: false, pool: { n_current: 1, n_target: 7 } })
        },
        spawn: () => {
          spawnCalls += 1
          return { pid: 99 }
        }
      })
    )

    const outcome = await provider.ensure(ctx({ allowColdStart: true, onProgress: (p) => progresses.push(p) }))
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.kernelBaseUrl).toBe('http://127.0.0.1:24001')
    // 暖机中不得 spawn 第二个核（防双起）。
    expect(spawnCalls).toBe(0)
    expect(progresses.length).toBeGreaterThan(0)
    expect(progresses.every((p) => p.phase === 'warming')).toBe(true)
    expect(progresses.some((p) => String(p.detail).includes('pool=1/7'))).toBe(true)
  })

  it('暖机观测到 503 但超 deadline → kernel_warming_timeout（不是从未见进程的 start_timeout）', async () => {
    let clock = 1_000
    const provider = createKernelRuntimeProvider(
      baseDeps({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:24002' }),
        readLease: () => null,
        now: () => clock,
        sleep: async (ms) => {
          clock += ms
        },
        deadlineMs: 300,
        pollMs: 100,
        fetch: async (url) =>
          url.endsWith('/healthz')
            ? response(503, { ok: false, code: 'EUREKA_NOT_READY', ready: false, pool: { n_current: 1, n_target: 7 } })
            : response(404)
      })
    )

    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('kernel_warming_timeout')
  })
})
