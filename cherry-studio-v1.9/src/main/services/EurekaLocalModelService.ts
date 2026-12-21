/**
 * f44-runtime-bundle / F44-A（A1 叶）：本地降级模型运行时（主进程服务）。
 *
 * 职责（只做本地、无网络兜底）：
 * - 解析 runtime 路径（dev/packaged + env 覆盖；纯函数 `resolveEurekaLocalModelPaths` 可单测）。
 * - 后端探测顺序 `cuda → vulkan → cpu`（`llama-server --list-devices`，失败不伪造成功）。
 * - 启动 `llama-server`（随机回环端口 + `/health` 轮询），失败逐级回落下一后端。
 * - `ensure()` 并发幂等（共享 in-flight promise）；崩溃有限次重启；`stop()` 按**自身 pid** 精确清理。
 * - 内部 IPC（字面量通道，不改 IpcChannel.ts/.js）；preload 侧同值。
 *
 * 公开契约（A2/A3 依赖，逐字）：
 *   LocalModelBackend / LocalModelStatus / LocalModelProbe / EUREKA_LOCAL_MODEL_CHANNELS /
 *   EUREKA_LOCAL_PROVIDER_ID / EUREKA_LOCAL_PROVIDER_NAME / EUREKA_LOCAL_MODEL_ID /
 *   EurekaLocalModelService{status,ensure,stop,restart,probe,registerIpcHandlers} / eurekaLocalModelService
 *
 * 依赖注入（deps）让单测不依赖真实 electron/llama/fs/net（见 __tests__）。
 *
 * 变更档：.trae/documents/20261202_模块0_f44-runtime-bundle.md
 */
import { spawn as nodeSpawn, type ChildProcess } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import { app, ipcMain } from 'electron'

import { buildHostSubprocessEnv } from './runtime/runtimePaths'
import { resolveEurekaDataSubdir } from './runtime/packagedDataDirs'

const logger = loggerService.withContext('EurekaLocalModelService')

export type LocalModelBackend = 'cuda' | 'vulkan' | 'cpu'

export interface LocalModelStatus {
  running: boolean
  backend: LocalModelBackend | null
  port: number | null
  model: string | null
  pid: number | null
  degraded: true
  detail?: string
}

export interface LocalModelProbe {
  backend: LocalModelBackend
  available: boolean
  reason?: string
}

/**
 * 写端口 sidecar 契约 v1（与核 provider 解析共享）。
 * Node `os.tmpdir()` 与 Python `tempfile.gettempdir()` 同值；bash 不得由本文件以外的实现自行拼路径。
 */
export interface EurekaLocalModelSidecar {
  running: boolean
  port: number | null
  base_url: string | null
  backend: LocalModelBackend | null
  pid: number | null
  updated_at_ms: number
}

/** 内部 IPC 通道（字面量，与 preload/index.ts 同值；不复用 IpcChannel.ts/.js）。 */
export const EUREKA_LOCAL_MODEL_CHANNELS = {
  status: 'eureka-local-model:status',
  ensure: 'eureka-local-model:ensure',
  stop: 'eureka-local-model:stop',
  restart: 'eureka-local-model:restart',
  probe: 'eureka-local-model:probe'
} as const

export const EUREKA_LOCAL_PROVIDER_ID = 'eureka-local'
export const EUREKA_LOCAL_PROVIDER_NAME = 'Eureka Local (Degraded)'
export const EUREKA_LOCAL_MODEL_ID = 'qwen2.5-0.5b-instruct-q3_k_m'

/** 模型文件与校验（与 spec J3 / checklist 一致）。 */
export const EUREKA_LOCAL_MODEL_FILE = `${EUREKA_LOCAL_MODEL_ID}.gguf`
export const EUREKA_LOCAL_MODEL_SHA256 = '590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0'
export const EUREKA_LOCAL_MODEL_LICENSE = 'Apache-2.0'
export const EUREKA_LOCAL_MODEL_BYTES = 432_041_824
export const EUREKA_LOCAL_LLAMA_RELEASE = 'b12921'

/** 后端优先级（冻结顺序：GPU 优先，CPU 兜底）。 */
export const EUREKA_LOCAL_BACKENDS: readonly LocalModelBackend[] = ['cuda', 'vulkan', 'cpu']

