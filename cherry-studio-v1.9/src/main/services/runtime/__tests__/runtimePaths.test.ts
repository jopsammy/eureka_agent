import { describe, expect, it } from 'vitest'

import {
  buildHostSubprocessEnv,
  buildRuntimeEnv,
  buildSubprocessRuntimeEnv,
  resolveAppRoot,
  resolveEffectiveRuntimeMode,
  resolveProjectRoot,
  resolveRuntimeMode,
  resolveRuntimeRoot,
  resolveToolPaths,
  type EnvLike,
  type ResolveToolPathsResult
} from '../runtimePaths'

const WIN = 'win32'
const RUNTIME_ROOT = 'C:\\app\\resources\\runtime'

function tools(overrides: Partial<{ mode: 'bundled' | 'system' | 'hybrid'; env: EnvLike }> = {}) {
  return resolveToolPaths({
    runtimeRoot: RUNTIME_ROOT,
    mode: overrides.mode ?? 'bundled',
    env: overrides.env ?? {},
    platform: WIN
  })
}

describe('F44-B 三层根', () => {
  it('RD-0 resolveRuntimeRoot：dev = <appRoot>/resources/runtime', () => {
    const root = resolveRuntimeRoot({ isPackaged: false, appRoot: 'C:\\app', platform: WIN, env: {} })
    expect(root).toBe('C:\\app\\resources\\runtime')
  })

  it('RD-0 resolveRuntimeRoot：packaged = <resourcesPath>/runtime', () => {
    const root = resolveRuntimeRoot({
      isPackaged: true,
      resourcesPath: 'C:\\Program Files\\Eureka\\resources',
      platform: WIN,
      env: {}
    })
    expect(root).toBe('C:\\Program Files\\Eureka\\resources\\runtime')
  })

  it('RD-0 EUREKA_RUNTIME_ROOT 覆盖优先', () => {
    const root = resolveRuntimeRoot({
      isPackaged: true,
      resourcesPath: 'C:\\x\\resources',
      platform: WIN,
      env: { EUREKA_RUNTIME_ROOT: ' D:\\custom\\runtime ' }
    })
    expect(root).toBe('D:\\custom\\runtime')
  })

  it('RD-1 projectRoot 取 EUREKA_PROJECT_ROOT，且不等于 appRoot', () => {
    const appRoot = resolveAppRoot({ isPackaged: false, appRoot: 'C:\\app', platform: WIN, env: {} })
    const projectRoot = resolveProjectRoot({
      isPackaged: false,
      appRoot: 'C:\\app',
      platform: WIN,
      env: { EUREKA_PROJECT_ROOT: 'D:\\user-project' }
    })
    expect(projectRoot).toBe('D:\\user-project')
    expect(projectRoot).not.toBe(appRoot)
  })

  it('RD-1 RED 红线：缺 projectRoot 时不得静默回退为 appRoot（必须抛错）', () => {
    expect(() =>
      resolveProjectRoot({ isPackaged: true, resourcesPath: 'C:\\app\\resources', platform: WIN, env: {} })
    ).toThrow(/拒绝回退为 appRoot/)
  })
})

describe('F44-B 运行时模式', () => {
  it('缺省 bundled', () => {
    expect(resolveRuntimeMode({})).toBe('bundled')
  })

  it('合法三值透传（大小写/空白容错）', () => {
    expect(resolveRuntimeMode({ EUREKA_RUNTIME_MODE: ' system ' })).toBe('system')
    expect(resolveRuntimeMode({ EUREKA_RUNTIME_MODE: 'HYBRID' })).toBe('hybrid')
    expect(resolveRuntimeMode({ EUREKA_RUNTIME_MODE: 'bundled' })).toBe('bundled')
  })

  it('非法值回落 bundled', () => {
    expect(resolveRuntimeMode({ EUREKA_RUNTIME_MODE: 'nonsense' })).toBe('bundled')
  })
})

