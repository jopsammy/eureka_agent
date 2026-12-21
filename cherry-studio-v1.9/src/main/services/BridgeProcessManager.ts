// src/main/services/BridgeProcessManager.ts
// F14d/SB8·F-1 批4（U-1，2026-10-03）：打包/发行版由 **Cherry 主进程代管桥**——
// 与既有 OpenCodeKernelManager（管 opencode 核）/ ApiServerService（管 API）/ CDP 同构。
//
// 人类裁决（U-1）：打包发行版由主进程按需拉起桥。
// dev 由 `start_dev.py` 起桥（`EUREKA_BRIDGE_EXTERNAL=1` / `!app.isPackaged`）→ 本管理器不动作，
// 避免双起（第二座桥）。
//
// 2026-12-04 人类「授权」：packaged 桥补**有界重启看护**（等价 `bridge_guardian.py` 语义，
// 留在主进程）；并把 `EUREKA_CUI_DATA_DIR` 注入桥 env，与 `EurekaAuxServices` 的 CUI 目录同源。
//
// 真相源（plans/03 §三.0）：桥 sidecar（bridge_instance.json）为「实际口」权威。本管理器
// spawn 后 **等 sidecar 就绪**（ready=true + 数字 bridgePort）；失败 → 记 ERROR 返回 false
// （**不崩应用**；消费方经 resolveBridgeBaseUrl 按 fail-loud 处理）。
//
// 变更文档：.trae/documents/20261003_模块0_编排与桥启动方.md

import { spawn, type ChildProcess, type StdioOptions } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import { getProjectRoot, readBridgeSidecar, resolveBridgeSidecarPath } from '@main/apiServer/portSpectrum'

import {
  buildSubprocessRuntimeEnv,
  resolveEffectiveRuntimeMode,
  resolveToolPaths,
  type ToolSource
} from './runtime/runtimePaths'
import { ensureWritableDir, resolveEurekaDataSubdir } from './runtime/packagedDataDirs'

const logger = loggerService.withContext('BridgeProcessManager')

// 窗口标定：桥冷启 <3s（bridge_guardian.py:37 h1_recon §3）×安全系数 >10（30s）。
// provider 传入更大 deadline 时（默认 120s）以 provider 为准。
const BRIDGE_READY_TIMEOUT_MS = 30_000
const BRIDGE_READY_POLL_MS = 250
const BRIDGE_STDERR_BASENAME = 'bridge_stderr.log'

/** 桥 stderr/stdout 落点（可诊断性）：`EUREKA_BRIDGE_STDERR_PATH` > `<EUREKA_BRIDGE_LOG_DIR>` > 模块 data/logs。 */
export function resolveBridgeStderrLogPath(
  env: Record<string, string | undefined>,
  spec?: BridgeLaunchSpec | null
): string {
  const explicit = (env.EUREKA_BRIDGE_STDERR_PATH ?? '').trim()
  if (explicit) return explicit
  const logDir = (env.EUREKA_BRIDGE_LOG_DIR ?? '').trim()
  if (logDir) return path.join(logDir, BRIDGE_STDERR_BASENAME)
  if (spec?.packaged && spec.cwd) {
    return path.join(spec.cwd, 'logs', BRIDGE_STDERR_BASENAME)
  }
  const baseDir = spec?.moduleDir || path.join(getProjectRoot(), 'modules', '模块0_核适配层')
  return path.join(baseDir, 'data', 'logs', BRIDGE_STDERR_BASENAME)
}

// 有界重启预算（与 kernel/bridge guardian 同族语义）：
// 退避 1/2/4/8s（封顶 8s）；滑动窗口 1h 内最多 5 次；稳定存活 ≥60s 后连续失败计数归零。
const BRIDGE_RESTART_BACKOFF_MS = [1_000, 2_000, 4_000, 8_000]
const BRIDGE_RESTART_MAX = 5
const BRIDGE_RESTART_WINDOW_MS = 60 * 60 * 1_000
const BRIDGE_STABLE_RESET_MS = 60_000