const DEFAULT_HEALTH_TIMEOUT_MS = 30_000
const DEFAULT_HEALTH_POLL_MS = 500
const DEFAULT_MAX_CRASH_RESTARTS = 2
const DEFAULT_LIST_DEVICES_TIMEOUT_MS = 10_000
const STOP_WAIT_MS = 5_000

// ---------------------------------------------------------------------------
// 路径解析（纯函数，可单测）
// ---------------------------------------------------------------------------

export interface EurekaLocalModelPathInput {
  isPackaged: boolean
  resourcesPath: string
  repoRoot: string
  env: Record<string, string | undefined>
  platform?: NodeJS.Platform
}

export interface EurekaLocalModelPaths {
  runtimeRoot: string
  modelPath: string
  logsDir: string
  backendDir(backend: LocalModelBackend): string
  serverExe(backend: LocalModelBackend): string
  /** H5：spawn cwd / 可写目录（packaged 落 <userData>/eureka/model/llama/<backend>；dev 保持 exe 目录）。 */
  writableDir(backend: LocalModelBackend, serverExe: string): string
}

/**
 * 解析 runtime 路径：
 * - runtimeRoot：packaged `<process.resourcesPath>/runtime`；dev `<repoRoot>/resources/runtime`。
 * - 模型：env `EUREKA_LOCAL_MODEL_PATH` 覆盖，否则 `<runtimeRoot>/models/<id>.gguf`。
 * - 后端目录：`<runtimeRoot>/llama/<backend>`。
 * - exe：env `EUREKA_LLAMA_SERVER` 覆盖（指向具体 exe），否则 `<backendDir>/llama-server[.exe]`。
 * - 日志：env `EUREKA_LOCAL_MODEL_LOG_DIR` 覆盖（打包态由 packagedBootstrap 注入）；
 *   否则 dev `<repoRoot>/runtime/f44/a/logs`，packaged `<EUREKA_USER_DATA_DIR>/eureka/model/logs`
 *   （仅在 userData 环境缺失时才回退 runtime/logs，兼容旧纯函数调用）。
 */
export function resolveEurekaLocalModelPaths(input: EurekaLocalModelPathInput): EurekaLocalModelPaths {
  const platform = input.platform ?? process.platform
  const exeSuffix = platform === 'win32' ? '.exe' : ''

  const runtimeRoot = input.isPackaged
    ? path.join(input.resourcesPath, 'runtime')
    : path.join(input.repoRoot, 'resources', 'runtime')

  const modelPath = input.env.EUREKA_LOCAL_MODEL_PATH || path.join(runtimeRoot, 'models', EUREKA_LOCAL_MODEL_FILE)

  // H5：打包态日志/可写目录统一落 <EUREKA_USER_DATA_DIR>/eureka/**（绝不回退安装目录 runtime）。
  const packagedLogsDir = resolveEurekaDataSubdir(input.env, ['model', 'logs'])
  const logsDir =
    input.env.EUREKA_LOCAL_MODEL_LOG_DIR ||
    (input.isPackaged ? packagedLogsDir : path.join(input.repoRoot, 'runtime', 'f44', 'a', 'logs'))

  const backendDir = (backend: LocalModelBackend): string => path.join(runtimeRoot, 'llama', backend)

  const serverExe = (backend: LocalModelBackend): string =>
    input.env.EUREKA_LLAMA_SERVER || path.join(backendDir(backend), `llama-server${exeSuffix}`)

  const writableDir = (backend: LocalModelBackend, exePath: string): string =>
    input.isPackaged
      ? resolveEurekaDataSubdir(input.env, ['model', 'llama', backend])
      : path.dirname(exePath)

  return { runtimeRoot, modelPath, logsDir, backendDir, serverExe, writableDir }
}

/**
 * 解析 sidecar 路径（契约 v1，纯函数）：
 * - env `EUREKA_LOCAL_MODEL_SIDECAR` 覆盖（非空、trim 后）；
 * - 否则 `<os.tmpdir()>/eureka-local-model-<tag>.json`，`tag = EUREKA_INSTANCE_TAG || 'default'`。
 */
export function resolveEurekaLocalSidecarPath(
  env: Record<string, string | undefined>,
  tmpdir: () => string = () => os.tmpdir()
): string {
  const override = env.EUREKA_LOCAL_MODEL_SIDECAR
  if (typeof override === 'string' && override.trim()) return override.trim()
  const rawTag = env.EUREKA_INSTANCE_TAG
  const tag = typeof rawTag === 'string' && rawTag.trim() ? rawTag.trim() : 'default'
  return path.join(tmpdir(), `eureka-local-model-${tag}.json`)
}

