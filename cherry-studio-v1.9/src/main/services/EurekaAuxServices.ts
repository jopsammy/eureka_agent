/**
 * madoka aux 启动器 —— HSG（模块13）与崔判官 CUI（模块14）的**唯一启动方 = 共享守护**。
 *
 * 设计定位：
 * - 这是 madoka/eureka 的**子部分**（见 AGENTS §5.4），不是 EurekaRuntimeManager 的 step；
 *   不改 f43 冻结的 StepName / 状态机，aux 失败**绝不阻断** eureka ready（只 WARN）。
 * - **2026-12-04 人类授权**：本服务不再直接 spawn ward（`ui/serve.py` / `u0_cui_producer`），
 *   改为 spawn **守护 launcher**（`u0_hsg_standalone` / `u0_cui_standalone`）——launcher 幂等
 *   （已运行 ⇒ `already_running` 秒退），ward 生命周期与核跟随由守护负责。避免
 *   「守护的共享 CUI + Cherry 的每实例 CUI」双启动。
 * - dev 与 packaged 都覆盖：桥就绪后由 index.ts 触发；packaged 缺运行时 → WARN 跳过（不假绿）。
 * - 依赖全部注入（不直连 Electron）：便于通道 A 单测，不启动真实进程/网络。
 *
 * 语义：
 * - `ensure({bridgeBaseUrl,trigger})`：**liveness-gated 幂等重 ensure（2026-12-08 人类授权）**；
 *   仅 madoka enabled 时启动 aux launcher。每次 ensure 都做存活门控，而非一次性 latch：
 *   HSG 先探活（`GET /api/summary` 200 → attach 不 spawn），否则 spawn **守护 launcher**；
 *   CUI 每次 spawn **守护 launcher**（不等待其常驻、不等 SSE）。
 *   重复 spawn 由守护侧跨进程锁 + guard record 判 `already_running` 秒退，**不双启**；
 *   故守护/latch 失效后（如 kernel 重启守护自退、exhausted）后续 engage 可重试拉起。
 * - `dispose()`：**不再杀守护/ward**（它们随核退出；will-quit 可能是单实例，杀共享面会
 *   伤害其他实例）。只清本地状态句柄（no-kill）；显式停止只允许走守护 `--stop`（本任务不实现
 *   实例计数，默认不杀）。
 *
 * 变更档：.trae/documents/20261204_模块0_madoka子部分HSG与崔判官启动.md
 */
