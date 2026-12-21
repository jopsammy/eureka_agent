/**
 * F21 R8 —— 多开/自迭代体验层（并发守卫 + 就绪判定 + 实例计数）单元测试（通道 A · main project）。
 *
 * 变更档：.trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md（模块0-20261007-R8）。
 * 发端：人类 2026-10-07 活测 OOM 连坐事故——90s 内连点 3 次 spawn 无守卫 + 每实例独立核。
 *
 * 纪律（popper-sword-coding）：
 * - DI mock 不真拉进程/不读真 fs（spawnChild/netstat/runtimePortsRead/runtimePortsList/nowFn/sleepFn 注入）；
 * - 假钟 + 即时 sleep 驱动 awaitReady 确定性窗口（无 sleep 撞概率）；
 * - 红先证：实现前本套件跑 = 守卫/awaitReady/runningInstances 缺席必败（证据 test_reports/f21/r8/impl/red_main.txt）；
 *   消融对照：in-flight TTL 过期放行（守卫非永久阻塞）/ 文件在场但口不监听（就绪判据非恒真）。
 * - 器械自检：IPC 用例先断言注册面存在（0 注册时行为断言无意义）。
 *
 * electron/ipcMain 由 tests/main.setup.ts 全局 mock；@logger 由 vitest alias 钉替身（AGENTS §4.9）。
 */
import path from 'node:path'

import { ipcMain } from 'electron'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { getProjectRoot, PORT_SPECTRUM } from '../../apiServer/portSpectrum'
import {
  computeRegularPorts,
  EurekaInstanceLauncher,
  EurekaSpawnError,
  type EurekaSpawnOptions
} from '../EurekaInstanceLauncher'

const SVCS = PORT_SPECTRUM.services
const BASES = { vite: SVCS.vite.base, cdp: SVCS.cdp.base, api: SVCS.api.base, kernel: SVCS.kernel.base } as const
const BRIDGE_BASE = SVCS.bridge.base

const TEST_ROOT = 'D:/eureka_agent'
const KERNEL_BASE = BASES.kernel

/** 假子进程：捕获 exit/error 处理器供确定性触发（awaitReady 失败快路径）。 */
const makeChild = (pid: number | undefined) => {
  const handlers = new Map<string, (...args: unknown[]) => void>()
  const child = {
    pid,
    unref: vi.fn(),
    kill: vi.fn(),
    on: (ev: string, h: (...args: unknown[]) => void) => {
      handlers.set(ev, h)
      return child
    }
  }
  return {
    child: child as unknown as import('node:child_process').ChildProcess,
    fire: (ev: string, ...args: unknown[]) => handlers.get(ev)?.(...args)
  }
}

const spawnChildWith = (pid: number | undefined) =>
  vi.fn((_p: string, _a: string[], _o: EurekaSpawnOptions) => makeChild(pid).child)

/** 基线占用 fixture（仅基线口——候选 offset=100 不受影响；f21e4 同款语义）。 */
const BASE_NETSTAT = [`  TCP    0.0.0.0:${BASES.vite}           0.0.0.0:0              LISTENING       1234`].join(
  '\r\n'
)

/** 就绪面 fixture：vite 5273 + api 23433 LISTENING（dev-100 谱口；spawn 之后才出现）。 */
const READY_NETSTAT = [
  `  TCP    127.0.0.1:${BASES.vite + 100}      0.0.0.0:0              LISTENING       111`,
  `  TCP    127.0.0.1:${BASES.api + 100}       0.0.0.0:0              LISTENING       222`
].join('\r\n')

const RUNTIME_PORTS_DEV100 = JSON.stringify({
  instanceTag: 'dev-100',
  spectrumOffset: 100,
  ports: {
    vite: BASES.vite + 100,
    api: BASES.api + 100,
    kernel: KERNEL_BASE,
    cdp: BASES.cdp + 100,
    bridge: BRIDGE_BASE
  }
})

const makeLauncher = (over: Partial<ConstructorParameters<typeof EurekaInstanceLauncher>[0]> = {}) =>
  new EurekaInstanceLauncher({
    netstat: () => BASE_NETSTAT,
    spawnChild: spawnChildWith(4242),
    projectRoot: () => TEST_ROOT,
    pythonCmd: () => 'python',
    ...over
  })

const basenameOf = (p: string) => p.split(/[\\/]/).pop() ?? p

