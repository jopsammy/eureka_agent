/**
 * wave-4B red-team · R4 stderr 内容分级（独立对抗用例，红先证/可证伪）。
 *
 * 被测：src/main/services/BridgeProcessManager.ts::_attachSpawnLogs
 *   ERROR/CRITICAL/FATAL/Traceback/Exception → error；WARN(ING) → warn；其余 → debug；
 *   **文件全量保留**（分级只影响 logger，不影响落盘证据）。
 *
 * 红队要点（超出 wave-2A happy-path）：
 *   - 裸 `Traceback`（无 [ERROR] 前缀）仍进 error（真错误不被降噪埋没）；
 *   - 纯 `[INFO]` 行不进 warn（进 debug）；
 *   - 同 chunk 含 INFO + Traceback → error 胜出；
 *   - INFO 行即使降为 debug，也**仍写入 stderr 日志文件**（证据不丢）。
 *   - 红先证：legacy 转发器把每行无条件 warn —— 证明「INFO 不进 warn」可红。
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
  const handlers: Array<(chunk: Buffer) => void> = []
  const self: StreamLike = {
    on(_event, cb) {
      handlers.push(cb)
      return self
    },
    emitData(chunk: string) {
      for (const cb of handlers) cb(Buffer.from(chunk))
    }
  }
  return self
}

function makeProc(stderr: StreamLike): unknown {
  return {
    pid: 5252,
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

const tmpDirs: string[] = []
afterEach(() => {
  for (const d of tmpDirs.splice(0)) {
    try {
      fs.rmSync(d, { recursive: true, force: true })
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
  const dir = path.join(
    process.env.TEMP ?? process.env.TMP ?? '.',
    `eureka-w4b-bridge-${Date.now()}-${Math.random()}`
  )
  tmpDirs.push(dir)
  const stderrPath = path.join(dir, 'bridge_stderr.log')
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
  return { manager, stderr, logger, stderrPath, proc: proc as { emit: (e: string, a?: unknown) => void } }
}

const hasLine = (calls: unknown[][], needle: string): boolean =>
  calls.some((c) => String((c[1] as { line?: string } | undefined)?.line ?? c[0]).includes(needle))

describe('wave-4B R4 · BridgeProcessManager stderr 分级（真错误不被埋）', () => {
  it('裸 Traceback（无 ERROR 前缀）仍升级为 error', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    h.stderr.emitData('Traceback (most recent call last):\n')
    expect(hasLine(h.logger.error.mock.calls, 'Traceback'), '裸 Traceback 应进 error').toBe(true)
  })

  it('纯 [INFO] 行不进 warn（进 debug），且不进 error', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    h.stderr.emitData('[INFO] HTTP Request: POST http://127.0.0.1/x "200 OK"\n')
    const line = 'HTTP Request'
    expect(hasLine(h.logger.warn.mock.calls, line), 'INFO 不得升为 warn').toBe(false)
    expect(hasLine(h.logger.error.mock.calls, line), 'INFO 不得升为 error').toBe(false)
    expect(hasLine(h.logger.debug.mock.calls, line), 'INFO 应走 debug').toBe(true)
  })

  it('同 chunk 含 INFO + Traceback → error 胜出（不因 INFO 稀释）', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    h.stderr.emitData('[INFO] step done\nTraceback (most recent call last):\nKeyError: x\n')
    expect(hasLine(h.logger.error.mock.calls, 'KeyError'), '含异常栈应进 error').toBe(true)
  })

  it('WARNING 行 → warn（不被降噪吞掉）', () => {
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    h.stderr.emitData('[WARNING] queue depth high\n')
    expect(hasLine(h.logger.warn.mock.calls, 'queue depth')).toBe(true)
  })

  it('证据不丢：降为 debug 的 INFO 行仍写入文件写流（分级不改落盘）', () => {
    const writes: string[] = []
    const fakeStream = {
      write: (chunk: unknown) => {
        writes.push(String(chunk))
        return true
      },
      end: () => undefined
    }
    const spy = vi.spyOn(fs, 'createWriteStream').mockReturnValue(fakeStream as never)
    const h = harness()
    try {
      expect(h.manager.spawn()).toBe(true)
      h.stderr.emitData('[INFO] retained-in-file-marker\n')
    } finally {
      spy.mockRestore()
    }
    // 写流仍收到该行（文件全量保留）；同时该行分级为 debug（logger 不被当告警刷屏）。
    expect(writes.join('')).toContain('retained-in-file-marker')
    expect(hasLine(h.logger.debug.mock.calls, 'retained-in-file-marker')).toBe(true)
  })

  it('红先证（变因对照）：legacy 转发器把 INFO 无条件 warn —— 证明「INFO 不进 warn」可红', () => {
    const legacyWarn = vi.fn()
    // 修复前等价变体：每行无条件升 warn。
    const legacyForward = (chunk: string) => legacyWarn('桥 stderr', { line: chunk.trim() })
    legacyForward('[INFO] HTTP Request')
    expect(hasLine(legacyWarn.mock.calls, 'HTTP Request'), '旧行为：INFO 进 warn（红）').toBe(true)
    // 现实现对照：同一 INFO 行不进 warn。
    const h = harness()
    expect(h.manager.spawn()).toBe(true)
    h.stderr.emitData('[INFO] HTTP Request\n')
    expect(hasLine(h.logger.warn.mock.calls, 'HTTP Request'), '现实现：INFO 不进 warn（绿）').toBe(false)
  })
})
