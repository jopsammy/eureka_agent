/**
 * 2026-12-15 多开修复批（主进程叶）——
 *  A) prebuilt chatbox 就绪判定（start_dev_state.json 真相源 + 新鲜度闸门 + 旧判据零回归）
 *  B) config.ts userData 重定向（dev / self-iteration / 显式 EUREKA_DEV_USER_DATA，不改 dev-default 基线）
 *
 * 纪律（popper-sword-coding）：
 * - DI mock 不真拉进程/不读真 fs（spawnChild/netstat/runtimePortsRead/stateFileRead/nowFn/sleepFn 注入）；
 * - 假钟 + 即时 sleep 驱动 awaitReady 确定性窗口（无 sleep 撞概率）；
 * - 红先证：先对改前实现跑 RED（prebuilt ready / failed 快路径 / config env 重定向必败），再落修复跑 GREEN；
 * - 反事实：陈旧 state 不得判 ready；malformed/缺席回落旧判据；生产无 env 不 setPath。
 *
 * electron/ipcMain 由 tests/main.setup.ts 全局 mock；@logger 由 vitest alias 钉替身（AGENTS §4.9）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PORT_SPECTRUM } from '../../apiServer/portSpectrum'
import {
  EurekaInstanceLauncher,
  isStartDevStateFresh,
  parseStartDevState,
  START_DEV_STATE_FRESH_TOLERANCE_MS,
  type EurekaSpawnOptions
} from '../EurekaInstanceLauncher'

const SVCS = PORT_SPECTRUM.services
const BASES = { vite: SVCS.vite.base, cdp: SVCS.cdp.base, api: SVCS.api.base, kernel: SVCS.kernel.base } as const

const TEST_ROOT = 'D:/eureka_agent'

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

/** 基线占用 fixture（仅基线 vite 口——候选 offset=100 不受影响。 */
const BASE_NETSTAT = `  TCP    0.0.0.0:${BASES.vite}           0.0.0.0:0              LISTENING       1234`

/** prebuilt 现场形态：仅实例 api 口 LISTENING（无 vite dev server）。 */
const API_ONLY_NETSTAT = `  TCP    127.0.0.1:${BASES.api + 100}       0.0.0.0:0              LISTENING       222`

/** dev 就绪面 fixture：vite 5273 + api 23433 LISTENING。 */
const READY_NETSTAT = [
  `  TCP    127.0.0.1:${BASES.vite + 100}      0.0.0.0:0              LISTENING       111`,
  `  TCP    127.0.0.1:${BASES.api + 100}       0.0.0.0:0              LISTENING       222`
].join('\r\n')

/** prebuilt 现场形态：runtime_ports 仅 api（无 vite 字段）。 */
const RUNTIME_PORTS_API_ONLY_DEV100 = JSON.stringify({
  instanceTag: 'dev-100',
  spectrumOffset: 100,
  ports: { api: BASES.api + 100 }
})

const RUNTIME_PORTS_DEV100 = JSON.stringify({
  instanceTag: 'dev-100',
  spectrumOffset: 100,
  ports: {
    vite: BASES.vite + 100,
    api: BASES.api + 100,
    kernel: BASES.kernel,
    cdp: BASES.cdp + 100,
    bridge: SVCS.bridge.base
  }
})

const STATE_CHATBOX_READY = JSON.stringify({
  schema: 'eureka-start-dev-state/v1',
  tag: 'dev-100',
  offset: 100,
  status: 'ready',
  phase: 'chatbox_ready',
  error: null
})

const STATE_CHATBOX_DEGRADED = JSON.stringify({
  schema: 'eureka-start-dev-state/v1',
  tag: 'dev-100',
  offset: 100,
  status: 'degraded',
  phase: 'chatbox_ready',
  error: null
})

const STATE_FAILED = JSON.stringify({
  schema: 'eureka-start-dev-state/v1',
  tag: 'dev-100',
  offset: 100,
  status: 'failed',
  phase: 'chatbox_ready',
  error: 'renderer crashed'
})

const makeLauncher = (over: Partial<ConstructorParameters<typeof EurekaInstanceLauncher>[0]> = {}) =>
  new EurekaInstanceLauncher({
    netstat: () => BASE_NETSTAT,
    spawnChild: spawnChildWith(4242),
    projectRoot: () => TEST_ROOT,
    pythonCmd: () => 'python',
    ...over
  })

