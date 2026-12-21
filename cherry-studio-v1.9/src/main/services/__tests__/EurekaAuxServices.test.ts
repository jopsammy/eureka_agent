/**
 * madoka aux 启动器 · EurekaAuxServices 通道 A 单测（不启真实 HSG/CUI、不依赖网络/进程）。
 *
 * 2026-12-04 人类授权：唯一启动方 = 共享守护。断言：
 * - ensure spawn 的是守护 launcher（u0_hsg_standalone / u0_cui_standalone），
 *   不再直接 spawn `ui/serve.py` / `u0_cui_producer`；
 * - CUI 使用共享 data dir（dev = modules/模块0_核适配层/data/cui）；
 * - dispose() no-kill（只清本地句柄；随核退出由守护负责）；
 * - madoka disabled → 两者都不 spawn；
 * - launcher 参数含 --kernel-url（env 有时）；
 * - baseline-prefix / seed / report 透传。
 */
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import {
  createEurekaAuxServices,
  CUI_F1_ARCH,
  CUI_GUARD_MODULE,
  EUREKA_HSG_INFO_CHANNEL,
  HSG_GUARD_MODULE,
  resolveHsgInfo,
  resolveHsgPort,
  type EurekaAuxServiceDeps,
  type AuxSpawnResult
} from '../EurekaAuxServices'

interface SpawnCall {
  command: string
  args: string[]
  options: {
    cwd: string
    env: Record<string, string | undefined>
    windowsHide: boolean
    stdio: 'ignore'
  }
}

interface Proc extends AuxSpawnResult {
  pid: number
  exitCode: number | null
  kill: ReturnType<typeof vi.fn>
}

function build(overrides: Partial<EurekaAuxServiceDeps> = {}) {
  const spawns: SpawnCall[] = []
  const procs: Proc[] = []
  const warn = vi.fn()
  const info = vi.fn()
  let pid = 100
  const deps: EurekaAuxServiceDeps = {
    env: () => ({}),
    isPackaged: () => false,
    getProjectRoot: () => 'D:\\proj',
    getUserDataDir: () => '/mock/userData',
    exists: () => true,
    fetch: async (url) => ({
      status: url.includes('/api/madoka/state') ? 200 : 503,
      json: async () => ({ data: { enabled: true } })
    }),
    sleep: async () => {},
    healthTimeoutMs: 4,
    pollMs: 1,
    spawn: (command, args, options) => {
      spawns.push({ command, args, options })
      pid += 1
      const proc: Proc = { pid, exitCode: null, kill: vi.fn() }
      procs.push(proc)
      return proc
    },
    logger: { info, warn, error: () => {} },
    ...overrides
  }
  return { deps, spawns, procs, warn, info }
}

function flag(args: string[], name: string): string | undefined {
  const idx = args.indexOf(name)
  return idx >= 0 ? args[idx + 1] : undefined
}

function windowsReservedSegments(dir: string): string[] {
  return dir
    .split(/[\\/]+/)
    .map((segment) => segment.trim().toLowerCase())
    .filter((segment) => /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?$/.test(segment))
}

function findHsgGuard(spawns: SpawnCall[]): SpawnCall | undefined {
  return spawns.find((s) => s.args[0] === '-m' && s.args[1] === HSG_GUARD_MODULE)
}
function findCuiGuard(spawns: SpawnCall[]): SpawnCall | undefined {
  return spawns.find((s) => s.args[0] === '-m' && s.args[1] === CUI_GUARD_MODULE)
}

