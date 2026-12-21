/**
 * wave-2A R1（2026-12-10）：BridgeProcessManager stderr 分级转发红先证 + 回归。
 *
 * 病灶：`_attachSpawnLogs` 把桥子进程 stderr **逐行**无条件升为 `logger.warn`，
 *   Python `[INFO] HTTP Request...` 也被当告警刷屏（2 天 ≈28 万行）。
 * 修法：文件落盘不变（证据不丢）；转 logger 按内容分级——
 *   ERROR/CRITICAL/FATAL/Traceback/Exception → error；WARN(ING) → warn；其余 → debug。
 *
 * 红先证：本文件在修复前跑会 RED（`[INFO]` 行仍触发 warn、debug 不被调用）；
 *   修复后 GREEN（warn 不为 INFO 触发、debug 命中、ERROR 行仍 error）。
 */
import fs from 'node:fs'
import path from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

import { BridgeProcessManager, type BridgeLaunchSpec } from '../BridgeProcessManager'

interface StreamLike {
  on: (event: string, cb: (chunk: Buffer) => void) => StreamLike
  emitData: (chunk: string) => void
}

function makeStderr(): StreamLike {
  const handlers: { fn: (chunk: Buffer) => void }[] = []
  const self: StreamLike = {
    on(_event, cb) {
      handlers.push({ fn: cb })
      return self
    },
    emitData(chunk: string) {
      for (const h of handlers) h.fn(Buffer.from(chunk))
    }
  }
  return self
}

function makeProc(stderr: StreamLike): unknown {
  return {
    pid: 4242,
    exitCode: null,
    stdout: null,
    stderr,
    handlers: {} as Record<string, Array<(arg?: unknown) => void>>,
    on(event: string, cb: (arg?: unknown) => void) {
      ;(this.handlers[event] ||= []).push(cb)
      return this
    },
    kill() {
      return true
    },
    emit(event: string, arg?: unknown) {
      for (const cb of this.handlers[event] || []) cb(arg)
    }
  }
}

const tmpFiles: string[] = []
afterEach(() => {
  for (const f of tmpFiles.splice(0)) {
    try {
      fs.rmSync(path.dirname(f), { recursive: true, force: true })
    } catch {
      /* ignore */
    }
  }
  vi.restoreAllMocks()
})

function harness() {
  const stderr = makeStderr()
  const proc = makeProc(stderr)
  const logger = { info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn() }
  const stderrPath = path.join(
    process.env.TEMP ?? process.env.TMP ?? '.',
    `eureka-bridge-test-${Date.now()}-${Math.random()}`,
    'bridge_stderr.log'
  )
  tmpFiles.push(path.join(stderrPath, 'bridge_stderr.log')) // rm dirname
  const spec: BridgeLaunchSpec = {
    python: 'python',
    modulesRoot: path.join('P', 'modules'),
    moduleDir: path.join('P', 'modules', '模块0_核适配层'),
    cwd: path.join('P', 'modules'),
    packaged: false
  }
  const manager = new BridgeProcessManager({
    env: () => ({ EUREKA_BRIDGE_STDERR_PATH: stderrPath }),
    spawnFn: () => proc as unknown as import('node:child_process').ChildProcess,
    resolveSpecFn: () => spec,
    readSidecarFn: () => null,
    getUserDataDir: () => path.join('U', 'userData'),
    logger
  })
  return { manager, stderr, logger }
}

describe('wave-2A R1 · BridgeProcessManager stderr 分级（不把 INFO 当 warn）', () => {
  it('INFO 行：不触发 warn，走 debug', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)

    h.stderr.emitData('[INFO] HTTP Request: POST http://127.0.0.1/x "HTTP/1.1 200 OK"\n')

    const infoAsWarn = h.logger.warn.mock.calls.some((c) => String(c[1]?.line ?? c[0]).includes('HTTP Request'))
    expect(infoAsWarn, 'INFO 行不得升为 warn（修复前会红）').toBe(false)
    const infoAsDebug = h.logger.debug.mock.calls.some((c) => String(c[1]?.line ?? c[0]).includes('HTTP Request'))
    expect(infoAsDebug, 'INFO 行应走 debug').toBe(true)
  })

  it('ERROR 行：仍升级为 error（真故障不被埋）', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)

    h.stderr.emitData('[ERROR] Traceback (most recent call last): boom\n')

    const errHit = h.logger.error.mock.calls.some((c) => String(c[1]?.line ?? c[0]).includes('Traceback'))
    expect(errHit, 'ERROR 行应升级为 error').toBe(true)
  })

  it('WARNING 行：仍为 warn', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)

    h.stderr.emitData('[WARNING] bridge queue depth high\n')

    const warnHit = h.logger.warn.mock.calls.some((c) => String(c[1]?.line ?? c[0]).includes('queue depth'))
    expect(warnHit, 'WARNING 行应保持 warn').toBe(true)
  })
})