export interface BridgeLaunchSpec {
  python: string
  modulesRoot: string
  moduleDir: string
  cwd: string
  packaged: boolean
  /** 运行时根（packaged = <resourcesPath>/runtime；dev = 可选）。 */
  runtimeRoot?: string
}

/**
 * 桥 `EUREKA_CUI_DATA_DIR` 解析（2026-12-04，与 `EurekaAuxServices.resolveCuiDataDir` 同源）：
 * - 显式 `EUREKA_CUI_DATA_DIR` 优先；
 * - packaged → `<userData>/eureka/cui`；
 * - dev → `<modulesRoot>/模块0_核适配层/data/cui`（与 `guardian_config.CUI_SHARED_DATA_DIR` 同源）。
 */
export function resolveBridgeCuiDataDir(
  spec: BridgeLaunchSpec,
  env: Record<string, string | undefined> = process.env,
  userDataDir?: string
): string {
  const explicit = (env.EUREKA_CUI_DATA_DIR ?? '').trim()
  if (explicit) return path.resolve(explicit)
  if (spec.packaged) {
    const ud =
      userDataDir ??
      ((env.EUREKA_USER_DATA_DIR ?? '').trim() || path.join(os.homedir(), '.eureka-cherry'))
    return path.join(ud, 'eureka', 'cui')
  }
  return path.join(spec.modulesRoot, '模块0_核适配层', 'data', 'cui')
}

function isPackagedRuntime(env: Record<string, string | undefined>): boolean {
  return (env.EUREKA_IS_PACKAGED ?? '').trim() === '1' || (env.EUREKA_PACKAGED ?? '').trim() === '1'
}

/** f43 robustness4：pid 存活判定（陈旧 sidecar 的死 pid 不得被当作活桥）。 */
function isPidAlive(pid: number): boolean {
  if (!Number.isInteger(pid) || pid <= 0) return false
  try {
    process.kill(pid, 0)
    return true
  } catch (error) {
    return (error as NodeJS.ErrnoException).code === 'EPERM'
  }
}

/**
 * 桥启动 spec（dev / packaged 同一 manager）：
 * - 显式 `EUREKA_BRIDGE_MODULE_DIR` / `PYTHON` / `EUREKA_BRIDGE_PYTHON` 优先；
 * - packaged：`<EUREKA_RUNTIME_ROOT>/python` + `<runtimeRoot>/modules/模块0_核适配层`；
 * - dev：`<projectRoot>/modules/模块0_核适配层` + PATH/python。
 * 缺失返回 null（调用方 fail-loud / blocked），绝不回落猜测路径。
 */
export function resolveBridgeLaunchSpec(
  env: Record<string, string | undefined> = process.env,
  exists: (filePath: string) => boolean = fs.existsSync,
  userDataDir?: string
): BridgeLaunchSpec | null {
  const packaged = isPackagedRuntime(env)
  const envRuntimeRoot = (env.EUREKA_RUNTIME_ROOT ?? '').trim()
  const runtimeRoot = envRuntimeRoot || (packaged ? '' : path.join(getProjectRoot(), 'resources', 'runtime'))
  const envModuleDir = (env.EUREKA_BRIDGE_MODULE_DIR ?? '').trim()
  const modulesRoot = envModuleDir
    ? path.dirname(envModuleDir)
    : (env.EUREKA_MODULES_DIR ?? '').trim() ||
      (packaged && envRuntimeRoot ? path.join(envRuntimeRoot, 'modules') : path.join(getProjectRoot(), 'modules'))
  const moduleDir = envModuleDir || path.join(modulesRoot, '模块0_核适配层')

  const explicitPython =
    (env.EUREKA_BRIDGE_PYTHON ?? '').trim() ||
    (env.PYTHON ?? '').trim() ||
    (env.EUREKA_PYTHON ?? '').trim()
  let python = 'python'
  let pythonSource: ToolSource = 'system'
  if (explicitPython) {
    python = explicitPython
    pythonSource = 'env'
  } else if (runtimeRoot) {
    const mode = resolveEffectiveRuntimeMode({
      env,
      isPackaged: packaged,
      runtimeRoot,
      platform: process.platform,
      isAvailable: exists
    })
    const toolPaths = resolveToolPaths({
      runtimeRoot,
      mode,
      env,
      platform: process.platform,
      isAvailable: exists
    })
    python = toolPaths.python.path
    pythonSource = toolPaths.python.source
  }

  if (packaged && !envRuntimeRoot && !envModuleDir) return null
  if (!exists(moduleDir)) return null
  if (packaged && pythonSource !== 'system' && path.isAbsolute(python) && !exists(python)) return null
  // H5：打包态可写 cwd 落 <EUREKA_USER_DATA_DIR>/eureka/bridge（不写安装目录/runtime）。
  const cwd = packaged ? resolveEurekaDataSubdir(env, ['bridge'], userDataDir) : modulesRoot
  return { python, modulesRoot, moduleDir, cwd, packaged, runtimeRoot: runtimeRoot || undefined }
}