describe('EurekaAuxServices · dev：委托守护 launcher', () => {
  it('spawn 守护 launcher（非 serve.py / 非 u0_cui_producer）+ 共享 CUI data dir', async () => {
    const { deps, spawns } = build({ env: () => ({ EUREKA_RUNTIME_TAG: 'dev-test' }) })
    const svc = createEurekaAuxServices(deps)

    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })

    const sharedDataDir = path.join('D:\\proj', 'modules', '模块0_核适配层', 'data', 'cui')
    const reportPath = path.join(sharedDataDir, 'cui_producer_report.json')

    const hsg = findHsgGuard(spawns)
    expect(hsg).toBeTruthy()
    expect(hsg!.command).toBe('python')
    expect(hsg!.args).toEqual([
      '-m',
      HSG_GUARD_MODULE,
      '--port',
      '8779',
      '--bridge-url',
      'http://127.0.0.1:9000'
    ])
    expect(hsg!.options.cwd).toBe('D:\\proj')
    expect(hsg!.options.windowsHide).toBe(true)
    expect(hsg!.options.stdio).toBe('ignore')
    expect(hsg!.options.env.PYTHONPATH).toBe(path.join('D:\\proj', 'modules'))

    const cui = findCuiGuard(spawns)
    expect(cui).toBeTruthy()
    expect(cui!.command).toBe('python')
    expect(flag(cui!.args, '--data-dir')).toBe(sharedDataDir)
    expect(flag(cui!.args, '--workspace')).toBe('D:\\proj')
    expect(flag(cui!.args, '--arm')).toBe('F1-v2')
    expect(flag(cui!.args, '--f1-arch')).toBe(CUI_F1_ARCH)
    expect(flag(cui!.args, '--report')).toBe(reportPath)
    expect(flag(cui!.args, '--seed')).toBe('0')
    expect(flag(cui!.args, '--stop-file')).toBe(path.join(sharedDataDir, 'cui_ward.stop'))
    expect(flag(cui!.args, '--baseline-prefix')).toBe('sandbox')
    expect(cui!.options.cwd).toBe('D:\\proj')
    expect(cui!.options.env.PYTHONPATH).toBe(path.join('D:\\proj', 'modules'))

    // 不再直接 spawn ward
    const joined = spawns.map((s) => s.args.join(' ')).join(' | ')
    expect(joined).not.toContain('serve.py')
    expect(joined).not.toContain('u0_cui_producer')
  })

  it('launcher 参数含 --kernel-url（env 有时）', async () => {
    const { deps, spawns } = build({
      env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336' })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })

    const hsg = findHsgGuard(spawns)!
    const cui = findCuiGuard(spawns)!
    expect(flag(hsg.args, '--kernel-url')).toBe('http://127.0.0.1:23336')
    expect(flag(cui.args, '--kernel-url')).toBe('http://127.0.0.1:23336')
  })

  it('EUREKA_CUI_BASELINE_PREFIXES 覆盖（;/, 分隔 + 规范化）', async () => {
    const { deps, spawns } = build({
      env: () => ({ EUREKA_CUI_BASELINE_PREFIXES: 'sandbox; src\\lib ,docs/' })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })
    const cui = findCuiGuard(spawns)!
    const prefixes: string[] = []
    cui.args.forEach((part, i) => {
      if (part === '--baseline-prefix' && i + 1 < cui.args.length) prefixes.push(cui.args[i + 1])
    })
    expect(prefixes).toEqual(['sandbox', 'src/lib', 'docs'])
  })
})

