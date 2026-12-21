/**
 * runtimePaths.ts — F44-B 运行时三层根 / Runtime Resolver（纯函数）
 *
 * 设计档：.trae/specs/f44-runtime-bundle/ledger/runtime_architecture.md
 *
 * 约束：
 * - **无 Electron 依赖**；输入显式（env / platform / isPackaged / resourcesPath）。
 * - 不写死平台绝对路径（仓内开发根等）；平台键 `win32 | darwin | linux`。
 * - 纯函数可单测；`buildRuntimeEnv` 只返回新对象，**绝不修改** `process.env` 或传入 env。
 * - J1：`projectRoot` 绝不回退为 `appRoot`。
 * - J2：只注入子进程 env，不改全局 PATH。
 */

import { posix, win32 } from 'node:path'

export type RuntimeMode = 'bundled' | 'system' | 'hybrid'
export type SupportedPlatform = 'win32' | 'darwin' | 'linux'
export type EnvLike = Record<string, string | undefined>
export type ToolName = 'python' | 'node' | 'git' | 'llama'
export type ToolSource = 'env' | 'bundled' | 'system'
export type LlamaBackend = 'cuda' | 'vulkan' | 'cpu'

const RUNTIME_MODES: readonly RuntimeMode[] = ['bundled', 'system', 'hybrid']

/** 逐运行时覆盖 env 键（优先级最高，覆盖一切 mode 解析）。 */
const TOOL_ENV_KEY: Record<ToolName, string> = {
  python: 'EUREKA_PYTHON',
  node: 'EUREKA_NODE',
  git: 'EUREKA_GIT',
  llama: 'EUREKA_LLAMA_SERVER'
}

/** 平台归一：未知平台回退 `linux`（仅决定分隔符/二进制名，非业务语义）。 */
export function normalizePlatform(platform?: string): SupportedPlatform {
  const raw = platform ?? process.platform
  if (raw === 'win32' || raw === 'darwin' || raw === 'linux') return raw
  return 'linux'
}

function pathFor(platform?: string) {
  return normalizePlatform(platform) === 'win32' ? win32 : posix
}

export interface RootResolveInput {
  isPackaged: boolean
  resourcesPath?: string
  appRoot?: string
  env?: EnvLike
  platform?: string
}

/** `EUREKA_RUNTIME_MODE` → 三值；非法/缺失回落 `bundled`（不抛错）。 */
export function resolveRuntimeMode(env: EnvLike = {}): RuntimeMode {
  const raw = (env.EUREKA_RUNTIME_MODE ?? '').trim().toLowerCase()
  return (RUNTIME_MODES as readonly string[]).includes(raw) ? (raw as RuntimeMode) : 'bundled'
}

function readTrimmed(env: EnvLike, key: string): string | undefined {
  const value = env[key]
  if (typeof value !== 'string') return undefined
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : undefined
}

/**
 * appRoot = 应用根（代码/运行时/模板，只读）。
 * 优先 `EUREKA_APP_ROOT`；其次显式 `appRoot`；packaged 由 `resourcesPath` 上溯一级。
 */
export function resolveAppRoot(input: RootResolveInput): string {
  const env = input.env ?? {}
  const p = pathFor(input.platform)
  const envRoot = readTrimmed(env, 'EUREKA_APP_ROOT')
  if (envRoot) return p.normalize(envRoot)
  if (input.appRoot && input.appRoot.trim()) return p.normalize(input.appRoot.trim())
  if (input.isPackaged && input.resourcesPath && input.resourcesPath.trim()) {
    return p.dirname(p.normalize(input.resourcesPath.trim()))
  }
  throw new Error('resolveAppRoot: appRoot 未提供（需 EUREKA_APP_ROOT / appRoot / packaged resourcesPath）')
}

/**
 * projectRoot = 用户工程仓（可写）。
 * 优先 `EUREKA_PROJECT_ROOT`；其次显式 `projectRoot`。
 * **J1：绝不回退为 appRoot**——缺失即 fail-loud。
 */
export function resolveProjectRoot(input: RootResolveInput & { projectRoot?: string }): string {
  const env = input.env ?? {}
  const p = pathFor(input.platform)
  const envRoot = readTrimmed(env, 'EUREKA_PROJECT_ROOT')
  if (envRoot) return p.normalize(envRoot)
  if (input.projectRoot && input.projectRoot.trim()) return p.normalize(input.projectRoot.trim())
  throw new Error('resolveProjectRoot: 未提供 projectRoot（J1：拒绝回退为 appRoot）')
}

