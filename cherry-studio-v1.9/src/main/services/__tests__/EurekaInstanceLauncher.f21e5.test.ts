/**
 * F21 E5 —— 自迭代藏式入口（主进程 self-iteration 分支）单元测试（通道 A · main project）。
 *
 * 变更文档：.trae/documents/20261005_模块0_E5自迭代藏式入口.md（模块0-20261005-F21E5）。
 * 机制依据：test_reports/f21/e5/research_report.md（offset 20000+suffix·100 谱实测 / 五口
 *   base+20000 实测 / ensureSelfIterationEnv 幂等实测）+ start_dev.py / runtime_ports.py 实读。
 *
 * 纪律（popper-sword-coding）：
 * - mock spawn 不真拉进程（DI spawnChild/netstat/projectRoot/pythonCmd 四注入点）；
 * - flag/推导契约测试实读 D:\eureka_agent\start_dev.py 与 test_reports\lib\runtime_ports.py
 *   断言原文存在（防拼写漂移 + 消毒面依据在档）；
 * - 红先证：实现前本套件 RED 跑 = self-iteration 导出面缺席必败（证据 impl/red_main.txt）；
 *   实现后反事实判据另跑临时文件必红（impl/red_counterfactual.txt）。
 * - 器械自检：IPC 用例先断言通道已注册；类行为用例先断言 spawnChild 被调（0 调时不得报行为缺陷）。
 *
 * electron/ipcMain 由 tests/main.setup.ts 全局 mock；@logger 由 vitest alias 钉替身（AGENTS §4.9）。
 */
import path from 'node:path'

import { ipcMain } from 'electron'
import { describe, expect, it, vi } from 'vitest'

import { PORT_SPECTRUM, getProjectRoot } from '../../apiServer/portSpectrum'
import {
  EurekaInstanceLauncher,
  EurekaSpawnError,
  type EurekaSpawnOptions,
  buildSelfIterationSpawnEnv,
  computeSelfIterationPorts,
  selectSelfIterationOffset
} from '../EurekaInstanceLauncher'

// ---- 端口谱基址（唯一真相源 = port_spectrum.json，测试期望随谱推导，不硬编码） ----
const SVCS = PORT_SPECTRUM.services
const BASES = {
  vite: SVCS.vite.base,
  cdp: SVCS.cdp.base,
  api: SVCS.api.base,
  kernel: SVCS.kernel.base
} as const
const BRIDGE_BASE = SVCS.bridge.base
/** 自迭代谱基座（port_spectrum.json self_iteration.offset；测试期望随谱推导）。 */
const SI_BASE = PORT_SPECTRUM.self_iteration.offset
const SI_SUFFIX_STEP = 100
const SI_SLOTS = 20

/**
 * 父实例（dev 主进程）env 全家桶——start_dev.py:245-318 注入并经 :443-446 dev 链继承的
 * 实例态变量全集（消费侧独立枚举，不从实现导入——防镜像 mock）。
 * 依据：runtime_ports.py base()/_offset()/instance_tag() 对 per-service 口 / offset / tag
 * 的 env 优先（:54-68/:76-85/:132-142）+ start_dev.py 数据落点 env（:275-281/:299-309）。
 */
const PARENT_INSTANCE_ENV: Record<string, string> = {
  EUREKA_SPECTRUM_OFFSET: '0',
  EUREKA_INSTANCE_TAG: 'dev-default',
  EUREKA_SELF_ITERATION: '1', // 父为自迭代实例的极端形态（消毒须不依赖父形态）
  EUREKA_SELF_ITERATION_SUFFIX: '3', // 陈值——子实例槽位不得被父值劫持
  EUREKA_VITE_PORT: String(BASES.vite),
  EUREKA_CDP_PORT: String(BASES.cdp),
  EUREKA_API_PORT: String(BASES.api),
  EUREKA_KERNEL_PORT: String(BASES.kernel),
  EUREKA_BRIDGE_PORT: String(BRIDGE_BASE),
  EUREKA_KERNEL_BASE_URL: `http://127.0.0.1:${BASES.kernel}`,
  EUREKA_BRIDGE_HOST: '127.0.0.1',
  EUREKA_BRIDGE_BASE_URL: `http://127.0.0.1:${BRIDGE_BASE}`,
  EUREKA_LEDGER_PATH: 'D:/fake/parent/events.jsonl',
  EUREKA_SUBMISSION_LEDGER_PATH: 'D:/fake/parent/submission_events.jsonl',
  EUREKA_BRIDGE_LOG_DIR: 'D:/fake/parent/logs',
  EUREKA_BRIDGE_STDERR_PATH: 'D:/fake/parent/bridge_stderr.log',
  EUREKA_BRIDGE_GUARDIAN_EVENTS: 'D:/fake/parent/bridge_guardian_events.log',
  // F21 M2（2026-10-08）：SI 治理锚点目录实例态 env（start_dev.py build_instance_env 注入）
  EUREKA_BRIDGE_ANCHORS_DIR: 'D:/fake/parent/anchors',
  EUREKA_KERNEL_CONFIG_PATH: 'D:/fake/parent/opencode.json',
  EUREKA_DEV_USER_DATA: 'D:/fake/parent/userData',
  EUREKA_BRIDGE_SIDECAR_PATH: 'D:/fake/parent/bridge_instance.json',
  EUREKA_RUNTIME_PORTS_FILE: 'D:/fake/parent/runtime_ports.json',
  XDG_DATA_HOME: 'D:/fake/parent/opencode-data',
  XDG_CACHE_HOME: 'D:/fake/parent/opencode-cache',
  XDG_CONFIG_HOME: 'D:/fake/parent/opencode-config',
  XDG_STATE_HOME: 'D:/fake/parent/opencode-state',
  PATH: 'C:/keep-me' // 非实例态——应继承
}

