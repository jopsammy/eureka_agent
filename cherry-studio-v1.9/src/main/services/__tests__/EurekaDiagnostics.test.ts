/**
 * 1.0.0-c · EurekaDiagnostics 主进程测试（main project）。
 *
 * 钉住：收集清单与 zip 返回、provider_keys/敏感文件排除、summary 脱敏、日志缺失 best-effort、
 * 打包失败不抛错、IPC 注册幂等 + reveal 仅允许本次导出路径、preload 字面量通道一致。
 * 注意：tests/main.setup.ts 全局 mock 了 node:fs/os/path；本测试经 vi.importActual 注入真实
 * fs/path/os 到 deps，避免污染其它测试。
 */
import AdmZip from 'adm-zip'
import { ipcMain, shell } from 'electron'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  EUREKA_DIAGNOSTICS_CHANNELS,
  exportEurekaDiagnostics,
  registerEurekaDiagnosticsHandlers,
  sanitizeDiagnosticEnv,
  type EurekaDiagnosticsDeps
} from '../EurekaDiagnostics'

let realFs: typeof import('node:fs')
let realOs: typeof import('node:os')
let realPath: typeof import('node:path')
let tmpRoot = ''

beforeAll(async () => {
  realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
  realOs = await vi.importActual<typeof import('node:os')>('node:os')
  realPath = await vi.importActual<typeof import('node:path')>('node:path')
})

beforeEach(() => {
  tmpRoot = realFs.mkdtempSync(realPath.join(realOs.tmpdir(), 'eureka-diag-test-'))
})

afterEach(() => {
  try {
    realFs.rmSync(tmpRoot, { recursive: true, force: true })
  } catch {
    /* best-effort cleanup */
  }
})

function writeFile(file: string, content: string | Buffer): void {
  realFs.mkdirSync(realPath.dirname(file), { recursive: true })
  realFs.writeFileSync(file, content)
}

interface Fixture {
  deps: EurekaDiagnosticsDeps
  userData: string
  downloads: string
  temp: string
  install: string
  resources: string
  runtimeEvents: ReturnType<typeof vi.fn>
}

