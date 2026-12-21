/**
 * F21 E4 —— 多开产品内入口（主进程 spawn 服务）单元测试（通道 A · main project）。
 *
 * 变更文档：.trae/documents/20261005_模块0_E4多开产品内入口.md（模块0-20261005-F21E4）。
 * 机制依据：test_reports/f21/e4/research_report.md（最小 env 2 变量 / offset 四口扫描 /
 *   spawn 先例 BridgeProcessManager.ts:62-106 / 23333 杀伤面仅 offset=0 实例）。
 *
 * 纪律（popper-sword-coding）：
 * - mock spawn 不真拉进程（DI spawnChild/netstat/projectRoot/pythonCmd 四注入点）；
 * - flag 契约测试实读 D:\eureka_agent\start_dev.py 断言 argparse 定义存在（防拼写漂移）；
 * - 红先证：实现前本套件 RED 跑 = 模块缺席必败（证据 impl/red_main.txt）；
 *   实现后反事实判据（offset=0 期望 / flag 错拼期望）另跑临时文件必红（impl/red_counterfactual.txt）。
 * - 器械自检：IPC 用例先断言三通道均已注册（注册数 0 时不得报「handler 行为缺陷」）。
 *
 * electron/ipcMain 由 tests/main.setup.ts 全局 mock；@logger 由 vitest alias 钉替身（AGENTS §4.9）。
 */
import path from 'node:path'

import { ipcMain } from 'electron'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PORT_SPECTRUM, getProjectRoot } from '../../apiServer/portSpectrum'
import {
  EurekaInstanceLauncher,
  EurekaSpawnError,
  type EurekaSpawnOptions,
  buildRegularSpawnEnv,
  computeRegularPorts,
  parseNetstatListeningPorts,
  selectNextFreeOffset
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
/** 自迭代谱基座（E5 填充后占位断言升级用；随谱推导）。 */
const SI_OFFSET_BASE = PORT_SPECTRUM.self_iteration.offset

const occ = (...ports: number[]): Set<number> => new Set(ports)

/** 造「N 候选全四口占用」集合（N 从 step 起，共 count 个候选）。 */
const occupyCandidates = (step: number, count: number, fromN = 1): Set<number> => {
  const used = new Set<number>()
  for (let i = fromN; i < fromN + count; i++) {
    const n = step * i
    used.add(BASES.vite + n)
    used.add(BASES.cdp + n)
    used.add(BASES.api + n)
    used.add(BASES.kernel + n)
  }
  return used
}

const NETSTAT_FIXTURE = [
  '\u6d3b\u52a8\u8fde\u63a5',
  '  Proto  Local Address          Foreign Address        State           PID',
  '  TCP    0.0.0.0:5173           0.0.0.0:0              LISTENING       1234',
  '  TCP    [::]:5173              [::]:0                 LISTENING       1234',
  '  TCP    127.0.0.1:4096         127.0.0.1:5000         ESTABLISHED     999',
  '  UDP    0.0.0.0:5353           *:*                                    2222',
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
    spawnChild: spawnChildWith(4242),
    projectRoot: () => TEST_ROOT,
    pythonCmd: () => 'python',
    ...over
  })

describe('F21-E4 纯函数：netstat 解析（parseNetstatListeningPorts）', () => {
  it('LISTENING 行取口（IPv4/IPv6 双栈去重），非 LISTENING 与 UDP 忽略', () => {
    const used = parseNetstatListeningPorts(NETSTAT_FIXTURE)
    expect(used.has(BASES.vite)).toBe(true) // 0.0.0.0:5173 LISTENING
    expect([...used].filter((p) => p === BASES.vite).length).toBe(1) // Set 天然去重（断言双栈单键）
    expect(used.has(BASES.kernel)).toBe(false) // ESTABLISHED 不算占用
    expect(used.has(5353)).toBe(false) // UDP 忽略
  })

  it('空输出/垃圾输入 → 空集（不炸、不伪造占用）', () => {
    expect(parseNetstatListeningPorts('').size).toBe(0)
    expect(parseNetstatListeningPorts('garbage\r\nno tcp here\n').size).toBe(0)
  })
})