export interface BridgeProcessManagerLogger {
  info: (message: string, meta?: Record<string, unknown>) => void
  warn: (message: string, meta?: Record<string, unknown>) => void
  error: (message: string, meta?: Record<string, unknown>) => void
  /** wave-2A（2026-12-10）：子进程 INFO 流量降到此级；真 logger 有，测试替身可不提供。 */
  debug?: (message: string, meta?: Record<string, unknown>) => void
}

export interface BridgeProcessManagerDeps {
  env?: () => Record<string, string | undefined>
  spawnFn?: (
    command: string,
    args: string[],
    options: { cwd: string; env: NodeJS.ProcessEnv; windowsHide: boolean; stdio: StdioOptions }
  ) => ChildProcess
  setTimeoutFn?: (callback: () => void, ms: number) => unknown
  clearTimeoutFn?: (handle: unknown) => void
  nowFn?: () => number
  resolveSpecFn?: () => BridgeLaunchSpec | null
  readSidecarFn?: () => { ready?: boolean; bridgePort?: number; pid?: number } | null
  getUserDataDir?: () => string
  exists?: (filePath: string) => boolean
  mkdirSync?: (dir: string, options?: { recursive?: boolean }) => void
  logger?: BridgeProcessManagerLogger
}

export class BridgeProcessManager {
  private proc: ChildProcess | null = null
  private ownedPid: number | null = null
  private lastStderrPath: string | null = null

  private restartTimer: unknown = null
  private stopped = false
  private exhausted = false
  private restartTimes: number[] = []
  private consecutive = 0
  private startedAt = 0

  private readonly envFn: () => Record<string, string | undefined>
  private readonly spawnFn: NonNullable<BridgeProcessManagerDeps['spawnFn']>
  private readonly setTimeoutFn: (callback: () => void, ms: number) => unknown
  private readonly clearTimeoutFn: (handle: unknown) => void
  private readonly nowFn: () => number
  private readonly resolveSpecFn: () => BridgeLaunchSpec | null
  private readonly readSidecarFn: () => { ready?: boolean; bridgePort?: number; pid?: number } | null
  private readonly getUserDataDir: () => string
  private readonly exists: (filePath: string) => boolean
  private readonly mkdirSyncFn: (dir: string, options?: { recursive?: boolean }) => void
  private readonly log: BridgeProcessManagerLogger