/** 默认 sidecar 原子写（tmp + rename）；失败由调用方捕获，不影响主流程。 */
function defaultWriteSidecar(filePath: string, payload: EurekaLocalModelSidecar): void {
  fs.mkdirSync(path.dirname(filePath), { recursive: true })
  const tmp = `${filePath}.${process.pid}.${Date.now()}.tmp`
  fs.writeFileSync(tmp, JSON.stringify(payload), 'utf8')
  fs.renameSync(tmp, filePath)
}

/** 构造 llama-server 启动参数（CPU 与 GPU 分流）。 */
export interface BuildLocalServerArgsInput {
  backend: LocalModelBackend
  modelPath: string
  port: number
  cpuThreads: number
}

export function buildLocalServerArgs(input: BuildLocalServerArgsInput): string[] {
  const args = [
    '-m',
    input.modelPath,
    '-c',
    '2048',
    '-fa',
    'on',
    '-ctk',
    'q8_0',
    '-ctv',
    'q8_0',
    '--host',
    '127.0.0.1',
    '--port',
    String(input.port)
  ]
  if (input.backend === 'cpu') {
    args.push('-ngl', '0', '-t', String(Math.max(1, input.cpuThreads)))
  } else {
    args.push('-ngl', '99')
  }
  return args
}

// ---------------------------------------------------------------------------
// 依赖注入面（默认实现走真实 node/electron）
// ---------------------------------------------------------------------------

export interface EurekaLocalModelChild {
  pid: number
  kill: (signal?: NodeJS.Signals) => boolean
  onExit: (callback: (code: number | null) => void) => void
}

export interface EurekaLocalModelSpawnOptions {
  exe: string
  args: string[]
  logFile: string
  cwd: string
  env: NodeJS.ProcessEnv
}

export interface EurekaLocalModelLogger {
  info: (message: string, meta?: Record<string, unknown>) => void
  warn: (message: string, meta?: Record<string, unknown>) => void
  error: (message: string, meta?: Record<string, unknown>) => void
}

export interface EurekaLocalModelServiceDeps {
  isPackaged?: () => boolean
  resourcesPath?: () => string
  repoRoot?: () => string
  env?: () => Record<string, string | undefined>
  platform?: () => NodeJS.Platform
  existsSync?: (file: string) => boolean
  mkdirSync?: (dir: string, options?: { recursive?: boolean }) => void
  spawnServer?: (options: EurekaLocalModelSpawnOptions) => EurekaLocalModelChild
  probeBackend?: (backend: LocalModelBackend, serverExe: string) => Promise<LocalModelProbe>
  checkHealth?: (baseUrl: string, timeoutMs: number) => Promise<boolean>
  allocatePort?: () => Promise<number>
  cpus?: () => number
  sleep?: (ms: number) => Promise<void>
  now?: () => number
  writeSidecar?: (filePath: string, payload: EurekaLocalModelSidecar) => void
  sidecarPath?: () => string
  healthTimeoutMs?: number
  healthPollIntervalMs?: number
  maxCrashRestarts?: number
  logger?: EurekaLocalModelLogger
}

interface RuntimeState {
  child: EurekaLocalModelChild
  backend: LocalModelBackend
  port: number
  pid: number
  model: string
  stopping: boolean
}

function errMsg(e: unknown): string {
  return e instanceof Error ? e.message : String(e)
}

function safeKill(child: EurekaLocalModelChild, signal?: NodeJS.Signals): void {
  try {
    child.kill(signal)
  } catch {
    /* 已退出 / 无权限：精确清理尽力而为 */
  }
}

function defaultAllocatePort(): Promise<number> {
  return new Promise<number>((resolve, reject) => {
    const server = net.createServer()
    server.unref()
    server.on('error', reject)
    server.listen(0, '127.0.0.1', () => {
      const address = server.address()
      const port = typeof address === 'object' && address ? address.port : 0
      server.close(() => {
        if (port > 0) resolve(port)
        else reject(new Error('无法分配回环空闲端口'))
      })
    })
  })
}

