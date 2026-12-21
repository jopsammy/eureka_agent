/**
 * services/blackbox/targetDiagnostics.ts——目标机诊断与 app 错误摘要采集 helper。
 *
 * 纯/DI 设计：所有文件系统、端口探测、时钟、环境均注入，零 Electron import、零真实 IO，
 * 便于 vitest node 环境用内存 fixture 复算；生产真实 node:fs / TCP 探测装配在 ./index.ts。
 *
 * 两个产物（导出侧写入 target-diagnostics.json / app-error-digest.json）：
 * - target-diagnostics：app 概要 / runtime manifest 与 modules 实盘对账 / HSG/CUI 服务线索 /
 *   dataDirs（hsg/cui/aux（旧）/auxiliary/bridge/kernel）/ 端口 expected-actual-LISTENING；
 * - app-error-digest：扫描 <userData>/logs 下最近 app.*.log 的尾窗（每文件最多 4MB，防大文件），
 *   去噪后提取错误行并做指纹聚合（时间戳/session id/路径末段规范化），输出 top≤30。
 *
 * 纪律：fail-open（单项失败记 reason/error，不抛穿）；路径只输出末段/相对名；样本经
 * sanitizeSummary（与 export 同源）+ 常见密钥形态脱敏；不写用户数据、不杀进程。
 */
import { basename, join } from 'node:path'

import { sanitizeSummary } from '@eureka/blackbox'

export const TARGET_DIAGNOSTICS_SCHEMA_VERSION = '1.0.0'
export const APP_ERROR_DIGEST_SCHEMA_VERSION = '1.0.0'
export const TARGET_DIAGNOSTICS_ABSENT_REASON = 'target_diagnostics_not_injected'
export const APP_ERROR_DIGEST_ABSENT_REASON = 'app_error_digest_not_injected'

export const HSG_DEFAULT_PORT = 8779
const MAX_SCAN_ENTRIES = 6000
const MAX_FINGERPRINT_CHARS = 240
const MAX_SAMPLE_CHARS = 300

// ---------------------------------------------------------------------------
// DI 面类型
// ---------------------------------------------------------------------------

export interface DiagnosticsFsEntry {
  name: string
  isDirectory: boolean
  isFile: boolean
}

export interface DiagnosticsFsStat {
  isDirectory: boolean
  isFile: boolean
  size: number
  mtimeMs: number
}

export interface DiagnosticsFileTail {
  text: string
  bytesRead: number
  truncated: boolean
  size: number | null
}

/** 只读文件系统最小面（生产 = node:fs 包装；测试 = 内存 fixture）。 */
export interface DiagnosticsFs {
  exists(path: string): boolean
  stat(path: string): DiagnosticsFsStat | null
  readDir(path: string): DiagnosticsFsEntry[] | null
  readFile(path: string): string | null
  readFileTail?(path: string, maxBytes: number): DiagnosticsFileTail | null
}

export interface PortProbeOutcome {
  listening: boolean | null
  method?: string | null
  reason?: string | null
}

export type PortProbeFn = (port: number) => Promise<PortProbeOutcome> | PortProbeOutcome

export interface DiagnosticsInstanceInfo {
  instanceTag: string
  mode: string
  spectrumOffset: number
}

export interface TargetDiagnosticsDeps {
  now(): number
  env: Record<string, string | undefined>
  app: {
    version: string | null
    isPackaged: boolean | null
    platform: string
    arch: string
  }
  instanceInfo: DiagnosticsInstanceInfo | null
  runtimeRoot: string | null
  modulesRoot?: string | null
  userDataDir: string | null
  fs: DiagnosticsFs
  runtimePorts?: unknown | null
  runtimePortsReason?: string | null
  bridgeSidecar?: Record<string, unknown> | null
  probePort?: PortProbeFn | null
  hsgPort?: number | null
}

export interface AppErrorDigestDeps {
  now(): number
  logsDir: string | null
  fs: DiagnosticsFs
  maxFiles?: number
  maxTailBytes?: number
  topN?: number
}

// ---------------------------------------------------------------------------
// 报告形态（机读字段，字符串均只含相对名/末段/脱敏文本）
// ---------------------------------------------------------------------------

export interface TargetDiagnosticsApp {
  version: string | null
  isPackaged: boolean | null
  platform: string | null
  arch: string | null
  instanceTag: string | null
  mode: string | null
  spectrumOffset: number | null
  instanceSource: 'instanceInfo' | 'env' | 'absent'
}

export interface ManifestModuleDrift {
  name: string
  manifestFiles: number
  actualFiles: number
  diff: number
}

export interface TargetDiagnosticsModules {
  absent?: boolean
  reason?: string
  runtimeRootTail?: string | null
  runtimeRootSource?: string | null
  modulesDirTail?: string | null
  modulesDirExists?: boolean
  manifestReadable: boolean
  manifestReason: string | null
  manifestSchemaVersion?: string | null
  manifestModules: number | null
  actualModuleDirs: number | null
  missingModules: string[]
  extraDirs: string[]
  manifestFileCount: number | null
  manifestFileCountComplete?: boolean
  actualFileCount: number | null
  fileCountDiff: number | null
  fileCountsMatch: boolean
  countsMatch: boolean
  fileCountDrift: ManifestModuleDrift[]
}

export interface HsgDiagnostics {
  port: number | null
  portSource: string
  listening: boolean | null
  probeMethod: string | null
  reason: string | null
}

export interface CuiDirDiagnostics {
  exists: boolean
  fileCount: number
  nonEmpty: boolean
  error?: string
}

export interface CuiReportDiagnostics {
  exists: boolean
  fileName: string | null
  readable: boolean
  reason?: string | null
  status?: string | null
  updatedAt?: string | number | null
  mtimeMs?: number | null
}

export interface CuiDiagnostics {
  absent?: boolean
  reason?: string
  dir?: CuiDirDiagnostics
  report?: CuiReportDiagnostics
}

export interface TargetDiagnosticsServices {
  hsg?: HsgDiagnostics
  cui?: CuiDiagnostics
}

