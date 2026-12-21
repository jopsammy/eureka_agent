/**
 * 目标机诊断 / 应用错误摘要导出增强测试（cherry main project）。
 *
 * 覆盖：
 * - buildTargetDiagnostics（内存 fs fixture，零真实 IO）：manifest 模块缺失/实盘漂移、
 *   aux/auxiliary 对照、CUI report、端口 expected/actual/LISTENING、缺源 absent 形态；
 * - buildAppErrorDigest（内存 fs fixture）：早于 200 行尾的 ENOENT 仍进入 digest、噪声过滤、
 *   指纹聚合/排序/topN、多日志文件按最近扫描、路径与密钥脱敏、缺 logs absent 形态；
 * - runDiagnosticsExport 接线：新文件落盘合法 JSON、README 追加两段且不改旧文件。
 */
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises'
import { join } from 'node:path'

import { BlackboxOrchestrator } from '@eureka/blackbox'
import type { BlackboxHost, ProbeOutcome } from '@eureka/blackbox'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { BringupRecorder, runDiagnosticsExport } from '../export'
import type { DiagnosticsExportDeps } from '../export'
import {
  buildAppErrorDigest,
  buildTargetDiagnostics,
  makeAbsentAppErrorDigest,
  makeAbsentTargetDiagnostics
} from '../targetDiagnostics'
import type {
  AppErrorDigestDeps,
  AppErrorDigestReport,
  DiagnosticsFs,
  DiagnosticsFsEntry,
  TargetDiagnosticsDeps,
  TargetDiagnosticsReport
} from '../targetDiagnostics'

const T0 = 1_800_000_000_000

function makeMemoryFs(input: { files?: Record<string, string>; dirs?: string[] }): DiagnosticsFs {
  const norm = (p: string) => p.replace(/\\/g, '/').replace(/\/+/g, '/').replace(/\/$/, '')
  const files = new Map<string, string>()
  const dirs = new Set<string>()
  const addParents = (n: string): void => {
    let p = n
    for (;;) {
      const idx = p.lastIndexOf('/')
      if (idx <= 0) break
      p = p.slice(0, idx)
      dirs.add(p)
      if (/^[A-Za-z]:$/.test(p)) break
    }
  }
  for (const [p, content] of Object.entries(input.files ?? {})) {
    const n = norm(p)
    files.set(n, content)
    addParents(n)
  }
  for (const d of input.dirs ?? []) {
    const n = norm(d)
    dirs.add(n)
    addParents(n)
  }
  return {
    exists(p) {
      const n = norm(p)
      return files.has(n) || dirs.has(n)
    },
    stat(p) {
      const n = norm(p)
      if (files.has(n)) {
        const c = files.get(n) ?? ''
        return { isDirectory: false, isFile: true, size: Buffer.byteLength(c, 'utf8'), mtimeMs: 0 }
      }
      if (dirs.has(n)) return { isDirectory: true, isFile: false, size: 0, mtimeMs: 0 }
      return null
    },
    readDir(p) {
      const n = norm(p)
      if (!dirs.has(n)) return null
      const prefix = `${n}/`
      const map = new Map<string, DiagnosticsFsEntry>()
      for (const key of [...files.keys(), ...dirs]) {
        if (!key.startsWith(prefix)) continue
        const rest = key.slice(prefix.length)
        if (!rest) continue
        const first = rest.split('/')[0]
        const isDir = rest.includes('/') || dirs.has(prefix + first)
        map.set(first, { name: first, isDirectory: isDir, isFile: !isDir })
      }
      return [...map.values()].sort((a, b) => a.name.localeCompare(b.name))
    },
    readFile(p) {
      return files.get(norm(p)) ?? null
    },
    readFileTail(p, maxBytes) {
      const c = files.get(norm(p))
      if (c === undefined) return null
      const buf = Buffer.from(c, 'utf8')
      if (buf.length <= maxBytes) {
        return { text: c, bytesRead: buf.length, truncated: false, size: buf.length }
      }
      const tail = buf.subarray(buf.length - maxBytes)
      return { text: tail.toString('utf8'), bytesRead: tail.length, truncated: true, size: buf.length }
    }
  }
}

const ROOT = 'C:\\secret\\user'
const RUNTIME_ROOT = join(ROOT, 'runtime')
const USER_DATA = join(ROOT, 'userData')

