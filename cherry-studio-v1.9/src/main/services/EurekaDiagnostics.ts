/**
 * EurekaDiagnostics —— 1.0.0-c 一键诊断导出（主进程）。
 *
 * 目标：目标机用户在无终端的情况下，一键导出一个不含密钥的诊断 zip，用于回传排查
 * 首启/预热失败（例如 bundled runtime 缺模块、provider 失败、日志缺失）。
 *
 * 契约：
 * - IPC 通道为字面量（不写 public/ 契约、不改 IpcChannel.{ts,js}）：
 *   `eureka-diagnostics:export` / `eureka-diagnostics:reveal`（与 preload/index.ts 同值）。
 * - 输出默认 `app.getPath('downloads')/Eureka-Diagnostics-<YYYYMMDD-HHMMSS>.zip`。
 * - 返回 `{ path, files, bytes?, errors? }`；任何错误都 best-effort 收集，失败不抛崩 UI。
 * - 只读、不改变 runtime 状态（仅读取 eurekaRuntimeManager.status()/events(50)）。
 * - 绝不收集 `provider_keys.json` / API key 文件；summary 递归脱敏 token/key/password 字段。
 *
 * 变更档：.trae/documents/20261219_模块0_诊断导出与预热失败态.md
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import AdmZip from 'adm-zip'
import { app, ipcMain, shell } from 'electron'

import { eurekaRuntimeManager } from './EurekaRuntimeManager'

const logger = loggerService.withContext('EurekaDiagnostics')

export const EUREKA_DIAGNOSTICS_CHANNELS = {
  export: 'eureka-diagnostics:export',
  reveal: 'eureka-diagnostics:reveal'
} as const

export const DIAGNOSTICS_FILE_PREFIX = 'Eureka-Diagnostics-'
export const DIAGNOSTICS_SUMMARY_NAME = 'diagnostic-summary.json'
export const MAX_DIAGNOSTIC_FILE_BYTES = 20 * 1024 * 1024
export const MAX_DIAGNOSTIC_TOTAL_BYTES = 96 * 1024 * 1024
export const MAX_RUNTIME_EVENTS = 50
const MAX_SCAN_DEPTH = 4
const MAX_SCAN_FILES = 300
const MAX_PARSED_RUNTIME_JSON_BYTES = 512 * 1024
const MAX_RUNTIME_PTH_BYTES = 64 * 1024

export interface EurekaDiagnosticsResult {
  /** 生成的 zip 路径；失败时为空串。 */
  path: string
  /** 包内条目名（含 diagnostic-summary.json）。 */
  files: string[]
  bytes?: number
  errors?: string[]
}

type FsLike = Pick<
  typeof fs,
  | 'existsSync'
  | 'mkdirSync'
  | 'readdirSync'
  | 'lstatSync'
  | 'statSync'
  | 'readFileSync'
  | 'openSync'
  | 'readSync'
  | 'closeSync'
  | 'rmSync'
>

type PathLike = Pick<typeof path, 'join' | 'resolve' | 'dirname' | 'basename' | 'relative' | 'sep'>

interface OsLike {
  tmpdir?: () => string
  totalmem?: () => number
  freemem?: () => number
  platform?: () => string
  arch?: () => string
  release?: () => string
  type?: () => string
}

interface AppLike {
  getPath?: (name: string) => string
  getVersion?: () => string
  isPackaged?: boolean
  getSystemMemoryInfo?: () => { total?: number; free?: number }
}

export interface EurekaDiagnosticsDeps {
  fs?: FsLike
  path?: PathLike
  os?: OsLike
  env?: Record<string, string | undefined>
  now?: () => Date
  app?: AppLike
  shell?: { showItemInFolder: (fullPath: string) => void }
  runtimeStatus?: () => unknown
  runtimeEvents?: (limit?: number) => unknown[]
  resourcesPath?: string
  execPath?: string
  userDataDir?: string
  outputDir?: string
  tempDir?: string
  platform?: string
  arch?: string
  versions?: Record<string, string | undefined>
}

export interface ExportEurekaDiagnosticsOptions {
  outputDir?: string
}

interface ArchiveEntry {
  name: string
  data: Buffer
}

interface Collector {
  entries: ArchiveEntry[]
  seen: Set<string>
  totalBytes: number
  errors: string[]
}