export interface DataDirInfo {
  exists: boolean
  fileCount: number
  nonEmpty: boolean
  isDirectory?: boolean
  error?: string
  truncated?: boolean
}

export interface TargetDiagnosticsDataDirs {
  absent?: boolean
  reason?: string
  rootLabel?: string
  hsg?: DataDirInfo
  cui?: DataDirInfo
  aux?: DataDirInfo
  auxiliary?: DataDirInfo
  bridge?: DataDirInfo
  kernel?: DataDirInfo
}

export interface PortDiagnostics {
  expected: number | null
  expectedSource: string | null
  actual: number | null
  actualSource: string | null
  port: number | null
  listening: boolean | null
  probeMethod: string | null
  reason: string | null
}

export interface TargetDiagnosticsPorts {
  api?: PortDiagnostics
  kernel?: PortDiagnostics
  bridge?: PortDiagnostics
  runtimePortsReadable?: boolean
  runtimePortsReason?: string | null
  bridgeSidecarPresent?: boolean
}

export interface TargetDiagnosticsReport {
  schemaVersion: string
  capturedAtMs: number
  absent?: boolean
  reason?: string
  error?: string
  app?: TargetDiagnosticsApp
  modules?: TargetDiagnosticsModules
  services?: TargetDiagnosticsServices
  dataDirs?: TargetDiagnosticsDataDirs
  ports?: TargetDiagnosticsPorts
  overall?: { status: 'ok' | 'degraded' | 'absent'; warningCount: number }
  warnings?: string[]
}

export type AppErrorCategory = 'ENOENT' | 'spawn' | 'i18n' | 'kernel' | 'bridge' | 'other'

export interface AppErrorDigestFile {
  name: string
  bytes: number | null
  readBytes: number
  truncated: boolean
  errorLines: number
  error?: string
}

export interface AppErrorDigestItem {
  fingerprint: string
  count: number
  firstSeen: string | null
  lastSeen: string | null
  firstSeenMs: number | null
  lastSeenMs: number | null
  level: string | null
  category: AppErrorCategory
  sample: string
}

export interface AppErrorDigestReport {
  schemaVersion: string
  capturedAtMs: number
  absent?: boolean
  reason?: string
  error?: string
  scannedFiles?: AppErrorDigestFile[]
  readBytes?: number
  totalErrorLines?: number
  noiseFiltered?: number
  items?: AppErrorDigestItem[]
  truncatedGroups?: number
  warnings?: string[]
}

// ---------------------------------------------------------------------------
// 脱敏与 absent 构造
// ---------------------------------------------------------------------------

export function redactSecretsInText(text: string): string {
  return text
    .replace(/\bsk-[A-Za-z0-9_-]{8,}\b/g, '[REDACTED]')
    .replace(/(Bearer\s+)[A-Za-z0-9._~+/=-]+/gi, '$1[REDACTED]')
    .replace(/((?:api[_-]?key|access[_-]?token|refresh[_-]?token|token|password|passwd|secret|authorization)\s*["']?\s*[:=]\s*["']?)([^\s"',}]+)/gi, '$1[REDACTED]')
}

/** 路径只留末段（复用 @eureka/blackbox sanitizeSummary）+ 常见密钥形态脱敏。 */
export function sanitizeDiagnosticText(text: string): string {
  return redactSecretsInText(sanitizeSummary(text))
}

export function deepSanitizeDiagnosticReport<T>(value: T): T {
  if (typeof value === 'string') return sanitizeDiagnosticText(value) as T
  if (Array.isArray(value)) return value.map((v) => deepSanitizeDiagnosticReport(v)) as T
  if (value !== null && typeof value === 'object') {
    const out: Record<string, unknown> = {}
    for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
      out[k] = deepSanitizeDiagnosticReport(v)
    }
    return out as T
  }
  return value
}

export function makeAbsentTargetDiagnostics(reason: string, capturedAtMs: number, error?: string): TargetDiagnosticsReport {
  return {
    schemaVersion: TARGET_DIAGNOSTICS_SCHEMA_VERSION,
    capturedAtMs,
    absent: true,
    reason,
    ...(error ? { error: sanitizeDiagnosticText(error).slice(0, 300) } : {}),
    overall: { status: 'absent', warningCount: 0 },
    warnings: []
  }
}

export function makeAbsentAppErrorDigest(reason: string, capturedAtMs: number, error?: string): AppErrorDigestReport {
  return {
    schemaVersion: APP_ERROR_DIGEST_SCHEMA_VERSION,
    capturedAtMs,
    absent: true,
    reason,
    ...(error ? { error: sanitizeDiagnosticText(error).slice(0, 300) } : {}),
    scannedFiles: [],
    readBytes: 0,
    totalErrorLines: 0,
    noiseFiltered: 0,
    items: [],
    truncatedGroups: 0,
    warnings: []
  }
}

// ---------------------------------------------------------------------------
// 小工具
// ---------------------------------------------------------------------------

function trim(value: string | null | undefined): string {
  return (value ?? '').trim()
}

function trimmedOrNull(value: string | null | undefined): string | null {
  const t = trim(value)
  return t === '' ? null : t
}

function positiveInt(value: unknown): number | null {
  const n = typeof value === 'number' ? value : typeof value === 'string' && value.trim() !== '' ? Number(value.trim()) : NaN
  return Number.isInteger(n) && n > 0 ? n : null
}

function integerOrNull(value: unknown): number | null {
  const n = typeof value === 'number' ? value : typeof value === 'string' && value.trim() !== '' ? Number(value.trim()) : NaN
  return Number.isInteger(n) ? n : null
}

function parseUrlPort(value: string | undefined): number | null {
  const raw = trim(value)
  if (raw === '') return null
  const m = /:(\d+)(?:\/|$)/.exec(raw)
  if (m === null) return null
  return positiveInt(m[1])
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null
}

function pathTail(pathValue: string | null | undefined): string | null {
  const t = trim(pathValue)
  if (t === '') return null
  const b = basename(t)
  return b === '' ? null : b
}

// ---------------------------------------------------------------------------
// 端口解析（HSG 与 EurekaAuxServices.resolveHsgPort 同式）
// ---------------------------------------------------------------------------