  constructor(deps: BridgeProcessManagerDeps = {}) {
    this.envFn = deps.env ?? (() => process.env)
    this.spawnFn =
      deps.spawnFn ??
      ((command, args, options) => spawn(command, args, options as import('node:child_process').SpawnOptions))
    this.setTimeoutFn = deps.setTimeoutFn ?? ((cb, ms) => setTimeout(cb, ms))
    this.clearTimeoutFn = deps.clearTimeoutFn ?? ((handle) => clearTimeout(handle as NodeJS.Timeout))
    this.nowFn = deps.nowFn ?? (() => Date.now())
    this.exists = deps.exists ?? fs.existsSync
    this.mkdirSyncFn = deps.mkdirSync ?? ((dir, options) => fs.mkdirSync(dir, options))
    this.resolveSpecFn =
      deps.resolveSpecFn ??
      (() => resolveBridgeLaunchSpec(this.envFn(), this.exists, this.getUserDataDir()))
    this.readSidecarFn = deps.readSidecarFn ?? (() => readBridgeSidecar())
    this.getUserDataDir =
      deps.getUserDataDir ??
      (() => (this.envFn().EUREKA_USER_DATA_DIR ?? '').trim() || path.join(os.homedir(), '.eureka-cherry'))
    this.log = (deps.logger ?? logger) as BridgeProcessManagerLogger
  }

  /** 是否已被外部编排（dev `start_dev.py`）托管——是则本管理器不动作（不双起）。 */
  private isExternallyManaged(): boolean {
    return this.envFn().EUREKA_BRIDGE_EXTERNAL === '1'
  }

  /** sidecar 就绪 = 桥实际口权威在场（ready=true + 数字 bridgePort）。 */
  private bridgeSidecarReady(): boolean {
    const sc = this.readSidecarFn()
    return !!sc && sc.ready === true && typeof sc.bridgePort === 'number'
  }

  async ensureReady(): Promise<boolean> {
    if (this.isExternallyManaged()) {
      this.log.info('桥由外部编排托管（EUREKA_BRIDGE_EXTERNAL=1）→ 主进程不代管')
      return true
    }
    if (this.bridgeSidecarReady()) {
      this.log.info('桥 sidecar 已就绪 → 复用，不重复 spawn')
      return true
    }
    return this.spawn()
  }

  /**
   * 显式 spawn（重置停止/预算状态）。供 `ensureReady` 与外部显式冷启使用。
   * 内部重启走 `_spawnInternal(true)`，**不**重置预算。
   */
  spawn(): boolean {
    this.stopped = false
    this.exhausted = false
    this.restartTimes = []
    this.consecutive = 0
    this._clearRestartTimer()
    return this._spawnInternal(false)
  }

  private _buildEnv(spec: BridgeLaunchSpec): NodeJS.ProcessEnv {
    const envInput = this.envFn()
    const basePort = (() => {
      const envBase = (envInput.EUREKA_BRIDGE_BASE_URL ?? '').trim()
      const match = /:(\d+)\/?$/.exec(envBase)
      return match ? match[1] : null
    })()
    const port = envInput.EUREKA_BRIDGE_PORT ?? basePort ?? '8770'
    const sidecarPath = resolveBridgeSidecarPath()
    const baseUrl = (envInput.EUREKA_BRIDGE_BASE_URL ?? '').trim() || `http://127.0.0.1:${port}`
    // 2026-12-04：桥消费面与 CUI 守护同源。
    const cuiDataDir = resolveBridgeCuiDataDir(spec, envInput, this.getUserDataDir())
    const runtimeRoot =
      (spec.runtimeRoot ?? '').trim() ||
      (envInput.EUREKA_RUNTIME_ROOT ?? '').trim() ||
      (spec.packaged ? spec.cwd : path.join(getProjectRoot(), 'resources', 'runtime'))
    return buildSubprocessRuntimeEnv({
      env: envInput,
      isPackaged: spec.packaged,
      runtimeRoot,
      modulesDir: spec.modulesRoot,
      platform: process.platform,
      isAvailable: (target) => this.exists(target),
      extraEnv: {
        EUREKA_BRIDGE_SIDECAR_PATH: sidecarPath,
        EUREKA_BRIDGE_BASE_URL: baseUrl,
        EUREKA_CUI_DATA_DIR: cuiDataDir
      }
    })
  }

