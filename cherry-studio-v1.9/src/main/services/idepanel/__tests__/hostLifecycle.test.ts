/**
 * HostLifecycle 单元测试（假 fork 句柄 + 可控时钟，手法 3/4）。
 * 退避窗口为确定性定时器（1s/2s/4s… cap 30s，clocks.ts 标定），断言精确到毫秒边界。
 * 注：tests/main.setup.ts 的 node:path mock 以 '/' join——期望值经同一 join 构造保持一致。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  CRASH_SIGNATURE_EXIT_CODE,
  CRASH_SIGNATURE_SWITCH_THRESHOLD,
  WATCHDOG_QUIESCE_AFTER_CONSECUTIVE_FAILURES,
  WATCHDOG_RESTART_BACKOFF_BASE_MS
} from '@watcher-host'

vi.mock('electron', () => ({
  app: { isPackaged: false, getAppPath: vi.fn(() => '/repo/cherry-studio-v1.9') },
  utilityProcess: { fork: vi.fn() }
}))

import { join } from 'node:path'

import {
  HostLifecycle,
  resolveHostEntryPath,
  type HostChildHandle,
  type HostLifecycleEvents
} from '../watcher/client/hostLifecycle'

class FakeChild implements HostChildHandle {
  readonly pid = 4321
  readonly posted: unknown[] = []
  readonly kill = vi.fn()
  private readonly ls: Record<string, Array<(arg?: unknown) => void>> = { spawn: [], exit: [], message: [] }
  on(event: 'spawn' | 'exit' | 'message', listener: (arg?: unknown) => void): void {
    this.ls[event].push(listener)
  }
  emit(event: 'spawn' | 'exit' | 'message', arg?: unknown): void {
    for (const cb of this.ls[event]) cb(arg)
  }
  postMessage(message: unknown): void {
    this.posted.push(message)
  }
}

describe('resolveHostEntryPath 双形态解析（B0 扩面）', () => {
  const DEV_JS = join('/repo/cherry-studio-v1.9', '..', 'modules', '模块9_IDE监视宿主', 'dist', 'host', 'watcherHost.js')
  const DEV_CJS = join('/repo/cherry-studio-v1.9', '..', 'modules', '模块9_IDE监视宿主', 'dist', 'host', 'watcherHost.cjs')

  it('env override 优先', () => {
    const r = resolveHostEntryPath({
      envOverride: '/custom/host.js',
      isPackaged: false,
      appPath: '/repo/cherry-studio-v1.9',
      exists: (p) => p === '/custom/host.js'
    })
    expect(r).toMatchObject({ entryPath: '/custom/host.js', form: 'env-override' })
  })

  it('prod 形态 = resourcesPath/watcher-host/，.js 缺失兜底 .cjs', () => {
    const r = resolveHostEntryPath({
      isPackaged: true,
      resourcesPath: '/res',
      appPath: '/x',
      exists: (p) => p.endsWith('.cjs')
    })
    expect(r.entryPath).toBe(join('/res', 'watcher-host', 'watcherHost.cjs'))
    expect(r.form).toBe('prod')
    expect(r.tried).toHaveLength(2)
  })

  it('dev 形态 = 模块9 dist/host/，.js 缺失兜底 .cjs', () => {
    const r = resolveHostEntryPath({
      isPackaged: false,
      appPath: '/repo/cherry-studio-v1.9',
      exists: (p) => p === DEV_CJS
    })
    expect(r).toMatchObject({ entryPath: DEV_CJS, form: 'dev' })
    expect(r.tried).toEqual([DEV_JS, DEV_CJS])
  })

  it('全候选缺失 → 显式 throw（fail-visible，R-A 红锚形态不假就绪）', () => {
    expect(() =>
      resolveHostEntryPath({ isPackaged: false, appPath: '/repo/cherry-studio-v1.9', exists: () => false })
    ).toThrow(/fork 入口缺失/)
  })
})

// ---------------------------------------------------------------------------
// R8-6（2026-10-07）：offset 实例宿主入口路径漂移修复。
// 背景：K5 构建面隔离后 offset 实例经 ELECTRON_ENTRY=out-offset-N/main/index.js 拉起 ⇒
// Electron appPath=out-offset-N/main（start_dev_dev-100.log 01:21 tried 路径实证），既有
// dev 候选 join(appPath,'..','modules',…) 解析到 out-offset-N/modules/…（不存在）→
// watch-roots 抛「fork 入口缺失」。修复 = EUREKA_PROJECT_ROOT 派生优先（start_dev.py 注入）
// + appPath 逐级上溯兜底（out-*/main → 3 级到工程根）。
// 红先证：改前实现（无 projectRoot 候选、仅 1 级上溯）→ 本块 offset 用例 throw（红）。
// ---------------------------------------------------------------------------
describe('R8-6 offset 实例宿主入口路径漂移修复（EUREKA_PROJECT_ROOT 派生 + appPath 逐级上溯）', () => {
  const PROJECT_ROOT = '/repo'
  const OFFSET_APP_PATH = join('/repo/cherry-studio-v1.9', 'out-offset-100', 'main')
  const PROJECT_ROOT_JS = join(PROJECT_ROOT, 'modules', '模块9_IDE监视宿主', 'dist', 'host', 'watcherHost.js')
  const BASELINE_CJS = join(
    '/repo/cherry-studio-v1.9',
    '..',
    'modules',
    '模块9_IDE监视宿主',
    'dist',
    'host',
    'watcherHost.cjs'
  )

  it('offset 形态 → 命中 EUREKA_PROJECT_ROOT 派生（修复主判据）', () => {
    const r = resolveHostEntryPath({
      isPackaged: false,
      appPath: OFFSET_APP_PATH,
      projectRoot: PROJECT_ROOT,
      exists: (p) => p === PROJECT_ROOT_JS
    })
    expect(r).toMatchObject({ entryPath: PROJECT_ROOT_JS, form: 'dev' })
  })

  it('env override 优先于 projectRoot 派生（双保险次序不变）', () => {
    const r = resolveHostEntryPath({
      envOverride: '/custom/host.js',
      isPackaged: false,
      appPath: OFFSET_APP_PATH,
      projectRoot: PROJECT_ROOT,
      exists: () => true
    })
    expect(r).toMatchObject({ entryPath: '/custom/host.js', form: 'env-override' })
  })

  it('offset 形态且 projectRoot 缺席 → appPath 逐级上溯（../../..）兜底命中', () => {
    const UP3_JS = join(
      OFFSET_APP_PATH,
      '..',
      '..',
      '..',
      'modules',
      '模块9_IDE监视宿主',
      'dist',
      'host',
      'watcherHost.js'
    )
    const r = resolveHostEntryPath({ isPackaged: false, appPath: OFFSET_APP_PATH, exists: (p) => p === UP3_JS })
    expect(r).toMatchObject({ entryPath: UP3_JS, form: 'dev' })
  })

  it('projectRoot 在场但全缺失 → 仍显式 throw（fail-visible 不假就绪）', () => {
    expect(() =>
      resolveHostEntryPath({
        isPackaged: false,
        appPath: OFFSET_APP_PATH,
        projectRoot: PROJECT_ROOT,
        exists: () => false
      })
    ).toThrow(/fork 入口缺失/)
  })

  it('基线形态不回归：projectRoot 在场时基线派生依旧可达（.js 缺 → .cjs 兜底）', () => {
    const r = resolveHostEntryPath({
      isPackaged: false,
      appPath: '/repo/cherry-studio-v1.9',
      projectRoot: PROJECT_ROOT,
      exists: (p) => p === BASELINE_CJS
    })
    expect(r).toMatchObject({ entryPath: BASELINE_CJS, form: 'dev' })
  })
})