const fakeClock = (start = 0) => {
  let clock = start
  return {
    nowFn: () => clock,
    sleepFn: async (ms: number) => {
      clock += ms
    },
    advance: (ms: number) => {
      clock += ms
    }
  }
}

describe('prebuilt chatbox 就绪判定：start_dev_state.json 真相源（缺口 B）', () => {
  it('新鲜 chatbox_ready state + runtime_ports 仅 api + netstat 仅 api → ready（readyPorts=null）', async () => {
    let netstatOut = BASE_NETSTAT
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_API_ONLY_DEV100,
      stateFileRead: () => ({ raw: STATE_CHATBOX_READY, mtimeMs: 10_500 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = API_ONLY_NETSTAT
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toBeNull()
    expect(res.error).toBeNull()
  })

  it('degraded + chatbox_ready 亦判 ready（status ∈ {ready, degraded}）', async () => {
    let netstatOut = BASE_NETSTAT
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_API_ONLY_DEV100,
      stateFileRead: () => ({ raw: STATE_CHATBOX_DEGRADED, mtimeMs: 10_500 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = API_ONLY_NETSTAT
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toBeNull()
  })

  it('反事实：陈旧 state chatbox_ready（mtime < startedAt）→ 不得判 ready（timeout）', async () => {
    let netstatOut = BASE_NETSTAT
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_API_ONLY_DEV100,
      stateFileRead: () => ({ raw: STATE_CHATBOX_READY, mtimeMs: 5_000 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = API_ONLY_NETSTAT
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('timeout')
    expect(res.readyPorts).toBeNull()
  })

  it('新鲜 failed state → 立即 failed（含 phase 与 error 文案；waitedMs=0 不等超时）', async () => {
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      runtimePortsRead: () => null,
      stateFileRead: () => ({ raw: STATE_FAILED, mtimeMs: 10_500 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 60_000 })
    expect(res.status).toBe('failed')
    expect(res.error).toContain('chatbox_ready')
    expect(res.error).toContain('renderer crashed')
    expect(res.waitedMs).toBe(0)
  })

  it('陈旧 failed state 不触发快失败 → 回落既有判据 ready', async () => {
    let netstatOut = BASE_NETSTAT
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_DEV100,
      stateFileRead: () => ({ raw: STATE_FAILED, mtimeMs: 1_000 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = READY_NETSTAT
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite + 100, api: BASES.api + 100 })
  })

  it('malformed state → 回落既有 runtime_ports + vite/api LISTENING 判据 → ready', async () => {
    let netstatOut = BASE_NETSTAT
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_DEV100,
      stateFileRead: () => ({ raw: '{broken-json', mtimeMs: 10_500 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = READY_NETSTAT
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite + 100, api: BASES.api + 100 })
  })

  it('state 缺席（null）→ 回落既有判据 → ready（旧判据零回归）', async () => {
    let netstatOut = BASE_NETSTAT
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => netstatOut,
      runtimePortsRead: () => RUNTIME_PORTS_DEV100,
      stateFileRead: () => null,
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    launcher.spawnInstance({ mode: 'regular' })
    netstatOut = READY_NETSTAT
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ vite: BASES.vite + 100, api: BASES.api + 100 })
  })

  it('entry=null 后置调用 + state 在场 chatbox_ready → 采信（无起始时刻新鲜度闸门）', async () => {
    const c = fakeClock(10_000)
    const launcher = makeLauncher({
      netstat: () => API_ONLY_NETSTAT,
      runtimePortsRead: () => RUNTIME_PORTS_API_ONLY_DEV100,
      stateFileRead: () => ({ raw: STATE_CHATBOX_READY, mtimeMs: 12_345 }),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toBeNull()
  })
})

describe('start_dev_state 解析/新鲜度纯 helper truth table', () => {
  it('parseStartDevState：合法 ready / failed / 缺字段 / 损坏 / 非对象', () => {
    expect(parseStartDevState(STATE_CHATBOX_READY)).toEqual({
      status: 'ready',
      phase: 'chatbox_ready',
      error: null
    })
    expect(parseStartDevState(STATE_FAILED)).toEqual({
      status: 'failed',
      phase: 'chatbox_ready',
      error: 'renderer crashed'
    })
    expect(parseStartDevState(JSON.stringify({ status: 'failed' }))).toEqual({
      status: 'failed',
      phase: null,
      error: null
    })
    expect(parseStartDevState('{broken')).toBeNull()
    expect(parseStartDevState('[]')).toBeNull()
    expect(parseStartDevState('null')).toBeNull()
  })

  it('isStartDevStateFresh：边界（startedAt−tolerance）容差内接受、之外拒绝；entry=null 采信', () => {
    const tol = START_DEV_STATE_FRESH_TOLERANCE_MS
    expect(tol).toBe(2_000)
    expect(isStartDevStateFresh(0, null)).toBe(true)
    expect(isStartDevStateFresh(10_000, 10_000)).toBe(true)
    expect(isStartDevStateFresh(10_000 - tol, 10_000)).toBe(true)
    expect(isStartDevStateFresh(10_000 - tol - 1, 10_000)).toBe(false)
    expect(isStartDevStateFresh(5_000, 10_000)).toBe(false)
    expect(isStartDevStateFresh(Number.NaN, null)).toBe(false)
  })
})

describe('config.ts userData 重定向（缺口 A）', () => {
  let envSnapshot: NodeJS.ProcessEnv

  const CLEARED_ENV_KEYS = [
    'NODE_ENV',
    'EUREKA_DEV_USER_DATA',
    'EUREKA_SELF_ITERATION',
    'EUREKA_SELF_ITERATION_SUFFIX',
    'EUREKA_SPECTRUM_OFFSET',
    'EUREKA_INSTANCE_TAG',
    'EUREKA_PROJECT_ROOT',
    'EUREKA_KERNEL_CONFIG_PATH',
    'EUREKA_BRIDGE_ANCHORS_DIR',
    'XDG_DATA_HOME',
    'XDG_CACHE_HOME',
    'XDG_CONFIG_HOME',
    'XDG_STATE_HOME',
    'EUREKA_LEDGER_PATH',
    'EUREKA_SUBMISSION_LEDGER_PATH',
    'EUREKA_BRIDGE_LOG_DIR',
    'EUREKA_BRIDGE_STDERR_PATH',
    'EUREKA_BRIDGE_GUARDIAN_EVENTS'
  ]

  beforeEach(() => {
    envSnapshot = { ...process.env }
    for (const k of CLEARED_ENV_KEYS) delete process.env[k]
    vi.resetModules()
  })

  afterEach(() => {
    for (const k of Object.keys(process.env)) {
      if (!(k in envSnapshot)) delete process.env[k]
    }
    for (const [k, v] of Object.entries(envSnapshot)) {
      if (v !== undefined) process.env[k] = v
    }
    vi.resetModules()
  })

  const loadConfigWithElectron = async () => {
    const electron = await import('electron')
    const appMock = electron.app as unknown as {
      setPath: ReturnType<typeof vi.fn>
      getPath: ReturnType<typeof vi.fn>
    }
    appMock.setPath.mockClear()
    appMock.getPath.mockClear()
    await import('../../config')
    return appMock
  }

  it('production + 非 SI + 显式 EUREKA_DEV_USER_DATA → setPath 重定向到 env 值', async () => {
    process.env.NODE_ENV = 'production'
    process.env.EUREKA_DEV_USER_DATA = 'D:/spawn_fix_test/userData'
    const appMock = await loadConfigWithElectron()
    expect(appMock.setPath).toHaveBeenCalledWith('userData', 'D:/spawn_fix_test/userData')
  })

  it('反事实：production + 非 SI + 无 EUREKA_DEV_USER_DATA → 不 setPath（基线不迁移）', async () => {
    process.env.NODE_ENV = 'production'
    const appMock = await loadConfigWithElectron()
    expect(appMock.setPath).not.toHaveBeenCalled()
  })

  it('dev（NODE_ENV=development）→ 重定向保持（<userData>Dev）', async () => {
    process.env.NODE_ENV = 'development'
    const appMock = await loadConfigWithElectron()
    expect(appMock.setPath).toHaveBeenCalledWith('userData', '/mock/userDataDev')
  })

  it('self-iteration（production）→ 重定向保持（SI 数据落点 userData）', async () => {
    process.env.NODE_ENV = 'production'
    process.env.EUREKA_SELF_ITERATION = '1'
    process.env.EUREKA_PROJECT_ROOT = 'D:/eureka_agent'
    const appMock = await loadConfigWithElectron()
    expect(appMock.setPath).toHaveBeenCalledTimes(1)
    const target = appMock.setPath.mock.calls[0][1] as string
    expect(target).toContain('.eureka-self-iteration')
    expect(target).toContain('self-iteration-20000')
    expect(target.endsWith('userData')).toBe(true)
  })
})