describe('F21-R8 U-4b：regular 端口谱 kernel 钉 base（共享核，不再 base+offset）', () => {
  it('computeRegularPorts(100).kernel = base（4096 共享核）；vite/cdp/api 仍随 offset', () => {
    const p = computeRegularPorts(100)
    expect(p.kernel).toBe(KERNEL_BASE)
    expect(p.kernel).not.toBe(KERNEL_BASE + 100)
    expect(p.vite).toBe(BASES.vite + 100)
    expect(p.cdp).toBe(BASES.cdp + 100)
    expect(p.api).toBe(BASES.api + 100)
    expect(p.bridge).toBe(BRIDGE_BASE)
  })

  // ---- R8-2c（收尾批 F1）：shared 核口对齐 dev-default 实际核口（运行时权威） -----------------

  it('R8-2c：shared 核口对齐运行时权威（注入 4097）→ preview 显示 4097（此前恒钉 base=RED）', () => {
    const launcher = makeLauncher({ sharedKernelPort: () => 4097 })
    const p = launcher.previewSpawn('regular')
    expect(p.ports.kernel).toBe(4097)
    expect(p.ports.vite).toBe(BASES.vite + 100)
    expect(p.ports.bridgeShared).toBe(true)
  })

  it('R8-2c：spawnInstance 回显 ports.kernel 同步运行时权威（与 preview 一致）', () => {
    const launcher = makeLauncher({ spawnChild: spawnChildWith(4242), sharedKernelPort: () => 4097 })
    const r = launcher.spawnInstance({ mode: 'regular' })
    expect(r.ports.kernel).toBe(4097)
  })

  it('R8-2c 对照：self-iteration preview 核口仍 base+offset 独占（不受共享解析影响）', () => {
    const launcher = makeLauncher({ sharedKernelPort: () => 4097 })
    const p = launcher.previewSpawn('self-iteration')
    expect(p.ports.kernel).toBe(BASES.kernel + p.offset)
    expect(p.offset).toBeGreaterThanOrEqual(PORT_SPECTRUM.self_iteration.offset)
  })

  it('R8-2c 兜底：无运行时源（解析=base）→ preview.kernel=base（fail-safe 不变）', () => {
    const p = makeLauncher({ sharedKernelPort: () => KERNEL_BASE }).previewSpawn('regular')
    expect(p.ports.kernel).toBe(KERNEL_BASE)
  })
})

describe('F21-R8 收尾批 R8-2c：getInstanceInfo shared 核口显示对齐（运行时权威）', () => {
  const KEYS = [
    'EUREKA_SPECTRUM_OFFSET',
    'EUREKA_INSTANCE_TAG',
    'EUREKA_SELF_ITERATION',
    'EUREKA_KERNEL_PORT',
    'EUREKA_BRIDGE_SIDECAR_PATH'
  ] as const
  let saved: Record<string, string | undefined>
  beforeEach(() => {
    saved = Object.fromEntries(KEYS.map((k) => [k, process.env[k]]))
    delete process.env.EUREKA_INSTANCE_TAG
    delete process.env.EUREKA_SELF_ITERATION
    delete process.env.EUREKA_KERNEL_PORT
    process.env.EUREKA_SPECTRUM_OFFSET = '300'
    // sidecar 指向不存在路径 ⇒ bridge 如实 null（本机 dev 真身 sidecar 不进测试）
    process.env.EUREKA_BRIDGE_SIDECAR_PATH = path.join(
      TEST_ROOT,
      'test_reports',
      'f21',
      'f1',
      '__no_such_sidecar__.json'
    )
  })
  afterEach(() => {
    for (const k of KEYS) {
      if (saved[k] === undefined) delete process.env[k]
      else process.env[k] = saved[k]
    }
  })

  it('shared offset=300 + 运行时权威 4097 → info.ports.kernel=4097（与此前恒 base 显示对照）', () => {
    const info = makeLauncher({ sharedKernelPort: () => 4097 }).getInstanceInfo()
    expect(info.ports.kernel).toBe(4097)
    expect(info.ports.vite).toBe(BASES.vite + 300)
    expect(info.ports.bridge).toBeNull()
  })
})