export function resolveHsgPortFromEnv(env: Record<string, string | undefined>): { port: number; source: 'env' | 'spectrum' } {
  const explicit = positiveInt(env.EUREKA_HSG_PORT)
  if (explicit !== null) return { port: explicit, source: 'env' }
  const offsetRaw = Number(trim(env.EUREKA_SPECTRUM_OFFSET))
  const offset = Number.isInteger(offsetRaw) ? offsetRaw : 0
  const candidate = HSG_DEFAULT_PORT + offset
  return { port: candidate > 0 ? candidate : HSG_DEFAULT_PORT, source: 'spectrum' }
}

async function probePortSafe(
  probe: PortProbeFn | null | undefined,
  port: number | null
): Promise<{ listening: boolean | null; method: string | null; reason: string | null }> {
  if (port === null) return { listening: null, method: 'none', reason: 'no_port_resolved' }
  if (typeof probe !== 'function') return { listening: null, method: 'none', reason: 'port_probe_unavailable' }
  try {
    const outcome = await probe(port)
    const listening = typeof outcome?.listening === 'boolean' ? outcome.listening : null
    const method = typeof outcome?.method === 'string' && outcome.method !== '' ? outcome.method : 'tcp_connect'
    let reason = typeof outcome?.reason === 'string' && outcome.reason !== '' ? outcome.reason : null
    if (listening === false && reason === null) reason = 'not_listening'
    if (listening === null && reason === null) reason = 'probe_inconclusive'
    return { listening, method, reason }
  } catch (e) {
    const msg = sanitizeDiagnosticText(e instanceof Error ? e.message : String(e)).slice(0, 120)
    return { listening: null, method: 'tcp_connect', reason: msg === '' ? 'probe_failed' : msg }
  }
}

// ---------------------------------------------------------------------------
// 文件系统只读统计（有界，避免大目录拖慢导出）
// ---------------------------------------------------------------------------

function countFilesRecursive(
  fs: DiagnosticsFs,
  root: string
): { files: number; dirs: number; truncated: boolean; ok: boolean } {
  const stack = [root]
  let files = 0
  let dirs = 0
  let seen = 0
  let truncated = false
  let ok = true
  while (stack.length > 0) {
    const dir = stack.pop()!
    let entries: DiagnosticsFsEntry[] | null
    try {
      entries = fs.readDir(dir)
    } catch {
      entries = null
    }
    if (entries === null) {
      ok = false
      continue
    }
    seen += entries.length
    if (seen > MAX_SCAN_ENTRIES) truncated = true
    for (const entry of entries) {
      if (entry.isDirectory) {
        dirs += 1
        if (seen <= MAX_SCAN_ENTRIES) stack.push(join(dir, entry.name))
      } else if (entry.isFile) {
        files += 1
      }
      if (seen > MAX_SCAN_ENTRIES) break
    }
    if (seen > MAX_SCAN_ENTRIES) break
  }
  return { files, dirs, truncated, ok }
}

function inspectDataDir(fs: DiagnosticsFs, dir: string): DataDirInfo {
  let stat: DiagnosticsFsStat | null
  let exists = false
  try {
    stat = fs.stat(dir)
    exists = stat !== null || fs.exists(dir)
  } catch {
    stat = null
    exists = false
  }
  if (!exists) return { exists: false, fileCount: 0, nonEmpty: false, isDirectory: false }
  if (stat === null) return { exists: true, fileCount: 0, nonEmpty: false, error: 'stat_failed' }
  if (!stat.isDirectory) return { exists: true, fileCount: 0, nonEmpty: false, isDirectory: false }
  const counted = countFilesRecursive(fs, dir)
  return {
    exists: true,
    fileCount: counted.files,
    nonEmpty: counted.files > 0,
    isDirectory: true,
    ...(counted.ok ? {} : { error: 'read_dir_failed' }),
    ...(counted.truncated ? { truncated: true } : {})
  }
}

// ---------------------------------------------------------------------------
// target-diagnostics 采集
// ---------------------------------------------------------------------------

interface ManifestModuleEntry {
  name: string
  files: number | null
}

function extractManifestModules(
  parsed: unknown
): { ok: true; modules: ManifestModuleEntry[]; schemaVersion: string | null } | { ok: false; reason: string } {
  const root = asRecord(parsed)
  if (root === null) return { ok: false, reason: 'manifest_structure_unknown' }
  let rawList: unknown = null
  if (Array.isArray(root.modules)) {
    rawList = root.modules
  } else {
    const mirror = asRecord(root.modulesMirror)
    if (mirror !== null && Array.isArray(mirror.modules)) rawList = mirror.modules
    else if (root.modules !== undefined && root.modules !== null && typeof root.modules === 'object') rawList = root.modules
  }
  if (rawList === null) return { ok: false, reason: 'manifest_structure_unknown' }

  const modules: ManifestModuleEntry[] = []
  if (Array.isArray(rawList)) {
    for (const item of rawList) {
      const it = asRecord(item)
      if (it === null) continue
      let name = trim(typeof it.name === 'string' ? it.name : '')
      if (name === '' && Array.isArray(it.paths)) {
        for (const p of it.paths) {
          if (typeof p === 'string' && p.trim() !== '') {
            name = basename(p.trim().replace(/\\/g, '/'))
            if (name !== '') break
          }
        }
      }
      if (name === '') continue
      const files = positiveOrZeroInt(it.files) ?? positiveOrZeroInt(it.fileCount)
      modules.push({ name, files })
    }
  } else {
    const map = asRecord(rawList)
    if (map !== null) {
      for (const [key, value] of Object.entries(map)) {
        const name = key.trim()
        if (name === '') continue
        const entry = asRecord(value)
        const files = entry !== null ? positiveOrZeroInt(entry.files) ?? positiveOrZeroInt(entry.fileCount) : null
        modules.push({ name, files })
      }
    }
  }
  if (modules.length === 0) return { ok: false, reason: 'manifest_structure_unknown' }
  const schemaVersion =
    typeof root.schemaVersion === 'string' ? root.schemaVersion : typeof root.version === 'string' ? root.version : null
  return { ok: true, modules, schemaVersion }
}