function defaultCheckHealth(baseUrl: string, timeoutMs: number): Promise<boolean> {
  return new Promise<boolean>((resolve) => {
    let settled = false
    const finish = (ok: boolean): void => {
      if (settled) return
      settled = true
      resolve(ok)
    }
    try {
      const req = http.get(`${baseUrl}/health`, { timeout: timeoutMs }, (res) => {
        res.resume()
        finish(res.statusCode === 200)
      })
      req.on('timeout', () => {
        req.destroy()
        finish(false)
      })
      req.on('error', () => finish(false))
    } catch {
      finish(false)
    }
  })
}

function defaultSleep(ms: number): Promise<void> {
  return new Promise<void>((resolve) => {
    const timer = setTimeout(resolve, ms)
    timer.unref?.()
  })
}

/** 跑 `llama-server --list-devices` 收集输出（有界超时；不阻塞）。 */
function runListDevices(exe: string, timeoutMs = DEFAULT_LIST_DEVICES_TIMEOUT_MS): Promise<string> {
  return new Promise<string>((resolve) => {
    let output = ''
    let settled = false
    const finish = (value: string): void => {
      if (settled) return
      settled = true
      resolve(value)
    }
    let child: ChildProcess
    try {
      child = nodeSpawn(exe, ['--list-devices'], {
        windowsHide: true,
        stdio: ['ignore', 'pipe', 'pipe']
      })
    } catch (e) {
      finish(`spawn error: ${errMsg(e)}`)
      return
    }
    const timer = setTimeout(() => {
      try {
        child.kill()
      } catch {
        /* ignore */
      }
      finish(output)
    }, timeoutMs)
    timer.unref?.()
    child.stdout?.on('data', (chunk: unknown) => {
      output += String(chunk)
    })
    child.stderr?.on('data', (chunk: unknown) => {
      output += String(chunk)
    })
    child.on('error', (e: Error) => {
      clearTimeout(timer)
      finish(`spawn error: ${errMsg(e)}`)
    })
    child.on('exit', () => {
      clearTimeout(timer)
      finish(output)
    })
  })
}

function defaultProbeBackend(
  backend: LocalModelBackend,
  serverExe: string,
  existsSync: (file: string) => boolean
): Promise<LocalModelProbe> {
  if (!existsSync(serverExe)) {
    return Promise.resolve({ backend, available: false, reason: `binary missing: ${serverExe}` })
  }
  if (backend === 'cpu') {
    return Promise.resolve({ backend, available: true })
  }
  return runListDevices(serverExe).then((output) => {
    const token = backend === 'cuda' ? /cuda/i : /vulkan/i
    if (token.test(output)) return { backend, available: true }
    return {
      backend,
      available: false,
      reason: output.trim()
        ? `no ${backend} device reported by llama-server --list-devices`
        : 'llama-server --list-devices returned no output'
    }
  })
}

function defaultSpawnServer(options: EurekaLocalModelSpawnOptions): EurekaLocalModelChild {
  const fd = fs.openSync(options.logFile, 'a')
  const child = nodeSpawn(options.exe, options.args, {
    cwd: options.cwd,
    env: options.env,
    windowsHide: true,
    stdio: ['ignore', fd, fd]
  })
  const closeFd = (): void => {
    try {
      fs.closeSync(fd)
    } catch {
      /* ignore */
    }
  }
  return {
    pid: child.pid ?? -1,
    kill: (signal?: NodeJS.Signals) => child.kill(signal),
    onExit: (callback) => {
      child.on('exit', (code) => {
        closeFd()
        callback(code)
      })
    }
  }
}

// ---------------------------------------------------------------------------
// 服务
// ---------------------------------------------------------------------------

export type EurekaLocalModelIpcEnvelope<T> = { success: true; data: T } | { success: false; error: string }

export class EurekaLocalModelService {
  private readonly isPackagedFn: () => boolean
  private readonly resourcesPathFn: () => string
  private readonly repoRootFn: () => string
  private readonly envFn: () => Record<string, string | undefined>
  private readonly platformFn: () => NodeJS.Platform
  private readonly existsSyncFn: (file: string) => boolean
  private readonly mkdirSyncFn: (dir: string, options?: { recursive?: boolean }) => void
  private readonly spawnServerFn: (options: EurekaLocalModelSpawnOptions) => EurekaLocalModelChild
  private readonly probeBackendFn: (backend: LocalModelBackend, serverExe: string) => Promise<LocalModelProbe>
  private readonly checkHealthFn: (baseUrl: string, timeoutMs: number) => Promise<boolean>
  private readonly allocatePortFn: () => Promise<number>
  private readonly cpusFn: () => number
  private readonly sleepFn: (ms: number) => Promise<void>
  private readonly nowFn: () => number
  private readonly writeSidecarFn: (filePath: string, payload: EurekaLocalModelSidecar) => void
  private readonly sidecarPathFn: () => string
  private readonly healthTimeoutMs: number
  private readonly healthPollIntervalMs: number
  private readonly maxCrashRestarts: number
  private readonly log: EurekaLocalModelLogger