function makeDiagnosticsFixture() {
  const manifest = {
    schemaVersion: '1.0.0',
    modulesMirror: {
      modules: [
        { name: '模块0_核适配层', files: 3 },
        { name: '模块1_治理事件日志', files: 4 },
        { name: '模块2_状态投影引擎', files: 2 },
        { name: '模块5p_Subagent治理组', files: 1 }
      ]
    }
  }
  const files: Record<string, string> = {
    [join(RUNTIME_ROOT, 'manifest.json')]: JSON.stringify(manifest),
    [join(RUNTIME_ROOT, 'modules', '模块0_核适配层', 'a.py')]: 'a',
    [join(RUNTIME_ROOT, 'modules', '模块0_核适配层', 'b.py')]: 'b',
    [join(RUNTIME_ROOT, 'modules', '模块2_状态投影引擎', 'x.py')]: 'x',
    [join(RUNTIME_ROOT, 'modules', '模块2_状态投影引擎', 'y.py')]: 'y',
    [join(RUNTIME_ROOT, 'modules', '模块99_额外', 'z.txt')]: 'z',
    [join(USER_DATA, 'eureka', 'cui', 'f1_status.json')]: JSON.stringify({
      status: 'ok',
      updatedAt: '2026-12-20T10:00:00Z'
    }),
    [join(USER_DATA, 'eureka', 'hsg', 'hsg.json')]: '{}',
    [join(USER_DATA, 'eureka', 'auxiliary', 'a.txt')]: 'a',
    [join(USER_DATA, 'eureka', 'auxiliary', 'b.txt')]: 'b',
    [join(USER_DATA, 'eureka', 'kernel', 'lease.json')]: '{}'
  }
  const fs = makeMemoryFs({ files, dirs: [join(USER_DATA, 'eureka', 'aux')] })
  const probed: number[] = []
  const deps: TargetDiagnosticsDeps = {
    now: () => T0,
    env: {
      EUREKA_HSG_PORT: '18779',
      EUREKA_API_PORT: '23433',
      EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:24096',
      EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:8770',
      EUREKA_SPECTRUM_OFFSET: '100'
    },
    app: { version: '1.0.0-g', isPackaged: true, platform: 'win32', arch: 'x64' },
    instanceInfo: { instanceTag: 'dev-100', mode: 'dev', spectrumOffset: 100 },
    runtimeRoot: RUNTIME_ROOT,
    userDataDir: USER_DATA,
    fs,
    runtimePorts: { ports: { api: 23434, kernel: 24100, bridge: 8770 } },
    bridgeSidecar: { ready: true, bridgePort: 8771 },
    probePort: async (port) => {
      probed.push(port)
      if (port === 18779) return { listening: true, method: 'tcp_connect', reason: null }
      if (port === 23434) return { listening: true, method: 'tcp_connect', reason: null }
      if (port === 24100) return { listening: false, method: 'tcp_connect', reason: 'ECONNREFUSED' }
      if (port === 8771) return { listening: true, method: 'tcp_connect', reason: null }
      return { listening: null, method: 'tcp_connect', reason: 'TIMEOUT' }
    }
  }
  return { deps, probed }
}