describe('F21-E4 纯函数：offset 选取（selectNextFreeOffset）—— 永不 0、四口避占、全占 fail-loud', () => {
  it('全空闲 → 最小候选（step 起）；结果恒 ≥ step 且 ≠ 0', () => {
    const n = selectNextFreeOffset(new Set())
    expect(n).toBe(100)
    expect(n).toBeGreaterThanOrEqual(100)
    expect(n).not.toBe(0)
  })

  it('候选 N=100 四口任一被占 → 跳到 200（部分占用同样跳过）', () => {
    // 仅 kernel 口被占（部分占用）
    expect(selectNextFreeOffset(occ(BASES.kernel + 100))).toBe(200)
    // 仅 api 口被占
    expect(selectNextFreeOffset(occ(BASES.api + 100))).toBe(200)
    // N=100 全占、N=200 空闲
    expect(selectNextFreeOffset(occupyCandidates(100, 1, 1))).toBe(200)
    // N=100/200 占 → 300
    expect(selectNextFreeOffset(occupyCandidates(100, 2, 1))).toBe(300)
  })

  it('被占的是 offset=0 基线口（当前实例）→ 不影响候选评估，仍选 100（避开基线而非复用）', () => {
    const n = selectNextFreeOffset(occ(BASES.vite, BASES.cdp, BASES.api, BASES.kernel))
    expect(n).toBe(100)
    expect(BASES.vite + n).not.toBe(BASES.vite) // 新实例四口与基线口不相交
  })

  it('全部候选（默认 20 档）四口全占 → typed error EUREKA_SPAWN_NO_FREE_OFFSET（fail-loud）', () => {
    const used = occupyCandidates(100, 20, 1)
    expect(() => selectNextFreeOffset(used)).toThrow(EurekaSpawnError)
    try {
      selectNextFreeOffset(used)
      expect.unreachable('应抛 EurekaSpawnError')
    } catch (e) {
      expect(e).toBeInstanceOf(EurekaSpawnError)
      expect((e as EurekaSpawnError).code).toBe('EUREKA_SPAWN_NO_FREE_OFFSET')
    }
  })
})

describe('F21-E4 纯函数：端口谱计算（computeRegularPorts）—— 桥/核钉 base 共享，三口随 offset', () => {
  it('regular 偏移：vite/cdp/api = base+N；kernel = base（U-4b 共享核 4096）；bridge = base（U-4 共享钉 base）', () => {
    // R8-2b 连带更新（2026-10-07，U-4b 落地）：原断言 kernel = base+100 钉的是「每实例独立核」
    // 旧契约——人类 2026-10-07 裁决核共享（消除每实例 ~1GB 独立核 = OOM 主因之一），
    // 属缺陷修复的必然连带（非放宽：新增 R8 套件对共享语义有更强断言：不杀他核/不起第二核）。
    // 变更档：.trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md
    const p = computeRegularPorts(100)
    expect(p.vite).toBe(BASES.vite + 100)
    expect(p.cdp).toBe(BASES.cdp + 100)
    expect(p.api).toBe(BASES.api + 100)
    expect(p.kernel).toBe(BASES.kernel)
    expect(p.kernel).not.toBe(BASES.kernel + 100)
    expect(p.bridge).toBe(BRIDGE_BASE)
    expect(p.bridge).not.toBe(BRIDGE_BASE + 100)
    expect(p.bridgeShared).toBe(true)
  })
})

describe('F21-E4 纯函数：spawn env 构造（buildRegularSpawnEnv）—— 2 变量注入 + 父实例模式消毒', () => {
  it('注入 EUREKA_SPECTRUM_OFFSET / EUREKA_PROJECT_ROOT（调研 P1：最小 env 仅此 2 项必需）', () => {
    const env = buildRegularSpawnEnv(100, TEST_ROOT, { PATH: 'x', EUREKA_SPECTRUM_OFFSET: '20000' })
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe('100') // 覆写父值（父为 dev-20000 时不得继承）
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.PATH).toBe('x') // 其余继承
  })

  it('消毒：父实例为自迭代（EUREKA_SELF_ITERATION=1 + tag）时，子常规实例不得继承', () => {
    const env = buildRegularSpawnEnv(100, TEST_ROOT, {
      EUREKA_SELF_ITERATION: '1',
      EUREKA_INSTANCE_TAG: 'self-iteration-20000',
      EUREKA_SPECTRUM_OFFSET: '20000'
    })
    expect(env.EUREKA_SELF_ITERATION).toBeUndefined()
    expect(env.EUREKA_INSTANCE_TAG).toBeUndefined() // tag 由编排层按新 offset 重推
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe('100')
  })
})