  private state: RuntimeState | null = null
  private inflight: Promise<LocalModelStatus> | null = null
  private crashRestarts = 0
  private lastDetail: string | undefined
  private handlersRegistered = false
  private beforeQuitBound = false

  constructor(deps: EurekaLocalModelServiceDeps = {}) {
    this.isPackagedFn = deps.isPackaged ?? (() => Boolean(app?.isPackaged))
    this.resourcesPathFn = deps.resourcesPath ?? (() => process.resourcesPath ?? '')
    this.repoRootFn = deps.repoRoot ?? (() => process.cwd())
    this.envFn = deps.env ?? (() => process.env)
    this.platformFn = deps.platform ?? (() => process.platform)
    this.existsSyncFn = deps.existsSync ?? ((file: string) => fs.existsSync(file))
    this.mkdirSyncFn = deps.mkdirSync ?? ((dir: string, options?: { recursive?: boolean }) => fs.mkdirSync(dir, options))
    this.spawnServerFn = deps.spawnServer ?? defaultSpawnServer
    this.probeBackendFn =
      deps.probeBackend ?? ((backend, serverExe) => defaultProbeBackend(backend, serverExe, this.existsSyncFn))
    this.checkHealthFn = deps.checkHealth ?? defaultCheckHealth
    this.allocatePortFn = deps.allocatePort ?? defaultAllocatePort
    this.cpusFn = deps.cpus ?? (() => os.cpus().length)
    this.sleepFn = deps.sleep ?? defaultSleep
    this.nowFn = deps.now ?? (() => Date.now())
    this.writeSidecarFn = deps.writeSidecar ?? defaultWriteSidecar
    this.sidecarPathFn = deps.sidecarPath ?? (() => resolveEurekaLocalSidecarPath(this.envFn()))
    this.healthTimeoutMs = deps.healthTimeoutMs ?? DEFAULT_HEALTH_TIMEOUT_MS
    this.healthPollIntervalMs = deps.healthPollIntervalMs ?? DEFAULT_HEALTH_POLL_MS
    this.maxCrashRestarts = deps.maxCrashRestarts ?? DEFAULT_MAX_CRASH_RESTARTS
    this.log = deps.logger ?? (logger as unknown as EurekaLocalModelLogger)
  }

  /** 解析当前运行时路径（供内部/诊断使用）。 */
  paths(): EurekaLocalModelPaths {
    return resolveEurekaLocalModelPaths({
      isPackaged: this.isPackagedFn(),
      resourcesPath: this.resourcesPathFn(),
      repoRoot: this.repoRootFn(),
      env: this.envFn(),
      platform: this.platformFn()
    })
  }

  /** 精确反映当前状态（degraded 恒为 true）。 */
  status(): LocalModelStatus {
    const state = this.state
    const status: LocalModelStatus = {
      running: state !== null,
      backend: state?.backend ?? null,
      port: state?.port ?? null,
      model: state ? state.model : null,
      pid: state?.pid ?? null,
      degraded: true
    }
    if (this.lastDetail) status.detail = this.lastDetail
    return status
  }

  /**
   * 原子写端口 sidecar（契约 v1），反映真实 running。
   * 写失败仅 warn，**绝不使主流程崩溃**（sidecar 是观测旁路，不是关键路径）。
   */
  private persistSidecar(running: boolean, state: RuntimeState | null): void {
    try {
      const filePath = this.sidecarPathFn()
      const port = typeof state?.port === 'number' ? state.port : null
      const payload: EurekaLocalModelSidecar = {
        running,
        port,
        base_url: port !== null ? `http://127.0.0.1:${port}/v1` : null,
        backend: state?.backend ?? null,
        pid: state?.pid ?? null,
        updated_at_ms: this.nowFn()
      }
      this.writeSidecarFn(filePath, payload)
    } catch (error) {
      this.log.warn('本地降级模型 sidecar 写入失败（不影响主流程）', { error: errMsg(error) })
    }
  }