describe('目标机诊断 target-diagnostics', () => {
  it('模块清单对账：缺失模块 + 额外目录 + 实盘文件数漂移 + 隐私仅相对名', async () => {
    const { deps } = makeDiagnosticsFixture()
    const report = await buildTargetDiagnostics(deps)
    const modules = report.modules!
    expect(modules.absent).not.toBe(true)
    expect(modules.manifestReadable).toBe(true)
    expect(modules.manifestModules).toBe(4)
    expect(modules.actualModuleDirs).toBe(3)
    expect(modules.missingModules).toEqual(['模块1_治理事件日志', '模块5p_Subagent治理组'])
    expect(modules.extraDirs).toEqual(['模块99_额外'])
    expect(modules.manifestFileCount).toBe(10)
    expect(modules.actualFileCount).toBe(5)
    expect(modules.fileCountDiff).toBe(-5)
    expect(modules.fileCountsMatch).toBe(false)
    expect(modules.countsMatch).toBe(false)
    expect(modules.fileCountDrift).toEqual([
      { name: '模块0_核适配层', manifestFiles: 3, actualFiles: 2, diff: -1 }
    ])
    const serialized = JSON.stringify(report)
    expect(serialized).not.toContain('secret')
    expect(serialized).not.toContain('C:')
  })

  it('aux/auxiliary 对照、CUI report、HSG 端口与 api/kernel/bridge expected/actual/LISTENING', async () => {
    const { deps, probed } = makeDiagnosticsFixture()
    const report = await buildTargetDiagnostics(deps)
    expect(report.app).toMatchObject({
      version: '1.0.0-g',
      isPackaged: true,
      platform: 'win32',
      arch: 'x64',
      instanceTag: 'dev-100',
      mode: 'dev',
      spectrumOffset: 100
    })
    expect(report.services?.hsg).toMatchObject({
      port: 18779,
      portSource: 'env',
      listening: true,
      probeMethod: 'tcp_connect'
    })
    expect(report.services?.cui).toMatchObject({
      dir: { exists: true, fileCount: 1, nonEmpty: true },
      report: {
        exists: true,
        fileName: 'f1_status.json',
        readable: true,
        status: 'ok',
        updatedAt: '2026-12-20T10:00:00Z'
      }
    })
    const dataDirs = report.dataDirs!
    expect(dataDirs.aux).toMatchObject({ exists: true, fileCount: 0, nonEmpty: false })
    expect(dataDirs.auxiliary).toMatchObject({ exists: true, fileCount: 2, nonEmpty: true })
    expect(dataDirs.hsg).toMatchObject({ exists: true, fileCount: 1, nonEmpty: true })
    expect(dataDirs.bridge).toMatchObject({ exists: false, fileCount: 0, nonEmpty: false })
    expect(dataDirs.kernel).toMatchObject({ exists: true, fileCount: 1, nonEmpty: true })
    expect(report.ports?.api).toMatchObject({
      expected: 23433,
      expectedSource: 'env',
      actual: 23434,
      actualSource: 'runtime_ports',
      port: 23434,
      listening: true
    })
    expect(report.ports?.kernel).toMatchObject({
      expected: 24096,
      expectedSource: 'env_base_url',
      actual: 24100,
      actualSource: 'runtime_ports',
      port: 24100,
      listening: false,
      reason: 'ECONNREFUSED'
    })
    expect(report.ports?.bridge).toMatchObject({
      expected: 8770,
      expectedSource: 'env_base_url',
      actual: 8771,
      actualSource: 'sidecar',
      port: 8771,
      listening: true
    })
    expect(probed.sort((a, b) => a - b)).toEqual([8771, 18779, 23434, 24100])
    expect(report.overall?.status).toBe('degraded')
    expect(report.warnings?.some((w) => w.includes('模块5p_Subagent治理组'))).toBe(true)
  })

  it('缺源 fail-open：runtimeRoot/userData 缺失显式 absent + reason，整个采集不抛', async () => {
    const deps: TargetDiagnosticsDeps = {
      now: () => T0,
      env: { EUREKA_SPECTRUM_OFFSET: '100' },
      app: { version: null, isPackaged: null, platform: 'win32', arch: 'x64' },
      instanceInfo: null,
      runtimeRoot: null,
      userDataDir: null,
      fs: makeMemoryFs({}),
      runtimePorts: null,
      bridgeSidecar: null,
      probePort: null
    }
    const report = await buildTargetDiagnostics(deps)
    expect(report.schemaVersion).toBe('1.0.0')
    expect(report.capturedAtMs).toBe(T0)
    expect(report.modules?.absent).toBe(true)
    expect(report.modules?.reason).toBe('runtime_root_unresolved')
    expect(report.services?.cui?.absent).toBe(true)
    expect(report.dataDirs?.absent).toBe(true)
    expect(report.services?.hsg?.port).toBe(8879)
    expect(report.services?.hsg?.listening).toBeNull()
    expect(report.services?.hsg?.reason).toBe('port_probe_unavailable')
    expect(report.ports?.api?.listening).toBeNull()
    expect(report.ports?.api?.reason).toBe('no_port_resolved')
    expect(JSON.parse(JSON.stringify(report))).toBeTruthy()
  })

  it('manifest 结构未知时安全容错：manifestReadable=false + reason，实盘统计仍在', async () => {
    const runtimeRoot = join(ROOT, 'runtime2')
    const fs = makeMemoryFs({
      files: {
        [join(runtimeRoot, 'manifest.json')]: JSON.stringify({ unexpected: true }),
        [join(runtimeRoot, 'modules', '模块0_核适配层', 'a.py')]: 'a'
      }
    })
    const report = await buildTargetDiagnostics({
      ...makeDiagnosticsFixture().deps,
      runtimeRoot,
      userDataDir: null,
      fs
    })
    expect(report.modules?.manifestReadable).toBe(false)
    expect(report.modules?.manifestReason).toBe('manifest_structure_unknown')
    expect(report.modules?.actualModuleDirs).toBe(1)
    expect(report.modules?.actualFileCount).toBe(1)
  })

  it('makeAbsentTargetDiagnostics 产出合法 absent JSON 形态', () => {
    const absent = makeAbsentTargetDiagnostics('target_diagnostics_not_injected', T0)
    expect(absent).toMatchObject({
      schemaVersion: '1.0.0',
      capturedAtMs: T0,
      absent: true,
      reason: 'target_diagnostics_not_injected'
    })
    expect(JSON.parse(JSON.stringify(absent)).absent).toBe(true)
  })
})