const SENSITIVE_FIELD_NAME =
  /(token|secret|password|passwd|credential|authorization|api[_-]?key|apikey|private[_-]?key)/i

export function isSensitiveFieldName(name: string): boolean {
  return SENSITIVE_FIELD_NAME.test(name) || /(^|_)key$/i.test(name)
}

function isForbiddenDiagnosticFileName(name: string): boolean {
  const lower = name.toLowerCase()
  if (lower === 'provider_keys.json' || lower.endsWith('.provider_keys.json')) return true
  if (lower.endsWith('.key') || lower.endsWith('.pem')) return true
  if (SENSITIVE_FIELD_NAME.test(lower)) return true
  if (/(^|[._-])token([._-]|$)/.test(lower)) return true
  return false
}

const EXCLUDED_SCAN_EXTENSIONS = [
  '.db',
  '.db-wal',
  '.db-shm',
  '.sqlite',
  '.sqlite3',
  '.wal',
  '.shm',
  '.zip',
  '.gz',
  '.7z',
  '.rar',
  '.png',
  '.jpg',
  '.jpeg',
  '.gif',
  '.webp',
  '.exe',
  '.dll',
  '.node',
  '.pyc',
  '.so',
  '.dylib',
  '.bin'
]

function isExcludedScanFileName(name: string): boolean {
  const lower = name.toLowerCase()
  return EXCLUDED_SCAN_EXTENSIONS.some((ext) => lower.endsWith(ext))
}

function errMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function fmtLocalStamp(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return (
    `${date.getFullYear()}${pad(date.getMonth() + 1)}${pad(date.getDate())}-` +
    `${pad(date.getHours())}${pad(date.getMinutes())}${pad(date.getSeconds())}`
  )
}

function bytesToMb(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? Math.round(value / (1024 * 1024)) : undefined
}

function kbToMb(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? Math.round(value / 1024) : undefined
}

export function sanitizeDiagnosticEnv(env: Record<string, string | undefined>): Record<string, string> {
  const out: Record<string, string> = {}
  for (const key of Object.keys(env).sort()) {
    if (!key.startsWith('EUREKA_')) continue
    const value = env[key]
    if (typeof value !== 'string') continue
    out[key] = isSensitiveFieldName(key) ? '<redacted>' : value
  }
  return out
}

export function redactSensitiveFields(value: unknown, depth = 0, seen = new WeakSet<object>()): unknown {
  if (value == null) return value
  if (typeof value !== 'object') return value
  if (depth > 8) return '<depth-limit>'
  if (seen.has(value as object)) return '<cycle>'
  seen.add(value as object)
  if (Array.isArray(value)) {
    return value.map((item) => redactSensitiveFields(item, depth + 1, seen))
  }
  const out: Record<string, unknown> = {}
  for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
    if (isSensitiveFieldName(key)) {
      out[key] = '<redacted>'
    } else {
      out[key] = redactSensitiveFields(child, depth + 1, seen)
    }
  }
  return out
}

function readFileCapped(
  fsImpl: FsLike,
  file: string,
  maxBytes: number
): { data: Buffer; truncated: boolean; size: number } {
  const stat = fsImpl.lstatSync(file)
  if (stat.isSymbolicLink()) throw new Error('symlink skipped')
  if (!stat.isFile()) throw new Error('not a regular file')
  const size = stat.size
  if (size <= maxBytes) {
    return { data: fsImpl.readFileSync(file), truncated: false, size }
  }
  const length = maxBytes
  const start = size - length
  const buffer = Buffer.alloc(length)
  const fd = fsImpl.openSync(file, 'r')
  try {
    let offset = 0
    while (offset < length) {
      const read = fsImpl.readSync(fd, buffer, offset, length - offset, start + offset)
      if (read <= 0) break
      offset += read
    }
    return { data: offset === length ? buffer : buffer.subarray(0, offset), truncated: true, size }
  } finally {
    fsImpl.closeSync(fd)
  }
}