function positiveOrZeroInt(value: unknown): number | null {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) return null
  return Math.trunc(value)
}

function buildAppSection(deps: TargetDiagnosticsDeps): TargetDiagnosticsApp {
  const env = deps.env
  const appVersion = trimmedOrNull(deps.app.version)
  let instanceTag: string | null = null
  let mode: string | null = null
  let spectrumOffset: number | null = null
  let instanceSource: 'instanceInfo' | 'env' | 'absent' = 'absent'
  if (deps.instanceInfo !== null && trim(deps.instanceInfo.instanceTag) !== '') {
    instanceTag = deps.instanceInfo.instanceTag
    mode = deps.instanceInfo.mode
    spectrumOffset = deps.instanceInfo.spectrumOffset
    instanceSource = 'instanceInfo'
  } else {
    const envTag = trimmedOrNull(env.EUREKA_INSTANCE_TAG) ?? trimmedOrNull(env.EUREKA_RUNTIME_TAG)
    const envMode = trim(env.EUREKA_SELF_ITERATION) === '1' ? 'self-iteration' : trimmedOrNull(env.EUREKA_MODE)
    const envOffset = integerOrNull(env.EUREKA_SPECTRUM_OFFSET)
    instanceTag = envTag
    mode = envMode
    spectrumOffset = envOffset
    if (envTag !== null || envMode !== null || envOffset !== null) instanceSource = 'env'
  }
  return {
    version: appVersion,
    isPackaged: typeof deps.app.isPackaged === 'boolean' ? deps.app.isPackaged : null,
    platform: trimmedOrNull(deps.app.platform),
    arch: trimmedOrNull(deps.app.arch),
    instanceTag,
    mode,
    spectrumOffset,
    instanceSource
  }
}

function buildModulesSection(deps: TargetDiagnosticsDeps, warnings: string[]): TargetDiagnosticsModules {
  const runtimeRoot = trimmedOrNull(deps.runtimeRoot)
  const emptyAbsent = (reason: string): TargetDiagnosticsModules => ({
    absent: true,
    reason,
    manifestReadable: false,
    manifestReason: reason,
    manifestModules: null,
    actualModuleDirs: null,
    missingModules: [],
    extraDirs: [],
    manifestFileCount: null,
    actualFileCount: null,
    fileCountDiff: null,
    fileCountsMatch: false,
    countsMatch: false,
    fileCountDrift: []
  })
  if (runtimeRoot === null) return emptyAbsent('runtime_root_unresolved')
  if (!deps.fs.exists(runtimeRoot)) return emptyAbsent('runtime_root_not_found')

  const modulesRoot = trimmedOrNull(deps.modulesRoot) ?? join(runtimeRoot, 'modules')
  const modulesDirStat = deps.fs.stat(modulesRoot)
  const modulesDirExists = modulesDirStat?.isDirectory === true
  let entries: DiagnosticsFsEntry[] | null = null
  if (modulesDirExists) {
    try {
      entries = deps.fs.readDir(modulesRoot)
    } catch {
      entries = null
    }
  }
  if (modulesDirExists && entries === null) warnings.push('modules_dir_unreadable')
  const actualDirs = (entries ?? [])
    .filter((e) => e.isDirectory)
    .map((e) => e.name)
    .sort((a, b) => a.localeCompare(b))
  const actualFileCounts = new Map<string, number>()
  let actualFileCount = 0
  let truncatedCount = false
  let countReadFailed = false
  for (const dir of actualDirs) {
    const counted = countFilesRecursive(deps.fs, join(modulesRoot, dir))
    actualFileCounts.set(dir, counted.files)
    actualFileCount += counted.files
    if (counted.truncated) truncatedCount = true
    if (!counted.ok) countReadFailed = true
  }
  if (truncatedCount) warnings.push('modules_file_scan_truncated')
  if (countReadFailed) warnings.push('modules_dir_read_failed')

  const manifestPath = join(runtimeRoot, 'manifest.json')
  let manifestRaw: string | null = null
  let manifestMissing = false
  try {
    if (deps.fs.exists(manifestPath)) manifestRaw = deps.fs.readFile(manifestPath)
    else manifestMissing = true
  } catch {
    manifestRaw = null
  }
  let manifestReadable = false
  let manifestReason: string | null = null
  let manifestSchemaVersion: string | null = null
  let manifestModules: ManifestModuleEntry[] = []
  if (manifestMissing) {
    manifestReason = 'manifest_absent'
  } else if (manifestRaw === null) {
    manifestReason = 'manifest_read_failed'
  } else {
    try {
      const parsed: unknown = JSON.parse(manifestRaw)
      const extracted = extractManifestModules(parsed)
      if (extracted.ok) {
        manifestReadable = true
        manifestModules = extracted.modules
        manifestSchemaVersion = extracted.schemaVersion
      } else {
        manifestReason = extracted.reason
      }
    } catch {
      manifestReason = 'manifest_json_unparsable'
    }
  }
  if (!manifestReadable) {
    warnings.push(`manifest_unreadable:${manifestReason ?? 'unknown'}`)
    if (!modulesDirExists) warnings.push('modules_dir_missing')
    return {
      absent: false,
      runtimeRootTail: pathTail(runtimeRoot),
      runtimeRootSource: trimmedOrNull(deps.env.EUREKA_RUNTIME_ROOT) ? 'env' : 'resolved',
      modulesDirTail: pathTail(modulesRoot),
      modulesDirExists,
      manifestReadable: false,
      manifestReason,
      manifestModules: null,
      actualModuleDirs: actualDirs.length,
      missingModules: [],
      extraDirs: [],
      manifestFileCount: null,
      manifestFileCountComplete: false,
      actualFileCount,
      fileCountDiff: null,
      fileCountsMatch: false,
      countsMatch: false,
      fileCountDrift: []
    }
  }

  const manifestNames = new Set(manifestModules.map((m) => m.name))
  const actualSet = new Set(actualDirs)
  const missingModules = manifestModules
    .map((m) => m.name)
    .filter((name) => !actualSet.has(name))
    .sort((a, b) => a.localeCompare(b))
  const extraDirs = actualDirs.filter((name) => !manifestNames.has(name))
  for (const name of missingModules) warnings.push(`module_missing:${name}`)
  for (const name of extraDirs) warnings.push(`module_extra:${name}`)
  if (!modulesDirExists) warnings.push('modules_dir_missing')

  const manifestFileCountComplete = manifestModules.every((m) => m.files !== null)
  const anyFileCount = manifestModules.some((m) => m.files !== null)
  const manifestFileCount = anyFileCount ? manifestModules.reduce((sum, m) => sum + (m.files ?? 0), 0) : null
  const fileCountDiff =
    manifestFileCountComplete && manifestFileCount !== null ? actualFileCount - manifestFileCount : null
  const fileCountsMatch = fileCountDiff === 0 && manifestFileCountComplete && manifestFileCount !== null
  const countsMatch = fileCountsMatch && missingModules.length === 0 && extraDirs.length === 0
  const fileCountDrift: ManifestModuleDrift[] = []
  for (const m of manifestModules) {
    if (m.files === null || !actualSet.has(m.name)) continue
    const actual = actualFileCounts.get(m.name) ?? 0
    if (actual !== m.files) {
      fileCountDrift.push({ name: m.name, manifestFiles: m.files, actualFiles: actual, diff: actual - m.files })
      warnings.push(`module_file_count_drift:${m.name}:${m.files}->${actual}`)
    }
  }
  fileCountDrift.sort((a, b) => a.name.localeCompare(b.name))

  return {
    absent: false,
    runtimeRootTail: pathTail(runtimeRoot),
    runtimeRootSource: trimmedOrNull(deps.env.EUREKA_RUNTIME_ROOT) ? 'env' : 'resolved',
    modulesDirTail: pathTail(modulesRoot),
    modulesDirExists,
    manifestReadable: true,
    manifestReason: null,
    manifestSchemaVersion,
    manifestModules: manifestModules.length,
    actualModuleDirs: actualDirs.length,
    missingModules,
    extraDirs,
    manifestFileCount,
    manifestFileCountComplete,
    actualFileCount,
    fileCountDiff,
    fileCountsMatch,
    countsMatch,
    fileCountDrift
  }
}