describe('F21-R8 R8-1a：spawnInstance in-flight 守卫（防连点风暴）', () => {
  it('in-flight 窗口内第二次 spawn → EUREKA_SPAWN_IN_PROGRESS（typed error；spawn 未二次触达）', () => {
    const spawnChild = spawnChildWith(4242)
    const launcher = makeLauncher({ spawnChild })
    launcher.spawnInstance({ mode: 'regular' })

    try {
      launcher.spawnInstance({ mode: 'regular' })
      expect.unreachable('in-flight 窗口内应抛 EUREKA_SPAWN_IN_PROGRESS')
    } catch (e) {
      expect(e).toBeInstanceOf(EurekaSpawnError)
      expect((e as EurekaSpawnError).code).toBe('EUREKA_SPAWN_IN_PROGRESS')
      expect((e as EurekaSpawnError).message).toContain('dev-100')
    }
    expect(spawnChild).toHaveBeenCalledTimes(1)
  })

  it('消融：in-flight TTL（210s）过期 → 放行新 spawn（守卫非永久阻塞）', () => {
    let clock = 0
    const spawnChild = spawnChildWith(4242)
    const launcher = makeLauncher({ spawnChild, nowFn: () => clock })
    launcher.spawnInstance({ mode: 'regular' })
    clock = 210_001
    const r2 = launcher.spawnInstance({ mode: 'regular' })
    expect(spawnChild).toHaveBeenCalledTimes(2)
    expect(r2.instanceTag).toBe('dev-100') // 口仍空闲 ⇒ 同 offset 重选（守卫放行语义）
  })

  it('消融反向：就绪（awaitReady=ready）后 in-flight 清除 → 再次 spawn 允许', async () => {
    let netstatOut = BASE_NETSTAT
    const spawnChild = spawnChildWith(4242)
    const launcher = makeLauncher({
      spawnChild,
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_DEV100
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = READY_NETSTAT // spawn 后实例口就绪（时序结构性：选口在先、就绪在后）
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 5000 })
    expect(res.status).toBe('ready')
    launcher.spawnInstance({ mode: 'regular' })
    expect(spawnChild).toHaveBeenCalledTimes(2)
  })
})

describe('F21-R8 R8-1b：awaitReady 就绪判定（runtime_ports 出现 + vite/api 口 LISTENING）', () => {
  it('文件在场 + 两口 LISTENING → ready（readyPorts 回显实际口）', async () => {
    let netstatOut = BASE_NETSTAT
    const launcher = makeLauncher({ netstat: () => netstatOut, runtimePortsRead: () => RUNTIME_PORTS_DEV100 })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = READY_NETSTAT // spawn 后实例口就绪（时序结构性：选口在先、就绪在后）
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 5000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite + 100, api: BASES.api + 100 })
    expect(res.logFile).toBe(path.join(TEST_ROOT, 'runtime', 'start_dev_dev-100.log'))
  })

  it('消融：文件在场但口不 LISTENING → 不判 ready（超时；就绪判据非文件存在即真）', async () => {
    let clock = 0
    const launcher = makeLauncher({
      netstat: () => '',
      runtimePortsRead: () => RUNTIME_PORTS_DEV100,
      nowFn: () => clock,
      sleepFn: async (ms) => {
        clock += ms
      },
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('timeout')
    expect(res.error).toContain('超时')
  })

  it('消融：口 LISTENING 但 runtime_ports 文件缺席 → 不判 ready（超时；就绪判据非端口即真）', async () => {
    let clock = 0
    const launcher = makeLauncher({
      runtimePortsRead: () => null,
      nowFn: () => clock,
      sleepFn: async (ms) => {
        clock += ms
      },
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('timeout')
  })

  it('子进程退出（exit 非 0）→ failed（含退出码；不等超时）', async () => {
    let release: (() => void) | null = null
    const child = makeChild(4242)
    const launcher = makeLauncher({
      spawnChild: vi.fn(() => child.child),
      runtimePortsRead: () => null,
      sleepFn: () =>
        new Promise<void>((r) => {
          release = r
        })
    })
    launcher.spawnInstance({ mode: 'regular' })
    const p = launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 60_000 })
    await vi.waitFor(() => {
      expect(release).not.toBeNull()
    })
    child.fire('exit', 1)
    release!()
    const res = await p
    expect(res.status).toBe('failed')
    expect(res.error).toContain('exit=1')
  })

  it('消融：超时后 in-flight 清除 → 可重新 spawn（不死锁）', async () => {
    let clock = 0
    const spawnChild = spawnChildWith(4242)
    const launcher = makeLauncher({
      spawnChild,
      runtimePortsRead: () => null,
      nowFn: () => clock,
      sleepFn: async (ms) => {
        clock += ms
      },
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 1000 })
    expect(res.status).toBe('timeout')
    launcher.spawnInstance({ mode: 'regular' })
    expect(spawnChild).toHaveBeenCalledTimes(2)
  })
})