function addBuffer(collector: Collector, name: string, data: Buffer): boolean {
  const base = name.split('/').pop() ?? name
  if (isForbiddenDiagnosticFileName(base)) {
    collector.errors.push(`skipped sensitive file: ${base}`)
    return false
  }
  if (collector.seen.has(name)) return false
  if (collector.totalBytes + data.length > MAX_DIAGNOSTIC_TOTAL_BYTES) {
    collector.errors.push(`skipped ${name} (total size limit ${MAX_DIAGNOSTIC_TOTAL_BYTES} bytes)`)
    return false
  }
  collector.entries.push({ name, data })
  collector.seen.add(name)
  collector.totalBytes += data.length
  return true
}

function addFile(
  collector: Collector,
  fsImpl: FsLike,
  archiveName: string,
  sourcePath: string,
  options: { missingError?: string; sanitizeJson?: boolean } = {}
): boolean {
  let exists = false
  try {
    exists = fsImpl.existsSync(sourcePath)
  } catch {
    exists = false
  }
  if (!exists) {
    if (options.missingError) collector.errors.push(options.missingError)
    return false
  }
  const base = sourcePath.split(/[\\/]/).pop() ?? sourcePath
  if (isForbiddenDiagnosticFileName(base)) {
    collector.errors.push(`skipped sensitive file: ${base}`)
    return false
  }
  try {
    const stat = fsImpl.lstatSync(sourcePath)
    if (stat.isSymbolicLink() || !stat.isFile()) {
      collector.errors.push(`skipped non-regular file: ${archiveName}`)
      return false
    }
    const read = readFileCapped(fsImpl, sourcePath, MAX_DIAGNOSTIC_FILE_BYTES)
    if (read.truncated) {
      collector.errors.push(`truncated ${archiveName} to last ${MAX_DIAGNOSTIC_FILE_BYTES} bytes (size=${read.size})`)
    }
    let data = read.data
    if (options.sanitizeJson && base.toLowerCase().endsWith('.json') && !read.truncated) {
      try {
        const parsed = JSON.parse(data.toString('utf8')) as unknown
        data = Buffer.from(`${JSON.stringify(redactSensitiveFields(parsed), null, 2)}\n`, 'utf8')
      } catch (error) {
        collector.errors.push(`sanitize parse failed ${archiveName}: ${errMessage(error)}`)
      }
    }
    return addBuffer(collector, archiveName, data)
  } catch (error) {
    collector.errors.push(`read failed ${archiveName}: ${errMessage(error)}`)
    return false
  }
}

function scanDirectory(fsImpl: FsLike, p: PathLike, dir: string, maxDepth = MAX_SCAN_DEPTH): string[] {
  const files: string[] = []
  const visit = (current: string, depth: number): void => {
    if (files.length >= MAX_SCAN_FILES) return
    let entries: fs.Dirent[]
    try {
      entries = fsImpl.readdirSync(current, { withFileTypes: true })
    } catch {
      return
    }
    entries.sort((a, b) => String(a.name).localeCompare(String(b.name)))
    for (const entry of entries) {
      if (files.length >= MAX_SCAN_FILES) return
      const full = p.join(current, entry.name)
      let stat: fs.Stats
      try {
        stat = fsImpl.lstatSync(full)
      } catch {
        continue
      }
      if (stat.isSymbolicLink()) continue
      if (stat.isDirectory()) {
        if (depth < maxDepth) visit(full, depth + 1)
      } else if (stat.isFile()) {
        files.push(full)
      }
    }
  }
  visit(dir, 0)
  return files
}

function collectDirectory(
  collector: Collector,
  fsImpl: FsLike,
  p: PathLike,
  sourceDir: string,
  archivePrefix: string,
  options: { missingError?: string; maxDepth?: number; sanitizeJsonFiles?: boolean } = {}
): string[] {
  let exists = false
  try {
    exists = fsImpl.existsSync(sourceDir)
  } catch {
    exists = false
  }
  if (!exists) {
    if (options.missingError) collector.errors.push(options.missingError)
    return []
  }
  let files: string[] = []
  try {
    files = scanDirectory(fsImpl, p, sourceDir, options.maxDepth ?? MAX_SCAN_DEPTH)
  } catch (error) {
    collector.errors.push(`scan failed ${archivePrefix}: ${errMessage(error)}`)
    return []
  }
  if (files.length === 0) {
    if (options.missingError) collector.errors.push(options.missingError)
    return []
  }
  const rels: string[] = []
  for (const file of files) {
    const rel = p.relative(sourceDir, file).split(/[\\/]/).join('/')
    const base = rel.split('/').pop() ?? rel
    if (isForbiddenDiagnosticFileName(base)) {
      collector.errors.push(`skipped sensitive file: ${base}`)
      continue
    }
    if (isExcludedScanFileName(base)) {
      collector.errors.push(`skipped non-diagnostic file: ${base}`)
      continue
    }
    rels.push(rel)
    addFile(collector, fsImpl, `${archivePrefix}/${rel}`, file, {
      sanitizeJson: options.sanitizeJsonFiles
    })
  }
  return rels
}