  /** 探测三后端（cuda→vulkan→cpu）；GPU 不可用不伪造成功。 */
  async probe(): Promise<LocalModelProbe[]> {
    const paths = this.paths()
    const results: LocalModelProbe[] = []
    for (const backend of EUREKA_LOCAL_BACKENDS) {
      results.push(await this.probeOne(backend, paths.serverExe(backend)))
    }
    return results
  }

  private async probeOne(backend: LocalModelBackend, serverExe: string): Promise<LocalModelProbe> {
    try {
      return await this.probeBackendFn(backend, serverExe)
    } catch (e) {
      return { backend, available: false, reason: errMsg(e) }
    }
  }

  /** 确保本地服务在跑（幂等；并发共享同一 in-flight promise）。 */
  ensure(): Promise<LocalModelStatus> {
    if (this.state) return Promise.resolve(this.status())
    if (this.inflight) return this.inflight
    const pending = this.doEnsure().finally(() => {
      if (this.inflight === pending) this.inflight = null
    })
    this.inflight = pending
    return pending
  }

  private async doEnsure(): Promise<LocalModelStatus> {
    const paths = this.paths()
    if (!this.existsSyncFn(paths.modelPath)) {
      this.lastDetail = `local model file missing: ${paths.modelPath}`
      throw new Error(this.lastDetail)
    }
    this.mkdirSyncFn(paths.logsDir, { recursive: true })

    const failures: string[] = []
    for (const backend of EUREKA_LOCAL_BACKENDS) {
      const serverExe = paths.serverExe(backend)
      const probe = await this.probeOne(backend, serverExe)
      if (!probe.available) {
        failures.push(`${backend}: ${probe.reason ?? 'unavailable'}`)
        continue
      }
      try {
        const port = await this.allocatePortFn()
        const writableCwd = paths.writableDir(backend, serverExe)
        this.mkdirSyncFn(writableCwd, { recursive: true })
        const args = buildLocalServerArgs({
          backend,
          modelPath: paths.modelPath,
          port,
          cpuThreads: Math.min(4, Math.max(1, this.cpusFn()))
        })
        const logFile = path.join(paths.logsDir, `llama-server-${backend}-${this.nowFn()}.log`)
        const baseEnv = this.envFn()
        const child = this.spawnServerFn({
          exe: serverExe,
          args,
          logFile,
          cwd: writableCwd,
          env: buildHostSubprocessEnv({
            env: baseEnv,
            isPackaged: this.isPackagedFn(),
            runtimeRoot: baseEnv.EUREKA_RUNTIME_ROOT,
            modulesDir: baseEnv.EUREKA_MODULES_DIR
          }) as NodeJS.ProcessEnv
        })
        if (!child || !Number.isInteger(child.pid) || child.pid <= 0) {
          throw new Error('spawn returned no pid')
        }
        const healthy = await this.waitForHealth(`http://127.0.0.1:${port}`)
        if (!healthy) {
          safeKill(child)
          throw new Error(`health check timeout on port ${port}`)
        }
        this.state = {
          child,
          backend,
          port,
          pid: child.pid,
          model: EUREKA_LOCAL_MODEL_ID,
          stopping: false
        }
        this.lastDetail = `local model running on ${backend} (port ${port})`
        this.wireCrash(child)
        this.bindBeforeQuit()
        this.persistSidecar(true, this.state)
        this.log.info('本地降级模型已启动', { backend, port, pid: child.pid })
        return this.status()
      } catch (e) {
        failures.push(`${backend}: ${errMsg(e)}`)
      }
    }

    this.lastDetail = `no local model backend available: ${failures.join('; ')}`
    this.log.error('本地降级模型启动失败', { detail: this.lastDetail })
    throw new Error(this.lastDetail)
  }

  private async waitForHealth(baseUrl: string): Promise<boolean> {
    const deadline = this.nowFn() + this.healthTimeoutMs
    // 首次立即探测（避免首启无谓等待）。
    for (;;) {
      // 单次探测超时不超过整体预算。
      const remaining = Math.max(1, deadline - this.nowFn())
      if (await this.checkHealthFn(baseUrl, Math.min(remaining, 2_000))) return true
      if (this.nowFn() >= deadline) return false
      await this.sleepFn(this.healthPollIntervalMs)
    }
  }

