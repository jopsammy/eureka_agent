// C1（2026-12-15，anyaforger-full-wiring FC4/FC6）：BridgeProcessManager packaged 形态处置登记测试。
//
// 变更档：.trae/documents/20261215_模块0_Cherry主进程canonical状态对齐.md
// 对齐结论（exit-only 对齐 + 残余登记）：
//   - 本管理器只由 **子进程 exit/error** 驱动（独立死亡证据）→ 有界重启；**无 health-miss 杀**、
//     无周期健康探测/定时器主动 kill（与 anyaforger unknown≠dead / slow≠dead / 仅独立死亡证据清理 对齐）；
//   - waitReady 超时只 fail-loud 返回 null（不杀 owned 子进程）；
//   - stop() 仅终止本管理器 spawn 的自有 PID（进程退出清理）；
//   - 残余：packaged 桥不做 health 观测/不接 comm_health（仅 exit/error；health-miss 杀在执行层不存在）；
//     重启预算耗尽 fail-loud 停止重试（不静默）。不扩写非必要生产代码。

import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import { BridgeProcessManager, type BridgeLaunchSpec } from '../BridgeProcessManager'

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

function harness() {
  let now = 1_000
  let nextTimerId = 1
  const spawns: Array<{ proc: FakeProc }> = []
  const timers: Timer[] = []
  const logger = { info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn() }
  const spec: BridgeLaunchSpec = {
    python: 'python',
    modulesRoot: path.join('P', 'modules'),
    moduleDir: path.join('P', 'modules', '模块0_核适配层'),
    cwd: path.join('P', 'modules'),
    packaged: true
  }
  const manager = new BridgeProcessManager({
    env: () => ({ EUREKA_IS_PACKAGED: '1', EUREKA_RUNTIME_ROOT: path.join('P', 'runtime') }),
    spawnFn: () => {
      const proc = makeFakeProc(200 + spawns.length)
      spawns.push({ proc })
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
    resolveSpecFn: () => spec,
    readSidecarFn: () => null,
    getUserDataDir: () => path.join('U', 'userData'),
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
  return { manager, spawns, timers, logger, pending, fire, exitLatest, setNow: (v: number) => (now = v) }
}

describe('C1 · BridgeProcessManager packaged 对齐（exit-only / 不因 health-miss 杀）', () => {
  it('exit-only：子进程存活且无 exit/error 时无任何定时器/重启/kill（不存在 health-miss 杀）', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    expect(h.spawns).toHaveLength(1)
    const proc = h.spawns[0].proc
    // 模拟长时间存活（无 exit/error 事件）——不产生任何 watchdog/health 定时器，不 kill 自有桥
    for (let i = 0; i < 10; i += 1) h.setNow(1_000 + i * 5_000)
    expect(h.pending(), '无定时器即无 health-miss/周期探活杀路径').toHaveLength(0)
    expect(h.spawns).toHaveLength(1)
    expect(proc.killed).toBe(false)
    expect(h.manager.getOwnedPid()).toBe(proc.pid)
    expect(h.logger.error).not.toHaveBeenCalled()
  })

  it('独立死亡证据（子进程 exit）→ 有界退避重启（1s 首档）', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    h.exitLatest(1)
    const timer = h.pending()[0]
    expect(timer?.ms).toBe(1_000)
    expect(h.fire()).toBe(true)
    expect(h.spawns).toHaveLength(2)
    expect(h.manager.getOwnedPid()).toBe(h.spawns[1].proc.pid)
  })

  it('spawn error 事件同样作为退出证据进入有界重启', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    const proc = h.spawns[0].proc
    proc.exitCode = 1
    proc.emit('error', new Error('spawn ENOENT'))
    expect(h.pending()).toHaveLength(1)
    expect(h.pending()[0].ms).toBe(1_000)
  })

  it('waitReady 超时只 fail-loud 返回 null（不杀 owned 桥 / 不触发重启）', async () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    const proc = h.spawns[0].proc
    const port = await h.manager.waitReady(proc.pid, 1)
    expect(port).toBeNull()
    expect(proc.killed).toBe(false)
    expect(h.pending()).toHaveLength(0)
    expect(h.logger.error).toHaveBeenCalledWith(expect.stringContaining('sidecar 未在窗口内就绪'), expect.anything())
  })

  it('stop() 仅终止本管理器 spawn 的自有 PID，且 exit 后不再重启', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    const proc = h.spawns[0].proc
    h.manager.stop()
    expect(proc.killed).toBe(true)
    expect(h.manager.getOwnedPid()).toBeNull()
    proc.emit('exit', 0)
    expect(h.pending()).toHaveLength(0)
    expect(h.spawns).toHaveLength(1)
  })

  it('静态登记：生产源码无 setInterval / 无 health 探测 / 无 fetch；_handleExit 仅由 exit/error 触发', async () => {
    // tests/main.setup.ts 将 node:fs 置为 vi.fn() 替身；此处取真实 fs 只读源码（不改生产）。
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const source = realFs.readFileSync(`${process.cwd()}/src/main/services/BridgeProcessManager.ts`, 'utf8')
    // 无周期轮询/健康探测定时器
    expect(source).not.toMatch(/setInterval\s*\(/)
    // 无 health/healthz 探测（不存在 health-miss 杀；仅注释中 bridge_unhealthy 错误串，非探测逻辑）
    expect(source).not.toMatch(/\/healthz|\bhealthCheck\b|probeHealth|healthProbe|health_poll/i)
    // 无 HTTP 探活
    expect(source).not.toMatch(/\bfetch\s*\(/)
    // exit/error 事件驱动
    expect(source).toContain("proc.on('exit'")
    expect(source).toContain("proc.on('error'")
    // 残余登记（对齐声明，不改行为）：仅子进程 exit/error 为死亡证据；预算耗尽停止重试（不静默）。
    expect(source).toContain('桥重启预算耗尽')
  })
})
