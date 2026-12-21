/**
 * 打包态多开（浅隔离 regular + 深隔离 self-iteration）——主进程 launcher 单测。
 *
 * 冻结契约：
 * - 打包态支持 mode='regular'（浅隔离）与 mode='self-iteration'（深隔离自迭代）；
 *   非法 mode / 无效 awaitReady tag 仍结构化拒绝（EUREKA_SPAWN_UNSUPPORTED_PACKAGED）。
 * - 打包路径绝不读取 <projectRoot>/test_reports/**、不 spawn start_dev.py / 系统 python；
 *   可执行 = execPath，新实例独立 child userData（<parentUserData>/instances/<tag>）。
 * - regular：共享核 / 共享桥 / provider / 共享锚点经 env 继承；父 per-instance 路径不泄漏。
 * - self-iteration：父 EUREKA_* / XDG_* 零泄漏；独占 kernel=23336+offset / bridge=8770+offset /
 *   api=23333+offset / hsg=8779+offset；child 专属数据面与 anchors；provider 留空由 bootstrap copy。
 */
import path from 'node:path'

import { ipcMain } from 'electron'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PORT_SPECTRUM } from '../../apiServer/portSpectrum'
import { applyTierThroughBridge } from '../EurekaModeControlService'
import {
  buildPackagedRegularSpawnEnv,
  buildPackagedSelfIterationSpawnEnv,
  computePackagedSelfIterationPorts,
  EurekaInstanceLauncher,
  EurekaSpawnError,
  packagedInstanceUserDataDir,
  packagedLogFilePath,
  packagedRuntimePortsPath,
  packagedSeedPath,
  parsePackagedRegularTag,
  parsePackagedSelfIterationTag,
  type EurekaSpawnOptions
} from '../EurekaInstanceLauncher'

const SVCS = PORT_SPECTRUM.services
const BASES = { vite: SVCS.vite.base, cdp: SVCS.cdp.base, api: SVCS.api.base, kernel: SVCS.kernel.base } as const
const BRIDGE_BASE = SVCS.bridge.base

const TEST_ROOT = 'C:/Users/u/Documents/EurekaProjects'
const PARENT_UD = 'C:/EurekaCache'
const EXE = 'C:/Program Files/EurekaAgent/EurekaAgent.exe'
const SHARED_KERNEL = 23336
const PACKAGED_KERNEL_BASE = 23336
const PACKAGED_HSG_BASE = 8779
const CHILD_UD = packagedInstanceUserDataDir(PARENT_UD, 'dev-100')
const CHILD_LOG = packagedLogFilePath(PARENT_UD, 'dev-100')
const CHILD_SEED = packagedSeedPath(PARENT_UD, 'dev-100')
const CHILD_PORTS = packagedRuntimePortsPath(PARENT_UD, 'dev-100')

const SI_OFFSET = PORT_SPECTRUM.self_iteration.offset
const SI_TAG = `self-iteration-${SI_OFFSET}`
const SI_CHILD_UD = packagedInstanceUserDataDir(PARENT_UD, SI_TAG)
const SI_CHILD_DATA = path.join(SI_CHILD_UD, 'eureka')
const SI_CHILD_LOG = packagedLogFilePath(PARENT_UD, SI_TAG)
const SI_CHILD_SEED = packagedSeedPath(PARENT_UD, SI_TAG)
const SI_CHILD_PORTS = packagedRuntimePortsPath(PARENT_UD, SI_TAG)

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

type PackagedHarnessOverrides = Partial<ConstructorParameters<typeof EurekaInstanceLauncher>[0]>

function makePackagedLauncher(over: PackagedHarnessOverrides = {}) {
  const spawnChild = vi.fn(
    (_exe: string, _args: string[], _opts: EurekaSpawnOptions) => makeChild(5555).child
  )
  const netstat = vi.fn(() => '')
  const runtimePortsRead = vi.fn((_file: string): string | null => null)
  const runtimePortsList = vi.fn(() => [] as string[])
  const stateFileRead = vi.fn(() => null)
  const packagedInstancesList = vi.fn((_parentUserData: string) => [] as string[])
  const packagedLogAppend = vi.fn()
  const seedWrite = vi.fn()
  const seedRead = vi.fn(() => null)
  const seedRemove = vi.fn(() => false)
  const launcher = new EurekaInstanceLauncher({
    isPackaged: () => true,
    spawnChild: spawnChild as any,
    netstat,
    runtimePortsRead,
    runtimePortsList,
    stateFileRead,
    packagedInstancesList,
    packagedLogAppend,
    userDataDir: () => PARENT_UD,
    projectRoot: () => TEST_ROOT,
    pythonCmd: () => 'python',
    execPath: () => EXE,
    sharedKernelPort: () => SHARED_KERNEL,
    seedOps: {
      read: seedRead,
      remove: seedRemove,
      writeSeed: seedWrite
    },
    ...over
  })
  return {
    launcher,
    spawnChild: spawnChild as unknown as ReturnType<typeof vi.fn>,
    netstat,
    runtimePortsRead,
    runtimePortsList,
    stateFileRead,
    packagedInstancesList,
    packagedLogAppend,
    seedWrite,
    seedRead,
    seedRemove
  }
}

function captureSpawnError(fn: () => unknown): EurekaSpawnError {
  try {
    fn()
  } catch (error) {
    expect(error).toBeInstanceOf(EurekaSpawnError)
    return error as EurekaSpawnError
  }
  throw new Error('expected EurekaSpawnError')
}

const savedEnv = new Map<string, string | undefined>()
function setEnv(key: string, value: string): void {
  if (!savedEnv.has(key)) savedEnv.set(key, process.env[key])
  process.env[key] = value
}