function makeLogsFixture() {
  const logsDir = join(USER_DATA, 'logs')
  const padding = Array.from({ length: 260 }, (_, i) => {
    return JSON.stringify({
      level: 'info',
      message: `padding line ${i}`,
      timestamp: '2026-12-20 18:00:00'
    })
  })
  const noise = Array.from({ length: 40 }, () => {
    return JSON.stringify({ level: 'debug', message: 'isRunning check', timestamp: '2026-12-20 21:52:00' })
  })
  const i18n = Array.from({ length: 5 }, (_, i) => {
    return JSON.stringify({
      level: 'error',
      message: 'Missing key: eureka.contextUsage.attributedModel',
      module: 'I18N',
      process: 'renderer',
      timestamp: `2026-12-20 21:51:3${i + 4}`
    })
  })
  const latest = [
    // 关键：早于 200 行尾（文件首部）的 ENOENT 必须进入 digest，不能只看末 200 行
    `[2026-12-20 17:03:13] [error] HSG spawn python.exe ENOENT C:\\secret\\user\\python\\python.exe ses_abc111`,
    ...padding,
    '[2026-12-20 17:05:13] [error] HSG spawn python.exe ENOENT C:\\secret\\user\\python\\python.exe ses_abc222',
    '[2026-12-20 17:06:13] [error] HSG spawn python.exe ENOENT C:\\secret\\user\\python\\python.exe ses_abc333',
    ...i18n,
    JSON.stringify({ level: 'error', message: 'kernel transport failed', timestamp: '2026-12-20 21:53:00' }),
    JSON.stringify({ level: 'error', message: 'bridge u0 health timeout', timestamp: '2026-12-20 21:54:00' }),
    JSON.stringify({
      level: 'error',
      message: 'secret leak path C:\\secret\\user\\private\\token.txt',
      apiKey: 'sk-secret1234567890',
      timestamp: '2026-12-20 21:55:00'
    }),
    ...noise
  ].join('\n')
  const files: Record<string, string> = {
    [join(logsDir, 'app.2026-12-20.log')]: latest,
    [join(logsDir, 'app.2026-12-19.log')]:
      '{"level":"error","message":"Unhandled rejection worker","timestamp":"2026-12-19 09:00:00"}',
    [join(logsDir, 'app.2026-12-18.log')]:
      '{"level":"error","message":"bridge health probe failed","timestamp":"2026-12-18 09:00:00"}',
    [join(logsDir, 'app.2026-12-17.log')]:
      '{"level":"error","message":"OLD_NOT_SCANNED_ERROR","timestamp":"2026-12-17 09:00:00"}'
  }
  const fs = makeMemoryFs({ files })
  const deps: AppErrorDigestDeps = { now: () => T0, logsDir, fs }
  return { deps }
}