function makeFixture(options: { emptyUserData?: boolean; outputDir?: string } = {}): Fixture {
  const userData = realPath.join(tmpRoot, 'userData')
  const downloads = realPath.join(tmpRoot, 'downloads')
  const temp = realPath.join(tmpRoot, 'temp')
  const install = realPath.join(tmpRoot, 'install')
  const resources = realPath.join(tmpRoot, 'resources')

  if (!options.emptyUserData) {
    writeFile(realPath.join(userData, 'logs', 'app.log'), 'app log line\n')
    writeFile(realPath.join(userData, 'logs', 'app-error.log'), 'error log line\n')
    writeFile(realPath.join(userData, 'eureka', 'events', 'current.json'), JSON.stringify({ run_id: 'run-1' }))
    writeFile(realPath.join(userData, 'eureka', 'events', 'run-1.jsonl'), '{"event":"run"}\n')
    writeFile(
      realPath.join(userData, 'eureka', 'kernel', 'kernel_instance.json'),
      JSON.stringify({ pid: 1234, lease: 'kernel', token: 'kernel-secret-token' })
    )
    writeFile(realPath.join(userData, 'eureka', 'kernel', 'guard.log'), 'guard ok\n')
    writeFile(realPath.join(userData, 'eureka', 'kernel', 'api_key.txt'), 'sk-file-secret')
    writeFile(realPath.join(userData, 'eureka', 'kernel', 'sessions.db'), 'SQLite format 3\0db-private')
    writeFile(realPath.join(userData, 'eureka', 'bridge', 'bridge.log'), 'bridge log\n')
    writeFile(realPath.join(userData, 'eureka', 'bridge', 'bridge_instance.json'), JSON.stringify({ pid: 5678 }))
    writeFile(
      realPath.join(userData, 'eureka', 'provider', 'provider_contract.json'),
      JSON.stringify({
        version: '0.1',
        providers: { deepseek: { headers: { Authorization: 'Bearer contract-secret' } } }
      })
    )
    writeFile(
      realPath.join(userData, 'eureka', 'provider', 'provider_keys.json'),
      JSON.stringify({ deepseek: 'sk-REDACTED' })
    )
    writeFile(realPath.join(userData, 'eureka', 'provider', 'other_secret_key.json'), 'sk-SECRET2')
    writeFile(
      realPath.join(temp, 'eureka-runtime-provider', 'kernel_provider.json'),
      JSON.stringify({ provider: 'kernel' })
    )
    writeFile(realPath.join(temp, 'eureka-runtime-provider', 'secret_token.txt'), 'token-secret')
    writeFile(realPath.join(install, 'eureka-cache-dir.txt'), 'C:/EurekaCache\r\n')
    writeFile(
      realPath.join(resources, 'runtime', 'manifest.json'),
      JSON.stringify({ version: '1.0.0-c', components: ['kernel', 'bridge'] })
    )
    writeFile(realPath.join(resources, 'runtime', 'python', 'python313._pth'), 'python313.zip\n..\\modules\n')
  }

  const execPath = realPath.join(install, 'EurekaAgent.exe')
  if (!realFs.existsSync(execPath)) {
    realFs.mkdirSync(realPath.dirname(execPath), { recursive: true })
    realFs.writeFileSync(execPath, 'fake-exe')
  }

  const env: Record<string, string | undefined> = {
    EUREKA_CACHE_DIR: 'C:/EurekaCache',
    EUREKA_API_KEY: 'sk-env-secret',
    EUREKA_SOME_TOKEN: 'tok-env',
    EUREKA_PROVIDER_KEYS_PATH: 'C:/EurekaCache/eureka/provider/provider_keys.json',
    EUREKA_RUNTIME_ROOT: realPath.join(resources, 'runtime'),
    PATH: 'C:/Windows/system32;C:/Tools',
    OTHER_SECRET: 'sk-REDACTED'
  }

  const app = {
    getPath: (name: string) => {
      if (name === 'userData') return userData
      if (name === 'downloads') return downloads
      if (name === 'temp') return temp
      return realPath.join(tmpRoot, `unknown-${name}`)
    },
    getVersion: () => '1.0.0-c',
    isPackaged: true,
    getSystemMemoryInfo: () => ({ total: 8 * 1024 * 1024, free: 2 * 1024 * 1024 })
  }

  const osLike = {
    tmpdir: () => temp,
    totalmem: () => 8 * 1024 * 1024 * 1024,
    freemem: () => 3 * 1024 * 1024 * 1024,
    platform: () => 'win32',
    arch: () => 'x64',
    release: () => '10.0.26100',
    type: () => 'Windows_NT'
  }

  const runtimeEvents = vi.fn((limit?: number) => {
    const all = Array.from({ length: 60 }, (_, i) => ({
      seq: i + 1,
      event: 'prewarm_step',
      apiKey: 'evt-secret'
    }))
    return typeof limit === 'number' ? all.slice(-limit) : all
  })

  const deps: EurekaDiagnosticsDeps = {
    fs: realFs,
    path: realPath,
    os: osLike,
    env,
    now: () => new Date(2026, 11, 19, 12, 0, 0),
    app,
    execPath,
    resourcesPath: resources,
    runtimeStatus: () => ({
      operationId: 'op-1',
      state: 'failed',
      error: { code: 'eureka_runtime_provider_failed', message: 'boom' },
      token: 'runtime-secret',
      handles: { kernelBaseUrl: 'http://127.0.0.1:23336' }
    }),
    runtimeEvents
  }

  return { deps, userData, downloads, temp, install, resources, runtimeEvents }
}