describe('EurekaAuxServices · packaged：委托守护 launcher', () => {
  it('bundled python/modules + userData/eureka/auxiliary cwd + userData CUI data dir', async () => {
    const mkdirs: string[] = []
    const { deps, spawns } = build({
      env: () => ({ EUREKA_RUNTIME_ROOT: 'C:\\bundle' }),
      isPackaged: () => true,
      getUserDataDir: () => 'C:\\Users\\u\\AppData\\Roaming',
      mkdirSync: (dir) => {
        mkdirs.push(dir)
      }
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9001', trigger: 'packaged-bridge' })

    const runtimeRoot = 'C:\\bundle'
    const python = path.join(runtimeRoot, 'python', 'python.exe')
    const userData = 'C:\\Users\\u\\AppData\\Roaming'
    const writableAuxDir = path.join(userData, 'eureka', 'auxiliary')
    const cuiDataDir = path.join(userData, 'eureka', 'cui')
    const cuiReport = path.join(cuiDataDir, 'cui_producer_report.json')

    // `aux` 是 Windows 保留设备名；断言检查器能命中旧路径，且新 cwd 各目录段均非保留名。
    expect(windowsReservedSegments(path.join(userData, 'eureka', 'aux'))).toEqual(['aux'])
    expect(writableAuxDir).toBe(path.join(userData, 'eureka', 'auxiliary'))
    expect(writableAuxDir.split(/[\\/]+/)).toContain('auxiliary')
    expect(writableAuxDir.split(/[\\/]+/)).not.toContain('aux')
    expect(windowsReservedSegments(writableAuxDir)).toEqual([])
    expect(windowsReservedSegments(cuiDataDir)).toEqual([])

    const hsg = findHsgGuard(spawns)
    expect(hsg).toBeTruthy()
    expect(hsg!.command).toBe(python)
    expect(hsg!.args.slice(0, 2)).toEqual(['-m', HSG_GUARD_MODULE])
    expect(hsg!.options.cwd).toBe(writableAuxDir)
    expect(hsg!.options.cwd).not.toContain(runtimeRoot)
    expect(windowsReservedSegments(hsg!.options.cwd)).toEqual([])

    const cui = findCuiGuard(spawns)
    expect(cui).toBeTruthy()
    expect(cui!.command).toBe(python)
    expect(cui!.options.cwd).toBe(writableAuxDir)
    expect(cui!.options.cwd).not.toContain(runtimeRoot)
    expect(windowsReservedSegments(cui!.options.cwd)).toEqual([])
    // mkdirSync 必须作用于新 cwd；HSG / CUI 两次 spawn 共用同一安全目录。
    expect(mkdirs.length).toBeGreaterThanOrEqual(2)
    expect(mkdirs.every((dir) => dir === writableAuxDir)).toBe(true)
    expect(mkdirs.every((dir) => !windowsReservedSegments(dir).length)).toBe(true)
    // --workspace 仍是用户工程仓（不是 bundled runtimeRoot）
    expect(flag(cui!.args, '--workspace')).toBe('D:\\proj')
    expect(flag(cui!.args, '--data-dir')).toBe(cuiDataDir)
    expect(flag(cui!.args, '--report')).toBe(cuiReport)
    // H5：bundled/hybrid 注入 PYTHONDONTWRITEBYTECODE=1
    expect(hsg!.options.env.PYTHONDONTWRITEBYTECODE).toBe('1')
  })
})

describe('EurekaAuxServices · HSG attach / liveness 幂等 / dispose no-kill', () => {
  it('HSG /api/summary 200 → attach（不 spawn HSG 守护），仅 spawn CUI 守护', async () => {
    const { deps, spawns } = build({
      fetch: async (url) => ({
        status: url.includes('/api/summary') || url.includes('/api/madoka/state') ? 200 : 503,
        json: async () => ({ data: { enabled: true } })
      })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })

    expect(findHsgGuard(spawns)).toBeUndefined()
    expect(findCuiGuard(spawns)).toBeTruthy()
    expect(spawns.length).toBe(1)
  })

  // 2026-12-08 人类授权：latch → liveness-gated 幂等重 ensure。
  // 旧语义「二次 ensure 不重复 spawn launcher」被替换：
  //   HSG 健康(/api/summary 200) → attach，二次 ensure 不重 spawn HSG 守护；
  //   CUI launcher 每次 ensure 都调用（幂等，靠守护侧 already_running 秒退，不双启）。
  it('liveness 幂等：HSG 健康 → 二次 ensure 不重 spawn HSG；CUI launcher 每次 ensure 都调用', async () => {
    const { deps, spawns } = build({
      fetch: async (url) => ({
        status: url.includes('/api/summary') || url.includes('/api/madoka/state') ? 200 : 503,
        json: async () => ({ data: { enabled: true } })
      })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'engage' })
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'engage' })

    const hsgCount = spawns.filter((s) => s.args[0] === '-m' && s.args[1] === HSG_GUARD_MODULE).length
    const cuiCount = spawns.filter((s) => s.args[0] === '-m' && s.args[1] === CUI_GUARD_MODULE).length
    expect(hsgCount).toBe(0) // HSG 健康 → attach，两次都不 spawn
    expect(cuiCount).toBe(2) // CUI launcher 每次 ensure 幂等重调（重试通路）
  })

  it('HSG /api/summary 503（不健康）→ 二次 ensure 重 spawn HSG 守护（liveness 重试通路）', async () => {
    const { deps, spawns } = build({
      fetch: async (url) => ({
        status: url.includes('/api/madoka/state') ? 200 : 503,
        json: async () => ({ data: { enabled: true } })
      })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'engage' })
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'engage' })

    const hsgCount = spawns.filter((s) => s.args[0] === '-m' && s.args[1] === HSG_GUARD_MODULE).length
    const cuiCount = spawns.filter((s) => s.args[0] === '-m' && s.args[1] === CUI_GUARD_MODULE).length
    expect(hsgCount).toBe(2) // 不健康 → 每次 ensure 都重 spawn（守护侧 already_running 秒退，不双启）
    expect(cuiCount).toBe(2) // CUI 每次 ensure 都调 launcher
  })

  it('dispose() no-kill：不杀 owned 进程，幂等', async () => {
    const { deps, procs } = build()
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })
    expect(procs.length).toBe(2)

    svc.dispose()
    expect(procs[0].kill).not.toHaveBeenCalled()
    expect(procs[1].kill).not.toHaveBeenCalled()

    svc.dispose()
    expect(procs[0].kill).not.toHaveBeenCalled()
    expect(procs[1].kill).not.toHaveBeenCalled()
  })
})