describe('F44-B 工具路径解析', () => {
  it('bundled：win32 使用 runtimeRoot 内二进制', () => {
    const r = tools({ mode: 'bundled' })
    expect(r.python).toMatchObject({ source: 'bundled', path: 'C:\\app\\resources\\runtime\\python\\python.exe' })
    expect(r.node).toMatchObject({ source: 'bundled', path: 'C:\\app\\resources\\runtime\\node\\node.exe' })
    expect(r.git).toMatchObject({ source: 'bundled', path: 'C:\\app\\resources\\runtime\\git\\cmd\\git.exe' })
    expect(r.llama).toMatchObject({ source: 'bundled', path: 'C:\\app\\resources\\runtime\\llama\\cpu\\llama-server.exe' })
  })

  it('RD-2 system：source=system 且不返回 bundled 绝对路径', () => {
    const r = tools({ mode: 'system' })
    expect(r.python).toMatchObject({ source: 'system', path: 'python' })
    expect(r.node).toMatchObject({ source: 'system', path: 'node' })
    expect(r.git).toMatchObject({ source: 'system', path: 'git' })
    expect(r.llama).toMatchObject({ source: 'system', path: 'llama-server' })
    for (const tool of [r.python, r.node, r.git, r.llama]) {
      expect(tool.path).not.toContain('runtime')
    }
  })

  it('RD-3 逐运行时 env 覆盖优先级最高（三 mode 一致）', () => {
    for (const mode of ['bundled', 'system', 'hybrid'] as const) {
      const r = tools({ mode, env: { EUREKA_PYTHON: ' D:\\py\\python.exe ' } })
      expect(r.python).toMatchObject({ source: 'env', path: 'D:\\py\\python.exe' })
    }
  })

  it('hybrid：bundled 不可用 → 回落 system；可用 → bundled', () => {
    const missing = resolveToolPaths({
      runtimeRoot: RUNTIME_ROOT,
      mode: 'hybrid',
      platform: WIN,
      env: {},
      isAvailable: (p) => !p.includes('python.exe')
    })
    expect(missing.python).toMatchObject({ source: 'system', path: 'python' })
    expect(missing.node).toMatchObject({ source: 'bundled' })

    const available = tools({ mode: 'hybrid' })
    expect(available.python).toMatchObject({ source: 'bundled' })
  })

  it('平台键：darwin/linux 使用 bin 布局且无 .exe', () => {
    for (const platform of ['darwin', 'linux'] as const) {
      const r = resolveToolPaths({ runtimeRoot: '/app/resources/runtime', mode: 'bundled', platform, env: {} })
      expect(r.python.path).toBe('/app/resources/runtime/python/bin/python3')
      expect(r.node.path).toBe('/app/resources/runtime/node/bin/node')
      expect(r.git.path).toBe('/app/resources/runtime/git/bin/git')
      expect(r.llama.path).toBe('/app/resources/runtime/llama/cpu/llama-server')
      expect(r.python.path).not.toContain('.exe')
    }
  })

  it('llama backends 顺序固定 CUDA→Vulkan→CPU', () => {
    const r = tools()
    expect(r.llama.backends.map((b) => b.backend)).toEqual(['cuda', 'vulkan', 'cpu'])
    expect(r.llama.backends[0].path).toContain('\\llama\\cuda\\')
  })
})