/**
 * runtimeRoot = `<resourcesPath>/runtime`（packaged）或 `<appRoot>/resources/runtime`（dev）。
 * 优先 `EUREKA_RUNTIME_ROOT`。
 */
export function resolveRuntimeRoot(input: RootResolveInput): string {
  const env = input.env ?? {}
  const p = pathFor(input.platform)
  const envRoot = readTrimmed(env, 'EUREKA_RUNTIME_ROOT')
  if (envRoot) return p.normalize(envRoot)
  if (input.isPackaged) {
    if (!input.resourcesPath || !input.resourcesPath.trim()) {
      throw new Error('resolveRuntimeRoot: packaged 模式需要 resourcesPath')
    }
    return p.join(p.normalize(input.resourcesPath.trim()), 'runtime')
  }
  return p.join(resolveAppRoot(input), 'resources', 'runtime')
}

export interface ToolPath {
  name: ToolName
  path: string
  source: ToolSource
  platform: SupportedPlatform
}

export interface LlamaBackendCandidate {
  backend: LlamaBackend
  path: string
}

export interface ResolveToolPathsInput {
  runtimeRoot: string
  mode: RuntimeMode
  env?: EnvLike
  platform?: string
  /**
   * hybrid 模式下的 bundled 可用性探测（纯函数不触 fs；调用方用 fs.existsSync 注入）。
   * 未注入时按「bundled 可用」确定性处理。
   */
  isAvailable?: (path: string) => boolean
}

export interface ResolveToolPathsResult {
  python: ToolPath
  node: ToolPath
  git: ToolPath
  llama: ToolPath & { backends: LlamaBackendCandidate[] }
  mode: RuntimeMode
  platform: SupportedPlatform
}

function bundledToolPath(name: ToolName, runtimeRoot: string, platform: SupportedPlatform): string {
  const p = pathFor(platform)
  const isWin = platform === 'win32'
  switch (name) {
    case 'python':
      return p.join(runtimeRoot, 'python', isWin ? 'python.exe' : p.join('bin', 'python3'))
    case 'node':
      return p.join(runtimeRoot, 'node', isWin ? 'node.exe' : p.join('bin', 'node'))
    case 'git':
      return p.join(runtimeRoot, 'git', isWin ? p.join('cmd', 'git.exe') : p.join('bin', 'git'))
    case 'llama':
      return llamaBackendPath(runtimeRoot, platform, 'cpu')
  }
}

function llamaBackendPath(runtimeRoot: string, platform: SupportedPlatform, backend: LlamaBackend): string {
  const p = pathFor(platform)
  const bin = platform === 'win32' ? 'llama-server.exe' : 'llama-server'
  return p.join(runtimeRoot, 'llama', backend, bin)
}

function systemToolCommand(name: ToolName, platform: SupportedPlatform): string {
  switch (name) {
    case 'python':
      return platform === 'win32' ? 'python' : 'python3'
    case 'node':
      return 'node'
    case 'git':
      return 'git'
    case 'llama':
      return 'llama-server'
  }
}

function resolveOne(name: ToolName, input: ResolveToolPathsInput, platform: SupportedPlatform): ToolPath {
  const env = input.env ?? {}
  const p = pathFor(platform)
  const override = readTrimmed(env, TOOL_ENV_KEY[name])
  if (override) {
    return { name, path: p.normalize(override), source: 'env', platform }
  }
  if (input.mode === 'system') {
    return { name, path: systemToolCommand(name, platform), source: 'system', platform }
  }
  const bundled = bundledToolPath(name, input.runtimeRoot, platform)
  if (input.mode === 'hybrid' && input.isAvailable && !input.isAvailable(bundled)) {
    return { name, path: systemToolCommand(name, platform), source: 'system', platform }
  }
  return { name, path: bundled, source: 'bundled', platform }
}

/**
 * 解析四类运行时路径。llama 主路径确定性取 `cpu`（GPU 可用性由 F44-A 探测后覆盖），
 * 同时返回 `backends`（顺序固定 = CUDA→Vulkan→CPU 探测优先级）。
 */