const PARENT_PACKAGED_ENV: Record<string, string> = {
  EUREKA_KERNEL_BACKEND: 'prokaryon',
  EUREKA_KERNEL_BASE_URL: `http://127.0.0.1:${SHARED_KERNEL}`,
  EUREKA_KERNEL_PORT: String(SHARED_KERNEL),
  EUREKA_KERNEL_PORT_SOURCE: 'lease',
  EUREKA_KERNEL_LEASE_PATH: 'C:/EurekaCache/eureka/kernel/kernel_instance.json',
  EUREKA_KERNEL_STANDALONE_GUARD_PATH: 'C:/EurekaCache/eureka/kernel/kernel_standalone_guard.json',
  EUREKA_KERNEL_LOCK_PATH: 'C:/EurekaCache/eureka/kernel/kernel.lock',
  EUREKA_KERNEL_LAUNCH_LOCK_PATH: 'C:/EurekaCache/eureka/kernel/kernel_launch.lock',
  EUREKA_KERNEL_RESET_FLAG_PATH: 'C:/EurekaCache/eureka/kernel/kernel_guard_reset.flag',
  EUREKA_KERNEL_EVENTS_PATH: 'C:/EurekaCache/eureka/kernel/kernel_guardian_events.log',
  EUREKA_KERNEL_BIRTH_DIR: 'C:/EurekaCache/eureka/kernel/birth',
  EUREKA_KERNEL_STDOUT_PATH: 'C:/EurekaCache/eureka/kernel/kernel_stdout.log',
  EUREKA_KERNEL_STDERR_PATH: 'C:/EurekaCache/eureka/kernel/kernel_stderr.log',
  EUREKA_KERNEL_GUARD_STDOUT_PATH: 'C:/EurekaCache/eureka/kernel/kernel_guardian_stdout.log',
  EUREKA_KERNEL_GUARD_STDERR_PATH: 'C:/EurekaCache/eureka/kernel/kernel_guardian_stderr.log',
  EUREKA_KERNEL_CONFIG_PATH: 'C:/EurekaCache/eureka/kernel/opencode-config/opencode/opencode.json',
  EUREKA_BRIDGE_SIDECAR_PATH: 'C:/EurekaCache/eureka/bridge/bridge_instance.json',
  EUREKA_BRIDGE_LOG_DIR: 'C:/EurekaCache/eureka/bridge/logs',
  EUREKA_BRIDGE_STDERR_PATH: 'C:/EurekaCache/eureka/bridge/logs/bridge_stderr.log',
  EUREKA_BRIDGE_GUARDIAN_EVENTS: 'C:/EurekaCache/eureka/bridge/bridge_guardian_events.log',
  EUREKA_BRIDGE_STANDALONE_GUARD_PATH: 'C:/EurekaCache/eureka/bridge/bridge_standalone_guard.json',
  EUREKA_BRIDGE_STANDALONE_EVENTS: 'C:/EurekaCache/eureka/bridge/bridge_standalone_events.log',
  EUREKA_BRIDGE_STANDALONE_STDOUT: 'C:/EurekaCache/eureka/bridge/bridge_standalone_stdout.log',
  EUREKA_BRIDGE_STANDALONE_STDERR: 'C:/EurekaCache/eureka/bridge/bridge_standalone_stderr.log',
  EUREKA_BRIDGE_PORT: String(BRIDGE_BASE),
  EUREKA_PROVIDER_CONTRACT: 'C:/EurekaCache/eureka/provider/provider_contract.json',
  EUREKA_PROVIDER_KEYS_PATH: 'C:/EurekaCache/eureka/provider/provider_keys.json',
  EUREKA_ANCHORS_STATE_DIR: 'D:/proj/.eureka/.anchors/state',
  EUREKA_ANCHOR_INDEX_DIR: 'C:/EurekaCache/eureka/anchor-index',
  EUREKA_B7_ANCHORS: 'D:/proj/.eureka/.anchors/state',
  EUREKA_MODE_TOKEN_PATH: 'C:/EurekaCache/eureka/mode/bridge_mode_token',
  EUREKA_MODE_STATE_PATH: 'C:/EurekaCache/eureka/mode/bridge_mode.json',
  EUREKA_MODE_AUDIT_PATH: 'C:/EurekaCache/eureka/mode/mode_switch.jsonl',
  EUREKA_USER_DATA_DIR: 'C:/EurekaCache',
  EUREKA_CACHE_DIR: 'C:/EurekaCache',
  EUREKA_RUNTIME_PORTS_FILE: 'C:/EurekaCache/eureka/runtime_ports.json',
  EUREKA_RUNTIME_EVENT_DIR: 'C:/EurekaCache/eureka/events',
  EUREKA_LEDGER_PATH: 'C:/EurekaCache/eureka/ledger/events.jsonl',
  EUREKA_SUBMISSION_LEDGER_PATH: 'C:/EurekaCache/eureka/ledger/submission_events.jsonl',
  EUREKA_TRUTH_DB: 'C:/EurekaCache/eureka/kernel/truth_eureka.db',
  EUREKA_TERMINAL_TXN_DB: 'C:/EurekaCache/eureka/kernel/terminal_txn.db',
  EUREKA_AGENTS_DB: 'C:/EurekaCache/Data/agents.db',
  EUREKA_DEV_USER_DATA: 'C:/EurekaCache/userData',
  EUREKA_F34_AGENTS_DB: 'C:/EurekaCache/Data/agents.db',
  EUREKA_HSG_DATA_DIR: 'C:/EurekaCache/eureka/hsg',
  EUREKA_CUI_DATA_DIR: 'C:/EurekaCache/eureka/cui',
  EUREKA_TARGET: 'full',
  EUREKA_RENDERER: 'dev',
  EUREKA_MADOKA_ENABLED: '1',
  XDG_DATA_HOME: 'C:/EurekaCache/opencode-data',
  XDG_CACHE_HOME: 'C:/EurekaCache/opencode-cache',
  XDG_CONFIG_HOME: 'C:/EurekaCache/opencode-config',
  XDG_STATE_HOME: 'C:/EurekaCache/opencode-state',
  TEST_KEEP_ME: 'keep-me'
}

beforeEach(() => {
  vi.mocked(ipcMain.handle).mockClear()
})

afterEach(() => {
  for (const key of savedEnv.keys()) {
    const original = savedEnv.get(key)
    if (original === undefined) delete process.env[key]
    else process.env[key] = original
  }
  savedEnv.clear()
})