describe('F44-B buildRuntimeEnv（只注入子进程）', () => {
  function makeTools(): ResolveToolPathsResult {
    return tools({ mode: 'bundled' })
  }

  it('RD-4 不修改传入 env / 全局 PATH；返回对象 PATH 前置且保留原 PATH', () => {
    const base: EnvLike = { PATH: 'C:\\Windows', KEEP: 'yes' }
    const before = { ...base }
    const out = buildRuntimeEnv({
      env: base,
      mode: 'bundled',
      runtimeRoot: RUNTIME_ROOT,
      toolPaths: makeTools(),
      platform: WIN
    })

    expect(base).toEqual(before)
    expect(base.PATH).toBe('C:\\Windows')
    expect(out.KEEP).toBe('yes')
    const parts = out.PATH.split(';')
    expect(parts).toContain('C:\\Windows')
    expect(parts[0]).toBe('C:\\app\\resources\\runtime\\python')
    expect(parts).toContain('C:\\app\\resources\\runtime\\node')
    expect(parts).toContain('C:\\app\\resources\\runtime\\git\\cmd')
    expect(parts).toContain('C:\\app\\resources\\runtime\\llama\\cpu')
    // P-28 D：win32 bundled git 额外前置 git/usr/bin，且紧随 git/cmd 之后
    const gitCmdIdx = parts.indexOf('C:\\app\\resources\\runtime\\git\\cmd')
    const gitUsrBinIdx = parts.indexOf('C:\\app\\resources\\runtime\\git\\usr\\bin')
    expect(gitUsrBinIdx).toBe(gitCmdIdx + 1)
  })

  it('P-28 D：win32 bundled/hybrid(bundled git) 前置 git/usr/bin；system / 非 win32 不额外加', () => {
    // hybrid 且 bundled git 可用 → 加 usr/bin
    const hybridBundled = buildRuntimeEnv({
      env: { PATH: 'C:\\Windows' },
      mode: 'hybrid',
      runtimeRoot: RUNTIME_ROOT,
      toolPaths: resolveToolPaths({
        runtimeRoot: RUNTIME_ROOT,
        mode: 'hybrid',
        platform: WIN,
        env: {},
        isAvailable: () => true
      }),
      platform: WIN
    })
    const hyParts = hybridBundled.PATH.split(';')
    expect(hyParts).toContain('C:\\app\\resources\\runtime\\git\\cmd')
    expect(hyParts).toContain('C:\\app\\resources\\runtime\\git\\usr\\bin')
    expect(hyParts.indexOf('C:\\app\\resources\\runtime\\git\\usr\\bin')).toBe(
      hyParts.indexOf('C:\\app\\resources\\runtime\\git\\cmd') + 1
    )

    // hybrid 且 git 回落 system → 不加 usr/bin（也不加 git/cmd）
    const hybridSystemGit = buildRuntimeEnv({
      env: { PATH: 'C:\\Windows' },
      mode: 'hybrid',
      runtimeRoot: RUNTIME_ROOT,
      toolPaths: resolveToolPaths({
        runtimeRoot: RUNTIME_ROOT,
        mode: 'hybrid',
        platform: WIN,
        env: {},
        isAvailable: (p) => !p.includes('git')
      }),
      platform: WIN
    })
    const hySysParts = hybridSystemGit.PATH.split(';')
    expect(hySysParts).not.toContain('C:\\app\\resources\\runtime\\git\\cmd')
    expect(hySysParts).not.toContain('C:\\app\\resources\\runtime\\git\\usr\\bin')

    // system mode → 不额外加
    const sys = buildRuntimeEnv({
      env: { PATH: 'C:\\Windows' },
      mode: 'system',
      runtimeRoot: RUNTIME_ROOT,
      toolPaths: tools({ mode: 'system' }),
      platform: WIN
    })
    expect(sys.PATH).toBe('C:\\Windows')

    // 非 win32（linux bundled）→ 不加 git/usr/bin
    const linux = buildRuntimeEnv({
      env: { PATH: '/usr/bin' },
      mode: 'bundled',
      runtimeRoot: '/app/resources/runtime',
      toolPaths: resolveToolPaths({
        runtimeRoot: '/app/resources/runtime',
        mode: 'bundled',
        platform: 'linux',
        env: {}
      }),
      platform: 'linux'
    })
    expect(linux.PATH).not.toContain('/app/resources/runtime/git/usr/bin')
  })

  it('bundled：PYTHONPATH 前置 runtimeRoot/modules 且 PYTHONNOUSERSITE=1', () => {
    const out = buildRuntimeEnv({
      env: {},
      mode: 'bundled',
      runtimeRoot: RUNTIME_ROOT,
      toolPaths: makeTools(),
      platform: WIN
    })
    expect(out.PYTHONPATH).toBe('C:\\app\\resources\\runtime\\modules')
    expect(out.PYTHONNOUSERSITE).toBe('1')
    expect(out.PYTHONDONTWRITEBYTECODE).toBe('1')
    expect(out.EUREKA_RUNTIME_MODE).toBe('bundled')
    expect(out.EUREKA_RUNTIME_ROOT).toBe(RUNTIME_ROOT)
  })

  it('system：不前置工具目录、不强制 PYTHONNOUSERSITE', () => {
    const out = buildRuntimeEnv({
      env: { PATH: 'C:\\Windows' },
      mode: 'system',
      runtimeRoot: RUNTIME_ROOT,
      toolPaths: tools({ mode: 'system' }),
      platform: WIN
    })
    expect(out.PATH).toBe('C:\\Windows')
    expect(out.PYTHONNOUSERSITE).toBeUndefined()
    expect(out.PYTHONDONTWRITEBYTECODE).toBeUndefined()
  })

  it('posix 分隔符 = ":"', () => {
    const out = buildRuntimeEnv({
      env: { PATH: '/usr/bin' },
      mode: 'bundled',
      runtimeRoot: '/app/resources/runtime',
      toolPaths: resolveToolPaths({ runtimeRoot: '/app/resources/runtime', mode: 'bundled', platform: 'linux', env: {} }),
      platform: 'linux'
    })
    expect(out.PATH.split(':')).toContain('/usr/bin')
    expect(out.PYTHONPATH).toBe('/app/resources/runtime/modules')
  })
})