function readParsedRuntimeFiles(
  fsImpl: FsLike,
  p: PathLike,
  sourceDir: string,
  rels: string[],
  errors: string[]
): Array<{ file: string; parsed?: unknown; error?: string }> {
  const out: Array<{ file: string; parsed?: unknown; error?: string }> = []
  for (const rel of rels) {
    const base = rel.split('/').pop() ?? rel
    if (!/(lease|guard|instance)/i.test(base) || !base.toLowerCase().endsWith('.json')) continue
    if (isForbiddenDiagnosticFileName(base)) continue
    const full = p.join(sourceDir, ...rel.split('/'))
    try {
      const stat = fsImpl.lstatSync(full)
      if (!stat.isFile() || stat.size > MAX_PARSED_RUNTIME_JSON_BYTES) {
        out.push({ file: rel, error: 'too large or not a regular file' })
        continue
      }
      const parsed = JSON.parse(fsImpl.readFileSync(full, 'utf8')) as unknown
      out.push({ file: rel, parsed: redactSensitiveFields(parsed) })
    } catch (error) {
      const message = errMessage(error)
      out.push({ file: rel, error: message })
      errors.push(`parse failed ${rel}: ${message}`)
    }
  }
  return out
}

function safeCall<T>(fn: () => T, errors: string[], label: string): T | undefined {
  try {
    return fn()
  } catch (error) {
    errors.push(`${label}: ${errMessage(error)}`)
    return undefined
  }
}

function pickUniqueZipPath(fsImpl: FsLike, p: PathLike, outputDir: string, stamp: string): string {
  const base = p.join(outputDir, `${DIAGNOSTICS_FILE_PREFIX}${stamp}`)
  let candidate = `${base}.zip`
  let index = 1
  while (fsImpl.existsSync(candidate)) {
    candidate = `${base}-${index}.zip`
    index += 1
  }
  return candidate
}

/**
 * 收集并打包诊断信息（同步、best-effort、不抛错）。
 * 返回 path 为空串表示打包失败（errors 必有内容）。
 */