function buildCuiSection(fs: DiagnosticsFs, userDataDir: string | null, warnings: string[]): CuiDiagnostics {
  if (userDataDir === null) return { absent: true, reason: 'user_data_dir_unavailable' }
  const dir = join(userDataDir, 'eureka', 'cui')
  const dirInfo = inspectDataDir(fs, dir)
  const candidates = ['f1_status.json', 'cui_producer_report.json']
  let existingName: string | null = null
  let raw: string | null = null
  for (const name of candidates) {
    const p = join(dir, name)
    let exists = false
    try {
      exists = fs.exists(p)
    } catch {
      exists = false
    }
    if (!exists) continue
    existingName = name
    try {
      raw = fs.readFile(p)
    } catch {
      raw = null
    }
    break
  }
  if (existingName === null) {
    warnings.push('cui_report_absent')
    return {
      dir: { exists: dirInfo.exists, fileCount: dirInfo.fileCount, nonEmpty: dirInfo.nonEmpty },
      report: { exists: false, fileName: null, readable: false, reason: 'report_absent' }
    }
  }
  const reportPath = join(dir, existingName)
  const mtimeMs = fs.stat(reportPath)?.mtimeMs ?? null
  if (raw === null) {
    warnings.push('cui_report_read_failed')
    return {
      dir: { exists: dirInfo.exists, fileCount: dirInfo.fileCount, nonEmpty: dirInfo.nonEmpty },
      report: { exists: true, fileName: existingName, readable: false, reason: 'report_read_failed', mtimeMs }
    }
  }
  try {
    const parsed: unknown = JSON.parse(raw)
    const obj = asRecord(parsed)
    if (obj === null) {
      warnings.push('cui_report_json_not_object')
      return {
        dir: { exists: dirInfo.exists, fileCount: dirInfo.fileCount, nonEmpty: dirInfo.nonEmpty },
        report: { exists: true, fileName: existingName, readable: false, reason: 'report_json_not_object', mtimeMs }
      }
    }
    const status =
      typeof obj.status === 'string' ? obj.status : typeof obj.state === 'string' ? obj.state : null
    const updatedRaw = obj.updatedAt ?? obj.updated_at ?? obj.timestamp ?? obj.asOf ?? null
    const updatedAt =
      typeof updatedRaw === 'string' || (typeof updatedRaw === 'number' && Number.isFinite(updatedRaw))
        ? updatedRaw
        : null
    return {
      dir: { exists: dirInfo.exists, fileCount: dirInfo.fileCount, nonEmpty: dirInfo.nonEmpty },
      report: { exists: true, fileName: existingName, readable: true, status, updatedAt, mtimeMs }
    }
  } catch {
    warnings.push('cui_report_json_unparsable')
    return {
      dir: { exists: dirInfo.exists, fileCount: dirInfo.fileCount, nonEmpty: dirInfo.nonEmpty },
      report: { exists: true, fileName: existingName, readable: false, reason: 'report_json_unparsable', mtimeMs }
    }
  }
}