describe('子进程 env 接线 helper（buildSubprocessRuntimeEnv）', () => {
  it('packaged bundled：PATH 前置 bundled 工具目录；PYTHONPATH 前置 modulesDir 且保留原值；PYTHONNOUSERSITE=1', () => {
    const base: EnvLike = { PATH: 'C:\\Windows', PYTHONPATH: 'C:\\orig-py', KEEP: 'yes' }
    const before = { ...base }
    const out = buildSubprocessRuntimeEnv({
      env: base,
      isPackaged: true,
      runtimeRoot: RUNTIME_ROOT,
      modulesDir: 'C:\\bundle\\modules',
      platform: WIN
    })
    expect(base).toEqual(before)
    expect(out.KEEP).toBe('yes')
    const parts = out.PATH.split(';')
    expect(parts[0]).toBe('C:\\app\\resources\\runtime\\python')
    expect(parts).toContain('C:\\app\\resources\\runtime\\node')
    expect(parts).toContain('C:\\app\\resources\\runtime\\git\\cmd')
    expect(parts).toContain('C:\\app\\resources\\runtime\\git\\usr\\bin')
    expect(parts).toContain('C:\\app\\resources\\runtime\\llama\\cpu')
    expect(parts).toContain('C:\\Windows')
    expect(out.PYTHONPATH).toBe('C:\\bundle\\modules;C:\\orig-py')
    expect(out.PYTHONNOUSERSITE).toBe('1')
    expect(out.EUREKA_RUNTIME_MODE).toBe('bundled')
    expect(out.EUREKA_RUNTIME_ROOT).toBe(RUNTIME_ROOT)
  })

  it('dev 缺省 system：不前置工具目录、不强制 PYTHONNOUSERSITE；显式 EUREKA_PYTHON 仍覆盖', () => {
    const out = buildSubprocessRuntimeEnv({
      env: { PATH: 'C:\\Windows' },
      isPackaged: false,
      runtimeRoot: RUNTIME_ROOT,
      modulesDir: 'C:\\proj\\modules',
      platform: WIN
    })
    expect(out.PATH).toBe('C:\\Windows')
    expect(out.PYTHONNOUSERSITE).toBeUndefined()
    expect(out.EUREKA_RUNTIME_MODE).toBe('system')
    expect(out.PYTHONPATH).toBe('C:\\proj\\modules')

    const withOverride = buildSubprocessRuntimeEnv({
      env: { PATH: 'C:\\Windows', EUREKA_PYTHON: 'D:\\py\\python.exe' },
      isPackaged: false,
      runtimeRoot: RUNTIME_ROOT,
      modulesDir: 'C:\\proj\\modules',
      platform: WIN
    })
    // 显式 env 覆盖的绝对工具路径（D:\py\python.exe）前置其目录；不得前置任何 bundled 目录
    expect(withOverride.PATH).toBe('D:\\py;C:\\Windows')
    expect(withOverride.PATH).not.toContain('resources\\runtime')
  })

  it('resolveEffectiveRuntimeMode：显式 mode 优先；packaged 缺省 bundled；dev 缺省 system', () => {
    expect(
      resolveEffectiveRuntimeMode({ env: { EUREKA_RUNTIME_MODE: 'hybrid' }, isPackaged: false, runtimeRoot: RUNTIME_ROOT })
    ).toBe('hybrid')
    expect(resolveEffectiveRuntimeMode({ env: {}, isPackaged: true, runtimeRoot: RUNTIME_ROOT })).toBe('bundled')
    expect(resolveEffectiveRuntimeMode({ env: {}, isPackaged: false, runtimeRoot: RUNTIME_ROOT })).toBe('system')
  })

  it('不修改全局 process.env.PATH', () => {
    const original = process.env.PATH
    buildSubprocessRuntimeEnv({
      env: { PATH: 'C:\\Windows' },
      isPackaged: true,
      runtimeRoot: RUNTIME_ROOT,
      platform: WIN
    })
    expect(process.env.PATH).toBe(original)
  })
})