export function exportEurekaDiagnostics(
  options: ExportEurekaDiagnosticsOptions = {},
  deps: EurekaDiagnosticsDeps = {}
): EurekaDiagnosticsResult {
  const errors: string[] = []
  const fsImpl = deps.fs ?? fs
  const p = deps.path ?? path
  const osImpl = deps.os ?? os
  const env = deps.env ?? process.env
  const now = deps.now ?? (() => new Date())
  const appLike = deps.app ?? (app as unknown as AppLike)

  const collector: Collector = { entries: [], seen: new Set(), totalBytes: 0, errors }
  const warnings = collector.errors

  let userData = ''
  if (deps.userDataDir) {
    userData = deps.userDataDir
  } else {
    userData = safeCall(() => appLike.getPath?.('userData') ?? '', warnings, 'getPath(userData)') ?? ''
  }
  if (!userData) warnings.push('userData path unavailable')

  let tempDir = deps.tempDir ?? ''
  if (!tempDir) {
    tempDir = safeCall(() => osImpl.tmpdir?.() ?? '', warnings, 'os.tmpdir') ?? ''
  }

  let outputDir = options.outputDir ?? deps.outputDir ?? ''
  if (!outputDir) {
    outputDir = safeCall(() => appLike.getPath?.('downloads') ?? '', warnings, 'getPath(downloads)') ?? ''
  }
  if (!outputDir && tempDir) outputDir = p.join(tempDir, 'EurekaDiagnostics')
  if (!outputDir) warnings.push('output directory unavailable')

  const execPath = deps.execPath ?? (typeof process !== 'undefined' ? process.execPath : '')
  const installRoot = execPath ? p.dirname(execPath) : ''
  const cacheDirConfigPath = installRoot ? p.join(installRoot, 'eureka-cache-dir.txt') : ''
  const resourcesPath =
    deps.resourcesPath ??
    (typeof (process as unknown as { resourcesPath?: string }).resourcesPath === 'string'
      ? ((process as unknown as { resourcesPath?: string }).resourcesPath as string)
      : '')
  const runtimeRootFromEnv = (env.EUREKA_RUNTIME_ROOT ?? '').trim()
  const runtimeRoot = runtimeRootFromEnv || (resourcesPath ? p.join(resourcesPath, 'runtime') : '')

  const eurekaDir = userData ? p.join(userData, 'eureka') : ''
  const logsDir = userData ? p.join(userData, 'logs') : ''
  const eventsDir = eurekaDir ? p.join(eurekaDir, 'events') : ''
  const kernelDir = eurekaDir ? p.join(eurekaDir, 'kernel') : ''
  const bridgeDir = eurekaDir ? p.join(eurekaDir, 'bridge') : ''
  const providerContractPath = eurekaDir ? p.join(eurekaDir, 'provider', 'provider_contract.json') : ''
  const sidecarDir = tempDir ? p.join(tempDir, 'eureka-runtime-provider') : ''

  // 1) 最近应用日志（app.log / app-error.log；每文件上限 20MB，超出取尾部）
  if (logsDir) {
    for (const name of ['app.log', 'app-error.log']) {
      addFile(collector, fsImpl, `logs/${name}`, p.join(logsDir, name), {
        missingError: `missing log: logs/${name}`
      })
    }
  }

  // 2) runtime 事件目录
  collectDirectory(collector, fsImpl, p, eventsDir, 'eureka/events', {
    missingError: 'missing: eureka/events',
    maxDepth: 2
  })

  // 3) kernel 目录（日志 / guard / lease）
  const kernelRelFiles = collectDirectory(collector, fsImpl, p, kernelDir, 'eureka/kernel', {
    missingError: 'missing: eureka/kernel',
    maxDepth: 3,
    sanitizeJsonFiles: true
  })

  // 4) bridge 目录（逻辑日志 / sidecar）
  const bridgeRelFiles = collectDirectory(collector, fsImpl, p, bridgeDir, 'eureka/bridge', {
    missingError: 'missing: eureka/bridge',
    maxDepth: 3,
    sanitizeJsonFiles: true
  })

  // 5) provider 契约（仅精确文件；绝不收集 provider_keys.json）
  if (providerContractPath) {
    addFile(collector, fsImpl, 'eureka/provider/provider_contract.json', providerContractPath, {
      missingError: 'missing: eureka/provider/provider_contract.json',
      sanitizeJson: true
    })
  }

  // 6) sidecar 目录
  if (sidecarDir) {
    collectDirectory(collector, fsImpl, p, sidecarDir, 'sidecar/eureka-runtime-provider', {
      missingError: 'missing: sidecar/eureka-runtime-provider',
      maxDepth: 2
    })
  }

  // 7) 安装根 eureka-cache-dir.txt（如存在）
  let cacheDirConfigContent: string | undefined
  if (cacheDirConfigPath) {
    const added = addFile(collector, fsImpl, 'install/eureka-cache-dir.txt', cacheDirConfigPath)
    if (added) {
      cacheDirConfigContent = safeCall(
        () => fsImpl.readFileSync(cacheDirConfigPath, 'utf8').trim(),
        warnings,
        'read eureka-cache-dir.txt'
      )
    }
  }

  // 8) runtime manifest 与 python313._pth（若可读）
  let manifestInfo: Record<string, unknown> | undefined
  let pthInfo: Record<string, unknown> | undefined
  if (runtimeRoot) {
    const manifestPath = p.join(runtimeRoot, 'manifest.json')
    if (
      addFile(collector, fsImpl, 'runtime/manifest.json', manifestPath, {
        missingError: 'missing: runtime/manifest.json'
      })
    ) {
      try {
        const parsed = JSON.parse(fsImpl.readFileSync(manifestPath, 'utf8')) as Record<string, unknown>
        manifestInfo = {
          path: manifestPath,
          exists: true,
          version:
            typeof parsed.version === 'string'
              ? parsed.version
              : typeof parsed.schema_version === 'string'
                ? parsed.schema_version
                : null,
          keys: Object.keys(parsed).slice(0, 40)
        }
      } catch (error) {
        manifestInfo = { path: manifestPath, exists: true, parseError: errMessage(error) }
        warnings.push(`parse failed runtime/manifest.json: ${errMessage(error)}`)
      }
    } else {
      manifestInfo = { path: manifestPath, exists: false }
    }

    const pthPath = p.join(runtimeRoot, 'python', 'python313._pth')
    if (
      addFile(collector, fsImpl, 'runtime/python/python313._pth', pthPath, {
        missingError: 'missing: runtime/python/python313._pth'
      })
    ) {
      try {
        const raw = readFileCapped(fsImpl, pthPath, MAX_RUNTIME_PTH_BYTES)
        pthInfo = {
          path: pthPath,
          exists: true,
          content: raw.data.toString('utf8'),
          truncated: raw.truncated
        }
      } catch (error) {
        pthInfo = { path: pthPath, exists: true, readError: errMessage(error) }
        warnings.push(`read failed runtime/python/python313._pth: ${errMessage(error)}`)
      }
    } else {
      pthInfo = { path: pthPath, exists: false }
    }
  } else {
    manifestInfo = { path: '', exists: false, unavailable: true }
    pthInfo = { path: '', exists: false, unavailable: true }
  }

  // 9) runtime 快照（只读；不改变 runtime 状态）
  const runtimeStatusFn = deps.runtimeStatus ?? (() => eurekaRuntimeManager.status())
  const runtimeEventsFn = deps.runtimeEvents ?? ((limit?: number) => eurekaRuntimeManager.events(limit))
  const runtimeStatus = safeCall(runtimeStatusFn, warnings, 'runtime status')
  const runtimeEventsRaw = safeCall(() => runtimeEventsFn(MAX_RUNTIME_EVENTS), warnings, 'runtime events')
  const runtimeEvents = Array.isArray(runtimeEventsRaw) ? runtimeEventsRaw.slice(-MAX_RUNTIME_EVENTS) : []

  // 10) guard / lease 解析（仅小 JSON，原文件名一并记录）
  const kernelParsed = readParsedRuntimeFiles(fsImpl, p, kernelDir, kernelRelFiles, warnings)
  const bridgeParsed = readParsedRuntimeFiles(fsImpl, p, bridgeDir, bridgeRelFiles, warnings)

  // 11) 环境与内存
  const sanitizedEnv = sanitizeDiagnosticEnv(env)
  const pathValue = env.PATH ?? env.Path ?? ''
  const electronMem = safeCall(
    () => (typeof appLike.getSystemMemoryInfo === 'function' ? appLike.getSystemMemoryInfo() : undefined),
    warnings,
    'app.getSystemMemoryInfo'
  )
  const osTotalMb = bytesToMb(safeCall(() => osImpl.totalmem?.(), warnings, 'os.totalmem'))
  const osFreeMb = bytesToMb(safeCall(() => osImpl.freemem?.(), warnings, 'os.freemem'))
  const electronTotalMb = kbToMb(electronMem?.total)
  const electronFreeMb = kbToMb(electronMem?.free)
  const totalMb = electronTotalMb ?? osTotalMb
  const freeMb = electronFreeMb ?? osFreeMb
  const availMb = osFreeMb ?? electronFreeMb

  const appVersion = safeCall(() => appLike.getVersion?.() ?? '', warnings, 'app.getVersion') || ''
  const platform =
    deps.platform ??
    safeCall(() => osImpl.platform?.() ?? process.platform, warnings, 'os.platform') ??
    process.platform
  const arch = deps.arch ?? safeCall(() => osImpl.arch?.() ?? process.arch, warnings, 'os.arch') ?? process.arch
  const osRelease = safeCall(() => osImpl.release?.() ?? '', warnings, 'os.release') ?? ''
  const osType = safeCall(() => osImpl.type?.() ?? '', warnings, 'os.type') ?? ''
  const versions = deps.versions ?? process.versions

  const summary = redactSensitiveFields({
    schema: 'eureka-diagnostics-summary/v1',
    generatedAt: now().toISOString(),
    app: {
      version: appVersion,
      isPackaged: Boolean(appLike.isPackaged)
    },
    process: {
      platform,
      arch,
      osRelease,
      osType,
      pid: process.pid,
      versions: {
        electron: versions?.electron,
        node: versions?.node,
        chrome: versions?.chrome,
        v8: versions?.v8
      }
    },
    paths: {
      userData,
      logsDir,
      outputDir,
      tempDir,
      sidecarDir,
      installRoot,
      cacheDirConfigPath,
      runtimeRoot
    },
    memory: {
      totalMb,
      freeMb,
      availMb,
      osTotalMb,
      osFreeMb,
      electronTotalMb,
      electronFreeMb,
      source: electronMem ? 'electron.app.getSystemMemoryInfo+os' : 'os'
    },
    env: sanitizedEnv,
    pathInfo: {
      length: pathValue.length,
      entries: pathValue ? pathValue.split(/[\\/]/).filter(Boolean).length : 0
    },
    runtime: {
      status: redactSensitiveFields(runtimeStatus),
      recentEvents: redactSensitiveFields(runtimeEvents)
    },
    runtimeFiles: {
      manifest: manifestInfo,
      python313Pth: pthInfo,
      kernel: { files: kernelRelFiles, parsed: kernelParsed },
      bridge: { files: bridgeRelFiles, parsed: bridgeParsed }
    },
    cacheDirConfig: {
      path: cacheDirConfigPath,
      exists: Boolean(cacheDirConfigContent !== undefined),
      content: cacheDirConfigContent
    },
    files: [...collector.entries.map((entry) => entry.name), DIAGNOSTICS_SUMMARY_NAME],
    errors
  }) as unknown as Record<string, unknown>

  const summaryData = Buffer.from(`${JSON.stringify(summary, null, 2)}\n`, 'utf8')
  addBuffer(collector, DIAGNOSTICS_SUMMARY_NAME, summaryData)

  const files = collector.entries.map((entry) => entry.name)

  if (!outputDir) {
    errors.push('output directory unavailable')
    return { path: '', files, errors }
  }

  let targetPath = ''
  try {
    fsImpl.mkdirSync(outputDir, { recursive: true })
    targetPath = pickUniqueZipPath(fsImpl, p, outputDir, fmtLocalStamp(now()))
    const zip = new AdmZip()
    for (const entry of collector.entries) {
      zip.addFile(entry.name, entry.data)
    }
    zip.writeZip(targetPath)
  } catch (error) {
    errors.push(`export failed: ${errMessage(error)}`)
    logger.warn('[EurekaDiagnostics] export failed', { error: errMessage(error) })
    return { path: '', files, errors }
  }

  let bytes: number | undefined
  try {
    bytes = fsImpl.statSync(targetPath).size
  } catch (error) {
    errors.push(`stat zip failed: ${errMessage(error)}`)
  }

  logger.info('[EurekaDiagnostics] exported', { path: targetPath, files: files.length, bytes })
  return { path: targetPath, files, bytes, errors }
}