describe('exportEurekaDiagnostics · 收集与打包', () => {
  it('输出 zip 到 downloads、收集清单齐全、排除密钥文件并脱敏 summary', () => {
    const fixture = makeFixture()
    const result = exportEurekaDiagnostics({}, fixture.deps)

    expect(result.path).toBe(realPath.join(fixture.downloads, 'Eureka-Diagnostics-20261219-120000.zip'))
    expect(realFs.existsSync(result.path)).toBe(true)
    expect(result.bytes).toBeGreaterThan(0)
    expect(result.files).toEqual(
      expect.arrayContaining([
        'logs/app.log',
        'logs/app-error.log',
        'eureka/events/current.json',
        'eureka/events/run-1.jsonl',
        'eureka/kernel/kernel_instance.json',
        'eureka/kernel/guard.log',
        'eureka/bridge/bridge.log',
        'eureka/bridge/bridge_instance.json',
        'eureka/provider/provider_contract.json',
        'sidecar/eureka-runtime-provider/kernel_provider.json',
        'install/eureka-cache-dir.txt',
        'runtime/manifest.json',
        'runtime/python/python313._pth',
        'diagnostic-summary.json'
      ])
    )
    // 绝不包含密钥/敏感文件
    expect(result.files.some((name) => /provider_keys|secret|api_key|token|\.db$/i.test(name))).toBe(false)
    expect(result.errors ?? []).toEqual(
      expect.arrayContaining(['skipped sensitive file: api_key.txt', 'skipped non-diagnostic file: sessions.db'])
    )

    const zip = new AdmZip(result.path)
    const entries = zip.getEntries()
    const names = entries.map((entry) => entry.entryName)
    expect(names).not.toContain('eureka/provider/provider_keys.json')
    expect(names).not.toContain('eureka/provider/other_secret_key.json')
    expect(names.some((name) => /secret|provider_keys|api_key/i.test(name))).toBe(false)

    const allText = entries.map((entry) => entry.getData().toString('utf8')).join('\n')
    expect(allText).not.toContain('sk-REDACTED')
    expect(allText).not.toContain('sk-SECRET2')
    expect(allText).not.toContain('sk-env-secret')
    expect(allText).not.toContain('sk-file-secret')
    expect(allText).not.toContain('db-private')
    expect(allText).not.toContain('kernel-secret-token')
    expect(allText).not.toContain('contract-secret')
    expect(allText).not.toContain('runtime-secret')
    expect(allText).not.toContain('evt-secret')

    const summaryEntry = zip.getEntry('diagnostic-summary.json')
    expect(summaryEntry).toBeTruthy()
    const summary = JSON.parse(summaryEntry!.getData().toString('utf8')) as any

    expect(summary.schema).toBe('eureka-diagnostics-summary/v1')
    expect(summary.app).toEqual({ version: '1.0.0-c', isPackaged: true })
    expect(summary.process.platform).toBe('win32')
    expect(summary.process.arch).toBe('x64')
    expect(summary.memory).toMatchObject({
      totalMb: 8192,
      freeMb: 2048,
      availMb: 3072,
      osTotalMb: 8192,
      osFreeMb: 3072,
      electronTotalMb: 8192,
      electronFreeMb: 2048
    })
    expect(summary.paths.userData).toBe(fixture.userData)
    expect(summary.paths.outputDir).toBe(fixture.downloads)

    // env：只收 EUREKA_*；敏感值脱敏；PATH 仅长度
    expect(summary.env.EUREKA_CACHE_DIR).toBe('C:/EurekaCache')
    expect(summary.env.EUREKA_API_KEY).toBe('<redacted>')
    expect(summary.env.EUREKA_SOME_TOKEN).toBe('<redacted>')
    expect(summary.env.EUREKA_PROVIDER_KEYS_PATH).toBe('C:/EurekaCache/eureka/provider/provider_keys.json')
    expect(summary.env.OTHER_SECRET).toBeUndefined()
    expect(summary.pathInfo.length).toBe('C:/Windows/system32;C:/Tools'.length)

    // runtime 只读快照 + 最近 50 events（脱敏）
    expect(fixture.runtimeEvents).toHaveBeenCalledWith(50)
    expect(summary.runtime.status.state).toBe('failed')
    expect(summary.runtime.status.token).toBe('<redacted>')
    expect(summary.runtime.status.error.code).toBe('eureka_runtime_provider_failed')
    expect(summary.runtime.recentEvents).toHaveLength(50)
    expect(summary.runtime.recentEvents[0].apiKey).toBe('<redacted>')

    // runtime manifest / pth / guard-lease 解析
    expect(summary.runtimeFiles.manifest.version).toBe('1.0.0-c')
    expect(summary.runtimeFiles.python313Pth.content).toContain('..\\modules')
    expect(summary.runtimeFiles.kernel.files).toEqual(expect.arrayContaining(['kernel_instance.json', 'guard.log']))
    expect(summary.runtimeFiles.kernel.files).not.toContain('api_key.txt')
    expect(summary.runtimeFiles.kernel.files).not.toContain('sessions.db')
    const kernelInstance = summary.runtimeFiles.kernel.parsed.find((item: any) => item.file === 'kernel_instance.json')
    expect(kernelInstance.parsed).toMatchObject({ pid: 1234, lease: 'kernel', token: '<redacted>' })
    expect(summary.cacheDirConfig).toMatchObject({
      path: realPath.join(fixture.install, 'eureka-cache-dir.txt'),
      exists: true,
      content: 'C:/EurekaCache'
    })

    // 本地证据留存（仅显式指定时；全部为合成夹具数据，不含真实密钥）
    const evidenceDir = process.env.EUREKA_DIAG_EVIDENCE_DIR
    if (evidenceDir) {
      realFs.mkdirSync(evidenceDir, { recursive: true })
      realFs.copyFileSync(result.path, realPath.join(evidenceDir, 'sample-Eureka-Diagnostics.zip'))
      realFs.writeFileSync(realPath.join(evidenceDir, 'sample-diagnostic-summary.json'), summaryEntry!.getData())
      realFs.writeFileSync(realPath.join(evidenceDir, 'sample-zip-entries.txt'), `${names.join('\n')}\n`)
    }
  })

  it('日志/可选源缺失仍产出 zip，并如实写入 errors', () => {
    const fixture = makeFixture({ emptyUserData: true })
    const result = exportEurekaDiagnostics({}, fixture.deps)

    expect(result.path).toBe(realPath.join(fixture.downloads, 'Eureka-Diagnostics-20261219-120000.zip'))
    expect(realFs.existsSync(result.path)).toBe(true)
    expect(result.files).toContain('diagnostic-summary.json')
    expect(result.errors).toEqual(
      expect.arrayContaining([
        'missing log: logs/app.log',
        'missing log: logs/app-error.log',
        'missing: eureka/events',
        'missing: eureka/kernel',
        'missing: eureka/bridge',
        'missing: eureka/provider/provider_contract.json',
        'missing: sidecar/eureka-runtime-provider',
        'missing: runtime/manifest.json',
        'missing: runtime/python/python313._pth'
      ])
    )
    const zip = new AdmZip(result.path)
    const summary = JSON.parse(zip.getEntry('diagnostic-summary.json')!.getData().toString('utf8')) as any
    expect(summary.errors).toEqual(expect.arrayContaining(['missing log: logs/app.log']))
  })

  it('输出目录不可写（路径为文件）→ 返回 path="" + errors，不抛异常', () => {
    const fixture = makeFixture()
    const notDir = realPath.join(tmpRoot, 'not-a-dir')
    realFs.writeFileSync(notDir, 'x')
    const result = exportEurekaDiagnostics({ outputDir: notDir }, fixture.deps)

    expect(result.path).toBe('')
    expect(result.files.length).toBeGreaterThan(0)
    expect(result.errors?.some((item) => item.startsWith('export failed:'))).toBe(true)
  })

  it('sanitizeDiagnosticEnv 只保留 EUREKA_* 且脱敏 token/key/password', () => {
    const out = sanitizeDiagnosticEnv({
      EUREKA_OK: '1',
      EUREKA_API_KEY: 'secret',
      EUREKA_FOO_PASSWORD: 'pw',
      EUREKA_SERVICE_TOKEN: 'tok',
      EUREKA_PROVIDER_KEYS_PATH: 'C:/keys.json',
      PATH: 'C:/bin',
      HOME: 'C:/Users/x'
    })
    expect(out).toEqual({
      EUREKA_API_KEY: '<redacted>',
      EUREKA_FOO_PASSWORD: '<redacted>',
      EUREKA_OK: '1',
      EUREKA_PROVIDER_KEYS_PATH: 'C:/keys.json',
      EUREKA_SERVICE_TOKEN: '<redacted>'
    })
  })
})