describe('F21-R8 收尾批 R8-1c：awaitReady 期望口兜底（entry=null 后置调用；tag/offset 推导）', () => {
  const SI_BASE = PORT_SPECTRUM.self_iteration.offset

  /** 演示实测形态：runtime_ports 已落盘但 api 按设计回填 null（demo §4 M7；不包含实际 api 口）。 */
  const RUNTIME_PORTS_API_NULL_DEV100 = JSON.stringify({
    instanceTag: 'dev-100',
    spectrumOffset: 100,
    ports: { vite: BASES.vite + 100, api: null, kernel: KERNEL_BASE, cdp: BASES.cdp + 100, bridge: BRIDGE_BASE }
  })
  const RUNTIME_PORTS_API_NULL_SI = JSON.stringify({
    instanceTag: `self-iteration-${SI_BASE}`,
    spectrumOffset: SI_BASE,
    ports: {
      vite: BASES.vite + SI_BASE,
      api: null,
      kernel: KERNEL_BASE + SI_BASE,
      cdp: BASES.cdp + SI_BASE,
      bridge: BRIDGE_BASE + SI_BASE
    }
  })

  /** 假钟 + 即时 sleep：deterministic 窗口（无真实等待/撞概率）。 */
  const fakeClock = () => {
    let clock = 0
    return {
      nowFn: () => clock,
      sleepFn: async (ms: number) => {
        clock += ms
      }
    }
  }

  it('dev-<offset>：entry=null + rp.api=null + 期望口 LISTENING → ready（期望口由 tag/offset 推导兜底）', async () => {
    const c = fakeClock()
    const launcher = makeLauncher({
      netstat: () => READY_NETSTAT,
      runtimePortsRead: () => RUNTIME_PORTS_API_NULL_DEV100,
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    // 关键：不调用 spawnInstance（entry=null——实例页/探针后置调用形态）
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite + 100, api: BASES.api + 100 })
  })

  it('self-iteration-<offset>：独占谱期望口兜底（对照回归：SI 段 20000 五口全偏移）', async () => {
    const c = fakeClock()
    const siNetstat = [
      `  TCP    127.0.0.1:${BASES.vite + SI_BASE}     0.0.0.0:0    LISTENING       111`,
      `  TCP    127.0.0.1:${BASES.api + SI_BASE}      0.0.0.0:0    LISTENING       222`
    ].join('\r\n')
    const launcher = makeLauncher({
      netstat: () => siNetstat,
      runtimePortsRead: () => RUNTIME_PORTS_API_NULL_SI,
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await launcher.awaitReady({ instanceTag: `self-iteration-${SI_BASE}`, timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite + SI_BASE, api: BASES.api + SI_BASE })
  })

  it('dev-default（基线 tag）→ 期望口 base 推导兜底', async () => {
    const c = fakeClock()
    const baseReadyNetstat = [
      `  TCP    127.0.0.1:${BASES.vite}      0.0.0.0:0              LISTENING       111`,
      `  TCP    127.0.0.1:${BASES.api}       0.0.0.0:0              LISTENING       222`
    ].join('\r\n')
    const launcher = makeLauncher({
      netstat: () => baseReadyNetstat,
      runtimePortsRead: () =>
        JSON.stringify({ instanceTag: 'dev-default', ports: { vite: BASES.vite, api: null, kernel: KERNEL_BASE } }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await launcher.awaitReady({ instanceTag: 'dev-default', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite, api: BASES.api })
  })

  it('消融：tag 不可解析（无兜底来源）+ rp.api=null → timeout（不伪造就绪）', async () => {
    const c = fakeClock()
    const launcher = makeLauncher({
      netstat: () => READY_NETSTAT,
      runtimePortsRead: () => RUNTIME_PORTS_API_NULL_DEV100,
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await launcher.awaitReady({ instanceTag: 'legacy-unknown-tag', timeoutMs: 3000 })
    expect(res.status).toBe('timeout')
  })
})

describe('F21-R8 R8-1c：previewSpawn.runningInstances（runtime_ports*.json × vite 口 LISTENING）', () => {
  const files: Record<string, string> = {
    'runtime_ports.json': JSON.stringify({ instanceTag: 'dev-default', ports: { vite: BASES.vite } }),
    'runtime_ports_dev-100.json': JSON.stringify({ instanceTag: 'dev-100', ports: { vite: BASES.vite + 100 } }),
    'runtime_ports_dev-200.json': JSON.stringify({ instanceTag: 'dev-200', ports: { vite: BASES.vite + 200 } }),
    // 死实例（文件残留、口不在监听）→ 不计入
    'runtime_ports_dev-999.json': JSON.stringify({ instanceTag: 'dev-999', ports: { vite: BASES.vite + 999 } }),
    'runtime_ports_dev-100.json.bak': '{"broken'
  }
  const netstat = [
    `  TCP    127.0.0.1:${BASES.vite}        0.0.0.0:0              LISTENING       1`,
    `  TCP    127.0.0.1:${BASES.vite + 100}  0.0.0.0:0              LISTENING       2`,
    `  TCP    127.0.0.1:${BASES.vite + 200}  0.0.0.0:0              LISTENING       3`
  ].join('\r\n')

  it('3 个存活实例（基线 + dev-100 + dev-200）；死实例文件与 .bak 垃圾不计入', () => {
    const launcher = makeLauncher({
      netstat: () => netstat,
      runtimePortsList: () => Object.keys(files),
      runtimePortsRead: (f) => files[basenameOf(f)] ?? null
    })
    const p = launcher.previewSpawn('regular')
    expect(p.runningInstances).toBe(3)
  })

  it('零实例（无文件）→ 0（不伪造）', () => {
    const launcher = makeLauncher({ runtimePortsList: () => [], runtimePortsRead: () => null })
    expect(launcher.previewSpawn('regular').runningInstances).toBe(0)
  })
})

describe('F21-R8 IPC：EurekaInstance_AwaitReady 通道注册 + 信封行为', () => {
  beforeEach(() => {
    vi.mocked(ipcMain.handle).mockClear()
  })

  const handlersOf = () => {
    const map = new Map<string, (...a: unknown[]) => unknown>()
    for (const [ch, h] of vi.mocked(ipcMain.handle).mock.calls as unknown as [string, (...a: unknown[]) => unknown][]) {
      map.set(ch, h)
    }
    return map
  }

  it('注册五通道（含 eureka-instance:await-ready），各一次', () => {
    makeLauncher().registerIpcHandlers()
    const map = handlersOf()
    // 器械自检：注册面存在（0 注册时下方行为断言无意义）
    expect(map.size).toBeGreaterThanOrEqual(5)
    for (const ch of [
      'eureka-instance:get-info',
      'eureka-instance:preview-spawn',
      'eureka-instance:spawn',
      'eureka-instance:read-seed',
      'eureka-instance:await-ready'
    ]) {
      expect(map.get(ch), `通道 ${ch} 应已注册`).toBeTypeOf('function')
    }
  })

  it('await-ready：成功信封 {success:true,data:{status}}（经 spawn + fixture 驱动）', async () => {
    let netstatOut = BASE_NETSTAT
    const launcher = makeLauncher({ netstat: () => netstatOut, runtimePortsRead: () => RUNTIME_PORTS_DEV100 })
    launcher.registerIpcHandlers()
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = READY_NETSTAT
    const h = handlersOf().get('eureka-instance:await-ready')!
    const res = (await h(undefined, { instanceTag: 'dev-100', timeoutMs: 5000 })) as {
      success: boolean
      data?: { status: string }
    }
    expect(res.success).toBe(true)
    expect(res.data!.status).toBe('ready')
  })

  it('spawn：in-flight 窗口内第二发 → 失败信封含 EUREKA_SPAWN_IN_PROGRESS（IPC 层不静默）', () => {
    const launcher = makeLauncher()
    launcher.registerIpcHandlers()
    const h = handlersOf().get('eureka-instance:spawn')!
    const r1 = h(undefined, { mode: 'regular' }) as { success: boolean }
    expect(r1.success).toBe(true)
    const r2 = h(undefined, { mode: 'regular' }) as { success: boolean; error?: string }
    expect(r2.success).toBe(false)
    expect(r2.error).toContain('EUREKA_SPAWN_IN_PROGRESS')
  })
})

describe('F21-R8 start_dev.py 契约：shared 模式 kernel 钉共享核口（U-4b/R8-2c 对齐；防实现漂移）', () => {
  it('shared 分支经 resolve_live_shared_kernel_port() 解析核口（不再钉旧字面）', async () => {
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const file = path.join(getProjectRoot(), 'start_dev.py')
    expect(realFs.existsSync(file), `start_dev.py 应存在于工程根（${file}）`).toBe(true)
    const src = realFs.readFileSync(file, 'utf-8')
    // 行为/调用断言：R8-2c 起 shared 核口走活真相源解析（dev-default runtime_ports +
    // 谱扫描 + base 兜底），语义仍为共享核钉 base。
    expect(src).toMatch(/resolve_live_shared_kernel_port/)
    // 反向断言：旧字面不得作为唯一实现回归（R8-2c 已由活解析取代）。
    expect(src).not.toMatch(/ports\['kernel'\]\s*=\s*_rp\.base_no_offset\('kernel'\)/)
  })
})