describe('应用日志错误摘要 app-error-digest', () => {
  it('早期 ENOENT（非末 200 行）进入 digest：聚合/分类/首末时间/脱敏/多文件 top', async () => {
    const { deps } = makeLogsFixture()
    const report = await buildAppErrorDigest(deps)
    expect(report.absent).not.toBe(true)
    expect(report.schemaVersion).toBe('1.0.0')
    expect(report.scannedFiles?.map((f) => f.name)).toEqual([
      'app.2026-12-20.log',
      'app.2026-12-19.log',
      'app.2026-12-18.log'
    ])
    expect(report.scannedFiles?.every((f) => !f.name.includes('/') && !f.name.includes('\\'))).toBe(true)
    expect(report.scannedFiles?.[0].truncated).toBe(false)
    expect(report.readBytes).toBeGreaterThan(0)
    expect(report.readBytes).toBe((report.scannedFiles ?? []).reduce((sum, f) => sum + (f.readBytes ?? 0), 0))
    expect(report.noiseFiltered).toBe(40)
    // 3 spawn/ENOENT + 5 i18n + kernel + bridge + secret + 另两文件各 1 = 13
    expect(report.totalErrorLines).toBe(13)
    const enoent = report.items?.find((i) => i.category === 'ENOENT')
    expect(enoent).toBeDefined()
    expect(enoent?.count).toBe(3)
    expect(enoent?.sample).toContain('ENOENT')
    expect(enoent?.sample).toContain('python.exe')
    expect(enoent?.firstSeenMs).not.toBeNull()
    expect(enoent?.lastSeenMs).not.toBeNull()
    expect((enoent?.lastSeenMs ?? 0) > (enoent?.firstSeenMs ?? 0)).toBe(true)
    const i18n = report.items?.find((i) => i.category === 'i18n')
    expect(i18n?.count).toBe(5)
    expect(report.items?.[0].category).toBe('i18n')
    expect(report.items?.some((i) => i.category === 'kernel')).toBe(true)
    expect(report.items?.some((i) => i.category === 'bridge')).toBe(true)
    const serialized = JSON.stringify(report)
    expect(serialized).not.toContain('OLD_NOT_SCANNED_ERROR')
    expect(serialized).not.toContain('C:\\\\secret')
    expect(serialized).not.toContain('sk-secret')
    for (const item of report.items ?? []) {
      expect(item.sample.length).toBeLessThanOrEqual(300)
      expect(item.sample).not.toContain('secret\\user')
    }
  })

  it('缺少 logs 目录或没有 app.*.log 时显式 absent + reason，不抛', async () => {
    const noDir = await buildAppErrorDigest({
      now: () => T0,
      logsDir: join(ROOT, 'missing-logs'),
      fs: makeMemoryFs({})
    })
    expect(noDir.absent).toBe(true)
    expect(noDir.reason).toBe('logs_dir_absent')
    expect(noDir.items).toEqual([])

    const emptyDir = await buildAppErrorDigest({
      now: () => T0,
      logsDir: join(ROOT, 'empty-logs'),
      fs: makeMemoryFs({ dirs: [join(ROOT, 'empty-logs')] })
    })
    expect(emptyDir.absent).toBe(true)
    expect(emptyDir.reason).toBe('no_app_log_files')

    const absent = makeAbsentAppErrorDigest('app_error_digest_not_injected', T0)
    expect(absent.absent).toBe(true)
    expect(absent.schemaVersion).toBe('1.0.0')
  })

  it('指纹规范化时间戳/session id/path tail，topN≤30 并记录截断组数', async () => {
    const logsDir = join(ROOT, 'many-logs')
    const lines = Array.from({ length: 35 }, (_, i) => {
      const ts = `2026-12-20 17:${String(i % 60).padStart(2, '0')}:00`
      return `[${ts}] [error] distinct failure #${i} ses_abc${i} C:\\secret\\user\\file${i}.txt`
    })
    const fs = makeMemoryFs({ files: { [join(logsDir, 'app.2026-12-20.log')]: lines.join('\n') } })
    const report = await buildAppErrorDigest({ now: () => T0, logsDir, fs, topN: 99 })
    expect(report.totalErrorLines).toBe(35)
    expect(report.items?.length).toBe(30)
    expect(report.truncatedGroups).toBe(5)
    for (const item of report.items ?? []) {
      expect(item.fingerprint).not.toContain('ses_abc')
      expect(item.fingerprint).not.toContain('C:\\\\secret')
    }
  })
})