describe('F21-E4 flag 契约：spawn 命令拼写对 start_dev.py 实读断言（防漂移）', () => {
  it('start_dev.py 定义 --no-kill 与 --self-iteration（argparse 原文在档）', async () => {
    // node:fs 被 tests/main.setup.ts 全局 mock——经 importActual 取真身实读工程根脚本
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const file = path.join(getProjectRoot(), 'start_dev.py')
    expect(realFs.existsSync(file), `start_dev.py 应存在于工程根（${file}）`).toBe(true)
    const src = realFs.readFileSync(file, 'utf-8')
    expect(src).toMatch(/add_argument\(['"]--no-kill['"]/)
    expect(src).toMatch(/add_argument\(['"]--self-iteration['"]/)
    // 23333 杀伤面契约：清场候选 = base+offset（offset=0 ⇒ 含 23333）——红线存在的原文证据
    expect(src).toMatch(/api_candidates\s*=\s*\(ports\['api'\],\s*ports\['api'\]\s*\+\s*1\)/)
  })
})

describe('F21-E4 类行为：spawnInstance（DI mock，不真拉进程）', () => {
  it('regular：命令 = python start_dev.py --no-kill；cwd=工程根；env 注入+消毒；windowsHide+detached', () => {
    const spawnChild = spawnChildWith(4242)
    const launcher = makeLauncher({ spawnChild })
    const result = launcher.spawnInstance({ mode: 'regular' })

    expect(spawnChild).toHaveBeenCalledTimes(1)
    const [cmd, args, opts] = spawnChild.mock.calls[0]
    expect(cmd).toBe('python')
    expect(args).toEqual(['start_dev.py', '--no-kill'])
    expect(opts.cwd).toBe(TEST_ROOT)
    expect(opts.env.EUREKA_SPECTRUM_OFFSET).toBe('100')
    expect(opts.env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(opts.env.EUREKA_SELF_ITERATION).toBeUndefined()
    expect(opts.env.EUREKA_INSTANCE_TAG).toBeUndefined()
    expect(opts.windowsHide).toBe(true)
    expect(opts.detached).toBe(true)
    expect(opts.stdio).toBe('ignore')

    // 返回形态：tag/端口谱/logFile 供 UI 回显
    expect(result.mode).toBe('regular')
    expect(result.offset).toBe(100)
    expect(result.instanceTag).toBe('dev-100')
    expect(result.ports.bridge).toBe(BRIDGE_BASE)
    expect(result.pid).toBe(4242)
    expect(result.logFile).toBe(path.join(TEST_ROOT, 'runtime', 'start_dev_dev-100.log')) // 对齐 start_dev.py:335-336 命名
  })

  it('spawn 占用感知：候选 100 被占（fixture netstat 含基线口以外的占用）→ 选 200', () => {
    // fixture 固定占 vite 基线口；再注入 100 档四口占用 → spawn 应选 200
    const fixture2 = NETSTAT_FIXTURE + `  TCP    0.0.0.0:${BASES.api + 100}       0.0.0.0:0   LISTENING       777\r\n`
    const spawnChild = spawnChildWith(1)
    const launcher = makeLauncher({ netstat: () => fixture2, spawnChild })
    const result = launcher.spawnInstance({ mode: 'regular' })
    expect(result.offset).toBe(200)
    expect(opts(spawnChild).env.EUREKA_SPECTRUM_OFFSET).toBe('200')
  })

  it('pid 为空（如 python 缺失）→ typed error EUREKA_SPAWN_SPAWN_FAILED（不静默假成功）', () => {
    const spawnChild = spawnChildWith(undefined)
    const launcher = makeLauncher({ spawnChild })
    expect(() => launcher.spawnInstance({ mode: 'regular' })).toThrow(EurekaSpawnError)
  })

  it("mode='self-iteration'：E5 批P3 已填充（占位断言按 E4 预留路径升级；深度验证归 E5 套件）", () => {
    const spawnChild = spawnChildWith(4242)
    const launcher = makeLauncher({ spawnChild })
    const result = launcher.spawnInstance({ mode: 'self-iteration' })
    expect(spawnChild.mock.calls[0][1]).toEqual(['start_dev.py', '--self-iteration', '--no-kill'])
    expect(result.offset).toBe(SI_OFFSET_BASE)
    expect(result.instanceTag).toBe(`self-iteration-${SI_OFFSET_BASE}`)
    expect(result.ports.bridgeShared).toBe(false)
  })
})

describe('F21-E4 类行为：previewSpawn（不拉起，只选 offset 组装预览）', () => {
  it('返回 dev-100 预览（四口 + 共享桥 + logFile + pythonCmd），零 spawn 副作用', () => {
    const spawnChild = spawnChildWith(1)
    const launcher = makeLauncher({ spawnChild })
    const p = launcher.previewSpawn('regular')
    expect(p.offset).toBe(100)
    expect(p.instanceTag).toBe('dev-100')
    expect(p.ports.vite).toBe(BASES.vite + 100)
    expect(p.ports.bridge).toBe(BRIDGE_BASE)
    expect(p.pythonCmd).toBe('python')
    expect(spawnChild).not.toHaveBeenCalled()
  })

  it("previewSpawn('self-iteration')：E5 批P3 已填充——返回五口全偏移预览，零 spawn 副作用", () => {
    const spawnChild = spawnChildWith(1)
    const launcher = makeLauncher({ spawnChild })
    const p = launcher.previewSpawn('self-iteration')
    expect(p.mode).toBe('self-iteration')
    expect(p.offset).toBe(SI_OFFSET_BASE)
    expect(p.ports.bridge).toBe(BRIDGE_BASE + SI_OFFSET_BASE)
    expect(p.ports.bridgeShared).toBe(false)
    expect(spawnChild).not.toHaveBeenCalled()
  })
})

describe('F21-E4 类行为：getInstanceInfo（当前实例显式态；不读 runtime_ports.ports.api）', () => {
  const KEYS = [
    'EUREKA_SPECTRUM_OFFSET',
    'EUREKA_INSTANCE_TAG',
    'EUREKA_SELF_ITERATION',
    'EUREKA_VITE_PORT',
    'EUREKA_KERNEL_PORT',
    'EUREKA_BRIDGE_SIDECAR_PATH'
  ] as const
  let saved: Record<string, string | undefined>
  beforeEach(() => {
    saved = Object.fromEntries(KEYS.map((k) => [k, process.env[k]]))
    delete process.env.EUREKA_INSTANCE_TAG
    delete process.env.EUREKA_SELF_ITERATION
    delete process.env.EUREKA_VITE_PORT
    delete process.env.EUREKA_KERNEL_PORT
    process.env.EUREKA_SPECTRUM_OFFSET = '300'
    // sidecar 指向不存在路径 ⇒ bridge 如实 null（本机 dev 真身 sidecar 不进测试）
    process.env.EUREKA_BRIDGE_SIDECAR_PATH = path.join(TEST_ROOT, 'test_reports', 'f21', 'e4', '__no_such_sidecar__.json')
  })
  afterEach(() => {
    for (const k of KEYS) {
      if (saved[k] === undefined) delete process.env[k]
      else process.env[k] = saved[k]
    }
  })

  it('tag/offset 随 env；vite = base+offset；kernel = base（U-4b 共享核）；桥实际口缺席 = null（不伪造）', () => {
    const launcher = makeLauncher()
    const info = launcher.getInstanceInfo()
    expect(info.instanceTag).toBe('dev-300')
    expect(info.spectrumOffset).toBe(300)
    expect(info.mode).toBe('dev')
    expect(info.ports.vite).toBe(BASES.vite + 300)
    // R8-2b 连带更新（2026-10-07）：shared 非基线实例核口显示共享 base（4096）——原 base+300
    // 为「每实例独立核」旧契约；U-4b 核共享落地后显示对齐（见变更档 §二 R8-2b）。
    expect(info.ports.kernel).toBe(BASES.kernel)
    expect(info.ports.bridge).toBeNull()
    expect(info.pid).toBe(process.pid)
  })
})

describe('F21-E4 IPC：registerIpcHandlers（三通道注册 + 信封行为）', () => {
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

  it('注册三通道（get-info / preview-spawn / spawn），各一次', () => {
    makeLauncher().registerIpcHandlers()
    const map = handlersOf()
    // 器械自检：注册面存在（0 注册时下方行为断言无意义）
    expect(map.size).toBeGreaterThanOrEqual(3)
    for (const ch of ['eureka-instance:get-info', 'eureka-instance:preview-spawn', 'eureka-instance:spawn']) {
      expect(map.get(ch), `通道 ${ch} 应已注册`).toBeTypeOf('function')
    }
  })

  it('preview-spawn：成功信封 {success:true,data}；data.offset>0 且 env 无泄漏字段', () => {
    const spawnChild = spawnChildWith(9)
    makeLauncher({ spawnChild }).registerIpcHandlers()
    const h = handlersOf().get('eureka-instance:preview-spawn')!
    const res = h(undefined, { mode: 'regular' }) as { success: boolean; data?: { offset: number } }
    expect(res.success).toBe(true)
    expect(res.data!.offset).toBe(100)
    expect(spawnChild).not.toHaveBeenCalled()
  })

  it('preview-spawn：self-iteration → E5 填充后为成功信封（data.mode / offset 20000 段）', () => {
    makeLauncher().registerIpcHandlers()
    const h = handlersOf().get('eureka-instance:preview-spawn')!
    const res = h(undefined, { mode: 'self-iteration' }) as {
      success: boolean
      data?: { mode: string; offset: number }
    }
    expect(res.success).toBe(true)
    expect(res.data!.mode).toBe('self-iteration')
    expect(res.data!.offset).toBeGreaterThanOrEqual(SI_OFFSET_BASE)
  })

  it('spawn：成功信封带 pid/tag；mode 缺省 = regular；spawn 副作用经 DI 发生一次', () => {
    const spawnChild = spawnChildWith(777)
    makeLauncher({ spawnChild }).registerIpcHandlers()
    const h = handlersOf().get('eureka-instance:spawn')!
    const res = h(undefined, undefined) as { success: boolean; data?: { pid: number; instanceTag: string } }
    expect(res.success).toBe(true)
    expect(res.data!.pid).toBe(777)
    expect(res.data!.instanceTag).toBe('dev-100')
    expect(spawnChild).toHaveBeenCalledTimes(1)
  })

  it('spawn：全候选占用 → {success:false,error 含 NO_FREE_OFFSET}', () => {
    const all = occupyCandidates(100, 20, 1)
    const fixtureAll = [...all].map((p) => `  TCP    0.0.0.0:${p}    0.0.0.0:0    LISTENING       1\r\n`).join('')
    makeLauncher({ netstat: () => fixtureAll }).registerIpcHandlers()
    const h = handlersOf().get('eureka-instance:spawn')!
    const res = h(undefined, { mode: 'regular' }) as { success: boolean; error?: string }
    expect(res.success).toBe(false)
    expect(res.error).toMatch(/EUREKA_SPAWN_NO_FREE_OFFSET/)
  })
})

/**
 * 取 spawnChild 首调用的 opts（测试内辅具）。
 */
function opts(
  spawnChild: SpawnChildMock
): { cwd: string; env: Record<string, string | undefined>; windowsHide: boolean; detached: boolean; stdio: string } {
  return spawnChild.mock.calls[0][2] as never
}

// ---- 缺陷修复（2026-10-05，E5 批实读发现）：regular 分支 env 消毒缺口 ------------------------
// 证据链：start_dev.py:257（父实例 env 注入）→ runtime_ports.py:136-141（per-service 口 env
// 优先位）→ buildRegularSpawnEnv 原实现仅删 2 键 ⇒ 父 per-service 口泄漏 = 子实例解析到父
// 端口 → fail-loud（端口冲突）。修复 = 复用 INSTANCE_STATE_ENV_KEYS 全族 25 键消毒（E5 范式）。
// 红先证：本 describe 追加时对原实现跑 = 必红（泄漏在档）；证据 impl/fix_env_sanitize/red_main.txt。

describe('F21-E4 缺陷修复：regular spawn env 全族消毒（父 per-service 口泄漏缺口）', () => {
  /**
   * 父实例（dev 主进程）env 全家桶——start_dev.py:245-318 注入并经 :443-446 dev 链继承；
   * 消费侧独立枚举（对齐 E5 PARENT_INSTANCE_ENV 形态，不从实现导入——防镜像 mock）。
   */
  const PARENT_ENV: Record<string, string> = {
    EUREKA_SPECTRUM_OFFSET: '0',
    EUREKA_INSTANCE_TAG: 'dev-default',
    EUREKA_SELF_ITERATION: '1',
    EUREKA_SELF_ITERATION_SUFFIX: '3',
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

  it('纯函数：父 per-service 口变量（EUREKA_{VITE,CDP,API,KERNEL,BRIDGE}_PORT）不得泄漏——runtime_ports.py:136-141 env 优先 ⇒ 子实例解析到父端口', () => {
    const env = buildRegularSpawnEnv(100, TEST_ROOT, { ...PARENT_ENV })
    for (const k of [
      'EUREKA_VITE_PORT',
      'EUREKA_CDP_PORT',
      'EUREKA_API_PORT',
      'EUREKA_KERNEL_PORT',
      'EUREKA_BRIDGE_PORT'
    ] as const) {
      expect(env[k], `${k} 泄漏 = 子实例端口被父实例值劫持（fail-loud 端口冲突）`).toBeUndefined()
    }
  })

  it('纯函数：全族 25 键实例态零泄漏（offset 劫持/tag/base URL/账本日志/XDG 四根同防）；EUREKA_SPECTRUM_OFFSET 注入编排层新值', () => {
    const env = buildRegularSpawnEnv(200, TEST_ROOT, { ...PARENT_ENV })
    for (const k of Object.keys(PARENT_ENV)) {
      // PATH = 非实例态照常继承；EUREKA_SPECTRUM_OFFSET = 消毒后合法重注键（防劫持语义由下方显式断言承载）
      if (k === 'PATH' || k === 'EUREKA_SPECTRUM_OFFSET') continue
      expect(env[k], `${k} 泄漏 = 子实例被父实例态串染`).toBeUndefined()
    }
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe('200') // 消毒后注入新 offset（非父值 '0'）
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.PATH).toBe('C:/keep-me') // 非实例态照常继承
  })

  it('类行为：spawnInstance regular 的 spawn env 不含父实例 per-service 口变量（process.env 直击泄漏路径）', () => {
    const LEAK_KEYS = [
      'EUREKA_VITE_PORT',
      'EUREKA_CDP_PORT',
      'EUREKA_API_PORT',
      'EUREKA_KERNEL_PORT',
      'EUREKA_BRIDGE_PORT',
      'EUREKA_INSTANCE_TAG',
      'EUREKA_SELF_ITERATION'
    ] as const
    const saved = Object.fromEntries(LEAK_KEYS.map((k) => [k, process.env[k]]))
    try {
      process.env.EUREKA_VITE_PORT = String(BASES.vite)
      process.env.EUREKA_CDP_PORT = String(BASES.cdp)
      process.env.EUREKA_API_PORT = String(BASES.api)
      process.env.EUREKA_KERNEL_PORT = String(BASES.kernel)
      process.env.EUREKA_BRIDGE_PORT = String(BRIDGE_BASE)
      process.env.EUREKA_INSTANCE_TAG = 'dev-parent'
      process.env.EUREKA_SELF_ITERATION = '1'
      const spawnChild = spawnChildWith(4242)
      makeLauncher({ spawnChild }).spawnInstance({ mode: 'regular' })
      // 器械自检：spawn 确被调（0 调时下方 opts 断言无意义）
      expect(spawnChild).toHaveBeenCalledTimes(1)
      const e = opts(spawnChild).env
      for (const k of LEAK_KEYS) {
        expect(e[k], `${k} 经 process.env 泄漏进子实例 spawn env`).toBeUndefined()
      }
      expect(e.EUREKA_SPECTRUM_OFFSET).toBe('100')
    } finally {
      for (const k of LEAK_KEYS) {
        if (saved[k] === undefined) delete process.env[k]
        else process.env[k] = saved[k]
      }
    }
  })
})