export function resolveToolPaths(input: ResolveToolPathsInput): ResolveToolPathsResult {
  const platform = normalizePlatform(input.platform)
  const llama = resolveOne('llama', input, platform)
  const backends: LlamaBackendCandidate[] = (['cuda', 'vulkan', 'cpu'] as LlamaBackend[]).map((backend) => ({
    backend,
    path: llamaBackendPath(input.runtimeRoot, platform, backend)
  }))
  return {
    python: resolveOne('python', input, platform),
    node: resolveOne('node', input, platform),
    git: resolveOne('git', input, platform),
    llama: { ...llama, backends },
    mode: input.mode,
    platform
  }
}

export interface BuildRuntimeEnvInput {
  env?: EnvLike
  mode: RuntimeMode
  runtimeRoot: string
  toolPaths: ResolveToolPathsResult
  platform?: string
  /** PYTHONPATH 模块目录；缺省 `<runtimeRoot>/modules`。 */
  modulesDir?: string
  /** 额外 PATH 前置目录（如 `runtime/bin`）。 */
  extraPathDirs?: string[]
}

/**
 * 构造 agent 子进程 / 服务 spawn 的 env（**新对象，不改全局**）。
 * - PATH：仅 bundled/env 且绝对路径的工具目录前置，去重保序，再接原 PATH。
 * - PYTHONPATH：modulesDir 前置。
 * - PYTHONNOUSERSITE=1：bundled/hybrid 强制；system 不强制。
 * - 写入 EUREKA_RUNTIME_MODE / EUREKA_RUNTIME_ROOT 使子进程解析一致。
 */
export function buildRuntimeEnv(input: BuildRuntimeEnvInput): Record<string, string> {
  const platform = normalizePlatform(input.platform ?? input.toolPaths.platform)
  const p = pathFor(platform)
  const delimiter = platform === 'win32' ? ';' : ':'

  const out: Record<string, string> = {}
  for (const [key, value] of Object.entries(input.env ?? {})) {
    if (typeof value === 'string') out[key] = value
  }

  const toolDirs: string[] = []
  for (const tool of [input.toolPaths.python, input.toolPaths.node, input.toolPaths.git, input.toolPaths.llama]) {
    if (tool.source === 'system' || !p.isAbsolute(tool.path)) continue
    toolDirs.push(p.dirname(tool.path))
    // P-28 D：Windows bundled MinGit 自带 GNU bash / POSIX 工具（usr/bin）；
    // bundled/hybrid 且 git 源为 bundled 时把 <runtimeRoot>/git/usr/bin 紧随 git/cmd 前置，
    // 使 kernel bash 工具 shutil.which('bash'/'sh') 可用。system（或 hybrid 回落 system）不加；
    // 纯函数不做 fs 探测，以「绝对路径 + source=bundled」为判据（与既有工具目录一致）。
    if (platform === 'win32' && input.mode !== 'system' && tool.name === 'git' && tool.source === 'bundled') {
      const usrBinDir = p.join(input.runtimeRoot, 'git', 'usr', 'bin')
      if (p.isAbsolute(usrBinDir)) toolDirs.push(usrBinDir)
    }
  }

  const seen = new Set<string>()
  const prependDirs = [...(input.extraPathDirs ?? []), ...toolDirs].filter((dir) => {
    const normalized = p.normalize(dir)
    if (!normalized || seen.has(normalized)) return false
    seen.add(normalized)
    return true
  })

  const existingPath = out.PATH ?? out.Path ?? ''
  out.PATH = [...prependDirs, ...(existingPath ? [existingPath] : [])].join(delimiter)
  if (platform === 'win32') delete out.Path

  const modulesDir = input.modulesDir ? p.normalize(input.modulesDir) : p.join(input.runtimeRoot, 'modules')
  const existingPythonPath = out.PYTHONPATH
  out.PYTHONPATH =
    existingPythonPath && existingPythonPath.trim()
      ? `${modulesDir}${delimiter}${existingPythonPath}`
      : modulesDir

  if (input.mode === 'bundled' || input.mode === 'hybrid') {
    out.PYTHONNOUSERSITE = '1'
    // 打包态 runtime 目录可能只读：禁 Python 写 __pycache__（dev 缺省 system 不受影响）。
    out.PYTHONDONTWRITEBYTECODE = '1'
  }
  out.EUREKA_RUNTIME_MODE = input.mode
  out.EUREKA_RUNTIME_ROOT = input.runtimeRoot

  return out
}