export async function buildTargetDiagnostics(deps: TargetDiagnosticsDeps): Promise<TargetDiagnosticsReport> {
  const capturedAtMs = deps.now()
  const warnings: string[] = []
  let app: TargetDiagnosticsApp
  let modules: TargetDiagnosticsModules
  let services: TargetDiagnosticsServices
  let dataDirs: TargetDiagnosticsDataDirs
  let ports: TargetDiagnosticsPorts
  try {
    app = buildAppSection(deps)
  } catch {
    app = {
      version: null,
      isPackaged: null,
      platform: null,
      arch: null,
      instanceTag: null,
      mode: null,
      spectrumOffset: null,
      instanceSource: 'absent'
    }
    warnings.push('app_info_failed')
  }
  try {
    modules = buildModulesSection(deps, warnings)
  } catch {
    warnings.push('modules_section_failed')
    modules = {
      absent: true,
      reason: 'modules_section_failed',
      manifestReadable: false,
      manifestReason: 'modules_section_failed',
      manifestModules: null,
      actualModuleDirs: null,
      missingModules: [],
      extraDirs: [],
      manifestFileCount: null,
      actualFileCount: null,
      fileCountDiff: null,
      fileCountsMatch: false,
      countsMatch: false,
      fileCountDrift: []
    }
  }
  try {
    services = { cui: buildCuiSection(deps.fs, trimmedOrNull(deps.userDataDir), warnings) }
  } catch {
    warnings.push('cui_section_failed')
    services = { cui: { absent: true, reason: 'cui_section_failed' } }
  }
  try {
    const userDataDir = trimmedOrNull(deps.userDataDir)
    if (userDataDir === null) {
      dataDirs = { absent: true, reason: 'user_data_dir_unavailable' }
    } else {
      const root = join(userDataDir, 'eureka')
      dataDirs = {
        absent: false,
        rootLabel: 'eureka',
        hsg: inspectDataDir(deps.fs, join(root, 'hsg')),
        cui: inspectDataDir(deps.fs, join(root, 'cui')),
        aux: inspectDataDir(deps.fs, join(root, 'aux')),
        auxiliary: inspectDataDir(deps.fs, join(root, 'auxiliary')),
        bridge: inspectDataDir(deps.fs, join(root, 'bridge')),
        kernel: inspectDataDir(deps.fs, join(root, 'kernel'))
      }
      if (dataDirs.aux?.exists) warnings.push('legacy_aux_dir_present')
      if (!dataDirs.auxiliary?.exists) warnings.push('auxiliary_dir_absent')
    }
  } catch {
    warnings.push('data_dirs_section_failed')
    dataDirs = { absent: true, reason: 'data_dirs_section_failed' }
  }

  try {
    const env = deps.env
    const runtimePortMap = (() => {
      const rp = asRecord(deps.runtimePorts)
      return rp !== null ? asRecord(rp.ports) : null
    })()
    const sidecar = asRecord(deps.bridgeSidecar)
    const apiExpected = positiveInt(env.EUREKA_API_PORT)
    const kernelExpectedEnv = positiveInt(env.EUREKA_KERNEL_PORT)
    const kernelExpectedUrl = parseUrlPort(env.EUREKA_KERNEL_BASE_URL)
    const bridgeExpectedEnv = positiveInt(env.EUREKA_BRIDGE_PORT)
    const bridgeExpectedUrl = parseUrlPort(env.EUREKA_BRIDGE_BASE_URL)
    const apiActual = positiveInt(runtimePortMap?.api)
    const kernelActual = positiveInt(runtimePortMap?.kernel)
    const bridgeActualSidecar = sidecar !== null ? positiveInt(sidecar.bridgePort) : null
    const bridgeActualRuntime = positiveInt(runtimePortMap?.bridge)
    const bridgeActual = bridgeActualSidecar ?? bridgeActualRuntime

    const hsgResolved =
      positiveInt(deps.hsgPort) !== null
        ? { port: positiveInt(deps.hsgPort)!, source: 'injected' }
        : resolveHsgPortFromEnv(env)

    const makePort = (
      expected: number | null,
      expectedSource: string | null,
      actual: number | null,
      actualSource: string | null
    ): PortDiagnostics => ({
      expected,
      expectedSource,
      actual,
      actualSource,
      port: actual ?? expected,
      listening: null,
      probeMethod: null,
      reason: null
    })
    const api = makePort(apiExpected, apiExpected !== null ? 'env' : null, apiActual, apiActual !== null ? 'runtime_ports' : null)
    const kernel = makePort(
      kernelExpectedEnv ?? kernelExpectedUrl,
      kernelExpectedEnv !== null ? 'env' : kernelExpectedUrl !== null ? 'env_base_url' : null,
      kernelActual,
      kernelActual !== null ? 'runtime_ports' : null
    )
    const bridge = makePort(
      bridgeExpectedEnv ?? bridgeExpectedUrl,
      bridgeExpectedEnv !== null ? 'env' : bridgeExpectedUrl !== null ? 'env_base_url' : null,
      bridgeActual,
      bridgeActualSidecar !== null ? 'sidecar' : bridgeActualRuntime !== null ? 'runtime_ports' : null
    )
    const [hsgProbe, apiProbe, kernelProbe, bridgeProbe] = await Promise.all([
      probePortSafe(deps.probePort, hsgResolved.port),
      probePortSafe(deps.probePort, api.port),
      probePortSafe(deps.probePort, kernel.port),
      probePortSafe(deps.probePort, bridge.port)
    ])
    const fill = (p: PortDiagnostics, probe: { listening: boolean | null; method: string | null; reason: string | null }): void => {
      p.listening = probe.listening
      p.probeMethod = probe.method
      p.reason = probe.reason
    }
    fill(api, apiProbe)
    fill(kernel, kernelProbe)
    fill(bridge, bridgeProbe)
    services.hsg = {
      port: hsgResolved.port,
      portSource: hsgResolved.source,
      listening: hsgProbe.listening,
      probeMethod: hsgProbe.method,
      reason: hsgProbe.reason
    }
    ports = {
      api,
      kernel,
      bridge,
      runtimePortsReadable: deps.runtimePorts !== null && deps.runtimePorts !== undefined,
      runtimePortsReason: deps.runtimePortsReason ?? (deps.runtimePorts === null || deps.runtimePorts === undefined ? 'runtime_ports_absent' : null),
      bridgeSidecarPresent: sidecar !== null
    }
    for (const [name, p] of Object.entries({ hsg: services.hsg, api, kernel, bridge })) {
      const listening = 'listening' in p ? p.listening : null
      if (listening !== true) warnings.push(`${name}_not_listening`)
    }
  } catch {
    warnings.push('ports_section_failed')
    ports = {}
  }

  const uniqueWarnings = [...new Set(warnings)]
  return {
    schemaVersion: TARGET_DIAGNOSTICS_SCHEMA_VERSION,
    capturedAtMs,
    absent: false,
    app,
    modules,
    services,
    dataDirs,
    ports,
    overall: { status: uniqueWarnings.length > 0 ? 'degraded' : 'ok', warningCount: uniqueWarnings.length },
    warnings: uniqueWarnings
  }
}

