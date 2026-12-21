/**
 * BridgeProcessManager 通道 A 单测（不启真实桥 / 不依赖网络）。
 *
 * 2026-12-04 人类「授权」：packaged 桥有界重启看护 + CUI 目录同源。
 * 覆盖：
 * - 退出 → 1/2/4/8s 退避重启；窗口内 5 次后耗尽停止（显式 ERROR）；
 * - 稳定 ≥60s 后连续失败计数归零；
 * - stop() / 外部托管 / 运行时缺失 → 不重启；
 * - getOwnedPid 重启后更新；
 * - CUI env：dev / packaged / 显式 EUREKA_CUI_DATA_DIR 优先。
 */
import path, { win32 } from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import {
  BridgeProcessManager,
  resolveBridgeCuiDataDir,
  resolveBridgeLaunchSpec,
  type BridgeLaunchSpec
} from '../BridgeProcessManager'

interface FakeProc {
  pid: number
  exitCode: number | null
  killed: boolean
  handlers: Record<string, Array<(arg?: unknown) => void>>
  on: (event: string, cb: (arg?: unknown) => void) => FakeProc
  kill: () => boolean
  emit: (event: string, arg?: unknown) => void
}

function makeFakeProc(pid: number): FakeProc {
  const proc: FakeProc = {
    pid,
    exitCode: null,
    killed: false,
    handlers: {},
    on(event, cb) {
      ;(this.handlers[event] ||= []).push(cb)
      return this
    },
    kill() {
      this.killed = true
      return true
    },
    emit(event, arg) {
      for (const cb of this.handlers[event] || []) cb(arg)
    }
  }
  return proc
}

interface Timer {
  id: number
  cb: () => void
  ms: number
  cleared: boolean
  fired: boolean
}

interface SpawnCall {
  command: string
  args: string[]
  options: { cwd: string; env: NodeJS.ProcessEnv; windowsHide: boolean; stdio: unknown }
  proc: FakeProc
}

function harness(overrides: {
  spec?: BridgeLaunchSpec | null
  env?: Record<string, string | undefined>
  userDataDir?: string
} = {}) {
  let now = 1_000
  let nextTimerId = 1
  const spawns: SpawnCall[] = []
  const timers: Timer[] = []
  const logger = { info: vi.fn(), warn: vi.fn(), error: vi.fn() }
  const specRef: { value: BridgeLaunchSpec | null } = {
    value:
      overrides.spec === undefined
        ? {
            python: 'python',
            modulesRoot: path.join('P', 'modules'),
            moduleDir: path.join('P', 'modules', '模块0_核适配层'),
            cwd: path.join('P', 'modules'),
            packaged: false
          }
        : overrides.spec
  }
  const envRef = { value: overrides.env ?? {} }
  const userDataDir = overrides.userDataDir ?? path.join('U', 'userData')

  const manager = new BridgeProcessManager({
    env: () => envRef.value,
    spawnFn: (command, args, options) => {
      const proc = makeFakeProc(100 + spawns.length)
      spawns.push({ command, args, options, proc })
      return proc as unknown as import('node:child_process').ChildProcess
    },
    setTimeoutFn: (cb, ms) => {
      const timer: Timer = { id: nextTimerId++, cb, ms, cleared: false, fired: false }
      timers.push(timer)
      return timer.id
    },
    clearTimeoutFn: (handle) => {
      const timer = timers.find((t) => t.id === handle)
      if (timer) timer.cleared = true
    },
    nowFn: () => now,
    resolveSpecFn: () => specRef.value,
    readSidecarFn: () => null,
    getUserDataDir: () => userDataDir,
    logger
  })

  const pending = () => timers.filter((t) => !t.cleared && !t.fired)
  const fire = () => {
    const timer = pending()[0]
    if (!timer) return false
    timer.fired = true
    timer.cb()
    return true
  }
  const exitLatest = (code = 1) => {
    const spawn = spawns[spawns.length - 1]
    if (!spawn) return
    spawn.proc.exitCode = code
    spawn.proc.emit('exit', code)
  }
  return {
    manager,
    spawns,
    timers,
    logger,
    specRef,
    envRef,
    pending,
    fire,
    exitLatest,
    setNow: (value: number) => {
      now = value
    }
  }
}