  private _spawnInternal(isRestart: boolean): boolean {
    if (this.proc && this.proc.exitCode === null) {
      this.log.warn('桥进程已在托管中，跳过重复 spawn')
      return true
    }
    if (this.stopped) return false
    const spec = this.resolveSpecFn()
    if (!spec) {
      // 打包环境未随包模块树/Python → 显式 ERROR（消费方 fail-loud），不崩应用（U-1 接续项）。
      this.log.error('桥运行时缺失——无法代管桥（packaged 需随包 python/modules）', {
        projectRoot: getProjectRoot(),
        packaged: (this.envFn().EUREKA_IS_PACKAGED ?? this.envFn().EUREKA_PACKAGED) === '1',
        runtimeRoot: this.envFn().EUREKA_RUNTIME_ROOT
      })
      return false
    }
    const env = this._buildEnv(spec)
    const stderrPath = resolveBridgeStderrLogPath(this.envFn(), spec)
    if (spec.packaged) {
      // H5：先确保可写 cwd（<userData>/eureka/bridge）存在；目录创建失败仍由 spawn 显式报错。
      const ready = ensureWritableDir(spec.cwd, this.mkdirSyncFn)
      if (!ready) {
        this.log.warn('桥可写 cwd 创建失败（继续 spawn，由 spawn 显式报错）', { cwd: spec.cwd })
      }
    }
    try {
      // 可诊断性：stdout/stderr 由 'ignore' 改为管道落日志（bridge_stdout/stderr），
      // spawn 崩溃原因不再被吞；stderr 行按内容分级转 logger（wave-2A：INFO→debug，
      // WARN→warn，ERROR/异常栈→error，避免把子进程 INFO 当告警刷屏）。
      const proc = this.spawnFn(spec.python, ['-m', '模块0_核适配层.u0_http_bridge'], {
        cwd: spec.cwd,
        env,
        windowsHide: true,
        stdio: ['ignore', 'pipe', 'pipe']
      })
      this._attachSpawnLogs(proc, stderrPath)
      this.proc = proc
      this.ownedPid = typeof proc.pid === 'number' ? proc.pid : null
      this.startedAt = this.nowFn()
      proc.on('exit', (code) => {
        this._handleExit(proc, code)
      })
      proc.on('error', (error) => {
        this.log.error('桥进程 spawn 失败', { error: error.message })
        this._handleExit(proc, null)
      })
      this.log.info(isRestart ? '桥进程已重启（主进程看护）' : '桥进程已 spawn（主进程代管，U-1）', {
        pid: proc.pid,
        sidecarPath: env.EUREKA_BRIDGE_SIDECAR_PATH,
        stderrPath,
        packaged: spec.packaged,
        cuiDataDir: env.EUREKA_CUI_DATA_DIR
      })
      return true
    } catch (error) {
      this.log.error('桥进程 spawn 异常', {
        error: error instanceof Error ? error.message : String(error)
      })
      return false
    }
  }