const NETSTAT_FIXTURE = [
  '  Proto  Local Address          Foreign Address        State           PID',
  `  TCP    0.0.0.0:${BASES.vite}           0.0.0.0:0              LISTENING       1234`,
  `  TCP    0.0.0.0:${BRIDGE_BASE}          0.0.0.0:0              LISTENING       1235`,
  ''
].join('\r\n')

const fakeChild = (pid: number | undefined) =>
  ({ pid, unref: vi.fn(), on: vi.fn(), kill: vi.fn() }) as unknown as import('node:child_process').ChildProcess

type SpawnChildMock = ReturnType<
  typeof vi.fn<
    (...a: [string, string[], EurekaSpawnOptions]) => import('node:child_process').ChildProcess
  >
>

const spawnChildWith = (pid: number | undefined): SpawnChildMock =>
  vi.fn((_python: string, _args: string[], _opts: EurekaSpawnOptions) => fakeChild(pid))

const TEST_ROOT = 'D:/eureka_agent'

const makeLauncher = (over: Partial<ConstructorParameters<typeof EurekaInstanceLauncher>[0]> = {}) =>
  new EurekaInstanceLauncher({
    netstat: () => NETSTAT_FIXTURE,
    spawnChild: spawnChildWith(4321),
    projectRoot: () => TEST_ROOT,
    pythonCmd: () => 'python',
    ...over
  })

/** 造「自迭代槽位 i 五口全占」集合（五口 = vite/cdp/api/kernel/bridge 全偏移——完整两套）。 */
const occupySiSlots = (slots: number[], bases = BASES): Set<number> => {
  const used = new Set<number>()
  for (const i of slots) {
    const n = SI_BASE + i * SI_SUFFIX_STEP
    used.add(bases.vite + n)
    used.add(bases.cdp + n)
    used.add(bases.api + n)
    used.add(bases.kernel + n)
    used.add(BRIDGE_BASE + n)
  }
  return used
}

describe('F21-E5 纯函数：自迭代端口谱（computeSelfIterationPorts）—— 五口全偏移，桥独占非共享', () => {
  it('vite/cdp/api/kernel/bridge = base+20000（bridge 不钉 base——U-4 自迭代 = 完整两套）；bridgeShared=false', () => {
    const p = computeSelfIterationPorts(SI_BASE)
    expect(p.vite).toBe(BASES.vite + SI_BASE)
    expect(p.cdp).toBe(BASES.cdp + SI_BASE)
    expect(p.api).toBe(BASES.api + SI_BASE)
    expect(p.kernel).toBe(BASES.kernel + SI_BASE)
    expect(p.bridge).toBe(BRIDGE_BASE + SI_BASE)
    expect(p.bridge).not.toBe(BRIDGE_BASE) // 对照 regular：桥钉 base 共享；自迭代必须偏移
    expect(p.bridgeShared).toBe(false)
  })
})