describe('HostLifecycle 退避/熔断/崩溃签名', () => {
  let children: FakeChild[]
  let events: HostLifecycleEvents & {
    onChildSpawn: ReturnType<typeof vi.fn>
    onChildExit: ReturnType<typeof vi.fn>
    onStateChange: ReturnType<typeof vi.fn>
    onCrashSignatureSwitch: ReturnType<typeof vi.fn>
    onTimeline: ReturnType<typeof vi.fn>
  }
  let lc: HostLifecycle

  beforeEach(() => {
    vi.useFakeTimers()
    children = []
    events = {
      onChildSpawn: vi.fn(),
      onChildExit: vi.fn(),
      onStateChange: vi.fn(),
      onCrashSignatureSwitch: vi.fn(),
      onTimeline: vi.fn()
    }
    lc = new HostLifecycle(events, {
      resolveEntry: () => '/fake/watcherHost.js',
      forkImpl: () => {
        const c = new FakeChild()
        children.push(c)
        return c
      }
    })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('start → fork + spawn → RUNNING；重复 start 幂等', () => {
    lc.start()
    expect(children).toHaveLength(1)
    children[0].emit('spawn')
    expect(events.onStateChange).toHaveBeenCalledWith('RUNNING')
    expect(events.onChildSpawn).toHaveBeenCalledTimes(1)
    lc.start()
    expect(children).toHaveLength(1)
  })

  it('非预期退出 → BACKOFF 1s → 重启；再败 → 2s（指数基数标定）', () => {
    lc.start()
    children[0].emit('spawn')
    children[0].emit('exit', 1)
    expect(events.onStateChange).toHaveBeenCalledWith('BACKOFF')
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS - 1)
    expect(children).toHaveLength(1)
    vi.advanceTimersByTime(1)
    expect(children).toHaveLength(2)
    children[1].emit('spawn')
    children[1].emit('exit', 1)
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS)
    expect(children).toHaveLength(2) // 第二次退避 2s，1s 时不动
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS)
    expect(children).toHaveLength(3)
  })

  it('崩溃签名 3221226505 连发 2 次 → onCrashSignatureSwitch（B2.3-R2③）', () => {
    lc.start()
    children[0].emit('spawn')
    children[0].emit('exit', CRASH_SIGNATURE_EXIT_CODE)
    expect(events.onCrashSignatureSwitch).not.toHaveBeenCalled()
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS)
    children[1].emit('spawn')
    children[1].emit('exit', CRASH_SIGNATURE_EXIT_CODE)
    expect(events.onCrashSignatureSwitch).toHaveBeenCalledTimes(1)
    expect(events.onCrashSignatureSwitch).toHaveBeenCalledWith(CRASH_SIGNATURE_SWITCH_THRESHOLD)
  })

  it('连续失败 5 次 → QUIESCED 熔断，停自动重启', () => {
    lc.start()
    children[0].emit('spawn')
    for (let i = 0; i < WATCHDOG_QUIESCE_AFTER_CONSECUTIVE_FAILURES; i++) {
      children[children.length - 1].emit('exit', 1)
      vi.advanceTimersByTime(31_000) // 越过当次退避（cap 30s）
      const next = children[children.length - 1]
      if (i < WATCHDOG_QUIESCE_AFTER_CONSECUTIVE_FAILURES - 1) next.emit('spawn')
    }
    expect(events.onStateChange).toHaveBeenCalledWith('QUIESCED')
    const forks = children.length
    vi.advanceTimersByTime(120_000)
    expect(children).toHaveLength(forks) // 熔断后零重启
  })

  it('stop：宽限后 kill 兜底；退出置 STOPPED 且不再重启', () => {
    lc.start()
    children[0].emit('spawn')
    lc.stop(2000)
    vi.advanceTimersByTime(2000)
    expect(children[0].kill).toHaveBeenCalledTimes(1)
    children[0].emit('exit', 0)
    expect(events.onStateChange).toHaveBeenLastCalledWith('STOPPED')
    vi.advanceTimersByTime(60_000)
    expect(children).toHaveLength(1)
  })

  it('requestRestart（看门狗判挂处置）：杀当前子进程，exit 走统一退避路径', () => {
    lc.start()
    children[0].emit('spawn')
    lc.requestRestart('watchdog-hang')
    expect(children[0].kill).toHaveBeenCalledTimes(1)
    children[0].emit('exit', null)
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS)
    expect(children).toHaveLength(2)
  })
})