// ---------------------------------------------------------------------------
// app-error-digest 采集
// ---------------------------------------------------------------------------

const ERROR_LEVELS = new Set(['error', 'fatal', 'critical'])
const ERROR_LINE_RE =
  /(\[error\]|"level"\s*:\s*"(?:error|fatal|critical)"|\bERROR\b|\bENOENT\b|\bUncaught\b|\bUnhandled\b|failed to spawn|spawn[^\n]{0,120}(?:ENOENT|failed|error))/i

function isNoiseLogLine(line: string): boolean {
  if (!line.startsWith('{') || !line.endsWith('}')) return false
  try {
    const obj = JSON.parse(line) as { level?: unknown; message?: unknown }
    return obj.level === 'debug' && obj.message === 'isRunning check'
  } catch {
    return false
  }
}

export function classifyErrorCategory(text: string): AppErrorCategory {
  if (/\bENOENT\b/i.test(text) || /no such file or directory/i.test(text)) return 'ENOENT'
  if (/\bspawn\b/i.test(text) && /(fail|error|ENOENT)/i.test(text)) return 'spawn'
  if (/Missing key:|i18n|locales?|translation/i.test(text)) return 'i18n'
  if (/\bkernel\b|opencode|session\.status/i.test(text)) return 'kernel'
  if (/\bbridge\b|8770|u0_http_bridge|bridge_guardian/i.test(text)) return 'bridge'
  return 'other'
}

export function normalizeErrorFingerprint(source: string): string {
  let s = sanitizeSummary(source)
  s = s.replace(/\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?/g, '<ts>')
  s = s.replace(/\b\d{2}:\d{2}:\d{2}(?:\.\d+)?\b/g, '<ts>')
  s = s.replace(/\bses_[A-Za-z0-9_]+\b/g, 'ses_<id>')
  s = s.replace(/\bsession_\d+_[A-Za-z0-9_]+\b/g, 'session_<id>')
  s = s.replace(/\s+/g, ' ').trim()
  return s.slice(0, MAX_FINGERPRINT_CHARS)
}

function parseTimestampString(value: string): number | null {
  const t = value.trim()
  if (t === '') return null
  const direct = Date.parse(t)
  if (Number.isFinite(direct)) return direct
  if (t.includes(' ')) {
    const iso = Date.parse(t.replace(' ', 'T'))
    if (Number.isFinite(iso)) return iso
  }
  return null
}

function extractJsonTimestamp(obj: Record<string, unknown>): number | null {
  for (const key of ['timestamp', 'time', 'ts', 'at', 'updatedAt', 'updated_at']) {
    const raw = obj[key]
    if (typeof raw === 'number' && Number.isFinite(raw) && raw > 0) {
      return raw > 1e11 ? Math.trunc(raw) : Math.trunc(raw * 1000)
    }
    if (typeof raw === 'string') {
      const parsed = parseTimestampString(raw)
      if (parsed !== null) return parsed
    }
  }
  return null
}