let handlersRegistered = false
const exportedPaths = new Set<string>()

export function isRevealableDiagnosticsPath(targetPath: string): boolean {
  return typeof targetPath === 'string' && targetPath.length > 0 && exportedPaths.has(targetPath)
}

export function registerEurekaDiagnosticsHandlers(deps: EurekaDiagnosticsDeps = {}): void {
  if (handlersRegistered) return
  handlersRegistered = true

  const fsImpl = deps.fs ?? fs
  const shellImpl = deps.shell ?? shell

  ipcMain.handle(EUREKA_DIAGNOSTICS_CHANNELS.export, () => {
    try {
      const result = exportEurekaDiagnostics({}, deps)
      if (result.path) exportedPaths.add(result.path)
      return result
    } catch (error) {
      const message = errMessage(error)
      logger.warn('[EurekaDiagnostics] IPC export threw', { error: message })
      return { path: '', files: [], errors: [`export failed: ${message}`] } satisfies EurekaDiagnosticsResult
    }
  })

  ipcMain.handle(EUREKA_DIAGNOSTICS_CHANNELS.reveal, (_event: unknown, targetPath: string) => {
    try {
      if (!isRevealableDiagnosticsPath(targetPath)) return false
      if (!fsImpl.existsSync(targetPath)) return false
      shellImpl.showItemInFolder(targetPath)
      return true
    } catch (error) {
      logger.warn('[EurekaDiagnostics] reveal failed', { error: errMessage(error) })
      return false
    }
  })
}