function makeBridgeDeadHost(): BlackboxHost {
  const dead: ProbeOutcome = { ok: false, observation: 'tcp_refused', latencyMs: null, reason: 'probe_unreachable' }
  return {
    executors: {
      http: async () => dead,
      tcp: async () => dead,
      internal: async () => ({ ok: true, latencyMs: 0, data: {} })
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 1_000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    runtimeParams: () => null,
    channelAlive: () => false,
    sessions: { listSessions: async () => [], listActiveKernelSessionIds: () => [], childStatus: () => 'unknown' },
    governance: { lockRoot: () => null }
  }
}

function fixtureTargetReport(): TargetDiagnosticsReport {
  return {
    schemaVersion: '1.0.0',
    capturedAtMs: T0,
    absent: false,
    app: {
      version: '1.0.0-g',
      isPackaged: true,
      platform: 'win32',
      arch: 'x64',
      instanceTag: 'dev-default',
      mode: 'dev',
      spectrumOffset: 0,
      instanceSource: 'env'
    },
    modules: {
      absent: false,
      manifestReadable: true,
      manifestReason: null,
      manifestModules: 20,
      actualModuleDirs: 19,
      missingModules: ['模块5p_Subagent治理组'],
      extraDirs: [],
      manifestFileCount: 784,
      actualFileCount: 783,
      fileCountDiff: -1,
      fileCountsMatch: false,
      countsMatch: false,
      fileCountDrift: [{ name: '模块0_核适配层', manifestFiles: 79, actualFiles: 78, diff: -1 }]
    },
    services: {
      hsg: { port: 8779, portSource: 'spectrum', listening: true, probeMethod: 'tcp_connect', reason: null },
      cui: {
        dir: { exists: true, fileCount: 2, nonEmpty: true },
        report: { exists: true, fileName: 'f1_status.json', readable: true, status: 'ok', updatedAt: '2026-12-20T10:00:00Z' }
      }
    },
    dataDirs: {
      absent: false,
      hsg: { exists: true, fileCount: 1, nonEmpty: true },
      cui: { exists: true, fileCount: 2, nonEmpty: true },
      aux: { exists: true, fileCount: 0, nonEmpty: false },
      auxiliary: { exists: true, fileCount: 3, nonEmpty: true },
      bridge: { exists: true, fileCount: 1, nonEmpty: true },
      kernel: { exists: true, fileCount: 1, nonEmpty: true }
    },
    ports: {
      api: { expected: 23433, expectedSource: 'env', actual: 23433, actualSource: 'runtime_ports', port: 23433, listening: true, probeMethod: 'tcp_connect', reason: null },
      kernel: { expected: 4096, expectedSource: 'env', actual: 4096, actualSource: 'runtime_ports', port: 4096, listening: true, probeMethod: 'tcp_connect', reason: null },
      bridge: { expected: 8770, expectedSource: 'env', actual: 8770, actualSource: 'sidecar', port: 8770, listening: true, probeMethod: 'tcp_connect', reason: null }
    },
    overall: { status: 'degraded', warningCount: 1 },
    warnings: ['module_missing:模块5p_Subagent治理组']
  }
}

function fixtureErrorReport(): AppErrorDigestReport {
  return {
    schemaVersion: '1.0.0',
    capturedAtMs: T0,
    absent: false,
    scannedFiles: [{ name: 'app.2026-12-20.log', bytes: 2048, readBytes: 2048, truncated: false, errorLines: 3 }],
    readBytes: 2048,
    totalErrorLines: 3,
    noiseFiltered: 10,
    items: [
      {
        fingerprint: 'spawn python.exe ENOENT',
        count: 3,
        firstSeen: '2026-12-20T09:03:13.000Z',
        lastSeen: '2026-12-20T09:06:13.000Z',
        firstSeenMs: T0,
        lastSeenMs: T0 + 180000,
        level: 'error',
        category: 'ENOENT',
        sample: 'HSG spawn python.exe ENOENT'
      }
    ],
    truncatedGroups: 0
  }
}

describe('导出接线：target-diagnostics.json / app-error-digest.json / README 段', () => {
  let tmpRoot: string
  beforeEach(async () => {
    const realOs = await vi.importActual<typeof import('node:os')>('node:os')
    tmpRoot = await mkdtemp(join(realOs.tmpdir(), 'blackbox-target-diag-'))
  })
  afterEach(async () => {
    await rm(tmpRoot, { recursive: true, force: true })
  })

  function makeDeps(extra?: Pick<DiagnosticsExportDeps, 'targetDiagnostics' | 'appErrorDigest'>): DiagnosticsExportDeps {
    const orch = new BlackboxOrchestrator(makeBridgeDeadHost())
    return {
      getSnapshot: () => orch.getSnapshot(),
      bringup: new BringupRecorder(T0),
      nowMs: () => T0 + 1000,
      emitProgress: () => {},
      ...extra
    }
  }

  it('注入两个 collector：新文件落盘合法 JSON，README 追加两段摘要且旧文件仍在', async () => {
    const result = await runDiagnosticsExport(
      makeDeps({
        targetDiagnostics: async () => fixtureTargetReport(),
        appErrorDigest: async () => fixtureErrorReport()
      }),
      tmpRoot
    )
    const files = (await readdir(result.exportPath)).sort()
    expect(files).toContain('target-diagnostics.json')
    expect(files).toContain('app-error-digest.json')
    for (const f of ['snapshot.json', 'timeline.jsonl', 'bringup.log', 'app_log_tail.txt', 'instance.json', 'tree.json', 'README.txt']) {
      expect(files).toContain(f)
    }
    const td = JSON.parse(await readFile(join(result.exportPath, 'target-diagnostics.json'), 'utf8')) as TargetDiagnosticsReport
    expect(td.schemaVersion).toBe('1.0.0')
    expect(td.capturedAtMs).toBe(T0)
    expect(td.modules?.missingModules).toEqual(['模块5p_Subagent治理组'])
    expect(td.dataDirs?.aux).toMatchObject({ exists: true, fileCount: 0 })
    expect(td.dataDirs?.auxiliary).toMatchObject({ exists: true, fileCount: 3 })
    const ed = JSON.parse(await readFile(join(result.exportPath, 'app-error-digest.json'), 'utf8')) as AppErrorDigestReport
    expect(ed.totalErrorLines).toBe(3)
    expect(ed.items?.[0]).toMatchObject({ category: 'ENOENT', count: 3 })
    const readme = await readFile(join(result.exportPath, 'README.txt'), 'utf8')
    expect(readme).toContain('目标机诊断')
    expect(readme).toContain('target-diagnostics.json')
    expect(readme).toContain('模块5p_Subagent治理组')
    expect(readme).toContain('aux')
    expect(readme).toContain('auxiliary')
    expect(readme).toContain('错误摘要')
    expect(readme).toContain('app-error-digest.json')
    expect(readme).toContain('ENOENT')
    expect(readme).toContain('实例标识') // 既有段保留
  })

  it('未注入 collector：新文件显式 absent JSON（不静默空文件），README 标明文件名与 reason', async () => {
    const result = await runDiagnosticsExport(makeDeps(), tmpRoot)
    const td = JSON.parse(await readFile(join(result.exportPath, 'target-diagnostics.json'), 'utf8')) as TargetDiagnosticsReport
    expect(td.absent).toBe(true)
    expect(td.reason).toBe('target_diagnostics_not_injected')
    const ed = JSON.parse(await readFile(join(result.exportPath, 'app-error-digest.json'), 'utf8')) as AppErrorDigestReport
    expect(ed.absent).toBe(true)
    expect(ed.reason).toBe('app_error_digest_not_injected')
    const readme = await readFile(join(result.exportPath, 'README.txt'), 'utf8')
    expect(readme).toContain('target-diagnostics.json')
    expect(readme).toContain('target_diagnostics_not_injected')
    expect(readme).toContain('app-error-digest.json')
    expect(readme).toContain('app_error_digest_not_injected')
  })

  it('collector 抛异常 fail-open：导出仍成功并落 absent + failed reason', async () => {
    const result = await runDiagnosticsExport(
      makeDeps({
        targetDiagnostics: () => {
          throw new Error('boom C:\\secret\\user\\x')
        },
        appErrorDigest: async () => {
          throw new Error('boom2')
        }
      }),
      tmpRoot
    )
    const td = JSON.parse(await readFile(join(result.exportPath, 'target-diagnostics.json'), 'utf8')) as TargetDiagnosticsReport
    expect(td.absent).toBe(true)
    expect(td.reason).toBe('target_diagnostics_failed')
    expect(JSON.stringify(td)).not.toContain('secret')
    const ed = JSON.parse(await readFile(join(result.exportPath, 'app-error-digest.json'), 'utf8')) as AppErrorDigestReport
    expect(ed.absent).toBe(true)
    expect(ed.reason).toBe('app_error_digest_failed')
  })
})