export interface EffectiveRuntimeModeInput {
  env?: EnvLike
  isPackaged: boolean
  runtimeRoot: string
  platform?: string
  /** dev 自动探测 bundled python 是否存在的注入面（缺省按 bundled）。 */
  isAvailable?: (path: string) => boolean
}

/**
 * 子进程 effective 模式：
 * - 显式 `EUREKA_RUNTIME_MODE` 优先；
 * - packaged 缺省 bundled；
 * - dev 缺省 system（start_dev 语义：dev 用系统 Python/Node；显式 mode 或 EUREKA_PYTHON 等
 *   覆盖仍生效）。`isAvailable` 仅供显式 hybrid 的 bundled 可用性探测使用。
 */
export function resolveEffectiveRuntimeMode(input: EffectiveRuntimeModeInput): RuntimeMode {
  const env = input.env ?? {}
  if (readTrimmed(env, 'EUREKA_RUNTIME_MODE')) return resolveRuntimeMode(env)
  return input.isPackaged ? 'bundled' : 'system'
}

export interface BuildSubprocessRuntimeEnvInput {
  env?: EnvLike
  isPackaged: boolean
  runtimeRoot: string
  platform?: string
  modulesDir?: string
  extraPathDirs?: string[]
  extraEnv?: EnvLike
  /** hybrid / dev 自动探测 bundled 工具可用性（默认不探测）。 */
  isAvailable?: (path: string) => boolean
}

/**
 * 子进程 spawn env 接线 helper（Bridge / Kernel provider / Aux 共用）：
 * - `resolveEffectiveRuntimeMode` → `resolveToolPaths` → `buildRuntimeEnv`；
 * - PATH 前置 bundled 工具目录、PYTHONPATH 前置 modulesDir（保留原值）、bundled/hybrid 设 PYTHONNOUSERSITE=1；
 * - 返回新对象，**绝不修改** `process.env.PATH` 或传入 env。
 */
export interface BuildHostSubprocessEnvInput {
  env?: EnvLike
  isPackaged: boolean
  runtimeRoot?: string
  modulesDir?: string
  platform?: string
  extraEnv?: EnvLike
}

/**
 * 主进程直接 spawn 的宿主子进程 env（TUI / humanTerminal / llama 等）：
 * - 打包态：复用 `buildSubprocessRuntimeEnv` 前置 bundled 工具目录（含 win32 MinGit usr/bin）
 *   与 PYTHONDONTWRITEBYTECODE=1；不修改全局 process.env.PATH；
 * - dev / 缺 runtimeRoot：原样返回浅拷贝（保持现有 dev 语义；extraEnv 仍合并）。
 */
export function buildHostSubprocessEnv(input: BuildHostSubprocessEnvInput): Record<string, string | undefined> {
  const env = input.env ?? {}
  const merged: EnvLike = { ...env, ...(input.extraEnv ?? {}) }
  if (!input.isPackaged) return merged
  const runtimeRoot = (input.runtimeRoot ?? env.EUREKA_RUNTIME_ROOT ?? '').trim()
  if (!runtimeRoot) return merged
  const modulesDir = (input.modulesDir ?? env.EUREKA_MODULES_DIR ?? '').trim() || undefined
  return buildSubprocessRuntimeEnv({
    env: merged,
    isPackaged: true,
    runtimeRoot,
    modulesDir,
    platform: input.platform
  })
}

export function buildSubprocessRuntimeEnv(input: BuildSubprocessRuntimeEnvInput): Record<string, string> {
  const platform = normalizePlatform(input.platform)
  const env = input.env ?? {}
  const mode = resolveEffectiveRuntimeMode({
    env,
    isPackaged: input.isPackaged,
    runtimeRoot: input.runtimeRoot,
    platform,
    isAvailable: input.isAvailable
  })
  const toolPaths = resolveToolPaths({
    runtimeRoot: input.runtimeRoot,
    mode,
    env,
    platform,
    isAvailable: input.isAvailable
  })
  const merged: EnvLike = { ...env, ...(input.extraEnv ?? {}) }
  return buildRuntimeEnv({
    env: merged,
    mode,
    runtimeRoot: input.runtimeRoot,
    toolPaths,
    platform,
    modulesDir: input.modulesDir,
    extraPathDirs: input.extraPathDirs
  })
}