describe('打包态纯函数：路径 / tag / env', () => {
  it('child userData / seed / runtime_ports / log 路径均落 <parentUserData>/instances/<tag>', () => {
    expect(packagedInstanceUserDataDir(PARENT_UD, 'dev-100')).toBe(path.join(PARENT_UD, 'instances', 'dev-100'))
    expect(packagedSeedPath(PARENT_UD, 'dev-100')).toBe(
      path.join(PARENT_UD, 'instances', 'dev-100', 'eureka_config_seed.json')
    )
    expect(packagedRuntimePortsPath(PARENT_UD, 'dev-100')).toBe(
      path.join(PARENT_UD, 'instances', 'dev-100', 'eureka', 'runtime_ports.json')
    )
    expect(packagedLogFilePath(PARENT_UD, 'dev-100')).toBe(
      path.join(PARENT_UD, 'instances', 'dev-100', 'instance_launch.log')
    )
  })

  it('parsePackagedRegularTag 仅接受 dev-<offset> 且 offset>0', () => {
    expect(parsePackagedRegularTag('dev-100')).toBe(100)
    expect(parsePackagedRegularTag('dev-2000')).toBe(2000)
    expect(parsePackagedRegularTag('dev-0')).toBeNull()
    expect(parsePackagedRegularTag('dev-default')).toBeNull()
    expect(parsePackagedRegularTag('self-iteration-20000')).toBeNull()
    expect(parsePackagedRegularTag('dev-abc')).toBeNull()
  })

  it('parsePackagedSelfIterationTag 仅接受 self-iteration-<offset> 且 offset≥20000', () => {
    expect(parsePackagedSelfIterationTag('self-20000')).toBeNull()
    expect(parsePackagedSelfIterationTag('self-iteration-20000')).toBe(20000)
    expect(parsePackagedSelfIterationTag('self-iteration-20100')).toBe(20100)
    expect(parsePackagedSelfIterationTag('self-iteration-19900')).toBeNull()
    expect(parsePackagedSelfIterationTag('self-iteration-0')).toBeNull()
    expect(parsePackagedSelfIterationTag('dev-100')).toBeNull()
    expect(parsePackagedSelfIterationTag('dev-default')).toBeNull()
  })

  it('computePackagedSelfIterationPorts：api=23333+offset / kernel=23336+offset / bridge=8770+offset 独占', () => {
    const ports = computePackagedSelfIterationPorts(SI_OFFSET)
    expect(ports.api).toBe(BASES.api + SI_OFFSET)
    expect(ports.kernel).toBe(PACKAGED_KERNEL_BASE + SI_OFFSET)
    expect(ports.kernel).not.toBe(BASES.kernel + SI_OFFSET)
    expect(ports.bridge).toBe(BRIDGE_BASE + SI_OFFSET)
    expect(ports.bridge).not.toBe(BRIDGE_BASE)
    expect(ports.bridgeShared).toBe(false)
  })

  it('buildPackagedRegularSpawnEnv：child 独立环境 + 共享核桥/provider/anchors 恢复 + 父实例态零泄漏', () => {
    const env = buildPackagedRegularSpawnEnv({
      offset: 100,
      tag: 'dev-100',
      projectRoot: TEST_ROOT,
      parentUserData: PARENT_UD,
      parentEnv: { ...PARENT_PACKAGED_ENV },
      sharedKernelPort: SHARED_KERNEL,
      bridgePort: BRIDGE_BASE
    })
    expect(env.EUREKA_CACHE_DIR).toBe(CHILD_UD)
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe('100')
    expect(env.EUREKA_INSTANCE_TAG).toBe('dev-100')
    expect(env.EUREKA_API_PORT).toBe(String(BASES.api + 100))
    expect(env.EUREKA_IS_PACKAGED).toBe('1')
    expect(env.EUREKA_USER_DATA_DIR).toBeUndefined()
    expect(env.TEST_KEEP_ME).toBe('keep-me')

    for (const key of [
      'EUREKA_KERNEL_BACKEND',
      'EUREKA_KERNEL_BASE_URL',
      'EUREKA_KERNEL_PORT',
      'EUREKA_KERNEL_PORT_SOURCE',
      'EUREKA_KERNEL_LEASE_PATH',
      'EUREKA_KERNEL_STANDALONE_GUARD_PATH',
      'EUREKA_KERNEL_LOCK_PATH',
      'EUREKA_KERNEL_LAUNCH_LOCK_PATH',
      'EUREKA_KERNEL_RESET_FLAG_PATH',
      'EUREKA_KERNEL_EVENTS_PATH',
      'EUREKA_KERNEL_BIRTH_DIR',
      'EUREKA_KERNEL_STDOUT_PATH',
      'EUREKA_KERNEL_STDERR_PATH',
      'EUREKA_KERNEL_GUARD_STDOUT_PATH',
      'EUREKA_KERNEL_GUARD_STDERR_PATH',
      'EUREKA_KERNEL_CONFIG_PATH',
      'EUREKA_BRIDGE_SIDECAR_PATH',
      'EUREKA_BRIDGE_LOG_DIR',
      'EUREKA_BRIDGE_STDERR_PATH',
      'EUREKA_BRIDGE_GUARDIAN_EVENTS',
      'EUREKA_BRIDGE_STANDALONE_GUARD_PATH',
      'EUREKA_BRIDGE_STANDALONE_EVENTS',
      'EUREKA_BRIDGE_STANDALONE_STDOUT',
      'EUREKA_BRIDGE_STANDALONE_STDERR',
      'EUREKA_PROVIDER_CONTRACT',
      'EUREKA_PROVIDER_KEYS_PATH',
      'EUREKA_ANCHORS_STATE_DIR',
      'EUREKA_ANCHOR_INDEX_DIR',
      'EUREKA_B7_ANCHORS',
      'EUREKA_MODE_TOKEN_PATH',
      'EUREKA_MODE_STATE_PATH',
      'EUREKA_MODE_AUDIT_PATH'
    ] as const) {
      expect(env[key], `${key} 应恢复父共享面`).toBe(PARENT_PACKAGED_ENV[key])
    }
    expect(env.EUREKA_BRIDGE_HOST).toBe('127.0.0.1')
    expect(env.EUREKA_BRIDGE_PORT).toBe(String(BRIDGE_BASE))
    expect(env.EUREKA_BRIDGE_BASE_URL).toBe(`http://127.0.0.1:${BRIDGE_BASE}`)

    for (const key of [
      'EUREKA_RUNTIME_PORTS_FILE',
      'EUREKA_RUNTIME_EVENT_DIR',
      'EUREKA_LEDGER_PATH',
      'EUREKA_SUBMISSION_LEDGER_PATH',
      'EUREKA_TRUTH_DB',
      'EUREKA_TERMINAL_TXN_DB',
      'EUREKA_AGENTS_DB',
      'EUREKA_DEV_USER_DATA',
      'EUREKA_F34_AGENTS_DB',
      'EUREKA_HSG_DATA_DIR',
      'EUREKA_CUI_DATA_DIR',
      'EUREKA_TARGET',
      'EUREKA_RENDERER',
      'EUREKA_MADOKA_ENABLED',
      'XDG_DATA_HOME',
      'XDG_CACHE_HOME',
      'XDG_CONFIG_HOME',
      'XDG_STATE_HOME'
    ] as const) {
      expect(env[key], `${key} 属父实例/隔离面，不得泄漏`).toBeUndefined()
    }
  })

  it('buildPackagedRegularSpawnEnv：父缺 mode 路径 env 时 fallback 仍指向父共享数据面（不落 child userData）', () => {
    const parentEnv = { ...PARENT_PACKAGED_ENV }
    delete (parentEnv as Record<string, string | undefined>).EUREKA_MODE_TOKEN_PATH
    delete (parentEnv as Record<string, string | undefined>).EUREKA_MODE_STATE_PATH
    delete (parentEnv as Record<string, string | undefined>).EUREKA_MODE_AUDIT_PATH
    const env = buildPackagedRegularSpawnEnv({
      offset: 100,
      tag: 'dev-100',
      projectRoot: TEST_ROOT,
      parentUserData: PARENT_UD,
      parentEnv,
      sharedKernelPort: SHARED_KERNEL,
      bridgePort: BRIDGE_BASE
    })
    const parentDataBase = path.join(PARENT_UD, 'eureka')
    expect(env.EUREKA_MODE_TOKEN_PATH).toBe(path.join(parentDataBase, 'mode', 'bridge_mode_token'))
    expect(env.EUREKA_MODE_STATE_PATH).toBe(path.join(parentDataBase, 'mode', 'bridge_mode.json'))
    expect(env.EUREKA_MODE_AUDIT_PATH).toBe(path.join(parentDataBase, 'mode', 'mode_switch.jsonl'))
    for (const key of ['EUREKA_MODE_TOKEN_PATH', 'EUREKA_MODE_STATE_PATH', 'EUREKA_MODE_AUDIT_PATH'] as const) {
      expect(env[key], `${key} 不得落到 child userData`).not.toContain('/instances/')
    }
  })

  it('打包 regular 子实例用父共享令牌 applyTierThroughBridge 成功（mock fetch，不真启应用）', async () => {
    const env = buildPackagedRegularSpawnEnv({
      offset: 100,
      tag: 'dev-100',
      projectRoot: TEST_ROOT,
      parentUserData: PARENT_UD,
      parentEnv: { ...PARENT_PACKAGED_ENV },
      sharedKernelPort: SHARED_KERNEL,
      bridgePort: BRIDGE_BASE
    })
    const sharedTokenPath = env.EUREKA_MODE_TOKEN_PATH ?? ''
    expect(sharedTokenPath).toBe(PARENT_PACKAGED_ENV.EUREKA_MODE_TOKEN_PATH)
    expect(sharedTokenPath).not.toBe('')
    setEnv('EUREKA_MODE_TOKEN_PATH', sharedTokenPath)

    const fetchImpl = vi.fn(async () => ({
      ok: true,
      status: 200,
      json: async () => ({ data: { mode: '指挥档', default_reply: 'allow' } })
    })) as unknown as typeof fetch
    const data = await applyTierThroughBridge('command', {
      baseUrl: 'http://127.0.0.1:8770',
      fetchImpl,
      readFile: (file: string) => (file === sharedTokenPath ? 'shared-bridge-token' : '')
    })
    expect(data.default_reply).toBe('allow')
    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0] as [string, { method: string; headers: Record<string, string>; body: string }]
    expect(url).toBe('http://127.0.0.1:8770/api/governance/mode')
    expect(init.method).toBe('POST')
    expect(init.headers['X-Eureka-Mode-Token']).toBe('shared-bridge-token')
    expect(JSON.parse(init.body)).toEqual({ mode: 'command' })
  })

  it('buildPackagedRegularSpawnEnv：父缺 kernel/bridge 口时用 sharedKernelPort/bridge fallback 兜底', () => {
    const env = buildPackagedRegularSpawnEnv({
      offset: 200,
      tag: 'dev-200',
      projectRoot: TEST_ROOT,
      parentUserData: PARENT_UD,
      parentEnv: {},
      sharedKernelPort: 23399,
      bridgePort: 8771
    })
    expect(env.EUREKA_KERNEL_BACKEND).toBe('prokaryon')
    expect(env.EUREKA_KERNEL_PORT).toBe('23399')
    expect(env.EUREKA_KERNEL_BASE_URL).toBe('http://127.0.0.1:23399')
    expect(env.EUREKA_BRIDGE_HOST).toBe('127.0.0.1')
    expect(env.EUREKA_BRIDGE_PORT).toBe('8771')
    expect(env.EUREKA_BRIDGE_BASE_URL).toBe('http://127.0.0.1:8771')
    expect(env.EUREKA_API_PORT).toBe(String(BASES.api + 200))
    expect(env.EUREKA_PROVIDER_KEYS_PATH).toBe(
      path.join(PARENT_UD, 'eureka', 'provider', 'provider_keys.json')
    )
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(path.join(TEST_ROOT, '.eureka', '.anchors', 'state'))
  })

  it('buildPackagedSelfIterationSpawnEnv：父 EUREKA_*/XDG_* 零泄漏 + 独占五口 + child 专属数据面/anchors + provider 留空', () => {
    const env = buildPackagedSelfIterationSpawnEnv({
      offset: SI_OFFSET,
      tag: SI_TAG,
      projectRoot: TEST_ROOT,
      parentUserData: PARENT_UD,
      parentEnv: { ...PARENT_PACKAGED_ENV }
    })
    const kernelPort = PACKAGED_KERNEL_BASE + SI_OFFSET
    const bridgePort = BRIDGE_BASE + SI_OFFSET

    expect(env.EUREKA_CACHE_DIR).toBe(SI_CHILD_UD)
    expect(env.EUREKA_USER_DATA_DIR).toBe(SI_CHILD_UD)
    expect(env.EUREKA_DEV_USER_DATA).toBe(SI_CHILD_UD)
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe(String(SI_OFFSET))
    expect(env.EUREKA_INSTANCE_TAG).toBe(SI_TAG)
    expect(env.EUREKA_API_PORT).toBe(String(BASES.api + SI_OFFSET))
    expect(env.EUREKA_IS_PACKAGED).toBe('1')
    expect(env.EUREKA_SELF_ITERATION).toBe('1')
    expect(env.EUREKA_ISOLATION).toBe('full')
    expect(env.EUREKA_KERNEL_BACKEND).toBe('prokaryon')
    expect(env.EUREKA_PROKARYON_PORT).toBe(String(kernelPort))
    expect(env.EUREKA_KERNEL_PORT).toBe(String(kernelPort))
    expect(env.EUREKA_KERNEL_BASE_URL).toBe(`http://127.0.0.1:${kernelPort}`)
    expect(env.EUREKA_BRIDGE_HOST).toBe('127.0.0.1')
    expect(env.EUREKA_BRIDGE_PORT).toBe(String(bridgePort))
    expect(env.EUREKA_BRIDGE_BASE_URL).toBe(`http://127.0.0.1:${bridgePort}`)
    expect(env.EUREKA_BRIDGE_BIND_MODE).toBe('strict')
    expect(env.EUREKA_HSG_PORT).toBe(String(PACKAGED_HSG_BASE + SI_OFFSET))
    expect(env.EUREKA_MADOKA_ENABLED).toBe('1')
    expect(env.TEST_KEEP_ME).toBe('keep-me')

    expect(env.XDG_DATA_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-data'))
    expect(env.XDG_CACHE_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-cache'))
    expect(env.XDG_CONFIG_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-config'))
    expect(env.XDG_STATE_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-state'))
    expect(env.EUREKA_KERNEL_CONFIG_PATH).toBe(
      path.join(SI_CHILD_DATA, 'opencode-config', 'opencode', 'opencode.json')
    )

    const anchorsDir = path.join(SI_CHILD_DATA, 'anchors')
    expect(env.EUREKA_BRIDGE_ANCHORS_DIR).toBe(anchorsDir)
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(anchorsDir)
    expect(env.EUREKA_B7_ANCHORS).toBe(anchorsDir)

    expect(env.EUREKA_LEDGER_PATH).toBe(path.join(SI_CHILD_DATA, 'ledger', 'events.jsonl'))
    expect(env.EUREKA_SUBMISSION_LEDGER_PATH).toBe(path.join(SI_CHILD_DATA, 'ledger', 'submission_events.jsonl'))
    expect(env.EUREKA_BRIDGE_LOG_DIR).toBe(path.join(SI_CHILD_DATA, 'bridge', 'logs'))
    expect(env.EUREKA_BRIDGE_STDERR_PATH).toBe(path.join(SI_CHILD_DATA, 'bridge', 'logs', 'bridge_stderr.log'))
    expect(env.EUREKA_BRIDGE_GUARDIAN_EVENTS).toBe(
      path.join(SI_CHILD_DATA, 'bridge', 'bridge_guardian_events.log')
    )
    expect(env.EUREKA_RUNTIME_PORTS_FILE).toBe(SI_CHILD_PORTS)
    expect(env.EUREKA_KERNEL_LEASE_PATH).toBe(path.join(SI_CHILD_DATA, 'kernel', 'kernel_instance.json'))
    expect(env.EUREKA_TRUTH_DB).toBe(path.join(SI_CHILD_DATA, 'kernel', 'truth_eureka.db'))
    expect(env.EUREKA_CUI_DATA_DIR).toBe(path.join(SI_CHILD_DATA, 'cui'))
    expect(env.EUREKA_HSG_DATA_DIR).toBe(path.join(SI_CHILD_DATA, 'hsg'))

    expect(env.EUREKA_PROVIDER_CONTRACT).toBeUndefined()
    expect(env.EUREKA_PROVIDER_KEYS_PATH).toBeUndefined()

    // 深隔离 self-iteration 保持 child 自有 mode 路径（不被 regular 共享修复污染）。
    expect(env.EUREKA_MODE_TOKEN_PATH).toBe(path.join(SI_CHILD_DATA, 'mode', 'bridge_mode_token'))
    expect(env.EUREKA_MODE_STATE_PATH).toBe(path.join(SI_CHILD_DATA, 'mode', 'bridge_mode.json'))
    expect(env.EUREKA_MODE_AUDIT_PATH).toBe(path.join(SI_CHILD_DATA, 'mode', 'mode_switch.jsonl'))
    expect(env.EUREKA_MODE_TOKEN_PATH).not.toBe(PARENT_PACKAGED_ENV.EUREKA_MODE_TOKEN_PATH)
    expect(env.EUREKA_MODE_STATE_PATH).not.toBe(PARENT_PACKAGED_ENV.EUREKA_MODE_STATE_PATH)
    expect(env.EUREKA_MODE_AUDIT_PATH).not.toBe(PARENT_PACKAGED_ENV.EUREKA_MODE_AUDIT_PATH)

    for (const [key, parentValue] of Object.entries(PARENT_PACKAGED_ENV)) {
      if (!key.startsWith('EUREKA_') && !key.startsWith('XDG_')) continue
      if (!parentValue.includes('C:/EurekaCache') && !parentValue.includes('D:/proj')) continue
      expect(env[key], `${key} 不得继承父路径值`).not.toBe(parentValue)
    }
    for (const value of Object.values(env)) {
      if (typeof value !== 'string') continue
      expect(value, '父工程根/父数据面不得泄漏').not.toContain('D:/proj')
      expect(value, '父 eureka 数据面不得泄漏').not.toContain('C:/EurekaCache/eureka')
    }
  })
})

describe('打包态 previewSpawn（regular 允许；不读 test_reports）', () => {
  it('regular → dev-100 预览：api 偏移 / 共享核 / 共享桥 / child 日志 / packaged；运行实例计数走 child runtime_ports + 基线 1', () => {
    const h = makePackagedLauncher()
    h.netstat.mockReturnValue(`  TCP    127.0.0.1:${BASES.api + 200}   0.0.0.0:0   LISTENING   42`)
    h.packagedInstancesList.mockReturnValue(['dev-200'])
    h.runtimePortsRead.mockImplementation((file: string) =>
      file === packagedRuntimePortsPath(PARENT_UD, 'dev-200')
        ? JSON.stringify({ ports: { api: BASES.api + 200 } })
        : null
    )
    const preview = h.launcher.previewSpawn('regular')
    expect(preview.mode).toBe('regular')
    expect(preview.offset).toBe(100)
    expect(preview.instanceTag).toBe('dev-100')
    expect(preview.ports.vite).toBe(BASES.vite + 100)
    expect(preview.ports.cdp).toBe(BASES.cdp + 100)
    expect(preview.ports.api).toBe(BASES.api + 100)
    expect(preview.ports.kernel).toBe(SHARED_KERNEL)
    expect(preview.ports.bridge).toBe(BRIDGE_BASE)
    expect(preview.ports.bridgeShared).toBe(true)
    expect(preview.logFile).toBe(CHILD_LOG)
    expect(preview.pythonCmd).toBe(EXE)
    expect(preview.packaged).toBe(true)
    expect(preview.runningInstances).toBe(2)
    expect(h.packagedInstancesList).toHaveBeenCalledWith(PARENT_UD)
    expect(h.runtimePortsRead).toHaveBeenCalledWith(packagedRuntimePortsPath(PARENT_UD, 'dev-200'))
    expect(h.runtimePortsList).not.toHaveBeenCalled()
    expect(h.stateFileRead).not.toHaveBeenCalled()
    expect(h.spawnChild).not.toHaveBeenCalled()
  })

  it('self-iteration → 深隔离预览：tag self-iteration-20000 / 独占端口 / child 日志 / packaged；不读 test_reports', () => {
    const h = makePackagedLauncher()
    const preview = h.launcher.previewSpawn('self-iteration')
    expect(preview.mode).toBe('self-iteration')
    expect(preview.offset).toBe(SI_OFFSET)
    expect(preview.instanceTag).toBe(SI_TAG)
    expect(preview.ports.api).toBe(BASES.api + SI_OFFSET)
    expect(preview.ports.kernel).toBe(PACKAGED_KERNEL_BASE + SI_OFFSET)
    expect(preview.ports.bridge).toBe(BRIDGE_BASE + SI_OFFSET)
    expect(preview.ports.bridgeShared).toBe(false)
    expect(preview.logFile).toBe(SI_CHILD_LOG)
    expect(preview.pythonCmd).toBe(EXE)
    expect(preview.packaged).toBe(true)
    expect(preview.runningInstances).toBe(1)
    expect(h.runtimePortsList).not.toHaveBeenCalled()
    expect(h.stateFileRead).not.toHaveBeenCalled()
    expect(h.spawnChild).not.toHaveBeenCalled()
  })

  it('槽位冲突检测：占用打包实际核口 23336+20000 → 跳过 20000 选 20100（tag/ports 一致）', () => {
    const h = makePackagedLauncher()
    h.netstat.mockReturnValue(
      `  TCP    127.0.0.1:${PACKAGED_KERNEL_BASE + SI_OFFSET}   0.0.0.0:0   LISTENING   42`
    )
    const preview = h.launcher.previewSpawn('self-iteration')
    const nextOffset = SI_OFFSET + 100
    expect(preview.offset).toBe(nextOffset)
    expect(preview.instanceTag).toBe(`self-iteration-${nextOffset}`)
    expect(preview.ports.kernel).toBe(PACKAGED_KERNEL_BASE + nextOffset)
    expect(preview.ports.api).toBe(BASES.api + nextOffset)
    expect(preview.ports.bridge).toBe(BRIDGE_BASE + nextOffset)
    expect(preview.ports.bridgeShared).toBe(false)
    expect(h.runtimePortsList).not.toHaveBeenCalled()
    expect(h.stateFileRead).not.toHaveBeenCalled()
  })

  it('槽位冲突检测：dev 旧核口 4096+20000 被占不阻断打包 SI（实际核口 23336+20000 空闲）仍选 20000', () => {
    const h = makePackagedLauncher()
    h.netstat.mockReturnValue(`  TCP    127.0.0.1:${BASES.kernel + SI_OFFSET}   0.0.0.0:0   LISTENING   42`)
    const preview = h.launcher.previewSpawn('self-iteration')
    expect(preview.offset).toBe(SI_OFFSET)
    expect(preview.ports.kernel).toBe(PACKAGED_KERNEL_BASE + SI_OFFSET)
  })

  it('regular 行为不变：占用 23336+20000 不影响 regular 选 100', () => {
    const h = makePackagedLauncher()
    h.netstat.mockReturnValue(
      `  TCP    127.0.0.1:${PACKAGED_KERNEL_BASE + SI_OFFSET}   0.0.0.0:0   LISTENING   42`
    )
    const preview = h.launcher.previewSpawn('regular')
    expect(preview.offset).toBe(100)
    expect(preview.instanceTag).toBe('dev-100')
  })
})

describe('打包态 spawnInstance（regular）', () => {
  it('spawn execPath [] + 隔离 env + seed 落 child userData + 日志追加；不读 test_reports', () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const h = makePackagedLauncher()
    const seed = { schemaVersion: 1, llm: { providers: [{ id: 'p1' }] } }
    const result = h.launcher.spawnInstance({ mode: 'regular', seed })

    expect(h.spawnChild).toHaveBeenCalledTimes(1)
    const [cmd, args, opts] = h.spawnChild.mock.calls[0] as [string, string[], EurekaSpawnOptions]
    expect(cmd).toBe(EXE)
    expect(args).toEqual([])
    expect(opts.cwd).toBe(TEST_ROOT)
    expect(opts.windowsHide).toBe(true)
    expect(opts.detached).toBe(true)
    expect(opts.stdio).toBe('ignore')

    const env = opts.env
    expect(env.EUREKA_CACHE_DIR).toBe(CHILD_UD)
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe('100')
    expect(env.EUREKA_INSTANCE_TAG).toBe('dev-100')
    expect(env.EUREKA_API_PORT).toBe(String(BASES.api + 100))
    expect(env.EUREKA_IS_PACKAGED).toBe('1')
    expect(env.EUREKA_KERNEL_PORT).toBe(String(SHARED_KERNEL))
    expect(env.EUREKA_KERNEL_BASE_URL).toBe(`http://127.0.0.1:${SHARED_KERNEL}`)
    expect(env.EUREKA_KERNEL_LEASE_PATH).toBe(PARENT_PACKAGED_ENV.EUREKA_KERNEL_LEASE_PATH)
    expect(env.EUREKA_BRIDGE_SIDECAR_PATH).toBe(PARENT_PACKAGED_ENV.EUREKA_BRIDGE_SIDECAR_PATH)
    expect(env.EUREKA_BRIDGE_LOG_DIR).toBe(PARENT_PACKAGED_ENV.EUREKA_BRIDGE_LOG_DIR)
    expect(env.EUREKA_BRIDGE_PORT).toBe(String(BRIDGE_BASE))
    expect(env.EUREKA_BRIDGE_BASE_URL).toBe(`http://127.0.0.1:${BRIDGE_BASE}`)
    expect(env.EUREKA_PROVIDER_CONTRACT).toBe(PARENT_PACKAGED_ENV.EUREKA_PROVIDER_CONTRACT)
    expect(env.EUREKA_PROVIDER_KEYS_PATH).toBe(PARENT_PACKAGED_ENV.EUREKA_PROVIDER_KEYS_PATH)
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(PARENT_PACKAGED_ENV.EUREKA_ANCHORS_STATE_DIR)
    expect(env.EUREKA_USER_DATA_DIR).toBeUndefined()
    expect(env.EUREKA_RUNTIME_PORTS_FILE).toBeUndefined()
    expect(env.EUREKA_RUNTIME_EVENT_DIR).toBeUndefined()
    expect(env.EUREKA_TRUTH_DB).toBeUndefined()
    expect(env.EUREKA_AGENTS_DB).toBeUndefined()
    expect(env.EUREKA_LEDGER_PATH).toBeUndefined()
    expect(env.EUREKA_SUBMISSION_LEDGER_PATH).toBeUndefined()
    expect(env.EUREKA_TERMINAL_TXN_DB).toBeUndefined()
    expect(env.EUREKA_DEV_USER_DATA).toBeUndefined()
    expect(env.EUREKA_F34_AGENTS_DB).toBeUndefined()
    expect(env.EUREKA_HSG_DATA_DIR).toBeUndefined()
    expect(env.EUREKA_CUI_DATA_DIR).toBeUndefined()
    expect(env.XDG_CONFIG_HOME).toBeUndefined()
    expect(env.TEST_KEEP_ME).toBe('keep-me')

    expect(h.seedWrite).toHaveBeenCalledWith(CHILD_SEED, JSON.stringify(seed))
    expect(result.seedFile).toBe(CHILD_SEED)
    expect(result.packaged).toBe(true)
    expect(result.instanceTag).toBe('dev-100')
    expect(result.logFile).toBe(CHILD_LOG)
    expect(result.pythonCmd).toBe(EXE)
    expect(result.pid).toBe(5555)
    expect(result.ports.kernel).toBe(SHARED_KERNEL)
    expect(result.ports.api).toBe(BASES.api + 100)
    expect(h.packagedLogAppend).toHaveBeenCalledTimes(1)
    expect(h.packagedLogAppend.mock.calls[0][0]).toBe(CHILD_LOG)
    expect(String(h.packagedLogAppend.mock.calls[0][1])).toContain('dev-100')
    expect(h.runtimePortsList).not.toHaveBeenCalled()
    expect(h.stateFileRead).not.toHaveBeenCalled()
  })

  it('self-iteration spawn 成功：execPath [] + 深隔离 env（独占口/child 路径/零父泄漏）+ seed 落 child userData + 日志追加', () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const h = makePackagedLauncher()
    const seed = { schemaVersion: 1, llm: { providers: [{ id: 'p1' }] } }
    const result = h.launcher.spawnInstance({ mode: 'self-iteration', seed })

    expect(h.spawnChild).toHaveBeenCalledTimes(1)
    const [cmd, args, opts] = h.spawnChild.mock.calls[0] as [string, string[], EurekaSpawnOptions]
    expect(cmd).toBe(EXE)
    expect(args).toEqual([])
    expect(opts.cwd).toBe(TEST_ROOT)
    expect(opts.windowsHide).toBe(true)
    expect(opts.detached).toBe(true)
    expect(opts.stdio).toBe('ignore')

    const env = opts.env
    const kernelPort = PACKAGED_KERNEL_BASE + SI_OFFSET
    const bridgePort = BRIDGE_BASE + SI_OFFSET
    expect(env.EUREKA_CACHE_DIR).toBe(SI_CHILD_UD)
    expect(env.EUREKA_USER_DATA_DIR).toBe(SI_CHILD_UD)
    expect(env.EUREKA_DEV_USER_DATA).toBe(SI_CHILD_UD)
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe(String(SI_OFFSET))
    expect(env.EUREKA_INSTANCE_TAG).toBe(SI_TAG)
    expect(env.EUREKA_API_PORT).toBe(String(BASES.api + SI_OFFSET))
    expect(env.EUREKA_IS_PACKAGED).toBe('1')
    expect(env.EUREKA_SELF_ITERATION).toBe('1')
    expect(env.EUREKA_ISOLATION).toBe('full')
    expect(env.EUREKA_KERNEL_BACKEND).toBe('prokaryon')
    expect(env.EUREKA_KERNEL_PORT).toBe(String(kernelPort))
    expect(env.EUREKA_PROKARYON_PORT).toBe(String(kernelPort))
    expect(env.EUREKA_KERNEL_BASE_URL).toBe(`http://127.0.0.1:${kernelPort}`)
    expect(env.EUREKA_BRIDGE_HOST).toBe('127.0.0.1')
    expect(env.EUREKA_BRIDGE_PORT).toBe(String(bridgePort))
    expect(env.EUREKA_BRIDGE_BASE_URL).toBe(`http://127.0.0.1:${bridgePort}`)
    expect(env.EUREKA_BRIDGE_BIND_MODE).toBe('strict')
    expect(env.EUREKA_HSG_PORT).toBe(String(PACKAGED_HSG_BASE + SI_OFFSET))
    expect(env.EUREKA_MADOKA_ENABLED).toBe('1')
    expect(env.EUREKA_KERNEL_LEASE_PATH).toBe(path.join(SI_CHILD_DATA, 'kernel', 'kernel_instance.json'))
    expect(env.EUREKA_BRIDGE_SIDECAR_PATH).toBe(path.join(SI_CHILD_DATA, 'bridge', 'bridge_instance.json'))
    expect(env.EUREKA_BRIDGE_LOG_DIR).toBe(path.join(SI_CHILD_DATA, 'bridge', 'logs'))
    expect(env.EUREKA_BRIDGE_STDERR_PATH).toBe(path.join(SI_CHILD_DATA, 'bridge', 'logs', 'bridge_stderr.log'))
    expect(env.EUREKA_BRIDGE_GUARDIAN_EVENTS).toBe(
      path.join(SI_CHILD_DATA, 'bridge', 'bridge_guardian_events.log')
    )
    expect(env.EUREKA_LEDGER_PATH).toBe(path.join(SI_CHILD_DATA, 'ledger', 'events.jsonl'))
    expect(env.EUREKA_SUBMISSION_LEDGER_PATH).toBe(path.join(SI_CHILD_DATA, 'ledger', 'submission_events.jsonl'))
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(path.join(SI_CHILD_DATA, 'anchors'))
    expect(env.EUREKA_BRIDGE_ANCHORS_DIR).toBe(path.join(SI_CHILD_DATA, 'anchors'))
    expect(env.EUREKA_B7_ANCHORS).toBe(path.join(SI_CHILD_DATA, 'anchors'))
    expect(env.XDG_DATA_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-data'))
    expect(env.XDG_CACHE_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-cache'))
    expect(env.XDG_CONFIG_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-config'))
    expect(env.XDG_STATE_HOME).toBe(path.join(SI_CHILD_DATA, 'opencode-state'))
    expect(env.EUREKA_KERNEL_CONFIG_PATH).toBe(
      path.join(SI_CHILD_DATA, 'opencode-config', 'opencode', 'opencode.json')
    )
    expect(env.EUREKA_PROVIDER_CONTRACT).toBeUndefined()
    expect(env.EUREKA_PROVIDER_KEYS_PATH).toBeUndefined()
    expect(env.EUREKA_TARGET).toBeUndefined()
    expect(env.EUREKA_RENDERER).toBeUndefined()
    expect(env.TEST_KEEP_ME).toBe('keep-me')
    expect(env.EUREKA_KERNEL_PORT).not.toBe(PARENT_PACKAGED_ENV.EUREKA_KERNEL_PORT)
    expect(env.EUREKA_BRIDGE_PORT).not.toBe(PARENT_PACKAGED_ENV.EUREKA_BRIDGE_PORT)
    expect(env.EUREKA_KERNEL_LEASE_PATH).not.toBe(PARENT_PACKAGED_ENV.EUREKA_KERNEL_LEASE_PATH)

    expect(h.seedWrite).toHaveBeenCalledWith(SI_CHILD_SEED, JSON.stringify(seed))
    expect(result.seedFile).toBe(SI_CHILD_SEED)
    expect(result.packaged).toBe(true)
    expect(result.mode).toBe('self-iteration')
    expect(result.offset).toBe(SI_OFFSET)
    expect(result.instanceTag).toBe(SI_TAG)
    expect(result.logFile).toBe(SI_CHILD_LOG)
    expect(result.pythonCmd).toBe(EXE)
    expect(result.pid).toBe(5555)
    expect(result.ports.api).toBe(BASES.api + SI_OFFSET)
    expect(result.ports.kernel).toBe(kernelPort)
    expect(result.ports.bridge).toBe(bridgePort)
    expect(result.ports.bridgeShared).toBe(false)
    expect(h.packagedLogAppend).toHaveBeenCalledTimes(1)
    expect(h.packagedLogAppend.mock.calls[0][0]).toBe(SI_CHILD_LOG)
    expect(String(h.packagedLogAppend.mock.calls[0][1])).toContain(SI_TAG)
    expect(h.runtimePortsList).not.toHaveBeenCalled()
    expect(h.stateFileRead).not.toHaveBeenCalled()
  })

  it('self-iteration spawn 槽位冲突：占用 23336+20000 → 选 20100（tag/env/ports 一致）', () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const h = makePackagedLauncher()
    h.netstat.mockReturnValue(
      `  TCP    127.0.0.1:${PACKAGED_KERNEL_BASE + SI_OFFSET}   0.0.0.0:0   LISTENING   42`
    )
    const nextOffset = SI_OFFSET + 100
    const nextTag = `self-iteration-${nextOffset}`
    const result = h.launcher.spawnInstance({ mode: 'self-iteration' })

    expect(h.spawnChild).toHaveBeenCalledTimes(1)
    expect(result.offset).toBe(nextOffset)
    expect(result.instanceTag).toBe(nextTag)
    expect(result.ports.kernel).toBe(PACKAGED_KERNEL_BASE + nextOffset)
    expect(result.ports.api).toBe(BASES.api + nextOffset)
    expect(result.ports.bridge).toBe(BRIDGE_BASE + nextOffset)
    expect(result.logFile).toBe(packagedLogFilePath(PARENT_UD, nextTag))

    const opts = h.spawnChild.mock.calls[0][2] as EurekaSpawnOptions
    expect(opts.env.EUREKA_SPECTRUM_OFFSET).toBe(String(nextOffset))
    expect(opts.env.EUREKA_INSTANCE_TAG).toBe(nextTag)
    expect(opts.env.EUREKA_KERNEL_PORT).toBe(String(PACKAGED_KERNEL_BASE + nextOffset))
    expect(opts.env.EUREKA_PROKARYON_PORT).toBe(String(PACKAGED_KERNEL_BASE + nextOffset))
    expect(opts.env.EUREKA_KERNEL_BASE_URL).toBe(`http://127.0.0.1:${PACKAGED_KERNEL_BASE + nextOffset}`)
    expect(opts.env.EUREKA_API_PORT).toBe(String(BASES.api + nextOffset))
    expect(opts.env.EUREKA_BRIDGE_PORT).toBe(String(BRIDGE_BASE + nextOffset))
    expect(opts.env.EUREKA_HSG_PORT).toBe(String(PACKAGED_HSG_BASE + nextOffset))
    expect(opts.env.EUREKA_CACHE_DIR).toBe(packagedInstanceUserDataDir(PARENT_UD, nextTag))
  })

  it('in-flight 守卫：首次 spawn 后再次 spawn → EUREKA_SPAWN_IN_PROGRESS（不二次 spawn）', () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const h = makePackagedLauncher()
    h.launcher.spawnInstance({ mode: 'regular' })
    const err = captureSpawnError(() => h.launcher.spawnInstance({ mode: 'regular' }))
    expect(err.code).toBe('EUREKA_SPAWN_IN_PROGRESS')
    expect(h.spawnChild).toHaveBeenCalledTimes(1)
  })

  it('spawn 异常 → EUREKA_SPAWN_SPAWN_FAILED；无 pid → 同样失败（不静默假成功）', () => {
    const h1 = makePackagedLauncher({
      spawnChild: vi.fn(() => {
        throw new Error('boom')
      }) as any
    })
    const err1 = captureSpawnError(() => h1.launcher.spawnInstance({ mode: 'regular' }))
    expect(err1.code).toBe('EUREKA_SPAWN_SPAWN_FAILED')

    const h2 = makePackagedLauncher({
      spawnChild: vi.fn(() => makeChild(undefined).child) as any
    })
    const err2 = captureSpawnError(() => h2.launcher.spawnInstance({ mode: 'regular' }))
    expect(err2.code).toBe('EUREKA_SPAWN_SPAWN_FAILED')
  })
})

describe('打包态 awaitReady（仅 child runtime_ports api + netstat；不读 test_reports）', () => {
  it('child runtime_ports api 文本 + netstat 监听 → ready { api }（无 vite），不调用 stateFileRead/runtimePortsList', async () => {
    const c = fakeClock(0)
    const runtimePortsRead = vi.fn((file: string) =>
      file === CHILD_PORTS ? JSON.stringify({ ports: { api: BASES.api + 100 } }) : null
    )
    const stateFileReadForReady = vi.fn(() => null)
    const h = makePackagedLauncher({
      netstat: vi.fn(() => `  TCP    127.0.0.1:${BASES.api + 100}   0.0.0.0:0   LISTENING   42`),
      runtimePortsRead,
      stateFileRead: stateFileReadForReady,
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await h.launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ api: BASES.api + 100 })
    expect(res.error).toBeNull()
    expect(res.logFile).toBe(CHILD_LOG)
    expect(runtimePortsRead).toHaveBeenCalledWith(CHILD_PORTS)
    expect(stateFileReadForReady).not.toHaveBeenCalled()
    expect(h.runtimePortsList).not.toHaveBeenCalled()
  })

  it('未监听 → timeout；文案提示查看新实例日志/窗口', async () => {
    const c = fakeClock(0)
    const h = makePackagedLauncher({
      netstat: vi.fn(() => ''),
      runtimePortsRead: vi.fn((file: string) =>
        file === CHILD_PORTS ? JSON.stringify({ ports: { api: BASES.api + 100 } }) : null
      ),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await h.launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 3000 })
    expect(res.status).toBe('timeout')
    expect(res.readyPorts).toBeNull()
    expect(res.error).toContain('日志')
    expect(res.error).toContain('窗口')
    expect(res.waitedMs).toBe(3000)
    expect(h.stateFileRead).not.toHaveBeenCalled()
    expect(h.runtimePortsList).not.toHaveBeenCalled()
  })

  it('子进程提前 exit → failed 快失败（提示日志/窗口）；不等待超时', async () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const c = fakeClock(0)
    const child = makeChild(777)
    const h = makePackagedLauncher({
      spawnChild: vi.fn(() => child.child) as any,
      runtimePortsRead: vi.fn(() => null),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    h.launcher.spawnInstance({ mode: 'regular' })
    child.fire('exit', 1)
    const res = await h.launcher.awaitReady({ instanceTag: 'dev-100', timeoutMs: 60_000 })
    expect(res.status).toBe('failed')
    expect(res.error).toContain('exit=1')
    expect(res.error).toContain('日志')
    expect(res.error).toContain('窗口')
    expect(res.waitedMs).toBe(0)
  })

  it('self-iteration child runtime_ports api + netstat 监听 → ready { api }（SI tag 接受；不读 test_reports）', async () => {
    const c = fakeClock(0)
    const runtimePortsRead = vi.fn((file: string) =>
      file === SI_CHILD_PORTS ? JSON.stringify({ ports: { api: BASES.api + SI_OFFSET } }) : null
    )
    const stateFileReadForReady = vi.fn(() => null)
    const h = makePackagedLauncher({
      netstat: vi.fn(
        () => `  TCP    127.0.0.1:${BASES.api + SI_OFFSET}   0.0.0.0:0   LISTENING   42`
      ),
      runtimePortsRead,
      stateFileRead: stateFileReadForReady,
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    const res = await h.launcher.awaitReady({ instanceTag: SI_TAG, timeoutMs: 3000 })
    expect(res.status).toBe('ready')
    expect(res.readyPorts).toEqual({ api: BASES.api + SI_OFFSET })
    expect(res.error).toBeNull()
    expect(res.logFile).toBe(SI_CHILD_LOG)
    expect(runtimePortsRead).toHaveBeenCalledWith(SI_CHILD_PORTS)
    expect(stateFileReadForReady).not.toHaveBeenCalled()
    expect(h.runtimePortsList).not.toHaveBeenCalled()
  })

  it('self-iteration 子进程提前 exit → failed 快失败（提示日志/窗口）', async () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const c = fakeClock(0)
    const child = makeChild(888)
    const h = makePackagedLauncher({
      spawnChild: vi.fn(() => child.child) as any,
      runtimePortsRead: vi.fn(() => null),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    h.launcher.spawnInstance({ mode: 'self-iteration' })
    child.fire('exit', 2)
    const res = await h.launcher.awaitReady({ instanceTag: SI_TAG, timeoutMs: 60_000 })
    expect(res.status).toBe('failed')
    expect(res.error).toContain('exit=2')
    expect(res.error).toContain('日志')
    expect(res.error).toContain('窗口')
    expect(res.waitedMs).toBe(0)
  })

  it('非法 tag（self-iteration-<20000 / dev-default / dev-0 / 未知形态）拒绝为 EUREKA_SPAWN_UNSUPPORTED_PACKAGED；不读任何端口文件', async () => {
    const h = makePackagedLauncher()
    await expect(h.launcher.awaitReady({ instanceTag: 'self-iteration-19900' })).rejects.toMatchObject({
      code: 'EUREKA_SPAWN_UNSUPPORTED_PACKAGED'
    })
    await expect(h.launcher.awaitReady({ instanceTag: 'dev-default' })).rejects.toMatchObject({
      code: 'EUREKA_SPAWN_UNSUPPORTED_PACKAGED'
    })
    await expect(h.launcher.awaitReady({ instanceTag: 'dev-0' })).rejects.toMatchObject({
      code: 'EUREKA_SPAWN_UNSUPPORTED_PACKAGED'
    })
    await expect(h.launcher.awaitReady({ instanceTag: 'nonsense' })).rejects.toMatchObject({
      code: 'EUREKA_SPAWN_UNSUPPORTED_PACKAGED'
    })
    expect(h.runtimePortsRead).not.toHaveBeenCalled()
    expect(h.runtimePortsList).not.toHaveBeenCalled()
    expect(h.stateFileRead).not.toHaveBeenCalled()
  })
})

describe('打包态 IPC 信封', () => {
  const handlersOf = () => {
    const map = new Map<string, (...a: unknown[]) => unknown>()
    for (const [ch, h] of vi.mocked(ipcMain.handle).mock.calls as unknown as [string, (...a: unknown[]) => unknown][]) {
      map.set(ch, h)
    }
    return map
  }

  it('regular preview/spawn 成功信封', async () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const h = makePackagedLauncher()
    h.launcher.registerIpcHandlers()
    const handlers = handlersOf()

    const previewRes = (await handlers.get('eureka-instance:preview-spawn')!({}, { mode: 'regular' })) as any
    expect(previewRes.success).toBe(true)
    expect(previewRes.data.packaged).toBe(true)
    expect(previewRes.data.instanceTag).toBe('dev-100')

    const spawnRes = (await handlers.get('eureka-instance:spawn')!({}, { mode: 'regular' })) as any
    expect(spawnRes.success).toBe(true)
    expect(spawnRes.data.packaged).toBe(true)
    expect(spawnRes.data.pid).toBe(5555)
  })

  it('self-iteration preview/spawn/awaitReady 成功信封；无效 tag 仍失败 code', async () => {
    for (const [k, v] of Object.entries(PARENT_PACKAGED_ENV)) setEnv(k, v)
    const c = fakeClock(0)
    let netstatOut = ''
    const h = makePackagedLauncher({
      netstat: vi.fn(() => netstatOut),
      runtimePortsRead: vi.fn((file: string) =>
        file === SI_CHILD_PORTS ? JSON.stringify({ ports: { api: BASES.api + SI_OFFSET } }) : null
      ),
      nowFn: c.nowFn,
      sleepFn: c.sleepFn,
      awaitReadyPollMs: 1000
    })
    h.launcher.registerIpcHandlers()
    const handlers = handlersOf()

    const siPreview = (await handlers.get('eureka-instance:preview-spawn')!({}, { mode: 'self-iteration' })) as any
    expect(siPreview.success).toBe(true)
    expect(siPreview.data.packaged).toBe(true)
    expect(siPreview.data.mode).toBe('self-iteration')
    expect(siPreview.data.instanceTag).toBe(SI_TAG)
    expect(siPreview.data.ports.kernel).toBe(PACKAGED_KERNEL_BASE + SI_OFFSET)
    expect(siPreview.data.ports.bridge).toBe(BRIDGE_BASE + SI_OFFSET)
    expect(siPreview.data.ports.bridgeShared).toBe(false)

    const siSpawn = (await handlers.get('eureka-instance:spawn')!({}, { mode: 'self-iteration' })) as any
    expect(siSpawn.success).toBe(true)
    expect(siSpawn.data.packaged).toBe(true)
    expect(siSpawn.data.pid).toBe(5555)
    expect(siSpawn.data.instanceTag).toBe(SI_TAG)
    expect(siSpawn.data.ports.api).toBe(BASES.api + SI_OFFSET)
    expect(siSpawn.data.ports.kernel).toBe(PACKAGED_KERNEL_BASE + SI_OFFSET)
    expect(siSpawn.data.ports.bridge).toBe(BRIDGE_BASE + SI_OFFSET)
    expect(siSpawn.data.ports.bridgeShared).toBe(false)

    netstatOut = `  TCP    127.0.0.1:${BASES.api + SI_OFFSET}   0.0.0.0:0   LISTENING   42`
    const siAwait = (await handlers.get('eureka-instance:await-ready')!(
      {},
      { instanceTag: SI_TAG, timeoutMs: 3000 }
    )) as any
    expect(siAwait.success).toBe(true)
    expect(siAwait.data.status).toBe('ready')
    expect(siAwait.data.readyPorts).toEqual({ api: BASES.api + SI_OFFSET })
    expect(siAwait.data.logFile).toBe(SI_CHILD_LOG)

    const badAwait = (await handlers.get('eureka-instance:await-ready')!(
      {},
      { instanceTag: 'self-iteration-19900' }
    )) as any
    expect(badAwait.success).toBe(false)
    expect(badAwait.code).toBe('EUREKA_SPAWN_UNSUPPORTED_PACKAGED')
  })
})