describe('F21-E5 纯函数：槽位选取（selectSelfIterationOffset）—— 结构性 ≥20000、五口避占、全占 fail-loud', () => {
  it('全空闲 → 谱基座 20000；结果恒 ≥ SI_BASE 且 ≠ 0（永非 offset=0——0 档清场面含 23333 红线）', () => {
    const n = selectSelfIterationOffset(new Set())
    expect(n).toBe(SI_BASE)
    expect(n).toBeGreaterThanOrEqual(SI_BASE)
    expect(n).not.toBe(0)
  })

  it('槽位 0 五口任一被占（如仅桥 base+20000）→ 跳 20100（部分占用同样跳过）', () => {
    expect(selectSelfIterationOffset(new Set([BRIDGE_BASE + SI_BASE]))).toBe(SI_BASE + 100)
    expect(selectSelfIterationOffset(occupySiSlots([0]))).toBe(SI_BASE + SI_SUFFIX_STEP)
  })

  it('被占的是基线/regular 档口（offset 0 与 100 段）→ 不影响自迭代候选，仍选 20000（谱系互不侵扰）', () => {
    const regularNoise = new Set([
      BASES.vite,
      BASES.cdp,
      BASES.api,
      BASES.kernel,
      BRIDGE_BASE, // 基线共享桥
      BASES.vite + 100,
      BASES.api + 100
    ])
    expect(selectSelfIterationOffset(regularNoise)).toBe(SI_BASE)
  })

  it('全 20 槽位五口全占 → typed error EUREKA_SPAWN_NO_FREE_OFFSET（fail-loud，不清场）', () => {
    const used = occupySiSlots(Array.from({ length: SI_SLOTS }, (_, i) => i))
    try {
      selectSelfIterationOffset(used)
      expect.unreachable('应抛 EurekaSpawnError')
    } catch (e) {
      expect(e).toBeInstanceOf(EurekaSpawnError)
      expect((e as EurekaSpawnError).code).toBe('EUREKA_SPAWN_NO_FREE_OFFSET')
    }
  })

  it('结果恒落自迭代格点（≥SI_BASE 且 (n-SI_BASE)%100==0）——不产生谱外偏移', () => {
    const n = selectSelfIterationOffset(occupySiSlots([0, 1, 3])) // 跳过 2 号槽被占？不——0,1,3 占 → 选 2 号
    expect(n).toBe(SI_BASE + 2 * SI_SUFFIX_STEP)
    expect((n - SI_BASE) % SI_SUFFIX_STEP).toBe(0)
  })
})

describe('F21-E5 纯函数：spawn env 构造（buildSelfIterationSpawnEnv）—— 全族消毒 + suffix 注入', () => {
  it('注入 EUREKA_PROJECT_ROOT + EUREKA_SELF_ITERATION_SUFFIX（子进程 flag→env→_rp.offset() 自推 20000+100i）', () => {
    const env = buildSelfIterationSpawnEnv(0, TEST_ROOT, { PATH: 'x', EUREKA_SPECTRUM_OFFSET: '0' })
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.EUREKA_SELF_ITERATION_SUFFIX).toBe('0')
    expect(env.PATH).toBe('x') // 其余继承
  })

  it('消毒：父实例 env 全家桶（26 键实例态）零泄漏——offset 劫持/tag 劫持/per-service 口劫持/XDG 根劫持全防', () => {
    const env = buildSelfIterationSpawnEnv(1, TEST_ROOT, { ...PARENT_INSTANCE_ENV })
    // offset 优先位（runtime_ports.py:54-68：EUREKA_SPECTRUM_OFFSET 优先于自迭代推导——必须无）
    expect(env.EUREKA_SPECTRUM_OFFSET, 'offset env 泄漏 = 子实例 offset 被父值（含 0）劫持').toBeUndefined()
    // tag 优先位（runtime_ports.py:76-85：EUREKA_INSTANCE_TAG 优先——必须无）
    expect(env.EUREKA_INSTANCE_TAG).toBeUndefined()
    // flag 自设位（start_dev.py:240-241 子进程自置——父值不得预置）
    expect(env.EUREKA_SELF_ITERATION).toBeUndefined()
    // per-service 口优先位（runtime_ports.py:132-142 base() env 优先——必须无）
    for (const k of ['EUREKA_VITE_PORT', 'EUREKA_CDP_PORT', 'EUREKA_API_PORT', 'EUREKA_KERNEL_PORT', 'EUREKA_BRIDGE_PORT'] as const) {
      expect(env[k], `${k} 泄漏 = 子实例解析到父实例端口`).toBeUndefined()
    }
    // base URL / 数据落点 / sidecar / runtime_ports 文件 / XDG 四根（start_dev.py:261-318 子进程自设全集）
    for (const k of [
      'EUREKA_KERNEL_BASE_URL', 'EUREKA_BRIDGE_HOST', 'EUREKA_BRIDGE_BASE_URL',
      'EUREKA_LEDGER_PATH', 'EUREKA_SUBMISSION_LEDGER_PATH', 'EUREKA_BRIDGE_LOG_DIR',
      'EUREKA_BRIDGE_STDERR_PATH', 'EUREKA_BRIDGE_GUARDIAN_EVENTS', 'EUREKA_BRIDGE_ANCHORS_DIR',
      'EUREKA_KERNEL_CONFIG_PATH',
      'EUREKA_DEV_USER_DATA', 'EUREKA_BRIDGE_SIDECAR_PATH', 'EUREKA_RUNTIME_PORTS_FILE',
      'XDG_DATA_HOME', 'XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME'
    ] as const) {
      expect(env[k], `${k} 泄漏 = 子实例数据面被父实例串染`).toBeUndefined()
    }
    // suffix = 编排层选定槽位（覆写父陈值 '3' → '1'）
    expect(env.EUREKA_SELF_ITERATION_SUFFIX).toBe('1')
    expect(env.PATH).toBe('C:/keep-me')
  })
})