  /**
   * 把子进程 stdout/stderr 落到日志文件（append）；stderr 行**按内容分级**转 logger
   * （wave-2A，2026-12-10）：ERROR/CRITICAL/FATAL/Traceback/Exception → error，
   * WARN(ING) → warn，其余（`[INFO]`/debug）→ debug。文件仍全量落盘（证据不丢）。
   * 失败只 eager 记录（diagnosability best-effort，不阻断桥启动）。
   */
  private _attachSpawnLogs(proc: ChildProcess, logPath: string): void {
    this.lastStderrPath = logPath
    const stdout = (proc as unknown as { stdout?: NodeJS.ReadableStream | null }).stdout
    const stderr = (proc as unknown as { stderr?: NodeJS.ReadableStream | null }).stderr
    if (!stdout && !stderr) return

    let stream: ReturnType<typeof fs.createWriteStream> | null = null
    try {
      fs.mkdirSync(path.dirname(logPath), { recursive: true })
      stream = fs.createWriteStream(logPath, { flags: 'a' })
    } catch (error) {
      this.log.warn('桥 stdout/stderr 日志打开失败（仅影响诊断）', {
        error: error instanceof Error ? error.message : String(error),
        path: logPath
      })
    }
    // wave-2A：stderr 内容分级——避免把 Python `[INFO] HTTP Request...` 当告警刷屏，
    // 同时保留真错误行（ERROR/异常栈）在 error、告警行在 warn 的可观测性。
    const ERROR_LIKE = /\b(ERROR|CRITICAL|FATAL|Traceback|Exception)\b/i
    const WARN_LIKE = /\bWARN(ING)?\b/i
    const pipe = (source: NodeJS.ReadableStream | null | undefined, forwardToLogger: boolean): void => {
      if (!source || typeof source.on !== 'function') return
      source.on('data', (chunk: Buffer | string) => {
        try {
          stream?.write(chunk)
        } catch {
          /* ignore */
        }
        if (forwardToLogger) {
          const line = String(chunk).trim()
          if (!line) return
          const meta = { line: line.slice(0, 500) }
          if (ERROR_LIKE.test(line)) this.log.error('桥 stderr', meta)
          else if (WARN_LIKE.test(line)) this.log.warn('桥 stderr', meta)
          else if (typeof this.log.debug === 'function') this.log.debug('桥 stderr', meta)
        }
      })
    }
    pipe(stdout, false)
    pipe(stderr, true)
    if (typeof proc.on === 'function') {
      proc.on('close', () => {
        try {
          stream?.end()
        } catch {
          /* ignore */
        }
      })
    }
  }

  /** 最近一次 spawn 的子进程日志路径（诊断用；未 spawn 时 null）。 */
  getStderrLogPath(): string | null {
    return this.lastStderrPath
  }

  /** 桥退出处理：有界退避重启（外部托管 / 运行时缺失 / 已 stop 一律不重启）。 */
  private _handleExit(proc: ChildProcess, code: number | null | undefined): void {
    if (this.proc !== proc) return // 陈旧 proc（已被替换）
    this.proc = null
    this.ownedPid = null
    this.log.warn('桥进程退出', { code })

    if (this.stopped) return
    if (this.isExternallyManaged()) {
      this.log.info('桥退出但 EUREKA_BRIDGE_EXTERNAL=1 → 主进程不重启')
      return
    }
    if (!this.resolveSpecFn()) {
      this.log.error('桥退出且运行时缺失 → 不重启（fail-loud）')
      return
    }

    const now = this.nowFn()
    if (this.startedAt > 0 && now - this.startedAt >= BRIDGE_STABLE_RESET_MS) {
      this.consecutive = 0
    }
    this._scheduleRestart(now)
  }

  private _scheduleRestart(now: number): void {
    if (this.stopped || this.exhausted) return
    this.restartTimes = this.restartTimes.filter((ts) => now - ts < BRIDGE_RESTART_WINDOW_MS)
    if (this.restartTimes.length >= BRIDGE_RESTART_MAX) {
      this.exhausted = true
      this._clearRestartTimer()
      this.log.error('桥重启预算耗尽（窗口内达上限）→ 停止重试（不静默）', {
        maxRestarts: BRIDGE_RESTART_MAX,
        windowMs: BRIDGE_RESTART_WINDOW_MS,
        restartCount: this.restartTimes.length
      })
      return
    }
    const delay = BRIDGE_RESTART_BACKOFF_MS[Math.min(this.consecutive, BRIDGE_RESTART_BACKOFF_MS.length - 1)]
    this.consecutive += 1
    this.restartTimes.push(now)
    this._clearRestartTimer()
    this.log.warn('桥进程退出 → 计划有界重启', {
      delayMs: delay,
      consecutive: this.consecutive,
      windowRestarts: this.restartTimes.length
    })
    this.restartTimer = this.setTimeoutFn(() => {
      this.restartTimer = null
      if (this.stopped || this.exhausted) return
      const ok = this._spawnInternal(true)
      if (!ok) this._scheduleRestart(this.nowFn())
    }, delay)
  }