import { spawn as nodeSpawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'

import { eurekaLocalFetch } from './eurekaLocalFetch'
import {
  buildSubprocessRuntimeEnv,
  resolveEffectiveRuntimeMode,
  resolveToolPaths,
  type ToolSource
} from './runtime/runtimePaths'
import { ensureWritableDir, resolveEurekaDataSubdir } from './runtime/packagedDataDirs'

const logger = loggerService.withContext('EurekaAuxServices')

// ---------------------------------------------------------------------------
// 契约常量（与 start_dev.py 同源；HSG 端口 env 优先，其次 8779 + spectrum offset）
// ---------------------------------------------------------------------------

export const HSG_DEFAULT_PORT = 8779
export const HSG_PORT_ENV = 'EUREKA_HSG_PORT'
export const SPECTRUM_OFFSET_ENV = 'EUREKA_SPECTRUM_OFFSET'
export const EUREKA_HSG_INFO_CHANNEL = 'eureka-hsg:info'

export interface HsgInfo {
  baseUrl: string
  port: number
}

export function resolveHsgPort(env: Record<string, string | undefined> = process.env): number {
  const explicit = Number(trim(env[HSG_PORT_ENV]))
  if (Number.isInteger(explicit) && explicit > 0) return explicit
  const offsetRaw = Number(trim(env[SPECTRUM_OFFSET_ENV]))
  const offset = Number.isInteger(offsetRaw) ? offsetRaw : 0
  const candidate = HSG_DEFAULT_PORT + offset
  return candidate > 0 ? candidate : HSG_DEFAULT_PORT
}

export function resolveHsgInfo(env: Record<string, string | undefined> = process.env): HsgInfo {
  const port = resolveHsgPort(env)
  return { baseUrl: `http://127.0.0.1:${port}`, port }
}
export const HSG_HEALTH_PATH = '/api/summary'
export const HSG_MODULE_DIR = '模块13_Homura-s-gun锚点契约'
export const HSG_SERVE_RELATIVE = path.join(HSG_MODULE_DIR, 'ui', 'serve.py')
export const CUI_MODULE = '模块0_核适配层.u0_cui_producer'
/** 2026-12-04：唯一启动方 = 共享守护 launcher（幂等，秒退）。 */
export const HSG_GUARD_MODULE = '模块0_核适配层.u0_hsg_standalone'
export const CUI_GUARD_MODULE = '模块0_核适配层.u0_cui_standalone'
export const CUI_MODULE_DIR = '模块0_核适配层'
export const CUI_SHARED_DATA_RELATIVE = path.join(CUI_MODULE_DIR, 'data', 'cui')
export const CUI_ARM = 'F1-v2'
export const CUI_F1_ARCH = 'b4'
export const CUI_TIMEOUT = '86400'
export const AUX_HEALTH_TIMEOUT_MS = 15_000
export const AUX_HEALTH_POLL_MS = 250
/** Windows 保留设备名 `aux` 不能作为 cwd；打包态共享 cwd 改用安全子目录。 */
export const PACKAGED_AUX_CWD_SUBDIR = 'auxiliary'

export interface AuxLogger {
  info: (message: string, meta?: Record<string, unknown>) => void
  warn: (message: string, meta?: Record<string, unknown>) => void
  error: (message: string, meta?: Record<string, unknown>) => void
}

export interface AuxSpawnResult {
  pid?: number
  exitCode?: number | null
  kill?: () => void
}

export interface AuxSpawnOptions {
  cwd: string
  env: Record<string, string | undefined>
  windowsHide: boolean
  stdio: 'ignore'
}

export type AuxSpawn = (command: string, args: string[], options: AuxSpawnOptions) => AuxSpawnResult

export interface EurekaAuxServiceDeps {
  env?: () => Record<string, string | undefined>
  isPackaged?: () => boolean
  getProjectRoot?: () => string
  getUserDataDir?: () => string
  exists?: (filePath: string) => boolean
  mkdirSync?: (dir: string, options?: { recursive?: boolean }) => void
  spawn?: AuxSpawn
  fetch?: (url: string, init?: { signal?: AbortSignal }) => Promise<{ status: number; json?: () => Promise<unknown> }>
  sleep?: (ms: number) => Promise<void>
  healthTimeoutMs?: number
  pollMs?: number
  logger?: AuxLogger
}

export interface EurekaAuxEnsureOptions {
  bridgeBaseUrl: string
  trigger?: string
}

export interface EurekaAuxService {
  ensure: (options: EurekaAuxEnsureOptions) => Promise<void>
  dispose: () => void
}

interface AuxRuntimeSpec {
  packaged: boolean
  projectRoot: string
  modulesRoot: string
  runtimeRoot: string
  python: string
  cwd: string
  workspace: string
}

interface OwnedState {
  proc: AuxSpawnResult | null
  owned: boolean
}

function trim(value: string | undefined): string {
  return (value ?? '').trim()
}

function errMsg(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function normalizeBase(url: string | undefined): string {
  return trim(url).replace(/\/+$/, '')
}

function defaultIsPackaged(env: () => Record<string, string | undefined>): boolean {
  const e = env()
  return trim(e.EUREKA_IS_PACKAGED) === '1' || trim(e.EUREKA_PACKAGED) === '1'
}

/**
 * 工厂：全部依赖注入（单测友好）。生产由 index.ts 以 `app.isPackaged` / `app.getPath('userData')`
 * / `getProjectRoot` 注入；不在此文件直连 Electron。
 */
export function createEurekaAuxServices(deps: EurekaAuxServiceDeps = {}): EurekaAuxService {
  const envFn = deps.env ?? (() => process.env)
  const isPackaged = deps.isPackaged ?? (() => defaultIsPackaged(envFn))
  const getProjectRoot =
    deps.getProjectRoot ?? (() => trim(envFn().EUREKA_PROJECT_ROOT) || process.cwd())
  const getUserDataDir =
    deps.getUserDataDir ?? (() => trim(envFn().EUREKA_USER_DATA_DIR) || path.join(os.homedir(), '.eureka-cherry'))
  const exists = deps.exists ?? ((filePath: string) => fs.existsSync(filePath))
  const mkdirSyncFn =
    deps.mkdirSync ?? ((dir: string, options?: { recursive?: boolean }) => fs.mkdirSync(dir, options))
  const spawnFn: AuxSpawn =
    deps.spawn ??
    ((command, args, options) => nodeSpawn(command, args, options) as unknown as AuxSpawnResult)
  const fetchFn: NonNullable<EurekaAuxServiceDeps['fetch']> =
    deps.fetch ?? ((url, init) => eurekaLocalFetch(url, init) as unknown as Promise<{ status: number; json: () => Promise<unknown> }>)
  const log = deps.logger ?? logger

  let hsg: OwnedState | null = null
  let cui: OwnedState | null = null
  let inFlight: Promise<void> | null = null

  function hsgPort(): number {
    return resolveHsgPort(envFn())
  }

  function resolveSpec(): { spec?: AuxRuntimeSpec; reason?: string } {
    const e = envFn()
    const packaged = isPackaged()
    const projectRoot = getProjectRoot()
    const envRuntimeRoot = trim(e.EUREKA_RUNTIME_ROOT)
    const runtimeRoot = envRuntimeRoot || (packaged ? '' : path.join(projectRoot, 'resources', 'runtime'))
    const modulesRoot =
      trim(e.EUREKA_MODULES_DIR) ||
      (packaged && envRuntimeRoot ? path.join(envRuntimeRoot, 'modules') : path.join(projectRoot, 'modules'))
    const explicitPython = trim(e.EUREKA_AUX_PYTHON) || trim(e.EUREKA_PYTHON) || trim(e.PYTHON)
    let python = 'python'
    let pythonSource: ToolSource = 'system'
    if (explicitPython) {
      python = explicitPython
      pythonSource = 'env'
    } else if (runtimeRoot) {
      const mode = resolveEffectiveRuntimeMode({
        env: e,
        isPackaged: packaged,
        runtimeRoot,
        platform: process.platform,
        isAvailable: exists
      })
      const toolPaths = resolveToolPaths({
        runtimeRoot,
        mode,
        env: e,
        platform: process.platform,
        isAvailable: exists
      })
      python = toolPaths.python.path
      pythonSource = toolPaths.python.source
    }
    // H5：打包态可写 cwd 落 <EUREKA_USER_DATA_DIR>/eureka/auxiliary（不写安装目录/runtime；
    // 不用 Windows 保留设备名 `aux`，避免 spawn cwd 失败/ENOENT）。HSG 与 CUI 共用。
    const cwd = packaged
      ? resolveEurekaDataSubdir(e, [PACKAGED_AUX_CWD_SUBDIR], getUserDataDir())
      : projectRoot
    // CUI `--workspace` = 用户工程仓（checkpoint / MD5 基线），packaged 下也必须是 projectRoot；
    // 只有 cwd 才是 bundled runtimeRoot。
    const workspace = projectRoot

    if (packaged) {
      if (!envRuntimeRoot && !trim(e.EUREKA_MODULES_DIR)) {
        return { reason: 'EUREKA_RUNTIME_ROOT missing in packaged mode' }
      }
      if (pythonSource !== 'system' && path.isAbsolute(python) && !exists(python)) {
        return { reason: `bundled python missing: ${python}` }
      }
      if (!exists(modulesRoot)) return { reason: `bundled modules missing: ${modulesRoot}` }
    } else if (!exists(modulesRoot)) {
      return { reason: `modules dir missing: ${modulesRoot}` }
    }
    return { spec: { packaged, projectRoot, modulesRoot, runtimeRoot, python, cwd, workspace } }
  }

  function spawnOptions(spec: AuxRuntimeSpec): AuxSpawnOptions {
    const env = buildSubprocessRuntimeEnv({
      env: envFn(),
      isPackaged: spec.packaged,
      runtimeRoot: spec.runtimeRoot,
      modulesDir: spec.modulesRoot,
      platform: process.platform,
      isAvailable: exists
    })
    if (spec.packaged) {
      const ready = ensureWritableDir(spec.cwd, mkdirSyncFn)
      if (!ready) log.warn('aux 可写 cwd 创建失败（继续 spawn，由其显式报错）', { cwd: spec.cwd })
    }
    return {
      cwd: spec.cwd,
      env,
      windowsHide: true,
      stdio: 'ignore'
    }
  }

  /**
   * 共享 CUI 数据目录（唯一启动方 = 守护）：
   * - dev：`<projectRoot>/modules/模块0_核适配层/data/cui`（与 `guardian_config.CUI_SHARED_DATA_DIR` 同源）；
   * - packaged：安装目录可能只读 ⇒ `<userData>/eureka/cui`，并显式 `--data-dir` 传给守护。
   *   桥侧 `EUREKA_CUI_DATA_DIR` 对齐列为 F44-E 残余（不重启共享桥）。
   */
  function resolveCuiDataDir(spec: AuxRuntimeSpec): string {
    const explicit = trim(envFn().EUREKA_CUI_DATA_DIR)
    if (explicit) return path.resolve(explicit)
    if (spec.packaged) return path.join(getUserDataDir(), 'eureka', 'cui')
    return path.join(spec.modulesRoot, CUI_MODULE_DIR, 'data', 'cui')
  }

  function resolveCuiReportPath(spec: AuxRuntimeSpec): string {
    return path.join(resolveCuiDataDir(spec), 'cui_producer_report.json')
  }

  /** 核 base URL（env 显式优先）：`EUREKA_KERNEL_BASE_URL` > `EUREKA_KERNEL_PORT`。 */
  function resolveKernelUrl(): string | undefined {
    const e = envFn()
    const base = trim(e.EUREKA_KERNEL_BASE_URL).replace(/\/+$/, '')
    if (base) return base
    const port = trim(e.EUREKA_KERNEL_PORT)
    if (/^\d+$/.test(port)) return `http://127.0.0.1:${port}`
    return undefined
  }

  /** CUI seed：`EUREKA_CUI_SEED` 合法非负整数；否则 0（guardian 只在真值时转发）。 */
  function resolveCuiSeed(): string {
    const raw = trim(envFn().EUREKA_CUI_SEED)
    return /^\d+$/.test(raw) ? raw : '0'
  }

  /**
   * CUI producer `--baseline-prefix` 列表（与 start_dev `_resolve_cui_baseline_prefixes` 同源）：
   * env `EUREKA_CUI_BASELINE_PREFIXES`（`;`/`,` 分隔，工作区相对路径，反斜杠归一为 `/`，去首尾 `/`）；
   * 未设/空 → 默认 `sandbox`。
   */
  function resolveCuiBaselinePrefixes(): string[] {
    const raw = trim(envFn().EUREKA_CUI_BASELINE_PREFIXES)
    if (raw) {
      const parts: string[] = []
      for (const chunk of raw.replace(/;/g, ',').split(',')) {
        const item = chunk.trim().replace(/\\/g, '/').replace(/^\/+|\/+$/g, '')
        if (item) parts.push(item)
      }
      if (parts.length) return parts
    }
    return ['sandbox']
  }

  async function summaryHealthy(url: string): Promise<boolean> {
    try {
      const res = await fetchFn(url, { signal: AbortSignal.timeout(3000) })
      return res.status === 200
    } catch {
      return false
    }
  }

  async function ensureHsg(spec: AuxRuntimeSpec, bridgeBaseUrl: string): Promise<void> {
    // 2026-12-08：latch → liveness-gated 幂等重 ensure。每次先探活 /api/summary：
    // 健康 → attach 不 spawn；不健康 → spawn 守护 launcher（守护侧 already_running 秒退，防双启）。
    const port = hsgPort()
    const base = `http://127.0.0.1:${port}`
    if (await summaryHealthy(`${base}${HSG_HEALTH_PATH}`)) {
      hsg = { proc: null, owned: false }
      log.info('HSG 已健康 → attach（不 spawn）', { port })
      return
    }

    const moduleDir = path.join(spec.modulesRoot, CUI_MODULE_DIR)
    if (!exists(moduleDir)) {
      log.warn('HSG 守护模块目录缺失 → WARN 跳过（不阻断 eureka）', { moduleDir })
      return
    }
    try {
      const args = [
        '-m',
        HSG_GUARD_MODULE,
        '--port',
        String(port),
        '--bridge-url',
        bridgeBaseUrl
      ]
      const kernelUrl = resolveKernelUrl()
      if (kernelUrl) args.push('--kernel-url', kernelUrl)
      // 2026-12-04：spawn 守护 launcher（幂等，已运行 → already_running 秒退）；不等待其常驻。
      const proc = spawnFn(spec.python, args, spawnOptions(spec))
      hsg = { proc, owned: false }
      log.info('HSG 守护 launcher 已 spawn（liveness-gated 幂等；ward 由守护拥有，不等待常驻）', { pid: proc.pid, port })
    } catch (error) {
      log.warn('HSG 守护 launcher 启动失败（WARN，不阻断 eureka）', { error: errMsg(error) })
    }
  }

  function ensureCui(spec: AuxRuntimeSpec, bridgeBaseUrl: string): void {
    // 2026-12-08：latch → 幂等重 ensure。每次 ensure 都 spawn 守护 launcher；
    // 守护侧跨进程锁 + guard record 判 already_running 秒退（不双启），故可重复、可重试。
    const moduleDir = path.join(spec.modulesRoot, CUI_MODULE_DIR)
    if (!exists(moduleDir)) {
      log.warn('CUI 守护模块目录缺失 → WARN 跳过（不阻断 eureka）', { moduleDir })
      return
    }
    try {
      const dataDir = resolveCuiDataDir(spec)
      const reportPath = resolveCuiReportPath(spec)
      const args = [
        '-m',
        CUI_GUARD_MODULE,
        '--bridge-url',
        bridgeBaseUrl,
        '--data-dir',
        dataDir,
        '--workspace',
        spec.workspace,
        '--arm',
        CUI_ARM,
        '--f1-arch',
        CUI_F1_ARCH,
        '--stop-file',
        path.join(dataDir, 'cui_ward.stop'),
        '--report',
        reportPath,
        '--seed',
        resolveCuiSeed()
      ]
      const kernelUrl = resolveKernelUrl()
      if (kernelUrl) args.push('--kernel-url', kernelUrl)
      for (const prefix of resolveCuiBaselinePrefixes()) args.push('--baseline-prefix', prefix)
      // 2026-12-04：spawn 守护 launcher（唯一启动方）；ward（producer）由守护拥有。
      const proc = spawnFn(spec.python, args, spawnOptions(spec))
      cui = { proc, owned: false }
      log.info('CUI 守护 launcher 已 spawn（ward 由守护拥有；不等 SSE）', { pid: proc.pid, dataDir })
    } catch (error) {
      log.warn('CUI 守护 launcher 启动失败（WARN，不阻断 eureka）', { error: errMsg(error) })
    }
  }

  /** 2026-12-04 回归修复：aux（HSG/CUI）只在 madoka 真正启用时启动；chatbox 目标必须不拉 CUI producer。 */
  async function isMadokaEnabled(base: string): Promise<boolean> {
    if (!base) return false
    try {
      const res = await fetchFn(`${base}/api/madoka/state`, { signal: AbortSignal.timeout(3000) })
      if (res.status !== 200) return false
      const raw = res.json ? await res.json().catch(() => null) : null
      const payload = raw as { data?: { enabled?: unknown } } | null
      return payload?.data?.enabled === true
    } catch {
      return false
    }
  }

  async function doEnsure(options: EurekaAuxEnsureOptions): Promise<void> {
    const bridgeBaseUrl = normalizeBase(options.bridgeBaseUrl) || normalizeBase(envFn().EUREKA_BRIDGE_BASE_URL)
    const { spec, reason } = resolveSpec()
    if (!spec) {
      log.warn('aux 运行时缺失 → WARN 跳过（不假绿）', { reason, trigger: options.trigger })
      return
    }
    if (!(await isMadokaEnabled(bridgeBaseUrl))) {
      log.info('madoka 未启用 → 跳过 aux（HSG/CUI），不阻断', { trigger: options.trigger })
      return
    }
    try {
      await ensureHsg(spec, bridgeBaseUrl)
    } catch (error) {
      log.warn('HSG ensure 异常（WARN，不阻断 eureka）', { error: errMsg(error) })
    }
    try {
      ensureCui(spec, bridgeBaseUrl)
    } catch (error) {
      log.warn('CUI ensure 异常（WARN，不阻断 eureka）', { error: errMsg(error) })
    }
  }

  function ensure(options: EurekaAuxEnsureOptions): Promise<void> {
    if (inFlight) return inFlight
    inFlight = doEnsure(options)
      .catch((error) => log.warn('aux ensure 未捕获异常（WARN，不阻断 eureka）', { error: errMsg(error) }))
      .finally(() => {
        inFlight = null
      })
    return inFlight
  }

  /**
   * 只清本地状态句柄（**no-kill**）：HSG/CUI 是核作用域共享守护的 ward，随核退出由守护负责。
   * will-quit 可能是单实例退出，杀共享面会伤害其他实例。显式停止只允许走守护 `--stop`（精确 PID），
   * 且需实例计数保证唯一实例——本任务不实现实例计数，故默认不杀。
   */
  function dispose(): void {
    const hadHsg = hsg !== null
    const hadCui = cui !== null
    hsg = null
    cui = null
    log.info('aux dispose：仅清本地句柄（no-kill；随核退出由守护负责）', { hadHsg, hadCui })
  }

  return { ensure, dispose }
}

// ---------------------------------------------------------------------------
// 默认单例（env 派生；index.ts 用工厂按 Electron 真实 app 信息注入）
// ---------------------------------------------------------------------------

const defaultService = createEurekaAuxServices()

export function ensureEurekaAuxServices(options: EurekaAuxEnsureOptions): Promise<void> {
  return defaultService.ensure(options)
}

export function disposeEurekaAuxServices(): void {
  defaultService.dispose()
}