function extractPrefixTimestamp(line: string): number | null {
  const m = /^\s*\[?(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\]?/.exec(line)
  if (m === null) return null
  return parseTimestampString(m[1])
}

interface ParsedErrorLine {
  fingerprint: string
  category: AppErrorCategory
  level: string | null
  sample: string
  tsMs: number | null
}

function parseErrorLine(line: string): ParsedErrorLine | null {
  const trimmed = line.trim()
  if (trimmed === '') return null
  let level: string | null = null
  let keyText = trimmed
  let textForMatch = trimmed
  let tsMs: number | null = null

  if (trimmed.startsWith('{') && trimmed.endsWith('}')) {
    try {
      const obj = JSON.parse(trimmed) as Record<string, unknown>
      const msg = typeof obj.message === 'string' ? obj.message : ''
      level = typeof obj.level === 'string' ? obj.level.toLowerCase() : null
      tsMs = extractJsonTimestamp(obj)
      const stack = typeof obj.stack === 'string' ? obj.stack : ''
      textForMatch = `${msg} ${stack} ${trimmed}`
      if (msg !== '') {
        const parts = [msg]
        const code = obj.code ?? obj.errno ?? obj.name
        if (code !== undefined && code !== null && String(code).trim() !== '') parts.push(`code=${String(code)}`)
        keyText = parts.join(' ')
      }
    } catch {
      // 非 JSON 形态走下方通用分支
    }
  }

  const isErrorLevel = level !== null && ERROR_LEVELS.has(level)
  if (!isErrorLevel && !ERROR_LINE_RE.test(textForMatch)) return null
  if (level === null) {
    const m = /\[\s*(error|warn|warning|fatal|info|debug)\s*\]/i.exec(trimmed)
    if (m !== null) level = m[1].toLowerCase()
  }
  if (tsMs === null) tsMs = extractPrefixTimestamp(trimmed)
  const sample = sanitizeDiagnosticText(trimmed).slice(0, MAX_SAMPLE_CHARS)
  const category = classifyErrorCategory(textForMatch)
  const normalized = normalizeErrorFingerprint(keyText)
  const fingerprint = normalized !== '' ? normalized : sanitizeDiagnosticText(keyText).slice(0, MAX_FINGERPRINT_CHARS)
  return { fingerprint, category, level, sample, tsMs }
}

function toIso(ms: number | null): string | null {
  if (ms === null || !Number.isFinite(ms)) return null
  try {
    return new Date(ms).toISOString()
  } catch {
    return null
  }
}

function readFallbackTail(fs: DiagnosticsFs, path: string, maxTailBytes: number): DiagnosticsFileTail | null {
  let raw: string | null
  try {
    raw = fs.readFile(path)
  } catch {
    raw = null
  }
  if (raw === null) return null
  const buf = Buffer.from(raw, 'utf8')
  if (buf.length <= maxTailBytes) {
    return { text: raw, bytesRead: buf.length, truncated: false, size: buf.length }
  }
  const tail = buf.subarray(buf.length - maxTailBytes)
  return { text: tail.toString('utf8'), bytesRead: tail.length, truncated: true, size: buf.length }
}

interface ErrorGroup {
  fingerprint: string
  count: number
  firstSeenMs: number | null
  lastSeenMs: number | null
  level: string | null
  category: AppErrorCategory
  sample: string
}

export async function buildAppErrorDigest(deps: AppErrorDigestDeps): Promise<AppErrorDigestReport> {
  const capturedAtMs = deps.now()
  const logsDir = trimmedOrNull(deps.logsDir)
  if (logsDir === null) return makeAbsentAppErrorDigest('logs_dir_unavailable', capturedAtMs)
  let dirStat: DiagnosticsFsStat | null = null
  try {
    dirStat = deps.fs.stat(logsDir)
  } catch {
    dirStat = null
  }
  if (dirStat === null) return makeAbsentAppErrorDigest('logs_dir_absent', capturedAtMs)
  if (!dirStat.isDirectory) return makeAbsentAppErrorDigest('logs_dir_not_directory', capturedAtMs)
  let entries: DiagnosticsFsEntry[] | null = null
  try {
    entries = deps.fs.readDir(logsDir)
  } catch {
    entries = null
  }
  if (entries === null) return makeAbsentAppErrorDigest('logs_dir_unreadable', capturedAtMs)
  const candidates = entries
    .filter((e) => (e.isFile || !e.isDirectory) && e.name.startsWith('app.') && e.name.endsWith('.log'))
    .map((e) => {
      const full = join(logsDir, e.name)
      const stat = (() => {
        try {
          return deps.fs.stat(full)
        } catch {
          return null
        }
      })()
      return { name: basename(e.name), full, mtimeMs: stat?.mtimeMs ?? null, size: stat?.size ?? null }
    })
  if (candidates.length === 0) return makeAbsentAppErrorDigest('no_app_log_files', capturedAtMs)
  candidates.sort((a, b) => (b.mtimeMs ?? 0) - (a.mtimeMs ?? 0) || b.name.localeCompare(a.name))

  const maxFiles = Math.max(1, Math.min(10, Math.floor(deps.maxFiles ?? 3)))
  const maxTailBytes = Math.max(1024, Math.floor(deps.maxTailBytes ?? 4 * 1024 * 1024))
  const topN = Math.max(1, Math.min(30, Math.floor(deps.topN ?? 30)))

  const scannedFiles: AppErrorDigestFile[] = []
  const groups = new Map<string, ErrorGroup>()
  const warnings: string[] = []
  let readBytes = 0
  let totalErrorLines = 0
  let noiseFiltered = 0

  for (const file of candidates.slice(0, maxFiles)) {
    let tail: DiagnosticsFileTail | null = null
    try {
      tail =
        typeof deps.fs.readFileTail === 'function'
          ? deps.fs.readFileTail(file.full, maxTailBytes)
          : readFallbackTail(deps.fs, file.full, maxTailBytes)
    } catch {
      tail = null
    }
    if (tail === null) {
      scannedFiles.push({
        name: file.name,
        bytes: file.size,
        readBytes: 0,
        truncated: false,
        errorLines: 0,
        error: 'read_failed'
      })
      warnings.push(`log_read_failed:${file.name}`)
      continue
    }
    const bytesRead = Number.isFinite(tail.bytesRead) ? Math.max(0, Math.trunc(tail.bytesRead)) : 0
    readBytes += bytesRead
    let lines = tail.text.split(/\r?\n/)
    if (tail.truncated && lines.length > 1) lines = lines.slice(1) // 截断首行可能半行，丢弃避免伪错误
    let fileErrorLines = 0
    for (const line of lines) {
      if (line === '') continue
      if (isNoiseLogLine(line)) {
        noiseFiltered += 1
        continue
      }
      const parsed = parseErrorLine(line)
      if (parsed === null) continue
      totalErrorLines += 1
      fileErrorLines += 1
      const existing = groups.get(parsed.fingerprint)
      if (existing !== undefined) {
        existing.count += 1
        if (parsed.tsMs !== null) {
          if (existing.firstSeenMs === null || parsed.tsMs < existing.firstSeenMs) existing.firstSeenMs = parsed.tsMs
          if (existing.lastSeenMs === null || parsed.tsMs > existing.lastSeenMs) existing.lastSeenMs = parsed.tsMs
        }
        if (existing.level === null && parsed.level !== null) existing.level = parsed.level
      } else {
        groups.set(parsed.fingerprint, {
          fingerprint: parsed.fingerprint,
          count: 1,
          firstSeenMs: parsed.tsMs,
          lastSeenMs: parsed.tsMs,
          level: parsed.level,
          category: parsed.category,
          sample: parsed.sample
        })
      }
    }
    scannedFiles.push({
      name: file.name,
      bytes: file.size ?? tail.size ?? null,
      readBytes: bytesRead,
      truncated: Boolean(tail.truncated),
      errorLines: fileErrorLines
    })
    if (tail.truncated) warnings.push(`log_tail_truncated:${file.name}`)
  }

  const sortedGroups = [...groups.values()].sort((a, b) => {
    if (b.count !== a.count) return b.count - a.count
    const bLast = b.lastSeenMs ?? -Infinity
    const aLast = a.lastSeenMs ?? -Infinity
    if (bLast !== aLast) return bLast - aLast
    return a.fingerprint.localeCompare(b.fingerprint)
  })
  const items: AppErrorDigestItem[] = sortedGroups.slice(0, topN).map((g) => ({
    fingerprint: g.fingerprint,
    count: g.count,
    firstSeen: toIso(g.firstSeenMs),
    lastSeen: toIso(g.lastSeenMs),
    firstSeenMs: g.firstSeenMs,
    lastSeenMs: g.lastSeenMs,
    level: g.level,
    category: g.category,
    sample: g.sample
  }))

  return {
    schemaVersion: APP_ERROR_DIGEST_SCHEMA_VERSION,
    capturedAtMs,
    absent: false,
    scannedFiles,
    readBytes,
    totalErrorLines,
    noiseFiltered,
    items,
    truncatedGroups: Math.max(0, sortedGroups.length - items.length),
    warnings: [...new Set(warnings)]
  }
}