  private _clearRestartTimer(): void {
    if (this.restartTimer !== null) {
      try {
        this.clearTimeoutFn(this.restartTimer)
      } catch {
        /* best-effort */
      }
      this.restartTimer = null
    }
  }

  /** 本 manager 实际 spawn 的桥 PID（**当前**；重启后更新）。 */
  getOwnedPid(): number | null {
    return this.ownedPid
  }

  /**
   * 等 sidecar 就绪（实际口）；超时 → ERROR 返回 null（fail-loud，消费方兜底）。
   *
   * f43 robustness4：`expectedPid`（本 manager 刚 spawn 的 owned pid）提供时，**只接受 pid 匹配**
   * 的 sidecar——陈旧死 pid sidecar（旧 ready=true 旧口）不再被立即返回，避免 provider 把旧 pid/口
   * 当作所有权主张而误报 `bridge_pid_mismatch`。未提供时向后兼容：pid 缺失或存活即接受。
   */
  async waitReady(expectedPid?: number | null, timeoutMs?: number): Promise<number | null> {
    const budget =
      typeof timeoutMs === 'number' && Number.isFinite(timeoutMs) && timeoutMs > 0
        ? timeoutMs
        : BRIDGE_READY_TIMEOUT_MS
    const deadline = Date.now() + budget
    const wantPid =
      typeof expectedPid === 'number' && Number.isInteger(expectedPid) && expectedPid > 0
        ? expectedPid
        : null
    while (Date.now() < deadline) {
      const sc = this.readSidecarFn()
      if (sc && sc.ready === true && typeof sc.bridgePort === 'number') {
        const scPid =
          typeof sc.pid === 'number' && Number.isInteger(sc.pid) && sc.pid > 0 ? sc.pid : null
        if (wantPid !== null) {
          // 关键：pid 匹配还不够——必须存活。桥可能在写出 sidecar 后退出，
          // 此时接受死 pid 的端口会让 provider 对死口轮询到超时（bridge_unhealthy/fetch failed）。
          if (scPid === wantPid && isPidAlive(scPid)) {
            this.log.info('桥 sidecar 就绪（pid 匹配 owned 且存活）', { bridgePort: sc.bridgePort, pid: scPid })
            return sc.bridgePort
          }
          // pid 不匹配 / 已死 → 继续等待新桥（或 supervisor 重启后）写出存活 pid。
        } else if (scPid === null || isPidAlive(scPid)) {
          this.log.info('桥 sidecar 就绪', { bridgePort: sc.bridgePort, pid: scPid })
          return sc.bridgePort
        }
      }
      await new Promise((resolve) => setTimeout(resolve, BRIDGE_READY_POLL_MS))
    }
    this.log.error('桥 sidecar 未在窗口内就绪（消费方 fail-loud）', {
      timeoutMs: budget,
      expectedPid: wantPid,
      sidecar: resolveBridgeSidecarPath(),
      stderrLog: this.lastStderrPath
    })
    return null
  }

  /** 组合入口：确保桥就绪（复用/ spawn + 等 sidecar）；失败 → false（不崩应用）。 */
  async ensureReadyAndWait(): Promise<boolean> {
    const ok = await this.ensureReady()
    if (!ok) return false
    const port = await this.waitReady()
    return port !== null
  }

  /** 停止托管 + 取消定时器（停止后退出事件不再触发重启）。 */
  stop(): void {
    this.stopped = true
    this._clearRestartTimer()
    if (this.proc && this.proc.exitCode === null) {
      try {
        this.proc.kill()
      } catch {
        /* ignore */
      }
    }
    this.proc = null
    this.ownedPid = null
    this.restartTimes = []
    this.consecutive = 0
    this.exhausted = false
  }
}

export const bridgeProcessManager = new BridgeProcessManager()
export default bridgeProcessManager