describe('EurekaAuxServices · HSG 端口 env/offset 与 eurekaHsg:info', () => {
  it('resolveHsgPort：env 优先，其次 8779 + EUREKA_SPECTRUM_OFFSET', () => {
    expect(resolveHsgPort({})).toBe(8779)
    expect(resolveHsgPort({ EUREKA_SPECTRUM_OFFSET: '7' })).toBe(8786)
    expect(resolveHsgPort({ EUREKA_HSG_PORT: '7000', EUREKA_SPECTRUM_OFFSET: '7' })).toBe(7000)
    expect(resolveHsgPort({ EUREKA_SPECTRUM_OFFSET: 'bad' })).toBe(8779)
    expect(resolveHsgInfo({ EUREKA_SPECTRUM_OFFSET: '5' })).toEqual({
      baseUrl: 'http://127.0.0.1:8784',
      port: 8784
    })
  })

  it('guard 拉起端口随 offset 变化（不只看 EUREKA_HSG_PORT）', async () => {
    const { deps, spawns } = build({
      env: () => ({ EUREKA_SPECTRUM_OFFSET: '7' })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })
    const hsg = findHsgGuard(spawns)
    expect(hsg).toBeTruthy()
    expect(flag(hsg!.args, '--port')).toBe('8786')
  })

  it('registerEurekaHsgIpc 注册 eureka-hsg:info 并返回 baseUrl/port', async () => {
    const { ipcMain } = await import('electron')
    const { registerEurekaHsgIpc } = await import('../eurekaHsgIpc')
    const handle = ipcMain.handle as unknown as {
      mock: { calls: Array<[string, (...args: unknown[]) => unknown]>; clear?: () => void }
    }
    handle.mock.calls.length = 0
    registerEurekaHsgIpc(() => ({ EUREKA_SPECTRUM_OFFSET: '3' }))
    expect(EUREKA_HSG_INFO_CHANNEL).toBe('eureka-hsg:info')
    const call = handle.mock.calls.find((item) => item[0] === EUREKA_HSG_INFO_CHANNEL)
    expect(call).toBeDefined()
    const info = (await call![1]({})) as { baseUrl: string; port: number }
    expect(info).toEqual({ baseUrl: 'http://127.0.0.1:8782', port: 8782 })
  })
})

describe('EurekaAuxServices · 失败只 WARN 不抛', () => {
  it('spawn 抛错 → ensure 正常 resolve，只 WARN 不抛', async () => {
    const { deps, warn } = build({
      spawn: () => {
        throw new Error('spawn boom')
      }
    })
    const svc = createEurekaAuxServices(deps)
    await expect(svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })).resolves.toBeUndefined()
    expect(warn).toHaveBeenCalled()
  })

  it('packaged 缺运行时（无 EUREKA_RUNTIME_ROOT）→ WARN 跳过，不 spawn（不假绿）', async () => {
    const { deps, spawns, warn } = build({ isPackaged: () => true, env: () => ({}) })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'packaged-bridge' })
    expect(spawns.length).toBe(0)
    expect(warn).toHaveBeenCalled()
  })
})

describe('EurekaAuxServices → madoka 未启用守卫', () => {
  it('madoka disabled → 不 spawn HSG/CUI 守护（chatbox 不拉 eureka 侧子系统）', async () => {
    const { deps, spawns } = build({
      fetch: async (url) => ({
        status: 200,
        json: async () => ({ data: { enabled: !url.includes('/api/madoka/state') } })
      })
    })
    const svc = createEurekaAuxServices(deps)
    await svc.ensure({ bridgeBaseUrl: 'http://127.0.0.1:9000', trigger: 'prewarm' })
    expect(spawns.length).toBe(0)
  })
})