describe('BridgeProcessManager · 有界重启看护', () => {
  it('退出 → 1s 退避重启；getOwnedPid 更新', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    expect(h.spawns.length).toBe(1)
    expect(h.manager.getOwnedPid()).toBe(h.spawns[0].proc.pid)

    h.exitLatest(1)
    const first = h.pending()[0]
    expect(first.ms).toBe(1_000)
    expect(h.fire()).toBe(true)
    expect(h.spawns.length).toBe(2)
    expect(h.manager.getOwnedPid()).toBe(h.spawns[1].proc.pid)
  })

  it('窗口内 5 次重启后耗尽 → 停止重试并显式 ERROR', () => {
    const h = harness()
    h.manager.spawn() // 初始 spawn 不计入重启预算
    for (let i = 0; i < 5; i += 1) {
      h.exitLatest(1)
      expect(h.fire()).toBe(true)
    }
    expect(h.spawns.length).toBe(6) // 初始 + 5 次重启
    h.exitLatest(1) // 第 6 次退出 → 预算耗尽
    expect(h.pending().length).toBe(0)
    expect(h.spawns.length).toBe(6)
    expect(h.logger.error).toHaveBeenCalledWith(
      expect.stringContaining('预算耗尽'),
      expect.anything()
    )
  })

  it('稳定存活 ≥60s 后连续失败计数归零（退避回到 1s）', () => {
    const h = harness()
    h.manager.spawn()
    h.exitLatest(1)
    expect(h.pending()[0].ms).toBe(1_000)
    h.fire() // 第 1 次重启（consecutive=1）
    h.setNow(1_000 + 60_000) // 新进程已稳定 ≥60s
    h.exitLatest(1)
    expect(h.pending()[0].ms).toBe(1_000) // 计数归零 → 回到首档退避
  })

  it('stop() 取消定时器且退出事件不再重启', () => {
    const h = harness()
    h.manager.spawn()
    const proc = h.spawns[0].proc
    h.manager.stop()
    expect(proc.killed).toBe(true)
    proc.emit('exit', 1)
    expect(h.pending().length).toBe(0)
    expect(h.spawns.length).toBe(1)
  })

  it('外部托管（EUREKA_BRIDGE_EXTERNAL=1）→ 退出不重启', () => {
    const h = harness({ env: { EUREKA_BRIDGE_EXTERNAL: '1' } })
    h.manager.spawn()
    h.exitLatest(1)
    expect(h.pending().length).toBe(0)
  })

  it('运行时缺失（resolveSpec=null）→ 退出不重启', () => {
    const h = harness()
    h.manager.spawn()
    h.specRef.value = null
    h.exitLatest(1)
    expect(h.pending().length).toBe(0)
    expect(h.logger.error).toHaveBeenCalled()
  })
})

describe('BridgeProcessManager · CUI 目录同源', () => {
  it('显式 EUREKA_CUI_DATA_DIR 优先', () => {
    const spec: BridgeLaunchSpec = {
      python: 'python',
      modulesRoot: path.join('P', 'modules'),
      moduleDir: path.join('P', 'modules', '模块0_核适配层'),
      cwd: path.join('P', 'modules'),
      packaged: true
    }
    const explicit = path.join('X', 'cui')
    const got = resolveBridgeCuiDataDir(spec, { EUREKA_CUI_DATA_DIR: explicit }, path.join('U', 'ud'))
    expect(got).toBe(path.resolve(explicit))
  })

  it('dev → <modulesRoot>/模块0_核适配层/data/cui（spawn env 断言）', () => {
    const h = harness()
    h.manager.spawn()
    const expected = path.join('P', 'modules', '模块0_核适配层', 'data', 'cui')
    expect(h.spawns[0].options.env.EUREKA_CUI_DATA_DIR).toBe(expected)
  })

  it('packaged → <userData>/eureka/cui', () => {
    const userData = path.join('U', 'AppData', 'eureka')
    const spec: BridgeLaunchSpec = {
      python: 'python',
      modulesRoot: path.join('P', 'runtime', 'modules'),
      moduleDir: path.join('P', 'runtime', 'modules', '模块0_核适配层'),
      cwd: path.join('P', 'runtime'),
      packaged: true
    }
    const h = harness({ spec, userDataDir: userData })
    h.manager.spawn()
    expect(h.spawns[0].options.env.EUREKA_CUI_DATA_DIR).toBe(
      path.join(userData, 'eureka', 'cui')
    )
  })
})


describe('BridgeProcessManager · 可诊断性（stderr 落盘）', () => {
  it('spawn 使用管道并把 stdout/stderr 指到 bridge_stderr.log（不再 stdio:ignore）', () => {
    const h = harness()
    h.manager.spawn()
    expect(h.spawns[0].options.stdio).toEqual(['ignore', 'pipe', 'pipe'])
    const logPath = h.manager.getStderrLogPath()
    expect(logPath).toBeTruthy()
    expect(String(logPath)).toContain('bridge_stderr.log')
  })
})