describe('H3 buildHostSubprocessEnv（TUI / humanTerminal / llama 宿主子进程 env）', () => {
  it('packaged：PATH 前置 bundled 工具目录（含 MinGit usr/bin → sh/bash 可解析）+ PYTHONDONTWRITEBYTECODE；不改传入 env', () => {
    const base: EnvLike = { PATH: 'C:\\Windows', KEEP: 'yes', EUREKA_RUNTIME_ROOT: RUNTIME_ROOT }
    const before = { ...base }
    const out = buildHostSubprocessEnv({ env: base, isPackaged: true, platform: WIN })
    expect(base).toEqual(before)
    const parts = String(out.PATH).split(';')
    expect(parts[0]).toBe('C:\\app\\resources\\runtime\\python')
    expect(parts).toContain('C:\\app\\resources\\runtime\\node')
    expect(parts).toContain('C:\\app\\resources\\runtime\\git\\cmd')
    expect(parts).toContain('C:\\app\\resources\\runtime\\git\\usr\\bin')
    expect(parts).toContain('C:\\app\\resources\\runtime\\llama\\cpu')
    expect(parts).toContain('C:\\Windows')
    // MinGit usr/bin 紧随 git/cmd：sh.exe / bash.exe 由该目录解析（纯 env 断言）
    expect(parts.indexOf('C:\\app\\resources\\runtime\\git\\usr\\bin')).toBe(
      parts.indexOf('C:\\app\\resources\\runtime\\git\\cmd') + 1
    )
    expect(out.KEEP).toBe('yes')
    expect(out.PYTHONDONTWRITEBYTECODE).toBe('1')
  })

  it('dev：原样返回浅拷贝（PATH 不变、无 bundled 注入）', () => {
    const out = buildHostSubprocessEnv({
      env: { PATH: 'C:\\Windows', KEEP: 'yes' },
      isPackaged: false,
      runtimeRoot: RUNTIME_ROOT
    })
    expect(out).toEqual({ PATH: 'C:\\Windows', KEEP: 'yes' })
    expect(out.PYTHONDONTWRITEBYTECODE).toBeUndefined()
  })

  it('packaged 缺 runtimeRoot：不伪造 bundled 路径（原样返回）', () => {
    const out = buildHostSubprocessEnv({ env: { PATH: 'C:\\Windows' }, isPackaged: true })
    expect(out).toEqual({ PATH: 'C:\\Windows' })
  })
})