describe('F21-E5 flag/推导契约：对 start_dev.py 与 runtime_ports.py 实读断言（消毒面依据在档）', () => {
  it('start_dev.py：--self-iteration argparse 存在 + flag 内部自设 env + offset 计算在其后', async () => {
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const src = realFs.readFileSync(path.join(getProjectRoot(), 'start_dev.py'), 'utf-8')
    expect(src).toMatch(/add_argument\(['"]--self-iteration['"]/) // flag 拼写（:328-329）
    expect(src).toMatch(/os\.environ\['EUREKA_SELF_ITERATION'\]\s*=\s*'1'/) // 内部自设（:240-241）⇒ spawn env 无需注入
    // 自设先于 offset 计算（:242 _rp.offset()）——顺序锚
    const setAt = src.indexOf("os.environ['EUREKA_SELF_ITERATION'] = '1'")
    const offsetAt = src.indexOf('offset = _rp.offset()')
    expect(setAt).toBeGreaterThan(-1)
    expect(offsetAt).toBeGreaterThan(setAt)
  })

  it('runtime_ports.py：offset env 优先 + 自迭代 20000+suffix·100 推导 + per-service 口 env 优先（消毒必要性原文）', async () => {
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const src = realFs.readFileSync(path.join(getProjectRoot(), 'lib', 'runtime_ports.py'), 'utf-8')
    // _offset()：EUREKA_SPECTRUM_OFFSET 优先于自迭代分支（:54-68）
    expect(src).toMatch(/offset_env.*EUREKA_SPECTRUM_OFFSET/)
    expect(src).toMatch(/si\.get\("offset", 20000\)\)\s*\+\s*suffix\s*\*\s*100/)
    // base()：per-service 口 env 优先（:132-142）
    expect(src).toMatch(/os\.environ\.get\(svc\["env"\]\)/)
  })
})

describe("F21-E5 类行为：spawnInstance({mode:'self-iteration'})（DI mock，不真拉进程）", () => {
  it('命令 = python start_dev.py --self-iteration --no-kill；cwd=工程根；env 消毒+suffix；windowsHide+detached；返回 tag/五口谱/logFile', () => {
    const spawnChild = spawnChildWith(4321)
    const launcher = makeLauncher({ spawnChild })
    const result = launcher.spawnInstance({ mode: 'self-iteration' })

    // 器械自检：spawn 确被调（0 调时下方 opts 断言无意义）
    expect(spawnChild).toHaveBeenCalledTimes(1)
    const [cmd, args, opts] = spawnChild.mock.calls[0]
    expect(cmd).toBe('python')
    expect(args).toEqual(['start_dev.py', '--self-iteration', '--no-kill'])
    expect(opts.cwd).toBe(TEST_ROOT)
    expect(opts.env.EUREKA_SELF_ITERATION_SUFFIX).toBe('0')
    expect(opts.env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(opts.env.EUREKA_SELF_ITERATION).toBeUndefined() // flag 自设，env 不注入
    expect(opts.env.EUREKA_SPECTRUM_OFFSET).toBeUndefined() // 偏移推导权在子进程
    expect(opts.windowsHide).toBe(true)
    expect(opts.detached).toBe(true)
    expect(opts.stdio).toBe('ignore')

    // 返回形态：tag 20000 段 / 五口谱（桥独占偏移）/ logFile 供 UI 回显
    expect(result.mode).toBe('self-iteration')
    expect(result.offset).toBe(SI_BASE)
    expect(result.instanceTag).toBe(`self-iteration-${SI_BASE}`)
    expect(result.ports.vite).toBe(BASES.vite + SI_BASE)
    expect(result.ports.bridge).toBe(BRIDGE_BASE + SI_BASE)
    expect(result.ports.bridgeShared).toBe(false)
    expect(result.pid).toBe(4321)
    expect(result.logFile).toBe(path.join(TEST_ROOT, 'runtime', `start_dev_self-iteration-${SI_BASE}.log`))
  })

  it('占用感知：槽位 0 被占（桥 base+20000 LISTEN）→ suffix 1 / tag self-iteration-20100 / 五口 +20100', () => {
    const fixture = NETSTAT_FIXTURE + `  TCP    0.0.0.0:${BRIDGE_BASE + SI_BASE}    0.0.0.0:0    LISTENING       888\r\n`
    const spawnChild = spawnChildWith(1)
    const launcher = makeLauncher({ netstat: () => fixture, spawnChild })
    const result = launcher.spawnInstance({ mode: 'self-iteration' })
    expect(result.offset).toBe(SI_BASE + 100)
    expect(result.instanceTag).toBe(`self-iteration-${SI_BASE + 100}`)
    expect(result.ports.bridge).toBe(BRIDGE_BASE + SI_BASE + 100)
    const opts = spawnChild.mock.calls[0][2]
    expect(opts.env.EUREKA_SELF_ITERATION_SUFFIX).toBe('1')
  })

  it('pid 为空（如 python 缺失）→ typed error EUREKA_SPAWN_SPAWN_FAILED（不静默假成功）', () => {
    const launcher = makeLauncher({ spawnChild: spawnChildWith(undefined) })
    expect(() => launcher.spawnInstance({ mode: 'self-iteration' })).toThrow(EurekaSpawnError)
  })
})

describe('F21-E5 类行为：previewSpawn（self-iteration 不拉起，只选槽位组装预览）', () => {
  it('返回五口全偏移预览 + pythonCmd，零 spawn 副作用', () => {
    const spawnChild = spawnChildWith(1)
    const launcher = makeLauncher({ spawnChild })
    const p = launcher.previewSpawn('self-iteration')
    expect(p.mode).toBe('self-iteration')
    expect(p.offset).toBe(SI_BASE)
    expect(p.instanceTag).toBe(`self-iteration-${SI_BASE}`)
    expect(p.ports.bridge).toBe(BRIDGE_BASE + SI_BASE)
    expect(p.pythonCmd).toBe('python')
    expect(spawnChild).not.toHaveBeenCalled()
  })
})

describe('F21-E5 IPC：registerIpcHandlers（self-iteration 信封行为；通道 E4 已注册，零新 IPC）', () => {
  it('spawn 通道 mode=self-iteration → 成功信封（data.mode/offset 20000 段/tag）+ spawn 副作用一次', () => {
    vi.mocked(ipcMain.handle).mockClear()
    const spawnChild = spawnChildWith(555)
    makeLauncher({ spawnChild }).registerIpcHandlers()
    const map = new Map<string, (...a: unknown[]) => unknown>()
    for (const [ch, h] of vi.mocked(ipcMain.handle).mock.calls as unknown as [string, (...a: unknown[]) => unknown][]) {
      map.set(ch, h)
    }
    const h = map.get('eureka-instance:spawn')!
    // 器械自检：通道在场
    expect(typeof h).toBe('function')
    const res = h(undefined, { mode: 'self-iteration' }) as {
      success: boolean
      data?: { mode: string; offset: number; instanceTag: string }
    }
    expect(res.success).toBe(true)
    expect(res.data!.mode).toBe('self-iteration')
    expect(res.data!.offset).toBeGreaterThanOrEqual(SI_BASE)
    expect(res.data!.instanceTag).toMatch(/^self-iteration-\d+$/)
    expect(spawnChild).toHaveBeenCalledTimes(1)
    expect(spawnChild.mock.calls[0][1]).toEqual(['start_dev.py', '--self-iteration', '--no-kill'])
  })

  it('preview 通道 mode=self-iteration → 成功信封（E4 占位失败面已由 E5 填充取代）', () => {
    vi.mocked(ipcMain.handle).mockClear()
    makeLauncher().registerIpcHandlers()
    const map = new Map<string, (...a: unknown[]) => unknown>()
    for (const [ch, h] of vi.mocked(ipcMain.handle).mock.calls as unknown as [string, (...a: unknown[]) => unknown][]) {
      map.set(ch, h)
    }
    const h = map.get('eureka-instance:preview-spawn')!
    const res = h(undefined, { mode: 'self-iteration' }) as { success: boolean; data?: { mode: string } }
    expect(res.success).toBe(true)
    expect(res.data!.mode).toBe('self-iteration')
  })
})