describe('IPC 注册 / reveal 白名单 / preload 字面量一致', () => {
  it('注册幂等（export/reveal 各一次）；reveal 仅允许本次导出路径；preload 使用同一字面量', () => {
    const fixture = makeFixture()
    const handleMock = ipcMain.handle as unknown as {
      mockClear: () => void
      mock: { calls: Array<[string, (...args: any[]) => any]> }
    }
    const showItemMock = shell.showItemInFolder as unknown as ReturnType<typeof vi.fn>
    handleMock.mockClear()
    showItemMock.mockClear()

    registerEurekaDiagnosticsHandlers(fixture.deps)
    registerEurekaDiagnosticsHandlers(fixture.deps)

    const channels = handleMock.mock.calls.map((call) => call[0])
    expect(channels.filter((c) => c === EUREKA_DIAGNOSTICS_CHANNELS.export)).toHaveLength(1)
    expect(channels.filter((c) => c === EUREKA_DIAGNOSTICS_CHANNELS.reveal)).toHaveLength(1)
    expect(EUREKA_DIAGNOSTICS_CHANNELS).toEqual({
      export: 'eureka-diagnostics:export',
      reveal: 'eureka-diagnostics:reveal'
    })

    const exportHandler = handleMock.mock.calls.find((call) => call[0] === 'eureka-diagnostics:export')![1]
    const revealHandler = handleMock.mock.calls.find((call) => call[0] === 'eureka-diagnostics:reveal')![1]

    const exported = exportHandler({})
    expect(exported.path).toBe(realPath.join(fixture.downloads, 'Eureka-Diagnostics-20261219-120000.zip'))
    expect(realFs.existsSync(exported.path)).toBe(true)

    // 任意路径拒绝
    expect(revealHandler({}, realPath.join(tmpRoot, 'arbitrary.zip'))).toBe(false)
    expect(showItemMock).not.toHaveBeenCalled()

    expect(revealHandler({}, exported.path)).toBe(true)
    expect(showItemMock).toHaveBeenCalledWith(exported.path)

    const preloadSource = realFs.readFileSync(realPath.join(process.cwd(), 'src/preload/index.ts'), 'utf8')
    expect(preloadSource).toContain("'eureka-diagnostics:export'")
    expect(preloadSource).toContain("'eureka-diagnostics:reveal'")
    expect(preloadSource).toContain('eurekaDiagnostics:')
  })
})