  private wireCrash(child: EurekaLocalModelChild): void {
    child.onExit((code) => {
      const state = this.state
      if (!state || state.child !== child || state.stopping) return
      this.state = null
      this.crashRestarts += 1
      const codeText = code === null ? 'signal' : String(code)
      this.lastDetail = `llama-server exited (code=${codeText}); restart ${this.crashRestarts}/${this.maxCrashRestarts}`
      this.log.warn('本地降级模型异常退出', { code, restarts: this.crashRestarts })
      // 崩溃后真实 running=false：先落 sidecar（保留最后已知 port），重启成功再由 doEnsure 写回 true。
      this.persistSidecar(false, state)
      if (this.crashRestarts <= this.maxCrashRestarts) {
        void this.ensure().catch((e: unknown) => {
          this.lastDetail = `restart failed: ${errMsg(e)}`
        })
      }
    })
  }

  /** 停止并清理自身子进程（按自身 pid；禁止按进程名）。 */
  async stop(): Promise<void> {
    if (this.inflight) {
      try {
        await this.inflight
      } catch {
        /* 启动失败也继续清理 */
      }
    }
    const state = this.state
    if (!state) {
      this.lastDetail = undefined
      this.crashRestarts = 0
      this.persistSidecar(false, null)
      return
    }
    state.stopping = true
    this.state = null
    await this.stopChild(state.child)
    this.crashRestarts = 0
    this.lastDetail = 'stopped'
    this.persistSidecar(false, state)
    this.log.info('本地降级模型已停止', { pid: state.pid })
  }

  private stopChild(child: EurekaLocalModelChild): Promise<void> {
    return new Promise<void>((resolve) => {
      let done = false
      const finish = (): void => {
        if (done) return
        done = true
        clearTimeout(timer)
        resolve()
      }
      const timer = setTimeout(() => {
        safeKill(child, 'SIGKILL')
        finish()
      }, STOP_WAIT_MS)
      timer.unref?.()
      try {
        child.onExit(() => finish())
      } catch {
        /* 已退出 */
      }
      safeKill(child)
    })
  }

  /** 重启（stop → ensure）。 */
  async restart(): Promise<LocalModelStatus> {
    await this.stop()
    this.crashRestarts = 0
    return this.ensure()
  }

  /** 内部 IPC 注册（幂等；信封 {success,data}/{success,error}）。 */
  registerIpcHandlers(): void {
    if (this.handlersRegistered) return
    this.handlersRegistered = true

    ipcMain.handle(EUREKA_LOCAL_MODEL_CHANNELS.status, () => this.ok(this.status()))
    ipcMain.handle(EUREKA_LOCAL_MODEL_CHANNELS.ensure, () => this.envelope(() => this.ensure()))
    ipcMain.handle(EUREKA_LOCAL_MODEL_CHANNELS.stop, () => this.envelope(async () => {
      await this.stop()
      return null
    }))
    ipcMain.handle(EUREKA_LOCAL_MODEL_CHANNELS.restart, () => this.envelope(() => this.restart()))
    ipcMain.handle(EUREKA_LOCAL_MODEL_CHANNELS.probe, () => this.envelope(() => this.probe()))
  }

  private ok<T>(data: T): EurekaLocalModelIpcEnvelope<T> {
    return { success: true, data }
  }

  private async envelope<T>(action: () => Promise<T> | T): Promise<EurekaLocalModelIpcEnvelope<T>> {
    try {
      return { success: true, data: await action() }
    } catch (e) {
      const message = errMsg(e)
      this.log.error('本地模型 IPC 失败', { error: message })
      return { success: false, error: message }
    }
  }

  /** app before-quit：按自身 pid 同步清理（app.on 缺席——如测试替身——安全跳过）。 */
  private bindBeforeQuit(): void {
    if (this.beforeQuitBound) return
    this.beforeQuitBound = true
    if (typeof app?.on !== 'function') return
    app.on('before-quit', () => {
      const state = this.state
      if (!state) return
      this.state = null
      state.stopping = true
      safeKill(state.child)
      this.persistSidecar(false, state)
      this.log.info('本地降级模型退出清理（按自身 pid）', { pid: state.pid })
    })
  }
}

export const eurekaLocalModelService = new EurekaLocalModelService()