describe('BridgeProcessManager · packaged runtime 接线（runtimePaths）', () => {
  it('resolveBridgeLaunchSpec：packaged 使用 runtime 根 + bundled python + userData/eureka/bridge cwd', () => {
    const runtimeRoot = 'C:\\bundle'
    const userData = 'C:\\UD'
    const env = { EUREKA_IS_PACKAGED: '1', EUREKA_RUNTIME_ROOT: runtimeRoot, EUREKA_USER_DATA_DIR: userData }
    const modulesRoot = path.join(runtimeRoot, 'modules')
    const moduleDir = path.join(modulesRoot, '模块0_核适配层')
    const python = win32.join(
      runtimeRoot,
      'python',
      process.platform === 'win32' ? 'python.exe' : win32.join('bin', 'python3')
    )
    const spec = resolveBridgeLaunchSpec(env, (p) => p === moduleDir || p === python)
    expect(spec).toBeTruthy()
    expect(spec!.python).toBe(python)
    expect(spec!.modulesRoot).toBe(modulesRoot)
    expect(spec!.cwd).toBe(path.join(userData, 'eureka', 'bridge'))
    expect(spec!.cwd).not.toContain(runtimeRoot)
    expect(spec!.packaged).toBe(true)
    expect(spec!.runtimeRoot).toBe(runtimeRoot)
  })

  it('packaged spawn：先 mkdir 可写 cwd（<userData>/eureka/bridge），不写 runtimeRoot', () => {
    const runtimeRoot = 'C:\\bundle'
    const userData = 'C:\\UD'
    const writableCwd = path.join(userData, 'eureka', 'bridge')
    const modulesRoot = path.join(runtimeRoot, 'modules')
    const spec: BridgeLaunchSpec = {
      python: 'p',
      modulesRoot,
      moduleDir: path.join(modulesRoot, '模块0_核适配层'),
      cwd: writableCwd,
      packaged: true,
      runtimeRoot
    }
    const h = harness({
      spec,
      env: { EUREKA_IS_PACKAGED: '1', EUREKA_RUNTIME_ROOT: runtimeRoot, EUREKA_USER_DATA_DIR: userData }
    })
    h.manager.spawn()
    expect(h.spawns.length).toBe(1)
    expect(h.spawns[0].options.cwd).toBe(writableCwd)
    expect(h.spawns[0].options.cwd).not.toContain(runtimeRoot)
  })

  it('packaged spawn env：PATH 前置 bundled 工具目录 + PYTHONNOUSERSITE=1 + PYTHONPATH 前置 modulesRoot', () => {
    const runtimeRoot = 'C:\\bundle'
    const modulesRoot = path.join(runtimeRoot, 'modules')
    const spec: BridgeLaunchSpec = {
      python: 'p',
      modulesRoot,
      moduleDir: path.join(modulesRoot, '模块0_核适配层'),
      cwd: runtimeRoot,
      packaged: true,
      runtimeRoot
    }
    const h = harness({
      spec,
      env: {
        EUREKA_IS_PACKAGED: '1',
        EUREKA_RUNTIME_ROOT: runtimeRoot,
        PATH: 'C:\\Windows',
        PYTHONPATH: 'C:\\orig-py'
      }
    })
    h.manager.spawn()
    const env = h.spawns[0].options.env as Record<string, string>
    const parts = env.PATH.split(';')
    expect(parts[0]).toBe(win32.join(runtimeRoot, 'python'))
    expect(parts).toContain(win32.join(runtimeRoot, 'node'))
    expect(parts).toContain(win32.join(runtimeRoot, 'git', 'cmd'))
    expect(parts).toContain(win32.join(runtimeRoot, 'llama', 'cpu'))
    expect(parts).toContain('C:\\Windows')
    expect(env.PYTHONNOUSERSITE).toBe('1')
    expect(env.PYTHONDONTWRITEBYTECODE).toBe('1')
    expect(env.PYTHONPATH).toContain(win32.join(runtimeRoot, 'modules'))
    expect(env.PYTHONPATH).toContain('C:\\orig-py')
  })

  it('dev spawn env：缺省 system 模式不前置 bundled 工具目录 / 不设 PYTHONNOUSERSITE', () => {
    const h = harness({ env: { PATH: 'C:\\Windows' } })
    h.manager.spawn()
    const env = h.spawns[0].options.env as Record<string, string>
    expect(env.PATH).toBe('C:\\Windows')
    expect(env.PYTHONNOUSERSITE).toBeUndefined()
  })

  it('spawn env 透传 EUREKA_PROVIDER_KEYS_PATH / EUREKA_USER_DATA_DIR（桥侧读 overlay 用）', () => {
    const keysPath = 'C:\\UD\\eureka\\provider\\provider_keys.json'
    const h = harness({
      env: {
        EUREKA_PROVIDER_KEYS_PATH: keysPath,
        EUREKA_USER_DATA_DIR: 'C:\\UD'
      }
    })
    h.manager.spawn()
    const env = h.spawns[0].options.env as Record<string, string>
    expect(env.EUREKA_PROVIDER_KEYS_PATH).toBe(keysPath)
    expect(env.EUREKA_USER_DATA_DIR).toBe('C:\\UD')
  })
})
